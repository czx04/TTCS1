import argparse
import hashlib
import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple

import chromadb
import fitz
from docx import Document as DocxReader
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_ollama import ChatOllama


CHROMA_DIR = "./chroma_db"
OUTPUT_REPORT_PATH = "./output/report.json"
COLLECTION_PREFIX = "legal_articles"
EMBEDDING_MODEL = "bkai-foundation-models/vietnamese-bi-encoder"
SIMILARITY_THRESHOLD = 0.6


def _build_file_key(file_path: str) -> str:
    return hashlib.sha1(os.path.abspath(file_path).encode("utf-8")).hexdigest()[:12]


def validate_input_paths(file_a_path: str, file_b_path: str) -> None:
    for path in (file_a_path, file_b_path):
        if not os.path.exists(path):
            raise FileNotFoundError(f"Input file not found: {path}")
        if not os.path.isfile(path):
            raise ValueError(f"Input path is not a file: {path}")


def parse_pdf_units(pdf_path: str) -> List[str]:
    pages: List[str] = []
    with fitz.open(pdf_path) as doc:
        for page in doc:
            pages.append(page.get_text("text") or "")
    return pages


def parse_docx_units(docx_path: str) -> List[str]:
    doc = DocxReader(docx_path)
    return [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]


def parse_txt_units(txt_path: str) -> List[str]:
    with open(txt_path, "r", encoding="utf-8") as f:
        data = f.read()
    chunks = [part.strip() for part in re.split(r"\n\s*\n", data) if part.strip()]
    return chunks if chunks else [data]


def parse_document(file_path: str) -> Dict[str, Any]:
    """Step 1: Parse one document and return raw text + structural units for position mapping."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        units = parse_pdf_units(file_path)
        unit_type = "page"
    elif ext == ".docx":
        units = parse_docx_units(file_path)
        unit_type = "paragraph"
    elif ext == ".txt":
        units = parse_txt_units(file_path)
        unit_type = "block"
    else:
        raise ValueError(f"Unsupported extension: {ext}. Supported: .pdf, .docx, .txt")

    return {
        "raw_text": "\n\n".join(units),
        "units": units,
        "unit_type": unit_type,
        "ext": ext,
    }


def clean_text(raw_text: str) -> str:
    """Step 2: Clean extracted text with legal-specific regex rules."""
    header_patterns = [
        re.compile(r"^\s*C[OÔ]NG\s+H[OÒ]A.*$", flags=re.IGNORECASE),
        re.compile(r"^\s*C[OÔ]NG\s+HOA.*$", flags=re.IGNORECASE),
        re.compile(r"^\s*Độc\s+lập.*$", flags=re.IGNORECASE),
        re.compile(r"^\s*Doc\s+lap.*$", flags=re.IGNORECASE),
        re.compile(r"^\s*Số\s*[:/].*$", flags=re.IGNORECASE),
        re.compile(r"^\s*So\s*[:/].*$", flags=re.IGNORECASE),
        re.compile(r"^\s*(Trang|Page)?\s*\d+\s*/\s*\d+\s*$", flags=re.IGNORECASE),
    ]

    cleaned_lines: List[str] = []
    for line in raw_text.splitlines():
        if re.match(r"^\s*\d+\s*$", line):
            continue

        line = re.sub(r"\s+", " ", line).strip()

        if len(line) < 4:
            continue

        if any(pattern.match(line) for pattern in header_patterns):
            continue

        cleaned_lines.append(line)

    collapsed = "\n".join(cleaned_lines)
    collapsed = re.sub(r"[ \t]+", " ", collapsed)
    collapsed = re.sub(r"\n{3,}", "\n\n", collapsed)
    return collapsed.strip()


def _locate_article_position(article_number: str, units: List[str], unit_type: str) -> Dict[str, Any]:
    article_pattern = re.compile(rf"\bĐiều\s+{re.escape(article_number)}\b", flags=re.IGNORECASE)
    for idx, unit in enumerate(units, start=1):
        if article_pattern.search(unit):
            return {"unit_type": unit_type, "unit_index": idx}
    return {"unit_type": unit_type, "unit_index": None}


def chunk_by_article(
    cleaned_text: str,
    filename: str,
    file_key: str,
    units: Optional[List[str]] = None,
    unit_type: str = "page",
) -> List[Dict[str, Any]]:
    """Step 3: Split by Vietnamese legal article pattern Dieu <num> with position mapping."""
    pattern = re.compile(r"(?im)^\s*Điều\s+(\d+)\s*([\.:-])?.*$")
    matches = list(pattern.finditer(cleaned_text))

    source_units = units or [cleaned_text]
    chunks: List[Dict[str, Any]] = []
    if not matches:
        fallback = cleaned_text.strip()
        if fallback:
            chunks.append(
                {
                    "file": filename,
                    "file_key": file_key,
                    "article": "0",
                    "text": fallback,
                    "position": {"unit_type": unit_type, "unit_index": 1},
                }
            )
        return chunks

    for idx, match in enumerate(matches):
        start = match.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(cleaned_text)
        article_number = match.group(1)
        article_text = cleaned_text[start:end].strip()
        chunks.append(
            {
                "file": filename,
                "file_key": file_key,
                "article": article_number,
                "text": article_text,
                "position": _locate_article_position(article_number, source_units, unit_type),
            }
        )

    return chunks


def align_pairs(
    chunks_a: List[Dict[str, str]], chunks_b: List[Dict[str, str]]
) -> List[Dict[str, Any]]:
    """Step 4: Align chunks by article number between two files."""
    map_a = {chunk["article"]: chunk for chunk in chunks_a}
    map_b = {chunk["article"]: chunk for chunk in chunks_b}

    all_articles = sorted(
        set(map_a.keys()) | set(map_b.keys()),
        key=lambda x: int(x) if x.isdigit() else float("inf"),
    )

    aligned: List[Dict[str, Any]] = []
    for article in all_articles:
        aligned.append(
            {
                "article": article,
                "chunk_a": map_a.get(article),
                "chunk_b": map_b.get(article),
            }
        )
    return aligned


def _build_collection_name(file_a_path: str, file_b_path: str) -> str:
    key = "|".join(sorted([os.path.abspath(file_a_path), os.path.abspath(file_b_path)]))
    digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]
    return f"{COLLECTION_PREFIX}_{digest}"


def build_vector_db(
    aligned_pairs: List[Dict[str, Any]],
    collection_name: str,
    reindex: bool,
) -> Chroma:
    """Step 5: Build or load Chroma vector DB with Vietnamese embeddings."""
    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )

    vector_db = Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        persist_directory=CHROMA_DIR,
    )

    os.makedirs(CHROMA_DIR, exist_ok=True)
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    existing_collections = {c.name for c in client.list_collections()}

    if collection_name in existing_collections and reindex:
        client.delete_collection(collection_name)
        vector_db = Chroma(
            collection_name=collection_name,
            embedding_function=embeddings,
            persist_directory=CHROMA_DIR,
        )
        existing_collections.discard(collection_name)
        print(f"[Step 5] Reindex enabled. Rebuilt collection '{collection_name}'.")

    if collection_name in existing_collections:
        print(f"[Step 5] Collection '{collection_name}' already exists. Skip re-embedding.")
        return vector_db

    unique_chunks: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for pair in aligned_pairs:
        for side_key in ("chunk_a", "chunk_b"):
            chunk = pair.get(side_key)
            if not chunk:
                continue
            key = (chunk["file_key"], chunk["article"])
            unique_chunks[key] = chunk

    documents: List[Document] = []
    ids: List[str] = []
    for (_file_key, article), chunk in unique_chunks.items():
        documents.append(
            Document(
                page_content=chunk["text"],
                metadata={
                    "file": chunk["file"],
                    "file_key": chunk["file_key"],
                    "article": article,
                    "position_type": (chunk.get("position") or {}).get("unit_type", ""),
                    "position_index": int((chunk.get("position") or {}).get("unit_index") or 0),
                },
            )
        )
        ids.append(f"{_file_key}:{article}")

    if documents:
        vector_db.add_documents(documents=documents, ids=ids)
        print(f"[Step 5] Embedded and stored {len(documents)} chunks to ChromaDB.")
    else:
        print("[Step 5] No chunks available for embedding.")

    return vector_db


def _to_similarity_score(raw_score: float) -> float:
    """Convert distance-like score to similarity-like score in [0, 1]."""
    similarity = 1.0 - raw_score
    if similarity < 0:
        return 0.0
    if similarity > 1:
        return 1.0
    return similarity


def _pick_retrieved_chunk(
    results: List[Tuple[Document, float]],
) -> Tuple[Optional[Dict[str, Any]], Optional[float]]:
    if not results:
        return None, None
    doc, raw_score = results[0]
    similarity_score = _to_similarity_score(raw_score)
    if similarity_score < SIMILARITY_THRESHOLD:
        return None, similarity_score
    metadata = doc.metadata or {}
    return (
        {
            "file": str(metadata.get("file", "")),
            "article": str(metadata.get("article", "")),
            "text": doc.page_content,
            "position": {
                "unit_type": str(metadata.get("position_type", "")),
                "unit_index": int(metadata.get("position_index", 0)) or None,
            },
        },
        similarity_score,
    )


def _fallback_analysis(chunk_a: Optional[Dict[str, Any]], chunk_b: Optional[Dict[str, Any]]) -> str:
    if chunk_a and not chunk_b:
        return (
            f"Dieu khoan chi ton tai trong van ban A. "
            f"[Nguồn: {chunk_a['file']} | Điều {chunk_a['article']}]"
        )
    if chunk_b and not chunk_a:
        return (
            f"Dieu khoan chi ton tai trong van ban B. "
            f"[Nguồn: {chunk_b['file']} | Điều {chunk_b['article']}]"
        )
    if chunk_a and chunk_b:
        return (
            "Khong the goi Local LLM, tra ve ket qua fallback. "
            f"[Nguồn: {chunk_a['file']} | Điều {chunk_a['article']}] "
            f"[Nguồn: {chunk_b['file']} | Điều {chunk_b['article']}]"
        )
    return "Không đủ dữ liệu để kết luận"


def call_llm_compare(
    chunk_a: Optional[Dict[str, Any]], chunk_b: Optional[Dict[str, Any]]
) -> str:
    """Step 7: Build strict grounding prompt and call local ChatOllama model."""
    llm = ChatOllama(model="qwen2.5:7b-instruct-q8_0", temperature=0.1)

    system_message = (
        "Ban la tro ly phap ly. Quy tac bat buoc:\n"
        "1) Chi duoc tra loi dua tren 2 doan van ban da cung cap.\n"
        "2) Khong duoc su dung kien thuc ben ngoai.\n"
        "3) Moi ket luan phai co dan chung theo mau [Nguồn: <file> | Điều <number>].\n"
        "4) Neu mot ben null, phai noi ro dieu khoan chi ton tai trong 1 van ban.\n"
        "5) Neu khong du thong tin, tra loi dung cau: Không đủ dữ liệu để kết luận.\n"
        "6) Tra loi bang tieng Viet."
    )

    context_a = chunk_a["text"] if chunk_a else "NULL"
    context_b = chunk_b["text"] if chunk_b else "NULL"

    user_message = (
        "So sanh 2 dieu khoan sau va neu diem giong/khac biet quan trong.\n\n"
        f"[Chunk A]\n{context_a}\n\n"
        f"[Chunk B]\n{context_b}\n"
    )

    try:
        response = llm.invoke(
            [
                ("system", system_message),
                ("human", user_message),
            ]
        )
        return response.content if isinstance(response.content, str) else str(response.content)
    except Exception as exc:
        print(f"[Step 7] Warning: cannot call Ollama ({exc}). Use fallback analysis.")
        return _fallback_analysis(chunk_a, chunk_b)


def safe_compare(
    query: str,
    vector_db: Chroma,
    file_key_a: str,
    file_key_b: str,
) -> Dict[str, Any]:
    """Step 6: Retrieve top chunks safely with threshold gating before LLM."""
    results_a = vector_db.similarity_search_with_score(
        query=query,
        k=1,
        filter={"file_key": file_key_a},
    )
    results_b = vector_db.similarity_search_with_score(
        query=query,
        k=1,
        filter={"file_key": file_key_b},
    )

    best_a, score_a = _pick_retrieved_chunk(results_a)
    best_b, score_b = _pick_retrieved_chunk(results_b)

    if best_a is None and best_b is None:
        return {
            "error": "No grounded chunks above similarity threshold.",
            "analysis": "Không đủ dữ liệu để kết luận",
            "citation_a": None,
            "citation_b": None,
            "score_a": score_a,
            "score_b": score_b,
        }

    analysis = call_llm_compare(best_a, best_b)
    return {
        "analysis": analysis,
        "citation_a": (
            {
                "file": best_a["file"],
                "article": best_a["article"],
                "position": best_a.get("position"),
            }
            if best_a
            else None
        ),
        "citation_b": (
            {
                "file": best_b["file"],
                "article": best_b["article"],
                "position": best_b.get("position"),
            }
            if best_b
            else None
        ),
        "score_a": score_a,
        "score_b": score_b,
    }


def generate_report(
    aligned_pairs: List[Dict[str, Any]],
    vector_db: Chroma,
    file_a: str,
    file_b: str,
    file_key_a: str,
    file_key_b: str,
) -> Dict[str, Any]:
    """Step 8: Generate full report for non-identical aligned pairs."""
    report: Dict[str, Any] = {
        "file_a": file_a,
        "file_b": file_b,
        "total": len(aligned_pairs),
        "compared": 0,
        "skipped_identical": 0,
        "results": [],
        "metrics": {
            "change_type_counts": {
                "added": 0,
                "deleted": 0,
                "modified": 0,
            }
        },
    }

    for pair in aligned_pairs:
        chunk_a = pair.get("chunk_a")
        chunk_b = pair.get("chunk_b")

        text_a = (chunk_a or {}).get("text", "").strip()
        text_b = (chunk_b or {}).get("text", "").strip()

        if chunk_a and chunk_b and text_a == text_b:
            report["skipped_identical"] += 1
            continue

        if chunk_a and not chunk_b:
            change_type = "deleted"
        elif chunk_b and not chunk_a:
            change_type = "added"
        else:
            change_type = "modified"

        query = text_a or text_b or f"Dieu {pair['article']}"
        compared = safe_compare(
            query=query,
            vector_db=vector_db,
            file_key_a=file_key_a,
            file_key_b=file_key_b,
        )

        report["results"].append(
            {
                "article": pair["article"],
                "change_type": change_type,
                "analysis": compared["analysis"],
                "citation_a": compared.get("citation_a"),
                "citation_b": compared.get("citation_b"),
                "position_a": (chunk_a or {}).get("position"),
                "position_b": (chunk_b or {}).get("position"),
                "evidence_a": text_a[:500] if text_a else None,
                "evidence_b": text_b[:500] if text_b else None,
            }
        )
        report["metrics"]["change_type_counts"][change_type] += 1
        report["compared"] += 1

    os.makedirs(os.path.dirname(OUTPUT_REPORT_PATH), exist_ok=True)
    with open(OUTPUT_REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print("[Step 8] Report saved:", OUTPUT_REPORT_PATH)
    print(
        "[Summary] total=",
        report["total"],
        "compared=",
        report["compared"],
        "skipped_identical=",
        report["skipped_identical"],
    )
    return report


def run_pipeline(file_a_path: str, file_b_path: str, reindex: bool = False) -> Dict[str, Any]:
    validate_input_paths(file_a_path, file_b_path)
    file_a_name = os.path.basename(file_a_path)
    file_b_name = os.path.basename(file_b_path)
    file_a_key = _build_file_key(file_a_path)
    file_b_key = _build_file_key(file_b_path)

    print("[Step 1] Parse document (.pdf/.docx/.txt)...")
    parsed_a = parse_document(file_a_path)
    parsed_b = parse_document(file_b_path)

    print("[Step 2] Clean text...")
    clean_a = clean_text(parsed_a["raw_text"])
    clean_b = clean_text(parsed_b["raw_text"])

    print("[Step 3] Chunk by article...")
    chunks_a = chunk_by_article(
        clean_a,
        file_a_name,
        file_key=file_a_key,
        units=parsed_a["units"],
        unit_type=parsed_a["unit_type"],
    )
    chunks_b = chunk_by_article(
        clean_b,
        file_b_name,
        file_key=file_b_key,
        units=parsed_b["units"],
        unit_type=parsed_b["unit_type"],
    )

    print("[Step 4] Align pairs...")
    aligned_pairs = align_pairs(chunks_a, chunks_b)

    print("[Step 5] Embed and store in ChromaDB...")
    collection_name = _build_collection_name(file_a_path, file_b_path)
    vector_db = build_vector_db(aligned_pairs, collection_name=collection_name, reindex=reindex)

    print("[Step 6-8] Retrieve, compare, and generate report...")
    report = generate_report(
        aligned_pairs,
        vector_db,
        file_a_name,
        file_b_name,
        file_key_a=file_a_key,
        file_key_b=file_b_key,
    )
    return report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compare two legal PDF files with local RAG pipeline."
    )
    parser.add_argument("--file_a", required=True, help="Path to document A (.pdf/.docx/.txt)")
    parser.add_argument("--file_b", required=True, help="Path to document B (.pdf/.docx/.txt)")
    parser.add_argument(
        "--reindex",
        action="store_true",
        help="Force rebuild Chroma collection for this document pair.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_pipeline(args.file_a, args.file_b, reindex=args.reindex)


if __name__ == "__main__":
    main()

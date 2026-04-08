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
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.6"))
SIMILARITY_THRESHOLD_LARGE = float(os.getenv("SIMILARITY_THRESHOLD_LARGE", "0.55"))
EMBED_DEVICE = os.getenv("EMBED_DEVICE", "cpu")
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "64"))
EMBED_MAX_CHARS = int(os.getenv("EMBED_MAX_CHARS", "4000"))
QUERY_MAX_CHARS = int(os.getenv("QUERY_MAX_CHARS", "800"))
RETRIEVAL_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "3"))
LARGE_CHAR_THRESHOLD = int(os.getenv("LARGE_CHAR_THRESHOLD", "500000"))
LARGE_UNIT_THRESHOLD = int(os.getenv("LARGE_UNIT_THRESHOLD", "200"))


def _build_file_key(file_path: str) -> str:
    return hashlib.sha1(os.path.abspath(file_path).encode("utf-8")).hexdigest()[:12]
# Done

def validate_input_paths(file_a_path: str, file_b_path: str) -> None:
    for path in (file_a_path, file_b_path):
        if not os.path.exists(path):
            raise FileNotFoundError(f"Input file not found: {path}")
        if not os.path.isfile(path):
            raise ValueError(f"Input path is not a file: {path}")
# Done

def _normalize_whitespace(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()
# Done

def _split_text_for_embedding(text: str, max_chars: int) -> List[str]:
    if len(text) <= max_chars:
        return [text]

    parts: List[str] = []
    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    current: List[str] = []
    current_len = 0

    for p in paragraphs:
        if len(p) > max_chars:
            if current:
                parts.append("\n\n".join(current))
                current = []
                current_len = 0
            for i in range(0, len(p), max_chars):
                parts.append(p[i : i + max_chars])
            continue

        projected = current_len + len(p) + (2 if current else 0)
        if projected > max_chars and current:
            parts.append("\n\n".join(current))
            current = [p]
            current_len = len(p)
        else:
            current.append(p)
            current_len = projected

    if current:
        parts.append("\n\n".join(current))

    return parts if parts else [text[:max_chars]]
# Done

def parse_pdf_units(pdf_path: str) -> List[str]:
    pages: List[str] = []
    with fitz.open(pdf_path) as doc:
        for page in doc:
            pages.append(page.get_text("text") or "")
    non_empty_chars = sum(len(_normalize_whitespace(p)) for p in pages)
    if pages and non_empty_chars < len(pages) * 20:
        print(
            "[Step 1] Warning: PDF appears to have very little extractable text. "
            "It may be scanned and require OCR."
        )
    return pages
# Done

def parse_docx_units(docx_path: str) -> List[str]:
    doc = DocxReader(docx_path)
    return [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
# Done

def parse_txt_units(txt_path: str) -> List[str]:
    with open(txt_path, "r", encoding="utf-8") as f:
        data = f.read()
    chunks = [part.strip() for part in re.split(r"\n\s*\n", data) if part.strip()]
    return chunks if chunks else [data]
# Done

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
# Done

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
# Done

def clean_units(units: List[str]) -> List[str]:
    cleaned: List[str] = []
    for unit in units:
        normalized = clean_text(unit)
        if normalized:
            cleaned.append(normalized)
    return cleaned
# Done

def _locate_article_position(article_number: str, units: List[str], unit_type: str) -> Dict[str, Any]:
    article_pattern = re.compile(rf"\bĐiều\s+{re.escape(article_number)}\b", flags=re.IGNORECASE)
    for idx, unit in enumerate(units, start=1):
        if article_pattern.search(unit):
            return {"unit_type": unit_type, "unit_index": idx}
    return {"unit_type": unit_type, "unit_index": None}
# Done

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
#Done

def chunk_by_article_units(
    cleaned_units: List[str],
    filename: str,
    file_key: str,
    unit_type: str,
) -> List[Dict[str, Any]]:
    """Chunk by article while scanning unit-by-unit to reduce memory pressure on huge docs."""
    article_pattern = re.compile(r"(?im)^\s*Điều\s+(\d+)\s*([\.:-])?.*$")

    chunks: List[Dict[str, Any]] = []
    current_article: Optional[str] = None
    current_parts: List[str] = []
    current_position: Dict[str, Any] = {"unit_type": unit_type, "unit_index": None}

    def flush_current() -> None:
        nonlocal current_article, current_parts, current_position
        if current_article and current_parts:
            text = "\n".join(part for part in current_parts if part).strip()
            if text:
                chunks.append(
                    {
                        "file": filename,
                        "file_key": file_key,
                        "article": current_article,
                        "text": text,
                        "position": current_position,
                    }
                )
        current_article = None
        current_parts = []
        current_position = {"unit_type": unit_type, "unit_index": None}

    for unit_index, unit_text in enumerate(cleaned_units, start=1):
        matches = list(article_pattern.finditer(unit_text))

        if not matches:
            if current_article:
                current_parts.append(unit_text)
            continue

        prefix = unit_text[: matches[0].start()].strip()
        if prefix and current_article:
            current_parts.append(prefix)

        for i, match in enumerate(matches):
            article_number = match.group(1)
            start = match.start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(unit_text)
            piece = unit_text[start:end].strip()

            flush_current()
            current_article = article_number
            current_parts = [piece] if piece else []
            current_position = {"unit_type": unit_type, "unit_index": unit_index}

    flush_current()

    if chunks:
        return chunks

    merged = "\n\n".join(cleaned_units).strip()
    if not merged:
        return []
    return [
        {
            "file": filename,
            "file_key": file_key,
            "article": "0",
            "text": merged,
            "position": {"unit_type": unit_type, "unit_index": 1},
        }
    ]
# Done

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
# Done

def _build_collection_name(file_a_path: str, file_b_path: str) -> str:
    key = "|".join(sorted([os.path.abspath(file_a_path), os.path.abspath(file_b_path)]))
    digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]
    return f"{COLLECTION_PREFIX}_{digest}"
#Done

def build_vector_db(
    aligned_pairs: List[Dict[str, Any]],
    collection_name: str,
    reindex: bool,
) -> Chroma:
    """Step 5: Build or load Chroma vector DB with Vietnamese embeddings."""
    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": EMBED_DEVICE},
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
    text_cache: Dict[str, str] = {}
    for (_file_key, article), chunk in unique_chunks.items():
        split_parts = _split_text_for_embedding(chunk["text"], EMBED_MAX_CHARS)
        for part_idx, part_text in enumerate(split_parts, start=1):
            checksum = hashlib.sha1(
                f"{_file_key}|{article}|{part_idx}|{part_text}".encode("utf-8")
            ).hexdigest()
            if checksum in text_cache:
                continue
            text_cache[checksum] = part_text
            documents.append(
                Document(
                    page_content=part_text,
                    metadata={
                        "file": chunk["file"],
                        "file_key": chunk["file_key"],
                        "article": article,
                        "position_type": (chunk.get("position") or {}).get("unit_type", ""),
                        "position_index": int((chunk.get("position") or {}).get("unit_index") or 0),
                        "part_idx": part_idx,
                    },
                )
            )
            ids.append(f"{_file_key}:{article}:{part_idx}")

    if documents:
        total = len(documents)
        for i in range(0, total, BATCH_SIZE):
            batch_docs = documents[i : i + BATCH_SIZE]
            batch_ids = ids[i : i + BATCH_SIZE]
            vector_db.add_documents(documents=batch_docs, ids=batch_ids)
            done = min(i + BATCH_SIZE, total)
            print(f"[Step 5] Embedded {done}/{total} chunks...")
        print(f"[Step 5] Embedded and stored {total} chunks to ChromaDB.")
    else:
        print("[Step 5] No chunks available for embedding.")

    return vector_db
#Done


def _to_similarity_score(raw_score: float) -> float:
    """Convert distance-like score to similarity-like score in [0, 1]."""
    similarity = 1.0 - raw_score
    if similarity < 0:
        return 0.0
    if similarity > 1:
        return 1.0
    return similarity
# Done

def _pick_retrieved_chunk(
    results: List[Tuple[Document, float]],
    threshold: float,
) -> Tuple[Optional[Dict[str, Any]], Optional[float]]:
    if not results:
        return None, None

    best_doc: Optional[Document] = None
    best_score: Optional[float] = None
    for doc, raw_score in results:
        similarity_score = _to_similarity_score(raw_score)
        if best_score is None or similarity_score > best_score:
            best_score = similarity_score
            best_doc = doc

    if best_doc is None or best_score is None:
        return None, None

    if best_score < threshold:
        return None, best_score

    metadata = best_doc.metadata or {}
    return (
        {
            "file": str(metadata.get("file", "")),
            "article": str(metadata.get("article", "")),
            "text": best_doc.page_content,
            "position": {
                "unit_type": str(metadata.get("position_type", "")),
                "unit_index": int(metadata.get("position_index", 0)) or None,
            },
        },
        best_score,
    )
# Done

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
            "Khong the goi Local LLM. Chi xac nhan co khac biet trong noi dung Dieu khoan. "
            f"[Nguồn: {chunk_a['file']} | Điều {chunk_a['article']}] "
            f"[Nguồn: {chunk_b['file']} | Điều {chunk_b['article']}]"
        )
    return "Không đủ dữ liệu để kết luận"
# Done

def _enforce_brief_diff_only(analysis: str) -> str:
    text = re.sub(r"\s+", " ", (analysis or "")).strip()
    if not text:
        return "Không đủ dữ liệu để kết luận"

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    filtered = [
        s
        for s in sentences
        if not re.search(r"giống nhau|điểm giống|tương đồng", s, flags=re.IGNORECASE)
    ]

    picked = filtered if filtered else sentences
    brief = " ".join(picked[:3]).strip()
    if len(brief) > 420:
        brief = brief[:420].rsplit(" ", 1)[0].strip() + "..."

    brief = re.sub(r"\b\d+\.$", "", brief).strip()
    brief = re.sub(r"[:;,-]\s*$", "", brief).strip()

    return brief if brief else "Không đủ dữ liệu để kết luận"
# Done

def call_llm_compare(
    chunk_a: Optional[Dict[str, Any]], chunk_b: Optional[Dict[str, Any]]
) -> str:
    """Step 7: Build strict grounding prompt and call local ChatOllama model."""
    llm = ChatOllama(model="qwen2.5:7b-instruct-q8_0", temperature=0.1)

    system_message = (
        "Ban la tro ly phap ly. Quy tac bat buoc:\n"
        "1) Chi duoc tra loi dua tren 2 doan van ban da cung cap.\n"
        "2) Khong duoc su dung kien thuc ben ngoai.\n"
        "3) CHI neu diem khac nhau quan trong, KHONG neu diem giong nhau.\n"
        "4) Neu mot ben null, phai noi ro dieu khoan chi ton tai trong 1 van ban.\n"
        "5) Neu khong du thong tin, tra loi dung cau: Không đủ dữ liệu để kết luận.\n"
        "6) Tra loi toi da 3 cau, ngan gon, bang tieng Viet.\n"
        "7) Ket thuc bang dan chung theo mau [Nguồn: <file> | Điều <number>]."
    )

    context_a = chunk_a["text"] if chunk_a else "NULL"
    context_b = chunk_b["text"] if chunk_b else "NULL"

    user_message = (
        "Tom tat NGAN GON chi ve DIEM KHAC NHAU quan trong giua 2 dieu khoan sau.\n\n"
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
        content = response.content if isinstance(response.content, str) else str(response.content)
        return _enforce_brief_diff_only(content)
    except Exception as exc:
        print(f"[Step 7] Warning: cannot call Ollama ({exc}). Use fallback analysis.")
        return _fallback_analysis(chunk_a, chunk_b)
# Done

def safe_compare(
    query: str,
    vector_db: Chroma,
    file_key_a: str,
    file_key_b: str,
    similarity_threshold: float,
) -> Dict[str, Any]:
    """Step 6: Retrieve top chunks safely with threshold gating before LLM."""
    results_a = vector_db.similarity_search_with_score(
        query=query,
        k=RETRIEVAL_TOP_K,
        filter={"file_key": file_key_a},
    )
    results_b = vector_db.similarity_search_with_score(
        query=query,
        k=RETRIEVAL_TOP_K,
        filter={"file_key": file_key_b},
    )

    best_a, score_a = _pick_retrieved_chunk(results_a, similarity_threshold)
    best_b, score_b = _pick_retrieved_chunk(results_b, similarity_threshold)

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
#Done

def _short_query(article: str, text_a: str, text_b: str) -> str:
    base = text_a or text_b or f"Dieu {article}"
    if len(base) <= QUERY_MAX_CHARS:
        return base
    prefix = base[:QUERY_MAX_CHARS].strip()
    if article and article.isdigit() and f"Điều {article}" not in prefix:
        return f"Điều {article}\n{prefix}"
    return prefix
# Done
# Check trùng lặp ở pipeline.py và retriever.py

def _detect_mode(parsed_a: Dict[str, Any], parsed_b: Dict[str, Any], forced_mode: str) -> str:
    if forced_mode in {"small", "large"}:
        return forced_mode

    total_chars = len(parsed_a["raw_text"]) + len(parsed_b["raw_text"])
    total_units = len(parsed_a["units"]) + len(parsed_b["units"])
    if total_chars > LARGE_CHAR_THRESHOLD or total_units > LARGE_UNIT_THRESHOLD:
        return "large"
    return "small"
#Done

def generate_report(
    aligned_pairs: List[Dict[str, Any]],
    vector_db: Chroma,
    file_a: str,
    file_b: str,
    file_key_a: str,
    file_key_b: str,
    similarity_threshold: float,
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

        query = _short_query(pair["article"], text_a, text_b)
        compared = safe_compare(
            query=query,
            vector_db=vector_db,
            file_key_a=file_key_a,
            file_key_b=file_key_b,
            similarity_threshold=similarity_threshold,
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
                "evidence_a": text_a if text_a else None,
                "evidence_b": text_b if text_b else None,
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
#Done

def run_pipeline(
    file_a_path: str,
    file_b_path: str,
    reindex: bool = False,
    mode: str = "auto",
) -> Dict[str, Any]:
    validate_input_paths(file_a_path, file_b_path)
    file_a_name = os.path.basename(file_a_path)
    file_b_name = os.path.basename(file_b_path)
    file_a_key = _build_file_key(file_a_path)
    file_b_key = _build_file_key(file_b_path)

    print("[Step 1] Parse document (.pdf/.docx/.txt)...")
    parsed_a = parse_document(file_a_path)
    parsed_b = parse_document(file_b_path)

    detected_mode = _detect_mode(parsed_a, parsed_b, mode)
    print(
        "[Step 1] Mode:",
        detected_mode,
        f"(chars={len(parsed_a['raw_text']) + len(parsed_b['raw_text'])}, "
        f"units={len(parsed_a['units']) + len(parsed_b['units'])})",
    )

    print("[Step 2] Clean text...")
    if detected_mode == "large":
        cleaned_units_a = clean_units(parsed_a["units"])
        cleaned_units_b = clean_units(parsed_b["units"])
        clean_a = "\n\n".join(cleaned_units_a)
        clean_b = "\n\n".join(cleaned_units_b)

        print("[Step 3] Chunk by article (unit-stream mode)...")
        chunks_a = chunk_by_article_units(
            cleaned_units_a,
            file_a_name,
            file_key=file_a_key,
            unit_type=parsed_a["unit_type"],
        )
        chunks_b = chunk_by_article_units(
            cleaned_units_b,
            file_b_name,
            file_key=file_b_key,
            unit_type=parsed_b["unit_type"],
        )
        similarity_threshold = SIMILARITY_THRESHOLD_LARGE
    else:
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
        similarity_threshold = SIMILARITY_THRESHOLD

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
        similarity_threshold=similarity_threshold,
    )
    return report
# Done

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
    parser.add_argument(
        "--mode",
        choices=["small", "large", "auto"],
        default="auto",
        help="Document processing mode. Use auto to detect small/large by size heuristics.",
    )
    return parser.parse_args()
# Check

def main() -> None:
    args = parse_args()
    report = run_pipeline(args.file_a, args.file_b, reindex=args.reindex, mode=args.mode)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

from app.ai.parser import *
from app.ai.cleaner import *
from app.ai.chunker import *
from app.ai.embedding import *
from app.ai.retriever import *
from app.ai.config import *

def _build_file_key(file_path: str) -> str:
    return hashlib.sha1(os.path.abspath(file_path).encode("utf-8")).hexdigest()[:12]


def _build_collection_name(file_a_path: str, file_b_path: str) -> str:
    key = "|".join(sorted([os.path.abspath(file_a_path), os.path.abspath(file_b_path)]))
    digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]
    return f"{COLLECTION_PREFIX}_{digest}"


def _detect_mode(parsed_a: Dict[str, Any], parsed_b: Dict[str, Any], forced_mode: str) -> str:
    if forced_mode in {"small", "large"}:
        return forced_mode

    total_chars = len(parsed_a["raw_text"]) + len(parsed_b["raw_text"])
    total_units = len(parsed_a["units"]) + len(parsed_b["units"])
    if total_chars > LARGE_CHAR_THRESHOLD or total_units > LARGE_UNIT_THRESHOLD:
        return "large"
    return "small"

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


def _short_query(article: str, text_a: str, text_b: str) -> str:
    base = text_a or text_b or f"Dieu {article}"
    if len(base) <= QUERY_MAX_CHARS:
        return base
    prefix = base[:QUERY_MAX_CHARS].strip()
    if article and article.isdigit() and f"Điều {article}" not in prefix:
        return f"Điều {article}\n{prefix}"
    return prefix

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
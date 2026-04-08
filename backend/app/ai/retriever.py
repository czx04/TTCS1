from app.ai.config import *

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
    print("DEBUG score_a:", score_a)
    print("DEBUG score_b:", score_b)
    print("DEBUG best_a:", best_a)
    print("DEBUG best_b:", best_b)

    if best_a and not best_b:
        return {
            "analysis": f"Điều khoản chỉ tồn tại trong văn bản A. [Nguồn: {best_a['file']} | Điều {best_a['article']}]",
            "citation_a": {
                "file": best_a["file"],
                "article": best_a["article"],
                "position": best_a.get("position"),
            },
            "citation_b": None,
            "score_a": score_a,
            "score_b": score_b,
        }

    if best_b and not best_a:
        return {
            "analysis": f"Điều khoản chỉ tồn tại trong văn bản B. [Nguồn: {best_b['file']} | Điều {best_b['article']}]",
            "citation_a": None,
            "citation_b": {
                "file": best_b["file"],
                "article": best_b["article"],
                "position": best_b.get("position"),
            },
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

def _to_similarity_score(raw_score: float) -> float:
    """Convert distance-like score to similarity-like score in [0, 1]."""
    similarity = 1.0 - raw_score
    if similarity < 0:
        return 0.0
    if similarity > 1:
        return 1.0
    return similarity

def _short_query(article: str, text_a: str, text_b: str) -> str:
    base = text_a or text_b or f"Dieu {article}"
    if len(base) <= QUERY_MAX_CHARS:
        return base
    prefix = base[:QUERY_MAX_CHARS].strip()
    if article and article.isdigit() and f"Điều {article}" not in prefix:
        return f"Điều {article}\n{prefix}"
    return prefix

def call_llm_compare(
    chunk_a: Optional[Dict[str, Any]], chunk_b: Optional[Dict[str, Any]]
) -> str:
    """Step 7: Build strict grounding prompt and call local ChatOllama model."""
    llm = ChatOllama(model="qwen2.5:7b-instruct-q8_0", base_url="http://localhost:11434", temperature=0.1)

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

def _fallback_analysis(chunk_a: Optional[Dict[str, Any]], chunk_b: Optional[Dict[str, Any]]) -> str:
    if chunk_a and not chunk_b:
        return (
            f"Đieu khoan chi ton tai trong van ban A. "
            f"[Nguồn: {chunk_a['file']} | Điều {chunk_a['article']}]"
        )
    if chunk_b and not chunk_a:
        return (
            f"Đieu khoan chi ton tai trong van ban B. "
            f"[Nguồn: {chunk_b['file']} | Điều {chunk_b['article']}]"
        )
    if chunk_a and chunk_b:
        return (
            "Khong the goi Local LLM. Chi xac nhan co khac biet trong noi dung dieu khoan. "
            f"[Nguồn: {chunk_a['file']} | Điều {chunk_a['article']}] "
            f"[Nguồn: {chunk_b['file']} | Điều {chunk_b['article']}]"
        )
    return "Không đủ dữ liệu để kết luận"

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


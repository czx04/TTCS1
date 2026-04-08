from app.ai.config import *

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
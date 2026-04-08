from app.ai.config import *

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

def clean_units(units: List[str]) -> List[str]:
    cleaned: List[str] = []
    for unit in units:
        normalized = clean_text(unit)
        if normalized:
            cleaned.append(normalized)
    return cleaned

def _normalize_whitespace(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()

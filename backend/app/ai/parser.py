from app.ai.config import *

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

def _normalize_whitespace(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()

def validate_input_paths(file_a_path: str, file_b_path: str) -> None:
    for path in (file_a_path, file_b_path):
        if not os.path.exists(path):
            raise FileNotFoundError(f"Input file not found: {path}")
        if not os.path.isfile(path):
            raise ValueError(f"Input path is not a file: {path}")

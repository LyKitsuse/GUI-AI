import fitz
from docx import Document
from pptx import Presentation
from pathlib import Path


def load_document(path: str):
    path = Path(path)

    suffix = path.suffix.lower()

    if suffix == ".pdf":
        return load_pdf(path)

    elif suffix == ".docx":
        return load_docx(path)

    elif suffix == ".pptx":
        return load_pptx(path)

    elif suffix in [".txt", ".md"]:
        return path.read_text(encoding="utf-8")

    else:
        raise ValueError(f"Unsupported file type: {suffix}")


def load_pdf(path):
    doc = fitz.open(path)

    text = ""

    for page in doc:
        text += page.get_text()

    return text


def load_docx(path):
    doc = Document(path)

    return "\n".join(
        p.text for p in doc.paragraphs
    )


def load_pptx(path):
    prs = Presentation(path)

    slides = []

    for slide in prs.slides:

        for shape in slide.shapes:

            if hasattr(shape, "text"):
                slides.append(shape.text)

    return "\n".join(slides)

from pathlib import Path
from pypdf import PdfReader
from docx import Document
from PIL import Image
import pytesseract
import pypdfium2 as pdfium


# Windows Tesseract configuration
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


# Extract text from an image
def extract_image_text(image):
    return pytesseract.image_to_string(
        image.convert("RGB"),
        lang="eng",
        timeout=60
    ).strip()


# Extract text from PDF, with OCR fallback
def extract_pdf_text(file_path):
    reader = PdfReader(file_path)
    extracted_pages = []
    pdf = None

    try:
        for index, page in enumerate(reader.pages):
            text = page.extract_text() or ""

            # Use OCR when embedded text is unavailable
            if not text.strip():
                if pdf is None:
                    pdf = pdfium.PdfDocument(str(file_path))

                pdf_page = pdf[index]

                try:
                    bitmap = pdf_page.render(scale=2.5)

                    try:
                        image = bitmap.to_pil().copy()
                        text = extract_image_text(image)
                    finally:
                        bitmap.close()
                finally:
                    pdf_page.close()

            extracted_pages.append(text)

        return "\n".join(extracted_pages).strip()

    finally:
        if pdf is not None:
            pdf.close()


# Extract text according to file type
def extract_text(file_path):
    path = Path(file_path)
    extension = path.suffix.lower()

    if extension == ".pdf":
        return extract_pdf_text(path)

    elif extension == ".docx":
        document = Document(path)

        return "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
        ).strip()

    elif extension in {".png", ".jpg", ".jpeg"}:
        with Image.open(path) as image:
            return extract_image_text(image)

    raise ValueError("Unsupported document format")


# Automatic document classification
def classify_document(text):
    text = text.lower()

    categories = {
        "Resume": [
            "education", "skills", "experience",
            "certification", "career objective"
        ],
        "Invoice": [
            "invoice", "payment", "billing",
            "total amount", "tax"
        ],
        "Legal": [
            "agreement", "contract", "clause",
            "legal", "jurisdiction"
        ],
        "Academic": [
            "university", "research", "semester",
            "assignment", "examination", "question paper",
            "marks", "subject"
        ],
        "Business": [
            "revenue", "profit", "business",
            "financial", "strategy"
        ],
        "Technical": [
            "software", "architecture", "database",
            "programming", "algorithm"
        ]
    }

    scores = {
        category: sum(
            keyword in text
            for keyword in keywords
        )
        for category, keywords in categories.items()
    }

    best_category = max(scores, key=scores.get)

    if scores[best_category] == 0:
        return "General"

    return best_category


# Main document processing function
def process_document(file_path):
    text = extract_text(file_path).strip()

    if not text:
        category = "No Extractable Text"
    else:
        category = classify_document(text)

    return {
        "category": category,
        "word_count": len(text.split()),
        "character_count": len(text),
        "extracted_text": text,
        "status": "processed"
    }

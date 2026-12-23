import io
import os
import pdfplumber
import pytesseract
from PIL import Image

if os.name == "nt":
    pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def _extract_layout_from_pdf(pdf_bytes: bytes) -> str:
    """
    pdfplumber ka use karke PDF se exact table aur layout text nikalta hai.
    Columns cut na hon aur rows mix na hon, iske liye layout=True aur pipe '|' separator use kiya hai.
    """
    full_extracted_content = []

    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page_idx, page in enumerate(pdf.pages, start=1):
            page_output = [f"--- PAGE {page_idx} ---"]

            raw_text = page.extract_text(
                layout=True,
                x_tolerance=2,
                y_tolerance=3
            ) or ""

            table_settings = {
                "vertical_strategy": "text",
                "horizontal_strategy": "text",
                "snap_tolerance": 4,
                "join_tolerance": 3,
                "text_x_tolerance": 2,
            }
            tables = page.extract_tables(table_settings=table_settings)

            page_output.append("[PAGE TEXT WITH ALIGNMENT]:")
            page_output.append(raw_text)

            if tables:
                page_output.append("\n[DETECTED TABLES (PIPE SEPARATED)]:")
                for t_idx, table in enumerate(tables, start=1):
                    page_output.append(f"Table {t_idx}:")
                    for row in table:
                        clean_row = [
                            (cell.replace("\n", " ").strip() if cell else "")
                            for cell in row
                        ]
                        if any(clean_row):
                            page_output.append(" | ".join(clean_row))

            full_extracted_content.append("\n".join(page_output))

    return "\n\n".join(full_extracted_content).strip()


def _extract_from_image_fallback(image_bytes: bytes) -> str:
    """
    Image files (JPG/PNG/WEBP) ke liye local Tesseract OCR fallback.
    """
    image = Image.open(io.BytesIO(image_bytes))
    return pytesseract.image_to_string(image, config="--psm 6").strip()


def extract_text_from_file(file_bytes: bytes, content_type: str) -> str:
    """
    Main OCR Function:
    Sirf file se saaf-suthra text/table nikal kar string return karta hai.
    """
    extracted_text = ""

    if content_type == "application/pdf":
        extracted_text = _extract_layout_from_pdf(file_bytes)

        if len(extracted_text.replace("-", "").strip()) < 30:
            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                ocr_pages = []
                for page in pdf.pages:
                    pil_img = page.to_image(resolution=300).original
                    ocr_pages.append(pytesseract.image_to_string(pil_img, config="--psm 6"))
                extracted_text = "\n".join(ocr_pages).strip()

    elif content_type.startswith("image/"):
        extracted_text = _extract_from_image_fallback(file_bytes)
    else:
        raise ValueError(f"Unsupported file type: {content_type}. Sirf PDF ya Image upload karein.")

    if not extracted_text:
        raise ValueError("Document se koi text extract nahi ho paya.")

    return extracted_text

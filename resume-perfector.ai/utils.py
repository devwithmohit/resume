import os
import io
import tempfile
import logging
from datetime import datetime

from dotenv import load_dotenv
from fpdf import FPDF
from fpdf.errors import FPDFException
from google import genai
from docx import Document
import pytesseract
import streamlit as st
from pdf2image import convert_from_bytes
from PyPDF2 import PdfReader

# Load environment variables once at startup.
load_dotenv()

DEFAULT_MODEL_NAME = "models/gemini-2.5-flash"
_client = None

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def _get_client():
    global _client
    if _client is None:
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError(
                "Missing GOOGLE_API_KEY. Please configure your environment."
            )
        _client = genai.Client(api_key=api_key)
    return _client


def _resolve_model_name():
    return os.getenv("GEMINI_MODEL", DEFAULT_MODEL_NAME)


def _set_pdf_font(pdf):
    # Prefer Unicode-capable fonts from common OS locations.
    font_candidates = [
        os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts", "arial.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/Library/Fonts/Arial Unicode.ttf",
    ]

    for font_path in font_candidates:
        if os.path.exists(font_path):
            pdf.add_font("Body", "", font_path)
            pdf.set_font("Body", size=11)
            return

    # Fallback if a Unicode font cannot be found in common paths.
    pdf.set_font("Helvetica", size=11)


@st.cache_data(show_spinner=False)
def SendRequest(input_text, pdf_content, prompt):
    combined_prompt = f"""
Job Description:
{input_text}

Resume Content:
{pdf_content}

Task:
{prompt}
"""

    try:
        logger.info(
            "Sending model request | model=%s | jd_len=%d | resume_len=%d",
            _resolve_model_name(),
            len(input_text or ""),
            len(pdf_content or ""),
        )
        response = _get_client().models.generate_content(
            model=_resolve_model_name(), contents=combined_prompt
        )
        logger.info("Model request succeeded")
        return response.text
    except Exception as error:
        logger.exception("Model request failed")
        return (
            "Unable to generate a response right now. "
            "Please verify your API key, model access, and try again. "
            f"Details: {error}"
        )


def ExtractPDF(file):
    pdf = PdfReader(io.BytesIO(file.getvalue()))
    text = ""
    for page in pdf.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text


def ExtractDOCX(file):
    document = Document(io.BytesIO(file.getvalue()))
    return "\n".join(p.text for p in document.paragraphs if p.text.strip())


def _extract_text_from_pdf_with_ocr_fallback(file):
    file_bytes = file.getvalue()
    machine_text = ExtractPDF(file)

    if len(machine_text.strip()) >= 50:
        logger.info("PDF text extraction succeeded without OCR")
        return machine_text, None

    try:
        logger.warning("Low PDF text detected, attempting OCR fallback")
        images = convert_from_bytes(file_bytes)
        ocr_text = "\n".join(pytesseract.image_to_string(image) for image in images)
        if len(ocr_text.strip()) >= 50:
            logger.info("OCR fallback succeeded")
            return (
                ocr_text,
                "Detected a scanned/image-based PDF. OCR was used and results may be less accurate.",
            )
    except Exception:
        logger.exception("OCR fallback failed")
        pass

    return (
        machine_text,
        "Very little text was extracted from this PDF. Try uploading a text-based PDF or DOCX for better accuracy.",
    )


def ExtractResumeText(file):
    filename = file.name.lower()
    if filename.endswith(".docx"):
        docx_text = ExtractDOCX(file)
        if len(docx_text.strip()) < 50:
            return (
                docx_text,
                "Very little text was extracted from this DOCX. Please verify the document content.",
            )
        return docx_text, None

    return _extract_text_from_pdf_with_ocr_fallback(file)


def _split_long_tokens_for_pdf(pdf, text, max_width):
    tokens = []
    for token in text.split(" "):
        if not token:
            tokens.append(token)
            continue

        if pdf.get_string_width(token) <= max_width:
            tokens.append(token)
            continue

        chunk = ""
        for char in token:
            if pdf.get_string_width(chunk + char) <= max_width:
                chunk += char
            else:
                if chunk:
                    tokens.append(chunk)
                chunk = char
        if chunk:
            tokens.append(chunk)

    return " ".join(tokens)


def _safe_multicell(pdf, line_height, text):
    effective_width = pdf.w - pdf.l_margin - pdf.r_margin
    try:
        pdf.multi_cell(
            0,
            line_height,
            text,
            align="L",
            new_x="LMARGIN",
            new_y="NEXT",
        )
    except FPDFException:
        normalized = _split_long_tokens_for_pdf(pdf, text, effective_width)
        pdf.multi_cell(
            0,
            line_height,
            normalized,
            align="L",
            new_x="LMARGIN",
            new_y="NEXT",
        )


def CreatePDF(text, input_filename):
    try:
        logger.info("Creating PDF document | source_name=%s", input_filename)
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.set_margins(18, 18, 18)
        _set_pdf_font(pdf)
        pdf.set_text_color(20, 20, 20)

        pdf.set_font_size(14)
        pdf.cell(0, 10, "Generated Document", new_x="LMARGIN", new_y="NEXT", align="L")
        pdf.ln(1)
        pdf.set_font_size(11)

        for line in text.split("\n"):
            cleaned_line = line.rstrip()
            if cleaned_line.startswith("#"):
                pdf.set_font_size(12)
                _safe_multicell(pdf, 8, cleaned_line.lstrip("#").strip())
                pdf.set_font_size(11)
            elif cleaned_line:
                _safe_multicell(pdf, 7, cleaned_line)
            else:
                pdf.ln(2)

        timestamp = datetime.now().strftime("%d%m%Y-%H%M%S")
        download_name = f"{input_filename}_Optimized_{timestamp}.pdf"

        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
            temp_path = temp_file.name

        pdf.output(temp_path)
        logger.info("PDF generation succeeded | temp_path=%s", temp_path)
        return temp_path, download_name
    except Exception:
        logger.exception("PDF generation failed")
        return None

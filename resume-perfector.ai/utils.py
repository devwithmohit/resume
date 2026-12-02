import io
import logging
import os
import shutil
import tempfile
import time
from datetime import datetime

import pytesseract
import streamlit as st
from docx import Document
from dotenv import load_dotenv
from fpdf import FPDF
from fpdf.errors import FPDFException
from google import genai
from pdf2image import convert_from_bytes
from PyPDF2 import PdfReader

# Load environment variables once at startup.
load_dotenv()

DEFAULT_MODEL_NAME = "models/gemini-2.5-flash"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_PDF_PAGES = 15
MAX_OCR_PAGES = 5
REQUEST_TIMEOUT_SECONDS = 60
MAX_RETRY_ATTEMPTS = 3

_client = None

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


class GeminiServiceError(RuntimeError):
    """Raised when a Gemini API call fails or returns an invalid/empty response."""


class DocumentExtractionError(ValueError):
    """Raised when an uploaded resume violates size/page limits or cannot be parsed."""


def _get_config_value(key, default=None):
    env_val = os.getenv(key)
    if env_val:
        return env_val
    try:
        if key in st.secrets:
            secret_val = st.secrets[key]
            if secret_val:
                return str(secret_val)
    except Exception:
        # st.secrets raises FileNotFoundError / StreamlitSecretNotFoundError when secrets.toml is absent.
        pass
    return default


def _get_client():
    global _client
    api_key = _get_config_value("GOOGLE_API_KEY")
    if not api_key or api_key == "your_api_key_here":
        raise GeminiServiceError(
            "Missing GOOGLE_API_KEY. Configure it in .env, environment variables, or Streamlit secrets."
        )
    if _client is None:
        try:
            _client = genai.Client(
                api_key=api_key,
                http_options={"timeout": REQUEST_TIMEOUT_SECONDS * 1000},
            )
        except TypeError:
            _client = genai.Client(api_key=api_key)
    return _client


def _resolve_model_name():
    return _get_config_value("GEMINI_MODEL", DEFAULT_MODEL_NAME) or DEFAULT_MODEL_NAME


def _is_transient_error(error):
    msg = str(error).lower()
    transient_markers = (
        "429",
        "503",
        "504",
        "rate limit",
        "resource exhausted",
        "resource_exhausted",
        "service unavailable",
        "temporarily unavailable",
        "timeout",
        "timed out",
        "connection reset",
    )
    return isinstance(error, (TimeoutError, ConnectionError)) or any(
        marker in msg for marker in transient_markers
    )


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


def _call_gemini_with_retry(model_name, combined_prompt):
    client = _get_client()
    last_error = None

    for attempt in range(1, MAX_RETRY_ATTEMPTS + 1):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=combined_prompt,
            )
            text = getattr(response, "text", None)
            if not text or not str(text).strip():
                raise GeminiServiceError(
                    "Gemini returned an empty response. Please try again."
                )
            return str(text)
        except GeminiServiceError:
            raise
        except Exception as error:
            last_error = error
            if _is_transient_error(error) and attempt < MAX_RETRY_ATTEMPTS:
                backoff = 2 ** (attempt - 1)
                logger.warning(
                    "Transient Gemini error on attempt %d/%d; retrying in %ds: %s",
                    attempt,
                    MAX_RETRY_ATTEMPTS,
                    backoff,
                    error,
                )
                time.sleep(backoff)
                continue
            break

    logger.exception("Model request failed")
    raise GeminiServiceError(
        "Unable to generate a response from Gemini right now. "
        f"Details: {last_error}"
    ) from last_error


@st.cache_data(ttl=3600, show_spinner=False)
def _cached_generate_content(model_name, input_text, pdf_content, prompt):
    combined_prompt = f"""
Job Description:
{input_text}

Resume Content:
{pdf_content}

Task:
{prompt}
"""
    logger.info(
        "Sending model request | model=%s | jd_len=%d | resume_len=%d",
        model_name,
        len(input_text or ""),
        len(pdf_content or ""),
    )
    text = _call_gemini_with_retry(model_name, combined_prompt)
    logger.info("Model request succeeded")
    return text


def generate_ai_response(input_text, pdf_content, prompt):
    model_name = _resolve_model_name()
    return _cached_generate_content(
        model_name,
        input_text or "",
        pdf_content or "",
        prompt or "",
    )


def SendRequest(input_text, pdf_content, prompt):
    return generate_ai_response(input_text, pdf_content, prompt)


def ExtractPDF(file):
    pdf = PdfReader(io.BytesIO(file.getvalue()))
    if len(pdf.pages) > MAX_PDF_PAGES:
        raise DocumentExtractionError(
            f"PDF has {len(pdf.pages)} pages, which exceeds the {MAX_PDF_PAGES}-page limit."
        )
    text = ""
    for page in pdf.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text


def ExtractDOCX(file):
    document = Document(io.BytesIO(file.getvalue()))
    chunks = [p.text.strip() for p in document.paragraphs if p.text and p.text.strip()]

    for table in document.tables:
        for row in table.rows:
            seen_cells = set()
            row_cells = []
            for cell in row.cells:
                cell_id = id(cell._tc)
                if cell_id in seen_cells:
                    continue
                seen_cells.add(cell_id)
                cell_text = " ".join(
                    part.strip() for part in cell.text.splitlines() if part.strip()
                )
                if cell_text:
                    row_cells.append(cell_text)
            if row_cells:
                chunks.append(" | ".join(row_cells))

    return "\n".join(chunks)


def _extract_text_from_pdf_with_ocr_fallback(file):
    file_bytes = file.getvalue()
    machine_text = ExtractPDF(file)

    if len(machine_text.strip()) >= 50:
        logger.info("PDF text extraction succeeded without OCR")
        return machine_text, None

    if shutil.which("tesseract") is None or shutil.which("pdftoppm") is None:
        logger.warning("OCR binaries (tesseract/pdftoppm) not available")
        return (
            machine_text,
            "Scanned/low-text PDF detected, but system OCR binaries (tesseract/poppler) are unavailable. "
            "Upload a text-based PDF or DOCX for best results.",
        )

    try:
        logger.warning("Low PDF text detected, attempting OCR fallback")
        pdf_reader = PdfReader(io.BytesIO(file_bytes))
        total_pages = len(pdf_reader.pages)
        images = convert_from_bytes(
            file_bytes,
            first_page=1,
            last_page=min(total_pages, MAX_OCR_PAGES),
        )
        ocr_text = "\n".join(pytesseract.image_to_string(image) for image in images)
        if len(ocr_text.strip()) >= 50:
            logger.info("OCR fallback succeeded")
            msg = "Detected a scanned/image-based PDF. OCR was used and results may be less accurate."
            if total_pages > MAX_OCR_PAGES:
                msg += f" Only the first {MAX_OCR_PAGES} pages were processed."
            return ocr_text, msg
    except Exception:
        logger.exception("OCR fallback failed")

    return (
        machine_text,
        "Very little text was extracted from this PDF. Try uploading a text-based PDF or DOCX for better accuracy.",
    )


def ExtractResumeText(file):
    file_bytes = file.getvalue()
    if len(file_bytes) > MAX_UPLOAD_BYTES:
        raise DocumentExtractionError(
            f"Uploaded file is {len(file_bytes) / (1024 * 1024):.1f} MB, which exceeds the 10 MB limit."
        )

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


def create_pdf_bytes(text, input_filename):
    try:
        logger.info("Creating PDF bytes | source_name=%s", input_filename)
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

        for line in (text or "").split("\n"):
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
        raw_output = pdf.output()
        pdf_bytes = bytes(raw_output) if isinstance(raw_output, (bytes, bytearray)) else str(raw_output).encode("latin-1")
        logger.info("PDF byte generation succeeded | filename=%s", download_name)
        return pdf_bytes, download_name
    except Exception:
        logger.exception("PDF generation failed")
        return None


def CreatePDF(text, input_filename):
    result = create_pdf_bytes(text, input_filename)
    if not result:
        return None
    pdf_bytes, download_name = result
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
        temp_file.write(pdf_bytes)
        temp_path = temp_file.name
    return temp_path, download_name

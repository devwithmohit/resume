import io
import os
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
import utils
from docx import Document
from fpdf import FPDF


class _FakeUpload:
    def __init__(self, name, data: bytes):
        self.name = name
        self._data = data

    def getvalue(self):
        return self._data


def _make_pdf_bytes(text_pages):
    pdf = FPDF()
    pdf.set_font("Helvetica", size=12)
    for page_text in text_pages:
        pdf.add_page()
        if page_text:
            pdf.multi_cell(0, 10, page_text)
    raw = pdf.output()
    return bytes(raw) if isinstance(raw, (bytes, bytearray)) else str(raw).encode("latin-1")


def test_extract_docx_paragraphs_and_tables():
    doc = Document()
    doc.add_paragraph("Jane Doe - AI Engineer")
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Python"
    table.cell(0, 1).text = "PyTorch"
    # Merged cells in row 1 should not duplicate text
    merged = table.cell(1, 0).merge(table.cell(1, 1))
    merged.text = "AWS Certified"

    buf = io.BytesIO()
    doc.save(buf)
    extracted = utils.ExtractDOCX(_FakeUpload("resume.docx", buf.getvalue()))
    assert "Jane Doe - AI Engineer" in extracted
    assert "Python | PyTorch" in extracted
    assert extracted.count("AWS Certified") == 1


def test_extract_pdf_and_ocr_fallback(monkeypatch):
    long_text = "Experienced Python and Machine Learning Engineer with PyTorch and SQL skills."
    pdf_bytes = _make_pdf_bytes([long_text])
    text, msg = utils.ExtractResumeText(_FakeUpload("resume.pdf", pdf_bytes))
    assert "Machine Learning Engineer" in text
    assert msg is None

    # Low-text PDF triggers OCR fallback
    blank_pdf = _make_pdf_bytes([""])
    monkeypatch.setattr(utils.shutil, "which", lambda cmd: f"/usr/bin/{cmd}")
    monkeypatch.setattr(utils, "convert_from_bytes", lambda *args, **kwargs: ["img1"])
    monkeypatch.setattr(
        utils.pytesseract,
        "image_to_string",
        lambda img: "Scanned resume text with Python, FastAPI, Docker, and Kubernetes experience.",
    )
    ocr_text, ocr_msg = utils.ExtractResumeText(_FakeUpload("scanned.pdf", blank_pdf))
    assert "FastAPI" in ocr_text
    assert "OCR was used" in ocr_msg


def test_extract_resume_rejects_oversize_and_too_many_pages():
    oversize = _FakeUpload("big.pdf", b"x" * (utils.MAX_UPLOAD_BYTES + 1))
    with pytest.raises(utils.DocumentExtractionError, match="10 MB"):
        utils.ExtractResumeText(oversize)

    many_pages_pdf = _make_pdf_bytes(["Page content"] * (utils.MAX_PDF_PAGES + 1))
    with pytest.raises(utils.DocumentExtractionError, match="exceeds"):
        utils.ExtractPDF(_FakeUpload("long.pdf", many_pages_pdf))


def test_create_pdf_bytes_and_file():
    pdf_bytes, name = utils.create_pdf_bytes("# Summary\nPython developer", "alice")
    assert pdf_bytes.startswith(b"%PDF-")
    assert name.startswith("alice_Optimized_") and name.endswith(".pdf")

    path, file_name = utils.CreatePDF("# Summary\nPython developer", "alice")
    try:
        assert os.path.exists(path)
        assert file_name.endswith(".pdf")
    finally:
        if os.path.exists(path):
            os.remove(path)


def test_send_request_retries_and_raises_typed_error(monkeypatch):
    utils._cached_generate_content.clear()
    monkeypatch.setattr(utils, "_client", None)
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")
    monkeypatch.setattr(utils.time, "sleep", lambda _: None)

    call_count = {"n": 0}

    def _flaky_generate(model, contents):
        call_count["n"] += 1
        if call_count["n"] == 1:
            raise RuntimeError("429 Resource Exhausted")
        return SimpleNamespace(text="Valid AI response")

    fake_client = SimpleNamespace(models=SimpleNamespace(generate_content=_flaky_generate))
    monkeypatch.setattr(utils, "_get_client", lambda: fake_client)

    result = utils.SendRequest("JD text", "Resume text", "Analyze")
    assert result == "Valid AI response"
    assert call_count["n"] == 2

    # Empty response raises GeminiServiceError and is not cached
    utils._cached_generate_content.clear()
    empty_client = SimpleNamespace(
        models=SimpleNamespace(generate_content=lambda model, contents: SimpleNamespace(text="   "))
    )
    monkeypatch.setattr(utils, "_get_client", lambda: empty_client)
    with pytest.raises(utils.GeminiServiceError, match="empty"):
        utils.SendRequest("JD text", "Resume text", "Analyze empty")

    # Missing API key raises GeminiServiceError
    utils._cached_generate_content.clear()
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setattr(utils, "_get_client", MagicMock(side_effect=utils.GeminiServiceError("Missing GOOGLE_API_KEY")))
    with pytest.raises(utils.GeminiServiceError, match="GOOGLE_API_KEY"):
        utils.SendRequest("JD text", "Resume text", "Analyze missing key")

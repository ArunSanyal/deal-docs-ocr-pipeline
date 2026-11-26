import base64
import shutil
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

from deal_docs import ocr

DEAL_DIR = Path(__file__).resolve().parents[1] / "sample_data" / "deals" / "90001"
TERM_SHEET = DEAL_DIR / "90001 Example Robotics Series A - Term Sheet.pdf"
TERM_SHEET_PAGES = 2
SAMPLE_PDFS = 3
HAS_POPPLER = bool(shutil.which("pdftoppm") or ocr.poppler_path_from_env())


class FakeLLM:
    """Stands in for the real model: records calls and returns canned text."""

    def __init__(self, fail_on_call: int | None = None) -> None:
        self.calls = 0
        self.fail_on_call = fail_on_call

    def invoke(self, messages):
        self.calls += 1
        image_part = messages[1].content[0]
        assert image_part["image_url"]["url"].startswith("data:image/png;base64,")
        if self.calls == self.fail_on_call:
            raise ConnectionError("simulated network failure")
        return SimpleNamespace(content=f"  text {self.calls}  ")


def test_image_to_base64_png_is_grayscale_png():
    b64 = ocr.image_to_base64_png(Image.new("RGB", (4, 4), "red"))
    raw = base64.b64decode(b64)
    assert raw.startswith(b"\x89PNG")
    assert Image.open(BytesIO(raw)).mode == "L"


def test_ocr_page_rejects_non_text():
    class Bad:
        def invoke(self, _):
            return SimpleNamespace(content=[{"type": "text"}])

    with pytest.raises(ocr.OcrError):
        ocr.ocr_page(Bad(), "AAAA")


def test_settings_require_api_key(monkeypatch):
    monkeypatch.delenv("LITELLM_API_KEY", raising=False)
    with pytest.raises(ocr.OcrError, match="LITELLM_API_KEY"):
        ocr.LlmSettings.from_env()


def test_settings_defaults(monkeypatch):
    monkeypatch.setenv("LITELLM_API_KEY", "dummy")
    monkeypatch.delenv("OCR_MODEL", raising=False)
    monkeypatch.delenv("LITELLM_BASE_URL", raising=False)
    s = ocr.LlmSettings.from_env()
    assert (s.model, s.base_url) == (ocr.DEFAULT_MODEL, None)


def test_pages_keep_order_and_headers(monkeypatch, tmp_path):
    """Each fake page has its own shade, so the model must see them in page order."""
    monkeypatch.setattr(ocr, "pdfinfo_from_path", lambda *a, **k: {"Pages": 3})
    monkeypatch.setattr(
        ocr,
        "convert_from_path",
        lambda path, dpi, first_page, last_page, poppler_path: [
            Image.new("RGB", (2, 2), (first_page * 50,) * 3)
        ],
    )
    shades = []

    class ShadeLLM:
        def invoke(self, messages):
            raw = base64.b64decode(messages[1].content[0]["image_url"]["url"].split(",", 1)[1])
            shades.append(Image.open(BytesIO(raw)).getpixel((0, 0)))
            return SimpleNamespace(content=f"page {len(shades)}")

    pdf = tmp_path / "x.pdf"
    text = ocr.extract_text_from_pdf(pdf, ShadeLLM())
    assert shades == [50, 100, 150]
    assert text == (
        "File Name: x.pdf\nPage Number: 1\npage 1\n\n"
        "File Name: x.pdf\nPage Number: 2\npage 2\n\n"
        "File Name: x.pdf\nPage Number: 3\npage 3"
    )


def test_failed_model_call_names_file_and_page_and_writes_nothing(monkeypatch, tmp_path):
    deal = tmp_path / "deal"
    deal.mkdir()
    (deal / "a.pdf").write_bytes(b"%PDF")
    (deal / "b.pdf").write_bytes(b"%PDF")
    monkeypatch.setattr(ocr, "pdf_to_base64_images", lambda path, **kwargs: ["AA", "AA"])
    out_dir = tmp_path / "out"

    # Calls 1-2 are a.pdf pages 1-2; call 4 is b.pdf page 2.
    with pytest.raises(ocr.OcrError, match=r"b\.pdf page 2.*simulated network failure"):
        ocr.process_deal_folder(deal, out_dir, FakeLLM(fail_on_call=4))
    assert not (out_dir / "deal.txt").exists()


def test_missing_deal_folder_has_clear_error(tmp_path):
    with pytest.raises(ocr.OcrError, match="Deal folder not found"):
        ocr.process_deal_folder(tmp_path / "nope", tmp_path / "out", FakeLLM())


def test_process_deal_folder_without_pdfs(tmp_path):
    with pytest.raises(ocr.OcrError, match="No PDF"):
        ocr.process_deal_folder(tmp_path, tmp_path / "out", FakeLLM())


@pytest.mark.skipif(not HAS_POPPLER, reason="Poppler not installed")
def test_extract_text_from_pdf_adds_headers_per_page():
    llm = FakeLLM()
    text = ocr.extract_text_from_pdf(
        TERM_SHEET, llm, dpi=50, poppler_path=ocr.poppler_path_from_env()
    )
    assert llm.calls == TERM_SHEET_PAGES
    assert text.startswith(f"File Name: {TERM_SHEET.name}\nPage Number: 1\ntext 1")
    assert "Page Number: 2\ntext 2" in text


@pytest.mark.skipif(not HAS_POPPLER, reason="Poppler not installed")
def test_process_deal_folder_writes_one_file_in_alphabetical_order(tmp_path):
    out = ocr.process_deal_folder(
        DEAL_DIR, tmp_path, FakeLLM(), dpi=50, poppler_path=ocr.poppler_path_from_env()
    )
    content = out.read_text(encoding="utf-8")
    assert out.name == "90001.txt"
    assert content.count("PDF File Name: ") == SAMPLE_PDFS
    assert content.index("COI.pdf") < content.index("Purchase Agreement.pdf")
    assert content.index("Purchase Agreement.pdf") < content.index("Term Sheet.pdf")

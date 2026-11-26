"""PDF -> page images -> vision LLM OCR -> one text file per deal folder."""

from __future__ import annotations

import base64
import io
import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, cast

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from pdf2image import convert_from_path, pdfinfo_from_path
from PIL import Image
from pydantic import SecretStr

log = logging.getLogger(__name__)

DEFAULT_MODEL = "gpt-4o-mini"
DEFAULT_DPI = 300
PAGE_SEPARATOR = "\n\n"
DOCUMENT_SEPARATOR = "\n\n\n"

OCR_SYSTEM_PROMPT = (
    "You are an AI assistant that is capable of extracting text from document images. "
    "Return only the actual text present in the image, maintaining proper spacing and structure. "
    "Remove watermarks, headers, and any artifacts."
)


class ChatModel(Protocol):
    """Anything with a LangChain-style ``invoke`` returning an object with ``.content``."""

    def invoke(self, input: list[BaseMessage], /) -> Any: ...


class OcrError(RuntimeError):
    """Raised when a page cannot be rendered or transcribed."""


@dataclass(frozen=True)
class LlmSettings:
    """Connection settings for the OCR model, read from environment variables."""

    api_key: str
    model: str = DEFAULT_MODEL
    base_url: str | None = None

    @classmethod
    def from_env(cls) -> LlmSettings:
        """Build settings from ``LITELLM_API_KEY``, ``OCR_MODEL`` and ``LITELLM_BASE_URL``."""
        api_key = os.getenv("LITELLM_API_KEY", "").strip()
        if not api_key:
            raise OcrError("LITELLM_API_KEY is not set (copy .env.example to .env and fill it in)")
        return cls(
            api_key=api_key,
            model=os.getenv("OCR_MODEL", "").strip() or DEFAULT_MODEL,
            base_url=os.getenv("LITELLM_BASE_URL", "").strip() or None,
        )


def build_vision_llm(settings: LlmSettings) -> ChatModel:
    """Create the OpenAI-compatible chat model used for OCR (works with a LiteLLM proxy)."""
    # Imported lazily so the tests never need the OpenAI client configured.
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=settings.model,
        temperature=0,
        api_key=SecretStr(settings.api_key),
        base_url=settings.base_url,
    )


def poppler_path_from_env() -> str | None:
    """Return ``POPPLER_PATH`` if set (needed on Windows when Poppler is not on PATH)."""
    return os.getenv("POPPLER_PATH", "").strip() or None


def image_to_base64_png(image: Image.Image) -> str:
    """Convert a page image to grayscale and return it as a base64-encoded PNG."""
    buffer = io.BytesIO()
    image.convert("L").save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def pdf_to_base64_images(
    pdf_path: Path, dpi: int = DEFAULT_DPI, poppler_path: str | None = None
) -> list[str]:
    """Render every page of ``pdf_path`` and return each as a base64 grayscale PNG.

    Pages are rendered one at a time to keep memory use low on long documents.
    """
    # pdf2image annotates poppler_path as str, but None (its own default) means "use PATH".
    poppler = cast(str, poppler_path)
    try:
        page_count = int(pdfinfo_from_path(str(pdf_path), poppler_path=poppler)["Pages"])
    except Exception as exc:  # pdf2image raises several unrelated exception types
        raise OcrError(f"Could not read {pdf_path} (is Poppler installed?): {exc}") from exc

    pages: list[str] = []
    for page_no in range(1, page_count + 1):
        images = convert_from_path(
            str(pdf_path), dpi=dpi, first_page=page_no, last_page=page_no, poppler_path=poppler
        )
        if len(images) != 1:
            raise OcrError(f"Expected 1 image for page {page_no} of {pdf_path}, got {len(images)}")
        pages.append(image_to_base64_png(images[0]))
    return pages


def ocr_page(llm: ChatModel, image_b64: str) -> str:
    """Send one page image to the model and return the transcribed text."""
    image_url = f"data:image/png;base64,{image_b64}"
    messages: list[BaseMessage] = [
        SystemMessage(content=OCR_SYSTEM_PROMPT),
        HumanMessage(content=[{"type": "image_url", "image_url": {"url": image_url}}]),
    ]
    response = llm.invoke(messages)
    text = getattr(response, "content", None)
    if not isinstance(text, str):
        raise OcrError(f"Model returned non-text content: {type(text).__name__}")
    return text.strip()


def format_page(file_name: str, page_number: int, text: str) -> str:
    """Format one page of OCR output with its ``File Name`` / ``Page Number`` header."""
    return f"File Name: {file_name}\nPage Number: {page_number}\n{text}"


def format_document(file_name: str, text: str) -> str:
    """Format one PDF's OCR text with its ``PDF File Name`` header."""
    return f"PDF File Name: {file_name}\n\n{text}"


def format_deal(documents: list[str]) -> str:
    """Join the formatted documents of one deal into the final file content."""
    return DOCUMENT_SEPARATOR.join(documents) + "\n"


def extract_text_from_pdf(
    pdf_path: Path,
    llm: ChatModel,
    dpi: int = DEFAULT_DPI,
    poppler_path: str | None = None,
) -> str:
    """OCR every page of a PDF and return the pages joined, each with its header."""
    pages = pdf_to_base64_images(pdf_path, dpi=dpi, poppler_path=poppler_path)
    parts: list[str] = []
    for number, image_b64 in enumerate(pages, start=1):
        log.info("  OCR %s page %d/%d", pdf_path.name, number, len(pages))
        try:
            text = ocr_page(llm, image_b64)
        except OcrError:
            raise
        except Exception as exc:  # network / API errors from the client library
            raise OcrError(f"OCR failed for {pdf_path.name} page {number}: {exc}") from exc
        parts.append(format_page(pdf_path.name, number, text))
    return PAGE_SEPARATOR.join(parts)


def process_deal_folder(
    deal_dir: Path,
    output_dir: Path,
    llm: ChatModel,
    dpi: int = DEFAULT_DPI,
    poppler_path: str | None = None,
) -> Path:
    """OCR all PDFs in one deal folder and write ``<output_dir>/<deal_id>.txt``.

    The file is only written once every page has been transcribed, so a failed
    model call never leaves a partial output file behind.
    """
    if not deal_dir.is_dir():
        raise OcrError(f"Deal folder not found: {deal_dir}")
    pdfs = sorted(p for p in deal_dir.iterdir() if p.is_file() and p.suffix.lower() == ".pdf")
    if not pdfs:
        raise OcrError(f"No PDF files in {deal_dir}")

    documents = []
    for pdf in pdfs:
        log.info("Processing %s", pdf.name)
        text = extract_text_from_pdf(pdf, llm, dpi=dpi, poppler_path=poppler_path)
        documents.append(format_document(pdf.name, text))

    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{deal_dir.name}.txt"
    output_file.write_text(format_deal(documents), encoding="utf-8", newline="\n")
    log.info("Saved %s", output_file)
    return output_file


def process_all_deals(
    input_dir: Path,
    output_dir: Path,
    llm: ChatModel,
    dpi: int = DEFAULT_DPI,
    poppler_path: str | None = None,
) -> list[Path]:
    """Run :func:`process_deal_folder` on every sub-folder (one per Deal ID)."""
    if not input_dir.is_dir():
        raise OcrError(f"Input folder not found: {input_dir}")
    deal_dirs = sorted(p for p in input_dir.iterdir() if p.is_dir())
    if not deal_dirs:
        raise OcrError(f"No deal sub-folders in {input_dir}")
    return [process_deal_folder(d, output_dir, llm, dpi, poppler_path) for d in deal_dirs]

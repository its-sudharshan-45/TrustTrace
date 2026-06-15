from dataclasses import dataclass, field
from typing import Any, Literal

OcrEngine = Literal["easyocr", "tesseract", "hybrid"]
OcrJobStatus = Literal["pending", "processing", "completed", "failed"]


@dataclass
class OcrTextBlock:
    block_index: int
    text: str
    confidence: float
    bbox: dict[str, Any] = field(default_factory=dict)


@dataclass
class OcrPageResult:
    page_number: int
    extracted_text: str
    confidence_score: float
    word_count: int
    engine: str
    blocks: list[OcrTextBlock] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class OcrExtractionResult:
    engine: str
    pages: list[OcrPageResult]
    total_pages: int
    full_text: str
    average_confidence: float

    @classmethod
    def from_pages(cls, engine: str, pages: list[OcrPageResult]) -> "OcrExtractionResult":
        full_text = "\n\n".join(
            page.extracted_text.strip() for page in pages if page.extracted_text.strip()
        )
        confidences = [page.confidence_score for page in pages if page.confidence_score > 0]
        average = sum(confidences) / len(confidences) if confidences else 0.0
        return cls(
            engine=engine,
            pages=pages,
            total_pages=len(pages),
            full_text=full_text,
            average_confidence=round(average, 4),
        )


@dataclass
class DownloadedDocument:
    document_id: str
    user_id: str
    file_name: str
    file_type: str
    file_size: int
    storage_path: str
    content: bytes

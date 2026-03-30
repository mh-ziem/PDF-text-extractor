from dataclasses import dataclass, field
from typing import Any


@dataclass
class ExtractedPage:
    page_number: int
    text: str
    words: list[dict[str, Any]] = field(default_factory=list)
    tables: list[list[list[str | None]]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ExtractionStatus:
    page_number: int
    total_pages: int
    elapsed_page_seconds: float
    elapsed_total_seconds: float
    text_length: int
    words_count: int
    tables_count: int


@dataclass
class ExtractedDocument:
    source_file: str
    total_pages: int
    pages: list[ExtractedPage]
    metadata: dict[str, Any] = field(default_factory=dict)
    status_history: list[ExtractionStatus] = field(default_factory=list)
from pathlib import Path
import logging
import time

import pdfplumber

from src.models.extraction_models import (
    ExtractedPage,
    ExtractionStatus,
    ExtractedDocument,
)
from src.utils.logger import get_logger


class PDFExtractionService:
    def __init__(self, log_level: int = logging.INFO, log_every: int = 1):
        self.logger = get_logger("PDFExtractionService", log_level)
        self.log_every = log_every

    def extract_document(self, file_path: str) -> ExtractedDocument:
        path = self._validate_file(file_path)

        self.logger.info("Iniciando extração do arquivo: %s", path)
        start_total = time.perf_counter()

        with pdfplumber.open(path) as pdf:
            total_pages = len(pdf.pages)
            self.logger.info("PDF carregado com sucesso. Total de páginas: %s", total_pages)

            pages = []
            status_history = []

            for index, page in enumerate(pdf.pages, start=1):
                start_page = time.perf_counter()

                extracted_page = self._extract_page(page, index)
                pages.append(extracted_page)

                elapsed_page = time.perf_counter() - start_page
                elapsed_total = time.perf_counter() - start_total

                status = ExtractionStatus(
                    page_number=index,
                    total_pages=total_pages,
                    elapsed_page_seconds=elapsed_page,
                    elapsed_total_seconds=elapsed_total,
                    text_length=len(extracted_page.text),
                    words_count=len(extracted_page.words),
                    tables_count=len(extracted_page.tables),
                )
                status_history.append(status)

                if index % self.log_every == 0 or index == total_pages:
                    self.logger.info(
                        "Página %s/%s processada | tempo pág: %.2fs | tempo total: %.2fs | chars: %s | palavras: %s | tabelas: %s",
                        index,
                        total_pages,
                        elapsed_page,
                        elapsed_total,
                        status.text_length,
                        status.words_count,
                        status.tables_count,
                    )

            total_elapsed = time.perf_counter() - start_total
            self.logger.info("Extração finalizada em %.2fs", total_elapsed)

            return ExtractedDocument(
                source_file=str(path),
                total_pages=total_pages,
                pages=pages,
                metadata=self._extract_pdf_metadata(pdf),
                status_history=status_history,
            )

    def _validate_file(self, file_path: str) -> Path:
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {file_path}")

        if path.suffix.lower() != ".pdf":
            raise ValueError("O arquivo informado não é um PDF")

        return path

    def _extract_page(self, page, page_number: int) -> ExtractedPage:
        text = self._extract_text(page)
        words = self._extract_words(page)
        tables = self._extract_tables(page)

        return ExtractedPage(
            page_number=page_number,
            text=text,
            words=words,
            tables=tables,
            metadata={
                "width": page.width,
                "height": page.height,
            }
        )

    def _extract_text(self, page) -> str:
        return page.extract_text() or ""

    def _extract_words(self, page) -> list[dict]:
        return page.extract_words() or []

    def _extract_tables(self, page) -> list[list[list[str | None]]]:
        return page.extract_tables() or []

    def _extract_pdf_metadata(self, pdf) -> dict:
        return pdf.metadata or {}
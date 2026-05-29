from __future__ import annotations

import fitz

from src.dates import detect_page_type_and_product, extract_dates_from_page, extract_lot_numbers
from src.graphics import detect_visual_regions
from src.highlight import build_highlighted_pdf
from src.patterns import LETTER_PATTERN
from src.schemas import (
    ExtractionConfig,
    ExtractionResult,
    ExtractionSummaryRow,
    GraphicSummary,
    PageExtraction,
    VendorContext,
)
from src.tables import extract_tables_from_page
from src.vendor import find_vendor_info


class PDFExtractionError(Exception):
    """Raised when the PDF cannot be opened or processed."""


def extract_pdf(pdf_bytes: bytes, filename: str, config: ExtractionConfig) -> ExtractionResult:
    """Run the full extraction pipeline over an uploaded PDF."""

    _check_file_size(pdf_bytes, config.max_file_mb)

    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise PDFExtractionError(f"Could not open PDF: {exc}") from exc

    if doc.needs_pass:
        doc.close()
        raise PDFExtractionError(
            "This PDF is password-protected. Remove the password and re-upload."
        )

    all_dates = []
    all_tables = []
    all_visual_regions = []
    pages: list[PageExtraction] = []
    summary: list[ExtractionSummaryRow] = []

    for page in doc:
        text = page.get_text("text")
        page_type, _ = detect_page_type_and_product(text)

        page_dates = extract_dates_from_page(page)
        page_tables = extract_tables_from_page(page, config)
        page_visual_regions = detect_visual_regions(page, config)

        vector_count = sum(1 for r in page_visual_regions if r.region_type == "vector")
        raster_count = sum(1 for r in page_visual_regions if r.region_type == "raster")
        graphics = GraphicSummary(vector=vector_count, raster=raster_count)

        context: VendorContext
        if LETTER_PATTERN.search(text):
            context = find_vendor_info(page)
        else:
            context = VendorContext()

        lot_numbers = extract_lot_numbers(text) if page_type == "CoQ" else []

        page_extraction = PageExtraction(
            page_number=page.number + 1,
            page_type=page_type,
            context=context,
            entities=page_dates,
            tables=page_tables,
            graphics=graphics,
            visual_regions_not_extracted=page_visual_regions,
            lot_numbers=lot_numbers,
        )

        pages.append(page_extraction)
        all_dates.extend(page_dates)
        all_tables.extend(page_tables)
        all_visual_regions.extend(page_visual_regions)

        summary.append(
            ExtractionSummaryRow(
                page=page.number + 1,
                page_type=page_type,
                dates_extracted=len(page_dates),
                tables_extracted=len(page_tables),
                visual_regions_not_extracted=len(page_visual_regions),
                vector_drawings=graphics.vector,
                raster_images=graphics.raster,
            )
        )

    page_count = doc.page_count

    highlighted_pdf = build_highlighted_pdf(
        doc=doc,
        dates=all_dates,
        tables=all_tables,
        visual_regions=all_visual_regions,
        config=config,
    )

    doc.close()

    return ExtractionResult(
        filename=filename,
        page_count=page_count,
        dates=all_dates,
        tables=all_tables,
        visual_regions=all_visual_regions,
        pages=pages,
        summary=summary,
        highlighted_pdf=highlighted_pdf,
    )


def _check_file_size(pdf_bytes: bytes, max_mb: float) -> None:
    size_mb = len(pdf_bytes) / (1024 * 1024)
    if size_mb > max_mb:
        raise PDFExtractionError(
            f"File is {size_mb:.1f} MB, which exceeds the {max_mb:.0f} MB limit. "
            "Reduce the file size or increase the limit in the sidebar."
        )

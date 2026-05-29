from __future__ import annotations

import fitz

from src.schemas import DateEntity, ExtractionConfig, GraphicRegion, PageTable
from src.tables import table_bbox


def _draw_audit_marks(
    page: fitz.Page,
    page_num: int,
    dates: list[DateEntity],
    tables: list[PageTable],
    visual_regions: list[GraphicRegion],
) -> None:
    shape = page.new_shape()

    # Red: visual/non-text regions not extracted without OCR/CV
    for region in [item for item in visual_regions if item.page_number == page_num]:
        shape.draw_rect(fitz.Rect(region.bbox.as_list()))
        shape.finish(color=(1, 0, 0), width=1.5)

    # Green: extracted dates
    for entity in [date for date in dates if date.page_number == page_num]:
        bbox = entity.coordinate_box
        if bbox.as_list() != [0, 0, 0, 0]:
            shape.draw_rect(fitz.Rect(bbox.as_list()))
            shape.finish(color=(0, 1, 0), width=1.5)

    # Blue: extracted table regions
    for table in [table for table in tables if table.page_number == page_num]:
        bbox = table_bbox(table)
        if bbox:
            shape.draw_rect(fitz.Rect(bbox.as_list()))
            shape.finish(color=(0, 0, 1), width=2)

    shape.commit()


def build_highlighted_pdf(
    doc: fitz.Document,
    dates: list[DateEntity],
    tables: list[PageTable],
    visual_regions: list[GraphicRegion],
    config: ExtractionConfig,
) -> bytes:
    """Annotate *doc* in-place and return the highlighted bytes.

    The caller remains responsible for closing *doc*.  A separate copy is made
    internally so the original document object is not mutated.
    """

    copy_doc = fitz.open()
    copy_doc.insert_pdf(doc)

    for page_index, page in enumerate(copy_doc):
        _draw_audit_marks(
            page=page,
            page_num=page_index + 1,
            dates=dates,
            tables=tables,
            visual_regions=visual_regions,
        )

    highlighted = copy_doc.tobytes(garbage=4, deflate=True)
    copy_doc.close()
    return highlighted


def render_page_png(pdf_bytes: bytes, page_number: int, zoom: float = 1.35) -> bytes:
    """Render one page of a PDF to PNG bytes for Streamlit display."""

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    page = doc[page_number - 1]
    matrix = fitz.Matrix(zoom, zoom)
    pixmap = page.get_pixmap(matrix=matrix, alpha=False)
    png = pixmap.tobytes("png")
    doc.close()
    return png


def render_highlighted_page_png(
    pdf_bytes: bytes,
    page_number: int,
    dates: list[DateEntity],
    tables: list[PageTable],
    visual_regions: list[GraphicRegion],
    zoom: float = 1.35,
) -> bytes:
    """Render one page with audit marks to PNG bytes."""

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    page = doc[page_number - 1]

    _draw_audit_marks(
        page=page,
        page_num=page_number,
        dates=dates,
        tables=tables,
        visual_regions=visual_regions,
    )

    matrix = fitz.Matrix(zoom, zoom)
    pixmap = page.get_pixmap(matrix=matrix, alpha=False)
    png = pixmap.tobytes("png")
    doc.close()
    return png

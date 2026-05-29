import fitz
import pytest

from src.schemas import ExtractionConfig
from src.tables import _is_header_row, extract_tables_from_page, table_bbox, table_to_matrix


def _make_page_with_text(blocks: list[dict]) -> fitz.Page:
    """Build an in-memory single-page PDF and return its fitz.Page."""
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    for block in blocks:
        page.insert_text(block["pos"], block["text"], fontsize=block.get("fontsize", 11))
    return page


def _default_config(**overrides) -> ExtractionConfig:
    params = dict(gap_threshold=20.0, y_tolerance=3.0, x_tolerance=5.0, min_rows=2)
    params.update(overrides)
    return ExtractionConfig(**params)


# ── _is_header_row ────────────────────────────────────────────────────────────

def test_is_header_row_true():
    row = [{"text": "Product"}, {"text": "Quantity"}, {"text": "Unit"}]
    assert _is_header_row(row) is True


def test_is_header_row_false_has_digit():
    row = [{"text": "Item 1"}, {"text": "250"}]
    assert _is_header_row(row) is False


def test_is_header_row_false_too_long():
    row = [{"text": "A" * 41}, {"text": "Header"}]
    assert _is_header_row(row) is False


def test_is_header_row_empty():
    assert _is_header_row([]) is False


# ── table_to_matrix ───────────────────────────────────────────────────────────

def test_table_to_matrix_basic():
    from src.schemas import BoundingBox, PageTable, TableCell

    table = PageTable(
        page_number=1,
        table_index=0,
        rows=[
            [TableCell(text="A", bbox=BoundingBox(x0=0, y0=0, x1=10, y1=10)),
             TableCell(text="B", bbox=BoundingBox(x0=20, y0=0, x1=30, y1=10))],
            [TableCell(text="C", bbox=BoundingBox(x0=0, y0=15, x1=10, y1=25)),
             TableCell(text="D", bbox=BoundingBox(x0=20, y0=15, x1=30, y1=25))],
        ],
    )
    matrix = table_to_matrix(table)
    assert matrix == [["A", "B"], ["C", "D"]]


# ── table_bbox ────────────────────────────────────────────────────────────────

def test_table_bbox_returns_none_for_empty():
    from src.schemas import PageTable
    table = PageTable(page_number=1, table_index=0, rows=[])
    assert table_bbox(table) is None


def test_table_bbox_basic():
    from src.schemas import BoundingBox, PageTable, TableCell

    table = PageTable(
        page_number=1,
        table_index=0,
        rows=[
            [TableCell(text="A", bbox=BoundingBox(x0=10, y0=10, x1=50, y1=20)),
             TableCell(text="B", bbox=BoundingBox(x0=60, y0=10, x1=100, y1=20))],
        ],
    )
    bbox = table_bbox(table)
    assert bbox is not None
    assert bbox.x0 == 10
    assert bbox.x1 == 100
    assert bbox.y0 == 10
    assert bbox.y1 == 20


# ── extract_tables_from_page (integration) ────────────────────────────────────

def test_extract_tables_returns_empty_for_single_column():
    """A page with only single-column text should produce no tables."""
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    for i, text in enumerate(["Line one", "Line two", "Line three", "Line four"]):
        page.insert_text((72, 100 + i * 20), text, fontsize=11)

    config = _default_config()
    tables = extract_tables_from_page(page, config)
    assert isinstance(tables, list)
    # Single column → no multi-column rows → no tables
    assert len(tables) == 0
    doc.close()

import pytest

from src.schemas import (
    BoundingBox,
    DateEntity,
    ExtractionConfig,
    GraphicRegion,
    PageTable,
    PageExtraction,
    GraphicSummary,
    VendorContext,
    VendorInfo,
    SignatoryInfo,
    TableCell,
)


# ── ExtractionConfig ──────────────────────────────────────────────────────────

def test_valid_config():
    config = ExtractionConfig(gap_threshold=20, y_tolerance=1.5)
    assert config.min_rows == 2


def test_invalid_config_gap_too_small():
    with pytest.raises(ValueError):
        ExtractionConfig(gap_threshold=1.0, y_tolerance=2.0)


def test_config_max_file_mb_default():
    config = ExtractionConfig()
    assert config.max_file_mb == 50.0


def test_config_max_file_mb_custom():
    config = ExtractionConfig(max_file_mb=100.0)
    assert config.max_file_mb == 100.0


# ── BoundingBox ───────────────────────────────────────────────────────────────

def test_bounding_box_as_list():
    bbox = BoundingBox(x0=1.0, y0=2.0, x1=3.0, y1=4.0)
    assert bbox.as_list() == [1.0, 2.0, 3.0, 4.0]


# ── DateEntity ────────────────────────────────────────────────────────────────

def test_date_entity_default_confidence():
    entity = DateEntity(
        page_type="letter",
        extracted_data="15-Jan-2024",
        page_number=1,
        coordinate_box=BoundingBox(x0=0, y0=0, x1=10, y1=10),
        date_type="Effective Date",
    )
    assert entity.confidence == 1.0


def test_date_entity_custom_confidence():
    entity = DateEntity(
        page_type="CoQ",
        extracted_data="2024-01-15",
        page_number=2,
        coordinate_box=BoundingBox(x0=0, y0=0, x1=0, y1=0),
        date_type="General Date",
        confidence=0.5,
    )
    assert entity.confidence == 0.5


def test_date_entity_confidence_out_of_range():
    with pytest.raises(Exception):
        DateEntity(
            page_type="letter",
            extracted_data="01/01/2024",
            page_number=1,
            coordinate_box=BoundingBox(x0=0, y0=0, x1=0, y1=0),
            date_type="General Date",
            confidence=1.5,
        )


# ── VendorInfo ────────────────────────────────────────────────────────────────

def test_vendor_info_has_phone_field():
    vendor = VendorInfo(company="ACME", phone="555-555-1234")
    assert vendor.phone == "555-555-1234"


def test_vendor_info_phone_defaults_unknown():
    vendor = VendorInfo()
    assert vendor.phone == "Unknown"


# ── VendorContext ─────────────────────────────────────────────────────────────

def test_vendor_context_defaults():
    ctx = VendorContext()
    assert ctx.vendor_info.company == "Unknown"
    assert ctx.signatory.name == "Unknown"


# ── PageTable ─────────────────────────────────────────────────────────────────

def test_page_table_has_header_default():
    table = PageTable(page_number=1, table_index=0, rows=[])
    assert table.has_header is False


def test_page_table_has_header_set():
    table = PageTable(page_number=1, table_index=0, rows=[], has_header=True)
    assert table.has_header is True


# ── GraphicRegion ─────────────────────────────────────────────────────────────

def test_graphic_region_vector():
    region = GraphicRegion(
        page_number=1,
        region_type="vector",
        bbox=BoundingBox(x0=0, y0=0, x1=50, y1=50),
    )
    assert region.region_type == "vector"
    assert region.extracted_as_text is False


# ── PageExtraction ────────────────────────────────────────────────────────────

def test_page_extraction_lot_numbers_default():
    pe = PageExtraction(
        page_number=1,
        page_type="CoQ",
        graphics=GraphicSummary(vector=0, raster=0),
    )
    assert pe.lot_numbers == []


def test_page_extraction_lot_numbers_set():
    pe = PageExtraction(
        page_number=1,
        page_type="CoQ",
        graphics=GraphicSummary(vector=0, raster=0),
        lot_numbers=["ABC123", "XY99"],
    )
    assert "ABC123" in pe.lot_numbers


def test_page_extraction_context_is_vendor_context():
    pe = PageExtraction(
        page_number=1,
        page_type="letter",
        graphics=GraphicSummary(vector=0, raster=0),
    )
    assert isinstance(pe.context, VendorContext)


def test_page_extraction_expanded_page_types():
    for page_type in ("letter", "CoQ", "invoice", "purchase_order", "specification", "Unknown"):
        pe = PageExtraction(
            page_number=1,
            page_type=page_type,
            graphics=GraphicSummary(vector=0, raster=0),
        )
        assert pe.page_type == page_type

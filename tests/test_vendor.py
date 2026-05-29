import fitz
import pytest

from src.vendor import _looks_like_non_name, find_vendor_info


def _page_with_text(lines: list[str]) -> fitz.Page:
    """Create a single in-memory page containing the given lines of text."""
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    for i, line in enumerate(lines):
        page.insert_text((72, 80 + i * 16), line, fontsize=11)
    return page


# ── _looks_like_non_name ──────────────────────────────────────────────────────

def test_looks_like_non_name_address():
    assert _looks_like_non_name("123 Main Street, Suite 400") is True


def test_looks_like_non_name_email():
    assert _looks_like_non_name("user@example.com") is True


def test_looks_like_non_name_website():
    assert _looks_like_non_name("www.example.com") is True


def test_looks_like_non_name_has_digit():
    assert _looks_like_non_name("Floor 12") is True


def test_looks_like_non_name_real_name():
    assert _looks_like_non_name("John Smith") is False


def test_looks_like_non_name_title_case():
    assert _looks_like_non_name("Mary Johnson") is False


# ── find_vendor_info ──────────────────────────────────────────────────────────

def test_find_vendor_info_company_name():
    page = _page_with_text([
        "Acme Corporation",
        "123 Industrial Blvd",
        "Springfield, ST 00001",
        "USA",
        "Dear Customer,",
        "Best regards,",
    ])
    ctx = find_vendor_info(page)
    assert ctx.vendor_info.company == "Acme Corporation"


def test_find_vendor_info_address():
    page = _page_with_text([
        "WidgetCo",
        "100 Widget Way",
        "Widgetville, WW 00002",
        "USA",
    ])
    ctx = find_vendor_info(page)
    assert "100 Widget Way" in ctx.vendor_info.address


def test_find_vendor_info_website():
    page = _page_with_text([
        "TechSupplier Ltd",
        "www.techsupplier.com",
    ])
    ctx = find_vendor_info(page)
    assert "techsupplier.com" in ctx.vendor_info.website


def test_find_vendor_info_email():
    page = _page_with_text([
        "Sample Co",
        "Some Address",
        "City, State",
        "USA",
        "Jane Doe",
        "Sales Manager",
        "jane.doe@sampleco.com",
    ])
    ctx = find_vendor_info(page)
    assert ctx.signatory.email == "jane.doe@sampleco.com"


def test_find_vendor_info_phone():
    page = _page_with_text([
        "Reliable Parts Inc",
        "Phone: 555-867-5309",
        "info@reliable.com",
    ])
    ctx = find_vendor_info(page)
    assert "555-867-5309" in ctx.vendor_info.phone


def test_find_vendor_info_empty_page():
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    ctx = find_vendor_info(page)
    assert ctx.vendor_info.company == "Unknown"
    assert ctx.signatory.email == "Unknown"
    doc.close()

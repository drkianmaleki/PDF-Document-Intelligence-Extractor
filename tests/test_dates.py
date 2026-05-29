import re

import pytest

from src.dates import classify_date_type, detect_page_type_and_product, extract_lot_numbers
from src.patterns import MASTER_DATE_PATTERN


# ── classify_date_type ────────────────────────────────────────────────────────

def test_classify_effective_date():
    label, conf = classify_date_type("Effective Date:", "")
    assert label == "Effective Date"
    assert conf == 1.0


def test_classify_manufacturing_date():
    label, conf = classify_date_type("Manufacturing Date:", "")
    assert label == "Manufacturing Date"
    assert conf == 1.0


def test_classify_mfg_date_abbreviation():
    label, _ = classify_date_type("Mfg Date:", "")
    assert label == "Manufacturing Date"


def test_classify_docusign_timestamp():
    label, conf = classify_date_type("Signed by DocuSign", "")
    assert label == "DocuSign Timestamp"
    assert conf == 0.9


def test_classify_expiration_date():
    label, _ = classify_date_type("Expiration Date:", "")
    assert label == "Expiration Date"


def test_classify_expiry_date_alias():
    label, _ = classify_date_type("Expiry Date:", "")
    assert label == "Expiration Date"


def test_classify_issue_date():
    label, _ = classify_date_type("Issue Date:", "")
    assert label == "Issue Date"


def test_classify_revision_date():
    label, _ = classify_date_type("Revision Date:", "")
    assert label == "Revision Date"


def test_classify_ship_date():
    label, _ = classify_date_type("Ship Date:", "")
    assert label == "Ship Date"


def test_classify_general_date_fallback():
    label, conf = classify_date_type("some random context", "")
    assert label == "General Date"
    assert conf == 0.5


def test_classify_context_in_after_text():
    # "docusign" appears in the after-text window
    label, _ = classify_date_type("", "document signed via docusign on")
    assert label == "DocuSign Timestamp"


# ── detect_page_type_and_product ──────────────────────────────────────────────

def test_detect_letter_page():
    page_type, products = detect_page_type_and_product("Dear Sir or Madam,\nBest regards,")
    assert page_type == "letter"
    assert products == []


def test_detect_coq_product():
    text = "Certificate of Quality\nProduct: Example Material\nLot: 123"
    page_type, products = detect_page_type_and_product(text)
    assert page_type == "CoQ"
    assert products[0] == "Example Material"


def test_detect_coq_multiple_products():
    text = "Certificate of Quality\nProduct: Alpha\nProduct: Beta\n"
    _, products = detect_page_type_and_product(text)
    assert "Alpha" in products
    assert "Beta" in products


def test_detect_coq_no_product():
    text = "Certificate of Quality\nNo product listed here."
    _, products = detect_page_type_and_product(text)
    assert products == ["Not Found"]


def test_detect_invoice_page():
    page_type, _ = detect_page_type_and_product("INVOICE\nDate: 2024-01-15")
    assert page_type == "invoice"


def test_detect_purchase_order_page():
    page_type, _ = detect_page_type_and_product("Purchase Order #12345\n")
    assert page_type == "purchase_order"


def test_detect_unknown_page():
    page_type, products = detect_page_type_and_product("Random document text.")
    assert page_type == "Unknown"
    assert products == []


# ── extract_lot_numbers ───────────────────────────────────────────────────────

def test_extract_lot_number_colon():
    lots = extract_lot_numbers("Lot: ABC123\nBatch: XY99")
    assert "ABC123" in lots
    assert "XY99" in lots


def test_extract_lot_number_no_separator():
    lots = extract_lot_numbers("Lot No. 20240115A")
    assert "20240115A" in lots


def test_extract_lot_no_match():
    lots = extract_lot_numbers("No lot information here.")
    assert lots == []


# ── MASTER_DATE_PATTERN ───────────────────────────────────────────────────────

@pytest.mark.parametrize("date_str", [
    "15-Jan-2024",
    "15 Jan 2024",
    "15 January 2024",
    "January 15, 2024",
    "Jan 15, 2024",
    "Jan. 15 2024",
    "2024-01-15",
    "01/15/2024",
    "1/5/2024",
    "20240115",
])
def test_master_date_pattern_matches(date_str):
    assert MASTER_DATE_PATTERN.search(date_str), f"Pattern did not match: {date_str!r}"


@pytest.mark.parametrize("non_date", [
    "hello world",
    "version 2.0",
    "page 1 of 10",
])
def test_master_date_pattern_no_false_positives(non_date):
    assert not MASTER_DATE_PATTERN.search(non_date), f"Pattern wrongly matched: {non_date!r}"

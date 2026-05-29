from __future__ import annotations

import fitz

from src.patterns import (
    COQ_PATTERN,
    INVOICE_PATTERN,
    LETTER_PATTERN,
    LOT_PATTERN,
    MASTER_DATE_PATTERN,
    PO_PATTERN,
    PRODUCT_PATTERN,
    SPEC_PATTERN,
)
from src.schemas import BoundingBox, DateEntity

# Each entry: (keyword list, label, confidence)
# Earlier entries take priority.
_DATE_TYPE_RULES: list[tuple[list[str], str, float]] = [
    (["effective date"], "Effective Date", 1.0),
    (["manufacturing date", "date of manufacture", "mfg date", "mfg. date"], "Manufacturing Date", 1.0),
    (["revision date", "rev date", "rev. date"], "Revision Date", 1.0),
    (["expiration date", "expiry date", "exp date", "exp. date", "use by", "best before"], "Expiration Date", 1.0),
    (["docusign", "signed by", "digitally signed"], "DocuSign Timestamp", 0.9),
    (["issue date", "date of issue", "issued on"], "Issue Date", 0.9),
    (["receipt date", "date received", "received on"], "Receipt Date", 0.9),
    (["ship date", "shipping date", "date of shipment", "shipped on"], "Ship Date", 0.9),
    (["test date", "date of test", "tested on", "date tested"], "Test Date", 0.9),
    (["approval date", "date of approval", "approved on"], "Approval Date", 0.8),
    (["submission date", "date of submission", "submitted on"], "Submission Date", 0.8),
    (["delivery date", "date of delivery", "delivered on"], "Delivery Date", 0.8),
    (["purchase date", "date of purchase"], "Purchase Date", 0.8),
    (["invoice date", "date of invoice"], "Invoice Date", 0.8),
    (["order date", "date of order"], "Order Date", 0.8),
    (["date of birth", "dob", "birth date"], "Date of Birth", 0.9),
]


def classify_date_type(context_before: str, context_after: str) -> tuple[str, float]:
    """Classify a date type from surrounding text. Returns (label, confidence)."""

    combined = (context_before + " " + context_after).lower()

    for terms, label, confidence in _DATE_TYPE_RULES:
        if any(term in combined for term in terms):
            return label, confidence

    return "General Date", 0.5


def detect_page_type_and_product(text: str) -> tuple[str, list[str]]:
    """Return (page_type, [products]).  Products list is non-empty only for CoQ pages."""
    if LETTER_PATTERN.search(text):
        return "letter", []
    if COQ_PATTERN.search(text):
        matches = PRODUCT_PATTERN.findall(text)
        products = [m.strip() for m in matches] if matches else ["Not Found"]
        return "CoQ", products
    if INVOICE_PATTERN.search(text):
        return "invoice", []
    if PO_PATTERN.search(text):
        return "purchase_order", []
    if SPEC_PATTERN.search(text):
        return "specification", []
    return "Unknown", []


def extract_lot_numbers(text: str) -> list[str]:
    """Return all lot/batch numbers found in the text."""
    return [m.group(1).strip() for m in LOT_PATTERN.finditer(text)]


def _find_date_bbox(page: fitz.Page, date_text: str) -> BoundingBox:
    """Locate a date string on the page; merges same-line overlapping matches."""

    matches = page.search_for(date_text)
    if not matches:
        return BoundingBox(x0=0, y0=0, x1=0, y1=0)

    final_rect = matches[0]
    for rect in matches[1:]:
        if abs(rect.y0 - final_rect.y0) < 5:
            final_rect |= rect

    return BoundingBox.from_rect(final_rect)


def extract_dates_from_page(page: fitz.Page) -> list[DateEntity]:
    text = page.get_text("text")
    page_type, products = detect_page_type_and_product(text)
    product_info = products[0] if products else ""

    entities: list[DateEntity] = []

    for match in MASTER_DATE_PATTERN.finditer(text):
        date_found = match.group().strip()
        start_pos, end_pos = match.start(), match.end()

        # Look at up to 3 non-empty lines before the date for label context
        all_lines_before = text[:start_pos].splitlines()
        before_lines = [ln.strip() for ln in all_lines_before if ln.strip()][-3:]
        before_text = " ".join(before_lines)

        # Look at up to 80 chars after the date
        after_text = text[end_pos : min(end_pos + 80, len(text))]

        date_type, confidence = classify_date_type(before_text, after_text)

        entities.append(
            DateEntity(
                page_type=page_type,
                related_product=product_info,
                extracted_data=date_found,
                page_number=page.number + 1,
                coordinate_box=_find_date_bbox(page, date_found),
                date_type=date_type,
                confidence=confidence,
            )
        )

    return entities

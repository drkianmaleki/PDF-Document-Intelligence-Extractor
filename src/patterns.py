from __future__ import annotations

import re

_MONTH_NAMES = (
    r"(?:January|February|March|April|May|June|July|August"
    r"|September|October|November|December)"
)
_MONTH_ABBR = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"

MASTER_DATE_PATTERN = re.compile(
    r"\b(?:"
    # DD-Mon-YYYY or DD Mon YYYY  (e.g. 15-Jan-2024, 15 Jan 2024)
    r"\d{1,2}[-\s]" + _MONTH_ABBR + r"[a-z]*[-\s,]*\d{4}"
    # YYYYMMDD compact  (e.g. 20240115)
    r"|20\d{6}"
    # YYYY-MM-DD  ISO 8601  (e.g. 2024-01-15)
    r"|\d{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])"
    # MM/DD/YYYY or DD/MM/YYYY  (e.g. 01/15/2024)
    r"|\d{1,2}/\d{1,2}/\d{4}"
    # Abbreviated month  DD, YYYY  (e.g. Jan 15, 2024 or Jan. 15 2024)
    r"|" + _MONTH_ABBR + r"[a-z]*\.?\s+\d{1,2},?\s+\d{4}"
    # DD Full-month YYYY  (e.g. 15 January 2024)
    r"|\d{1,2}\s+" + _MONTH_NAMES + r"\s+\d{4}"
    # Full-month DD, YYYY  (e.g. January 15, 2024)
    r"|" + _MONTH_NAMES + r"\s+\d{1,2},?\s+\d{4}"
    r")\b",
    re.IGNORECASE,
)

LETTER_PATTERN = re.compile(r"\b(?:dear|best regards|sincerely)\b", re.IGNORECASE)
COQ_PATTERN = re.compile(
    r"\bcertificate of (?:quality|conformance|analysis)\b", re.IGNORECASE
)
PRODUCT_PATTERN = re.compile(r"Product(?::|\s{2,})\s*(.+)", re.IGNORECASE)
LOT_PATTERN = re.compile(
    # Longer alternatives first so "Lot No." beats bare "Lot".
    # Captured value must contain at least one digit to exclude plain words.
    r"(?:Lot\s*No\.?|Batch\s*No\.?|Lot|Batch)\s*[:#]?\s*([A-Z0-9\-]*\d[A-Z0-9\-]*)",
    re.IGNORECASE,
)
WEBSITE_PATTERN = re.compile(r"www\.[a-z0-9.\-]+|[a-z0-9.\-]+\.com", re.IGNORECASE)
EMAIL_PATTERN = re.compile(r"[\w.\-]+@[\w.\-]+")
PHONE_PATTERN = re.compile(
    r"(?:\+?1[\s\-.]?)?\(?\d{3}\)?[\s\-.]?\d{3}[\s\-.]?\d{4}"
)

INVOICE_PATTERN = re.compile(r"\binvoice\b", re.IGNORECASE)
PO_PATTERN = re.compile(r"\b(?:purchase\s+order|P\.?O\.?\s*#?)\b", re.IGNORECASE)
SPEC_PATTERN = re.compile(r"\bspecification\s+sheet\b", re.IGNORECASE)

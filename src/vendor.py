from __future__ import annotations

import fitz

from src.patterns import EMAIL_PATTERN, PHONE_PATTERN, WEBSITE_PATTERN
from src.schemas import SignatoryInfo, VendorContext, VendorInfo


def find_vendor_info(page: fitz.Page) -> VendorContext:
    """Heuristic vendor and signatory extraction from letter-style pages."""

    text = page.get_text("text")
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    vendor = VendorInfo()
    signatory = SignatoryInfo()

    # First non-empty line is assumed to be the company name
    if lines:
        vendor.company = lines[0]

    # Next 3 lines form the address when the page has enough content
    if len(lines) >= 4:
        vendor.address = ", ".join(lines[1:4])
    elif len(lines) >= 2:
        vendor.address = ", ".join(lines[1:])

    website_match = WEBSITE_PATTERN.search(text)
    if website_match:
        vendor.website = website_match.group()

    phone_match = PHONE_PATTERN.search(text)
    if phone_match:
        vendor.phone = phone_match.group().strip()

    email_match = EMAIL_PATTERN.search(text)
    if email_match:
        signatory.email = email_match.group()
        _fill_signatory_name(signatory, lines)

    return VendorContext(vendor_info=vendor, signatory=signatory)


def _fill_signatory_name(signatory: SignatoryInfo, lines: list[str]) -> None:
    """Attempt to infer the signatory name from lines immediately before the email."""

    email = signatory.email
    for idx, line in enumerate(lines):
        if email not in line:
            continue
        # Prefer the two lines directly above the email line
        candidate_parts = []
        for offset in (2, 1):
            if idx >= offset:
                part = lines[idx - offset].strip()
                # Skip lines that look like addresses, phone numbers or URLs
                if part and not _looks_like_non_name(part):
                    candidate_parts.append(part)
        if candidate_parts:
            signatory.name = " ".join(candidate_parts)
        elif idx >= 1:
            # Fall back to the single line above
            above = lines[idx - 1].strip()
            if above and not _looks_like_non_name(above):
                signatory.name = above
        break


def _looks_like_non_name(text: str) -> bool:
    """Return True when a line is clearly not a person's name."""
    lower = text.lower()
    address_hints = (",", "street", "ave", "blvd", "road", "rd.", "suite", "floor")
    if any(h in lower for h in address_hints):
        return True
    if PHONE_PATTERN.search(text):
        return True
    if "@" in text or "www." in lower or ".com" in lower:
        return True
    if any(ch.isdigit() for ch in text):
        return True
    return False

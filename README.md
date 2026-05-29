
# PDF Document Intelligence Extractor

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-red)
![PyMuPDF](https://img.shields.io/badge/PDF-PyMuPDF-green)
![Pydantic](https://img.shields.io/badge/Validation-Pydantic-purple)
![No OCR](https://img.shields.io/badge/OCR-Not%20Used-lightgrey)
![No CV](https://img.shields.io/badge/Computer%20Vision-Not%20Used-lightgrey)
![pytest](https://img.shields.io/badge/tests-pytest-brightgreen)

## Mission

Extract structured data — tables, dates, vendor context, and visual regions — directly from the PDF text layer, with zero reliance on OCR or computer vision. This project pushes PyMuPDF (fitz) to its limit: every byte of geometry, every text span coordinate, and every PDF drawing primitive is interrogated to reconstruct information that most pipelines would hand off to an OCR engine. The goal is to prove how far pure text-layer extraction can go before OCR becomes necessary, and to make that boundary explicit and auditable for the human reviewer.

## Overview

A Streamlit application for extracting structured information from text-layer PDFs, with a focus on dates, table-like regions, visual/non-text regions, and manual auditability.

The app allows a user to upload a PDF and extract:

- dates with type classification and confidence scores
- page types: letters, Certificates of Quality, invoices, purchase orders, specification sheets
- product context and lot/batch numbers from CoQ-style pages
- vendor, phone, website, and signatory context from letter-style pages
- table-like regions reconstructed from PDF text coordinates, with automatic header detection
- vector drawings and raster image regions
- side-by-side visual audit view with page navigation
- highlighted verification PDF
- Excel, CSV, and JSON exports

## Key idea

The project separates two categories of information:

### Extracted from the text layer

These are items the app can actually extract without OCR or computer vision:

- recognized date strings in 7 formats, each classified and confidence-scored
- contextual date labels (Effective Date, Manufacturing Date, Expiration Date, and more)
- lot and batch numbers from CoQ pages
- text-based table-like regions with header row detection
- page type labels
- vendor name, address, phone, website, and signatory when available

### Detected but not text-extracted

These are visual or non-text regions that the app can locate from PDF structure but cannot read without OCR/CV:

- vector drawings
- raster images
- graphical signatures
- stamps
- diagrams
- scanned/image-embedded text

These regions are highlighted in red so a human reviewer knows what still needs manual inspection.

## Visual audit

The app includes a side-by-side comparison with Prev/Next page navigation:

| View | Purpose |
|---|---|
| Original page | Shows the untouched PDF page |
| Extraction audit | Shows what was extracted and what was only detected |

Audit colors:

- green: dates extracted from the text layer
- blue: table-like regions reconstructed from text coordinates
- red: visual/non-text regions detected but not extracted without OCR/CV

## Core techniques

### Context-aware date classification with confidence scores

Dates are extracted using regular expressions covering 7 formats and then classified using nearby text context (up to 3 lines before and 80 characters after the date string). Each classification carries a confidence score.

Supported formats:

| Format | Example |
|---|---|
| DD-Mon-YYYY | 15-Jan-2024 |
| DD Mon YYYY | 15 Jan 2024 |
| DD Month YYYY | 15 January 2024 |
| Month DD, YYYY | January 15, 2024 |
| YYYY-MM-DD (ISO 8601) | 2024-01-15 |
| MM/DD/YYYY | 01/15/2024 |
| YYYYMMDD compact | 20240115 |

Classified types include:

- Effective Date
- Manufacturing Date
- Revision Date
- Expiration Date
- Issue Date
- Ship Date
- Test Date
- Approval Date
- DocuSign Timestamp
- General Date (fallback)

### Geometric table reconstruction with header detection

The table extraction logic reconstructs table-like regions by:

1. reading text spans from the PDF page,
2. snapping lines with similar y-coordinates into rows,
3. keeping multi-column row candidates,
4. checking fuzzy horizontal alignment across rows,
5. segmenting tables using vertical gap thresholds,
6. detecting header rows heuristically (short, non-numeric, title-cased cells).

When a header row is detected, named columns are used in both the UI and the Excel export.

### Visual/non-text region detection

The app detects vector drawings and raster image regions using PDF structure exposed by PyMuPDF. This is not computer vision. It does not interpret the contents of those regions. It only highlights them for manual review.

## Features

- Streamlit interface with side-by-side audit, Prev/Next page navigation, date-type filter, date timeline chart
- PDF upload with configurable file-size limit
- Pydantic-validated extraction settings and output schemas
- Date extraction in 7 formats with type classification and confidence scores
- Vendor/signatory extraction with phone and website for letter-style pages
- CoQ page detection with product and lot/batch number extraction
- Invoice, purchase order, and specification sheet page-type detection
- Geometric table detection with header row recognition
- Vector and raster graphic-region detection
- Page render caching for fast navigation
- Highlighted verification PDF export
- Excel export with metadata headers and named columns
- CSV export for extracted dates
- JSON export of full extraction result
- Page-level summary dashboard with bar chart
- Clear `PDFExtractionError` for password-protected or oversized PDFs
- No JSON output by default (opt-in via Downloads tab)
- No OCR
- No computer vision

## Repository structure

```text
PDF-Document-Intelligence-Extractor/
├── app.py
├── README.md
├── requirements.txt
├── pytest.ini
├── .gitignore
├── src/
│   ├── __init__.py
│   ├── patterns.py       — all regex: dates (7 formats), lot, phone, page types
│   ├── schemas.py        — Pydantic models for all data structures
│   ├── vendor.py         — vendor/signatory/phone extraction
│   ├── dates.py          — date extraction, classification, confidence scoring
│   ├── tables.py         — geometric table reconstruction + header detection
│   ├── graphics.py       — vector/raster region detection
│   ├── highlight.py      — PDF annotation and page rendering
│   ├── extractor.py      — main extraction pipeline
│   └── exporters.py      — DataFrame, Excel, CSV, JSON exports
└── tests/
    ├── test_dates.py      — 34 tests: patterns, classification, lot extraction, page types
    ├── test_tables.py     — 8 tests: header detection, matrix, bbox, single-column page
    ├── test_vendor.py     — 12 tests: phone, signatory, name guard, empty page
    └── test_schemas.py    — 18 tests: all schema fields including new additions
```

## Installation

Clone the repository:

```bash
git clone https://github.com/drkianmaleki/PDF-Document-Intelligence-Extractor.git
cd PDF-Document-Intelligence-Extractor
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Run the app

```bash
streamlit run app.py
```

Then:

1. Upload a PDF.
2. Adjust extraction settings in the sidebar if needed.
3. Click **Run extraction**.
4. Review the side-by-side audit view. Use **◀ / ▶** or the slider to navigate pages.
5. Filter and explore extracted dates, tables, and visual regions.
6. Download the highlighted PDF, Excel table export, CSV date export, or full JSON result.

## Outputs

### `verification_highlights.pdf`

A copy of the input PDF with visual highlights:

- red: visual/non-text regions not text-extracted
- green: extracted dates
- blue: extracted tables

### `extracted_tables.xlsx`

An Excel workbook where each detected table is exported to a separate sheet. Each sheet includes a metadata header row (page number, table index, header flag) and uses named columns when a header row was detected.

### `extracted_dates.csv`

A flat CSV of all extracted dates including page, type, confidence score, related product, and bounding box.

### `extraction_result.json`

The complete structured extraction result (all dates, tables, visual regions, page context) serialised to JSON, excluding binary PDF bytes.

## Testing

Run:

```bash
pytest tests -v
```

72 tests across 4 files. All tests use in-memory fitz documents — no fixture PDF required.

## Limitations

- Requires a text-layer PDF.
- Does not use OCR.
- Does not use computer vision.
- Does not extract text inside scanned images.
- Does not interpret signatures, stamps, diagrams, or raster images.
- Table reconstruction is heuristic and depends on layout consistency.
- Header detection uses a simple heuristic (short, non-numeric cells); may misclassify some data rows.
- Lot number pattern requires at least one digit to avoid false positives on plain text.
- Vendor extraction assumes a letter-like layout; unusual structures may produce inaccurate results.
- Date classification is context-based; new document templates may need additional rules in `_DATE_TYPE_RULES`.
- Manual review of red highlighted regions is required.

## Future work

- Optional OCR mode as a separate pipeline (toggle in sidebar)
- Confidence-based filtering threshold for dates
- Template-specific extraction profiles
- Batch processing for multiple PDFs
- Docker support
- GitHub Actions CI

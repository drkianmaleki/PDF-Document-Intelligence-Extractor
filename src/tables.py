from __future__ import annotations

import fitz

from src.schemas import BoundingBox, ExtractionConfig, PageTable, TableCell


def _is_header_row(row: list[dict]) -> bool:
    """Heuristic: a row looks like a header when every cell is short, non-numeric,
    and either all-caps or title-cased."""
    if not row:
        return False
    for item in row:
        text = item["text"].strip()
        if not text:
            return False
        # If any cell contains a digit it is probably data, not a header
        if any(ch.isdigit() for ch in text):
            return False
        # Must be reasonably short (column headers rarely exceed 40 chars)
        if len(text) > 40:
            return False
    return True


def extract_tables_from_page(page: fitz.Page, config: ExtractionConfig) -> list[PageTable]:
    """Extract multi-column table-like regions using coordinate geometry."""

    page_dict = page.get_text("dict")
    rows_by_y: dict[float, list[dict]] = {}

    for block in page_dict.get("blocks", []):
        if block.get("type") != 0:
            continue

        for line in block.get("lines", []):
            line_text = "".join(span.get("text", "") for span in line.get("spans", [])).strip()
            if not line_text:
                continue

            y0 = float(line["bbox"][1])

            matched_y = None
            for existing_y in rows_by_y:
                if abs(y0 - existing_y) < config.y_tolerance:
                    matched_y = existing_y
                    break

            if matched_y is None:
                rows_by_y[y0] = [{"text": line_text, "bbox": line["bbox"]}]
            else:
                rows_by_y[matched_y].append({"text": line_text, "bbox": line["bbox"]})

    candidate_rows: list[list[dict]] = []
    for y_coord in rows_by_y:
        if len(rows_by_y[y_coord]) > 1:
            candidate_rows.append(sorted(rows_by_y[y_coord], key=lambda item: item["bbox"][0]))

    if not candidate_rows:
        return []

    all_x0s = [item["bbox"][0] for row in candidate_rows for item in row]
    aligned_rows: list[list[dict]] = []

    for row in candidate_rows:
        is_valid_row = False
        for item in row:
            curr_x0 = item["bbox"][0]
            matches = [x for x in all_x0s if abs(x - curr_x0) <= config.x_tolerance]
            if len(matches) > 1:
                is_valid_row = True
                break

        if is_valid_row:
            aligned_rows.append(row)

    if not aligned_rows:
        return []

    aligned_rows.sort(key=lambda row: row[0]["bbox"][1])
    raw_tables: list[list[list[dict]]] = []
    current_table = [aligned_rows[0]]

    for row in aligned_rows[1:]:
        prev_bottom = current_table[-1][0]["bbox"][3]
        curr_top = row[0]["bbox"][1]

        if (curr_top - prev_bottom) > config.gap_threshold:
            if len(current_table) >= config.min_rows:
                raw_tables.append(current_table)
            current_table = [row]
        else:
            current_table.append(row)

    if len(current_table) >= config.min_rows:
        raw_tables.append(current_table)

    tables: list[PageTable] = []
    for table_index, raw_table in enumerate(raw_tables):
        rows: list[list[TableCell]] = []
        for raw_row in raw_table:
            rows.append(
                [
                    TableCell(text=cell["text"], bbox=BoundingBox.from_rect(fitz.Rect(cell["bbox"])))
                    for cell in raw_row
                ]
            )

        has_header = bool(rows) and _is_header_row(raw_table[0])

        tables.append(
            PageTable(
                page_number=page.number + 1,
                table_index=table_index,
                rows=rows,
                has_header=has_header,
            )
        )

    return tables


def table_to_matrix(table: PageTable) -> list[list[str]]:
    return [[cell.text for cell in row] for row in table.rows]


def table_bbox(table: PageTable) -> BoundingBox | None:
    boxes = [cell.bbox for row in table.rows for cell in row]
    if not boxes:
        return None

    return BoundingBox(
        x0=min(box.x0 for box in boxes),
        y0=min(box.y0 for box in boxes),
        x1=max(box.x1 for box in boxes),
        y1=max(box.y1 for box in boxes),
    )

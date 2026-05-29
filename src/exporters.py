from __future__ import annotations

import json
from io import BytesIO

import pandas as pd

from src.schemas import DateEntity, ExtractionResult, GraphicRegion
from src.tables import table_to_matrix


def dates_to_dataframe(dates: list[DateEntity]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "page": entity.page_number,
                "page_type": entity.page_type,
                "date_type": entity.date_type,
                "confidence": round(entity.confidence, 2),
                "date": entity.extracted_data,
                "related_product": entity.related_product,
                "bbox": entity.coordinate_box.as_list(),
            }
            for entity in dates
        ]
    )


def visual_regions_to_dataframe(regions: list[GraphicRegion]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "page": region.page_number,
                "type": region.region_type,
                "extracted_as_text": region.extracted_as_text,
                "bbox": region.bbox.as_list(),
                "note": region.note,
            }
            for region in regions
        ]
    )


def summary_to_dataframe(result: ExtractionResult) -> pd.DataFrame:
    return pd.DataFrame([row.model_dump() for row in result.summary])


def tables_to_excel_bytes(result: ExtractionResult) -> bytes:
    """Export each extracted table to a separate Excel sheet with a metadata header row."""

    output = BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        wrote_sheet = False

        for table in result.tables:
            matrix = table_to_matrix(table)
            if not matrix:
                continue

            sheet_name = f"p{table.page_number}_t{table.table_index + 1}"[:31]

            # First row: metadata so reviewers can trace the table back to its source page
            meta_row = pd.DataFrame(
                [[f"Page {table.page_number}", f"Table {table.table_index + 1}", f"Header: {table.has_header}"]
                 + [""] * max(0, len(matrix[0]) - 3)]
            )

            if table.has_header and len(matrix) > 1:
                header = matrix[0]
                data_rows = matrix[1:]
                df = pd.DataFrame(data_rows, columns=header)
            else:
                df = pd.DataFrame(matrix)

            meta_row.to_excel(writer, sheet_name=sheet_name, index=False, header=False, startrow=0)
            df.to_excel(writer, sheet_name=sheet_name, index=False, startrow=2)
            wrote_sheet = True

        if not wrote_sheet:
            pd.DataFrame({"message": ["No tables extracted"]}).to_excel(
                writer,
                sheet_name="no_tables",
                index=False,
            )

    return output.getvalue()


def dates_to_csv_bytes(dates: list[DateEntity]) -> bytes:
    """Return a UTF-8 encoded CSV of all extracted dates."""
    df = dates_to_dataframe(dates)
    return df.to_csv(index=False).encode("utf-8")


def result_to_json_str(result: ExtractionResult) -> str:
    """Serialize the extraction result to a JSON string, excluding binary fields."""
    data = result.model_dump(exclude={"highlighted_pdf"})
    return json.dumps(data, indent=2, default=str)

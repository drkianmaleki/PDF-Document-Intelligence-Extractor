from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.exporters import (
    dates_to_csv_bytes,
    dates_to_dataframe,
    result_to_json_str,
    summary_to_dataframe,
    tables_to_excel_bytes,
    visual_regions_to_dataframe,
)
from src.extractor import PDFExtractionError, extract_pdf
from src.highlight import render_highlighted_page_png, render_page_png
from src.schemas import ExtractionConfig
from src.tables import table_to_matrix


st.set_page_config(
    page_title="PDF Document Intelligence Extractor",
    page_icon="📄",
    layout="wide",
)

st.title("📄 PDF Document Intelligence Extractor")
st.caption(
    "Text-layer PDF extraction with visual auditing. "
    "No OCR and no computer vision: visual regions are highlighted for manual review."
)

st.markdown(
    """
    > **Mission:** Extract structured data — tables, dates, vendor context, and visual regions —
    > directly from the PDF text layer, with zero reliance on OCR or computer vision.
    > This project pushes PyMuPDF (fitz) to its limit: every byte of geometry, every text span
    > coordinate, and every PDF drawing primitive is interrogated to reconstruct information that
    > most pipelines would hand off to an OCR engine.
    > The goal is to prove how far pure text-layer extraction can go before OCR becomes necessary,
    > and to make that boundary explicit and auditable for the human reviewer.
    """
)

# ── Sidebar ──────────────────────────────────────────────────────────────────

with st.sidebar:
    st.header("Extraction settings")

    gap_threshold = st.slider("Table gap threshold", 5.0, 80.0, 20.0, 1.0)
    y_tolerance = st.slider("Row y-tolerance", 0.5, 5.0, 1.5, 0.1)
    x_tolerance = st.slider("Column x-tolerance", 0.5, 10.0, 3.0, 0.1)
    min_rows = st.slider("Minimum rows per table", 1, 8, 2, 1)
    min_graphic_size = st.slider("Minimum visual-region size", 0.0, 30.0, 3.0, 0.5)
    render_zoom = st.slider("Preview zoom", 0.8, 2.5, 1.35, 0.05)
    max_file_mb = st.slider("Max file size (MB)", 5, 200, 50, 5)

    st.divider()
    st.markdown(
        "**Audit colors**  \n"
        "🟩 Extracted dates  \n"
        "🟦 Extracted table-like regions  \n"
        "🟥 Visual/non-text regions detected but not extracted without OCR/CV"
    )

# ── Upload & run ──────────────────────────────────────────────────────────────

uploaded_pdf = st.file_uploader("Upload a PDF document", type=["pdf"])

if "result" not in st.session_state:
    st.session_state.result = None
if "pdf_bytes" not in st.session_state:
    st.session_state.pdf_bytes = None
if "audit_page" not in st.session_state:
    st.session_state["audit_page"] = 1

run_button = st.button("Run extraction", type="primary", disabled=uploaded_pdf is None)

if run_button and uploaded_pdf is not None:
    try:
        config = ExtractionConfig(
            gap_threshold=gap_threshold,
            y_tolerance=y_tolerance,
            x_tolerance=x_tolerance,
            min_rows=min_rows,
            min_graphic_size=min_graphic_size,
            render_zoom=render_zoom,
            max_file_mb=float(max_file_mb),
        )

        pdf_bytes = uploaded_pdf.getvalue()

        with st.status("Processing PDF…", expanded=True) as status:
            st.write("Checking file size and opening PDF…")
            st.write("Reading text layer and page geometry…")
            result = extract_pdf(pdf_bytes, uploaded_pdf.name, config)
            st.write(f"Extracted {len(result.dates)} dates across {result.page_count} pages.")
            st.write(f"Reconstructed {len(result.tables)} table-like regions.")
            st.write(f"Detected {len(result.visual_regions)} visual/non-text regions.")
            st.write("Building highlighted verification PDF…")
            status.update(label="Extraction complete", state="complete", expanded=False)

        st.session_state.result = result
        st.session_state.pdf_bytes = pdf_bytes

    except PDFExtractionError as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error(f"Unexpected error during extraction: {exc}")

result = st.session_state.result
pdf_bytes = st.session_state.pdf_bytes

if result is None or pdf_bytes is None:
    st.info("Upload a PDF and click **Run extraction** to begin.")
    st.stop()

# ── Top metrics ───────────────────────────────────────────────────────────────

summary_df = summary_to_dataframe(result)
dates_df = dates_to_dataframe(result.dates)
visual_df = visual_regions_to_dataframe(result.visual_regions)

metric_cols = st.columns(5)
metric_cols[0].metric("Pages", result.page_count)
metric_cols[1].metric("Dates extracted", len(result.dates))
metric_cols[2].metric("Tables extracted", len(result.tables))
metric_cols[3].metric("Visual regions not text-extracted", len(result.visual_regions))
metric_cols[4].metric(
    "Raster images",
    int(summary_df["raster_images"].sum()) if not summary_df.empty else 0,
)

st.divider()

# ── Tabs ──────────────────────────────────────────────────────────────────────

(
    tab_audit,
    tab_summary,
    tab_dates,
    tab_tables,
    tab_not_extracted,
    tab_context,
    tab_downloads,
) = st.tabs(
    [
        "Side-by-side audit",
        "Summary",
        "Extracted dates",
        "Extracted tables",
        "Not extracted without OCR/CV",
        "Page context",
        "Downloads",
    ]
)

# ── Cached render helpers ─────────────────────────────────────────────────────

@st.cache_data(show_spinner=False)
def _cached_original(pdf_bytes: bytes, page_number: int, zoom: float) -> bytes:
    return render_page_png(pdf_bytes, page_number=page_number, zoom=zoom)


@st.cache_data(show_spinner=False)
def _cached_highlighted(
    pdf_bytes: bytes,
    page_number: int,
    zoom: float,
    dates_key: str,
    tables_key: str,
    regions_key: str,
) -> bytes:
    # The *_key arguments are JSON-serialised checksums so Streamlit can cache correctly.
    import json
    dates = [d for d in result.dates if d.page_number == page_number]
    tables = [t for t in result.tables if t.page_number == page_number]
    regions = [r for r in result.visual_regions if r.page_number == page_number]
    return render_highlighted_page_png(
        pdf_bytes=pdf_bytes,
        page_number=page_number,
        dates=dates,
        tables=tables,
        visual_regions=regions,
        zoom=zoom,
    )


# ── Tab: Side-by-side audit ───────────────────────────────────────────────────

with tab_audit:
    st.subheader("Original vs extraction audit")

    if result.page_count == 1:
        page_number = 1
        st.info("This PDF has only one page.")
    else:
        nav_col, slider_col = st.columns([1, 4])
        with nav_col:
            st.write("")
            prev_col, next_col = st.columns(2)
            if prev_col.button("◀", disabled=st.session_state["audit_page"] <= 1):
                st.session_state["audit_page"] -= 1
                st.rerun()
            if next_col.button("▶", disabled=st.session_state["audit_page"] >= result.page_count):
                st.session_state["audit_page"] += 1
                st.rerun()
        with slider_col:
            page_number = st.slider(
                "Page to review",
                min_value=1,
                max_value=result.page_count,
                step=1,
                key="audit_page",
            )

    st.markdown(
        "The left side shows the original page. The right side shows the same page with audit "
        "highlights. Red boxes are visual/non-text regions that the app can locate from PDF "
        "structure but does **not** extract as text without OCR or computer vision."
    )
    st.markdown(
        "**Legend:** 🟩 dates extracted from text layer · "
        "🟦 table-like regions reconstructed from text coordinates · "
        "🟥 visual/non-text regions detected but not text-extracted"
    )

    left, right = st.columns(2)

    # Build stable cache keys from per-page entity counts so renders invalidate correctly
    import json as _json
    _dates_key = _json.dumps(
        [(d.page_number, d.extracted_data) for d in result.dates if d.page_number == page_number]
    )
    _tables_key = _json.dumps(
        [(t.page_number, t.table_index) for t in result.tables if t.page_number == page_number]
    )
    _regions_key = _json.dumps(
        [(r.page_number, r.bbox.as_list()) for r in result.visual_regions if r.page_number == page_number]
    )

    with left:
        st.markdown(f"#### Original — page {page_number}")
        st.image(
            _cached_original(pdf_bytes, page_number=page_number, zoom=render_zoom),
            use_container_width=True,
        )

    with right:
        st.markdown(f"#### Extraction audit — page {page_number}")
        st.image(
            _cached_highlighted(
                pdf_bytes,
                page_number=page_number,
                zoom=render_zoom,
                dates_key=_dates_key,
                tables_key=_tables_key,
                regions_key=_regions_key,
            ),
            use_container_width=True,
        )

# ── Tab: Summary ──────────────────────────────────────────────────────────────

with tab_summary:
    st.subheader("Page-level extraction summary")
    st.dataframe(summary_df, use_container_width=True)

    if not summary_df.empty:
        plot_df = summary_df.melt(
            id_vars=["page"],
            value_vars=[
                "dates_extracted",
                "tables_extracted",
                "visual_regions_not_extracted",
                "vector_drawings",
                "raster_images",
            ],
            var_name="artifact",
            value_name="count",
        )
        fig = px.bar(
            plot_df,
            x="page",
            y="count",
            color="artifact",
            barmode="group",
            title="Extracted vs not text-extracted artifacts by page",
        )
        st.plotly_chart(fig, use_container_width=True)

# ── Tab: Extracted dates ──────────────────────────────────────────────────────

with tab_dates:
    st.subheader("Extracted dates")
    if dates_df.empty:
        st.warning("No dates were detected with the current text-layer date patterns.")
    else:
        # Filter by date type
        all_types = sorted(dates_df["date_type"].unique().tolist())
        selected_types = st.multiselect(
            "Filter by date type",
            options=all_types,
            default=all_types,
        )
        filtered_df = dates_df[dates_df["date_type"].isin(selected_types)]
        st.dataframe(filtered_df, use_container_width=True)

        col_pie, col_timeline = st.columns(2)

        with col_pie:
            counts = filtered_df["date_type"].value_counts().reset_index()
            counts.columns = ["date_type", "count"]
            fig = px.pie(counts, names="date_type", values="count", title="Extracted date types")
            st.plotly_chart(fig, use_container_width=True)

        with col_timeline:
            if not filtered_df.empty:
                fig_tl = px.scatter(
                    filtered_df,
                    x="date",
                    y="page",
                    color="date_type",
                    hover_data=["related_product", "confidence"],
                    title="Date occurrence by page",
                    labels={"date": "Date string", "page": "Page number"},
                )
                fig_tl.update_yaxes(autorange="reversed")
                st.plotly_chart(fig_tl, use_container_width=True)

# ── Tab: Extracted tables ─────────────────────────────────────────────────────

with tab_tables:
    st.subheader("Extracted table-like regions")
    if not result.tables:
        st.warning("No table-like regions were detected with the current settings.")
    else:
        for table in result.tables:
            header_label = " · header detected" if table.has_header else ""
            with st.expander(
                f"Page {table.page_number} — Table {table.table_index + 1}{header_label}",
                expanded=False,
            ):
                matrix = table_to_matrix(table)
                if table.has_header and len(matrix) > 1:
                    df = pd.DataFrame(matrix[1:], columns=matrix[0])
                else:
                    df = pd.DataFrame(matrix)
                st.dataframe(df, use_container_width=True)

# ── Tab: Not extracted ────────────────────────────────────────────────────────

with tab_not_extracted:
    st.subheader("Visual regions not extracted without OCR/CV")
    st.markdown(
        "These regions were detected from PDF structure as drawings or raster images. "
        "They are highlighted in red in the audit view. Their content is not extracted "
        "because this app intentionally does not use OCR or computer vision."
    )

    if visual_df.empty:
        st.success("No visual/non-text regions were detected with the current settings.")
    else:
        st.dataframe(visual_df, use_container_width=True)

# ── Tab: Page context ─────────────────────────────────────────────────────────

with tab_context:
    st.subheader("Page type and contextual extraction")
    context_rows = []
    for page in result.pages:
        row = {
            "page": page.page_number,
            "page_type": page.page_type,
            "lot_numbers": ", ".join(page.lot_numbers) if page.lot_numbers else "",
        }
        ctx = page.context
        row["vendor"] = ctx.vendor_info.company
        row["address"] = ctx.vendor_info.address
        row["phone"] = ctx.vendor_info.phone
        row["website"] = ctx.vendor_info.website
        row["signatory"] = ctx.signatory.name
        row["signatory_email"] = ctx.signatory.email
        context_rows.append(row)
    st.dataframe(pd.DataFrame(context_rows), use_container_width=True)

# ── Tab: Downloads ────────────────────────────────────────────────────────────

with tab_downloads:
    st.subheader("Download outputs")

    dl1, dl2, dl3, dl4 = st.columns(4)

    with dl1:
        if result.highlighted_pdf:
            st.download_button(
                "📄 Highlighted PDF",
                data=result.highlighted_pdf,
                file_name="verification_highlights.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

    with dl2:
        st.download_button(
            "📊 Tables (Excel)",
            data=tables_to_excel_bytes(result),
            file_name="extracted_tables.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    with dl3:
        st.download_button(
            "📅 Dates (CSV)",
            data=dates_to_csv_bytes(result.dates),
            file_name="extracted_dates.csv",
            mime="text/csv",
            use_container_width=True,
        )

    with dl4:
        st.download_button(
            "🗂 Full result (JSON)",
            data=result_to_json_str(result).encode("utf-8"),
            file_name="extraction_result.json",
            mime="application/json",
            use_container_width=True,
        )

# ── Footer warning ────────────────────────────────────────────────────────────

st.warning(
    "Manual review is required. Red highlighted regions may contain important information such as "
    "signatures, stamps, diagrams, or image-embedded text. "
    "This app intentionally does not use OCR or computer vision."
)

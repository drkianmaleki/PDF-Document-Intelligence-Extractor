from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

PageType = Literal["letter", "CoQ", "invoice", "purchase_order", "specification", "Unknown"]


class ExtractionConfig(BaseModel):
    """Validated extraction parameters exposed in the Streamlit sidebar."""

    gap_threshold: float = Field(default=20.0, ge=1.0, le=100.0)
    y_tolerance: float = Field(default=1.5, ge=0.1, le=10.0)
    min_rows: int = Field(default=2, ge=1, le=20)
    x_tolerance: float = Field(default=3.0, ge=0.1, le=20.0)
    min_graphic_size: float = Field(default=3.0, ge=0.0, le=100.0)
    render_zoom: float = Field(default=1.35, ge=0.5, le=3.0)
    max_file_mb: float = Field(default=50.0, ge=1.0, le=500.0)

    @model_validator(mode="after")
    def _validate_table_settings(self) -> "ExtractionConfig":
        if self.gap_threshold <= self.y_tolerance:
            raise ValueError("gap_threshold should be larger than y_tolerance")
        return self


class BoundingBox(BaseModel):
    x0: float
    y0: float
    x1: float
    y1: float

    @classmethod
    def from_rect(cls, rect) -> "BoundingBox":
        return cls(
            x0=round(float(rect.x0), 2),
            y0=round(float(rect.y0), 2),
            x1=round(float(rect.x1), 2),
            y1=round(float(rect.y1), 2),
        )

    def as_list(self) -> list[float]:
        return [self.x0, self.y0, self.x1, self.y1]


class VendorInfo(BaseModel):
    company: str = "Unknown"
    address: str = "Unknown"
    website: str = "Unknown"
    phone: str = "Unknown"


class SignatoryInfo(BaseModel):
    name: str = "Unknown"
    email: str = "Unknown"


class VendorContext(BaseModel):
    vendor_info: VendorInfo = Field(default_factory=VendorInfo)
    signatory: SignatoryInfo = Field(default_factory=SignatoryInfo)


class DateEntity(BaseModel):
    page_type: str
    related_product: str = ""
    extracted_data: str
    page_number: int = Field(ge=1)
    coordinate_box: BoundingBox
    date_type: str
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class TableCell(BaseModel):
    text: str
    bbox: BoundingBox


class PageTable(BaseModel):
    page_number: int = Field(ge=1)
    table_index: int = Field(ge=0)
    rows: list[list[TableCell]]
    has_header: bool = False


class GraphicRegion(BaseModel):
    """Visual region found in the PDF but not text-extracted without OCR/CV."""

    page_number: int = Field(ge=1)
    region_type: Literal["vector", "raster"]
    bbox: BoundingBox
    extracted_as_text: bool = False
    note: str = "Visual/non-text region detected; content not extracted without OCR/CV."


class GraphicSummary(BaseModel):
    vector: int = Field(ge=0)
    raster: int = Field(ge=0)


class PageExtraction(BaseModel):
    page_number: int = Field(ge=1)
    page_type: PageType
    context: VendorContext = Field(default_factory=VendorContext)
    entities: list[DateEntity] = Field(default_factory=list)
    tables: list[PageTable] = Field(default_factory=list)
    graphics: GraphicSummary
    visual_regions_not_extracted: list[GraphicRegion] = Field(default_factory=list)
    lot_numbers: list[str] = Field(default_factory=list)


class ExtractionSummaryRow(BaseModel):
    page: int = Field(ge=1)
    page_type: str
    dates_extracted: int = Field(ge=0)
    tables_extracted: int = Field(ge=0)
    visual_regions_not_extracted: int = Field(ge=0)
    vector_drawings: int = Field(ge=0)
    raster_images: int = Field(ge=0)


class ExtractionResult(BaseModel):
    filename: str
    page_count: int = Field(ge=0)
    dates: list[DateEntity]
    tables: list[PageTable]
    visual_regions: list[GraphicRegion]
    pages: list[PageExtraction]
    summary: list[ExtractionSummaryRow]
    highlighted_pdf: bytes | None = None

    model_config = {"arbitrary_types_allowed": True}

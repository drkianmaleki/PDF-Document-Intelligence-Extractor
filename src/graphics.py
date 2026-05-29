\
from __future__ import annotations

import fitz

from src.schemas import BoundingBox, ExtractionConfig, GraphicRegion


def detect_visual_regions(page: fitz.Page, config: ExtractionConfig) -> list[GraphicRegion]:
    """Detect visual/non-text PDF regions that are not extracted without OCR/CV.

    This does not perform OCR or computer vision. It only uses PDF structural
    metadata to locate vector drawings and raster images so the user can manually
    inspect them in the visual audit.
    """

    regions: list[GraphicRegion] = []
    page_number = page.number + 1

    for drawing in page.get_drawings():
        rect = drawing.get("rect")
        if rect and rect.width >= config.min_graphic_size and rect.height >= config.min_graphic_size:
            regions.append(
                GraphicRegion(
                    page_number=page_number,
                    region_type="vector",
                    bbox=BoundingBox.from_rect(rect),
                )
            )

    for image in page.get_images(full=True):
        for rect in page.get_image_rects(image[0]):
            if rect.width >= config.min_graphic_size and rect.height >= config.min_graphic_size:
                regions.append(
                    GraphicRegion(
                        page_number=page_number,
                        region_type="raster",
                        bbox=BoundingBox.from_rect(rect),
                    )
                )

    return regions

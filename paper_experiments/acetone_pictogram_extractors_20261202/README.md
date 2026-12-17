# Acetone page 4 pictogram extraction diagnostic — 2026-12-02

Scope: one PDF page (page 4, Section 5.1 plus Section 6), original full PDF with
page selection. No model API calls, GT changes, production changes, or benchmark
reruns. Current installed versions: PyMuPDF 2.1, PyMuPDF4LLM 2.1, Docling 2.150.0.
These are current-environment observations, not a reconstruction of frozen R3
converter versions. The existing frozen PyMuPDF4LLM text cache also lacks the icon.

| Method | Captures extinguisher icon? | Output available to text model |
| --- | --- | --- |
| PyMuPDF get_text | No | Native text only |
| PyMuPDF get_images / image info | No | Only embedded raster image here is Roth logo |
| PyMuPDF vector inspection/render | Drawing geometry/render preserves it | No semantic label |
| PyMuPDF4LLM defaults, pages=[3] | No icon in Markdown | No image reference or semantic label |
| PyMuPDF4LLM write_images=True, pages=[3] | Yes, rasterized graphic crop | Markdown image path, empty alt text; no semantic label |
| Docling default converter, page_range=(4,4) | Yes, picture region #/pictures/1 | Default Markdown only <!-- image -->; no semantic label |

PyMuPDF4LLM exported two pictures (extinguisher and Section 6 warning icon).
`images/*-0004-06.png` visually verified as the extinguisher. Docling found three
pictures (logo, extinguisher, warning icon); picture1 bbox converted from bottom-left
coordinates and rendered to `docling-picture1.png`, visually verified. Default
Docling structured output retains its bounding box but no image bytes/description.
The icon consists of vector paths (approximately x=74.5–117, y=158.6–201.1 pt in
top-left page coordinates), explaining why embedded-image enumeration misses it.

The production workflow passes converter Markdown as text. Exporting an image path
or placeholder alone does not send its pixels to the LLM or prove recognition as a
fire extinguisher. Vision input or a separate image-description/classification step
would be required to add that semantic information; neither was tested here.
PyMuPDF4LLM used local RapidOCR; Docling used local cached models with HF_HUB_OFFLINE=1.
No extra picture-description enrichment enabled. Single-page result, not a general
converter recall comparison. OCR of graphical symbols is not semantic recognition.

Evidence: check.py, check_docling.py, all raw Markdown/structured JSON, package
versions and vector/image inspection in inspection.json, Docling status/log, source
page rendering, original PyMuPDF4LLM crops and bbox-rendered Docling crop.

![DrawQuery — computer vision proposals and schema-to-SQL tooling](assets/readme/drawquery-banner.svg)

# DrawQuery · Sketch to Schema

> **Current public site** (the redesign shown below is local and not deployed): [aayushx9.github.io/DrawQuery](https://aayushx9.github.io/DrawQuery/) · **Repository:** [Aayushx9/DrawQuery](https://github.com/Aayushx9/DrawQuery)

DrawQuery explores an ER-sketch-to-DDL workflow. OpenCV proposes rectangular regions and connector strokes; a reviewed transcript supplies entity names, attributes, keys, and relationships; Python generates DDL and tests the saved sample with SQLite.

![DrawQuery workbench showing the sample sketch, actual OpenCV proposals, reviewed schema, and SQLite-validated SQL](assets/readme/drawquery-interactive-demo.png)

[View the full-page website capture](assets/readme/drawquery-site-final-capture.png)

## Conversion path

![DrawQuery workflow from sketch through OpenCV proposals, reviewed transcript, DDL, and SQLite sample validation](assets/readme/drawquery-workflow.svg)

The bundled `customers` / `orders` fixture yields two box candidates, one connector candidate, and SQLite-accepted DDL. The text is explicitly supplied; the saved result is not OCR output.

## Technology stack

Python, OpenCV, NumPy, Pillow, optional pytesseract/Tesseract, SQLite, and Gradio; the static workbench uses HTML, CSS, and JavaScript for image preview and transcript-to-DDL preview.

![Actual Python OpenCV proposals on the bundled ER sketch](assets/plots/sketch-detection.png)

## Run locally

```bash
python -m venv .venv
# Activate the environment, then:
python -m pip install -r requirements.txt
python -m src.demo                 # generate the actual CV/SQLite sample outputs
python -m src.app                  # image + transcript UI at http://127.0.0.1:7860
python -m pytest -q
python -m http.server 8000 --directory docs   # static website at localhost:8000
```

The static workbench previews an uploaded image and builds a restricted SQL preview from edited transcript text. It does not run OpenCV or SQLite on arbitrary browser input. The sample's detection overlay and SQLite status are saved outputs from Python.

## Notebook, conventions, and known issue

- [Full executable notebook](notebooks/FULL_NOTEBOOK_DrawQuery.ipynb) · [Open in Colab](https://colab.research.google.com/github/Aayushx9/DrawQuery/blob/main/notebooks/FULL_NOTEBOOK_DrawQuery.ipynb)
- [Compact walkthrough](notebooks/demo.ipynb)
- Supported transcript: `customers: id*, name` and `orders -> customers: customer_id`. OCR requires both `pytesseract` and the separate Tesseract executable.

**Known source issue:** the Python SQL generator does not safely escape arbitrary identifiers; a crafted attribute can inject additional DDL into its `executescript` validation. Avoid untrusted transcripts in the Python path until identifiers are allowlisted/escaped. The browser preview rejects punctuation in identifiers and does not claim SQLite validation for custom input. No ViT, arbitrary retrieval backend, or external dataset is included. **Author:** Aayush Bharadwaj. No project license is selected.

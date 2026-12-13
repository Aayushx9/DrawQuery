# DrawQuery — Diagram to SQL

> **Project website: [DrawQuery on GitHub Pages](https://aayushx9.github.io/DrawQuery/)** — verified live (HTTP 200; title matched on 2026-12-12).  
> Repository: [Aayushx9/DrawQuery](https://github.com/Aayushx9/DrawQuery)

DrawQuery turns a clean ER-style sketch into a starting SQL schema. OpenCV proposes entity-box regions and connector strokes; reviewed text or optional OCR supplies labels; a schema parser emits SQL DDL and validates it with SQLite.

![DrawQuery app after uploading an ER sketch and generating SQLite-validated SQL](assets/screenshots/interactive-demo.png)

## Features and workflow

1. Upload an image and detect rectangular entity regions and connector candidates with OpenCV.
2. Provide or review a transcript; optionally use Tesseract OCR when its Python package and system executable are installed.
3. Parse entity attributes, primary keys, and explicitly transcribed relationships.
4. Generate `CREATE TABLE` statements and test them in an in-memory SQLite database.
5. Inspect geometry proposals, structured schema, SQL, and validation status in the Gradio interface.

## Run locally

```bash
python -m venv .venv
# Activate the environment, then:
python -m pip install -r requirements.txt
python -m src.demo                 # run the bundled reproducible sketch example
python -m src.app                  # launch at http://127.0.0.1:7860
python -m pytest -q
```

For OCR, install the separate Tesseract executable for your OS. The bundled sample uses an explicit transcript and does not depend on OCR.

## Notebook

- Full executable notebook: [`notebooks/FULL_NOTEBOOK_DrawQuery.ipynb`](notebooks/FULL_NOTEBOOK_DrawQuery.ipynb)
- [Google Colab link — pending upload of this notebook to the repository](https://colab.research.google.com/github/Aayushx9/DrawQuery/blob/main/notebooks/FULL_NOTEBOOK_DrawQuery.ipynb)

The notebook uses the project modules and launches the same Gradio UI. Its Colab tunnel is a temporary session demo.

## Results and limitations

The bundled sketch produces two entity-box candidates and one connector candidate; the supplied transcript describes the `customers` / `orders` relationship and produces SQLite-valid DDL. CV geometry alone does not infer semantic relationships. Handwriting, poor contrast, ambiguous cardinality, and unrecognized labels require correction. This is an OpenCV/transcript/SQLite prototype, not a Vision Transformer or a guaranteed sub-three-second system.

## Credits and license

The sample diagram is a project fixture; no external training dataset is used. No project license has been selected. GitHub Pages displays static project material and does not run the Python conversion pipeline.

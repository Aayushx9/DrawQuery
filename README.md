# DrawQuery

<p align="justify">Turn a boxes-and-lines entity relationship diagram into SQL. OpenCV finds entities and connectors, a pretrained OCR model reads the text offline, and rules build an editable schema that is checked in SQLite. No paid API.</p>

![DrawQuery application](showcase/assets/app-results.png)

## Setup
Python 3.10 to 3.12 (`rapidocr-onnxruntime` does not support 3.13).
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
python -m src.evaluation.benchmark
python -m pytest -q
```
On a headless Linux server OpenCV may also need the system package `libgl1`.

Notebook: [notebooks/project_experiment.ipynb](notebooks/project_experiment.ipynb) or [open in Colab](https://colab.research.google.com/github/Aayushx9/DrawQuery/blob/main/notebooks/project_experiment.ipynb).

## Drawing convention
Each entity is a closed rectangle with its name on top and one attribute per line. Mark keys `PK` and `FK`. Connect related boxes with a line that does not cross others, and write `1` or `N` near the ends. Then review the warnings, edit the schema text and download the SQL.

## Results
Synthetic diagrams with printed text. "Exact" means every entity, attribute and key matched.

| Condition | Diagrams | Exact | FK precision | FK recall |
|---|---|---|---|---|
| straight / fk | 20 | 20 | 1.0 | 1.0 |
| straight / cardinality | 20 | 20 | 1.0 | 1.0 |
| wobbly / fk | 20 | 20 | 1.0 | 1.0 |
| wobbly / cardinality | 20 | 20 | 1.0 | 1.0 |
| rotated 3 degrees / fk | 20 | 13 | 0.973 | 0.973 |
| rotated 3 degrees / cardinality | 20 | 11 | 1.0 | 1.0 |
| blur and noise / fk | 20 | 19 | 1.0 | 1.0 |
| blur and noise / cardinality | 20 | 20 | 1.0 | 1.0 |
| half resolution / fk | 20 | 20 | 1.0 | 1.0 |
| half resolution / cardinality | 20 | 20 | 1.0 | 1.0 |
| very wobbly / fk | 20 | 1 | 0.143 | 0.027 |
| very wobbly / cardinality | 20 | 1 | 0.2 | 0.027 |

Rotated and half-resolution cases informed the preprocessing, so they are not independent tests. Real handwriting was not evaluated.

## Documentation
[Architecture and safety](docs/ARCHITECTURE.md) · [Data and evaluation](docs/DATA.md) · [Changelog](CHANGELOG.md) · [Test report](TEST_REPORT.md)

## Limitations and future work
No Chen notation, crossing connectors or composite foreign keys. Very shaky lines fail. The Draw tab needs legible lettering, which is hard with a mouse. Next: collect labelled hand-drawn diagrams, improve box detection and support crow's-foot symbols.

## License
MIT, see [LICENSE](LICENSE). OCR models are PaddleOCR models distributed with RapidOCR (Apache 2.0).

# UXPosed

<p align="justify">An evidence-first audit of web pages for dark patterns. Explainable rules over wording and markup, plus a small text classifier, with severity, confidence and a downloadable report. No paid API and no execution of page scripts.</p>

![UXPosed application](showcase/assets/app-results.png)

## Run
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
python -m src.evaluation.benchmark
python -m pytest -q
```
Notebook: [notebooks/project_experiment.ipynb](notebooks/project_experiment.ipynb) or [open in Colab](https://colab.research.google.com/github/Aayushx9/UXPosed/blob/main/notebooks/project_experiment.ipynb).

## Results
2356 labelled strings from 1248 pages, 5-fold cross-validation grouped by page. ROC-AUC of the classifier: 0.985.

| Approach | Precision | Recall | F1 |
|---|---|---|---|
| Classifier at 0.5 | 0.964 | 0.939 | 0.951 |
| Classifier at 0.8 (app default) | 0.992 | 0.84 | 0.91 |
| Text rules | 0.998 | 0.474 | 0.642 |

These figures describe short, balanced e-commerce text. Expect more false alarms on real pages.

## URL fetching
Off by default. Set `UXPOSED_ALLOW_FETCH=1` only on a machine you control. See [security notes](docs/ARCHITECTURE.md).

## Documentation
[Architecture and security](docs/ARCHITECTURE.md) · [Data and evaluation](docs/DATA.md) · [Changelog](CHANGELOG.md) · [Test report](TEST_REPORT.md)

## Limitations and future work
No rendering, image, stylesheet or script-behaviour analysis; English only; rules miss paraphrases. Next: label general web text, add rendered-layout checks and calibrate confidence.

## License
Code: MIT ([LICENSE](LICENSE)). Dataset: [ec-darkpattern](https://github.com/yamanalab/ec-darkpattern), Apache 2.0 ([copy](data/DATASET-LICENSE)).

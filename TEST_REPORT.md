# Test report
## Run (Linux x86_64, Python 3.12)
- `pytest`: 28 passed, also in a clean virtual environment from `requirements.txt`.
- Covered: schema round trip, foreign key enforcement, 14 malformed or injection inputs, unsafe identifiers, ambiguity and low-confidence warnings, unusable and corrupt images, sketch-format input.
- Browser (headless Chromium): upload, read, edit schema, regenerate, download `.sql`, execute it in SQLite. Injection text rejected. A rectangle drawn on the Draw canvas reached the pipeline and returned the "no text" message.
- A successful read from a sketch was tested with a synthetic transparent image, not by hand-drawing text.
- OCR ran with networking disabled (no network namespace).
- Notebook: all cells executed, including app launch. Evaluation: see `results/summary.json`.
- Showcase at 1280px and 375px: buttons operated, no console errors, overflow or broken images; axe-core reported no violations.

## Not run
Real handwriting or photographed diagrams, Google Colab, Windows, macOS, other browsers, screen readers, live deployment, external security review.
The Colab setup clones the GitHub repository, so it works only after these files are pushed.

# Test report
## Run
- `pytest`: 23 passed (rule categories, neutral page, script removal, report escaping, bad HTML, 14 blocked URL forms, fetch disabled by default, private redirect).
- Cross-validation. Notebook: all cells executed locally, including app launch.
- App: example page audited in headless Chromium.
- Showcase at 1280px and 375px: all notes selected, no console errors or overflow, axe-core reported no violations.

## Not run
A successful live URL fetch (including HTTPS), file upload through the browser, report download click, Google Colab, clean-environment install, Windows or macOS, other browsers, screen readers, live deployment, external security review.

The Colab setup clones the GitHub repository, so it works only after these files are pushed.

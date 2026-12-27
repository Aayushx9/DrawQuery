"""UXPosed Gradio app. Run: python app.py"""
import json
import tempfile
from collections import Counter
from pathlib import Path
import gradio as gr
from src.core.audit import audit, to_markdown
from src.processing.fetch import fetch, enabled

EXAMPLE = (Path(__file__).parent / "data/example.html").read_text()
COLUMNS = ["severity", "category", "confidence", "basis", "evidence", "selector", "why", "fix"]

def read_upload(path):
    if not path:
        return gr.update()
    p = Path(path)
    if p.stat().st_size > 2_000_000:
        raise gr.Error("File is larger than 2 MB.")
    return p.read_text(errors="replace")

def load_url(url):
    try:
        return fetch(url)
    except ValueError as e:
        raise gr.Error(str(e))

def export(text, suffix):
    f = tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False, encoding="utf-8")
    f.write(text); f.close()
    return f.name

def analyse(html, use_model, threshold):
    try:
        r = audit(html, use_model, float(threshold))
    except ValueError as e:
        raise gr.Error(str(e))
    if not r["findings"]:
        return (f"No patterns found in {r['blocks']} text blocks. This does not certify the page: "
                "layout, images and script-driven behaviour are not analysed."), [], None, None
    cats = ", ".join(f"{k} ({v})" for k, v in Counter(f["category"] for f in r["findings"]).most_common())
    text = (f"### {len(r['findings'])} findings for review\nHigh {r['counts'].get('high', 0)}, "
            f"medium {r['counts'].get('medium', 0)}, low {r['counts'].get('low', 0)}. {cats}.")
    rows = [[f[c] for c in COLUMNS] for f in r["findings"]]
    return text, rows, export(to_markdown(r), ".md"), export(json.dumps(r, indent=2), ".json")

def build():
    with gr.Blocks(title="UXPosed") as demo:
        gr.Markdown("# UXPosed\nFind wording and markup that may pressure or mislead people. "
                    "Page scripts are never run. Treat findings as leads to check.")
        with gr.Row():
            with gr.Column():
                upload = gr.File(label="Upload an HTML file", file_types=[".html", ".htm"], type="filepath")
                html = gr.Code(label="HTML source", language="html", lines=14, max_lines=18)
                example = gr.Button("Load example page")
                with gr.Accordion("Fetch from a URL", open=False):
                    url = gr.Textbox(label="Page URL", interactive=enabled(),
                                     placeholder="https://..." if enabled() else "Disabled. Set UXPOSED_ALLOW_FETCH=1 to enable.")
                    get = gr.Button("Fetch HTML", interactive=enabled())
                use_model = gr.Checkbox(True, label="Also use the text classifier")
                threshold = gr.Slider(0.5, 0.99, 0.8, step=0.01, label="Classifier threshold")
                run = gr.Button("Audit page", variant="primary")
            with gr.Column(scale=2):
                summary = gr.Markdown("Upload, paste or load a page, then run the audit.")
                table = gr.Dataframe(headers=COLUMNS, interactive=False, wrap=True)
                with gr.Row():
                    md = gr.File(label="Report (Markdown)")
                    js = gr.File(label="Report (JSON)")
        upload.change(read_upload, upload, html)
        example.click(lambda: EXAMPLE, None, html)
        get.click(load_url, url, html)
        run.click(analyse, [html, use_model, threshold], [summary, table, md, js])
    return demo

if __name__ == "__main__":
    build().queue().launch(max_file_size="2mb")

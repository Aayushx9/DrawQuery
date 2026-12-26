"""DrawQuery Gradio app. Run: python app.py"""
from pathlib import Path
import gradio as gr
from src.core.pipeline import analyse, generate, relationships

DATA = Path(__file__).parent / "data"

def read(image):
    if image is None:
        raise gr.Error("Upload an image, draw a diagram or load an example first.")
    if isinstance(image, dict):
        image = image.get("composite")
    try:
        r = analyse(image)
    except ValueError as e:
        raise gr.Error(str(e))
    notes = "\n".join(f"- {w}" for w in r["warnings"]) or "No ambiguities were detected. Still check names and keys."
    return (r["overlay"], "### Please check\n" + notes, r["text"], *build_sql(r["text"]))

def build_sql(text):
    try:
        sql, info, path, tables = generate(text)
    except ValueError as e:
        return f"**Not valid:** {e}", "", None, []
    status = f"SQLite accepted {info['tables']} tables and {info['foreign_keys']} foreign keys."
    return status, sql, path, [list(r) for r in relationships(tables)]

def build():
    with gr.Blocks(title="DrawQuery") as demo:
        gr.Markdown("# DrawQuery\nTurn a boxes-and-lines ER diagram into SQL. Draw each entity as a rectangle with its name on top, "
                    "attributes inside, `PK`/`FK` markers, and `1`/`N` beside lines. Neat, level, printed lettering works best.")
        with gr.Row():
            with gr.Column():
                with gr.Tab("Upload"):
                    upload = gr.Image(type="pil", label="Diagram image", sources=["upload", "clipboard"])
                    read_upload = gr.Button("Read diagram", variant="primary")
                    with gr.Row():
                        ex1 = gr.Button("Example: PK and FK")
                        ex2 = gr.Button("Example: 1 and N")
                with gr.Tab("Draw"):
                    sketch = gr.Sketchpad(type="pil", label="Freehand (experimental)", canvas_size=(1000, 700))
                    read_sketch = gr.Button("Read drawing", variant="primary")
                detected = gr.Image(label="Detected boxes and links", interactive=False)
                notes = gr.Markdown()
            with gr.Column():
                schema = gr.Textbox(label="Interpreted schema (edit me)", lines=16, max_lines=30)
                update = gr.Button("Regenerate SQL from schema")
                status = gr.Markdown("The schema and SQL appear here.")
                sql = gr.Code(label="SQL", language="sql")
                download = gr.File(label="Download .sql")
                links = gr.Dataframe(headers=["table", "column", "references", "key"], label="Relationships", interactive=False)
        outputs = [detected, notes, schema, status, sql, download, links]
        ex1.click(lambda: str(DATA / "example_keys.png"), None, upload)
        ex2.click(lambda: str(DATA / "example_cardinality.png"), None, upload)
        read_upload.click(read, upload, outputs)
        read_sketch.click(read, sketch, outputs)
        update.click(build_sql, schema, [status, sql, download, links])
    return demo

if __name__ == "__main__":
    build().queue().launch(max_file_size="8mb")

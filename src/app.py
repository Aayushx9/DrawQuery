"""Interactive Gradio wrapper for DrawQuery's OpenCV/schema/SQLite pipeline."""
from __future__ import annotations

from pathlib import Path
import tempfile

import gradio as gr
from PIL import Image, ImageDraw

from src.sketch_to_sql import (detect_connectors, detect_entity_boxes, generate_sql,
    parse_transcription, validate_sql)

SAMPLE_IMAGE = Path(__file__).resolve().parents[1] / "data" / "sample-er-sketch.png"
SAMPLE_TRANSCRIPT = "customers: id*, name, email\norders: id*, customer_id, created_at\norders -> customers: customer_id"


def convert_diagram(image_path: str | None, transcript: str | None):
    if not image_path:
        return None, {}, "", {"error": "Upload an ER-style diagram."}
    try:
        boxes = detect_entity_boxes(image_path)
        connectors = detect_connectors(image_path)
        transcription = transcript.strip() if transcript and transcript.strip() else None
        if transcription is None:
            from src.sketch_to_sql import ocr_region
            transcription = "\n".join(ocr_region(image_path, box) for box in boxes)
        schema = parse_transcription(transcription)
        sql = generate_sql(schema)
        valid, message = validate_sql(sql)
        annotated = Image.open(image_path).convert("RGB")
        draw = ImageDraw.Draw(annotated)
        for index, (x, y, w, h) in enumerate(boxes, 1):
            draw.rectangle((x, y, x + w, y + h), outline="#d8674f", width=5)
            draw.text((x + 4, max(0, y - 20)), f"Entity candidate {index}", fill="#bd4935")
        for line in connectors:
            draw.line((*line["start"], *line["end"]), fill="#167f72", width=5)
        temp = tempfile.NamedTemporaryFile(prefix="drawquery-", suffix=".png", delete=False)
        temp.close(); annotated.save(temp.name)
        report = {"entity_box_candidates": len(boxes), "connector_candidates": len(connectors),
                  "entities": len(schema.entities), "relationships": len(schema.relationships),
                  "transcription": "manual/reviewed" if transcript and transcript.strip() else "OCR",
                  "sqlite_valid": valid, "validation": message,
                  "limitations": "CV geometry is a proposal; verify labels and relationships before using generated DDL."}
        return temp.name, schema.to_dict(), sql, report
    except Exception as exc:
        return None, {}, "", {"error": f"Conversion failed: {type(exc).__name__}: {exc}"}


def build_demo():
    with gr.Blocks(title="DrawQuery · ER sketch to SQL") as demo:
        gr.Markdown("# DrawQuery\nUpload a clean ER-style diagram. OpenCV proposes boxes and connector strokes; provide or verify the text transcript, then inspect the SQLite-validated DDL.")
        with gr.Row():
            image = gr.Image(label="Diagram image", type="filepath", value=str(SAMPLE_IMAGE))
            with gr.Column():
                transcript = gr.Textbox(label="Reviewed schema transcription (recommended)", lines=7,
                    value=SAMPLE_TRANSCRIPT, info="This default matches the bundled sample. Replace it for a different image, or clear it to try optional Tesseract OCR.")
                convert = gr.Button("Detect schema and generate SQL", variant="primary")
                status = gr.JSON(label="Detection and validation report")
        with gr.Row():
            preview = gr.Image(label="OpenCV geometry proposals")
            schema = gr.JSON(label="Structured schema")
        sql = gr.Code(label="Generated SQL", language="sql")
        convert.click(convert_diagram, [image, transcript], [preview, schema, sql, status])
    return demo


if __name__ == "__main__":
    build_demo().launch(server_name="127.0.0.1", server_port=7860, share=False)

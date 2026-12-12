"""Render a diagram fixture, detect entity rectangles and validate generated DDL."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.sketch_to_sql import detect_entity_boxes, detect_connectors, parse_transcription, generate_sql, validate_sql


TRANSCRIPT = """customers: id*, name, email
orders: id*, customer_id, created_at
orders -> customers: customer_id"""


def main():
    root = Path(__file__).resolve().parents[1]
    data = root / "data"; data.mkdir(exist_ok=True)
    image_path = data / "sample-er-sketch.png"
    image = Image.new("RGB", (1000, 480), "#fbfaf6")
    draw = ImageDraw.Draw(image)
    try: font = ImageFont.truetype("arial.ttf", 24)
    except OSError: font = ImageFont.load_default()
    boxes = [(90, 115, 380, 365), (620, 115, 910, 365)]
    for box, title, lines in zip(boxes, ["CUSTOMERS", "ORDERS"],
        [["id*", "name", "email"], ["id*", "customer_id", "created_at"]]):
        draw.rounded_rectangle(box, radius=8, outline="#242a2d", width=4, fill="white")
        draw.text((box[0] + 24, box[1] + 18), title, fill="#243e45", font=font)
        for index, line in enumerate(lines): draw.text((box[0] + 25, box[1] + 75 + index * 48), line, fill="#343b3c", font=font)
    draw.line((380, 240, 620, 240), fill="#345c62", width=4)
    draw.polygon([(620, 240), (600, 228), (600, 252)], fill="#345c62")
    draw.text((448, 198), "one-to-many", fill="#5a6462", font=font)
    image.save(image_path)
    detected = detect_entity_boxes(image_path, min_area=2500)
    connectors = detect_connectors(image_path)
    schema = parse_transcription(TRANSCRIPT)
    sql = generate_sql(schema); valid, message = validate_sql(sql)
    annotated = image.copy(); overlay = ImageDraw.Draw(annotated)
    for index, box in enumerate(detected, 1):
        x, y, w, h = box; overlay.rectangle((x, y, x + w, y + h), outline="#dd654d", width=5)
        overlay.text((x, y - 32), f"CV candidate {index}", fill="#b64032", font=font)
    for line in connectors:
        overlay.line((*line["start"], *line["end"]), fill="#167f72", width=7)
    plots = root / "assets" / "plots"; plots.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    axes[0].imshow(image); axes[0].set_title("Input · supported ER convention"); axes[0].axis("off")
    axes[1].imshow(annotated); axes[1].set_title(f"OpenCV rectangle candidates: {len(detected)}"); axes[1].axis("off")
    fig.tight_layout(); fig.savefig(plots / "sketch-detection.png", dpi=160); plt.close(fig)
    results = root / "results"; results.mkdir(exist_ok=True)
    (results / "sample-schema.json").write_text(json.dumps(schema.to_dict(), indent=2), encoding="utf8")
    (results / "generated.sql").write_text(sql + "\n", encoding="utf8")
    report = {"detected_box_candidates": len(detected), "connector_candidates": len(connectors),
              "schema_entities": len(schema.entities),
              "relationships": len(schema.relationships), "sqlite_valid": valid,
              "validation": message, "transcription": TRANSCRIPT,
              "caveat": "Text in this reproducible fixture is supplied explicitly; OCR is an optional Tesseract adapter."}
    (results / "conversion-summary.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(json.dumps(report, indent=2)); print(sql)


if __name__ == "__main__": main()

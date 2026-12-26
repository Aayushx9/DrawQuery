"""Shared by the app and the notebook."""
import tempfile
import cv2
from .interpret import interpret
from .schema import parse_text, to_sql, to_text, validate

def overlay(result):
    img = cv2.cvtColor(result["gray"], cv2.COLOR_GRAY2RGB)
    boxes = result["boxes"]
    for link in result["links"]:
        a, b = boxes[link["a"]], boxes[link["b"]]
        cv2.line(img, ((a[0] + a[2]) // 2, (a[1] + a[3]) // 2), ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2), (230, 110, 20), 2)
    for i, (x0, y0, x1, y1) in enumerate(boxes):
        cv2.rectangle(img, (x0, y0), (x1, y1), (20, 110, 220), 3)
        cv2.putText(img, str(i + 1), (x1 - 24, y0 + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (20, 110, 220), 2)
    return img

def relationships(tables):
    return [(t.name, c.name, c.ref[0], c.ref[1]) for t in tables for c in t.columns if c.ref]

def analyse(source):
    r = interpret(source)
    return dict(text=to_text(r["tables"]), warnings=r["warnings"], overlay=overlay(r), tables=r["tables"])

def generate(text):
    """Validate edited schema text and return (sql, summary, path to .sql file)."""
    tables = parse_text(text)
    info, sql = validate(tables), to_sql(tables)
    with tempfile.NamedTemporaryFile("w", suffix=".sql", delete=False, encoding="utf-8") as f:
        f.write(sql)
    return sql, info, f.name, tables

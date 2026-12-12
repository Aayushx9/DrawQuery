"""OpenCV-assisted ER-sketch parsing and validated SQLite DDL generation.

Supported convention: rectangular entity boxes, one entity per box, and text
labels placed inside. OCR can be provided by Tesseract; a manual transcript is
available for reproducible operation when the executable is not installed.
"""
from __future__ import annotations

import re
import sqlite3
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np


@dataclass
class Entity:
    name: str
    attributes: list[str] = field(default_factory=list)
    primary_key: str | None = None


@dataclass
class Relationship:
    source: str
    target: str
    cardinality: str = "many-to-one"
    foreign_key: str | None = None


@dataclass
class Schema:
    entities: list[Entity]
    relationships: list[Relationship] = field(default_factory=list)

    def validate(self) -> "Schema":
        if not self.entities:
            raise ValueError("Schema must contain at least one entity")
        names = [e.name for e in self.entities]
        if len(names) != len(set(names)):
            raise ValueError("Entity names must be unique")
        known = set(names)
        for entity in self.entities:
            if not entity.name or not entity.attributes:
                raise ValueError("Each entity needs a name and at least one attribute")
            if entity.primary_key and entity.primary_key not in entity.attributes:
                raise ValueError(f"Primary key {entity.primary_key} is not an attribute of {entity.name}")
        for rel in self.relationships:
            if rel.source not in known or rel.target not in known:
                raise ValueError("Relationship endpoints must reference known entities")
        return self

    def to_dict(self) -> dict:
        return {"entities": [asdict(e) for e in self.entities],
                "relationships": [asdict(r) for r in self.relationships]}


def preprocess_image(image_path: str | Path):
    try:
        import cv2
    except ImportError as exc:  # pragma: no cover
        raise ImportError("Install opencv-python-headless for image preprocessing") from exc
    image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError(f"Could not read image: {image_path}")
    blurred = cv2.GaussianBlur(image, (5, 5), 0)
    return cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]


def detect_entity_boxes(image_path: str | Path, min_area: int = 2500) -> list[tuple[int, int, int, int]]:
    """Detect large rectangular contours; handwriting and diamonds remain ambiguous."""
    import cv2
    mask = preprocess_image(image_path)
    contours, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    boxes = []
    for contour in contours:
        x, y, width, height = cv2.boundingRect(contour)
        area = width * height
        ratio = width / max(height, 1)
        if area >= min_area and 0.8 <= ratio <= 4.2:
            perimeter = cv2.arcLength(contour, True)
            polygon = cv2.approxPolyDP(contour, 0.035 * perimeter, True)
            if len(polygon) >= 4:
                boxes.append((x, y, width, height))
    # A connector can join otherwise separate entity outlines into one outer contour.
    # Drop that enclosing contour when it contains multiple smaller candidates.
    filtered = []
    for box in boxes:
        x, y, width, height = box
        children = 0
        for other in boxes:
            if other == box:
                continue
            ox, oy, ow, oh = other
            if (x <= ox and y <= oy and x + width >= ox + ow and y + height >= oy + oh
                    and ow * oh < width * height * 0.65):
                children += 1
        if children < 2:
            filtered.append(box)
    # De-duplicate nearly identical nested contours of the same hand-drawn rectangle.
    unique = []
    for box in sorted(filtered, key=lambda b: b[2] * b[3], reverse=True):
        x, y, width, height = box
        duplicate = False
        for ux, uy, uw, uh in unique:
            intersection = max(0, min(x + width, ux + uw) - max(x, ux)) * max(0, min(y + height, uy + uh) - max(y, uy))
            union = width * height + uw * uh - intersection
            if union and intersection / union > 0.8:
                duplicate = True
                break
        if not duplicate:
            unique.append(box)
    return sorted(unique, key=lambda box: (box[1], box[0]))


def detect_connectors(image_path: str | Path, min_length: int = 55) -> list[dict]:
    """Find likely straight relationship strokes between detected entity boxes."""
    import cv2
    image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError(f"Could not read image: {image_path}")
    boxes = detect_entity_boxes(image_path)
    edges = cv2.Canny(image, 50, 150, apertureSize=3)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=35,
                            minLineLength=min_length, maxLineGap=12)
    if lines is None:
        return []
    candidates = []
    for raw in np.asarray(lines).reshape(-1, 4):
        x1, y1, x2, y2 = map(int, raw)
        length = float(np.hypot(x2 - x1, y2 - y1))
        if length < min_length:
            continue
        center_x, center_y = (x1 + x2) / 2, (y1 + y2) / 2
        if any(x - 5 <= center_x <= x + w + 5 and y - 5 <= center_y <= y + h + 5
               for x, y, w, h in boxes):
            continue
        def box_edge(point):
            px, py = point
            for index, (bx, by, bw, bh) in enumerate(boxes):
                near_horizontal = by - 12 <= py <= by + bh + 12
                near_vertical = bx - 12 <= px <= bx + bw + 12
                distances = []
                if near_horizontal:
                    distances.extend([abs(px - bx), abs(px - (bx + bw))])
                if near_vertical:
                    distances.extend([abs(py - by), abs(py - (by + bh))])
                if distances and min(distances) <= 35:
                    return index
            return None
        first_box = box_edge((x1, y1))
        second_box = box_edge((x2, y2))
        if first_box is None or second_box is None or first_box == second_box:
            continue
        orientation = "horizontal" if abs(y2 - y1) <= 8 else "vertical" if abs(x2 - x1) <= 8 else "diagonal"
        candidates.append({"start": [x1, y1], "end": [x2, y2], "length_px": round(length, 1),
                           "orientation": orientation})
    # Merge Hough fragments that describe the same drawn stroke.
    unique = []
    for line in sorted(candidates, key=lambda item: item["length_px"], reverse=True):
        x1, y1 = line["start"]; x2, y2 = line["end"]
        if any(max(abs(x1 - old["start"][0]), abs(y1 - old["start"][1]),
                   abs(x2 - old["end"][0]), abs(y2 - old["end"][1])) < 18
               for old in unique):
            continue
        unique.append(line)
    return unique


def ocr_region(image_path: str | Path, box: tuple[int, int, int, int]) -> str:
    """OCR one entity region with Tesseract when its Python and system packages exist."""
    try:
        import cv2
        import pytesseract
    except ImportError as exc:  # pragma: no cover
        raise ImportError("Install pytesseract and the Tesseract OCR executable") from exc
    image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
    x, y, width, height = box
    crop = image[y:y + height, x:x + width]
    return pytesseract.image_to_string(crop, config="--psm 6").strip()


def parse_transcription(text: str) -> Schema:
    """Parse explicit lines: `Entity: attr*, attr`; `A -> B: a_id` relationships."""
    entities, relationships = [], []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        relation = re.fullmatch(r"([\w ]+)\s*->\s*([\w ]+)(?:\s*:\s*([\w ]+))?", line)
        if relation:
            relationships.append(Relationship(relation.group(1).strip(), relation.group(2).strip(),
                                               foreign_key=(relation.group(3) or "").strip() or None))
            continue
        match = re.fullmatch(r"([\w ]+)\s*:\s*(.+)", line)
        if not match:
            raise ValueError(f"Unrecognized schema line: {line}")
        name = match.group(1).strip()
        attrs = [a.strip() for a in match.group(2).split(",") if a.strip()]
        pk = next((a.rstrip("*").strip() for a in attrs if a.endswith("*")), None)
        entities.append(Entity(name, [a.rstrip("*").strip() for a in attrs], pk))
    return Schema(entities, relationships).validate()


def generate_sql(schema: Schema) -> str:
    schema.validate()
    statements = []
    names = {e.name for e in schema.entities}
    for entity in schema.entities:
        columns = []
        for attr in entity.attributes:
            sql_type = "INTEGER" if attr.lower().endswith("_id") or attr.lower() == "id" else "TEXT"
            definition = f'    "{attr}" {sql_type}'
            if attr == entity.primary_key:
                definition += " PRIMARY KEY"
            columns.append(definition)
        for rel in schema.relationships:
            if rel.source == entity.name:
                fk = rel.foreign_key or f"{rel.target.lower().replace(' ', '_')}_id"
                if fk not in entity.attributes:
                    columns.append(f'    "{fk}" INTEGER')
                target = next(e for e in schema.entities if e.name == rel.target)
                target_key = target.primary_key or "id"
                columns.append(f'    FOREIGN KEY ("{fk}") REFERENCES "{rel.target}" ("{target_key}")')
        statements.append(f'CREATE TABLE "{entity.name}" (\n' + ",\n".join(columns) + "\n);")
    return "\n\n".join(statements)


def validate_sql(sql: str) -> tuple[bool, str]:
    """Execute generated DDL in a fresh in-memory SQLite database."""
    if not sql.strip():
        return False, "SQL is empty"
    try:
        with sqlite3.connect(":memory:") as connection:
            connection.executescript(sql)
        return True, "SQLite accepted all statements"
    except sqlite3.Error as exc:
        return False, str(exc)


def inspect_sketch(image_path: str | Path, transcript: str | None = None) -> dict:
    """Run CV shape detection and, if supplied, OCR/manual transcription to SQL."""
    boxes = detect_entity_boxes(image_path)
    connectors = detect_connectors(image_path)
    if transcript is None:
        texts = [ocr_region(image_path, box) for box in boxes]
        transcript = "\n".join(texts)
    schema = parse_transcription(transcript)
    sql = generate_sql(schema)
    valid, message = validate_sql(sql)
    return {"boxes": boxes, "connector_candidates": connectors, "schema": schema.to_dict(), "sql": sql,
            "sql_valid": valid, "validation_message": message,
            "transcription_source": "manual input" if transcript else "OCR"}

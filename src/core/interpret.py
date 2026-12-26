"""Turn detected boxes, text and lines into a schema, recording every assumption."""
import re
from .schema import Column, Table, IDENT, TYPES, guess_type
from ..processing.vision import load_image, normalise, find_boxes, read_text, find_links

def name_of(text):
    text = re.sub(r"[^A-Za-z0-9_]+", "_", text).strip("_")
    return text if IDENT.fullmatch(text) and not text.lower().startswith("sqlite_") else None

def parse_attribute(text):
    pk = fk = False
    while True:
        m = re.search(r"(?:[\s,()\[\]]|(?<=[a-z0-9]))[(\[]?(PK|FK)[)\]]?[\s,]*$", text)
        if not m:
            break
        pk, fk, text = pk or m[1] == "PK", fk or m[1] == "FK", text[: m.start()]
    kind = None
    m = re.search(r"[\s:]+(" + "|".join(TYPES) + r"|INT|VARCHAR)\s*$", text, re.I)
    if m:
        kind = {"INT": "INTEGER", "VARCHAR": "TEXT"}.get(m[1].upper(), m[1].upper())
        text = text[: m.start()]
    name = name_of(text)
    return (Column(name, kind or guess_type(name), pk), fk) if name else (None, fk)

def key_of(table):
    keys = [c for c in table.columns if c.pk]
    return keys[0] if len(keys) == 1 else None

def names_match(column, table, key):
    c, t = column.name.lower().replace("_", ""), table.name.lower().replace("_", "")
    return c in (t + "id", t + key.name.lower().replace("_", "")) or (key.name.lower() != "id" and c == key.name.lower().replace("_", ""))

def build(boxes, lines, links, notes):
    warnings, tables, by_box, wanted = list(dict.fromkeys(notes)), [], {}, []
    for i, (x0, y0, x1, y1) in enumerate(boxes):
        inside = sorted((l for l in lines if x0 < l["x"] < x1 and y0 < l["y"] < y1), key=lambda l: (round(l["y"] / 12), l["left"]))
        title = name_of(inside[0]["text"]) if inside else None
        if not title or len(inside) < 2:
            warnings.append(f"Box {i + 1} has no readable title and attributes, so it was skipped.")
            continue
        if any(t.name.lower() == title.lower() for t in tables):
            warnings.append(f"Two boxes are called {title}. Only the first was kept.")
            continue
        table = Table(title)
        for line in inside[1:]:
            column, fk = parse_attribute(line["text"])
            if not column:
                warnings.append(f"Could not read an attribute in {title}: {line['text']!r}.")
                continue
            if any(c.name.lower() == column.name.lower() for c in table.columns):
                warnings.append(f"{title}.{column.name} appears twice.")
                continue
            table.columns.append(column)
            if fk:
                wanted.append((table, column))
            if line["score"] < 0.8:
                warnings.append(f"Low OCR confidence ({line['score']:.2f}) for {title}.{column.name}. Check the spelling.")
        if table.columns:
            tables.append(table)
            by_box[i] = table
            if not any(c.pk for c in table.columns):
                warnings.append(f"{title} has no primary key marked.")

    def point(source, column, target):
        column.ref = (target.name, key_of(target).name)
        column.type = key_of(target).type

    junctions = []
    for link in links:
        a, b = by_box.get(link["a"]), by_box.get(link["b"])
        if not a or not b:
            continue
        done = False
        for src, dst in ((a, b), (b, a)):
            key = key_of(dst)
            for table, column in wanted:
                if key and table is src and not column.ref and names_match(column, dst, key):
                    point(src, column, dst); done = True
        if done:
            continue
        cards = (link["a_card"], link["b_card"])
        many = [c in ("N", "M") for c in cards]
        if all(many) and key_of(a) and key_of(b):
            cols = [Column(f"{t.name}_{key_of(t).name}", key_of(t).type, True, (t.name, key_of(t).name)) for t in (a, b)]
            junctions.append(Table(f"{a.name}_{b.name}", cols))
            warnings.append(f"{a.name} and {b.name} are many to many, so a junction table was added.")
            continue
        if sorted(map(str, cards)) in (["1", "M"], ["1", "N"]):
            one, other = (a, b) if cards[0] == "1" else (b, a)
            key = key_of(one)
            if key:
                existing = next((c for c in other.columns if not c.ref and names_match(c, one, key)), None)
                if not existing:
                    existing = Column(key.name if key.name.lower().startswith(one.name.lower()) else f"{one.name}_{key.name}", key.type)
                    other.columns.append(existing)
                    warnings.append(f"Added {other.name}.{existing.name} from the 1 to N labels.")
                point(other, existing, one)
                continue
        pending = [(s, c, d) for s, d in ((a, b), (b, a)) for t, c in wanted if t is s and not c.ref and key_of(d)]
        if len(pending) == 1:
            s, c, d = pending[0]
            point(s, c, d)
            warnings.append(f"Assumed {s.name}.{c.name} refers to {d.name} because of the connecting line. Please confirm.")
        else:
            warnings.append(f"Ambiguous relationship between {a.name} and {b.name}: no clear key or cardinality. No foreign key added.")
    for table, column in wanted:
        if column.ref:
            continue
        matches = [t for t in tables if t is not table and key_of(t) and names_match(column, t, key_of(t))]
        if len(matches) == 1:
            point(table, column, matches[0])
            warnings.append(f"{table.name}.{column.name} was linked to {matches[0].name} by name; no line was read.")
        else:
            warnings.append(f"{table.name}.{column.name} is marked FK but its target is unclear.")
    return tables + junctions, warnings

def interpret(source, refine=None):
    """`refine(tables, warnings)` is an optional hook, for example for a language model. None ships here."""
    gray = normalise(load_image(source))
    boxes, ink = find_boxes(gray)
    if not boxes:
        raise ValueError("No entity boxes were found. Draw closed rectangles with a title and attributes inside.")
    if len(boxes) > 20:
        raise ValueError("More than 20 boxes were found. Use a smaller diagram.")
    links, notes = find_links(gray, ink, boxes)
    tables, warnings = build(boxes, read_text(gray), links, notes)
    if not tables:
        raise ValueError("Boxes were found but no text could be read. Use larger, clearer lettering.")
    if refine:
        tables, warnings = refine(tables, warnings)
    return dict(tables=tables, warnings=warnings, boxes=boxes, links=links, gray=gray)

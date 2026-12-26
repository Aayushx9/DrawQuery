import sqlite3
import numpy as np
import pytest
from PIL import Image
from app import read, build_sql
from src.core.interpret import interpret, parse_attribute, build
from src.core.schema import Column, Table, parse_text, to_sql, validate, to_text
from src.models.generator import make

GOOD = "table dept\n  dept_id INTEGER PK\ntable emp\n  emp_id INTEGER PK\n  dept_id INTEGER FK dept.dept_id\n"

def test_round_trip_and_sql_runs():
    t = parse_text(GOOD)
    assert to_text(parse_text(to_text(t))) == to_text(t)
    assert validate(t) == {"tables": 2, "foreign_keys": 1}
    db = sqlite3.connect(":memory:"); db.execute("PRAGMA foreign_keys=ON"); db.executescript(to_sql(t))
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO emp VALUES (?, ?)", (1, 99))

def test_reserved_words_and_composite_key():
    validate(parse_text("table order\n  select INTEGER PK\n  group TEXT PK\n"))

@pytest.mark.parametrize("bad", ["", "DROP TABLE x;", "table a; DROP TABLE b\n  id INTEGER", 'table a"b\n  id INTEGER',
    "table sqlite_master\n  id INTEGER", "table a\n  id INTEGER); ATTACH 'x' AS y; --", "table a\n  id EVIL",
    "table a\n  id INTEGER\n  ID TEXT", "table a\n  id INTEGER FK nope.id", "table a", "x" * 20001,
    "table a\n  x INTEGER\ntable b\n  y INTEGER FK a.x", "table " + "a" * 64 + "\n  id INTEGER"])
def test_adversarial_schema_text(bad):
    with pytest.raises(ValueError):
        parse_text(bad)

def test_objects_are_validated_too():
    with pytest.raises(ValueError):
        to_sql([Table('a"; DROP TABLE b; --', [Column("id")])])
    status, sql, path, links = build_sql("table a\n  id INTEGER); DROP TABLE a; --")
    assert "Not valid" in status and sql == "" and path is None

@pytest.mark.parametrize("style", ["fk", "cardinality"])
@pytest.mark.parametrize("seed", [3, 4])
def test_reads_synthetic_diagram(style, seed):
    image, truth = make(seed, 2.0, style)
    r = interpret(image)
    refs = {(t.name, c.name, c.ref[0]) for t in r["tables"] for c in t.columns if c.ref}
    assert {t.name for t in r["tables"]} == set(truth["tables"]) and refs == set(truth["fks"])

def test_attribute_markers():
    for text, name, pk, fk in [("student_id PK", "student_id", True, False), ("dept_idFK", "dept_id", False, True),
                               ("id (PK)", "id", True, False), ("full name", "full_name", False, False)]:
        c, got = parse_attribute(text)
        assert (c.name, c.pk, got) == (name, pk, fk)

def line(text, y, score=.99):
    return dict(text=text, x=50, y=y, left=10, score=score)

def test_ambiguity_is_reported_not_guessed():
    boxes = [(0, 0, 100, 100), (0, 200, 100, 300)]
    lines = [line("a", 10), line("a_id PK", 40), line("b", 210), line("b_id PK", 240, .5)]
    tables, warnings = build(boxes, lines, [dict(a=0, b=1, a_card=None, b_card=None)], [])
    assert not any(c.ref for t in tables for c in t.columns)
    assert any("Ambiguous" in w for w in warnings) and any("confidence" in w for w in warnings)
    tables, _ = build(boxes, lines, [dict(a=0, b=1, a_card="N", b_card="M")], [])
    assert tables[-1].name == "a_b" and validate(tables)["foreign_keys"] == 2

@pytest.mark.parametrize("bad", [None, Image.new("RGB", (400, 300), "white"), Image.new("RGB", (20, 20)),
                                 np.random.default_rng(0).integers(0, 255, (300, 300), dtype=np.uint8)])
def test_unusable_images(bad):
    with pytest.raises(Exception, match="."):
        read(bad)

def test_corrupt_file(tmp_path):
    p = tmp_path / "x.png"; p.write_bytes(b"nope")
    with pytest.raises(ValueError):
        interpret(str(p))

def test_sketchpad_input_with_transparent_background():
    image, _ = make(1, 1.0, "fk")
    ink = np.array(image.convert("L")) < 200
    rgba = np.zeros((*ink.shape, 4), np.uint8)
    rgba[ink, 3] = 255                      # black strokes on a transparent canvas, like the Draw tab
    overlay, _, text, status, sql, path, _ = read({"composite": Image.fromarray(rgba)})
    assert "CREATE TABLE" in sql and "SQLite accepted" in status and path

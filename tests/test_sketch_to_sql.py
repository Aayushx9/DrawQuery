import pytest

from src.sketch_to_sql import (Entity, Relationship, Schema, generate_sql,
    parse_transcription, validate_sql)


def test_schema_sql_generation_and_sqlite_validation():
    schema = parse_transcription("customers: id*, name\norders: id*, customer_id\norders -> customers: customer_id")
    sql = generate_sql(schema)
    valid, message = validate_sql(sql)
    assert valid, message
    assert 'FOREIGN KEY ("customer_id") REFERENCES "customers" ("id")' in sql


def test_invalid_relationship_fails_before_sql_generation():
    with pytest.raises(ValueError, match="known entities"):
        Schema([Entity("users", ["id"], "id")], [Relationship("orders", "users")]).validate()


def test_cv_rectangles_detected_from_bundled_fixture():
    pytest.importorskip("cv2")
    from src.sketch_to_sql import detect_entity_boxes, detect_connectors
    boxes = detect_entity_boxes("data/sample-er-sketch.png")
    connectors = detect_connectors("data/sample-er-sketch.png")
    assert len(boxes) == 2
    assert connectors

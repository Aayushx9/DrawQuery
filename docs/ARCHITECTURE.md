# Architecture and safety
`app.py` and the notebook use `src/core/pipeline.py`.

| Module | Role |
|---|---|
| `processing/vision.py` | Safe image loading, deskew, boxes, connectors, OCR |
| `core/interpret.py` | Text to entities and keys, with warnings |
| `core/schema.py` | Editable schema form, validation, SQL, SQLite check |
| `models/generator.py` | Synthetic diagrams |

## SQL safety
There is no path that executes user-supplied SQL. The editable field is a restricted format. Identifiers must match `[A-Za-z_][A-Za-z0-9_]{0,62}` and may not start with `sqlite_`; types come from a fixed list. SQL is generated from those objects, with quoted identifiers, and run in a new in-memory database. An authorizer denies attach, drop, delete, triggers and views. Metadata is read with a parameterised query. The app inserts no values; the tests use placeholders when inserting.

## Uncertainty
Warnings cover skipped boxes, unreadable attributes, OCR confidence below 0.8, missing primary keys, assumed links, added columns and ambiguous relationships. An absence of warnings does not prove the reading is right.

## Optional refinement
`interpret(source, refine=...)` accepts a function that may revise the tables. No language model is included.

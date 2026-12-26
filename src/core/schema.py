"""Schema model, editable text form, SQL generation and sandboxed validation.

Users never supply SQL. They edit a small text form; SQL is generated from validated objects."""
import re
import sqlite3
from dataclasses import dataclass, field

IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,62}")
TYPES = ("INTEGER", "TEXT", "REAL", "NUMERIC", "BLOB", "DATE", "DATETIME", "BOOLEAN")
MAX_TEXT, MAX_TABLES, MAX_COLUMNS = 20_000, 40, 60

@dataclass
class Column:
    name: str
    type: str = "TEXT"
    pk: bool = False
    ref: tuple = None          # (table, column)

@dataclass
class Table:
    name: str
    columns: list = field(default_factory=list)

def identifier(name):
    if not IDENT.fullmatch(name or "") or name.lower().startswith("sqlite_"):
        raise ValueError(f"Invalid identifier: {name!r}. Use letters, digits and underscores.")
    return name

def guess_type(name):
    n = name.lower()
    if n == "id" or n.endswith("_id"):
        return "INTEGER"
    return "DATE" if "date" in n else "TEXT"

def check(tables):
    if not tables:
        raise ValueError("The schema has no tables.")
    if len(tables) > MAX_TABLES:
        raise ValueError("Too many tables.")
    index = {}
    for t in tables:
        key = identifier(t.name).lower()
        if key in index:
            raise ValueError(f"Table {t.name} appears twice.")
        if not 1 <= len(t.columns) <= MAX_COLUMNS:
            raise ValueError(f"Table {t.name} needs between 1 and {MAX_COLUMNS} columns.")
        names = [identifier(c.name).lower() for c in t.columns]
        if len(set(names)) != len(names):
            raise ValueError(f"Table {t.name} has a repeated column.")
        if any(c.type not in TYPES for c in t.columns):
            raise ValueError(f"Column types must be one of: {', '.join(TYPES)}.")
        index[key] = t
    for t in tables:
        for c in t.columns:
            if c.ref:
                target = index.get(c.ref[0].lower())
                column = target and next((x for x in target.columns if x.name.lower() == c.ref[1].lower()), None)
                if not column:
                    raise ValueError(f"{t.name}.{c.name} references {c.ref[0]}.{c.ref[1]}, which does not exist.")
                if not (column.pk and sum(x.pk for x in target.columns) == 1):
                    raise ValueError(f"{t.name}.{c.name} must reference a single-column primary key.")
    return tables

def to_text(tables):
    lines = []
    for t in tables:
        lines.append(f"table {t.name}")
        for c in t.columns:
            lines.append(f"  {c.name} {c.type}" + (" PK" if c.pk else "") + (f" FK {c.ref[0]}.{c.ref[1]}" if c.ref else ""))
        lines.append("")
    return "\n".join(lines)

def parse_text(text):
    if not text or not text.strip():
        raise ValueError("The schema is empty.")
    if len(text) > MAX_TEXT:
        raise ValueError("The schema text is too long.")
    tables = []
    for number, raw in enumerate(text.splitlines(), 1):
        words = raw.split()
        if not words:
            continue
        if words[0] == "table" and len(words) == 2:
            tables.append(Table(identifier(words[1])))
            continue
        m = re.fullmatch(r"(\S+)\s+([A-Za-z]+)(\s+PK)?(\s+FK\s+([A-Za-z0-9_]+)\.([A-Za-z0-9_]+))?", raw.strip())
        if not tables or not m:
            raise ValueError(f"Line {number}: expected 'table name' or 'column TYPE [PK] [FK table.column]'.")
        tables[-1].columns.append(Column(identifier(m[1]), m[2].upper(), bool(m[3]), (m[5], m[6]) if m[4] else None))
    return check(tables)

def to_sql(tables):
    check(tables)
    out = []
    for t in tables:
        pks = [c.name for c in t.columns if c.pk]
        parts = [f'  "{c.name}" {c.type}' + (" NOT NULL" if c.pk else "") for c in t.columns]
        if pks:
            parts.append("  PRIMARY KEY (" + ", ".join(f'"{p}"' for p in pks) + ")")
        parts += [f'  FOREIGN KEY ("{c.name}") REFERENCES "{c.ref[0]}" ("{c.ref[1]}")' for c in t.columns if c.ref]
        out.append(f'CREATE TABLE "{t.name}" (\n' + ",\n".join(parts) + "\n);")
    return "\n\n".join(out) + "\n"

def validate(tables):
    """Create the generated tables in a throwaway in-memory database and report what SQLite sees."""
    sql = to_sql(tables)
    db = sqlite3.connect(":memory:")
    try:
        blocked = {sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DROP_TABLE, sqlite3.SQLITE_DELETE,
                   sqlite3.SQLITE_CREATE_TRIGGER, sqlite3.SQLITE_CREATE_VIEW}
        db.set_authorizer(lambda action, *a: sqlite3.SQLITE_DENY if action in blocked else sqlite3.SQLITE_OK)
        db.executescript(sql)
        db.set_authorizer(None)
        keys = 0
        for t in tables:
            keys += len(db.execute("SELECT * FROM pragma_foreign_key_list(?)", (t.name,)).fetchall())
        db.execute("PRAGMA foreign_key_check").fetchall()
        return dict(tables=len(tables), foreign_keys=keys)
    except sqlite3.Error as e:
        raise ValueError(f"SQLite rejected the schema: {e}")
    finally:
        db.close()

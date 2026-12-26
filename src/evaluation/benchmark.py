"""Run: python -m src.evaluation.benchmark"""
import json
import numpy as np
from PIL import Image, ImageFilter
from pathlib import Path
from ..core.interpret import interpret
from ..models.generator import make

def sets(truth):
    """Expected schema, including a key column that must be added when only 1/N labels are drawn."""
    tables = {t.lower() for t in truth["tables"]}
    attrs = {(t, c) for t, cols in truth["tables"].items() for c, _, _ in cols}
    attrs |= {(t, c) for t, c, _ in truth["fks"]}
    pks = {(t, c) for t, cols in truth["tables"].items() for c, pk, _ in cols if pk}
    return dict(entities=tables, attributes=attrs, primary_keys=pks, foreign_keys={tuple(f) for f in truth["fks"]})

def found(tables):
    low = lambda s: s.lower()
    return dict(entities={low(t.name) for t in tables},
                attributes={(low(t.name), low(c.name)) for t in tables for c in t.columns},
                primary_keys={(low(t.name), low(c.name)) for t in tables for c in t.columns if c.pk},
                foreign_keys={(low(t.name), low(c.name), low(c.ref[0])) for t in tables for c in t.columns if c.ref})

def noisy(img):
    a = np.array(img).astype(float) + np.random.default_rng(0).normal(0, 25, (img.height, img.width, 3))
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))

# The last four were added after development and nothing was adjusted for them.
CONDITIONS = {"straight": (0, None), "wobbly": (2.5, None),
              "rotated 3 degrees": (0, lambda i: i.rotate(3, expand=True, fillcolor="white")),
              "blur and noise": (0, noisy),
              "half resolution": (0, lambda i: i.resize((i.width // 2, i.height // 2))),
              "very wobbly": (6, None)}

def main(n=20, root=".", conditions=tuple(CONDITIONS)):
    result = {}
    for label in conditions:
        wobble, change = CONDITIONS[label]
        for style in ("fk", "cardinality"):
            counts = {k: [0, 0, 0] for k in ("entities", "attributes", "primary_keys", "foreign_keys")}
            exact = 0
            for seed in range(n):
                image, truth = make(seed, wobble, style)
                try:
                    got = found(interpret(change(image) if change else image)["tables"])
                except ValueError:
                    got = {k: set() for k in counts}
                want = sets(truth)
                for k in counts:
                    counts[k][0] += len(got[k] & want[k]); counts[k][1] += len(got[k]); counts[k][2] += len(want[k])
                exact += all(got[k] == want[k] for k in counts)
            row = {k: dict(precision=round(c[0] / max(c[1], 1), 3), recall=round(c[0] / max(c[2], 1), 3)) for k, c in counts.items()}
            result[f"{label} / {style}"] = dict(row, exact_diagrams=exact, diagrams=n)
    Path(root, "results").mkdir(exist_ok=True)
    Path(root, "results/summary.json").write_text(json.dumps(result, indent=1))
    return result

if __name__ == "__main__":
    for k, v in main().items():
        print(k, json.dumps(v))

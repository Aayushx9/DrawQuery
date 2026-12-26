"""Synthetic ER diagrams with known answers. `wobble` imitates shaky hand-drawn strokes."""
import random
from PIL import Image, ImageDraw, ImageFont
from matplotlib import font_manager

ENTITIES = {"student": ["name", "email"], "course": ["title", "credits"], "teacher": ["name", "office"],
            "customer": ["name", "phone"], "product": ["title", "price"], "library": ["city", "address"],
            "author": ["name", "country"], "project": ["title", "start_date"], "vendor": ["name", "rating"]}

def font(size):
    return ImageFont.truetype(font_manager.findfont("DejaVu Sans"), size)

def stroke(draw, rng, a, b, wobble):
    steps = 12
    pts = [(a[0] + (b[0] - a[0]) * i / steps + (rng.uniform(-wobble, wobble) if 0 < i < steps else 0),
            a[1] + (b[1] - a[1]) * i / steps + (rng.uniform(-wobble, wobble) if 0 < i < steps else 0)) for i in range(steps + 1)]
    draw.line(pts, fill="black", width=3, joint="curve")

def make(seed, wobble=0.0, style=None):
    """style 'fk': keys marked on attributes. style 'cardinality': only 1/N labels on lines."""
    rng = random.Random(seed)
    style = style or ("fk" if seed % 2 else "cardinality")
    names = rng.sample(list(ENTITIES), rng.choice([2, 3, 4]))
    cells = [(60, 60), (600, 60), (60, 430), (600, 430)]
    pairs = [(0, 1), (0, 2), (1, 3)][: len(names) - 1]
    tables = {n: [(f"{n}_id", True, None)] + [(c, False, None) for c in ENTITIES[n]] for n in names}
    fks = []
    for i, j in pairs:                                   # i is the "one" side
        one, many = names[i], names[j]
        column = f"{one}_id"
        if style == "fk":                                # otherwise only the 1/N labels say it
            tables[many].append((column, False, one))
        fks.append((many, column, one))
    img = Image.new("RGB", (1000, 700), "white")
    draw = ImageDraw.Draw(img)
    rects = []
    for n, (x, y) in zip(names, cells):
        h = 56 + 34 * len(tables[n])
        r = (x, y, x + 300, y + h)
        rects.append(r)
        for a, b in [((r[0], r[1]), (r[2], r[1])), ((r[2], r[1]), (r[2], r[3])), ((r[2], r[3]), (r[0], r[3])),
                     ((r[0], r[3]), (r[0], r[1])), ((r[0], r[1] + 44), (r[2], r[1] + 44))]:
            stroke(draw, rng, a, b, wobble)
        draw.text((x + 18, y + 9), n, font=font(24), fill="black")
        for k, (column, pk, ref) in enumerate(tables[n][: len(tables[n])]):
            draw.text((x + 18, y + 56 + 34 * k), column + (" PK" if pk else "") + (" FK" if ref else ""), font=font(21), fill="black")
    for i, j in pairs:
        a, b = rects[i], rects[j]
        if j - i == 1:
            p, q = (a[2], a[1] + 70), (b[0], b[1] + 70)
            one_at, many_at = (p[0] + 16, p[1] - 34), (q[0] - 32, q[1] - 34)
        else:
            p, q = (a[0] + 150, a[3]), (b[0] + 150, b[1])
            one_at, many_at = (p[0] + 14, p[1] + 12), (q[0] + 14, q[1] - 38)
        stroke(draw, rng, p, q, wobble)
        draw.text(one_at, "1", font=font(24), fill="black")
        draw.text(many_at, "N", font=font(24), fill="black")
    return img, dict(tables=tables, fks=fks, style=style)

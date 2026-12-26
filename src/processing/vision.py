"""Find entity boxes, connector lines and text in a table-style ER diagram."""
from functools import lru_cache
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

MAX_BYTES, MAX_PIXELS = 8 * 1024 * 1024, 16_000_000

@lru_cache(maxsize=1)
def ocr_engine():
    from rapidocr_onnxruntime import RapidOCR     # models ship in the wheel
    return RapidOCR()

def load_image(source):
    """Path, PIL image or array to a grayscale array, flattened on white."""
    try:
        if isinstance(source, (str, Path)):
            if Path(source).stat().st_size > MAX_BYTES:
                raise ValueError("Image is larger than 8 MB.")
            source = Image.open(source)
        elif isinstance(source, np.ndarray):
            source = Image.fromarray(source)
        if source.width * source.height > MAX_PIXELS:
            raise ValueError("Image has too many pixels (limit 16 million).")
        if source.width < 100 or source.height < 100:
            raise ValueError("Image is too small to contain a diagram.")
        rgba = source.convert("RGBA")
    except (OSError, SyntaxError, Image.DecompressionBombError):
        raise ValueError("Could not read this image. Use PNG or JPEG.")
    white = Image.new("RGBA", rgba.size, "white")
    return np.array(Image.alpha_composite(white, rgba).convert("L"))

def normalise(gray):
    """Enlarge small images and straighten tilted ones, using long near-horizontal strokes."""
    if max(gray.shape) < 900:
        gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    ink = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    lines = cv2.HoughLinesP(ink, 1, np.pi / 720, 80, minLineLength=max(60, gray.shape[1] // 12), maxLineGap=8)
    angles = [np.degrees(np.arctan2(y2 - y1, x2 - x1)) for x1, y1, x2, y2 in (np.ravel(l) for l in (lines if lines is not None else []))]
    angles = [a for a in angles if abs(a) < 15]
    angle = float(np.median(angles)) if angles else 0.0
    if abs(angle) > 0.4:
        h, w = gray.shape
        matrix = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1)
        gray = cv2.warpAffine(gray, matrix, (w, h), flags=cv2.INTER_CUBIC, borderValue=255)
    return gray

def find_boxes(gray):
    ink = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    ink = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(255 - ink, connectivity=4)
    h, w = gray.shape
    parts = []
    for i in range(1, n):
        x, y, bw, bh, _ = stats[i]
        if x <= 1 or y <= 1 or x + bw >= w - 1 or y + bh >= h - 1 or bw < 80 or bh < 22:
            continue
        mask = (labels[y:y + bh, x:x + bw] == i).astype(np.uint8)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if max(map(cv2.contourArea, contours)) / (bw * bh) > 0.8:     # filled area, ignoring text holes
            parts.append([x, y, x + bw, y + bh])
    # A title separator splits one entity into stacked regions; join them.
    parts.sort(key=lambda b: (b[1], b[0]))
    boxes = []
    for p in parts:
        for b in boxes:
            overlap = min(b[2], p[2]) - max(b[0], p[0])
            if overlap > 0.85 * max(b[2] - b[0], p[2] - p[0]) and -10 <= p[1] - b[3] < 16 and p[1] > b[1] + 15:
                b[:] = [min(b[0], p[0]), b[1], max(b[2], p[2]), p[3]]
                break
        else:
            boxes.append(p)
    return sorted([tuple(int(v) for v in b) for b in boxes if b[3] - b[1] >= 45], key=lambda b: (b[1] // 100, b[0])), ink

def read_text(gray):
    result, _ = ocr_engine()(cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR))
    lines = []
    for quad, text, score in result or []:
        q = np.array(quad)
        lines.append(dict(text=text.strip(), score=float(score), x=float(q[:, 0].mean()), y=float(q[:, 1].mean()),
                          left=float(q[:, 0].min())))
    return lines

def read_label(gray, box):
    """Recognise a tiny cardinality label such as 1 or N."""
    x, y, w, h = box
    crop = gray[max(0, y - 6): y + h + 6, max(0, x - 8): x + w + 8]
    crop = cv2.resize(crop, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    result, _ = ocr_engine()(cv2.cvtColor(crop, cv2.COLOR_GRAY2BGR), use_det=False, use_cls=False)
    text = str(result[0][0]).strip().upper() if result else ""
    text = {"I": "1", "L": "1", "|": "1"}.get(text, text)
    return text if text in ("1", "N", "M") else None

def find_links(gray, ink, boxes):
    """Connected strokes left after removing boxes. Returns (links, notes)."""
    rest = ink.copy()
    for x0, y0, x1, y1 in boxes:
        rest[max(0, y0 - 9): y1 + 9, max(0, x0 - 9): x1 + 9] = 0
    n, labels, stats, _ = cv2.connectedComponentsWithStats(rest, connectivity=8)
    strokes, small, notes = [], [], []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        ys, xs = np.nonzero(labels[y:y + h, x:x + w] == i)
        xs, ys = xs + x, ys + y
        ends = {}
        for b, (x0, y0, x1, y1) in enumerate(boxes):
            near = (xs >= x0 - 14) & (xs <= x1 + 14) & (ys >= y0 - 14) & (ys <= y1 + 14)
            if near.any():
                ends[b] = (float(xs[near].mean()), float(ys[near].mean()))
        if len(ends) == 2:
            strokes.append(ends)
        elif len(ends) > 2:
            notes.append("Some lines touch or cross each other, so those relationships were not read.")
        elif 5 <= h <= 40 and 2 <= w <= 40 and area > 12:
            small.append((x, y, w, h))
    labelled = {}
    for box in small:
        cx, cy = box[0] + box[2] / 2, box[1] + box[3] / 2
        near = [(np.hypot(cx - p[0], cy - p[1]), k, b) for k, s in enumerate(strokes) for b, p in s.items()]
        if near and min(near)[0] < 55:
            value = read_label(gray, box)
            if value:
                d, k, b = min(near)
                labelled[(k, b)] = value
    links = []
    for k, ends in enumerate(strokes):
        a, b = sorted(ends)
        links.append(dict(a=a, b=b, a_card=labelled.get((k, a)), b_card=labelled.get((k, b))))
    return links, notes

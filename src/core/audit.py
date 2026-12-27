"""The one analysis path used by the app, notebook and tests."""
import json
from collections import Counter
from .rules import text_findings, structure_findings, finding
from ..models.classifier import model
from ..processing.html import parse, blocks

ORDER = {"high": 0, "medium": 1, "low": 2}

def audit(html, use_model=True, threshold=0.8):
    soup = parse(html)
    findings, texts = structure_findings(soup), list(blocks(soup))
    for tag, text in texts:
        findings += text_findings(text, tag)
    if use_model and texts:
        flagged = {f["evidence"] for f in findings}
        for (tag, text), p in zip(texts, model().predict_proba([t for _, t in texts])[:, 1]):
            if p >= threshold and text[:240] not in flagged and len(text.split()) >= 3:
                findings.append(finding("Model flag", "low", round(float(p), 2), "inferred", text, tag,
                                        "The text classifier finds this similar to labelled dark patterns. It gives no reason.",
                                        "Review by hand."))
    findings.sort(key=lambda f: (ORDER[f["severity"]], -f["confidence"]))
    return dict(findings=findings, blocks=len(texts), counts=dict(Counter(f["severity"] for f in findings)))

def to_markdown(report):
    esc = lambda s: s.replace("\\", "\\\\").replace("<", "&lt;").replace("|", "\\|").replace("[", "\\[").replace("`", "'")
    lines = ["# UXPosed audit", f"{len(report['findings'])} findings in {report['blocks']} text blocks. "
             "Findings are prompts for human review, not legal conclusions.", ""]
    for f in report["findings"]:
        lines += [f"## {f['category']} ({f['severity']}, confidence {f['confidence']}, {f['basis']})",
                  f"Evidence: {esc(f['evidence'])}", "", f"Where: {esc(f['selector'])}", "", f"{f['why']} Fix: {f['fix']}", ""]
    return "\n".join(lines)

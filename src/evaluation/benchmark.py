"""Grouped 5-fold CV (by page) for the classifier, and the text rules on the same rows.
Run: python -m src.evaluation.benchmark"""
import json
from pathlib import Path
import numpy as np
from sklearn.metrics import precision_recall_fscore_support, accuracy_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from ..core.rules import text_findings
from ..models.classifier import data, new_model

def scores(y, pred):
    p, r, f, _ = precision_recall_fscore_support(y, pred, average="binary", zero_division=0)
    return dict(precision=round(float(p), 3), recall=round(float(r), 3), f1=round(float(f), 3),
                accuracy=round(float(accuracy_score(y, pred)), 3))

def main(root="."):
    d = data()
    prob = np.zeros(len(d))
    for train, test in StratifiedGroupKFold(5, shuffle=True, random_state=0).split(d.text, d.label, d.page_id):
        prob[test] = new_model().fit(d.text.iloc[train], d.label.iloc[train]).predict_proba(d.text.iloc[test])[:, 1]
    rules = np.array([bool(text_findings(t)) for t in d.text])
    cats = d["Pattern Category"]
    result = dict(rows=len(d), positives=int(d.label.sum()), pages=int(d.page_id.nunique()),
                  model={**scores(d.label, prob >= .5), "roc_auc": round(float(roc_auc_score(d.label, prob)), 3)},
                  model_at_080=scores(d.label, prob >= .8), rules=scores(d.label, rules),
                  by_category={c: dict(n=int((cats == c).sum()), model=round(float((prob[cats == c] >= .5).mean()), 3),
                                       rules=round(float(rules[cats == c].mean()), 3))
                               for c in cats.unique() if c != "Not Dark Pattern"})
    root = Path(root)
    (root / "results").mkdir(exist_ok=True)
    (root / "results/summary.json").write_text(json.dumps(result, indent=1))
    return result

if __name__ == "__main__":
    print(json.dumps(main(), indent=1))

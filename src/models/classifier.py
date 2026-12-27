"""TF-IDF + logistic regression trained on the public ec-darkpattern dataset."""
from functools import lru_cache
from pathlib import Path
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

DATA = Path(__file__).resolve().parents[2] / "data/dataset.tsv"

def data():
    return pd.read_csv(DATA, sep="\t")

def new_model():
    return make_pipeline(TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True),
                         LogisticRegression(C=5, max_iter=2000))

@lru_cache(maxsize=1)
def model():
    d = data()
    return new_model().fit(d.text, d.label)

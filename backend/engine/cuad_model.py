"""Trained CUAD clause-type model (TF-IDF + one logistic regression per clause type).

The model is trained by ``python -m ml.train_clause_model`` on the 408 CUAD training contracts
and stored as plain arrays (``models/cuad_clause_model.npz`` + ``.json``) rather than a pickle,
so loading it never executes code and does not depend on the scikit-learn version it was
trained with. Each clause type has its own decision threshold, tuned on held-out training
contracts (never on the test set).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

MODEL_DIR = Path(__file__).resolve().parents[2] / "models"
MODEL_NAME = "cuad_clause_model"


@dataclass(frozen=True)
class Prediction:
    label: str
    probability: float
    threshold: float

    @property
    def positive(self) -> bool:
        return self.probability >= self.threshold


class CuadClauseModel:
    def __init__(self, vectorizer, weights: np.ndarray, bias: np.ndarray, thresholds: np.ndarray, labels: list[str]):
        self.vectorizer = vectorizer
        self.weights = weights  # (n_labels, n_features)
        self.bias = bias
        self.thresholds = thresholds
        self.labels = labels

    @classmethod
    def load(cls, model_dir: Path = MODEL_DIR, name: str = MODEL_NAME) -> CuadClauseModel:
        from sklearn.feature_extraction.text import TfidfVectorizer

        meta = json.loads((model_dir / f"{name}.json").read_text())
        arrays = np.load(model_dir / f"{name}.npz")
        params = dict(meta["vectorizer"])
        params["ngram_range"] = tuple(params["ngram_range"])
        vec = TfidfVectorizer(vocabulary=meta["vocabulary"], **params)
        vec.idf_ = arrays["idf"].astype(np.float64)
        return cls(vec, arrays["weights"].astype(np.float32), arrays["bias"], arrays["thresholds"], meta["labels"])

    def save(self, model_dir: Path = MODEL_DIR, name: str = MODEL_NAME, extra: dict | None = None) -> None:
        model_dir.mkdir(parents=True, exist_ok=True)
        params = {k: self.vectorizer.get_params()[k] for k in ("ngram_range", "sublinear_tf", "strip_accents", "lowercase")}
        vocab = {term: int(i) for term, i in self.vectorizer.vocabulary_.items()}
        meta = {"labels": self.labels, "vectorizer": params, "vocabulary": vocab, **(extra or {})}
        (model_dir / f"{name}.json").write_text(json.dumps(meta, sort_keys=True))
        np.savez_compressed(
            model_dir / f"{name}.npz",
            weights=self.weights.astype(np.float16),
            bias=self.bias.astype(np.float32),
            thresholds=self.thresholds.astype(np.float32),
            idf=self.vectorizer.idf_.astype(np.float32),
        )

    def predict_proba(self, texts: list[str]) -> np.ndarray:
        """Probability of every clause type for every text, shape (n_texts, n_labels)."""
        x = self.vectorizer.transform(texts)
        logits = np.asarray(x @ self.weights.T) + self.bias
        return 1.0 / (1.0 + np.exp(-logits))

    def predict(self, text: str, top: int = 3) -> list[Prediction]:
        """The clause types above their threshold, most likely first (at most ``top``)."""
        probs = self.predict_proba([text])[0]
        order = np.argsort(-probs)
        hits = [Prediction(self.labels[i], float(probs[i]), float(self.thresholds[i])) for i in order]
        return [p for p in hits if p.positive][:top]


@lru_cache(maxsize=1)
def get_model() -> CuadClauseModel | None:
    """The shipped model, or None when the model files or scikit-learn are missing."""
    try:
        return CuadClauseModel.load()
    except (FileNotFoundError, ImportError):
        return None

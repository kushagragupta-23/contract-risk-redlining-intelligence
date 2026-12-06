import json
from pathlib import Path

import numpy as np
import pytest

from backend.engine.clause_classifier import CUAD_TO_CATEGORY, RULE_TO_CUAD, ClauseClassifier
from backend.engine.cuad_model import MODEL_DIR, get_model

ROOT = Path(__file__).resolve().parents[1]

SAMPLE_CONTRACT = """
1. Limitation of Liability
In no event shall either party's aggregate liability under this Agreement exceed the total fees paid in the twelve months preceding the claim.

2. Intellectual Property
Vendor hereby assigns to Client all right, title and interest in and to the Deliverables, including all intellectual property rights therein.

3. Termination
Either party may terminate this Agreement for convenience upon thirty (30) days prior written notice to the other party.
"""


@pytest.fixture(scope="module")
def model():
    m = get_model()
    assert m is not None, "trained model files are missing from models/"
    return m


def test_classifier_segmentation():
    clauses = ClauseClassifier.segment_contract(SAMPLE_CONTRACT)
    assert len(clauses) >= 3
    assert clauses[0]["clause_id"] == "CLAUSE_01"
    assert [c["category"] for c in clauses] == ["LIMITATION_OF_LIABILITY", "INTELLECTUAL_PROPERTY", "TERMINATION"]
    assert all(c["source"] == "model" for c in clauses)


def test_category_matching():
    cat, conf = ClauseClassifier.classify_text("In no event shall aggregate liability exceed total fees paid.")
    assert cat == "LIMITATION_OF_LIABILITY"
    assert 0.5 < conf <= 1.0
    cat, _ = ClauseClassifier.classify_text("This Agreement shall be governed by the laws of the State of New York.")
    assert cat == "GOVERNING_LAW"


def test_confidence_is_a_real_probability_not_a_constant():
    texts = [
        "This Agreement shall be governed by the laws of the State of New York.",
        "The parties shall meet quarterly to discuss the marketing plan.",
        "Licensee may not assign this Agreement without Licensor's prior written consent.",
    ]
    confs = {ClauseClassifier.classify(t)["confidence"] for t in texts}
    assert len(confs) == len(texts)  # the old classifier returned 0.96 for every match


def test_cuad_types_beyond_the_playbook_are_reported():
    result = ClauseClassifier.classify("Licensee may not assign this Agreement without Licensor's prior written consent.")
    assert result["cuad_labels"][0]["label"] == "Anti-Assignment"
    assert result["category"] == "GENERAL"  # not a playbook category, but still tagged


def test_rules_cover_types_cuad_does_not_label():
    result = ClauseClassifier.classify("Vendor shall indemnify, defend and hold harmless Client from all third-party claims.")
    assert result["category"] == "INDEMNIFICATION"
    assert result["source"] == "rules"


def test_falls_back_to_rules_without_a_model(monkeypatch):
    monkeypatch.setattr("backend.engine.clause_classifier.get_model", lambda: None)
    result = ClauseClassifier.classify("Limitation of liability: aggregate liability is capped.")
    assert result == {"category": "LIMITATION_OF_LIABILITY", "confidence": 0.6, "source": "rules", "cuad_labels": []}


def test_model_shape_and_thresholds(model):
    assert len(model.labels) == 36
    assert set(CUAD_TO_CATEGORY) <= set(model.labels)
    assert all(t in model.labels for types in RULE_TO_CUAD.values() for t in types)
    p = model.predict_proba(["Governing law: New York.", "Payment is due in 30 days."])
    assert p.shape == (2, 36) and np.all((p >= 0) & (p <= 1))
    assert np.all((model.thresholds > 0) & (model.thresholds < 1))


def test_model_files_are_plain_arrays_not_pickles():
    with np.load(MODEL_DIR / "cuad_clause_model.npz", allow_pickle=False) as arrays:
        assert set(arrays.files) == {"weights", "bias", "thresholds", "idf"}


def test_published_results_show_model_beats_rules():
    metrics = json.loads((ROOT / "results" / "cuad_clause_metrics.json").read_text())
    assert metrics["n_test_contracts"] == 102
    assert metrics["micro_f1"] >= 0.55
    for row in metrics["rules_vs_model"]:
        assert row["model"]["f1"] > row["rules"]["f1"], row["category"]

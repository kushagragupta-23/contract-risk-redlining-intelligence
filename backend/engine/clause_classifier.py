"""Clause segmentation and clause-type classification.

Classification uses the trained CUAD model (see ``backend/engine/cuad_model.py`` and
``results/cuad_clause_eval.md``) for every clause type CUAD covers. CUAD has no labels for
indemnification, confidentiality or warranty disclaimers, so those still come from keyword
rules; the returned ``source`` says which one decided. If the model files are missing the
classifier falls back to the rules for everything.
"""

import re
from typing import Any

from backend.engine.cuad_model import CuadClauseModel, get_model
from backend.models.schemas import ClauseCategory

# CUAD clause types that correspond to a category the playbook knows how to review.
CUAD_TO_CATEGORY: dict[str, str] = {
    "Cap On Liability": "LIMITATION_OF_LIABILITY",
    "Uncapped Liability": "LIMITATION_OF_LIABILITY",
    "Governing Law": "GOVERNING_LAW",
    "Termination For Convenience": "TERMINATION",
    "Ip Ownership Assignment": "INTELLECTUAL_PROPERTY",
    "Joint Ip Ownership": "INTELLECTUAL_PROPERTY",
    "No-Solicit Of Employees": "NON_SOLICITATION",
    "No-Solicit Of Customers": "NON_SOLICITATION",
    "Non-Compete": "NON_SOLICITATION",
    "Audit Rights": "AUDIT_RIGHTS",
}

# Categories where the old rules and CUAD labels describe the same thing (used for the rules-vs-model benchmark).
RULE_TO_CUAD: dict[str, list[str]] = {
    "LIMITATION_OF_LIABILITY": ["Cap On Liability", "Uncapped Liability"],
    "GOVERNING_LAW": ["Governing Law"],
    "TERMINATION": ["Termination For Convenience"],
    "INTELLECTUAL_PROPERTY": ["Ip Ownership Assignment", "Joint Ip Ownership"],
    "NON_SOLICITATION": ["No-Solicit Of Employees", "No-Solicit Of Customers", "Non-Compete"],
}

# Categories CUAD does not label: only keyword rules can find these.
RULE_ONLY_CATEGORIES = ("INDEMNIFICATION", "CONFIDENTIALITY", "WARRANTY_DISCLAIMER")

# Rules have no calibrated probability; this fixed value only marks a keyword match.
RULE_CONFIDENCE = 0.6


class ClauseClassifier:
    """Splits contract text into clauses and assigns each a category."""

    CATEGORY_PATTERNS = [
        ("LIMITATION_OF_LIABILITY", [
            r'limitation of liability', r'liability cap', r'consequential damages',
            r'aggregate liability', r'maximum liability', r'in no event shall.*liable'
        ]),
        ("INDEMNIFICATION", [
            r'indemnif', r'hold harmless', r'defend and indemnify', r'indemnity obligations'
        ]),
        ("TERMINATION", [
            r'termination', r'term and termination', r'terminate for cause',
            r'terminate for convenience', r'survival upon termination'
        ]),
        ("INTELLECTUAL_PROPERTY", [
            r'intellectual property', r'work for hire', r'ownership of deliverables',
            r'proprietary rights', r'patent rights', r'background ip'
        ]),
        ("CONFIDENTIALITY", [
            r'confidentiality', r'confidential information', r'non-disclosure', r'proprietary information'
        ]),
        ("NON_SOLICITATION", [
            r'non-solicitation', r'solicit.*employee', r'hire or entice away', r'non-compete'
        ]),
        ("GOVERNING_LAW", [
            r'governing law', r'jurisdiction', r'dispute resolution', r'arbitration', r'venue'
        ]),
        ("WARRANTY_DISCLAIMER", [
            r'warranty', r'disclaimer of warranties', r'as is', r'merchantability', r'fitness for a particular purpose'
        ])
    ]

    @classmethod
    def segment_contract(cls, text: str) -> list[dict[str, Any]]:
        text = text.replace('\r\n', '\n')
        # Split on numbered sections or clause titles
        section_splits = re.split(r'\n(?=(?:[0-9]{1,2}\.\s|(?i:section|article)\s+[0-9]|[A-Z\s]{4,}:))', text)

        clauses = []
        clause_counter = 1
        for sec in section_splits:
            clean = sec.strip()
            if len(clean) < 30:
                continue
            first_line = clean.split('\n')[0].strip()
            title = first_line[:60] if len(first_line) <= 80 else f"Clause {clause_counter}"
            result = cls.classify(clean)
            clauses.append({
                "clause_id": f"CLAUSE_{clause_counter:02d}",
                "title": title,
                "raw_text": clean,
                **result,
            })
            clause_counter += 1
        return clauses

    @classmethod
    def rule_category(cls, text: str, allowed: tuple[str, ...] | None = None) -> str:
        """First keyword rule that matches (the original classifier), or GENERAL."""
        text_lower = text.lower()
        for category, patterns in cls.CATEGORY_PATTERNS:
            if allowed is not None and category not in allowed:
                continue
            if any(re.search(p, text_lower) for p in patterns):
                return category
        return "GENERAL"

    @classmethod
    def classify(cls, text: str, model: CuadClauseModel | None = None) -> dict[str, Any]:
        """Category, confidence, which component decided, and every CUAD clause type detected."""
        model = model or get_model()
        if model is None:
            category = cls.rule_category(text)
            return {"category": category, "confidence": RULE_CONFIDENCE if category != "GENERAL" else 0.5,
                    "source": "rules", "cuad_labels": []}

        probs = model.predict_proba([text])[0]
        predictions = model.predict(text, top=5)
        cuad_labels = [{"label": p.label, "probability": round(p.probability, 3)} for p in predictions]
        for p in predictions:
            if p.label in CUAD_TO_CATEGORY:
                return {"category": CUAD_TO_CATEGORY[p.label], "confidence": round(p.probability, 3),
                        "source": "model", "cuad_labels": cuad_labels}

        category = cls.rule_category(text, allowed=RULE_ONLY_CATEGORIES)
        if category != "GENERAL":
            return {"category": category, "confidence": RULE_CONFIDENCE, "source": "rules", "cuad_labels": cuad_labels}
        # confidence that this is none of the reviewable types = 1 - the highest reviewable-type probability
        reviewable = [probs[model.labels.index(t)] for t in CUAD_TO_CATEGORY if t in model.labels]
        return {"category": "GENERAL", "confidence": round(1.0 - float(max(reviewable, default=0.0)), 3), "source": "model",
                "cuad_labels": cuad_labels}

    @classmethod
    def classify_text(cls, text: str) -> tuple[ClauseCategory, float]:
        result = cls.classify(text)
        return result["category"], result["confidence"]

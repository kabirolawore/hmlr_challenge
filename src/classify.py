"""
---------------------------------------------------------------------
---------------------------------------------------------------------
classify.py - Page classification for planning permission documents.

Classification uses a two-stage hybrid approach:

1. **Rule-based (fast path):** A list of keyword rules is checked first.
    Each rule specifies a set of phrases that must ALL appear in the
    normalised page text for the rule to fire.

2. **Transformer fallback (slow path):** If no rule matches, the page text
    is passed to a zero-shot classification pipeline powered by
    ``facebook/bart-large-mnli``.
---------------------------------------------------------------------
--------------------------------------------------------------------
"""

from typing import Dict, List, Tuple
from transformers import pipeline


# ---------------------------------------------------------------------------
# Human-readable candidate labels for zero-shot classification
# ---------------------------------------------------------------------------


LABEL_MAP = {
    "Local Land Charges Register Entry": "Planning_Register",
    "Notice of Approval of Details": "Approval_Notice",
    "Notice of Approval (Planning Permission)": "Approval_Notice",
    "Grant of Conditional Planning Permission": "Conditional_Planning_Permission",
    "Planning Permission Approval Notice": "Approval_Notice",
}

CANDIDATE_LABELS = list(LABEL_MAP.keys())

# Strong keyword rules first
RULES = [
    ("Planning_Register", ["conditions imposed by", "signature of registrar"]),
    ("Approval_Notice", ["notice of approval", "of details", "approval has been granted"]),
    ("Conditional_Planning_Permission", ["grant of conditional planning permission"]),
    ("Approval_Notice", ["notice of approval", "planning permission has been granted"]),
    ("Approval_Notice", ["application for", "planning permission", "notice of approval"]),
]


def normalise_text(text: str) -> str:
    return " ".join(text.lower().split())


def rule_based_classify(text: str) -> str:
    text = normalise_text(text)

    for label, keywords in RULES:
        if all(keyword in text for keyword in keywords):
            return label

    return "Other"


class PageClassifier:
    def __init__(self, model_name: str = "facebook/bart-large-mnli"):
        self.classifier = pipeline(
            "zero-shot-classification",
            model=model_name,
        )

    def classify(self, text: str) -> str:
        if not text or not text.strip():
            return "Other"

        # First try simple rules
        rule_label = rule_based_classify(text)
        if rule_label != "Other":
            return rule_label

        # Otherwise use transformer
        result = self.classifier(
            text[:2000],
            candidate_labels=CANDIDATE_LABELS,
            multi_label=False,
        )

        best_label = result["labels"][0]
        return LABEL_MAP.get(best_label, "Other")
    
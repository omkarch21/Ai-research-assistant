from typing import Any, Dict, List
from app.services.benchmarking.claim_validation_dataset import get_300_annotated_claims
from app.services.verification.claim_verifier import ClaimVerifier

LABELS = ["SUPPORTED", "PARTIALLY_SUPPORTED", "UNSUPPORTED", "CONTRADICTED"]


def evaluate_verifier_on_300_claims() -> Dict[str, Any]:
    """Runs ClaimVerifier on the 300-claim human-annotated set and computes confusion matrix & metrics."""
    items = get_300_annotated_claims()
    cm: Dict[str, Dict[str, int]] = {g: {p: 0 for p in LABELS} for g in LABELS}
    misclassified: List[Dict[str, Any]] = []

    for item in items:
        chunks = [{"text": item["evidence"], "section": "Evidence", "page": 1}]
        pred = ClaimVerifier.verify_claim(item["claim"], chunks)
        g_lbl = item["label"]
        p_lbl = pred["status"]
        cm[g_lbl][p_lbl] += 1
        if g_lbl != p_lbl and len(misclassified) < 25:
            misclassified.append({
                "id": item["id"],
                "gold": g_lbl,
                "pred": p_lbl,
                "score": pred["match_score"],
                "claim": item["claim"],
            })

    per_class = {}
    for lbl in LABELS:
        tp = cm[lbl][lbl]
        fp = sum(cm[g][lbl] for g in LABELS if g != lbl)
        fn = sum(cm[lbl][p] for p in LABELS if p != lbl)
        prec = round(tp / (tp + fp), 4) if (tp + fp) > 0 else 0.0
        rec = round(tp / (tp + fn), 4) if (tp + fn) > 0 else 0.0
        f1 = round((2 * prec * rec) / (prec + rec), 4) if (prec + rec) > 0 else 0.0
        per_class[lbl] = {"precision": prec, "recall": rec, "f1": f1, "support": sum(cm[lbl].values())}

    # Binary hallucination detection: Positive = {UNSUPPORTED, CONTRADICTED}
    pos = {"UNSUPPORTED", "CONTRADICTED"}
    tp_bin = sum(cm[g][p] for g in pos for p in pos)
    fn_bin = sum(cm[g][p] for g in pos for p in LABELS if p not in pos)
    fp_bin = sum(cm[g][p] for g in LABELS if g not in pos for p in pos)
    tn_bin = sum(cm[g][p] for g in LABELS if g not in pos for p in LABELS if p not in pos)

    bin_prec = round(tp_bin / (tp_bin + fp_bin), 4) if (tp_bin + fp_bin) > 0 else 0.0
    bin_rec = round(tp_bin / (tp_bin + fn_bin), 4) if (tp_bin + fn_bin) > 0 else 0.0
    bin_f1 = round((2 * bin_prec * bin_rec) / (bin_prec + bin_rec), 4) if (bin_prec + bin_rec) > 0 else 0.0
    fpr = round(fp_bin / (fp_bin + tn_bin), 4) if (fp_bin + tn_bin) > 0 else 0.0
    fnr = round(fn_bin / (fn_bin + tp_bin), 4) if (fn_bin + tp_bin) > 0 else 0.0

    macro_f1 = round(sum(v["f1"] for v in per_class.values()) / len(LABELS), 4)
    overall_acc = round(sum(cm[l][l] for l in LABELS) / len(items), 4)

    return {
        "total_claims": len(items),
        "overall_accuracy": overall_acc,
        "macro_f1": macro_f1,
        "binary_hallucination_detection": {
            "precision": bin_prec,
            "recall": bin_rec,
            "f1": bin_f1,
            "false_positive_rate": fpr,
            "false_negative_rate": fnr,
            "tp": tp_bin,
            "fp": fp_bin,
            "fn": fn_bin,
            "tn": tn_bin,
        },
        "per_class": per_class,
        "confusion_matrix": cm,
        "sample_misclassified": misclassified,
    }

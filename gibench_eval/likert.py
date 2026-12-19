"""Offline summaries of existing Q4 or Q5 ratings."""

from collections import Counter
from statistics import mean, stdev


def _quality(scores):
    totals = [sum(row) for row in scores]
    return {
        "sum_mean": mean(totals) if totals else None,
        "composite_mean": mean(totals) / 5 if totals else None,
        "composite_sd": stdev(totals) / 5 if len(totals) > 1 else None,
        "dimension_means": [mean(column) for column in zip(*scores)] if scores else [None] * 5,
    }


def summarize_likert(question, records):
    """Summarize one question for one model, keyed by image ID."""
    if question not in ("Q4", "Q5") or not isinstance(records, dict) or not records:
        raise ValueError("Expected Q4 or Q5 and a nonempty image dictionary")
    valid = []
    unresolved = {}
    counts = Counter()
    for image, row in records.items():
        status = row.get("status") if isinstance(row, dict) else None
        if status == "valid":
            scores = row.get("scores")
            if (not isinstance(scores, (list, tuple)) or len(scores) != 5
                    or any(type(value) is not int or not 1 <= value <= 5 for value in scores)):
                raise ValueError(f"{image}: expected five integer scores in 1–5")
            valid.append(scores)
        elif status in ("pending", "missing"):
            unresolved[image] = status
        elif status not in ("technical_failure", "provider_rejection", "text_refusal"):
            raise ValueError(f"{image}: missing record or unknown status")
        counts[status] += 1
    total = len(records)
    return {
        "question": question,
        "status_counts": dict(counts),
        "n_total": total,
        "n_valid": len(valid),
        "unresolved": unresolved,
        "valid_answer_rate": None if unresolved else len(valid) / total,
        **_quality(valid),
        "zero_imputed": None if unresolved else _quality(valid + [[0] * 5] * (total - len(valid))),
    }


def common_valid(question, models):
    """Compare explicitly selected models on images valid for every model."""
    if not isinstance(models, dict) or len(models) < 2:
        raise ValueError("Specify at least two models")
    images = None
    for model, records in models.items():
        unresolved = summarize_likert(question, records)["unresolved"]
        if unresolved:
            raise ValueError(f"{model}: unresolved records {unresolved}")
        if images is None:
            images = records.keys()
            common = set(images)
        elif images != records.keys():
            raise ValueError(f"{model}: inconsistent image IDs {images ^ records.keys()}")
        common.intersection_update(image for image, row in records.items() if row["status"] == "valid")
    return {
        "question": question,
        "n_total": len(images),
        "n_common": len(common),
        "models": {model: _quality([records[i]["scores"] for i in common])
                   for model, records in models.items()},
    }

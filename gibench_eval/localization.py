"""Offline Q2 lesion localization (first_box_v1)."""

import re
from math import fsum


_DECIMAL = re.compile(r"-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
_TOKEN = (r"(?<![A-Za-z0-9_])[+-]?(?:[0-9.]+(?:[eE][+-]?[0-9]+)?"
          r"|(?i:nan|infinity|inf))(?![A-Za-z0-9_])")
_LIST = re.compile(rf"{_TOKEN}(?:\s*,\s*{_TOKEN})*")


def _boxes(text):
    # 先匹配完整数列，避免从五元组或科学计数法中截取四个数。
    for match in _LIST.finditer(text):
        tokens = [token.strip() for token in match.group().split(",")]
        if not tokens[-1].endswith(".."):
            tokens[-1] = tokens[-1].removesuffix(".")
        if len(tokens) == 4 and all(_DECIMAL.fullmatch(t) for t in tokens):
            yield tuple(map(float, tokens))


def _iou(box, truth):
    x, y, right, bottom = box
    a, b, c, d = truth
    overlap = max(0, min(right, c) - max(x, a)) * max(0, min(bottom, d) - max(y, b))
    if not overlap:
        return 0.0
    return overlap / ((right - x) * (bottom - y) + (c - a) * (d - b) - overlap)


_NO_LESION = re.compile(r"无[。.]?|```(?:[A-Za-z0-9_+-]+\r?\n)?\s*无[。.]?\s*```")


def score_q2(text, truth, width, height, *, status="valid"):
    """Score one raw answer against an original-pixel rectangle."""
    if status in {"pending", "missing"}:
        return dict(status=status, outcome=None, box_count=None,
                    raw_box=None, pixel_box=None, iou=None)
    if status not in {"valid", "provider_rejection", "technical_failure", "text_refusal"}:
        raise ValueError(f"Unknown status: {status}")
    if width <= 0 or height <= 0:
        raise ValueError("Expected positive image dimensions")
    if status == "valid":
        if not isinstance(text, str):
            raise ValueError("Supply response text or an explicit status")
        if not re.sub(r"\\[nrt]", "", text).strip():
            status = "technical_failure"
    row = dict(status=status, outcome="no_valid_answer", box_count=0,
               raw_box=None, pixel_box=None, iou=0.0)
    if status != "valid":
        return row
    boxes = list(_boxes(text))
    if not boxes:
        row["outcome"] = ("explicit_no_lesion" if _NO_LESION.fullmatch(text.strip())
                          else "format_violation")
        return row
    raw = boxes[0]
    box = _pixels(raw, width, height)
    return dict(status=status, outcome="parsable_box", box_count=len(boxes),
                raw_box=raw, pixel_box=box, iou=_iou(box, truth))


def _pixels(raw, width, height, profile="first_box_v1"):
    x, y, right, bottom = raw
    if profile == "short_side_768":
        k = min(1, 2048 / max(width, height))
        k *= min(1, 768 / min(width * k, height * k))
        x, y, right, bottom = (v / k for v in raw)
    elif profile == "fixed_frame_896":
        x, y, right, bottom = (v * size / 896 for v, size in zip(raw, (width, height) * 2))
    elif all(0 <= v <= 1 for v in raw):
        x, y, right, bottom = x * width, y * height, right * width, bottom * height
    elif profile == "uniform_norm_1000" and max(raw) <= 1000:
        x, y, right, bottom = (v * size / 1000 for v, size in zip(raw, (width, height) * 2))
    if right < x or bottom < y:
        right, bottom = x + right, y + bottom
    return x, y, right, bottom


def score_reader(drag, truth):
    """Score a reader's two drag endpoints in original pixels."""
    x, y, u, v = drag
    box = min(x, u), min(y, v), max(x, u), max(y, v)
    return dict(box_count=1, raw_box=tuple(drag), pixel_box=box, iou=_iou(box, truth))


def _metrics(rows):
    scores = [row["iou"] for row in rows.values()]
    n = len(scores)
    parsed = sum(row["outcome"] == "parsable_box" for row in rows.values())
    total = fsum(scores)
    metrics = dict(miou=total / n, conditional_miou=total / parsed if parsed else None,
                   parsable_box_rate=parsed / n,
                   recall_50=sum(v >= .5 for v in scores) / n,
                   recall_75=sum(v >= .75 for v in scores) / n)
    return metrics, dict(dict.fromkeys(metrics, n), conditional_miou=parsed)


def evaluate_q2(images, answers):
    """Evaluate an ID -> (truth, width, height) set and ID -> answer records."""
    if not images or answers.keys() - images.keys():
        raise ValueError("Expected a nonempty image set covering all answer IDs")
    rows = {}
    for key, image in images.items():
        answer = answers.get(key, {"status": "missing"})
        status = answer.get("status", "valid")
        text = answer["text"] if status == "valid" else answer.get("text", "")
        rows[key] = score_q2(text, *image, status=status)
    missing = [k for k, r in rows.items() if r["status"] == "missing"]
    pending = [k for k, r in rows.items() if r["status"] == "pending"]
    complete = not (missing or pending)
    metrics, denominators = _metrics(rows) if complete else (None, None)
    return dict(rows=rows, complete=complete, missing=missing, pending=pending,
                metrics=metrics, denominators=denominators)


_RESIZE = {"short_side_768": "gpt-4o", "fixed_frame_896": "medgemma-27b-it"}


def _rescore(images, rows, profile):
    updated = {}
    for key, row in rows.items():
        if not row["box_count"]:
            updated[key] = row
        elif profile == "multi_box_zero":
            updated[key] = dict(row, iou=0.0) if row["box_count"] > 1 else row
        else:
            truth, width, height = images[key]
            box = _pixels(row["raw_box"], width, height, profile)
            updated[key] = dict(row, pixel_box=box, iou=_iou(box, truth))
    return _metrics(updated)[0]


def sensitivity_q2(images, models):
    """Compare ID-keyed answers by model on one shared image set."""
    base = {name: evaluate_q2(images, answers) for name, answers in models.items()}
    comparable = len(base) > 1 and all(r["complete"] for r in base.values())
    results = {}
    for profile in ("first_box_v1", "uniform_norm_1000", *_RESIZE, "multi_box_zero"):
        batch = {}
        for name, report in base.items():
            applied = profile if _RESIZE.get(profile, name) == name else "first_box_v1"
            primary = metrics = report["metrics"]
            delta = None
            if report["complete"]:
                if applied != "first_box_v1":
                    metrics = _rescore(images, report["rows"], applied)
                delta = {k: v - primary[k] if v is not None else None for k, v in metrics.items()}
            batch[name] = dict(applied_profile=applied, metrics=metrics, delta=delta,
                               rank=None, delta_rank=None, complete=report["complete"],
                               pending=report["pending"], missing=report["missing"],
                               denominators=report["denominators"])
        results[profile] = batch
        if comparable:
            scores = [r["metrics"]["miou"] for r in batch.values()]
            for name, result in batch.items():
                value = result["metrics"]["miou"]
                rank = sum(v > value for v in scores) + (scores.count(value) + 1) / 2
                result["rank"] = rank
                result["delta_rank"] = rank - results["first_box_v1"][name]["rank"]
    return results

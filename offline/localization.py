from collections import Counter
from math import fsum, isfinite
import re

DECIMAL = re.compile(r"-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
# 先读完整数列，再校验长度和文法，避免从五元组或科学计数法中截出四个数。
NUMERIC_TOKEN = r"(?<![A-Za-z0-9_])[+-]?(?:[0-9.]+(?:[eE][+-]?[0-9]+)?|(?i:nan|infinity|inf))(?![A-Za-z0-9_])"
NUMBER_LIST = re.compile(rf"{NUMERIC_TOKEN}(?:\s*,\s*{NUMERIC_TOKEN})*")
NO_LESION = re.compile(r"无[。.]?|```(?:[A-Za-z0-9_+-]+\r?\n)?\s*无[。.]?\s*```")


RATES = ("mIoU", "conditional_mIoU", "recall_at_05", "recall_at_075", "parsable_box_rate")
METRICS = ("denominator", *RATES, "unparsable", "no_valid_answer", "format_violation",
           "explicit_no_lesion", "parsable_iou_zero", "parsable_iou_pos", "multi_box_count")


def box_iou(box, truth):
    x1, y1, x2, y2 = box
    gt_x1, gt_y1, gt_x2, gt_y2 = truth
    overlap = max(0, min(x2, gt_x2) - max(x1, gt_x1)) * max(0, min(y2, gt_y2) - max(y1, gt_y1))
    if not overlap:
        return 0.0
    return overlap / ((x2 - x1) * (y2 - y1) + (gt_x2 - gt_x1) * (gt_y2 - gt_y1) - overlap)


def recall_at(ious, tau):
    return sum(iou >= tau for iou in ious) / len(ious) if ious else "NA"


def overall_metrics(scores):
    counts = Counter(kind for kind, _, _ in scores)
    ious = [iou for _, iou, _ in scores]
    total = len(scores)
    parsable = counts["parsable_iou_zero"] + counts["parsable_iou_pos"]
    summed = fsum(ious)
    if total:
        rates = (summed / total, summed / parsable if parsable else "NA",
                 recall_at(ious, .5), recall_at(ious, .75), parsable / total)
    else:
        rates = ("NA",) * 5
    unparsable = counts["no_valid_answer"] + counts["format_violation"]
    return (total, *rates, unparsable, counts["no_valid_answer"], counts["format_violation"],
            counts["explicit_no_lesion"], counts["parsable_iou_zero"], counts["parsable_iou_pos"],
            sum(multi for _, _, multi in scores))


def pixel_box(coords, w, h, rule):
    tests = {"all_within_unit": all(0 <= v <= 1 for v in coords),
             "any_above_1000": max(coords) > 1000,
             "pixel_exceeds_image": max(coords[::2]) > w or max(coords[1::2]) > h}
    scale = next((r["scale"] for r in rule["box_rules"] if tests[r["when"]]), rule["scale"])
    if scale != "pixel":
        divisor = {"unit_only": 1, "norm_1000": 1000}[scale]
        coords = [v * size / divisor for v, size in zip(coords, (w, h, w, h))]
    if not all(map(isfinite, coords)):
        raise ValueError("Q2 coordinates must be finite")
    x, y, u, v = coords
    if u < x or v < y:
        if rule["reversed_corner_rule"] == "xywh_legacy":
            return [x, y, x+u, y+v]
        return [min(x,u), min(y,v), max(x,u), max(y,v)]
    return coords


def parse_boxes(text):
    for match in NUMBER_LIST.finditer(text):
        tokens = [token.strip() for token in match.group().split(",")]
        if not tokens[-1].endswith(".."):
            tokens[-1] = tokens[-1].removesuffix(".")
        if len(tokens) == 4 and all(DECIMAL.fullmatch(token) for token in tokens):
            yield list(map(float, tokens))


def localization(rows, rule, invalid):
    scores, details = [], {}
    for row in rows:
        xs = [float(x) for b in row["boxes"] for x in b[::2]]
        ys = [float(y) for b in row["boxes"] for y in b[1::2]]
        truth = [min(xs), min(ys), max(xs), max(ys)]
        text = row["Q2"]
        boxes = list(parse_boxes(text))
        pred, iou = None, 0.0
        if boxes:
            pred = pixel_box(boxes[0], row["width"], row["height"], rule)
            iou = box_iou(pred, truth)
            kind = "parsable_iou_pos" if iou else "parsable_iou_zero"
        elif NO_LESION.fullmatch(text.strip()):
            kind = "explicit_no_lesion"
        else:
            kind = "no_valid_answer" if text in invalid else "format_violation"
        details[row["id"]] = dict(truth=truth, prediction=pred, outcome=kind, iou=iou,
                                  box_count=None if kind == "no_valid_answer" else len(boxes))
        scores.append((kind, iou, len(boxes) > 1))
    ious = [score[1] for score in scores]
    curve = {f"{i/20:.2f}": recall_at(ious, i/20) for i in range(21)}
    return dict(zip(METRICS, overall_metrics(scores)), per_image=details, recall_at_tau=curve)

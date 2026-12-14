"""Offline GI-Bench evaluation, one model and cohort per call."""

import json
import re
from collections import Counter
from pathlib import Path
from statistics import mean, stdev

from .localization import localization
from .options import DIAGNOSIS_DOMAIN, SITES, parse_option
from .validation import INVALID, validate

ROOT = Path(__file__).parent
RULES = json.loads((ROOT / "q2_coordinates.json").read_text(encoding="utf-8"))["models"]
PROMPTS = json.loads((ROOT / "primary_zh.json").read_text(encoding="utf-8"))
OPTIONS = {s: dict(re.findall(r"([A-Z])\.([^、]+)", text))
           for s, text in PROMPTS["Q3"].items()}


def classification(rows, question):
    anatomy = question == "Q1"
    domains = {"": SITES} if anatomy else {s: letters[:-1] for s, letters in DIAGNOSIS_DOMAIN.items()}
    columns = list(SITES) if anatomy else [*"ABCDEFG", "no_lesion", "other_valid_option"]
    columns.extend(("no_valid_answer", "format_violation"))
    cells = Counter()
    positives = Counter()
    for row in rows:
        scope, truth = ("", row["site"]) if anatomy else (row["site"], row["diagnosis"])
        text = row[question]
        if text in INVALID:
            answer = "no_valid_answer"
        else:
            answer = parse_option(text, SITES if anatomy else OPTIONS[scope]) or "format_violation"
            if not anatomy and answer == DIAGNOSIS_DOMAIN[scope][-1]:
                answer = "no_lesion"
        cells[scope, truth, answer] += 1
        positives[SITES.get(scope), answer] += 1

    matrix = []
    for scope, domain in domains.items():
        for truth in domain:
            counts = {c: cells[scope, truth, c] for c in columns}
            support = sum(counts.values())
            entry = dict(true_option=truth, support=support, **counts)
            if not anatomy:
                entry.update(anatomical_site=SITES[scope], disease=OPTIONS[scope][truth])
                if scope == "B":
                    entry["G"] = "NA"
            matrix.append(entry)

    def summarize(entries):
        n = sum(c["support"] for c in entries)
        invalid = sum(c["no_valid_answer"] for c in entries)
        violations = sum(c["format_violation"] for c in entries)
        correct = sum(c[c["true_option"]] for c in entries)
        recalls, f1s = [], []
        for c in entries:
            if c["support"]:
                label = c["true_option"]
                recalls.append(c[label] / c["support"])
                f1s.append(2 * c[label] / (c["support"] + positives[c.get("anatomical_site"), label]))
        return dict(n_images=n, valid_answer=n-invalid-violations, format_violation=violations,
                    no_valid_answer=invalid, correct=correct, accuracy=correct/n if n else "NA",
                    macro_accuracy=mean(recalls) if n else "NA", macro_f1=mean(f1s) if n else "NA")

    result = dict(summarize(matrix), confusion=matrix)
    if not anatomy:
        result["by_site"] = {SITES[s]: summarize([c for c in matrix if c["anatomical_site"] == SITES[s]])
                             for s in domains}
    return result


def quality(rows, question):
    answers = [row[question] for row in rows]
    counts = Counter(a["status"] for a in answers)
    valid = [a["scores"] for a in answers if a["status"] == "valid"]
    n = len(answers)
    base = dict(n_total=n, n_scored=sum(a["scores"] is not None for a in answers),
                n_valid=len(valid), valid_answer_rate=len(valid)/n if n else "NA",
                **{reason: counts[reason] for reason in INVALID})

    def summary(scores):
        totals = list(map(sum, scores))
        mu = mean(totals) if totals else "NA"
        sd = stdev(totals) if len(totals) > 1 else "NA"
        return dict(base, composite_mean=mu/5 if totals else "NA",
                    composite_sd=sd/5 if len(totals) > 1 else "NA", sum_mean=mu, sum_sd=sd,
                    **{f"dim{i+1}_mean": mean(s[i] for s in scores) if scores else "NA"
                       for i in range(5)})

    return dict(valid_only=summary(valid), zero_imputed=summary(valid + [[0]*5] * (n-len(valid))))


def evaluate(data):
    validate(data, RULES)
    rows = data["rows"]
    result = {q: classification(rows, q) for q in ("Q1", "Q3")}
    result["Q2"] = localization(rows, RULES[data["model"]], INVALID)
    for q in ("Q4", "Q5"):
        result[q] = quality(rows, q)
    return result

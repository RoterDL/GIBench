"""Offline scoring for anatomical localization and diagnosis."""

import re
from collections import Counter, defaultdict
from statistics import mean


SITES = {"A": "食管", "B": "胃", "C": "十二指肠", "D": "结直肠"}
DIAGNOSES = {
    "A": {"A": "食管静脉曲张", "B": "反流性食管炎", "C": "Barrett食管", "D": "食管粘膜下肿瘤", "E": "食管异物", "F": "食管早期肿瘤", "G": "食管进展期肿瘤", "H": "无"},
    "B": {"A": "胃底静脉曲张", "B": "胃良性息肉", "C": "早期胃癌", "D": "进展期胃癌", "E": "胃黏膜下肿瘤", "F": "消化性溃疡", "G": "无"},
    "D": {"A": "增生性息肉", "B": "腺瘤性息肉", "C": "锯齿状病变", "D": "黏膜下肿瘤", "E": "进展期结直肠癌", "F": "结肠憩室", "G": "炎症性肠病", "H": "无"},
}
CONCLUSION = (r"(?:因此[，,]?\s*)?(?:(?:最终)?答案|结论)\s*(?:[为是]\s*[:：]?|[:：])"
              r"|(?:即|对应)选项\s*[:：]?")
OPTION = r"(?:\*\*([A-Z])[.．。]?\*\*|([A-Z]))"
MARKED_OPTION = re.compile(rf"(?:{CONCLUSION})[ \t]*{OPTION}(?![A-Za-z])")


def _parse_option(text, options):
    text = text.replace(r"\n", "\n").replace(r"\t", "\t").replace(r"\r", "\r").strip()
    match = re.fullmatch(r"([A-Z])[.．。]?", text)
    if match:
        return match[1] if match[1] in options else ""
    if len(text.splitlines()) == 1:
        labeled = re.fullmatch(r"([A-Z])(?:\s*[.．。、:：]\s*|\s+)(.+)", text)
        if labeled:
            label = labeled[2].strip().rstrip(".．。").replace("黏", "粘")
            if labeled[1] not in options:
                return ""
            if label == options[labeled[1]].replace("黏", "粘"):
                return labeled[1]
            if any(label.startswith(other.replace("黏", "粘")) for key, other in options.items() if key != labeled[1]):
                return ""
    # 独立末行优先。连续几行都是选项时，必须给出同一字母。
    choices = set()
    for line in reversed(text.splitlines()):
        if not line.strip():
            continue
        match = re.fullmatch(rf"{OPTION}[.．。]?", line.strip())
        if not match:
            break
        choices.add(match[1] or match[2])
    if not choices:
        # 跨句的并列备选仍属同一结论，独立的复核说明可以引出新结论。
        end = None
        for match in MARKED_OPTION.finditer(text):
            if re.search(r"(?:不是?|非|排除)\s*$", text[:match.start()]):
                continue
            if end is not None:
                gap = text[end:match.start()]
                bridge = gap.strip(" \t\r\n.．。!?！？,，;；、/")
                if re.search(r"[.．。!?！？\r\n]", gap) and bridge not in ("", "或", "或者", "亦或", "还是"):
                    choices.clear()
            choices.add(match[1] or match[2])
            end = match.end()
        if end is None or text[end:] not in ("", ".", "．", "。"):
            return ""
    if len(choices) != 1:
        return ""
    answer, = choices
    return answer if answer in options else ""


def _score(text, options, prefix, truth, status):
    option = None
    if status == "valid":
        if not isinstance(text, str):
            raise ValueError("Supply response text or an explicit status")
        if not re.sub(r"\\[nrt]", "", text).strip():
            status = "technical_failure"
        else:
            option = _parse_option(text, options)
    if status == "valid":
        outcome = "valid_answer" if option else "format_violation"
    elif status in ("provider_rejection", "technical_failure", "text_refusal"):
        outcome = "no_valid_answer"
    elif status in ("pending", "missing"):
        outcome = None
    else:
        raise ValueError(f"Unknown status: {status}")
    return {"reference": prefix + truth, "prediction": prefix + option if option else None,
            "status": status, "outcome": outcome, "correct": option == truth if outcome else None}


def score_q1(text, *, site, status="valid"):
    """Score one anatomical localization response against the reference site."""
    if site not in DIAGNOSES:
        raise ValueError("Reference site must be A, B or D")
    return _score(text, SITES, "", site, status)


def score_q3(text, *, site, diagnosis, status="valid"):
    """Score one diagnosis response using the reference site and diagnosis letters."""
    if site not in DIAGNOSES or DIAGNOSES[site].get(diagnosis) in (None, "无"):
        raise ValueError("Expected a reference disease option for the reference site")
    return _score(text, DIAGNOSES[site], site + ":", diagnosis, status)


def summarize_classification(rows, *, diseases=None):
    """Aggregate one task for one model, keyed by unique image identifiers."""
    if len({":" in row["reference"] for row in rows.values()}) != 1:
        raise ValueError("Supply a nonempty set of answers for exactly one question")
    missing = [i for i, row in rows.items() if row["status"] == "missing"]
    pending = [i for i, row in rows.items() if row["status"] == "pending"]
    if missing or pending:
        return {"complete": False, "missing": missing, "pending": pending,
                "accuracy": None, "macro_f1": None, "macro_f1_ci": None}
    counts = Counter(row["outcome"] for row in rows.values())
    confusion = defaultdict(Counter)
    support, predicted, hits = Counter(), Counter(), Counter()
    for row in rows.values():
        ref, pred = row["reference"], row["prediction"]
        confusion[ref][pred or row["outcome"]] += 1
        support[ref] += 1
        if pred:
            predicted[pred] += 1
        if row["correct"]:
            hits[ref] += 1

    per_class = {}
    for key in sorted(support.keys() | predicted.keys()):
        n, p, tp = support[key], predicted[key], hits[key]
        per_class[key] = {"support": n, "tp": tp, "fp": p - tp, "fn": n - tp,
                          "f1": 2 * tp / (n + p)}
    interval = _interval(rows, diseases, sorted(support)) if diseases is not None else None
    return {"complete": True, "counts": dict(counts), "confusion": dict(confusion),
            "per_class": per_class, "accuracy": hits.total() / len(rows),
            "macro_f1": mean(per_class[k]["f1"] for k in support), "macro_f1_ci": interval}


def _interval(rows, diseases, classes):
    import numpy as np

    if diseases.keys() != rows.keys() or not all(diseases.values()):
        raise ValueError("Supply one nonempty disease label per image")
    ordered = sorted((diseases[i], i) for i in rows)
    strata = defaultdict(list)
    truth = np.zeros((len(rows), len(classes)))
    predicted = np.zeros_like(truth)
    for index, (disease, image) in enumerate(ordered):
        row = rows[image]
        strata[disease].append(index)
        truth[index, classes.index(row["reference"])] = 1
        if row["prediction"] in classes:
            predicted[index, classes.index(row["prediction"])] = 1

    rng = np.random.default_rng(20261212)
    weights = np.zeros((5000, len(rows)))
    for indices in strata.values():
        n = len(indices)
        weights[:, indices] = rng.multinomial(n, np.full(n, 1 / n), size=5000)
    support = weights @ truth
    tp = weights @ (truth * predicted)
    f1 = 2 * tp / np.where(support > 0, support + weights @ predicted, np.nan)
    lo, hi = np.percentile(np.nanmean(f1, axis=1), [2.5, 97.5], method="linear")
    return ("NE", "NE") if lo == hi else (float(lo), float(hi))

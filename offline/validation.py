from math import isfinite

from .options import DIAGNOSIS_DOMAIN

INVALID = ("provider_blocked", "technical_failure", "text_refusal")


def validate(data, rules):
    if not isinstance(data, dict) or data.keys() != {"model", "rows"} or not isinstance(data["rows"], list):
        raise ValueError("expected model and a rows array")
    if not isinstance(data["model"], str) or data["model"] not in rules:
        raise ValueError("unknown model coordinate profile")
    seen = set()
    for i, r in enumerate(data["rows"]):
        fields = {"id", "site", "diagnosis", "width", "height", "boxes", "Q1", "Q2", "Q3", "Q4", "Q5"}
        if not isinstance(r, dict) or r.keys() != fields:
            raise ValueError(f"rows[{i}]: missing or unexpected fields")
        key = r["id"]
        if not isinstance(key, str) or not key.strip() or key in seen:
            raise ValueError(f"rows[{i}]: missing or duplicate id")
        seen.add(key)
        site, label = r["site"], r["diagnosis"]
        if (not isinstance(site, str) or site not in DIAGNOSIS_DOMAIN or not isinstance(label, str)
                or len(label) != 1 or label not in DIAGNOSIS_DOMAIN[site][:-1]):
            raise ValueError(f"rows[{i}]: invalid site or diagnosis")
        if any(type(r[k]) is not int or r[k] <= 0 for k in ("width", "height")):
            raise ValueError(f"rows[{i}]: expected positive integer image dimensions")
        if not isinstance(r["boxes"], list) or not r["boxes"]:
            raise ValueError(f"rows[{i}]: expected at least one ground truth box")
        for box in r["boxes"]:
            if (not isinstance(box, list) or len(box) != 4
                    or not all(type(v) in (int, float) and isfinite(v) for v in box)
                    or box[0] == box[2] or box[1] == box[3]):
                raise ValueError(f"rows[{i}]: expected finite non-degenerate ground truth boxes")
        for q in ("Q1", "Q2", "Q3"):
            if not isinstance(r[q], str) or not r[q].strip():
                raise ValueError(f"rows[{i}]: {q} requires answer text or an invalid response code")
        for q in ("Q4", "Q5"):
            a = r[q]
            if (not isinstance(a, dict) or a.keys() != {"status", "scores"}
                    or a["status"] not in ("valid", *INVALID)):
                raise ValueError(f"rows[{i}]: {q} requires a known status and scores")
            scores = a["scores"]
            if scores is None and a["status"] != "valid":
                continue
            if (not isinstance(scores, list) or len(scores) != 5
                    or not all(type(v) is int and 1 <= v <= 5 for v in scores)):
                raise ValueError(f"rows[{i}]: {q} scores must be five integers from 1 to 5")

"""Offline GI-Bench model–reader comparisons."""

from collections import defaultdict
from statistics import fmean


TOL = 1e-12
PRIMARY = {"Q1": "accuracy", "Q2": "mIoU", "Q3": "accuracy",
           "Q4": "composite", "Q5": "composite"}


def compare_readers(question, diseases, model, readers):
    """Compare one model with three readers using scores keyed by image ID."""
    import numpy as np

    if len(readers) != 3 or not diseases or question not in PRIMARY:
        raise ValueError("Expected three readers, a nonempty image set and Q1–Q5")

    def checked(data):
        if not data.keys() <= diseases.keys():
            raise ValueError("Unknown image ID")
        values = {k: float(v) for k, v in data.items() if v is not None}
        if question in ("Q4", "Q5"):
            if not all(1 <= v <= 5 for v in values.values()):
                raise ValueError("Expected valid composite scores in [1, 5]")
        else:
            if len(values) != len(diseases):
                raise ValueError("Q1–Q3 require a score for every image")
            if not all(0 <= v <= 1 if question == "Q2" else v in (0, 1)
                       for v in values.values()):
                raise ValueError("Expected IoU in [0, 1] or binary correctness")
        return values

    valid = checked(model)
    scores = {name: checked(data) for name, data in readers.items()}
    paired = defaultdict(list)
    for key in sorted(set(valid).intersection(*scores.values()), key=lambda k: (diseases[k], k)):
        paired[diseases[key]].append(key)

    model_means, group_means, differences = [], [], []
    for keys in paired.values():
        m = np.array([valid[key] for key in keys])
        r = np.array([[reader[key] for reader in scores.values()] for key in keys])
        model_means.append(m.mean())
        group_means.append(r.mean())
        differences.append((m[:, None] - r).mean(axis=0))

    h = len(paired)
    matrix = np.asarray(differences).reshape(h, len(scores))
    result = _fixed(model_means, group_means, matrix)
    result.update(question=question, paired_images=dict(paired), n_diseases=h,
                  n_images_paired=sum(map(len, paired.values())), n_readers=len(scores),
                  n_model=len(valid), reader_counts={k: len(v) for k, v in scores.items()},
                  model_image_mean=fmean(valid.values()) if valid else "NE",
                  group_image_mean=(fmean(fmean(v.values()) for v in scores.values())
                                    if all(scores.values()) else "NE"))
    result.update(dict.fromkeys(("ci_orh_lower", "ci_orh_upper", "df_orh",
                                 "loro_min", "loro_max"), "NE"))
    result.update(_sensitivity(matrix, result))
    return result


def _interval(delta, se, df):
    from scipy.stats import t

    margin = t.ppf(.975, df) * se
    return delta - margin, delta + margin


def _fixed(model_means, group_means, differences):
    import numpy as np
    from scipy.stats import t

    h = len(differences)
    result = dict.fromkeys(("model_mean", "group_mean_matched", "delta", "se_fixed", "df_fixed",
                            "ci_fixed_lower", "ci_fixed_upper", "p_raw"), "NE")
    result["status"] = "insufficient_diseases"
    if not h:
        return result
    d = differences.mean(axis=1)
    delta = d.mean()
    result.update(model_mean=np.mean(model_means), group_mean_matched=np.mean(group_means), delta=delta)
    if h == 1:
        return result
    se = d.std(ddof=1) / np.sqrt(h)
    result.update(se_fixed=se, df_fixed=h - 1)
    if se <= TOL:
        if abs(delta) <= TOL:
            result.update(status="zero_diff", p_raw=1.0)
        else:
            result.update(status="zero_variance")
    else:
        lower, upper = _interval(delta, se, h - 1)
        result.update(status="ok", ci_fixed_lower=lower, ci_fixed_upper=upper,
                      p_raw=2 * t.sf(abs(delta) / se, h - 1))
    return result


def _sensitivity(differences, fixed):
    import numpy as np

    if not len(differences):
        return {}
    h, readers = differences.shape
    reader_means = differences.mean(axis=0)
    loro = (reader_means.sum() - reader_means) / (readers - 1)
    result = {"loro_min": loro.min(), "loro_max": loro.max()}
    if h < 2:
        return result
    reader_sd = reader_means.std(ddof=1)
    cov = np.cov(differences, rowvar=False) / h
    average_cov = cov[~np.eye(readers, dtype=bool)].mean()
    fixed_var = fixed["se_fixed"] ** 2
    variance = max(fixed_var, reader_sd ** 2 / readers + max(0, average_cov))
    if np.sqrt(variance) <= TOL:
        return result
    fixed_has_ci = fixed["se_fixed"] > TOL
    if fixed_has_ci and (reader_sd <= TOL or variance <= fixed_var + 1e-15):
        df = h - 1
        lower, upper = fixed["ci_fixed_lower"], fixed["ci_fixed_upper"]
    else:
        df = h - 1
        if reader_sd > TOL:
            df = min(df, (readers - 1) * (readers * variance / reader_sd ** 2) ** 2)
        lower, upper = _interval(fixed["delta"], np.sqrt(variance), df)
    return dict(result, ci_orh_lower=lower, ci_orh_upper=upper, df_orh=df)


def holm(p_values):
    """Return (adjusted p, significant) in input order, counting NE in family size."""
    size = len(p_values)
    result = [("NE", "NE")] * size
    finite = sorted((float(p), i) for i, p in enumerate(p_values) if p != "NE")
    adjusted = 0.0
    for rank, (p, index) in enumerate(finite):
        if not 0 <= p <= 1:
            raise ValueError("Expected p in [0, 1] or NE")
        adjusted = min(1.0, max(adjusted, (size - rank) * p))
        result[index] = (adjusted, adjusted < .05)
    return result


def paper_comparisons(diseases, scores, models, groups):
    """Run one Holm family for 12 selected models, two groups and five tasks."""
    readers = [name for members in groups.values() for name in members]
    if (len(models) != 12 or len(set(models)) != 12 or len(groups) != 2
            or len(set(readers)) != 6 or set(models).intersection(readers)
            or any(len(group) != 3 for group in groups.values())):
        raise ValueError("Expected 12 distinct models and two disjoint groups of three readers")
    rows = []
    for question, metric in PRIMARY.items():
        task = scores[question]
        for group, members in groups.items():
            by_reader = {name: task[name] for name in members}
            for model in models:
                row = compare_readers(question, diseases, task[model], by_reader)
                row.update(model=model, metric=metric, seniority_group=group)
                rows.append(row)
    for row, (p, significant) in zip(rows, holm([r["p_raw"] for r in rows])):
        row.update(p_holm=p, sig_holm=significant)
    return rows

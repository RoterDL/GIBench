"""Offline Q4/Q5 rater agreement, descriptive bias and ranking stability."""

from collections import Counter
from dataclasses import dataclass
from itertools import combinations
from typing import Mapping, Sequence

import numpy as np
from scipy.special import expit, logit
from scipy.stats import t

_EXPERTS = ("expert1", "expert2", "expert3")
_JUDGES = ("primary", "second")
_DIMS = ("composite", "dim1", "dim2", "dim3", "dim4", "dim5")
_COMPARISONS = (("primary", "expert_mean"), ("second", "expert_mean"), ("second", "primary"))

__all__ = ["Response", "agreement", "scoring_bias", "ranking_stability"]


@dataclass(frozen=True)
class Response:
    disease: str
    image: str
    respondent: str
    status: str
    scores: Mapping[str, Sequence[int]]


def jackknife_ci(diseases, compute_for_subset, scale_kind):
    """回调接收保留的病种元组，返回点估计或 None。"""
    diseases = tuple(diseases)
    estimate = compute_for_subset(diseases)
    if estimate is None:
        return ("NE", "NE", "NE", "NE", "ne")
    unavailable = (estimate, "NE", "NE", "NE", "ci_ne")
    g = len(diseases)
    if g < 2:
        return unavailable
    folds = [compute_for_subset(diseases[:i] + diseases[i+1:]) for i in range(g)]
    if None in folds:
        return unavailable
    values = np.asarray([estimate, *folds])
    scale = "raw"
    if scale_kind == "bounded_minus1_1" and np.all(np.abs(values) < 1):
        values, scale = np.arctanh(values), "atanh"
    elif scale_kind == "proportion_0_1" and np.all((values > 0) & (values < 1)):
        values, scale = logit(values), "logit"
    se = np.sqrt((g - 1) / g * np.sum((values[1:] - values[1:].mean())**2))
    if se <= 1e-12:
        return unavailable
    margin = t.ppf(0.975, g - 1) * se
    lower, upper = values[0] - margin, values[0] + margin
    if scale == "atanh":
        lower, upper = np.tanh([lower, upper])
    elif scale == "logit":
        lower, upper = expit([lower, upper])
    elif scale_kind == "proportion_0_1":
        lower, upper, scale = max(0., lower), min(1., upper), "raw_clipped"
    elif scale_kind == "bounded_minus1_1" and upper > 1:
        upper, scale = 1., "raw_clipped"
    return estimate, lower, upper, scale, "ok"


def _interval(labels, compute, scale="raw"):
    diseases = tuple(np.unique(labels))
    point, lo, hi, transform, status = jackknife_ci(diseases, compute, scale)
    return dict(n_pairs=len(labels), n_diseases=len(diseases), estimate=point,
                ci_lower=lo, ci_upper=hi, ci_scale=transform, status=status)


def _columns(records):
    scores = {s: np.asarray([r.scores[s] for r in records], dtype=int).reshape(-1, 5)
              for s in (*_EXPERTS, *_JUDGES)}
    scores["expert_mean"] = np.mean([scores[e] for e in _EXPERTS], axis=0)
    for i, dim in enumerate(_DIMS):
        yield dim, {s: x[:, i-1] if i else x.mean(axis=1) for s, x in scores.items()}


def scoring_bias(question, responses):
    """Return descriptive paired differences (source_a minus source_b)."""
    responses, records_valid, names = _prepare(question, responses, "valid_only")
    total = len(responses) // len(names)
    rows = []
    for name in names:
        records = [r for r in records_valid if r.respondent == name]
        labels = np.asarray([r.disease for r in records], dtype=str)
        for dim, scores in _columns(records):
            for a, b in _COMPARISONS:
                x, y = scores[a], scores[b]
                diff = x - y
                ci = _interval(labels, lambda subset: diff[np.isin(labels, subset)].mean() if subset else None)
                rows.append(dict(question=question, analysis_set="valid_only", respondent=name,
                                 n_total=total, n_valid=len(records), valid_answer_rate=len(records) / total,
                                 dimension=dim, source_a=a, source_b=b, mean_diff=ci.pop("estimate"),
                                 mean_a=x.mean() if len(x) else "NE", mean_b=y.mean() if len(y) else "NE",
                                 mae=np.abs(diff).mean() if len(diff) else "NE", **ci))
    return rows


def _prepare(question, responses, analysis_set):
    records = list(responses)
    if question not in ("Q4", "Q5") or not records:
        raise ValueError("Expected one nonempty Q4 or Q5 panel")
    if analysis_set not in ("valid_only", "common_valid", "unfiltered"):
        raise ValueError("Unknown analysis_set")
    seen, excluded, images = set(), set(), {}
    names = sorted({r.respondent for r in records})
    for r in records:
        if r.status not in ("valid", "provider_rejection", "technical_failure", "text_refusal"):
            raise ValueError(f"Unresolved or unknown status: {r.status}")
        key = r.image, r.respondent
        if key in seen or images.setdefault(r.image, r.disease) != r.disease:
            raise ValueError("Duplicate response or conflicting disease")
        seen.add(key)
        if r.status != "valid":
            excluded.add(r.image)
            if not r.scores and analysis_set != "unfiltered":
                continue
        if set(r.scores) != {*_EXPERTS, *_JUDGES} or any(
            len(v) != 5 or any(type(x) is not int or not 1 <= x <= 5 for x in v)
            for v in r.scores.values()
        ):
            raise ValueError("Expected five complete rater vectors of five integers in 1..5")
    if len(seen) != len(names) * len(images):
        raise ValueError("Missing respondent-image pair")
    included = [r for r in records if analysis_set == "unfiltered" or
                (r.status == "valid" and (analysis_set != "common_valid" or r.image not in excluded))]
    return records, included, names

def icc_a1_matrix(M):
    matrix = np.asarray(M, dtype=float)
    n, k = matrix.shape
    if n < 2 or k < 2:
        return None
    target = matrix.mean(axis=1, keepdims=True)
    rater = matrix.mean(axis=0)
    grand = matrix.mean()
    ms_target = k * np.sum((target - grand)**2) / (n - 1)
    ms_rater = n * np.sum((rater - grand)**2) / (k - 1)
    ms_error = np.sum((matrix - target - rater + grand)**2) / ((n - 1) * (k - 1))
    denom = ms_target + (k - 1) * ms_error + k * (ms_rater - ms_error) / n
    return None if abs(denom) <= 1e-12 else (ms_target - ms_error) / denom


def icc_a1(x, y):
    return icc_a1_matrix(np.column_stack((x, y)))


def lins_ccc(x, y):
    if len(x) < 2:
        return None
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    mx, my = x.mean(), y.mean()
    denom = x.var() + y.var() + (mx - my)**2
    return None if denom <= 1e-12 else 2 * np.mean((x - mx) * (y - my)) / denom


def score_counts(a, b):
    cells = (np.asarray(a, dtype=int) - 1) * 5 + np.asarray(b, dtype=int) - 1
    return np.bincount(cells, minlength=25).reshape(5, 5)


def weighted_kappa(a, b, quadratic=False):
    n = len(a)
    if n == 0:
        return None
    counts = score_counts(a, b)
    weights = np.abs(np.subtract.outer(np.arange(5), np.arange(5))) / 4
    if quadratic:
        weights = weights ** 2
    expected = np.sum(weights * np.outer(counts.sum(axis=1), counts.sum(axis=0))) / n**2
    return None if expected <= 1e-12 else 1 - np.sum(weights * counts) / (n * expected)


def krippendorff_alpha_ordinal(matrix):
    ratings = np.asarray(matrix, dtype=int)
    n, k = ratings.shape
    if n < 2 or k < 2:
        return None
    counts = np.bincount(ratings.ravel() - 1, minlength=5)
    # 两档的中秩之差等于区间内频数之和，端点各计一半。
    midranks = counts.cumsum() - counts / 2
    distances = np.subtract.outer(midranks, midranks) ** 2
    expected = np.sum(np.outer(counts, counts) * distances) / (ratings.size * (ratings.size - 1))
    if expected <= 1e-12:
        return None
    left, right = np.triu_indices(k, 1)
    observed = distances[ratings[:, left] - 1, ratings[:, right] - 1].sum() / (n * len(left))
    return 1 - observed / expected
METRICS = ("mae_judge", "mae_leftout", "delta_mae", "icc_a1_judge", "icc_a1_leftout", "delta_icc_a1")
FOLDS = tuple(f"exclude_{expert}" for expert in _EXPERTS)


def fold_estimates(scores):
    if len(scores) == 0:
        return {fold: (None,) * len(METRICS) for fold in (*FOLDS, "loo_mean")}
    judge, *experts = scores.T
    estimates = {}
    for i, fold in enumerate(FOLDS):
        leftout = experts[i]
        reference = np.mean(experts[:i] + experts[i+1:], axis=0)
        mae_judge = np.abs(judge - reference).mean()
        mae_leftout = np.abs(leftout - reference).mean()
        icc_judge = icc_a1(judge, reference)
        icc_leftout = icc_a1(leftout, reference)
        delta_icc = None if None in (icc_judge, icc_leftout) else icc_judge - icc_leftout
        estimates[fold] = (mae_judge, mae_leftout, mae_judge - mae_leftout, icc_judge, icc_leftout, delta_icc)
    estimates["loo_mean"] = tuple(None if None in values else np.mean(values)
                                  for values in zip(*estimates.values()))
    return estimates


def _metrics(scores, composite):
    bounded = "bounded_minus1_1"
    for a, b in combinations((*_EXPERTS, *_JUDGES), 2):
        if b in _JUDGES:
            a, b = b, a
        x, y = scores[a], scores[b]
        key = ("1-vs-1", a, b, "NA")
        if composite:
            yield (*key, "icc_a1", bounded), icc_a1(x, y)
        else:
            yield (*key, "weighted_kappa_linear", bounded), weighted_kappa(x, y)
            yield (*key, "weighted_kappa_quadratic", bounded), weighted_kappa(x, y, True)
            yield (*key, "exact_agreement", "proportion_0_1"), np.mean(x == y) if len(x) else None
            yield (*key, "within_1_agreement", "proportion_0_1"), np.mean(abs(x-y) <= 1) if len(x) else None
    experts = [scores[e] for e in _EXPERTS]
    if not composite:
        yield ("three_experts", ",".join(_EXPERTS), "NA", "NA", "krippendorff_alpha_ordinal",
               bounded), krippendorff_alpha_ordinal(np.column_stack(experts))
    for a in _JUDGES:
        x, y = scores[a], scores["expert_mean"]
        key = ("1-vs-3", a, "expert_mean", "NA")
        yield (*key, "icc_a1", bounded), icc_a1(x, y)
        yield (*key, "lins_ccc", bounded), lins_ccc(x, y)
        yield (*key, "mean_diff", "raw"), np.mean(x-y) if len(x) else None
        yield (*key, "mae", "raw"), np.mean(abs(x-y)) if len(x) else None
        for fold, values in fold_estimates(np.column_stack([x, *experts])).items():
            for metric, value in zip(METRICS, values):
                scale = bounded if metric.startswith("icc_a1_") else "raw"
                yield ("LOO-2", a, "leftout_vs_two_experts", fold, metric, scale), value


def agreement(question, responses, analysis_set="valid_only"):
    """Return one row per comparison, dimension, fold and metric."""
    _, records, _ = _prepare(question, responses, analysis_set)
    labels = np.asarray([r.disease for r in records], dtype=str)
    diseases = tuple(np.unique(labels))
    rows = []
    for dim, scores in _columns(records):
        estimates = {diseases: dict(_metrics(scores, dim == "composite"))}
        for i, disease in enumerate(diseases):
            subset = diseases[:i] + diseases[i+1:]
            columns = {s: x[labels != disease] for s, x in scores.items()}
            estimates[subset] = dict(_metrics(columns, dim == "composite"))
        for key in estimates[diseases]:
            comparison, a, b, fold, metric, scale = key
            ci = _interval(labels, lambda subset: estimates[subset][key], scale)
            rows.append(dict(question=question, analysis_set=analysis_set, dimension=dim,
                             comparison=comparison, source_a=a, source_b=b, fold=fold, metric=metric, **ci))
    return rows

def _orders(sums, counts, pairs):
    # 逐对交叉相乘，差值符号同时用于平均名次和有并列的 Kendall 系数。
    signs = np.empty((len(counts), len(pairs)), dtype=np.int8, order="F")
    ranks = np.ones(counts.shape)
    for p, (i, j) in enumerate(pairs):
        sign = np.sign(sums[:, i] * counts[:, j] - sums[:, j] * counts[:, i])
        signs[:, p] = sign
        ranks[:, i] += (counts[:, j] > 0) * (1 - sign) * 0.5
        ranks[:, j] += (counts[:, i] > 0) * (1 + sign) * 0.5
    return signs, ranks


def _correlations(order_a, order_b):
    signs_a, ranks_a = order_a
    signs_b, ranks_b = order_b
    a = ranks_a - ranks_a.mean(axis=1, keepdims=True)
    b = ranks_b - ranks_b.mean(axis=1, keepdims=True)
    # 平均名次的 Pearson 相关即 Spearman；符号向量余弦即 Kendall τ-b。
    with np.errstate(invalid="ignore"):
        rho = (a*b).sum(axis=1) / np.sqrt((a*a).sum(axis=1) * (b*b).sum(axis=1))
        tau = (signs_a*signs_b).sum(axis=1) / np.sqrt(
            np.count_nonzero(signs_a, axis=1) * np.count_nonzero(signs_b, axis=1))
    return (("spearman_rho", rho), ("kendall_tau_b", tau))


def _board_rows(disease_order, names, records, totals, valid, draws):
    actors = {name: i for i, name in enumerate(names)}
    diseases = {d: i for i, d in enumerate(disease_order)}
    counts = np.zeros((len(diseases), len(names)), dtype=np.int64)
    sources = ("expert_mean", *_JUDGES)
    sums = {s: np.zeros_like(counts) for s in sources}
    for rec in records:
        key = diseases[rec.disease], actors[rec.respondent]
        counts[key] += 1
        sums["expert_mean"][key] += sum(sum(rec.scores[e]) for e in _EXPERTS)
        for judge in _JUDGES:
            sums[judge][key] += sum(rec.scores[judge])
    observed_diseases = np.count_nonzero(counts, axis=0)
    board_diseases = np.count_nonzero(counts.any(axis=1))
    counts = draws @ counts
    complete = counts.all(axis=1)
    pairs = list(combinations(range(len(names)), 2))
    orders = {}
    adjacent = {}
    for source in sources:
        scale = 15 if source == "expert_mean" else 5
        scores = draws @ sums[source]
        signs, ranks = _orders(scores, counts, pairs)
        orders[source] = signs, ranks
        for i, name in enumerate(names):
            n = counts[0, i]
            yield dict(row_type="rank", source_a=source, respondent=name,
                       n_total=totals[name], n_valid=valid[name], n_included=n,
                       valid_answer_rate=valid[name] / totals[name],
                       n_diseases=observed_diseases[i], mean_score=scores[0, i] / (scale*n) if n else "NE",
                       rank=ranks[0, i] if n else "NE", status="ok" if n else "ne")
        levels = sorted(set(ranks[0, counts[0] > 0]))
        neighbors = set(zip(levels, levels[1:]))
        adjacent[source] = []
        for p, (i, j) in enumerate(pairs):
            direction = signs[0, p]
            if direction < 0:
                i, j = j, i
            if not counts[0, i] or not counts[0, j] or (ranks[0, i], ranks[0, j]) not in neighbors:
                continue
            ni, nj = counts[0, i], counts[0, j]
            diff = (scores[0, i]*nj - scores[0, j]*ni) / (scale*ni*nj)
            adjacent[source].append((p, direction, dict(respondent=names[i], other_respondent=names[j],
                                                       score_diff=diff)))

    comparisons = [("expert_mean", j) for j in _JUDGES]
    comparisons.extend((k, j) for j, k in combinations(_JUDGES, 2))
    for a, b in comparisons:
        for metric, values in _correlations(orders[a], orders[b]):
            sample = values[1:][complete[1:] & np.isfinite(values[1:])]
            point_ok = complete[0] and np.isfinite(values[0])
            lo, median, hi = np.quantile(sample, [.025, .5, .975], method="linear") if len(sample) else ("NE",)*3
            yield dict(row_type="rank_corr", source_a=a, source_b=b, metric=metric, n_diseases=board_diseases,
                       estimate=values[0] if point_ok else "NE", boot_median=median, ci_lower=lo, ci_upper=hi,
                       n_valid_boot=len(sample), status=("ok" if len(sample) else "ci_ne") if point_ok else "ne")

    valid_folds = np.count_nonzero(complete[1:])
    for a, b in [*((s, None) for s in sources), *comparisons]:
        for p, direction, pair in adjacent[a]:
            first = orders[a][0][1:, p]
            second = direction if b is None else orders[b][0][1:, p]
            agreement = (first * second)[complete[1:]]
            yield dict(row_type="adjacent_pair", pair_scope="within_source" if b is None else "cross_source",
                       source_a=a, source_b=b or "NA", **pair, n_diseases=board_diseases,
                       reversal_rate=np.count_nonzero(agreement < 0) / valid_folds if valid_folds else "NE",
                       tie_count=np.count_nonzero(agreement == 0), n_valid_boot=valid_folds,
                       status="ok" if valid_folds else "ne")


def ranking_stability(question, responses, analysis_set="valid_only"):
    """Compare composite-score rankings on one caller-selected board."""
    panel, records, names = _prepare(question, responses, analysis_set)
    disease_order = sorted({r.disease for r in panel})
    g = len(disease_order)
    indices = np.random.default_rng(20261209).integers(0, g, size=(20000, g))
    # 第 0 行对应原样本，其后每行记录该折中每个病种出现的次数。
    draws = np.ones((1 + len(indices), g), dtype=np.int64)
    for i in range(g):
        draws[1:, i] = np.count_nonzero(indices == i, axis=1)
    totals = Counter(r.respondent for r in panel)
    valid = Counter(r.respondent for r in panel if r.status == "valid")
    return [dict(question=question, analysis_set=analysis_set, **row)
            for row in _board_rows(disease_order, names, records, totals, valid, draws)]

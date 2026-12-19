# Q4 and Q5 agreement, scoring bias and ranking stability

Run `python -m examples.agreement` from the repository root with Python 3.12,
NumPy and SciPy. The [synthetic example](../examples/agreement.py) uses existing
scores only. No model, image file, answer text or identity lookup is needed.

## Prepare one question and image set per call

Import `Response`, `agreement`, `scoring_bias` and `ranking_stability` from
`gibench_eval.agreement`. Supply the question as `"Q4"` or `"Q5"` and a list
of `Response(disease, image, respondent, status, scores)`. Use anonymous string
IDs, globally unique image IDs and one disease per image. Include one row per
image and respondent, even for refusals. Keep Q4 and Q5 panels separate.

Each scores mapping pairs all five raters on the same answer. Use keys
`expert1`, `expert2`, `expert3`, `primary`, `second`. Each value is a list of
five integers from 1 through 5 in rubric order (language, visual evidence,
factual accuracy, actionability, safety). The composite is their arithmetic
mean. The expert reference averages three experts with equal weights.

Use `valid`, `provider_rejection`, `technical_failure` or `text_refusal`.
Resolve `pending` and `missing` before analysis. These states, unknown states,
duplicate or missing cells, conflicting disease labels and incomplete ratings
raise `ValueError`. An excluded invalid answer may carry an empty mapping.

## Select the comparison

All functions return lists of dictionaries. For example, call
`agreement("Q4", panel)` or
`ranking_stability("Q5", panel, analysis_set="common_valid")`.

| analysis_set | Included answers |
| --- | --- |
| valid_only (default) | Each respondent's valid answers |
| common_valid | Images with valid answers from every supplied respondent |
| unfiltered | All answers using their original ratings, including rated refusals |

For the paper's common set supply the study models alone. For separate
valid-only boards include readers or remove same-family models before calling.
Keep disease IDs stable across boards. Unfiltered analysis requires complete
ratings and never assigns zero. The zero-score sensitivity analysis of task
quality is separate from rater agreement.

### Agreement

`agreement(question, panel, analysis_set="valid_only")` reports `n_pairs`
(answer count), `n_diseases`, `estimate` and a 95% interval for each metric.
Dimensions remain separate.

* 1-vs-1 compares every rater pair with absolute-agreement single-measure
  ICC(A,1) on composites, and linear and quadratic weighted Cohen's κ, exact
  and within-one agreement on individual dimensions. Three experts also
  receive ordinal Krippendorff's α per dimension.
* 1-vs-3 compares each judge with the expert mean using ICC(A,1), Lin's CCC,
  mean difference and mean absolute error (MAE).
* LOO-2 compares each judge and each held-out expert with the other two
  experts' mean. Each fold reports MAE, ICC(A,1) and judge minus held-out
  expert differences. The three-fold mean is recomputed within each deletion.

### Descriptive bias

`scoring_bias(question, panel)` uses valid answers only. Each respondent's
`mean_diff` averages paired **source_a minus source_b** scores, separately for
each judge versus the expert mean and second versus primary. Report MAE,
paired count, valid-answer rate and nominal unadjusted intervals alongside
differences. These comparisons do not establish a cause.

Both analyses delete one observed disease at a time. For G diseases the
Jackknife standard error is the square root of (G−1)/G times the sum of
squared deviations of deletion estimates from their mean, with the entire
product under the square root. Use a Student t critical value with G−1 degrees
of freedom. Coefficients use atanh and proportions use logit when the full
estimate and every deletion lie strictly inside the bounds. Otherwise use the
raw scale, as for differences. The raw fallback caps coefficients at 1 and
clips proportions to [0, 1]. See `ci_scale`, `ci_lower` and `ci_upper`.
Undefined folds, fewer than two diseases or zero fold variation leave the
interval unavailable.

### Ranking stability

`ranking_stability(question, panel, analysis_set="valid_only")` returns three row types.

* `rank` orders unrounded composite means from highest to lowest with average
  ranks for ties and no individual rank intervals. Compare `n_valid` (before
  scope filtering) with `n_included` (scores used in this mean).
* `rank_corr` reports Spearman ρ and Kendall τ-b for the expert mean versus
  each judge and second versus primary. Each replicate draws G diseases with
  replacement from the sorted full panel disease list, retaining all included
  images once per occurrence. NumPy default_rng uses seed 20261209 for 20,000
  replicates. Only complete boards with defined correlations contribute to
  `n_valid_boot`, `boot_median` and the linear 2.5th and 97.5th percentiles.
* `adjacent_pair` considers every pair spanning neighboring distinct rank
  levels of source A. Within-source reversals compare each draw with the
  original order. Cross-source reversals compare A and B on the same draw.
  Every complete draw enters the denominator, including ties in either order
  (`tie_count`). Only strict reversals enter the numerator.

`NE` marks unavailable values. Status `ne` indicates an unavailable estimate,
`ci_ne` an unavailable interval and `ok` a computed result. `NA` marks
inapplicable fields.

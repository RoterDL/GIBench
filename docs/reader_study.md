# Offline model–reader comparisons

Run `python -m examples.reader_study` from the repository root with Python 3.12,
NumPy and SciPy installed. The [synthetic example](../examples/reader_study.py)
uses existing scores and requires no images, model registration or network access.

## One task

Import `compare_readers(question, diseases, model, readers)` from
`gibench_eval.reader_study`. Supply a map from image ID to disease ID,
a map from image ID to model score and a map from three reader IDs to their
own image score maps. Use sortable IDs of a consistent type for images and
for diseases. Select the image set before calling the function.

| Question | Per-image input |
| --- | --- |
| Q1, Q3 | Correctness, 0 or 1 on every image |
| Q2 | IoU on every image, including 0 for no parseable box. Use the first parseable model box and original pixel coordinates for readers. |
| Q4, Q5 | Valid five-dimension composite in [1, 5]. Omit invalid answers or supply `None`. Use the primary GPT-5 ratings for the paper comparison. |

The returned dictionary separates two summaries.

- `n_model` and `reader_counts` count available scores before matching.
  `model_image_mean` averages the model's valid images. `group_image_mean`
  averages the three individual image means with equal reader weights.
  These are the descriptive means for the main table and leaderboard.
- `paired_images` lists the common image IDs by disease for this model and
  these three readers only. `n_images_paired`, `n_diseases` and `n_readers`
  give the denominators. `model_mean` and `group_mean_matched` weight each
  represented disease equally. `delta` is the mean within-disease paired
  difference (model minus group). In the example, the model image mean is
  13/3 and the matched mean is (5 + 3)/2 = 4. Disease differences of 2 and 0
  give a difference of 1, a standard error of 1 and a two-sided P of 0.5.

The fixed-reader t analysis reports `se_fixed`, `df_fixed` (disease count
minus one), `ci_fixed_lower`, `ci_fixed_upper` and `p_raw`. Both intervals
are 95% intervals without clipping. `status` is `ok`, `insufficient_diseases`
(fewer than two), `zero_diff` (P = 1) or `zero_variance` (constant nonzero
difference). Unavailable results are `"NE"`, including fixed intervals in
all three degenerate cases.

The same disease-by-reader differences give `loro_min` and `loro_max`,
the range after leaving each reader out in turn while keeping the paired
images fixed. The random-reader ORH sensitivity analysis reports
`ci_orh_lower`, `ci_orh_upper` and `df_orh`. It floors variance at the
fixed-reader variance and caps degrees of freedom at the disease count
minus one. With fewer than two diseases or negligible total standard error
(≤ 1e-12), the ORH interval and degrees of freedom are unavailable.

## One family of 120 primary comparisons

Use the same 60 images (three per disease) for all respondents in the paper
design. The caller selects the 12 study models and two groups of three
distinct readers. Supply `scores[question][respondent][image_id]` using the
scale above. Keep an empty map for an entirely invalid Q4 or Q5 respondent.
The following synthetic inputs make every paired difference zero.

```python
from gibench_eval.reader_study import paper_comparisons

diseases = {i: i // 3 for i in range(60)}
models = [f"M{i}" for i in range(12)]
groups = {"Junior": ["J1", "J2", "J3"], "Trainee": ["T1", "T2", "T3"]}
people = models + groups["Junior"] + groups["Trainee"]
scores = {q: {p: dict.fromkeys(diseases, 1) for p in people}
          for q in ("Q1", "Q2", "Q3", "Q4", "Q5")}
rows = paper_comparisons(diseases, scores, models, groups)
assert len(rows) == 120 and all(row["p_holm"] == 1 for row in rows)
```

Each row adds `model`, `seniority_group`, `metric`, `p_holm` and `sig_holm`
to the single-task output. Only selected models and the five primary tasks
enter the family. Keep auxiliary metrics, individual dimensions and
sensitivity analyses separate. For precomputed two-sided P values,
`holm(p_values)` returns pairs of adjusted P and significance in input order.
Include every planned comparison. Each `"NE"` retains its place in the
family size and returns `("NE", "NE")`. Significance requires an unrounded
adjusted P strictly below 0.05. Check `sig_holm is True` explicitly.

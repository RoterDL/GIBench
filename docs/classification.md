# Q1 anatomical localization and Q3 diagnosis

Run `python -m examples.classification` from the repository root with Python 3.12.
The [synthetic example](../examples/classification.py) uses only the standard library.
No model identifier or other task is required.

```python
from gibench_eval.classification import score_q3, summarize_classification

rows = {
    "01": score_q3("A", site="B", diagnosis="A"),
    "02": score_q3("G", site="B", diagnosis="A"),
}
scores = summarize_classification(rows)
assert scores["accuracy"] == 0.5
assert scores["macro_f1"] == 2 / 3
```

## Reference letters and responses

Use the [Chinese system and question prompts](../prompts/classification.json).
The module exports `SITES` and `DIAGNOSES[site]` mapping letters to the original labels.

| Reference site | Q1 label | Q3 disease letters | Q3 no lesion |
| --- | --- | --- | --- |
| A | 食管 | A–G | H |
| B | 胃 | A–F | G |
| D | 结直肠 | A–G | H |

Call `score_q1(text, site=...)` or `score_q3(text, site=..., diagnosis=...)`
with reference letters. Always select the Q3 prompt and scoring options by
reference site, even when Q1 was wrong or skipped. Q1 C (十二指肠) and Q3
no lesion are valid predictions with no reference cases.

Both functions default to `status="valid"`, which requests parsing of the raw text.
The parser accepts an uppercase letter, a letter with its matching label,
a standalone final letter or a marked final conclusion such as `答案：A`.
Cautious language alone never triggers refusal review. An empty or whitespace-only
response (including escaped newlines, tabs and carriage returns) counts as
`technical_failure`. Pass `None` with an explicit status for absent text.

| Input | Output outcome | Scoring |
| --- | --- | --- |
| Single recognized choice | `valid_answer` | Compare with reference |
| Multiple choices or unparseable content | `format_violation` | Incorrect |
| `provider_rejection`, `technical_failure`, adjudicated `text_refusal` | `no_valid_answer` | Incorrect |
| `pending`, `missing` | `None` | Unresolved |

Each result includes `status`, `outcome`, `reference`, `prediction` and `correct`.
Classes use letters for Q1 and site-qualified letters for Q3 (e.g. `B:A`).
An unavailable prediction is `None`. Only unresolved answers have `correct=None`.

## Aggregation and confidence intervals

Supply one nonempty mapping per model and question. Use each expected image's
unique stable string key once. Include missing records explicitly with
`status="missing"`. Omitted keys cannot be detected without a roster.
Unresolved rows yield `complete=False`, separate `missing` and `pending` key lists
and null scores. Otherwise the output includes outcome counts, a sparse confusion
matrix (reference rows, prediction or failure columns, absent cells mean zero),
and support, TP, FP, FN and F1 for observed classes. Accuracy uses all rows.
For both Q1 and Q3, a predicted class with no reference cases retains its
false positives and confusion counts. Its F1 is `"NA"` and it contributes
to neither Macro-F1 nor its confidence interval.
Macro-F1 averages only classes with positive support (3 for Q1 and 20 for Q3
on the full set). The example script gives Q3 accuracy 1/3 and Macro-F1 1/3.

Without disease labels, `macro_f1_ci` is `None`. With NumPy installed, call
`summarize_classification(rows, diseases={"01": "08", "02": "08"})` for the
two rows above. For paper replication, supply all 1,000 images and preserve the
original disease and image sort keys. Both tasks sort by disease then image
and resample images with replacement within each of 20 diseases, preserving
stratum sizes (5,000 replicates, seed 20261212). Smaller inputs use the supplied
strata. The 95% interval uses linear 2.5th and 97.5th percentiles, with
`("NE", "NE")` for coincident endpoints. Accuracy is a point estimate only.

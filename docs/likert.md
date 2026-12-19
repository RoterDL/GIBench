# Q4 findings and Q5 management recommendations

Run `python -m examples.likert` from the repository root with Python 3.12.
The [synthetic example](../examples/likert.py) needs only the standard library.
Supply existing ratings for one question and one model at a time.

```python
from gibench_eval.likert import summarize_likert

rows = {
    "a": {"status": "valid", "scores": [1, 2, 3, 4, 5]},
    "b": {"status": "provider_rejection"},
}
q4 = summarize_likert("Q4", rows)
assert q4["valid_answer_rate"] == 0.5
assert q4["composite_mean"] == 3
assert q4["sum_mean"] == 15
assert q4["zero_imputed"]["composite_mean"] == 1.5
```

Use `"Q5"` and the corresponding ratings for Q5. Provide a nonempty dictionary
with one key per expected image ID. Check IDs before building the dictionary
because overwritten duplicates and omitted IDs cannot be inferred. Mark absent
records explicitly as `missing`. The caller adjudicates each status.

| Status | Meaning |
| --- | --- |
| `valid` | Substantive answer, including an answer with a clinical caution |
| `provider_rejection` | Provider blocked the request |
| `technical_failure` | Technical failure prevented an answer |
| `text_refusal` | Adjudicated refusal in the response text |
| `pending` | Awaiting adjudication |
| `missing` | Expected record unavailable |

There is no format violation category. A valid answer requires a list or tuple of
five integers from 1 through 5 in [rubric order](../prompts/likert_rubric.md).
Invalid ratings on a valid answer, absent status and unknown status raise
`ValueError` with the image ID. Scores attached to other statuses are ignored.

## Results

- `n_total` counts all supplied images. `n_valid` counts valid answers.
  `status_counts` lists observed counts. `unresolved` maps pending and missing
  IDs to their statuses. While any remain, `valid_answer_rate` and
  `zero_imputed` are `None` and summaries of known valid answers are provisional.
  Otherwise the rate is `n_valid / n_total`.
- Each valid answer contributes its five-score arithmetic mean.
  `composite_mean` and `composite_sd` are the mean and sample standard deviation
  across answers, pooling images across diseases. `dimension_means` gives five
  means in order. `sum_mean` averages raw five-score sums (5–25).
  Undefined values are `None` (NA), including SD with fewer than two answers
  and all conditional quality measures with no valid answers.
- `zero_imputed` repeats the quality measures with five zeros per confirmed
  non-answer for sensitivity analysis only. Zero is outside the rating scale.
- `common_valid("Q4", {"A": rows_a, "B": rows_b})` from the same module takes
  two or more explicitly selected models. Supply the same question and identical
  image IDs for each. Unresolved cases and mismatched IDs raise `ValueError`.
  The result reports `n_common` out of `n_total` and quality measures under
  `models` for the intersection only. An empty intersection gives NA quality.
  No study model list is assumed.

## Study prompts and scoring conditions

The [model prompts](../prompts/likert_model.json) preserve the original wording,
including punctuation. The Chinese primary run used the system prompt and
prepended the context to the chosen question with the image. The English
control entry documents the archived runner's context condition.

The [judge templates](../prompts/likert_judge.json) use literal named placeholders.
Insert the shared Chinese `rubric` in each system message. Keep the JSON example
braces literal. For blinded requests, use the corresponding `questions` pair
as `kind` and `text`. All judges compared answers with expert reference text
without seeing the original image. Evidence grounding therefore depends on
what the reference covers.

| Batch | Judge | Template and conditions |
| --- | --- | --- |
| Original 947 images | `gpt-5` | Non-blinded `original`, with model name and image ID, no explicit minimum for refusals |
| Revision supplement, 53 images | `gpt-5` | Blinded `blinded`, nonempty answers only, temperature 0 and default reasoning effort |
| Second judge, 60 reader-study images | `deepseek-v4-pro` | Same blinded text protocol, high reasoning effort, independent agreement analysis |

The original template was recovered from archived reader-study judge requests.
Both blinded batches removed explicit identity and image ID, retained answer
wording, and requested a score and reason per dimension with 1 for refusals.
Refusal ratings stay outside conditional quality. The full primary analysis
combines two protocols, so differences between batches can reflect both case
mix and scoring conditions. Keep second-judge ratings separate.

# Q2 · Lesion localization

Run `python -m examples.localization` from the repository root with Python 3.12.
The [synthetic example](../examples/localization.py) needs only the standard library.
The first prediction covers the left half of a 200 × 100 image exactly. The second
answer reports no lesion. Expect a pixel box of `(0.0, 0.0, 100.0, 100.0)`,
overall mIoU of 0.5, conditional mIoU of 1, both recalls and box rate of 0.5,
and a change of −0.5 in overall mIoU when extra boxes invalidate the score.

## Score one image

```python
from gibench_eval.localization import score_q2, score_reader

truth = (0, 0, 100, 100)
row = score_q2("[0,0,.5,1]", truth, 200, 100)
reader = score_reader((100, 0, 0, 100), truth)
assert row["iou"] == reader["iou"] == 1
```

Use one reference rectangle per image in original pixels, ordered as
`(x1, y1, x2, y2)`, followed by original width and height for model answers.
The [Chinese study prompt](../prompts/q2.txt) did not specify units.
The primary rule (`first_box_v1`) takes the first complete comma-separated
sequence of four decimal numbers in text order. Labels, brackets and cautionary
language are allowed. Scientific notation and five-number lists do not qualify.
Neither the reference nor the model name affects selection.

If all four values lie in [0, 1], multiply x by width and y by height.
Otherwise read the entire box as pixels. After conversion, if either axis
is reversed, add the last two values to the first two as width and height.
Keep fractions and out-of-bounds coordinates. Reader drags use original pixels
with each axis sorted independently. Both functions return `raw_box`,
`pixel_box`, `box_count` and intersection over union (`iou`, without a +1
pixel adjustment). Model rows also report caller `status` and parsed `outcome`.

| Caller status | Interpretation |
| --- | --- |
| `valid` (default) | Parse the raw text. A box gives `parsable_box`. A standalone 无, optionally fenced or followed by a period, gives `explicit_no_lesion`. Blank text gives `no_valid_answer`. Other text gives `format_violation`. |
| `provider_rejection`, `technical_failure`, `text_refusal` | Override text with `no_valid_answer`. Mark refusals only after adjudication. No keywords trigger this override. |
| `pending`, `missing` | Preserve the status. Outcome, score and box count are unavailable (`None`). |

Blank text and text containing only whitespace and literal `\n`, `\r` or `\t` escapes default to `technical_failure`.

## Evaluate an image set

Call `evaluate_q2(images, answers)` with a mapping from image ID to
`(truth, width, height)` and a second mapping from ID to a record such as
`{"text": "无"}` or `{"status": "technical_failure"}`. Supply text for
`valid` records. Use the full intended image roster, including unanswered
images. An absent ID counts as missing. Extra answer IDs and empty rosters
raise `ValueError`.

The report contains per-ID `rows`, `missing` and `pending` ID lists, and
`complete`. Any unresolved item makes `metrics` and `denominators` unavailable
(`None`). Otherwise both mappings use the same keys. All evaluated answers
without a box score zero, including valid no-lesion answers.

| Metric | Definition |
| --- | --- |
| `miou` | Sum of IoUs divided by all images |
| `conditional_miou` | Mean over all parsable boxes, including zero overlaps. Returns `None` for a zero denominator. |
| `parsable_box_rate` | Fraction of images with a parsable box |
| `recall_50`, `recall_75` | Fractions of all images with IoU ≥ 0.5 and ≥ 0.75, respectively |

## Sensitivity analysis

Call `sensitivity_q2(images, {"my-model": answers})` with one or more models
on the same roster. Index the result by scenario and model name.
Each entry gives the applied profile, completeness information, denominators,
metrics, and `delta` (scenario minus primary for each metric). Unavailable
metrics have no numeric change. For two or more complete models with no
incomplete peers, `rank` orders unrounded overall mIoU from highest to lowest,
averaging ties. Negative `delta_rank` means improvement. Otherwise both are
`None`.

* `first_box_v1` keeps the first box even when others follow.
* `uniform_norm_1000` preserves unit boxes and reads boxes with any value
  above 1,000 as pixels. Otherwise multiply x by width and y by height,
  then divide by 1,000.
* `short_side_768` treats `gpt-4o` coordinates as pixels on an image shrunk
  proportionally to cap the long side at 2,048 and then the short side at
  768, without enlargement.
* `fixed_frame_896` treats `medgemma-27b-it` coordinates as pixels on an
  896 × 896 frame.
* `multi_box_zero` assigns zero IoU to multiple-box answers while retaining
  them in the conditional denominator.

Both resize scenarios are hypotheses. They map the designated model's first
box back to original pixels before checking reversed axes. Other models
retain their primary scores.

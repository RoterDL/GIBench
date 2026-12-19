# GI-Bench · paper-v1

[中文](PAPER_CN.md) · [Eight result files and data dictionary](results/paper-v1/README.md)

To request access to the complete GI-Bench dataset, please contact the corresponding authors of the paper.

MIT covers code only. It grants no rights to clinical images, annotations or results.
This snapshot fixes the original 12 models, six anonymous readers and two group
means. It excludes later leaderboard entries. See `prompts/` for model questions,
judge templates and the five-dimension rubric.

## Offline evaluation

Use a clean CPython 3.12 environment (study version 3.12.3). From the unpacked
directory install the pinned dependencies, then disconnect. The tests and examples
use synthetic data and require no credentials. The internal study package is
unnecessary. The archive inventory is in `paper-v1.sha256` (excluding itself).

```sh
python -m pip install '.[test]'
python -m pytest -q
for example in examples/*.py; do python "$example"; done
```

Evaluate any one task for any model. For example, score a single anatomical answer.

```python
from gibench_eval.classification import score_q1
assert score_q1("B", site="B")["correct"]
```

Use [classification](docs/classification.md) for Q1/Q3 and bootstrap intervals,
[localization](docs/localization.md) for Q2 and coordinate sensitivity, and
[Likert scores](docs/likert.md) for Q4/Q5 with existing ratings.
See [reader comparisons](docs/reader_study.md) for pairing and Holm adjustment
and [agreement](docs/agreement.md) for bias and ranking stability.

Use `valid` for text to parse or a rated valid answer. A Q1–Q3 format violation
scores zero. A parsed box or explicit absence of a lesion is a valid Q2 response.
Use `provider_rejection`, `technical_failure` or adjudicated `text_refusal` for
no valid answer. Leave unresolved cases `pending` and absent records `missing`.
Neither has a final outcome. Do not encode missing Q4/Q5 ratings as zero.

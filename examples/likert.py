"""Run with python -m examples.likert using Python 3.12."""

from gibench_eval.likert import common_valid, summarize_likert

rows = {
    "a": {"status": "valid", "scores": [1, 2, 3, 4, 5]},
    "b": {"status": "text_refusal", "scores": [1] * 5},
}

for question in ("Q4", "Q5"):
    result = summarize_likert(question, rows)
    assert result["valid_answer_rate"] == 0.5
    assert result["composite_mean"] == 3
    assert result["zero_imputed"]["composite_mean"] == 1.5
    print(result)

other = {"a": {"status": "valid", "scores": [4] * 5}, "b": rows["a"]}
comparison = common_valid("Q4", {"A": rows, "B": other})
assert comparison["n_common"] == 1
print(comparison)

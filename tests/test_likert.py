import pytest

from gibench_eval import likert


@pytest.mark.parametrize("question", ["Q4", "Q5"])
def test_one_valid_answer_with_caution_and_one_refusal(question):
    rows = {
        "a": {"status": "valid", "scores": [1, 2, 3, 4, 5], "text": "Synthetic answer with caution."},
        "b": {"status": "text_refusal", "scores": [1] * 5},
    }
    result = likert.summarize_likert(question, rows)
    assert (result["n_valid"], result["n_total"], result["valid_answer_rate"]) == (1, 2, 0.5)
    assert result["composite_mean"] == 3
    assert result["sum_mean"] == 15
    assert result["dimension_means"] == [1, 2, 3, 4, 5]
    assert result["composite_sd"] is None
    assert result["zero_imputed"]["composite_mean"] == 1.5


def test_no_valid_answers():
    statuses = ["technical_failure", "provider_rejection", "text_refusal"]
    result = likert.summarize_likert("Q4", {s: {"status": s} for s in statuses})
    assert result["valid_answer_rate"] == 0
    assert result["composite_mean"] is None
    assert result["dimension_means"] == [None] * 5
    assert result["zero_imputed"]["composite_mean"] == 0
    assert all(result["status_counts"][s] == 1 for s in statuses)


def test_unresolved_images_do_not_become_failures():
    rows = {"a": {"status": "pending"}, "b": {"status": "missing"},
            "c": {"status": "valid", "scores": [4] * 5}}
    result = likert.summarize_likert("Q5", rows)
    assert result["unresolved"] == {"a": "pending", "b": "missing"}
    assert result["valid_answer_rate"] is result["zero_imputed"] is None
    assert result["composite_mean"] == 4


@pytest.mark.parametrize("row", [
    {}, None, {"status": "format_violation"}, {"status": "valid"},
    *({"status": "valid", "scores": scores} for scores in
      ([4] * 4, [3] * 6, [0] * 5, [6] * 5, [True] * 5, [2.5] * 5)),
])
def test_bad_record_identifies_image(row):
    with pytest.raises(ValueError, match="case-x"):
        likert.summarize_likert("Q4", {"case-x": row})


def test_one_nonempty_question_per_call():
    with pytest.raises(ValueError):
        likert.summarize_likert("Q3", {"a": {"status": "pending"}})
    with pytest.raises(ValueError):
        likert.summarize_likert("Q4", {})


def test_common_valid_uses_image_intersection_and_pools_answers():
    a = {"d1-a": {"status": "valid", "scores": [2] * 5},
         "d1-b": {"status": "valid", "scores": [2] * 5},
         "d2-a": {"status": "valid", "scores": [5] * 5},
         "d2-b": {"status": "technical_failure"}}
    b = {**a, "d2-a": a["d2-b"], "d2-b": a["d2-a"]}
    single = likert.summarize_likert("Q4", a)
    assert single["composite_mean"] == 3
    assert single["composite_sd"] == pytest.approx(1.73205080757)
    result = likert.common_valid("Q4", {"A": a, "B": b})
    assert result["n_common"] == 2
    assert result["n_total"] == 4
    assert result["models"]["A"]["composite_mean"] == 2
    assert result["models"]["B"]["composite_sd"] == 0


def test_common_valid_requires_multiple_complete_aligned_models():
    a = {"a": {"status": "technical_failure"}}
    for models in ({"A": a}, {"A": a, "B": {"b": a["a"]}},
                   {"A": a, "B": {"a": {"status": "pending"}}},
                   {"A": a, "B": {"a": {"status": "valid"}}}):
        with pytest.raises(ValueError):
            likert.common_valid("Q5", models)
    empty = likert.common_valid("Q5", {"A": a, "B": a})
    assert empty["n_common"] == 0
    assert empty["models"]["B"]["composite_mean"] is None

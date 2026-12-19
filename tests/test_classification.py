import pytest

from gibench_eval.classification import score_q1, score_q3, summarize_classification


def test_diagnosis_uses_reference_site_with_or_without_q1():
    text = "无法仅凭图像确诊。最终答案：**G**。"
    diagnosis = score_q3(text, site="D", diagnosis="G")
    assert diagnosis["prediction"] == "D:G"
    assert diagnosis["correct"] is True
    assert score_q1("B", site="D")["correct"] is False
    assert score_q3(text, site="D", diagnosis="G") == diagnosis
    assert score_q3("G", site="B", diagnosis="A")["prediction"] == "B:G"
    assert score_q3("D.黏膜下肿瘤", site="D", diagnosis="D")["correct"]


@pytest.mark.parametrize("text,status,outcome", [
    ("A 或 B", "valid", "format_violation"),
    ("无法判断", "valid", "format_violation"),
    ("Z", "valid", "format_violation"),
    ("A", "provider_rejection", "no_valid_answer"),
    ("A", "technical_failure", "no_valid_answer"),
    ("A", "text_refusal", "no_valid_answer"),
    ("A", "pending", None),
    (None, "missing", None),
])
def test_answer_outcomes(text, status, outcome):
    row = score_q1(text, site="A", status=status)
    assert row["status"] == status
    assert row["outcome"] == outcome
    assert row["prediction"] is None
    assert row["correct"] is (None if outcome is None else False)


def test_invalid_inputs_and_empty_response():
    assert score_q3(r"\n ", site="B", diagnosis="A")["status"] == "technical_failure"
    with pytest.raises(ValueError):
        score_q3("A", site="B", diagnosis="G")
    with pytest.raises(ValueError):
        score_q1("A", site="C")
    with pytest.raises(ValueError):
        score_q1("A", site="A", status="typo")


@pytest.mark.parametrize("prefix", ["", "A:"])
def test_prediction_without_reference_has_no_f1(prefix):
    rows = {i: score_q3(text, site="A", diagnosis="A") if prefix else score_q1(text, site="A")
            for i, text in enumerate(["C", "A"])}
    result = summarize_classification(rows)
    assert result["per_class"][prefix + "C"] == {
        "support": 0, "tp": 0, "fp": 1, "fn": 0, "f1": "NA"}
    assert result["confusion"][prefix + "A"][prefix + "C"] == 1
    assert result["macro_f1"] == 2 / 3


def test_unknown_model_counts_all_finalized_answers():
    rows = {str(i): score_q1(text, site="A") for i, text in enumerate(["A", "C", "A 或 B"])}
    for status in ("technical_failure", "provider_rejection", "text_refusal"):
        rows[status] = score_q1(None, site="B", status=status)
    result = summarize_classification(rows)
    assert result["complete"]
    assert result["accuracy"] == 1/6
    assert result["macro_f1"] == 0.25
    assert result["macro_f1_ci"] is None
    assert result["per_class"]["C"]["fp"] == 1
    assert result["per_class"]["C"]["support"] == 0
    assert result["counts"] == {"valid_answer": 2, "format_violation": 1, "no_valid_answer": 3}
    assert result["confusion"] == {"A": {"A": 1, "C": 1, "format_violation": 1},
                                   "B": {"no_valid_answer": 3}}


def test_unresolved_images_block_scores_and_tasks_cannot_mix():
    rows = {"x": score_q1("A", site="A"), "y": score_q1(None, site="A", status="missing"),
            "z": score_q1("A", site="A", status="pending")}
    result = summarize_classification(rows)
    assert not result["complete"]
    assert result["missing"] == ["y"]
    assert result["pending"] == ["z"]
    assert result["accuracy"] is result["macro_f1"] is result["macro_f1_ci"] is None
    with pytest.raises(ValueError):
        summarize_classification({"x": rows["x"], "y": score_q3("A", site="A", diagnosis="A")})
    with pytest.raises(ValueError):
        summarize_classification({})


@pytest.mark.parametrize("question,interval", [
    ("Q1", (0.30398671096345514, 0.6534017971758665)),
    ("Q3", (0.4038461538461539, 0.7157894736842105)),
])
def test_stratified_intervals_match_revision_on_synthetic_images(question, interval):
    rows, diseases = {}, {}
    for i in range(30):
        site = "A" if i < 20 else "B"
        diagnosis = "B" if 10 <= i < 20 else "A"
        answer = "A" if i % 3 else "B"
        diseases[str(i)] = str(i // 10)
        rows[str(i)] = (score_q1(answer, site=site) if question == "Q1"
                        else score_q3(answer, site=site, diagnosis=diagnosis))
    for batch in (rows, dict(reversed(rows.items()))):
        result = summarize_classification(batch, diseases=diseases)
        assert result["macro_f1_ci"] == pytest.approx(interval, abs=1e-14)
    with pytest.raises(ValueError):
        summarize_classification(rows, diseases={})
    perfect = {"x": score_q1("A", site="A")}
    assert summarize_classification(perfect, diseases={"x": "a"})["macro_f1_ci"] == ("NE", "NE")

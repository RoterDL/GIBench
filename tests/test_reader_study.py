import pytest

from gibench_eval import reader_study as study


def test_matched_diseases_and_individual_denominators():
    diseases = dict(a="A", b="A", c="B", d="B", e="C")
    model = dict(a=5, b=5, c=3, d=1, e=None)
    readers = {name: dict.fromkeys(diseases, 3) for name in "xyz"}
    readers["x"]["d"] = None
    readers["y"]["e"] = 5
    row = study.compare_readers("Q4", diseases, model, readers)
    assert row["paired_images"] == {"A": ["a", "b"], "B": ["c"]}
    assert (row["n_images_paired"], row["n_diseases"], row["n_readers"]) == (3, 2, 3)
    assert row["reader_counts"] == dict(x=4, y=5, z=5)
    assert row["n_model"] == 4
    assert row["model_image_mean"] == 3.5
    assert row["group_image_mean"] == pytest.approx(47 / 15)
    assert row["model_mean"] == 4
    assert row["group_mean_matched"] == 3
    assert row["delta"] == 1
    assert row["df_fixed"] == 1
    assert row["p_raw"] == pytest.approx(.5)
    assert row["ci_fixed_lower"] == pytest.approx(-11.706204736)
    assert row["ci_fixed_upper"] == pytest.approx(13.706204736)


@pytest.mark.parametrize("values,status,p", [
    ([], "insufficient_diseases", "NE"),
    ([3], "insufficient_diseases", "NE"),
    ([3, 3], "zero_diff", 1),
    ([4, 4], "zero_variance", "NE"),
])
def test_degenerate_fixed_intervals(values, status, p):
    diseases = {"a": "A", "b": "B"}
    model = dict(zip(diseases, values))
    readers = {name: dict(a=3, b=3) for name in "xyz"}
    row = study.compare_readers("Q5", diseases, model, readers)
    assert (row["status"], row["p_raw"]) == (status, p)
    assert row["ci_fixed_lower"] == row["ci_fixed_upper"] == "NE"


def test_random_reader_variation_with_constant_disease_difference():
    diseases = {i: i // 3 for i in range(60)}
    model = dict.fromkeys(diseases, 3)
    readers = {str(i): dict.fromkeys(diseases, i) for i in (2, 3, 4)}
    row = study.compare_readers("Q4", diseases, model, readers)
    assert row["df_fixed"] == 19
    assert row["df_orh"] == pytest.approx(2)
    assert row["ci_orh_upper"] == pytest.approx(2.48413771)
    assert row["ci_orh_lower"] == pytest.approx(-2.48413771)
    assert (row["loro_min"], row["loro_max"]) == (-.5, .5)
    same = study.compare_readers("Q4", diseases, model, dict.fromkeys(readers, model))
    assert same["df_orh"] == same["ci_orh_lower"] == same["ci_orh_upper"] == "NE"
    model[0] = 5
    fallback = study.compare_readers("Q4", diseases, model, dict.fromkeys(readers, readers["3"]))
    assert fallback["df_orh"] == 19
    assert fallback["ci_orh_upper"] == fallback["ci_fixed_upper"]


@pytest.mark.parametrize("question,model,count", [
    ("Q1", {}, 3), ("Q2", {"a": None}, 3), ("Q3", {"a": .5}, 3),
    ("Q4", {"a": 0}, 3), ("Q5", {"a": float("nan")}, 3),
    ("Q2", {"a": 1.1}, 3), ("Q4", {"b": 3}, 3), ("Q1", {"a": 1}, 2),
    ("macro_f1", {"a": 1}, 3),
])
def test_rejects_invalid_scores_or_design(question, model, count):
    with pytest.raises(ValueError):
        study.compare_readers(question, {"a": "A"}, model, dict.fromkeys(range(count), {"a": 1}))


@pytest.mark.parametrize("adjusted,significant", [
    (.049999999999, True), (.05, False), (.050000000001, False),
])
def test_holm_preserves_ne_and_tests_before_rounding(adjusted, significant):
    result = study.holm([.02, "NE", adjusted / 4, .013])
    assert result[2] == (adjusted, significant)
    assert result[1] == ("NE", "NE")
    assert result[0] == result[3] == (adjusted, significant)


def test_one_paper_family_including_nonestimable_rows():
    diseases = {i: i // 3 for i in range(60)}
    groups = {"Junior": list("abc"), "Trainee": list("def")}
    models = list(range(12))
    scores = {q: dict.fromkeys([*models, *"abcdef", "extension"], dict.fromkeys(diseases, 1))
              for q in ("Q1", "Q2", "Q3", "Q4", "Q5", "Recall", "dimension")}
    scores["Q4"][0] = {i: 2 if i < 30 else 1 for i in diseases}
    scores["Q4"][1] = {}
    scores["Q4"]["a"] = {i: 1 for i in range(30)}
    scores["Q5"][0] = dict.fromkeys(diseases, 2)
    rows = study.paper_comparisons(diseases, scores, models, groups)
    assert len(rows) == 120
    indexed = {(r["model"], r["question"], r["seniority_group"]): r for r in rows}
    assert indexed[0, "Q2", "Junior"]["metric"] == "mIoU"
    assert len(indexed) == 120
    assert {r["model"] for r in rows} == set(models)
    assert indexed[1, "Q4", "Junior"]["n_images_paired"] == 0
    assert indexed[0, "Q4", "Junior"]["n_images_paired"] == 30
    assert indexed[0, "Q5", "Junior"]["p_holm"] == "NE"
    row = indexed[0, "Q4", "Trainee"]
    assert row["n_images_paired"] == 60
    assert row["p_raw"] == pytest.approx(.000337881638)
    assert row["p_holm"] == pytest.approx(.0405457966)
    assert row["sig_holm"] is True
    with pytest.raises(ValueError):
        study.paper_comparisons(diseases, scores, models + ["extension"], groups)

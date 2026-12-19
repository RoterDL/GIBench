import pytest

from gibench_eval import localization as q2


def test_first_parseable_box_is_independent_of_truth():
    answer = "请咨询医师 [1,2,3,4,5] [1e3,2,3,4] [0,0,20,20] [40,40,60,60]"
    miss = q2.score_q2(answer, (40, 40, 60, 60), 100, 100)
    hit = q2.score_q2(answer, (0, 0, 20, 20), 100, 100)
    assert miss["box_count"] == 2
    assert miss["raw_box"] == miss["pixel_box"] == (0, 0, 20, 20)
    assert miss["iou"] == 0
    assert hit == dict(miss, iou=1)


@pytest.mark.parametrize("text, pixels, iou", [
    ("0,0,1,1.", (0, 0, 200, 100), 1),
    ("[.5,0,1,1]", (100, 0, 200, 100), .5),
    ("[100,10,50,80]", (100, 10, 150, 90), .2),
    ("[-.5,0,200,100]", (-.5, 0, 200, 100), 200 / 200.5),
])
def test_coordinates(text, pixels, iou):
    row = q2.score_q2(text, (0, 0, 200, 100), 200, 100)
    assert row["pixel_box"] == pixels
    assert row["iou"] == pytest.approx(iou)


def test_reader_drag_sorts_each_axis_in_pixels():
    assert q2.score_reader((1, 0, 0, 1), (0, 0, 1, 1))["iou"] == 1


IMAGE = ((0, 0, 100, 100), 200, 100)


@pytest.mark.parametrize("status", ["provider_rejection", "technical_failure", "text_refusal"])
def test_explicit_status_overrides_text(status):
    row = q2.score_q2("[0,0,100,100]", *IMAGE, status=status)
    assert row["status"] == status
    assert row["outcome"] == "no_valid_answer"
    assert row["iou"] == row["box_count"] == 0


@pytest.mark.parametrize("text, outcome", [
    ("", "no_valid_answer"),
    ("[x1,y1,x2,y2]", "format_violation"),
    ("无法回答", "format_violation"),
    ("无。", "explicit_no_lesion"),
    ("```text\n无\n```", "explicit_no_lesion"),
    ("无法诊断 [0,0,100,100]", "parsable_box"),
])
def test_default_parses_original_text(text, outcome):
    row = q2.score_q2(text, *IMAGE)
    assert row["outcome"] == outcome
    assert row["iou"] == (1 if outcome == "parsable_box" else 0)


def test_summary_uses_all_images_and_all_parsable_boxes():
    texts = ["0,0,50,100", "0,0,75,100", "110,0,150,100", "无", "?", ""]
    answers = {i: {"text": text} for i, text in enumerate(texts)}
    report = q2.evaluate_q2(dict.fromkeys(answers, IMAGE), answers)
    assert report["complete"]
    assert report["metrics"] == dict(miou=1.25 / 6, conditional_miou=1.25 / 3,
                                     parsable_box_rate=.5, recall_50=2 / 6, recall_75=1 / 6)
    assert report["denominators"] == dict(miou=6, conditional_miou=3,
                                          parsable_box_rate=6, recall_50=6, recall_75=6)
    no_box = q2.evaluate_q2({1: IMAGE}, {1: {"text": "无"}})
    assert no_box["metrics"]["conditional_miou"] is None
    assert no_box["metrics"]["miou"] == 0


def test_incomplete_set_reports_affected_ids_without_scoring():
    result = q2.evaluate_q2(dict.fromkeys("abc", IMAGE), {
        "a": {"status": "pending"}, "b": {"text": "无"}})
    assert not result["complete"]
    assert result["pending"] == ["a"]
    assert result["missing"] == ["c"]
    assert result["rows"]["c"]["iou"] is None
    assert result["rows"]["a"]["iou"] is None
    assert result["metrics"] is None


def test_single_model_multibox_penalty_and_uniform_scaling():
    images = {"a": ((0, 0, 200, 100), 200, 100)}
    report = q2.sensitivity_q2(images, {"new": {"a": {"text": "[0,0,200,100] [0,0,1,1]"}}})
    primary = report["first_box_v1"]["new"]
    assert primary["metrics"]["miou"] == 1
    assert primary["rank"] is None and primary["delta_rank"] is None
    assert report["uniform_norm_1000"]["new"]["metrics"]["miou"] == .02
    penalty = report["multi_box_zero"]["new"]
    assert penalty["delta"]["miou"] == -1
    assert penalty["metrics"]["conditional_miou"] == 0
    assert penalty["metrics"]["parsable_box_rate"] == 1


def test_only_target_model_resized_and_ties_average_ranks():
    images = {"a": ((0, 0, 2048, 1536), 2048, 1536)}
    models = dict.fromkeys(["gpt-4o", "other"], {"a": {"text": "0,0,1024,768"}})
    models["medgemma-27b-it"] = {"a": {"text": "0,0,896,896"}}
    results = q2.sensitivity_q2(images, models)
    short = results["short_side_768"]
    assert short["gpt-4o"]["metrics"]["miou"] == 1
    assert short["other"]["metrics"]["miou"] == .25
    assert results["first_box_v1"]["other"]["rank"] == 2.5
    assert short["gpt-4o"]["delta_rank"] == -1.5
    assert results["fixed_frame_896"]["medgemma-27b-it"]["metrics"]["miou"] == 1
    assert results["fixed_frame_896"]["other"]["metrics"]["miou"] == .25


def test_incomplete_models_cannot_be_ranked():
    result = q2.sensitivity_q2({"a": IMAGE}, {"one": {}, "two": {"a": {"text": "无"}}})
    assert result["first_box_v1"]["one"]["missing"] == ["a"]
    assert result["first_box_v1"]["two"]["rank"] is None


def test_status_matches_classification_for_empty_and_unresolved_answers():
    for text in ("  ", r"\n \r\t"):
        row = q2.score_q2(text, *IMAGE)
        assert (row["status"], row["outcome"], row["iou"]) == (
            "technical_failure", "no_valid_answer", 0)
    for status in ("pending", "missing"):
        row = q2.score_q2(None, *IMAGE, status=status)
        assert (row["status"], row["outcome"], row["iou"]) == (status, None, None)

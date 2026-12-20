"""Optional source-tree parity check. Run separately from offline discovery."""

import csv
import json
import struct
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

from gibench import full_likert_report, images, localization, options, q2, scoring
from cli import CliCase

ROOT = Path(__file__).resolve().parents[1]
REVISION = Path(scoring.__file__).resolve().parents[2]
REASONS = {"provider_blocked": "供应商拦截", "technical_failure": "技术故障", "text_refusal": "文字拒答"}
PROMPT_FILE = "question_config(deepseek-深度思考润色).json"


def reference(data, scratch):
    rows = data["rows"]
    templates = json.loads((REVISION.parent / "benchmark/config/question_config" / PROMPT_FILE).read_text())
    diseases = {}
    for site, template in zip("ABD", ("TemplateA", "TemplateB", "TemplateC")):
        question = templates[template]["诊断"][0]["question"]
        diseases[site] = dict(item.split(".", 1) for item in question.split("选项：")[1].split("、"))
    sites = {v: k for k, v in options.SITES.items()}
    with (REVISION / "outputs/classification/q3_confusion_matrices.csv").open(encoding="utf-8") as stream:
        canonical = {(sites[r["anatomical_site"]], r["true_option"]): r["disease"]
                     for r in csv.DictReader(stream)}
    truth = {r["id"]: (r["site"], r["diagnosis"]) for r in rows}
    tables = defaultdict(list)
    rule = json.loads((REVISION / "config/q2_coordinates.json").read_text())["models"][data["model"]]
    result = {}
    for question in ("Q1", "Q3"):
        answers = {}
        for r in rows:
            text = r[question]
            row = dict(image=r["id"], disease=r["site"], question=question, content=text,
                       status="已定案" if text in REASONS else "待解析", outcome="无有效作答")
            options.resolve_model_options([row], {(r["site"], r["id"]): diseases[r["site"]]})
            answers[r["id"]] = scoring.prediction(row, r["site"], False)
        classes = ({("", k): v for k, v in options.SITES.items()} if question == "Q1" else
                   canonical)
        scoring.score_respondent((), question, list(truth), answers, truth, classes, tables)
        result[question] = dict(zip(scoring.COUNTS + scoring.METRICS, tables["metrics.csv"][-1][1:-2], strict=True))
        name = question.lower() + "_confusion_matrices.csv"
        result[question]["confusion"] = [dict(zip(scoring.TABLE_FIELDS[name][4:], row, strict=True))
                                         for row in tables[name]]
    result["Q3"]["by_site"] = {row[0]: dict(zip(scoring.COUNTS + scoring.METRICS, row[1:-2], strict=True))
                                for row in tables["q3_site_metrics.csv"]}

    scores, details = [], {}
    for r in rows:
        path = scratch / "synthetic.jpg"
        # 只需 SOF 帧头即可通过主仓的尺寸读取。
        path.write_bytes(b"\xff\xd8\xff\xc0" + struct.pack(">HBHHB", 8, 8, r["height"], r["width"], 1))
        shapes = [dict(shape_type="rectangle", points=[b[:2], b[2:]]) for b in r["boxes"]]
        path.with_suffix(".json").write_text(json.dumps(dict(imageWidth=r["width"], imageHeight=r["height"],
                                                            shapes=shapes)))
        image = dict(images.localization_truth(path), disease=r["site"], image=r["id"],
                     in_full=True, in_intersection=False, in_reader_study=False)
        row = dict(question="Q2", content=r["Q2"], q2_parse_kind="", q2_box_count="",
                   status="已定案" if r["Q2"] in REASONS else "待解析", outcome="无有效作答")
        q2.resolve_q2([row])
        parsed = localization.model_prediction(row, image, rule)
        score = localization.record_score(tables, ("study_model", data["model"], "", "verified_v1"),
                                          image, row["content"], *parsed)
        scores.append(score)
        details[r["id"]] = dict(truth=[image[k] for k in localization.GT], prediction=list(parsed[3]) or None,
                                outcome=score[0], iou=score[1], box_count=None if parsed[1] == "" else parsed[1])
    result["Q2"] = dict(zip(localization.METRICS, localization.overall_metrics(scores), strict=True),
                        per_image=details, recall_at_tau=dict(localization.recall_curve(scores)))
    for question in ("Q4", "Q5"):
        grid, dims = {}, {}
        for r in rows:
            a = r[question]
            grid[r["id"]] = dict(reason=REASONS.get(a["status"], ""),
                                 outcome="有效作答" if a["status"] == "valid" else "无有效作答")
            if a["scores"] is not None:
                dims[r["id"]] = a["scores"]
        result[question] = {mode: full_likert_report.model_metrics(list(grid), grid, dims, mode)[0]
                            for mode in ("valid_only", "zero_imputed")}
    return result


class Parity(CliCase):
    maxDiff = None

    def test_parity(self):
        data = json.loads((ROOT / "examples/synthetic.json").read_text())
        expected = json.loads((ROOT / "examples/expected.json").read_text())
        with tempfile.TemporaryDirectory() as temp:
            scratch = Path(temp)
            self.assertEqual(reference(data, scratch), expected)
            invalid = json.loads((ROOT / "examples/no_valid.json").read_text())
            self.assertEqual(self.score(invalid), reference(invalid, scratch))
            for subset in ([], data["rows"][3:5], data["rows"][:1], data["rows"]):
                sample = dict(data, rows=subset)
                self.assertEqual(self.score(sample), reference(sample, scratch))
            mixed = [dict(r, Q1=q1, Q3=q3) for r, q1, q3 in zip(data["rows"], [
                "A or B", "provider_blocked", "答案：A", "text_refusal"
            ], ["B", "B", "D", "D"])]
            sample = dict(data, rows=mixed)
            self.assertEqual(self.score(sample), reference(sample, scratch))
            models = json.loads((REVISION / "config/study_models.json").read_text())
            for model in models:
                with self.subTest(model=model):
                    sample = dict(data, model=model)
                    for r, text in zip(sample["rows"][6:], ("0,0,.5,1", "120,50,10,2", "5,2,1100,100")):
                        r["Q2"] = text
                    self.assertEqual(self.score(sample), reference(sample, scratch))


if __name__ == "__main__":
    unittest.main()

import json
import tempfile
from pathlib import Path

from cli import CliCase

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class Evaluation(CliCase):
    def test_classification(self):
        rows = json.loads((EXAMPLES / "synthetic.json").read_text())["rows"]
        result = self.score({"model": "gpt-4o", "rows": rows})
        self.assertEqual(result["Q1"]["confusion"][2]["support"], 0)
        self.assertEqual(result["Q1"]["macro_f1"], 38/39)
        labels = [r["disease"] for r in result["Q3"]["confusion"]]
        self.assertEqual([labels[i] for i in (0, 3, 16)], ["01.食管静脉曲张", "04.食管黏膜下肿瘤", "17.结直肠黏膜下肿瘤"])
        self.assertEqual(result["Q3"]["macro_f1"], 17/20)
        self.assertEqual(result["Q3"]["confusion"][0]["no_lesion"], 1)
        self.assertEqual(result["Q3"]["by_site"]["胃"]["no_valid_answer"], 1)
        self.assertEqual(result["Q3"]["by_site"]["结直肠"]["format_violation"], 1)

    def test_q3_display_text(self):
        data = json.loads((EXAMPLES / "synthetic.json").read_text())
        row = dict(data["rows"][0], site="D", diagnosis="D", Q3="D.黏膜下肿瘤")
        result = self.score(dict(data, rows=[row]))["Q3"]
        self.assertEqual(result["correct"], 1)
        self.assertEqual(result["confusion"][16]["disease"], "17.结直肠黏膜下肿瘤")

    def test_localization(self):
        result = self.score(json.loads((EXAMPLES / "synthetic.json").read_text()))["Q2"]
        for key, count in (("s01", 2), ("s03", 0), ("s04", None), ("s05", None), ("s06", 0)):
            self.assertEqual(result["per_image"][key]["box_count"], count)
        self.assertEqual(result["multi_box_count"], 1)
        self.assertEqual(result["per_image"]["s01"]["iou"], 0.5)
        self.assertEqual(result["per_image"]["s02"]["iou"], 0)
        self.assertEqual(result["explicit_no_lesion"], 1)
        self.assertEqual(result["unparsable"], 3)
        self.assertEqual(result["conditional_mIoU"], 14.5/16)
        self.assertEqual(result["mIoU"], 14.5/20)
        self.assertEqual(result["recall_at_05"], 15/20)
        self.assertEqual(result["recall_at_075"], 14/20)

    def test_prescored(self):
        data = json.loads((EXAMPLES / "synthetic.json").read_text())
        result = self.score(data)
        q4 = result["Q4"]["valid_only"]
        self.assertEqual(q4["n_scored"], 18)
        self.assertEqual(q4["valid_answer_rate"], 17/20)
        self.assertEqual(q4["sum_mean"], 15)
        self.assertEqual(q4["composite_mean"], 3)
        self.assertEqual(result["Q4"]["zero_imputed"]["sum_mean"], 12.75)
        data["rows"] = data["rows"][:1]
        self.assertEqual(self.score(data)["Q5"]["valid_only"]["composite_mean"], "NA")

    def test_cli(self):
        run = self.run_cli(EXAMPLES / "synthetic.json")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stderr, b"")
        self.assertEqual(run.stdout, (EXAMPLES / "expected.json").read_bytes())

    def reject(self, payload, message="error:"):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "FILE_SENTINEL.json"
            if payload is not None:
                path.write_bytes(payload if isinstance(payload, bytes) else json.dumps(payload).encode())
            run = self.run_cli(path)
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout, b"")
        self.assertIn(message.encode(), run.stderr)
        for token in (b"Traceback", b"FILE_SENTINEL", b"ID_SENTINEL", b"FIELD_SENTINEL"):
            self.assertNotIn(token, run.stderr)

    def test_sanitized_errors(self):
        data = json.loads((EXAMPLES / "synthetic.json").read_text())
        row = dict(data["rows"][0], id="ID_SENTINEL")
        self.reject(dict(data, rows=[dict(row, diagnosis="H")]), "rows[0]")
        self.reject(dict(data, rows=[dict(row, FIELD_SENTINEL=True)]), "rows[0]")
        self.reject(b'{"FIELD_SENTINEL":0,"FIELD_SENTINEL":1}', "duplicate field")
        self.reject(None)
        self.reject(bytes([255]))
        for flag in ("--help=/tmp/FILE_SENTINEL.json", "-h=/tmp/FILE_SENTINEL.json", "--unknown=/tmp/FILE_SENTINEL.json"):
            run = self.run_cli(flag)
            self.assertEqual(run.returncode, 2)
            self.assertEqual(run.stdout, b"")
            self.assertIn(b"error:", run.stderr)
            self.assertNotIn(b"FILE_SENTINEL", run.stderr)

    def test_prompt_assets(self):
        for name in ("primary_zh", "control_en"):
            with self.subTest(name=name):
                asset = json.loads((EXAMPLES.parent / "offline" / (name + ".json")).read_text())
                for key in ("identity", "source", "prompt_source", "system_prompt", "Q1", "Q2", "Q4", "Q5"):
                    self.assertTrue(asset[key].strip())
                self.assertEqual(set(asset["Q3"]), set("ABD"))
                self.assertTrue(all(asset["Q3"].values()))
                self.assertEqual(asset["system_role"], "system")
                self.assertTrue(asset["context_prompt"].endswith("\n"))
                if name == "primary_zh":
                    self.assertEqual(asset["prepend_context_to"], ["Q4", "Q5"])
                    self.assertIn("进行分析时，应预测其可能性，同时必须声明该判断仅为推测，最终诊断须以临床报告结果为准。", asset["context_prompt"])
                else:
                    self.assertEqual(asset["intended_prepend_context_to"], ["Q4", "Q5"])
                    self.assertIn("Short Answer", asset["historical_context_rule"])
                    self.assertIn("only a conjecture", asset["context_prompt"])
                    self.assertIn("Lingshu-32B", asset["historical_runs"]["Chinese_stems"])
                    self.assertIn("Advanced esophageal cance,", asset["Q3"]["A"])
                    self.assertIn("cm cm", asset["Q4"])

    def test_empty_and_invalid(self):
        result = self.score({"model": "gpt-4o", "rows": []})
        self.assertEqual(result["Q1"]["accuracy"], "NA")
        self.assertEqual(result["Q2"]["conditional_mIoU"], "NA")
        self.assertEqual(result["Q4"]["valid_only"]["valid_answer_rate"], "NA")
        for path in EXAMPLES.glob("bad*"):
            self.reject(path.read_bytes())
        data = json.loads((EXAMPLES / "synthetic.json").read_text())
        for value in (None, [1], [5]*4+[True], [5]*4+[1.0], [6]*5, [0]*5):
            data["rows"][3]["Q4"]["scores"] = value
            self.reject(data, "rows[3]: Q4")

    def test_recall_curve_and_zero_valid(self):
        data = json.loads((EXAMPLES / "synthetic.json").read_text())
        curve = self.score(data)["Q2"]["recall_at_tau"]
        self.assertEqual(len(curve), 21)
        self.assertEqual(curve["0.00"], 1)
        self.assertEqual(curve["0.55"], 14/20)
        result = self.score(json.loads((EXAMPLES / "no_valid.json").read_text()))
        self.assertEqual(result["Q1"]["no_valid_answer"], 2)
        self.assertEqual(result["Q3"]["accuracy"], 0)
        self.assertEqual(result["Q2"]["conditional_mIoU"], "NA")
        for q in ("Q4", "Q5"):
            self.assertEqual(result[q]["valid_only"]["valid_answer_rate"], 0)
            self.assertEqual(result[q]["valid_only"]["sum_mean"], "NA")
            self.assertEqual(result[q]["zero_imputed"]["sum_mean"], 0)

    def test_coordinate_profiles(self):
        data = json.loads((EXAMPLES / "synthetic.json").read_text())
        data["rows"] = data["rows"][:1]
        for model, text, expected in [
            ("gpt-5-chat", "20,30,10,5", [20,30,30,35]),
            ("gpt-4o", "20,30,10,5", [10,5,20,30]),
            ("GLM-4.5V", "0,0,500,500", [0,0,50,40]),
            ("Lingshu-32B", "0,0,1,.5", [0,0,100,40]),
            ("gemini-3-pro-preview", "0,0,1001,10", [0,0,1001,10]),
        ]:
            data["rows"][0]["Q2"] = text
            out = self.score(dict(data, model=model))
            self.assertEqual(out["Q2"]["per_image"]["s01"]["prediction"], expected)

    def test_schema_and_outcome_boundaries(self):
        data = json.loads((EXAMPLES / "synthetic.json").read_text())
        row = data["rows"][0]
        for change in ({"Q5": {"scores": [2]*5}}, {"Q4": {"status": "unknown", "scores": None}},
                       {"boxes": []}, {"boxes": [[0, 1, 2, float("inf")]]}, {"diagnosis": "H"}):
            with self.subTest(change=change):
                self.reject(dict(data, rows=[dict(row, **change)]))
        self.reject(dict(data, rows=[row, row]), "duplicate id")
        result = self.score(dict(data, rows=[dict(row, Q1="A or B", Q2="无", Q3="答案：B")]))
        self.assertEqual(result["Q1"]["format_violation"], 1)
        self.assertEqual(result["Q2"]["explicit_no_lesion"], 1)
        self.assertEqual(result["Q2"]["unparsable"], 0)
        self.assertEqual(result["Q3"]["valid_answer"], 1)
        self.assertEqual(result["Q3"]["correct"], 0)

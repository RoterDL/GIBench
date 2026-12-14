import json
import subprocess
import sys
import unittest
from pathlib import Path

from offline import evaluate

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class Evaluation(unittest.TestCase):
    def test_classification(self):
        rows = json.loads((EXAMPLES / "synthetic.json").read_text())["rows"]
        result = evaluate({"model": "gpt-4o", "rows": rows})
        self.assertEqual(result["Q1"]["confusion"][2]["support"], 0)
        self.assertEqual(result["Q1"]["macro_f1"], 38/39)
        self.assertEqual(result["Q3"]["macro_f1"], 17/20)
        self.assertEqual(result["Q3"]["confusion"][0]["no_lesion"], 1)
        self.assertEqual(result["Q3"]["by_site"]["胃"]["no_valid_answer"], 1)
        self.assertEqual(result["Q3"]["by_site"]["结直肠"]["format_violation"], 1)

    def test_localization(self):
        result = evaluate(json.loads((EXAMPLES / "synthetic.json").read_text()))["Q2"]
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
        result = evaluate(data)
        q4 = result["Q4"]["valid_only"]
        self.assertEqual(q4["n_scored"], 18)
        self.assertEqual(q4["valid_answer_rate"], 17/20)
        self.assertEqual(q4["sum_mean"], 15)
        self.assertEqual(q4["composite_mean"], 3)
        self.assertEqual(result["Q4"]["zero_imputed"]["sum_mean"], 12.75)
        data["rows"] = data["rows"][:1]
        self.assertEqual(evaluate(data)["Q5"]["valid_only"]["composite_mean"], "NA")

    def test_cli(self):
        run = subprocess.run([sys.executable, "-m", "offline", EXAMPLES / "synthetic.json"],
                             capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(run.stdout), json.loads((EXAMPLES / "expected.json").read_text()))

    def test_empty_and_invalid(self):
        result = evaluate({"model": "gpt-4o", "rows": []})
        self.assertEqual(result["Q1"]["accuracy"], "NA")
        self.assertEqual(result["Q2"]["conditional_mIoU"], "NA")
        self.assertEqual(result["Q4"]["valid_only"]["valid_answer_rate"], "NA")
        for path in EXAMPLES.glob("bad*"):
            run = subprocess.run([sys.executable, "-m", "offline", path], capture_output=True, text=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn("error:", run.stderr)
            self.assertNotIn("Traceback", run.stderr)
        data = json.loads((EXAMPLES / "synthetic.json").read_text())
        for value in (None, [1], [5]*4+[True], [5]*4+[1.0], [6]*5, [0]*5):
            data["rows"][3]["Q4"]["scores"] = value
            with self.assertRaisesRegex(ValueError, "Q4"):
                evaluate(data)

    def test_recall_curve_and_zero_valid(self):
        data = json.loads((EXAMPLES / "synthetic.json").read_text())
        curve = evaluate(data)["Q2"]["recall_at_tau"]
        self.assertEqual(len(curve), 21)
        self.assertEqual(curve["0.00"], 1)
        self.assertEqual(curve["0.55"], 14/20)
        result = evaluate(json.loads((EXAMPLES / "no_valid.json").read_text()))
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
            out = evaluate(dict(data, model=model))
            self.assertEqual(out["Q2"]["per_image"]["s01"]["prediction"], expected)

    def test_schema_and_outcome_boundaries(self):
        data = json.loads((EXAMPLES / "synthetic.json").read_text())
        row = data["rows"][0]
        for change in ({"Q5": {"scores": [2]*5}}, {"Q4": {"status": "unknown", "scores": None}},
                       {"boxes": []}, {"boxes": [[0, 1, 2, float("inf")]]}, {"diagnosis": "H"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                evaluate(dict(data, rows=[dict(row, **change)]))
        with self.assertRaisesRegex(ValueError, "duplicate id"):
            evaluate(dict(data, rows=[row, row]))
        result = evaluate(dict(data, rows=[dict(row, Q1="A or B", Q2="无", Q3="答案：B")]))
        self.assertEqual(result["Q1"]["format_violation"], 1)
        self.assertEqual(result["Q2"]["explicit_no_lesion"], 1)
        self.assertEqual(result["Q2"]["unparsable"], 0)
        self.assertEqual(result["Q3"]["valid_answer"], 1)
        self.assertEqual(result["Q3"]["correct"], 0)

"""Run from the repository root with python -m examples.classification."""

from gibench_eval.classification import score_q1, score_q3, summarize_classification


q1 = score_q1("B", site="D")
print("Q1", q1)

responses = {
    "demo-01": score_q3("无法确诊。最终答案：G", site="D", diagnosis="G"),
    "demo-02": score_q3("A 或 B", site="D", diagnosis="G"),
    "demo-03": score_q3(None, site="B", diagnosis="A", status="technical_failure"),
}
print("Q3", summarize_classification(responses))

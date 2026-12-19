"""Synthetic Q4 panel. Run with python -m examples.agreement."""

from gibench_eval.agreement import Response, agreement, ranking_stability, scoring_bias


def example_panel():
    rows = []
    for image, a, b in (("x", 5, 3), ("y", 2, 3), ("z", 4, 4)):
        for name, score in (("A", a), ("B", b)):
            scores = {f"expert{i}": [score] * 5 for i in range(1, 4)}
            scores["primary"] = [6 - score] * 5
            scores["second"] = [score] * 5
            status = "text_refusal" if (image, name) == ("z", "A") else "valid"
            rows.append(Response("D1" if image == "x" else "D2", image, name, status, scores))
    return rows


if __name__ == "__main__":
    panel = example_panel()
    for row in agreement("Q4", panel):
        if row["comparison"] == "1-vs-3" and row["dimension"] == "composite" and row["metric"] == "icc_a1":
            print(row)
    for row in scoring_bias("Q4", panel):
        if row["dimension"] == "composite":
            print(row)
    for scope in ("valid_only", "common_valid", "unfiltered"):
        for row in ranking_stability("Q4", panel, scope):
            if row["source_a"] == "expert_mean" and row.get("source_b") == "primary":
                print(row)

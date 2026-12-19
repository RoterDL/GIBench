"""Synthetic Q4 comparison. Run with python -m examples.reader_study."""

from gibench_eval.reader_study import compare_readers

diseases = {"a": "A", "b": "A", "c": "B", "d": "B"}
model = {"a": 5, "b": 5, "c": 3, "d": None}
readers = {name: dict.fromkeys(diseases, 3) for name in ("R1", "R2", "R3")}
row = compare_readers("Q4", diseases, model, readers)
print(row["paired_images"])
print(f"Image mean {row['model_image_mean']:.3f}, matched mean {row['model_mean']:.3f}")
print(f"Difference {row['delta']:.3f}, two-sided p {row['p_raw']:.3f}")

"""Synthetic Q2 example. Run from the repository root with python -m examples.localization."""

from gibench_eval.localization import evaluate_q2, score_q2, sensitivity_q2

image = ((0, 0, 100, 100), 200, 100)
images = {"a": image, "b": image}
answers = {"a": {"text": "[0,0,.5,1] [100,0,200,100]"}, "b": {"text": "无"}}

print(score_q2(answers["a"]["text"], *image)["pixel_box"])
print(evaluate_q2(images, answers)["metrics"])
results = sensitivity_q2(images, {"my-model": answers})
print(results["multi_box_zero"]["my-model"]["delta"]["miou"])

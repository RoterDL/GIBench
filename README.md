# GIBench

**GIBench** (Gastrointestinal Benchmark) is an interactive leaderboard platform for evaluating large vision-language models (LVLMs) on gastrointestinal endoscopy visual question answering (VQA) tasks.

[中文文档](README_CN.md)

## Overview

GI-Bench covers 1,000 endoscopy images from 20 diseases (50 per disease). The [leaderboard](index.html) defaults to the full set. The fixed 947-image intersection excludes only images with explicit API errors on any of the five tasks for the 12 paper models. Empty responses and text refusals may remain. The reader study ranks models alongside two seniority-group means (3 junior endoscopists and 3 residency trainees) on the same 60 images (three per disease); individual reader scores are archived in `results/paper-v1/`.

> To request access to the complete GI-Bench dataset, please contact the corresponding authors of the paper.

### Tasks and metrics

| Task | Ranked models | Default metric | Also shown |
| --- | ---: | --- | --- |
| Q1 Anatomical localization | 15 | Accuracy | Overall Macro-F1 |
| Q2 Lesion localization | 15 | mIoU across all images | Parsable box rate, Recall@0.5, Recall@0.75, conditional mIoU |
| Q3 Diagnosis | 15 | Accuracy | Overall Macro-F1 |
| Q4 Endoscopic findings | 12 | Mean composite for valid answers | Valid answer rate and count, five dimension means, SD |
| Q5 Recommendations | 12 | Mean composite for valid answers | Valid answer rate and count, five dimension means, SD |

Select a disease to use its image count. Q3 accuracy within a disease is its recall. Conditional mIoU includes all parsable boxes, even with zero overlap. Click a metric to rank unrounded values within that task. Ties share the average rank. Zero counts. Not evaluated, NA (not applicable) and NE (not estimable) do not rank.

### Models

The 12 paper models completed the five-task evaluation.

- `ERNIE-4.5-Turbo-VL-32K`, `GLM-4.5V`, `HuatuoGPT-Vision-34B`, `Lingshu-32B`
- `Qwen2.5-VL-72B-Instruct`, `claude-sonnet-4-5`, `gemini-2.5-pro`, `gemini-3-pro`
- `gpt-4o`, `gpt-5`, `medgemma-27b-it`, `Qwen3-VL-plus`

Three post-paper models enter descriptive comparisons for Q1-Q3 only. `claude-opus-4-6`, `gemini-3.1-pro` and `Qwen3.5-plus` show "Not evaluated" for Q4 and Q5. The GI-Bench team evaluates models, verifies results and maintains the leaderboard. This version does not accept external submissions.

## Offline evaluation and study results

Start with the [CPython 3.12 setup and synthetic examples](PAPER.md). Use the task-specific functions for [classification](docs/classification.md), [localization](docs/localization.md) or [scoring existing ratings](docs/likert.md). See [reader comparisons](docs/reader_study.md) and [agreement](docs/agreement.md) for statistical analysis.

The [paper-v1 results and data dictionary](results/paper-v1/) preserve the original study independently of later additions. The [MIT license](LICENSE) covers code only.

## Offline CLI for all five tasks

Run `offline` from the repository root with Python 3.11+ and the standard library. No installation, network, credentials or clinical files are needed. The CLI reads all five tasks from one JSON document. For Q2 it uses the historical per-model coordinate rules (`verified_v1`). To reproduce the paper's Q2 scores, use the [shared first-box rule](docs/localization.md) (`first_box_v1`) in `gibench_eval`.

```sh
python3 -m offline examples/synthetic.json
python3 -m unittest discover -s tests -p 'test_offline.py'
```

The CLI prints JSON matching [the checked result](examples/expected.json). A malformed document or invalid schema exits nonzero. An empty `rows` array is valid. Undefined statistics are `"NA"`. See [all-invalid examples](examples/no_valid.json).

The optional maintainer check `PYTHONPATH=.:../revision/src python3 tests/parity.py` compares every output field against independent recomputation on synthetic inputs. It requires the companion research checkout at the `verified_v1` revision (tested with `ea30693`) and its Python dependencies.

### Input contract

Use one UTF-8 JSON object per model and cohort, with exactly `model` (a key in [verified_v1](offline/q2_coordinates.json)) and `rows` (one object per image). See [synthetic.json](examples/synthetic.json). Each row requires all fields below.

- `id` is a unique nonblank string. `site` is the true site A (esophagus), B (stomach) or D (colorectum). `diagnosis` is the true site-specific disease letter A–G, A–F or A–G, respectively. The last **prompt** option H, G or H denotes no lesion.
- `width` and `height` are positive integer pixels. `boxes` contains one or more nondegenerate, finite pixel rectangles `[x1,y1,x2,y2]`.
- `Q1`, `Q2`, `Q3` are nonblank answer strings. Supply the reserved code `text_refusal`, `provider_blocked` or `technical_failure` for an adjudicated non-answer. Identify these upstream. Other unparseable text counts as a format violation.
- `Q4` and `Q5` each require an object such as `{"status":"valid","scores":[1,2,3,4,5]}`. Status is `valid` or one of the three non-answer codes. Supply five integers from 1 to 5 in [rubric](offline/rubric.md) order. Only non-answers may use `null` for scores. Retained ratings on non-answers count toward `n_scored` only. The package reproduces deterministic aggregation of supplied ratings. It does not perform inference, adjudicate refusals or call a live judge.

### Scoring and prompts

Q1 and Q3 accuracy use every row. Macro accuracy and Macro-F1 weight supported classes equally (three sites and 20 diseases in the full cohort). Q1 keeps duodenum C as a prediction and excludes it from the macro average at zero support. Q3 uses the true site, with separate confusion rows and site summaries. The gastric disease column G is inapplicable. A gastric G prediction goes to `no_lesion`.

Q2 encloses all reference boxes, keeps the first parsable box in text order and preserves decimals without clipping predictions. The four outcomes are unparseable (non-answer plus format violation), explicit no lesion (`无`), parsable zero IoU and parsable positive IoU. Overall mIoU and Recall at IoU ≥ τ include every image, assigning zero IoU when there is no box. Conditional mIoU includes every parsable box. Thresholds run from 0 to 1 in increments of 0.05.

In `Q2.per_image`, `box_count` is JSON `null` for `no_valid_answer`, corresponding to an empty CSV `q2_box_count` cell. An explicit no-lesion answer or format violation has count 0. Q3 parses the displayed options and reports the canonical numbered disease names in `confusion` (e.g. colorectal D maps to `17.结直肠黏膜下肿瘤`).

For Q4 and Q5, valid-answer rate is valid / total. `valid_only` reports the mean of the five-dimension sums (5–25) and its rescaled composite (1–5), sample SDs and dimension means. `zero_imputed` replaces each non-answer with five zeros for sensitivity analysis only.

The [Chinese primary run](offline/primary_zh.json) and [full English configuration](offline/control_en.json) preserve the original Q1–Q5 stems, including Chinese Q3 `粘`, the unclosed Chinese Q5 example quote, English Q3 `cance` and Q4 `cm cm`. Q3 templates A/B/C map to sites A/B/D. In the Chinese primary run, each question uses `system_prompt` as the `system` message, and `context_prompt` (including its final newline) is prepended only to the short-answer questions Q4 and Q5 (`question_type == "简答题"`). The scorer follows Chinese parsing rules, including Q2 `无`. [Display prompts](offline/display_en.json) reproduce manuscript Table 1 with normalized spacing.

The full English configuration pairs English stems with the two prompts below and is intended to prepend `context_prompt` to Q4 and Q5. In archived historical control runs, all three local models recorded English system and context prompts (with an extra space after `results.` before the newline). `Lingshu-32B` and `HuatuoGPT-Vision-34B` used Chinese stems (`question_type == "简答题"`, matching the archived runner's Q4/Q5 concatenation condition on 2,000/2,000 items), whereas `medgemma-27b-it` used English stems (`question_type == "Short Answer"`, matching 0/2,000 Q4/Q5 items under that archived runner condition; no raw request payload logs survive to verify runtime concatenation independently).

`system_prompt`

```text
You are a professional gastrointestinal endoscopy expert, able to accurately analyze endoscopic images and provide expert insights.
```

`context_prompt`

```text
Please analyze according to the following requirements:
1. When analyzing, estimate the likelihoods and explicitly state that the assessment is only a conjecture; the final diagnosis should be based on the clinical report results.
Please analyze this endoscopic image and answer the questions:
```

## Citation

[Paper (arXiv)](https://arxiv.org/abs/2601.08183)

If you use GIBench in your research, please cite:

```bibtex
@article{zhu2025gibench,
  title={GI-Bench: A Panoramic Benchmark Revealing the Knowledge-Experience Dissociation of Multimodal Large Language Models in Gastrointestinal Endoscopy Against Clinical Standards},
  author={Yan Zhu and Te Luo and Pei-Yao Fu and Zhen Zhang and Zi-Long Wang and Yi-Fan Qu and Zi-Han Geng and Jia-Qi Xu and Lu Yao and Li-Yun Ma and Wei Su and Wei-Feng Chen and Quan-Lin Li and Shuo Wang and Ping-Hong Zhou},
  year={2025},
  eprint={2601.08183},
  archivePrefix={arXiv},
  primaryClass={cs.CV},
  url={https://arxiv.org/abs/2601.08183}
}
```

# GIBench

**GIBench** (Gastrointestinal Benchmark) is an interactive leaderboard platform for evaluating large vision-language models (LVLMs) on gastrointestinal endoscopy visual question answering (VQA) tasks.

[中文文档](README_CN.md)

## Overview

The historical [leaderboard](https://roterdl.github.io/GIBench/) uses the **947-image intersection** for model scores and the **60-image reader study** for individual clinician scores. An image enters the intersection if all 12 study models completed all five questions without an explicit API error. Text refusals and empty replies may remain. The reader study uses three images per disease from that intersection to compare models and six physicians on the same 60 cases.

The revised primary analysis uses **1,000 images** across 20 diseases of the esophagus, stomach and colorectum. It uses the 947-image intersection for sensitivity analysis.

## Offline evaluation

Run from this directory with Python 3.11+ and the standard library. No installation, network, credentials or clinical files are needed.

```sh
python3 -m offline examples/synthetic.json
python3 -m unittest discover -s tests
```

The CLI prints JSON matching [the checked result](examples/expected.json). A malformed document or invalid schema exits nonzero. An empty `rows` array is valid. Undefined statistics are `"NA"`. See [all-invalid examples](examples/no_valid.json). The optional maintainer check `PYTHONPATH=.:../revision/src python3 tests/parity.py` requires the companion research checkout and its Python dependencies. It compares every output field against independent recomputation on synthetic inputs.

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

### Updates

- **2026-03**: Added objective metrics (Q1-Q3) for new models: `claude-opus-4-6-think`, `gemini-3.1-pro-preview`, `qwen3.5-plus`

### Evaluation Tasks

| Task         | Description             | Metric       |
| ------------ | ----------------------- | ------------ |
| **Q1** | Anatomical Localization | F1 Score     |
| **Q2** | Lesion Localization     | mIoU         |
| **Q3** | Diagnosis               | F1 Score     |
| **Q4** | Clinical Findings       | Likert Score |
| **Q5** | Recommendations         | Likert Score |

### Models Evaluated

- **Closed-source**: claude-sonnet-4-5, gemini-2.5-pro, gemini-3-pro, gpt-4o, gpt-5
- **Medical Open-source**: medgemma-27b-it, HuatuoGPT-Vision-34B, Lingshu-32B
- **General Open-source**: ERNIE-4.5-Turbo-VL-32K, GLM-4.5V, Qwen2.5-VL-72B-Instruct, qwen3-vl-plus

### Physician Participants

- **Junior Physicians**: 3 participants
- **Trainee Physicians**: 3 participants

## Features

- **Human-Model Comparison**: Comprehensive performance comparison between junior clinicians and AI models
- **Bilingual Interface**: One-click switch between Chinese and English
- **Multi-metric Sorting**: Sort by Q1-Q5 metrics (Macro-F1, mIoU, Likert scores)
- **Per-lesion Analysis**: Detailed breakdown by lesion type for each evaluation task (Q1-Q5)
- **Interactive Leaderboard**: Tabular display of all participants with evaluation metrics
- **Statistics Overview**: Key metrics including lesion types, image count, and participant numbers

## Project Structure

```
GIBench/
├── index.html                          # Main page
├── assets/
│   ├── css/
│   │   └── gibench.css                 # Stylesheet
│   ├── js/
│   │   ├── app.js                      # Main application
│   │   ├── leaderboard.js              # Leaderboard logic
│   │   ├── human_vs_model.js           # Human vs. Model comparison
│   │   └── i18n.js                     # Internationalization
│   └── data/
│       ├── leaderboard.json            # Ranking data
│       └── gibench_standards.json      # Standard definitions
```

## Usage

### View the Leaderboard

Visit [https://roterdl.github.io/GIBench/](https://roterdl.github.io/GIBench/)

## Tech Stack

- **Frontend**: HTML5, CSS3, JavaScript (ES6 Modules)
- **Data Format**: JSON

## License

The [MIT license](LICENSE) covers the evaluation code, scripts, prompts, rubric and synthetic examples. Clinical data are excluded. Release after acceptance under CC BY-NC 4.0 is proposed and remains subject to institutional authorization.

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

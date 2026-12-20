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

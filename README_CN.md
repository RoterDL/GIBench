# GIBench

**GIBench**（胃肠道基准）是一个交互式排行榜平台，用于评估大型视觉语言模型（LVLM）在胃肠道内镜视觉问答（VQA）任务中的表现。

[English Documentation](README.md)

## 概述

GI-Bench 包含 1,000 张内镜图像，覆盖 20 个病种，每病种 50 张。[榜单](index.html)默认展示全量图集。固定的 947 张交集图集仅排除 12 个研究模型在五题中任一题出现显式 API 错误的图像，仍可能包含空回复或文字拒答。人机对比使用同一批 60 张图像（每病种 3 张），展示模型、6 名匿名对照医师及两个年资组的均值。

> 如需获取完整 GI-Bench 数据集，请联系论文通信作者。

### 题型与指标

| 题型 | 参评模型数 | 默认排名指标 | 同时展示 |
| --- | ---: | --- | --- |
| Q1 解剖定位 | 15 | 准确率 | 总体 Macro-F1 |
| Q2 病变定位 | 15 | 全量 mIoU | 可解析框率、Recall@0.5、Recall@0.75、条件 mIoU |
| Q3 诊断 | 15 | 准确率 | 总体 Macro-F1 |
| Q4 内镜所见描述 | 12 | 有效作答的平均综合分 | 有效作答率和数量、五维均分、标准差 |
| Q5 后续建议 | 12 | 有效作答的平均综合分 | 有效作答率和数量、五维均分、标准差 |

选择病种后使用该病种的图像数。分病种的 Q3 准确率即该类别召回率。条件 mIoU 包含所有可解析框，即使重叠为零。点击指标表头可按未舍入值在题内排序，并列取平均名次。零分参与排名，未评测、NA（不适用）和 NE（无法估计）不参与相应指标排名。

### 模型

论文中的 12 个研究模型均评测五题。

- `ERNIE-4.5-Turbo-VL-32K`、`GLM-4.5V`、`HuatuoGPT-Vision-34B`、`Lingshu-32B`
- `Qwen2.5-VL-72B-Instruct`、`claude-sonnet-4-5-20250929-thinking`、`gemini-2.5-pro-thinking`、`gemini-3-pro-preview`
- `gpt-4o`、`gpt-5-chat`、`medgemma-27b-it`、`qwen3-vl-plus`

三个扩展模型 `claude-opus-4-6-think`、`gemini-3.1-pro-preview` 和 `qwen3.5-plus` 仅参与 Q1–Q3 的描述性比较，Q4、Q5 显示“未评测”。GI-Bench 团队持续评测模型、核验成绩并更新榜单，首版不接受外部成绩投稿。

## 离线评测与论文结果

从 [CPython 3.12 安装说明和合成示例](PAPER_CN.md)开始，按题调用[分类](docs/classification.md)、[定位](docs/localization.md)或[已有评分汇总](docs/likert.md)函数。统计分析见[人机比较](docs/reader_study.md)和[评分一致性](docs/agreement.md)。

[paper-v1 论文结果和数据字典](results/paper-v1/)保留原研究结果，后续新增模型不会改写该版本。[MIT 许可](LICENSE)仅适用于代码。

## 引用

[论文 (arXiv)](https://arxiv.org/abs/2601.08183)

如果您在研究中使用了 GIBench，请引用：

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

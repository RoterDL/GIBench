# GIBench

**GIBench**（胃肠道基准）是一个交互式排行榜平台，用于评估大型视觉语言模型（LVLM）在胃肠道内镜视觉问答（VQA）任务中的表现。

[English Documentation](README.md)

## 概述

[历史排行榜](https://roterdl.github.io/GIBench/)的模型成绩使用 **947 张交集图像**，医生个人成绩使用 **60 张阅片研究图像**。交集要求 12 个研究模型在每张图的全部 5 道题上均未出现明确的 API 错误，仍可能包含文字拒答或空回复。阅片研究从交集中每个病种选取 3 张图像，共 60 张，用于在相同病例上比较模型和 6 名医生。

修订版以 **1,000 张全量图像**为主分析，覆盖食管、胃、结直肠的 20 种病变。947 张交集图像用于敏感性分析。

## 离线评测

在本目录使用 Python 3.11 及以上版本运行。仅依赖标准库，无需安装第三方包、联网、密钥或临床数据。

```sh
python3 -m offline examples/synthetic.json
python3 -m unittest discover -s tests
```

CLI 向标准输出写入 JSON，结果应与[核准输出](examples/expected.json)一致。损坏文件或字段错误会触发非零退出。允许空数组 `rows`，无法计算的统计量记作 `"NA"`。另见[全无效样例](examples/no_valid.json)。维护者可在具备配套研究仓库及其 Python 依赖时运行 `PYTHONPATH=.:../revision/src python3 tests/parity.py`，逐格对拍合成数据的全部输出。

### 输入契约

每个模型、每套图集单独提供一个 UTF-8 JSON 对象，仅含 `model` 和 `rows`。模型名须使用[核定配置 verified_v1](offline/q2_coordinates.json)中的键。`rows` 每张图一个对象，见[合成样例](examples/synthetic.json)。以下字段均必填。

- `id` 为唯一非空白字符串。`site` 为真值部位 A（食管）、B（胃）或 D（结直肠）。`diagnosis` 为对应部位的病种真值字母，范围依次为 A–G、A–F、A–G。题干末项分别为 H、G、H，表示无病灶。
- `width`、`height` 为正整数像素。`boxes` 至少包含一个面积非零、坐标有限的像素真值框 `[x1,y1,x2,y2]`。
- `Q1`、`Q2`、`Q3` 使用非空白作答文本。已判定无有效作答时，填写保留值 `text_refusal`（文字拒答）、`provider_blocked`（供应商拦截）或 `technical_failure`（技术故障）。请在输入前完成判定。其他无法解析的文本计作格式违规。
- `Q4`、`Q5` 分别填写形如 `{"status":"valid","scores":[1,2,3,4,5]}` 的对象。`status` 取 `valid` 或上述三种无有效作答代码。`scores` 按[评分细则](offline/rubric.md)顺序提供五个 1–5 的整数。仅无有效作答时可填 `null`，保留的无效作答原分仅计入 `n_scored`。离线包可从已评分输入确定性复现汇总结果，不执行模型推理、拒答判定或在线裁判调用。

### 计分和提示词

Q1、Q3 准确率以全部图像为分母，宏平均准确率和 Macro-F1 对有真值支持的类别等权平均。全量图集对应 3 个部位和 20 个病种。Q1 保留十二指肠 C 预测列，零支持时从宏平均中排除该类。Q3 按真值部位计算混淆矩阵和分部位指标。胃部病种列 G 不适用，预测 G 计入 `no_lesion`。

Q2 将所有真值框合并为最小外接矩形，按文本顺序取首个可解析框，保留小数且不裁剪越界预测。四类结局为不可解析（无有效作答与格式违规之和）、明确无病灶（`无`）、可解析且 IoU 为零、可解析且 IoU 为正。总体 mIoU 与 Recall（IoU ≥ τ）使用全部图像，无框时 IoU 计零。条件 mIoU 使用所有可解析框。τ 从 0 到 1，步长 0.05。

`Q2.per_image` 中，`no_valid_answer` 的 `box_count` 为 JSON `null`，对应 CSV 的 `q2_box_count` 空单元格。明确无病灶和格式违规的框数均为 0。Q3 按题干选项解析作答，`confusion` 输出带编号的正式病种名，例如结直肠 D 对应 `17.结直肠黏膜下肿瘤`。

Q4、Q5 的有效作答率为有效数除以总数。`valid_only` 仅汇总有效作答，报告五维总分（5–25）与综合分（1–5）的均值、样本标准差及各维均值。`zero_imputed` 仅用于敏感性分析，对无有效作答的五维均填零。

[中文主跑批配置](offline/primary_zh.json)和[全英文对照配置](offline/control_en.json)保留 Q1–Q5 原始题干，包括中文 Q3 的“粘”、Q5 示例未闭合的引号、英文 Q3 的 `cance` 和 Q4 的 `cm cm`。Q3 模板 A/B/C 分别对应部位 A/B/D。中文主跑批中，每题均以 `system` 角色发送 `system_prompt`，且仅在简答题 Q4、Q5（`question_type == "简答题"`）的题干前拼接 `context_prompt`（保留末尾换行）。评分器沿用中文解析规则，包括 Q2 的“无”。[展示性润色提示](offline/display_en.json)取自初投稿表 1，统一了空格。

全英文配置将英文题干与下列两段英文提示词配套，预期同样在 Q4、Q5 前拼接 `context_prompt`。但核查历史对照记录可见，三者均保存了英文系统提示词和上下文提示词（`results.` 与换行符之间多一个空格）：`Lingshu-32B` 和 `HuatuoGPT-Vision-34B` 使用中文题干（`question_type == "简答题"`，在归档运行器条件下命中 2,000/2,000 条 Q4/Q5 拼接），而 `medgemma-27b-it` 使用英文题干（`question_type == "Short Answer"`，在归档运行器条件下命中 0/2,000 条，且无原始请求报文日志可独立核实运行时是否实际拼接）。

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

### 更新动态

- **2026-03**: 新增模型客观题指标（Q1-Q3）：`claude-opus-4-6-think`、`gemini-3.1-pro-preview`、`qwen3.5-plus`

### 评估任务

| 任务         | 描述     | 指标        |
| ------------ | -------- | ----------- |
| **Q1** | 解剖定位 | F1 分数     |
| **Q2** | 病变定位 | mIoU        |
| **Q3** | 诊断     | F1 分数     |
| **Q4** | 临床发现 | Likert 评分 |
| **Q5** | 后续建议 | Likert 评分 |

### 评估模型

- **闭源模型**: claude-sonnet-4-5, gemini-2.5-pro, gemini-3-pro, gpt-4o, gpt-5
- **医学开源模型**: medgemma-27b-it, HuatuoGPT-Vision-34B, Lingshu-32B
- **通用开源模型**: ERNIE-4.5-Turbo-VL-32K, GLM-4.5V, Qwen2.5-VL-72B-Instruct, qwen3-vl-plus

### 参与医生

- **初级医生**: 3 名
- **实习医生**: 3 名

## 功能特性

- **人机对比分析**: 初级临床医生与AI模型的全面性能对比
- **双语切换**: 中英文界面一键切换
- **多指标排序**: 支持按Q1-Q5各指标排序（Macro-F1、mIoU、Likert评分）
- **按病变细分**: Q1-Q5各任务按病变类型的详细分析
- **交互式排行榜**: 表格展示所有参与者的评估指标
- **统计概览**: 展示病变类型、图像数量、参与者数量等关键指标

## 项目结构

```
GIBench/
├── index.html                          # 主页面
├── assets/
│   ├── css/
│   │   └── gibench.css                 # 样式表
│   ├── js/
│   │   ├── app.js                      # 主应用
│   │   ├── leaderboard.js              # 排行榜逻辑
│   │   ├── human_vs_model.js           # 人机对比逻辑
│   │   └── i18n.js                     # 国际化
│   └── data/
│       ├── leaderboard.json            # 排名数据
│       └── gibench_standards.json      # 标准定义
```

## 使用方法

### 查看排行榜

访问 [https://roterdl.github.io/GIBench/](https://roterdl.github.io/GIBench/)

## 技术栈

- **前端**: HTML5, CSS3, JavaScript (ES6 模块)
- **数据格式**: JSON

## 许可证

[MIT 许可证](LICENSE)适用于评测代码、脚本、提示词、评分细则和合成样例。临床数据不在此授权范围内。拟在论文录用后按 CC BY-NC 4.0 公开数据，仍待院方授权。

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

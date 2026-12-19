# GI-Bench 论文固定版本 paper-v1

[English](PAPER.md) · [八份汇总表与数据字典](results/paper-v1/README.md)

如需获取完整 GI-Bench 数据集，请联系论文通信作者。

MIT 仅适用于代码，不授予临床图像、专家标注或汇总结果的使用权。本版固定原研究的 12 个模型、6 名匿名对照医师及两个年资组均值，不含榜单新增模型。`prompts/` 收录五题模型提示词、裁判模板和五维评分量表。

## 离线使用

在独立的 CPython 3.12 环境（研究使用 3.12.3）中进入解包目录。安装依赖后即可断网。测试和示例只使用合成数据，无需密钥或内部工程。`paper-v1.sha256` 记录除清单自身以外的固定文件与校验值。

```sh
python -m pip install '.[test]'
python -m pytest -q
for example in examples/*.py; do python "$example"; done
```

任意模型均可单独评一道题。以下示例只评解剖定位。

```python
from gibench_eval.classification import score_q1
assert score_q1("B", site="B")["correct"]
```

按题查阅 [Q1/Q3 分类与重采样区间](docs/classification.md)、[Q2 定位与坐标敏感性](docs/localization.md)、[Q4/Q5 已有评分汇总](docs/likert.md)。统计示例涵盖[人机配对与 Holm 校正](docs/reader_study.md)和[评分一致性、偏差与排名稳定性](docs/agreement.md)。

用 `valid` 提交待解析文本或已有评分的有效作答。Q1–Q3 格式违规计零分，Q2 可解析框与明确无病灶都属有效作答。无有效作答按原因标记为供应商拦截 `provider_rejection`、技术故障 `technical_failure` 或已核判的文字拒答 `text_refusal`。待核判用 `pending`，缺记录用 `missing`，两者暂不填结局。Q4/Q5 缺失评分不能填零。

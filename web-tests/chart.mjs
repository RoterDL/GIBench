import test from "node:test";
import assert from "node:assert/strict";
import data from "../assets/data/leaderboard.json" with { type: "json" };
import { renderBarChart } from "../assets/js/chart.js";

function element() {
  return {
    dataset: {}, style: { setProperty() {} }, classList: { add() {} }, children: [],
    append(...nodes) { this.children.push(...nodes); },
    replaceChildren() { this.children = []; }
  };
}
globalThis.document = { createElement: element, createTextNode: textContent => ({ textContent }) };

function plot(q, metric, scores, { study, images = 1000, zh = false } = {}) {
  const row = { respondent_type: "model", respondent: "gpt-5-chat", [q]: { status: "evaluated", ...scores } };
  const board = { metric, metrics: [metric], images, entries: [{ row }] };
  const chart = element();
  renderBarChart(chart, board, {
    q, study, format: (_, v) => String(v), tr: (en, cn) => zh ? cn : en
  });
  const nodes = [chart];
  for (const node of nodes) nodes.push(...(node.children ?? []));
  return name => nodes.find(node => node.className?.split(" ").includes(name));
}

test("置信区间使用原始上下界，保留人机显著性标记", () => {
  const study = { label: row => row.respondent, marks: () => "*†" };
  const chart = plot("Q1", "accuracy", { accuracy: .6, accuracy_ci: [.42, .7] },
    { study, images: 60, zh: true });
  assert.equal(chart("chart-whisker").style.left, "42.000%");
  assert.equal(chart("chart-whisker").style.width, "28.000%");
  assert.equal(chart("chart-ci").textContent, "[0.42, 0.7]");
  assert.equal(chart("sig-mark").textContent, "*†");
  assert.match(chart("chart-note").textContent, /95%.*5,000.*医师/);
});

test("三套图集中的已评测指标提供区间或明确的缺失状态", () => {
  const metrics = { Q1: ["accuracy", "macro_f1"], Q3: ["accuracy", "macro_f1"],
    Q2: ["miou", "conditional_miou", "recall_50", "recall_75"] };
  for (const row of data.records) {
    for (const [q, keys] of Object.entries(metrics)) {
      if (row[q].status !== "evaluated") continue;
      for (const key of keys) {
        if (key === "macro_f1" && row.disease !== "ALL") continue;
        const ci = row[q][key + "_ci"];
        if (row[q][key] === "NA") assert.equal(ci, "NA");
        else if (row.image_set === "reader_study" && row.disease !== "ALL") assert.equal(ci, "NE");
        else if (ci !== "NE") {
          assert.ok(Array.isArray(ci) && ci.length === 2 && ci.every(Number.isFinite));
          assert.ok(0 <= ci[0] && ci[0] < ci[1] && ci[1] <= 1);
        }
      }
    }
  }
  const gpt = data.records.find(r => r.image_set === "full" && r.disease === "ALL" && r.respondent === "gpt-5-chat");
  assert.equal(plot("Q1", "accuracy", gpt.Q1)("chart-ci").textContent, "[0.631, 0.685]");
});

test("按当前指标切换区间，无法估计或缺失时不画误差棒", () => {
  const scores = { miou: .4, miou_ci: [.3, .52], recall_50: .1, recall_50_ci: [0, .24] };
  const chart = plot("Q2", "recall_50", scores);
  assert.equal(chart("chart-whisker").style.left, "0.000%");
  assert.equal(chart("chart-whisker").style.width, "24.000%");
  assert.match(chart("chart-note").textContent, /95%.*5,000/);
  for (const recall_50_ci of ["NE", "NA", undefined, [.1, .1]]) {
    const result = plot("Q2", "recall_50", { ...scores, recall_50_ci });
    assert.ok(result("chart-bar"));
    assert.equal(result("chart-whisker"), undefined);
    assert.equal(result("chart-ci"), undefined);
  }
});

test("区分条件 mIoU 的有效重抽样和人机单病种的样本限制", () => {
  const chart = plot("Q2", "conditional_miou", { conditional_miou: .2, conditional_miou_ci: [.12, .41] });
  assert.match(chart("chart-note").textContent, /parsable boxes/);
  const study = { label: row => row.respondent, marks: () => "" };
  const detail = plot("Q3", "accuracy", { accuracy: 1 / 3, accuracy_ci: "NE" },
    { study, images: 3, zh: true });
  assert.match(detail("chart-note").textContent, /3 张图像/);
  assert.equal(detail("chart-whisker"), undefined);
});

test("五分制均分保留标准差及坐标轴裁切，有效作答率不展示区间", () => {
  const scores = { composite_mean: 4.5, composite_sd: 1, valid_answer_rate: .95 };
  const chart = plot("Q5", "composite_mean", scores);
  assert.equal(chart("chart-whisker").style.left, "70.000%");
  assert.equal(chart("chart-whisker").style.width, "30.000%");
  assert.match(chart("chart-sd").textContent, /±1.00/);
  assert.match(chart("chart-note").textContent, /SD/);
  const rate = plot("Q5", "valid_answer_rate", scores);
  assert.equal(rate("chart-whisker"), undefined);
  assert.equal(rate("chart-note"), undefined);
});

test("条形图展示论文模型名、分组色块、后续新增标签且不插入临床分隔栏", () => {
  const rows = [
    { respondent_type: "group_mean", respondent: "Junior-Mean", Q1: { status: "evaluated", accuracy: .972 } },
    { respondent_type: "model", respondent: "gpt-5-chat", source: "paper-v1", Q1: { status: "evaluated", accuracy: .617 } },
    { respondent_type: "model", respondent: "claude-opus-4-6-think", source: "additional", Q1: { status: "evaluated", accuracy: .65 } },
  ];
  const chart = element();
  renderBarChart(chart, { metric: "accuracy", metrics: ["accuracy"], images: 60, entries: rows.map(row => ({ row })) }, {
    q: "Q1", study: null, format: (_, v) => String(v), tr: (en, cn) => cn
  });
  const nodes = [chart];
  for (const node of nodes) nodes.push(...(node.children ?? []));
  const all = name => nodes.filter(node => node.className?.split(" ").includes(name));
  assert.deepEqual(all("chart-name-text").map(n => n.textContent), ["Junior Mean", "gpt-5", "claude-opus-4-6"]);
  assert.equal(all("chart-name-text")[1].title, "gpt-5 (gpt-5-chat)");
  assert.deepEqual(all("chart-dot").map(n => n.dataset.category), ["junior", "commercial", "commercial"]);
  assert.deepEqual(all("inline-tag--postpaper").map(n => n.textContent), ["后续新增"]);
  assert.equal(all("chart-divider").length, 0);
});

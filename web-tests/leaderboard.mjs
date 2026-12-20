import test from "node:test";
import assert from "node:assert/strict";
import data from "../assets/data/leaderboard.json" with { type: "json" };
import { displayName, respondentGroup } from "../assets/js/i18n.js";
import { standings, leaderboard } from "../assets/js/leaderboard.js";

test("qwen3.5-plus 归入商业模型组，展示名对齐论文修订稿", () => {
  const row = data.records.find(r => r.respondent === "qwen3.5-plus");
  assert.equal(respondentGroup(row), "commercial");
  const cases = [
    ["gpt-5-chat", "gpt-5"],
    ["claude-sonnet-4-5-20250929-thinking", "claude-sonnet-4-5"],
    ["gemini-2.5-pro-thinking", "gemini-2.5-pro"],
    ["gemini-3-pro-preview", "gemini-3-pro"],
    ["qwen3-vl-plus", "Qwen3-VL-plus"],
    ["claude-opus-4-6-think", "claude-opus-4-6"],
    ["gemini-3.1-pro-preview", "gemini-3.1-pro"],
    ["qwen3.5-plus", "Qwen3.5-plus"],
    ["HuatuoGPT-Vision-34B", "HuatuoGPT-Vision-34B"],
  ];
  for (const [raw, expected] of cases) {
    assert.equal(displayName({ respondent_type: "model", respondent: raw }), expected);
  }
  assert.equal(displayName({ respondent_type: "group_mean", respondent: "Junior-Mean" }), "Junior Mean");
  assert.equal(displayName({ respondent_type: "group_mean", respondent: "Trainee-Mean" }), "Trainee Mean");
});

test("综合分按整数总分比较，保留原值和显示相同的近分", () => {
  const disease = data.records.find(r => r.disease.startsWith("08")).disease;
  for (const asc of [false, true]) {
    const { entries } = leaderboard(data.records, "full", disease, "Q5", "composite_mean", asc);
    const tied = entries.filter(e => ["gpt-4o", "gpt-5-chat"].includes(e.row.respondent));
    assert.deepEqual(tied.map(e => e.rank), asc ? [10.5, 10.5] : [2.5, 2.5]);
    assert.notEqual(tied[0].row.Q5.composite_mean, tied[1].row.Q5.composite_mean);
    const rows = [2, 2.0002].map(composite_mean => ({ respondent_type: "model",
      Q4: { status: "evaluated", composite_mean, n_valid: 1000 } }));
    assert.equal(standings(rows, "Q4", "composite_mean", asc)[0].row, rows[asc ? 0 : 1]);
  }
});

test("按原值排序，并列取平均名次，年资组均值参与混排且缺值不排名", () => {
  const rows = [1, 1, .123401, .123402, 0, "NA", "NE", null, .8].map((accuracy, i) => ({
    respondent_type: i === 8 ? "group_mean" : "model",
    Q1: { status: accuracy === null ? "not_evaluated" : "evaluated", accuracy }
  }));
  for (const ascending of [false, true]) {
    const result = standings(rows, "Q1", "accuracy", ascending);
    assert.deepEqual(result.map(x => rows.indexOf(x.row)),
      ascending ? [4, 2, 3, 8, 0, 1, 5, 6, 7] : [0, 1, 8, 3, 2, 4, 5, 6, 7]);
    assert.deepEqual(result.map(x => x.rank),
      ascending ? [1, 2, 3, 4, 5.5, 5.5, null, null, null] : [1.5, 1.5, 3, 4, 5, 6, null, null, null]);
  }
  // group_mean 的 n_valid 为 NA，在 Q4/Q5 综合分排序时不得产生 NaN
  const mixed = [
    { respondent_type: "model", Q4: { status: "evaluated", composite_mean: 2.5, n_valid: 60 } },
    { respondent_type: "group_mean", Q4: { status: "evaluated", composite_mean: 2.442, n_valid: "NA" } },
    { respondent_type: "model", Q4: { status: "evaluated", composite_mean: 2.1, n_valid: 60 } },
  ];
  const sorted = standings(mixed, "Q4", "composite_mean", false);
  assert.deepEqual(sorted.map(x => mixed.indexOf(x.row)), [0, 1, 2]);
  assert.deepEqual(sorted.map(x => x.rank), [1, 2, 3]);
  // 即使直接传入包含独立医师的原始记录，也必须过滤隐藏且不参与排名
  const withReader = leaderboard(data.records, "reader_study", "ALL", "Q1");
  assert.equal(withReader.entries.length, 17);
  assert.equal(withReader.entries.some(e => e.row.respondent_type === "reader"), false);
});

test("两套图集逐题独立排名，新增模型只影响已评测题目", () => {
  const original = structuredClone(data);
  const skipped = { status: "not_evaluated" };
  const extra = { ...data.records[0], respondent: "Example", source: "additional",
    Q1: { ...data.records[0].Q1, accuracy: 1, correct: 1000, macro_f1: 1 },
    Q2: skipped, Q3: skipped, Q4: skipped, Q5: skipped };
  const updated = [...data.records, extra];
  for (const set of ["full", "intersection"]) {
    for (const [i, primary] of ["accuracy", "miou", "accuracy", "composite_mean", "composite_mean"].entries()) {
      const board = leaderboard(data.records, set, "ALL", "Q" + (i + 1));
      assert.equal(board.metrics[0], primary);
      assert.equal(board.entries.length, 15);
      assert.equal(board.entries.filter(e => e.rank).length, i < 3 ? 15 : 12);
      assert.equal(board.images, set === "full" ? 1000 : 947);
    }
  }
  assert.equal(leaderboard(updated, "full", "ALL", "Q1").entries[0].row, extra);
  assert.equal(leaderboard(updated, "full", "ALL", "Q2").entries.at(-1).rank, null);
  const oneTask = { ...extra, Q1: skipped, Q2: data.records[0].Q2 };
  const first = leaderboard([oneTask, ...data.records], "full", "ALL", "Q2");
  assert.equal(first.images, 1000);
  assert.equal(first.entries.filter(e => e.rank).length, 16);
  assert.deepEqual(leaderboard(updated, "intersection", "ALL", "Q1"), leaderboard(data.records, "intersection", "ALL", "Q1"));
  assert.deepEqual(data, original);
});

test("病种详情使用实际分母，仅总体展示 Macro-F1，条件指标缺失不影响全量排名", () => {
  const sample = data.records.find(r => r.image_set === "intersection" && r.Q2.conditional_miou === "NA");
  const detail = q => leaderboard(data.records, "intersection", sample.disease, q);
  assert.deepEqual(detail("Q3").metrics, ["accuracy"]);
  assert.equal(detail("Q3").images, sample.Q3.n_images);
  assert.ok(detail("Q2").entries.find(e => e.row === sample).rank);
  for (const ascending of [true, false]) {
    const board = leaderboard(data.records, "intersection", sample.disease, "Q2", "conditional_miou", ascending);
    assert.equal(board.entries.find(e => e.row === sample).rank, null);
  }
});

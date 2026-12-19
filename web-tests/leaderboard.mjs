import test from "node:test";
import assert from "node:assert/strict";
import data from "../assets/data/leaderboard.json" with { type: "json" };
import { standings, leaderboard } from "../assets/js/leaderboard.js";

test("按原值排序，并列取平均名次，缺值与临床参照不排名", () => {
  const rows = [1, 1, .123401, .123402, 0, "NA", "NE", null, 1].map((accuracy, i) => ({
    respondent_type: i === 8 ? "reader" : "model",
    Q1: { status: accuracy === null ? "not_evaluated" : "evaluated", accuracy }
  }));
  for (const ascending of [false, true]) {
    const result = standings(rows, "Q1", "accuracy", ascending);
    assert.deepEqual(result.map(x => rows.indexOf(x.row)),
      ascending ? [4, 2, 3, 0, 1, 5, 6, 7, 8] : [0, 1, 3, 2, 4, 5, 6, 7, 8]);
    assert.deepEqual(result.map(x => x.rank),
      ascending ? [1, 2, 3, 4.5, 4.5, null, null, null, null] : [1.5, 1.5, 3, 4, 5, null, null, null, null]);
  }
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

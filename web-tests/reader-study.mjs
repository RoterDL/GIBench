import test from "node:test";
import assert from "node:assert/strict";
import data from "../assets/data/leaderboard.json" with { type: "json" };
import { readerStudy } from "../assets/js/human_vs_model.js";
import { leaderboard } from "../assets/js/leaderboard.js";

const questions = ["Q1", "Q2", "Q3", "Q4", "Q5"];

test("人机对比仅展示 15 个模型与两个年资组均值并共同排名，底层仍保留 6 名独立医师", () => {
  const { records, allRecords, label } = readerStudy(data, "zh");
  const diseases = new Set(records.map(row => row.disease));
  assert.equal(diseases.size, 21);
  for (const disease of diseases) {
    const rows = records.filter(row => row.disease === disease);
    assert.equal(rows.length, 17);
    assert.equal(rows.some(row => row.respondent_type === "reader"), false);
    assert.deepEqual(rows.slice(15).map(label), ["Junior Mean", "Trainee Mean"]);
    const rawRows = allRecords.filter(row => row.disease === disease);
    assert.equal(rawRows.length, 23);
    assert.deepEqual(rawRows.slice(15).map(label), [
      "Junior 1", "Junior 2", "Junior 3", "Trainee 1", "Trainee 2", "Trainee 3",
      "Junior Mean", "Trainee Mean",
    ]);
    for (const row of rows) {
      assert.equal(row.image_set, "reader_study");
      for (const q of questions) {
        if (row.source === "additional" && ["Q4", "Q5"].includes(q)) {
          assert.deepEqual(row[q], { status: "not_evaluated" });
        } else {
          assert.equal(row[q].n_images, disease === "ALL" ? 60 : 3);
        }
      }
    }
  }
  // 核对两个年资组均值直接参与各题排名变化，并在 NA 列自动不占名次
  const q1 = leaderboard(records, "reader_study", "ALL", "Q1");
  assert.equal(q1.entries.filter(e => e.rank !== null).length, 17);
  assert.deepEqual(q1.entries.slice(0, 2).map(e => label(e.row)), ["Junior Mean", "Trainee Mean"]);
  const q5 = leaderboard(records, "reader_study", "ALL", "Q5");
  assert.equal(q5.entries.filter(e => e.rank !== null).length, 14);
  assert.equal(label(q5.entries[0].row), "gemini-3-pro");
  assert.ok(q5.entries.find(e => e.row.respondent === "Junior-Mean").rank > 5);
  const q4Rate = leaderboard(records, "reader_study", "ALL", "Q4", "valid_answer_rate");
  assert.equal(q4Rate.entries.find(e => e.row.respondent === "Junior-Mean").rank, null);
});

test("新增模型按人机图集实际参评题目排名，逐病种核对总体状态", () => {
  const extra = data.records.filter(r => r.respondent === "qwen3.5-plus")
    .map(r => ({ ...r, respondent: "Example" }));
  const view = rows => readerStudy({ ...data, records: data.records.concat(rows) }, "zh");
  assert.equal(view(extra.filter(r => r.image_set === "full")).records.length, 357);
  assert.equal(view(extra).records.length, 378);
  for (const row of extra) {
    row.Q2 = { status: "not_evaluated" };
    row.Q4 = data.records.find(r => r.respondent === "gpt-4o" &&
      r.disease === row.disease && r.image_set === row.image_set).Q4;
  }
  const { records, marks } = view(extra);
  for (const disease of new Set(records.map(r => r.disease))) {
    for (const q of questions) {
      const { entries } = leaderboard(records, "reader_study", disease, q);
      const entry = entries.find(e => e.row.respondent === "Example");
      assert.equal(entry.rank !== null, !["Q2", "Q5"].includes(q));
      assert.equal(marks(entry.row, q), "");
    }
  }
  const detail = extra.find(r => r.image_set === "reader_study" && r.disease !== "ALL");
  assert.throws(() => view(extra.filter(r => r !== detail)));
  detail.Q4 = { status: "not_evaluated" };
  assert.throws(() => view(extra));
  assert.throws(() => readerStudy({ ...data, records: data.records.filter(
    r => r.respondent !== "qwen3.5-plus" || r.image_set !== "reader_study") }, "zh"));
});

test("拒绝缺失、重复、未知临床参照及错误分母", () => {
  const row = data.records.find(r => r.respondent === "Junior-01" && r.disease !== "ALL");
  const rest = data.records.filter(r => r !== row);
  for (const records of [rest, [...data.records, row], [...rest, { ...row, respondent: "Unknown" }],
    [...rest, { ...row, Q2: { ...row.Q2, n_images: 60 } }]]) {
    assert.throws(() => readerStudy({ ...data, records }, "en"));
  }
});

test("仅论文总体主指标采用原 120 项判断，显示精度不改变标记", () => {
  const { records, marks } = readerStudy(data, "en");
  let count = 0;
  for (const row of records) {
    for (const q of questions) {
      const symbols = marks(row, q);
      if (row.disease !== "ALL" || row.source !== "paper-v1" || row.respondent_type !== "model") {
        assert.equal(symbols, "");
      } else {
        count += symbols.length;
      }
    }
  }
  assert.equal(count, 57);
  const ernie = records.find(r => r.disease === "ALL" && r.respondent === "ERNIE-4.5-Turbo-VL-32K");
  assert.deepEqual(questions.map(q => marks(ernie, q)), ["†", "*†", "†", "", ""]);
  const rounded = data.comparisons.map(c => ({ ...c, p_holm: 0.05 }));
  assert.equal(readerStudy({ ...data, comparisons: rounded }, "zh").marks(ernie, "Q1"), "†");
  assert.throws(() => readerStudy({ ...data, comparisons: data.comparisons.slice(1) }, "zh"));
});

test("切换语言保留逐有效作答统计和临床参照，只改变说明", () => {
  const en = readerStudy(data, "en");
  const zh = readerStudy(data, "zh");
  assert.deepEqual(en.records, zh.records);
  const model = en.records.find(r => r.respondent === "gpt-4o" && r.disease === "ALL");
  assert.equal(model.Q4.n_valid, 57);
  assert.equal(model.Q4.composite_mean.toFixed(6), "2.319298");
  assert.equal(model.Q4.composite_sd.toFixed(6), "0.589018");
  for (const view of [en, zh]) {
    const notes = view.notes.join(" ");
    for (const term of ["60", "gpt-5", "120", "Holm", "*", "†", "SD", "NA"]) {
      assert.ok(notes.includes(term));
    }
  }
  assert.match(en.notes.join(" "), /no lesion/);
  assert.match(en.notes.join(" "), /Post-paper/);
  assert.match(zh.notes.join(" "), /无病灶/);
  assert.match(zh.notes.join(" "), /后续新增/);
});

test("各病种及总体的组均值和组 SD 使用三名医师的个人指标", () => {
  const { allRecords } = readerStudy(data, "zh");
  for (const group of allRecords.filter(r => r.respondent_type === "group_mean")) {
    const readers = allRecords.filter(r => r.disease === group.disease && r.respondent_type === "reader" &&
      r.respondent.startsWith(group.respondent.split("-")[0]));
    assert.equal(readers.length, 3);
    for (const q of questions) {
      for (const [key, value] of Object.entries(group[q])) {
        if (typeof value !== "number" || key.endsWith("_sd")) continue;
        const values = readers.map(r => r[q][key]);
        const mean = values.reduce((a, b) => a + b) / 3;
        assert.ok(Math.abs(value - mean) < 1e-12);
        if (key.endsWith("_mean")) {
          const sd = Math.sqrt(values.reduce((s, v) => s + (v - mean) ** 2, 0) / 2);
          assert.ok(Math.abs(group[q][key.replace("_mean", "_sd")] - sd) < 1e-12);
          assert.equal(group[q].valid_answer_rate, "NA");
        }
      }
    }
  }
});

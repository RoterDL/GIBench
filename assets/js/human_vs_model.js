import { displayName } from "./i18n.js?v=20261220";

const references = [
  "Junior-01", "Junior-02", "Junior-03", "Trainee-01", "Trainee-02", "Trainee-03",
  "Junior-Mean", "Trainee-Mean",
];

export function readerStudy(data, lang) {
  const allRecords = data.records.filter(row => row.image_set === "reader_study");
  const models = allRecords.filter(row => row.disease === "ALL" && row.respondent_type === "model");
  const roster = new Map(models.map(row => [row.respondent, "model"]));
  const totals = new Map(models.map(row => [row.respondent, row]));
  const diseases = new Set(data.records.filter(r => r.image_set === "full").map(r => r.disease));
  // 人机图集是交集的固定子集。只增加全量成绩时，原人机名单仍可使用。
  const intersection = data.records.filter(r => r.image_set === "intersection" && r.disease === "ALL");
  if (intersection.some(row => totals.get(row.respondent)?.source !== row.source)) {
    throw new Error("Missing reader study model");
  }
  for (const name of references) roster.set(name, name.endsWith("-Mean") ? "group_mean" : "reader");

  const sets = new Map();
  for (const row of allRecords) {
    const { disease, respondent, respondent_type } = row;
    if (!sets.has(disease)) sets.set(disease, new Set());
    const seen = sets.get(disease);
    const total = totals.get(respondent);
    if (!diseases.has(disease) || seen.has(respondent) || roster.get(respondent) !== respondent_type ||
        (total && total.source !== row.source) ||
        (respondent_type === "group_mean" && row.n_readers !== 3)) {
      throw new Error("Invalid reader study roster");
    }
    seen.add(respondent);
    for (const q of ["Q1", "Q2", "Q3", "Q4", "Q5"]) {
      const missing = total?.source === "additional" && total[q].status === "not_evaluated";
      if (missing ? row[q].status !== "not_evaluated" :
          row[q].status !== "evaluated" || row[q].n_images !== (disease === "ALL" ? 60 : 3)) {
        throw new Error("Invalid reader study denominator");
      }
    }
  }
  if (sets.size !== 21 || [...sets.values()].some(set => set.size !== roster.size)) {
    throw new Error("Incomplete reader study");
  }
  allRecords.sort((a, b) => references.indexOf(a.respondent) - references.indexOf(b.respondent));
  // 界面仅展示模型与两个年资组均值并参与混排，保留底层 6 名独立医师用于完整性核验。
  const records = allRecords.filter(row => row.respondent_type !== "reader");

  function label(row) {
    return displayName(row);
  }

  const paper = models.filter(row => row.source === "paper-v1");
  const decisions = new Map(data.comparisons.map(c => [
    [c.model, c.question, c.seniority_group].join("|"), c.sig_holm,
  ]));
  const symbols = new Map();
  for (const row of paper) {
    for (const q of ["Q1", "Q2", "Q3", "Q4", "Q5"]) {
      const key = [row.respondent, q].join("|");
      const trainee = decisions.get(key + "|Residency Trainees");
      const junior = decisions.get(key + "|Junior Endoscopists");
      if (typeof trainee !== "boolean" || typeof junior !== "boolean") {
        throw new Error("Missing Holm decision");
      }
      symbols.set(key, (trainee ? "*" : "") + (junior ? "†" : ""));
    }
  }
  if (paper.length !== 12 || data.comparisons.length !== 120) {
    throw new Error("Invalid primary comparison family");
  }

  function marks(row, question) {
    if (row.image_set !== "reader_study" || row.disease !== "ALL" ||
        row.respondent_type !== "model" || row.source !== "paper-v1") return "";
    return symbols.get([row.respondent, question].join("|")) ?? "";
  }

  const notes = lang === "zh" ? [
    "所有参与者使用同一批 60 张图像，每病种 3 张。模型与两个年资组均值（各为组内 3 名医师个人指标的算术平均）同榜参与排名；6 名独立医师明细见 paper-v1 汇总表。",
    "Q2 模型可答无病灶，医师必须拖框。全量 mIoU 包含未给出框的图像，条件 mIoU 仅计可解析框，含零重叠框，因此分母可能不同。",
    "Q4、Q5 由 gpt-5 依据参考文本非盲评分，未看原图。模型均分和 SD 按逐条有效作答计算，组 SD 按 3 名医师的个人均分计算。医师组有效作答率、有效作答数及 Q2 可解析框数为 NA，按这些列排序时不参与排名。",
    "* 表示与 Trainee Mean 差异显著，† 表示与 Junior Mean 差异显著。仅论文 12 个模型的总体主指标参与 120 项同图配对比较，病种等权，Holm 校正后 P < 0.05。后续新增模型仅作描述性比较。",
  ] : [
    "All participants used the same 60 images, 3 per disease. Models rank together with 2 seniority-group means (each averaging 3 readers' individual metrics). Individual reader scores are archived in paper-v1.",
    "Q2 models may report no lesion. Readers must draw a box. Overall mIoU includes images without boxes. Conditional mIoU uses only parsable boxes, including zero overlaps, so denominators may differ.",
    "For Q4 and Q5, gpt-5 scored responses against reference text without blinding or images. Model means and SD use individual valid responses. Group SD uses the 3 readers' means. Group valid response rates, valid counts and Q2 box counts are NA and do not rank when sorting by those columns.",
    "* indicates a significant difference from Trainee Mean and † from Junior Mean. The 120 paired comparisons weight diseases equally and cover only overall primary metrics for the 12 paper models (Holm-adjusted P < 0.05). Post-paper models are descriptive only.",
  ];
  return { records, allRecords, notes, label, marks };
}

const references = [
  "Junior-01", "Junior-02", "Junior-03", "Trainee-01", "Trainee-02", "Trainee-03",
  "Junior-Mean", "Trainee-Mean",
];

export function readerStudy(data, lang) {
  const records = data.records.filter(row => row.image_set === "reader_study");
  const models = records.filter(row => row.disease === "ALL" && row.respondent_type === "model");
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
  for (const row of records) {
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
  records.sort((a, b) => references.indexOf(a.respondent) - references.indexOf(b.respondent));

  function label(row) {
    return row.respondent_type === "model" ? row.respondent : row.respondent.replace(/-0?/, " ");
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
    "所有参与者使用同一批 60 张图像，每病种 3 张。仅模型排名。年资组均值为组内 3 名医师个人指标的算术平均。",
    "Q2 模型可答无病灶，医师必须拖框。全量 mIoU 包含未给出框的图像，条件 mIoU 仅计可解析框，含零重叠框，因此分母可能不同。",
    "Q4、Q5 由 gpt-5 依据参考文本非盲评分，未看原图。各题均分和 SD 按逐条有效作答计算，组 SD 按 3 名医师的个人均分计算。医师有效作答率为 NA。",
    "* 表示与 Trainee Mean 差异显著，† 表示与 Junior Mean 差异显著。仅论文 12 个模型的总体主指标参与 120 项同图配对比较，病种等权，Holm 校正后 P < 0.05。扩展模型仅作描述性比较。",
  ] : [
    "All participants used the same 60 images, 3 per disease. Only models are ranked. Group means average the individual metrics of 3 readers.",
    "Q2 models may report no lesion. Readers must draw a box. Overall mIoU includes images without boxes. Conditional mIoU uses only parsable boxes, including zero overlaps, so denominators may differ.",
    "For Q4 and Q5, gpt-5 scored responses against reference text without blinding or images. Each task’s mean and SD use individual valid responses. Group SD uses the 3 readers’ means. Reader valid response rates are NA.",
    "* indicates a significant difference from Trainee Mean and † from Junior Mean. The 120 paired comparisons weight diseases equally and cover only overall primary metrics for the 12 study models (Holm-adjusted P < 0.05). Additional models are descriptive only.",
  ];
  return { records, notes, label, marks };
}

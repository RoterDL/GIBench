export function standings(rows, question, metric, ascending = false) {
  const ranked = [], missing = [], clinical = [];
  for (const row of rows) {
    const score = row[question][metric];
    const entry = { row, rank: null };
    if (row.respondent_type !== "model") clinical.push(entry);
    else if (row[question].status === "evaluated" && Number.isFinite(score)) ranked.push(entry);
    else missing.push(entry);
  }
  const value = entry => {
    const score = entry.row[question];
    if (metric !== "composite_mean") return score[metric];
    // 每条有效作答有五个整数评分，先还原总分，消除两次平均的尾差。
    const count = 5 * score.n_valid;
    return Math.round(score.composite_mean * count) / count;
  };
  ranked.sort((a, b) => (ascending ? 1 : -1) * (value(a) - value(b)));
  for (let i = 0; i < ranked.length;) {
    let end = i + 1;
    while (end < ranked.length && value(ranked[end]) === value(ranked[i])) end++;
    const rank = (i + 1 + end) / 2;
    while (i < end) ranked[i++].rank = rank;
  }
  return ranked.concat(missing, clinical);
}

export function leaderboard(records, set, disease, question, sort, ascending) {
  const rows = records.filter(row => row.image_set === set && row.disease === disease);
  let metrics = disease === "ALL" ? ["accuracy", "macro_f1"] : ["accuracy"];
  if (question === "Q2") {
    metrics = ["miou", "parsable_box_rate", "recall_50", "recall_75", "conditional_miou", "n_parsable"];
  } else if (question === "Q4" || question === "Q5") {
    metrics = ["composite_mean", "valid_answer_rate", "n_valid", "dim1_mean", "dim2_mean",
      "dim3_mean", "dim4_mean", "dim5_mean"];
  }
  const metric = sort ?? metrics[0];
  const images = rows.find(row => row[question].status === "evaluated")[question].n_images;
  return { metrics, metric, images,
    entries: standings(rows, question, metric, ascending) };
}

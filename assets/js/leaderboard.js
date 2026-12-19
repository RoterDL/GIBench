export function standings(rows, question, metric, ascending = false) {
  const ranked = [], missing = [], clinical = [];
  for (const row of rows) {
    const score = row[question][metric];
    const entry = { row, rank: null };
    if (row.respondent_type !== "model") clinical.push(entry);
    else if (row[question].status === "evaluated" && Number.isFinite(score)) ranked.push(entry);
    else missing.push(entry);
  }
  const value = entry => entry.row[question][metric];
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
  return { metrics, metric, images: rows[0].Q1.n_images,
    entries: standings(rows, question, metric, ascending) };
}

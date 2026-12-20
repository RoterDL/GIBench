import { displayName, respondentGroup } from "./i18n.js?v=20261220";

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function axisConfig(metric, images) {
  if (metric.endsWith("_mean")) {
    return { max: 5, ticks: ["0", "1", "2", "3", "4", "5"] };
  }
  if (metric.startsWith("n_")) {
    const max = Math.max(1, images);
    const mid = Math.round(max / 2);
    return { max, ticks: ["0", mid.toLocaleString("en-US"), max.toLocaleString("en-US")] };
  }
  return { max: 1, ticks: ["0%", "25%", "50%", "75%", "100%"] };
}

function addWhisker(plot, low, high) {
  const whisker = el("div", "chart-whisker");
  whisker.style.left = `${(low * 100).toFixed(3)}%`;
  whisker.style.width = `${((high - low) * 100).toFixed(3)}%`;
  plot.append(whisker);
}

function intervalNote(metric, study, images, tr) {
  if (study && images === 3) {
    return tr(
      "With only 3 images per disease, we omit 95% confidence intervals for individual diseases.",
      "人机对比每个病种仅有 3 张图像，单病种不显示 95% 置信区间。"
    );
  }
  let note = tr(
    "Error bars and brackets show 95% confidence intervals for leaderboard scores where estimable. We drew 5,000 bootstrap samples of images with replacement within each disease.",
    "误差棒和方括号表示榜单得分的 95% 置信区间（CI）。在各病种内按图像有放回抽样 5,000 次（Bootstrap），无法估计的区间不显示。"
  );
  if (metric === "conditional_miou") {
    note += tr(
      " For conditional mIoU, we exclude resamples with no parsable boxes.",
      "条件 mIoU 仅纳入至少有一个可解析框的重抽样结果。"
    );
  }
  if (study) {
    note += tr(
      " We keep the same readers and draw the same images for all participants in each resample. Significance marks refer to paired model-reader differences.",
      "医师人选固定，每次重抽样时所有答题者使用同一批图像。显著性标记针对人机配对差值。"
    );
  }
  return note;
}

function buildRow(entry, ctx) {
  const { q, metric, max, format, study, isPrimary, tr, index } = ctx;
  const { row } = entry;
  const scores = row[q];
  const value = scores[metric];
  const group = respondentGroup(row);
  const labelText = study ? study.label(row) : displayName(row);

  const item = el("div", "chart-row");
  if (row.respondent_type === "group_mean") item.classList.add("is-group-mean");
  item.dataset.category = group;

  const nameBox = el("div", "chart-name");
  const dot = el("span", "chart-dot");
  dot.dataset.category = group;
  dot.setAttribute?.("aria-hidden", "true");
  const nameText = el("span", "chart-name-text", labelText);
  nameText.title = (row.respondent_type === "model" && labelText !== row.respondent)
    ? `${labelText} (${row.respondent})`
    : labelText;
  nameBox.append(dot, nameText);
  if (row.source === "additional") {
    nameBox.append(el("span", "inline-tag inline-tag--postpaper", tr("Post-paper", "后续新增")));
  }

  const plot = el("div", "chart-plot");
  const ratio = Math.max(0, Math.min(1, value / max));
  const fill = el("div", "chart-bar");
  fill.style.setProperty("--bar-ratio", String(ratio));
  fill.style.setProperty("--bar-delay", `${Math.min(index, 24) * 16}ms`);
  fill.dataset.category = group;
  plot.append(fill);

  const valBox = el("div", "chart-value");
  valBox.append(document.createTextNode(format(metric, value)));
  if (isPrimary && study) {
    const sig = study.marks(row, q);
    if (sig) valBox.append(el("sup", "sig-mark", sig));
  }
  const ci = scores[metric + "_ci"];
  const sdValue = metric.endsWith("_mean") ? scores[metric.replace("_mean", "_sd")] : null;
  if (Array.isArray(ci) && ci.length === 2 && ci.every(Number.isFinite) && ci[0] < ci[1]) {
    addWhisker(plot, ci[0], ci[1]);
    valBox.append(el("span", "chart-ci", `[${format(metric, ci[0])}, ${format(metric, ci[1])}]`));
  } else if (Number.isFinite(sdValue)) {
    addWhisker(plot, Math.max(0, (value - sdValue) / max), Math.min(1, (value + sdValue) / max));
    valBox.append(el("span", "chart-sd", ` (±${sdValue.toFixed(2)})`));
  }

  item.append(nameBox, plot, valBox);
  return item;
}

export function renderBarChart(container, board, options) {
  const { q, study, format, tr, metricLabel, scopeLabel } = options;
  const { entries, metrics, metric, images } = board;
  const { max, ticks } = axisConfig(metric, images);
  const isPrimary = metric === metrics[0];

  container.replaceChildren();

  const meta = el("div", "chart-meta");
  meta.append(
    el("span", "chart-metric-pill", metricLabel),
    el("span", "chart-scope-text", scopeLabel)
  );
  container.append(meta);

  const plotted = [];
  const omitted = [];
  for (const entry of entries) {
    const scores = entry.row[q];
    if (scores.status === "evaluated" && Number.isFinite(scores[metric])) {
      plotted.push(entry);
    } else {
      const reason = scores.status === "not_evaluated"
        ? tr("Not evaluated", "未评测")
        : String(scores[metric]);
      omitted.push({
        label: study ? study.label(entry.row) : displayName(entry.row),
        reason
      });
    }
  }

  if (plotted.length === 0) {
    container.append(el("p", "chart-empty", tr(
      "No numeric scores available to plot for this selection.",
      "当前筛选条件下暂无可绘图的数值指标。"
    )));
    return;
  }

  if (metric.endsWith("_mean")) {
    meta.append(el("span", "chart-note", tr(
      "Error bars show ±1 standard deviation (SD).",
      "误差棒表示均分 ±1 个标准差（SD）。"
    )));
  } else if (plotted.some(entry => metric + "_ci" in entry.row[q])) {
    meta.append(el("span", "chart-note", intervalNote(metric, study, images, tr)));
  }

  const canvas = el("div", "chart-canvas");
  canvas.style.setProperty("--grid-cols", String(ticks.length - 1));

  // 顶部刻度标尺，按精确百分比定位，与纵向参照线像素对齐
  const axisRow = el("div", "chart-axis-row");
  axisRow.append(el("div", "chart-axis-spacer"));
  const axisTicks = el("div", "chart-axis-ticks");
  const spanCount = Math.max(1, ticks.length - 1);
  ticks.forEach((tick, i) => {
    const label = el("span", "chart-tick", tick);
    label.style.left = `${(i / spanCount) * 100}%`;
    if (i === 0) label.classList.add("is-first");
    else if (i === spanCount) label.classList.add("is-last");
    axisTicks.append(label);
  });
  axisRow.append(axisTicks, el("div", "chart-axis-spacer"));
  canvas.append(axisRow);

  plotted.forEach((entry, index) => {
    canvas.append(buildRow(entry, { q, metric, max, format, study, isPrimary, tr, index }));
  });

  container.append(canvas);

  if (omitted.length > 0) {
    const foot = el("div", "chart-omitted");
    const heading = el("span", "chart-omitted-title", tr("Not plotted: ", "未绘图条目："));
    const summary = omitted.map(item => `${item.label} (${item.reason})`).join(", ");
    foot.append(heading, document.createTextNode(summary));
    container.append(foot);
  }
}

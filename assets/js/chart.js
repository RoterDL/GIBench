import { respondentGroup } from "./i18n.js";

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

function buildRow(entry, ctx) {
  const { q, metric, max, format, study, isPrimary, tr, index } = ctx;
  const { row } = entry;
  const scores = row[q];
  const value = scores[metric];
  const group = respondentGroup(row);
  const labelText = study ? study.label(row) : row.respondent;

  const item = el("div", "chart-row");
  if (row.respondent_type === "group_mean") item.classList.add("is-group-mean");
  item.dataset.category = group;

  const nameBox = el("div", "chart-name");
  const nameText = el("span", "chart-name-text", labelText);
  nameText.title = labelText;
  nameBox.append(nameText);
  if (row.source === "additional") {
    nameBox.append(el("span", "inline-tag inline-tag--additional", tr("Additional", "扩展")));
  }

  const plot = el("div", "chart-plot");
  const ratio = Math.max(0, Math.min(1, value / max));
  const fill = el("div", "chart-bar");
  fill.style.setProperty("--bar-ratio", String(ratio));
  fill.style.setProperty("--bar-delay", `${Math.min(index, 24) * 16}ms`);
  fill.dataset.category = group;
  plot.append(fill);

  let sdValue = null;
  if (metric.endsWith("_mean")) {
    const sdKey = metric.replace("_mean", "_sd");
    if (Number.isFinite(scores[sdKey])) {
      sdValue = scores[sdKey];
      const low = Math.max(0, Math.min(1, (value - sdValue) / max));
      const high = Math.max(0, Math.min(1, (value + sdValue) / max));
      const whisker = el("div", "chart-whisker");
      whisker.style.left = `${(low * 100).toFixed(3)}%`;
      whisker.style.width = `${Math.max(0, (high - low) * 100).toFixed(3)}%`;
      plot.append(whisker);
    }
  }

  const valBox = el("div", "chart-value");
  valBox.append(document.createTextNode(format(metric, value)));
  if (isPrimary && study) {
    const sig = study.marks(row, q);
    if (sig) valBox.append(el("sup", "sig-mark", sig));
  }
  if (sdValue !== null) {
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
        label: study ? study.label(entry.row) : entry.row.respondent,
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

  let splitShown = false;
  plotted.forEach((entry, index) => {
    if (!splitShown && entry.row.respondent_type !== "model") {
      splitShown = true;
      canvas.append(el("div", "chart-divider", tr("Clinical reference", "临床参照")));
    }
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

import { leaderboard } from "./leaderboard.js?v=20261220";
import { diseases, displayName, groupLabels, groupTagLabels, labels, respondentGroup } from "./i18n.js?v=20261220";
import { renderBarChart } from "./chart.js?v=20261220";

const QUESTIONS = ["Q1", "Q2", "Q3", "Q4", "Q5"];
const get = id => document.getElementById(id);
const question = get("question");
const disease = get("disease");
const table = document.querySelector("table");
const sets = document.querySelectorAll("nav button");
const taskTabs = get("task-tabs");

let lang = "en";
let set = "full";
let sort;
let ascending = false;
let data;
let readerStudy;

const tr = (en, zh) => (lang === "zh" ? zh : en);
const t = key => tr(...labels[key]);

function syncThemeControl() {
  const toggle = get("theme-toggle");
  if (!toggle) return;
  const dark = document.documentElement.dataset.theme === "dark";
  toggle.setAttribute("aria-pressed", String(dark));
  toggle.setAttribute("aria-label", dark
    ? tr("Switch to light theme", "切换至浅色模式")
    : tr("Switch to dark theme", "切换至深色模式"));
}

function initTheme() {
  const toggle = get("theme-toggle");
  syncThemeControl();
  if (!toggle) return;
  toggle.onclick = () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("gibench-theme", next); } catch {}
    syncThemeControl();
  };
}

function buildTaskTabs() {
  taskTabs.replaceChildren();
  for (const q of QUESTIONS) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "task-tab";
    btn.role = "tab";
    btn.dataset.question = q;
    btn.setAttribute("aria-selected", String(question.value === q));
    const code = document.createElement("span");
    code.className = "task-code";
    code.textContent = q;
    const name = document.createElement("span");
    name.className = "task-name";
    name.textContent = t(q);
    btn.append(code, name);
    btn.onclick = () => {
      if (question.value === q) return;
      question.value = q;
      sort = undefined;
      ascending = false;
      changeView();
    };
    taskTabs.append(btn);
  }
}

function syncTaskTabs() {
  for (const btn of taskTabs.querySelectorAll(".task-tab")) {
    const active = btn.dataset.question === question.value;
    btn.setAttribute("aria-selected", String(active));
    btn.classList.toggle("is-active", active);
  }
}

function translate() {
  document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
  document.title = "GI-Bench | " + t("title");
  for (const key of Object.keys(labels)) {
    if (key === "full" || key === "intersection" || key === "reader_study") continue;
    const node = get(key);
    if (node) node.textContent = t(key);
  }
  for (const button of sets) {
    const nameEl = button.querySelector(".set-name");
    if (nameEl) nameEl.textContent = t(button.value);
    else button.textContent = t(button.value);
  }
  for (const option of question.options) {
    option.text = `${option.value} - ${t(option.value)}`;
  }
  for (const btn of taskTabs.querySelectorAll(".task-tab")) {
    const nameEl = btn.querySelector(".task-name");
    if (nameEl) nameEl.textContent = t(btn.dataset.question);
  }
  for (const option of disease.options) {
    const name = option.value;
    option.text = name === "ALL"
      ? t(name)
      : tr(name.slice(0, 2) + ". " + diseases[Number(name.slice(0, 2)) - 1], name);
  }
  const models = data.records.filter(r => r.image_set === "full" && r.disease === "ALL");
  const extra = models.filter(r => r.source === "additional").length;
  const studyCount = models.length - extra;
  get("stat-models-value").textContent = String(models.length);
  get("statModelsSub").textContent = tr(
    `${studyCount} paper models + ${extra} post-paper models`,
    `${studyCount} 论文模型 + ${extra} 后续新增`
  );
  get("overview").textContent = tr(
    `1,000 endoscopy images across 20 diseases, benchmarking ${studyCount} paper models and ${extra} post-paper models.`,
    `覆盖 20 个病种、1,000 张内镜图像，统一评测 ${studyCount} 个论文模型与 ${extra} 个后续新增模型。`
  );
  syncThemeControl();
}

function cell(parent, tag, text) {
  const element = document.createElement(tag);
  element.textContent = text;
  parent.append(element);
  return element;
}

function format(key, value) {
  if (!Number.isFinite(value) || key.startsWith("n_")) return String(value);
  if (key.endsWith("_mean") || key.endsWith("_sd")) return value.toFixed(3);
  return (100 * value).toFixed(2) + "%";
}

function drawLegend(entries, isReaderStudy) {
  const legend = get("legend");
  legend.replaceChildren();
  const present = new Set(entries.map(e => respondentGroup(e.row)));
  const modelKeys = ["commercial", "opensource", "medical-opensource"];
  if (present.has("other")) modelKeys.push("other");
  const groups = isReaderStudy ? [...modelKeys, "|", "junior", "trainee"] : modelKeys;

  const title = document.createElement("span");
  title.className = "legend-title";
  title.textContent = t("legendTitle");
  legend.append(title);

  for (const key of groups) {
    if (key === "|") {
      const sep = document.createElement("span");
      sep.className = "legend-sep";
      sep.setAttribute("aria-hidden", "true");
      legend.append(sep);
      continue;
    }
    const item = document.createElement("span");
    item.className = "legend-item";
    const swatch = document.createElement("span");
    swatch.className = "legend-swatch";
    swatch.dataset.category = key;
    swatch.setAttribute("aria-hidden", "true");
    const label = document.createElement("span");
    label.textContent = tr(...groupLabels[key]);
    item.append(swatch, label);
    legend.append(item);
  }
}

function draw(board, study) {
  const { entries, metrics, metric } = board;
  const q = question.value;

  const bestByMetric = new Map();
  for (const key of metrics) {
    if (key.startsWith("n_")) continue;
    let best = -Infinity;
    for (const { row } of entries) {
      if (row[q].status !== "evaluated") continue;
      const v = row[q][key];
      if (Number.isFinite(v) && v > best) best = v;
    }
    if (best > -Infinity) bestByMetric.set(key, best);
  }

  const head = table.createTHead().insertRow();
  cell(head, "th", tr("Rank", "名次"));
  cell(head, "th", study ? tr("Respondent", "答题者") : tr("Model", "模型"));
  for (const key of metrics) {
    const th = cell(head, "th", "");
    const active = key === metric;
    if (active) th.setAttribute("aria-sort", ascending ? "ascending" : "descending");
    const arrow = active ? (ascending ? " ↑" : " ↓") : " ↕";
    const button = cell(th, "button", t(key) + arrow);
    button.type = "button";
    button.onclick = () => {
      ascending = active && !ascending;
      sort = key;
      render();
      table.querySelector("[aria-sort] button")?.focus({ preventScroll: true });
    };
  }

  const body = table.createTBody();
  for (const { row, rank } of entries) {
    const line = body.insertRow();
    const group = respondentGroup(row);
    if (row.respondent_type === "group_mean") line.classList.add("group-mean-row");

    const rankCell = cell(line, "td", "");
    rankCell.className = "rank-cell";
    if (rank !== null) {
      const badge = cell(rankCell, "span", String(rank));
      badge.className = rank <= 3 ? "rank-badge is-top" : "rank-badge";
    }

    // 保持 firstChild 为纯文本节点，确保单元格结构稳定且兼容自动化校验
    const labelText = study ? study.label(row) : displayName(row);
    const name = cell(line, "th", labelText);
    name.scope = "row";
    name.dataset.category = group;
    if (row.respondent_type === "model" && labelText !== row.respondent) {
      name.title = `${labelText} (${row.respondent})`;
    }
    const groupTag = cell(name, "small", tr(...groupTagLabels[group]));
    groupTag.className = "row-tag row-tag--group";
    groupTag.dataset.category = group;
    if (row.source === "additional") {
      const extraTag = cell(name, "small", tr("Post-paper", "后续新增"));
      extraTag.className = "row-tag row-tag--postpaper";
    }

    const scores = row[q];
    if (scores.status === "not_evaluated") {
      const empty = cell(line, "td", tr("Not evaluated", "未评测"));
      empty.colSpan = metrics.length;
      empty.className = "cell-unrated";
      continue;
    }
    for (const key of metrics) {
      const val = scores[key];
      const td = cell(line, "td", format(key, val));
      if (key === metric) td.classList.add("selected");
      if (Number.isFinite(val) && bestByMetric.get(key) === val) {
        td.classList.add("is-max");
      }
      if (key === metrics[0] && study) {
        const mark = study.marks(row, q);
        if (mark) cell(td, "sup", mark);
      }
      if (key.endsWith("_mean")) {
        const sd = key.replace("_mean", "_sd");
        cell(td, "small", "SD " + format(sd, scores[sd]));
      }
    }
  }
}

function render() {
  for (const button of sets) button.setAttribute("aria-pressed", String(button.value === set));
  syncTaskTabs();
  table.replaceChildren();
  get("notes").replaceChildren();
  get("scope").textContent = {
    full: tr("Primary analysis, 50 images per disease.", "主分析，每个病种 50 张图像。"),
    intersection: tr(
      "The fixed intersection excludes only images with explicit API errors on any task for the 12 study models. Empty responses and text refusals may remain.",
      "固定交集仅排除 12 个研究模型在任一题出现显式 API 错误的图像，仍可能包含空回复或文字拒答。"
    ),
    reader_study: tr(
      "Same 60 images (3 per disease). Models rank alongside 2 reader group means (3 junior + 3 trainee).",
      "同一批 60 张图像（每病种 3 张）。模型与 2 个年资组均值（3 低年资 + 3 培训医师）同榜排名。"
    )
  }[set];

  const q = question.value;
  const study = set === "reader_study" ? readerStudy(data, lang) : null;
  const board = leaderboard(study?.records ?? data.records, set, disease.value, q, sort, ascending);
  const rankedEntries = board.entries.filter(e => e.rank !== null);
  const count = rankedEntries.length;
  const groupCount = rankedEntries.filter(e => e.row.respondent_type === "group_mean").length;
  const modelCount = count - groupCount;
  const n = board.images.toLocaleString("en-US");
  get("summary").textContent = study && groupCount > 0
    ? tr(
      `${n} images, ${count} ranked (${modelCount} models + ${groupCount} reader groups)`,
      `${n} 张图像，${count} 项参与排名（${modelCount} 模型 + ${groupCount} 医师组）`
    )
    : tr(
      `${n} images, ${count} models ranked`,
      `${n} 张图像，${count} 个模型参与排名`
    );

  drawLegend(board.entries, Boolean(study));
  draw(board, study);

  const diseaseOption = disease.options[disease.selectedIndex];
  const scopeLabel = `${t(set)} / ${q} ${t(q)} / ${diseaseOption ? diseaseOption.text : disease.value}`;
  renderBarChart(get("bar-chart"), board, {
    q,
    study,
    format,
    tr,
    metricLabel: t(board.metric),
    scopeLabel
  });

  let explanation = tr(
    "Accuracy counts invalid answers as errors. Macro-F1 averages classes with reference cases.",
    "准确率将无效作答计错。Macro-F1 对有参考病例的类别取平均。"
  );
  if (q === "Q3" && disease.value !== "ALL") {
    explanation = tr("Diagnostic accuracy here is recall for this disease.", "该病种的诊断准确率即该类别召回率。");
  }
  if (q === "Q2") {
    explanation = tr(
      "Models use the first parsable box. Overall mIoU and recall use all images, scoring missing boxes as zero. Conditional mIoU includes all parsable boxes, even with zero overlap.",
      "模型取首个可解析框。全量 mIoU 和召回率以所选全部图像为分母，无框计零。条件 mIoU 包括所有可解析框，即使重叠为零。"
    );
  }
  if (q === "Q4" || q === "Q5") {
    explanation = tr(
      "Valid answer rate uses all images. Means and SD use valid answers only. Each composite averages five ratings from 1 to 5.",
      "有效作答率以全部图像为分母。均分和标准差（SD）仅统计有效作答。每条综合分取五维评分（1-5 分）的均值。"
    );
  }
  const tailNote = tr(
    "Sort by a column to rank unrounded values. Ties share the average rank. NA = not applicable. NE = not estimable.",
    "点击表头按未舍入值排序，并列取平均名次。NA 表示不适用，NE 表示无法估计。"
  );
  for (const note of [explanation, ...(study?.notes ?? []), tailNote]) {
    cell(get("notes"), "p", note);
  }
}

async function changeView() {
  get("scroll").scrollTo(0, 0);
  try {
    if (set === "reader_study" && !readerStudy) {
      table.replaceChildren();
      get("notes").replaceChildren();
      get("bar-chart").replaceChildren();
      get("scope").textContent = "";
      get("summary").textContent = tr("Loading...", "加载中...");
      for (const button of sets) button.setAttribute("aria-pressed", String(button.value === set));
      readerStudy = (await import("./human_vs_model.js?v=20261220")).readerStudy;
      if (set !== "reader_study") return;
    }
    render();
  } catch (error) {
    if (set === "reader_study") {
      table.replaceChildren();
      get("bar-chart").replaceChildren();
      get("summary").textContent = tr("Reader study unavailable", "人机对比暂不可用");
    }
    console.error(error);
  }
}

initTheme();

try {
  const response = await fetch("./assets/data/leaderboard.json");
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  data = await response.json();
  for (const q of QUESTIONS) question.add(new Option(q, q));
  for (const d of new Set(data.records.map(row => row.disease))) disease.add(new Option(d, d));
  disease.value = "ALL";
  buildTaskTabs();
  translate();
  get("skeleton")?.remove();
  render();
  for (const button of sets) {
    button.onclick = () => {
      if (set === button.value) return;
      set = button.value;
      changeView();
    };
  }
  disease.onchange = question.onchange = () => {
    sort = undefined;
    ascending = false;
    changeView();
  };
  get("language").onclick = () => {
    lang = tr("zh", "en");
    translate();
    changeView();
  };
} catch (error) {
  get("skeleton")?.remove();
  get("summary").textContent = "Leaderboard unavailable / 榜单暂不可用";
  get("summary").classList.add("is-error");
  console.error(error);
}

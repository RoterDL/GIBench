import { leaderboard } from "./leaderboard.js";
import { diseases, labels } from "./i18n.js";

const get = id => document.getElementById(id);
const question = get("question"), disease = get("disease");
const table = document.querySelector("table");
const sets = document.querySelectorAll("nav button");
let lang = "en", set = "full", sort, ascending = false;
let data, readerStudy;
const tr = (en, zh) => lang === "zh" ? zh : en;
const t = key => tr(...labels[key]);

function translate() {
  document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
  document.title = "GI-Bench · " + t("title");
  for (const key of Object.keys(labels)) {
    if (get(key)) get(key).textContent = t(key);
  }
  get("guide").href = lang === "zh" ? "PAPER_CN.md" : "PAPER.md";
  for (const button of sets) button.textContent = t(button.value);
  for (const option of question.options) option.text = option.value + " · " + t(option.value);
  for (const option of disease.options) {
    const name = option.value;
    option.text = name === "ALL" ? t(name) : tr(name.slice(0, 2) + ". " + diseases[Number(name.slice(0, 2)) - 1], name);
  }
  const models = data.records.filter(r => r.image_set === "full" && r.disease === "ALL");
  const extra = models.filter(r => r.source === "additional").length;
  const study = models.length - extra;
  get("overview").textContent = tr(
    `1,000 images across 20 diseases · ${study} study models and ${extra} additional models`,
    `1,000 张图像，20 个病种 · ${study} 个研究模型与 ${extra} 个扩展模型`);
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

function draw(board, study) {
  const { entries, metrics, metric } = board;
  const q = question.value;
  const head = table.createTHead().insertRow();
  cell(head, "th", tr("Rank", "名次"));
  cell(head, "th", tr("Model", "模型"));
  for (const key of metrics) {
    const th = cell(head, "th", "");
    const active = key === metric;
    if (active) th.setAttribute("aria-sort", ascending ? "ascending" : "descending");
    const button = cell(th, "button", t(key) + (active ? ascending ? " ↑" : " ↓" : " ↕"));
    button.onclick = () => {
      ascending = active && !ascending;
      sort = key;
      render();
      table.querySelector("[aria-sort] button").focus({ preventScroll: true });
    };
  }
  const body = table.createTBody();
  let clinical = false;
  for (const { row, rank } of entries) {
    const line = body.insertRow();
    if (!clinical && row.respondent_type !== "model") {
      clinical = true;
      line.className = "reference";
    }
    cell(line, "td", rank ?? "");
    const name = cell(line, "th", study ? study.label(row) : row.respondent);
    name.scope = "row";
    if (clinical) cell(name, "small", tr("Clinical reference", "临床参照"));
    else if (row.source === "additional") cell(name, "small", tr("Additional", "扩展模型"));
    const scores = row[q];
    if (scores.status === "not_evaluated") {
      cell(line, "td", tr("Not evaluated", "未评测")).colSpan = metrics.length;
      continue;
    }
    for (const key of metrics) {
      const td = cell(line, "td", format(key, scores[key]));
      if (key === metric) td.className = "selected";
      if (key === metrics[0] && study) cell(td, "sup", study.marks(row, q));
      if (key.endsWith("_mean")) {
        const sd = key.replace("_mean", "_sd");
        cell(td, "small", "SD " + format(sd, scores[sd]));
      }
    }
  }
}

function render() {
  for (const button of sets) button.setAttribute("aria-pressed", button.value === set);
  table.replaceChildren();
  get("notes").replaceChildren();
  get("scope").textContent = {
    full: tr("Primary analysis · 50 images per disease.", "主分析 · 每个病种 50 张图像。"),
    intersection: tr(
      "The fixed intersection excludes only images with explicit API errors on any task for the 12 study models. Empty responses and text refusals may remain.",
      "固定交集仅排除 12 个研究模型在任一题出现显式 API 错误的图像，仍可能包含空回复或文字拒答。"),
    reader_study: tr("Same 60 images for models and six readers · 3 per disease.", "模型和 6 名对照医师使用同一批 60 张图像，每病种 3 张。")
  }[set];
  const q = question.value;
  const study = set === "reader_study" ? readerStudy(data, lang) : null;
  const board = leaderboard(study?.records ?? data.records, set, disease.value, q, sort, ascending);
  const count = board.entries.filter(e => e.rank !== null).length;
  const n = board.images.toLocaleString("en-US");
  get("summary").textContent = tr(`${n} images · ${count} models ranked`, `${n} 张图像 · ${count} 个模型参与排名`);
  draw(board, study);
  let explanation = tr("Accuracy counts invalid answers as errors. Macro-F1 averages classes with reference cases.",
    "准确率将无效作答计错。Macro-F1 对有参考病例的类别取平均。");
  if (q === "Q3" && disease.value !== "ALL") explanation = tr("Diagnostic accuracy here is recall for this disease.", "该病种的诊断准确率即该类别召回率。");
  if (q === "Q2") explanation = tr(
    "Models use the first parsable box. Overall mIoU and recall use all images, scoring missing boxes as zero. Conditional mIoU includes all parsable boxes, even with zero overlap.",
    "模型取首个可解析框。全量 mIoU 和召回率以所选全部图像为分母，无框计零。条件 mIoU 包括所有可解析框，即使重叠为零。");
  if (q === "Q4" || q === "Q5") explanation = tr(
    "Valid answer rate uses all images. Means and SD use valid answers only. Each composite averages five ratings from 1 to 5.",
    "有效作答率以全部图像为分母。均分和标准差（SD）仅统计有效作答。每条综合分取五维评分（1–5 分）的均值。");
  for (const note of [explanation, ...(study?.notes ?? []), tr(
    "Sort by a column to rank unrounded values. Ties share the average rank. NA = not applicable. NE = not estimable.",
    "点击表头按未舍入值排序，并列取平均名次。NA 表示不适用，NE 表示无法估计。")]) {
    cell(get("notes"), "p", note);
  }
}

async function changeView() {
  get("scroll").scrollTo(0, 0);
  try {
    if (set === "reader_study" && !readerStudy) {
      table.replaceChildren();
      get("notes").replaceChildren();
      get("scope").textContent = "";
      get("summary").textContent = tr("Loading…", "加载中…");
      for (const button of sets) button.setAttribute("aria-pressed", button.value === set);
      readerStudy = (await import("./human_vs_model.js")).readerStudy;
      if (set !== "reader_study") return;
    }
    render();
  } catch (error) {
    if (set === "reader_study") {
      table.replaceChildren();
      get("summary").textContent = tr("Reader study unavailable", "人机对比暂不可用");
    }
    console.error(error);
  }
}

try {
  const response = await fetch("./assets/data/leaderboard.json");
  data = await response.json();
  for (const q of ["Q1", "Q2", "Q3", "Q4", "Q5"]) question.add(new Option(q, q));
  for (const d of new Set(data.records.map(row => row.disease))) disease.add(new Option(d, d));
  disease.value = "ALL";
  translate();
  render();
  for (const button of sets) button.onclick = () => {
    set = button.value;
    changeView();
  };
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
  get("summary").textContent = "Leaderboard unavailable · 榜单暂不可用";
  console.error(error);
}

export const diseases = [
  "Esophageal varices", "Reflux esophagitis", "Barrett esophagus",
  "Esophageal submucosal tumor", "Esophageal foreign body", "Early esophageal neoplasia",
  "Advanced esophageal neoplasia", "Gastric fundal varices", "Benign gastric polyp",
  "Early gastric cancer", "Advanced gastric cancer", "Gastric submucosal tumor",
  "Peptic ulcer", "Hyperplastic polyp", "Adenomatous polyp", "Serrated lesion",
  "Colorectal submucosal tumor", "Advanced colorectal cancer", "Colonic diverticulum",
  "Inflammatory bowel disease"
];

// 论文修订稿 model_metadata.json 规范分组，新增未知模型默认归入通用扩展色
const COMMERCIAL_MODELS = new Set([
  "gpt-5-chat", "gpt-4o", "claude-sonnet-4-5-20250929-thinking",
  "gemini-2.5-pro-thinking", "gemini-3-pro-preview",
  "claude-opus-4-6-think", "gemini-3.1-pro-preview", "qwen3.5-plus"
]);

const OPENSOURCE_MODELS = new Set([
  "Qwen2.5-VL-72B-Instruct", "qwen3-vl-plus", "GLM-4.5V",
  "ERNIE-4.5-Turbo-VL-32K"
]);

const MEDICAL_MODELS = new Set([
  "HuatuoGPT-Vision-34B", "Lingshu-32B", "medgemma-27b-it"
]);

// 论文修订稿表 2/3 规范展示名（新增模型按同规则去除后缀/统一大小写）
export const modelDisplayNames = {
  "gpt-5-chat": "gpt-5",
  "claude-sonnet-4-5-20250929-thinking": "claude-sonnet-4-5",
  "gemini-2.5-pro-thinking": "gemini-2.5-pro",
  "gemini-3-pro-preview": "gemini-3-pro",
  "qwen3-vl-plus": "Qwen3-VL-plus",
  "claude-opus-4-6-think": "claude-opus-4-6",
  "gemini-3.1-pro-preview": "gemini-3.1-pro",
  "qwen3.5-plus": "Qwen3.5-plus"
};

export function displayName(row) {
  if (row.respondent_type !== "model") {
    return row.respondent.replace(/-0?/, " ");
  }
  return modelDisplayNames[row.respondent] ?? row.respondent;
}

export function respondentGroup(row) {
  if (row.respondent_type !== "model") {
    return row.respondent.startsWith("Junior") ? "junior" : "trainee";
  }
  if (COMMERCIAL_MODELS.has(row.respondent)) return "commercial";
  if (MEDICAL_MODELS.has(row.respondent)) return "medical-opensource";
  if (OPENSOURCE_MODELS.has(row.respondent)) return "opensource";
  return "other";
}

export const groupLabels = {
  commercial: ["Commercial models", "商业模型"],
  opensource: ["Open-source models", "通用开源模型"],
  "medical-opensource": ["Medical open-source models", "医学开源模型"],
  junior: ["Junior endoscopists", "低年资内镜医师"],
  trainee: ["Residency trainees", "培训医师"],
  other: ["Other models", "其他模型"]
};

export const groupTagLabels = {
  commercial: ["Commercial", "商业"],
  opensource: ["Open-source", "通用开源"],
  "medical-opensource": ["Medical open-source", "医学开源"],
  junior: ["Junior endoscopists", "低年资医师"],
  trainee: ["Residency trainees", "培训医师"],
  other: ["Other", "其他"]
};

export const labels = {
  eyebrow: ["Gastrointestinal Endoscopy VQA Benchmark", "消化内镜多模态视觉问答基准"],
  title: ["GI-Bench Model Leaderboard", "GI-Bench 模型榜单"],
  paper: ["Paper", "论文"],
  language: ["中文", "English"],
  statImagesLabel: ["Full image set", "全量图集"],
  statImagesSub: ["50 per disease, plus 947 intersection & 60 reader", "每病种 50 张，另含 947 交集与 60 人机图"],
  statDiseasesLabel: ["Disease classes", "覆盖病种"],
  statDiseasesSub: ["Esophagus 7, Stomach 6, Colorectum 7", "食管 7 / 胃 6 / 结直肠 7"],
  statModelsLabel: ["Evaluated models", "评测模型"],
  statModelsSub: ["12 paper models + 3 post-paper models", "12 论文模型 + 3 后续新增"],
  statReadersLabel: ["Clinical readers", "临床对照"],
  statReadersSub: ["3 junior + 3 trainee (2 group means, 60 images)", "3 低年资 + 3 培训医师（60 图，2 组均值）"],
  full: ["Full set", "全量图集"],
  intersection: ["Intersection", "交集图集"],
  reader_study: ["Reader study", "人机对比"],
  task: ["Task", "题型"],
  category: ["Disease", "病种"],
  ALL: ["All diseases", "全部病种"],
  Q1: ["Anatomical localization", "解剖定位"],
  Q2: ["Lesion localization", "病变定位"],
  Q3: ["Diagnosis", "诊断"],
  Q4: ["Endoscopic findings", "内镜所见描述"],
  Q5: ["Recommendations", "后续建议"],
  accuracy: ["Accuracy", "准确率"],
  macro_f1: ["Macro-F1", "Macro-F1"],
  miou: ["Overall mIoU", "全量 mIoU"],
  conditional_miou: ["Conditional mIoU", "条件 mIoU"],
  parsable_box_rate: ["Parsable boxes", "可解析框率"],
  n_parsable: ["Boxes (n)", "可解析框数"],
  recall_50: ["Recall@0.5", "Recall@0.5"],
  recall_75: ["Recall@0.75", "Recall@0.75"],
  valid_answer_rate: ["Valid answers", "有效作答率"],
  n_valid: ["Valid (n)", "有效作答数"],
  composite_mean: ["Composite", "综合分"],
  dim1_mean: ["Language", "语言质量"],
  dim2_mean: ["Visual evidence", "视觉依据"],
  dim3_mean: ["Correctness", "事实与临床准确性"],
  dim4_mean: ["Actionability", "可操作性"],
  dim5_mean: ["Safety", "安全性"],
  chartHeading: ["Visual comparison", "横向可视化对比"],
  legendTitle: ["Groups", "分组"],
  notesHeading: ["Methodology & scoring notes", "评测口径与方法说明"]
};

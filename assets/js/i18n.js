export const diseases = [
  "Esophageal varices", "Reflux esophagitis", "Barrett esophagus",
  "Esophageal submucosal tumor", "Esophageal foreign body", "Early esophageal neoplasia",
  "Advanced esophageal neoplasia", "Gastric fundal varices", "Benign gastric polyp",
  "Early gastric cancer", "Advanced gastric cancer", "Gastric submucosal tumor",
  "Peptic ulcer", "Hyperplastic polyp", "Adenomatous polyp", "Serrated lesion",
  "Colorectal submucosal tumor", "Advanced colorectal cancer", "Colonic diverticulum",
  "Inflammatory bowel disease"
];

export const labels = {
  title: ["Endoscopy model leaderboard", "内镜模型榜单"],
  paper: ["Paper", "论文"], language: ["中文", "English"],
  guide: ["Offline evaluation", "离线评测"], results: ["paper-v1 results", "paper-v1 论文结果"],
  updates: [
    "The GI-Bench team evaluates models, verifies results and maintains this leaderboard. Additional models are descriptive only. This version does not accept external submissions.",
    "GI-Bench 团队持续评测模型、核验成绩并更新榜单。扩展模型仅作描述性比较，首版不接受外部成绩投稿。"
  ],
  access: [
    "To request access to the complete GI-Bench dataset, please contact the corresponding authors of the paper.",
    "如需获取完整 GI-Bench 数据集，请联系论文通信作者。"
  ],
  full: ["Full set · 1,000", "全量图集 · 1,000"],
  intersection: ["Intersection · 947", "交集图集 · 947"],
  reader_study: ["Reader study · 60", "人机对比 · 60"],
  task: ["Task", "题型"], category: ["Disease", "病种"], ALL: ["All diseases", "全部病种"],
  Q1: ["Anatomical localization", "解剖定位"], Q2: ["Lesion localization", "病变定位"],
  Q3: ["Diagnosis", "诊断"], Q4: ["Endoscopic findings", "内镜所见描述"], Q5: ["Recommendations", "后续建议"],
  accuracy: ["Accuracy", "准确率"], macro_f1: ["Macro-F1", "Macro-F1"],
  miou: ["Overall mIoU", "全量 mIoU"], conditional_miou: ["Conditional mIoU", "条件 mIoU"],
  parsable_box_rate: ["Parsable boxes", "可解析框率"], n_parsable: ["Boxes (n)", "可解析框数"],
  recall_50: ["Recall@0.5", "Recall@0.5"], recall_75: ["Recall@0.75", "Recall@0.75"],
  valid_answer_rate: ["Valid answers", "有效作答率"], n_valid: ["Valid (n)", "有效作答数"],
  composite_mean: ["Composite", "综合分"], dim1_mean: ["Language", "语言质量"],
  dim2_mean: ["Visual evidence", "视觉依据"], dim3_mean: ["Correctness", "事实与临床准确性"],
  dim4_mean: ["Actionability", "可操作性"], dim5_mean: ["Safety", "安全性"]
};

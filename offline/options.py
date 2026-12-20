import re


SITES = {"A": "食管", "B": "胃", "C": "十二指肠", "D": "结直肠"}
DIAGNOSIS_DOMAIN = {"A": "ABCDEFGH", "B": "ABCDEFG", "D": "ABCDEFGH"}
# 混淆矩阵使用正式病种名，作答解析仍按题干选项匹配。
DISEASES = {
    "A": {"A": "01.食管静脉曲张", "B": "02.反流性食管炎", "C": "03.Barrett食管",
          "D": "04.食管黏膜下肿瘤", "E": "05.食管异物", "F": "06.食管早期肿瘤", "G": "07.食管进展期肿瘤"},
    "B": {"A": "08.胃底静脉曲张", "B": "09.胃良性息肉", "C": "10.早期胃癌",
          "D": "11.进展期胃癌", "E": "12.胃黏膜下肿瘤", "F": "13.消化性溃疡"},
    "D": {"A": "14.增生性息肉", "B": "15.腺瘤性息肉", "C": "16.锯齿状病变",
          "D": "17.结直肠黏膜下肿瘤", "E": "18.进展期结直肠癌", "F": "19.结肠憩室", "G": "20.炎症性肠病"},
}
CONCLUSION = (r"(?:因此[，,]?\s*)?(?:(?:最终)?答案|结论)\s*(?:[为是]\s*[:：]?|[:：])"
              r"|(?:即|对应)选项\s*[:：]?")
OPTION = r"(?:\*\*([A-Z])[.．。]?\*\*|([A-Z]))"
MARKED_OPTION = re.compile(rf"(?:{CONCLUSION})[ \t]*{OPTION}(?![A-Za-z])")


def parse_option(text, options):
    text = text.replace(r"\n", "\n").replace(r"\t", "\t").replace(r"\r", "\r").strip()
    match = re.fullmatch(r"([A-Z])[.．。]?", text)
    if match:
        return match[1] if match[1] in options else ""
    if len(text.splitlines()) == 1:
        labeled = re.fullmatch(r"([A-Z])(?:\s*[.．。、:：]\s*|\s+)(.+)", text)
        if labeled:
            label = labeled[2].strip().rstrip(".．。").replace("黏", "粘")
            if labeled[1] not in options:
                return ""
            if label == options[labeled[1]].replace("黏", "粘"):
                return labeled[1]
            if any(label.startswith(other.replace("黏", "粘")) for key, other in options.items() if key != labeled[1]):
                return ""
    # 独立末行优先。连续几行都是选项时，必须给出同一字母。
    choices = set()
    for line in reversed(text.splitlines()):
        if not line.strip():
            continue
        match = re.fullmatch(rf"{OPTION}[.．。]?", line.strip())
        if not match:
            break
        choices.add(match[1] or match[2])
    if not choices:
        # 跨句的并列备选仍属同一结论，独立的复核说明可以引出新结论。
        end = None
        for match in MARKED_OPTION.finditer(text):
            if re.search(r"(?:不是?|非|排除)\s*$", text[:match.start()]):
                continue
            if end is not None:
                gap = text[end:match.start()]
                bridge = gap.strip(" \t\r\n.．。!?！？,，;；、/")
                if re.search(r"[.．。!?！？\r\n]", gap) and bridge not in ("", "或", "或者", "亦或", "还是"):
                    choices.clear()
            choices.add(match[1] or match[2])
            end = match.end()
        if end is None or text[end:] not in ("", ".", "．", "。"):
            return ""
    if len(choices) != 1:
        return ""
    answer, = choices
    return answer if answer in options else ""

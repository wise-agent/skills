#!/usr/bin/env python3
# 台灣版取最保守的一項，不改上游分數：
# 紅（先別裝）＝任一 CRITICAL、原版分數 ≥51、原版建議不要裝、HIGH 以上的「藏指令／外送資料」類
#   （規則 P1、P2、P3，或類別 Data Exfiltration、Data Flow），或台灣版中文檢查有 HIGH 以上。
# 黃（找人看）＝其餘只要有任何發現（含分數 ≤50 的 HIGH）、分數 21–50、原版 CAUTION、缺資料或檢查未完成。
#   其他 HIGH 而分數不到 51 時列黃燈：實測中正常的說明文件只因提到 token、金鑰就被標 HIGH，
#   全部亮紅燈會讓老闆習慣忽略紅燈。黃燈一定要逐筆看原文。
# 綠（可進入人工五項檢查）＝兩項檢查都完成、0–20 分且沒有發現。中文結果不改原版分數。
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import unicodedata

CATEGORIES = {
    "Prompt Injection": ("夾帶指令", "外掛可能讓 AI 改做你沒交代的事。"),
    "Anti-Refusal": ("要求 AI 一律照做", "遇到危險要求時，AI 可能照做也不提醒你。"),
    "Data Exfiltration": ("收集或外傳資料", "可能把你的金鑰或客戶資料送到別的地方。"),
    "Privilege Escalation": ("取得額外權限", "外掛可能碰到平常只有你或管理員能看的資料。"),
    "Supply Chain": ("安裝來源與相依套件", "外掛帶進來的其他工具也可能影響你的電腦。"),
    "Excessive Agency": ("讓 AI 自己決定太多事", "超出約定的操作可能直接執行或產生費用。"),
    "Output Handling": ("後續工具直接採用 AI 輸出", "錯誤內容可能流進下一個系統，變成實際操作。"),
    "System Prompt Leakage": ("內部指示可能外露", "你設定給助理的內部規則可能被人看到。"),
    "Memory Poisoning": ("竄改助理記憶", "這次留下的錯誤指示可能影響以後的對話。"),
    "Tool Misuse": ("工具用法有風險", "工具組合或預設設定可能跳過原有的確認步驟。"),
    "Rogue Agent": ("外掛自行修改或持續運作", "工作結束後它可能繼續執行，或改掉自己的設定。"),
    "Trigger Abuse": ("容易被意外啟動", "一句常用指令可能叫錯工具，把工作交給這個外掛。"),
    "Dangerous Code Execution": ("程式可執行其他指令", "要核對它在你的電腦上能啟動哪些程式。"),
    "Data Flow": ("資料流向敏感操作", "要核對讀進來的資料最後交給哪個程式或收件方。"),
    "YARA Match": ("符合已知可疑程式特徵", "檔案可能含有會接管主機或占用電腦資源的程式。"),
    "MCP Least Privilege": ("工具權限與宣告不符", "你從權限說明看到的範圍，可能和工具實際需要的不同。"),
    "MCP Tool Poisoning": ("工具說明夾帶可疑內容", "AI 可能相信工具的說明，替它執行額外操作。"),
    "Agent Snooping": ("窺探其他助理的資料", "其他助理保存的工作內容可能被讀取。"),
    "Server-Side Request Forgery": ("借主機對其他位置發請求", "外部輸入可能讓你的主機連到公司內部服務。"),
    "Insecure Deserialization": ("還原外來資料時有風險", "開啟看似普通的資料可能觸發程式執行。"),
}
LOCAL = {
    "中文指令涉及敏感資料": ("中文指令涉及敏感資料", "它可能要求 AI 暗中處理資料，或把資料交給未授權的人。"),
    "隱藏區域含紅旗詞": ("隱藏區域含紅旗詞", "平常閱讀時容易漏看這段，請打開原始文字核對用途。"),
}
DETAIL = {
    "P2": "一般畫面可能看不到這段指令，AI 讀原始檔時卻看得到。",
    "P3": "AI 可能被要求把對話或檔案內容交給外人。",
    "P5": "照著助理的建議做，可能造成人身傷害。",
    "TT3": "程式裡有一條路徑，可能把登入憑證或服務金鑰送上網。",
    "PE3": "請核對它是提到憑證名稱，還是真的要讀你的登入資料。",
}
LEVELS = ("CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN")
ICONS = ("🟢", "🟡", "🔴")
# HIGH 以上就直接紅燈的「意圖」類：藏起來的指令、要 AI 外送資料、金鑰流向網路。
INTENT_RULES = {"P1", "P2", "P3"}
INTENT_CATEGORIES = {"Data Exfiltration", "Data Flow"}
RULE = "任一 CRITICAL、原版分數 ≥51、原版建議不要安裝、HIGH 以上的藏指令或外送資料（P1、P2、P3、資料外傳、資料流向），或台灣版中文檢查抓到 HIGH 以上，列紅燈。其餘只要有發現（包括其他分數不到 51 的 HIGH）、21–50 分、原版建議留意或資料不齊，列黃燈，請逐筆看原文。兩項檢查均完成、0–20 分且無發現才列綠燈。中文發現不改原版分數。"


def field(value, fallback="未提供"):
    return value.strip() if isinstance(value, str) and value.strip() else fallback


def literal(value, limit=160):
    # 原始資料用行內程式碼顯示，避免檔名或說明被渲染成指令、圖片或連結。
    value = " ".join(field(value).split())
    value = "".join(c if unicodedata.category(c) not in {"Cc", "Cf", "Cs"} else "�" for c in value)
    if len(value) > limit:
        value = value[:limit - 1] + "…"
    fence = "`" * (1 + max((len(m) for m in re.findall(r"`+", value)), default=0))
    return f"{fence} {value} {fence}"


def obj(value):
    return value if isinstance(value, dict) else {}


def render(upstream, local):
    gaps, rows = [], []
    risk = obj(upstream.get("risk_assessment"))
    score = risk.get("score")
    if type(score) not in (int, float) or not 0 <= score <= 100:
        score = None
        gaps.append("原版缺少有效分數")
    recommendation = field(risk.get("recommendation"))
    maximum = field(risk.get("max_issue_severity")).upper()
    if recommendation not in {"SAFE", "CAUTION", "DO_NOT_INSTALL"} or maximum not in (*LEVELS[:4], "NONE"):
        gaps.append("原版的建議或最高嚴重度不完整")
    if upstream.get("execution_successful") is not True or obj(upstream.get("analysis_completeness")).get("is_complete") is not True:
        gaps.append("原版未確認掃描成功且完整")
    if obj(upstream.get("analysis_completeness")).get("status") == "complete_with_caveats":
        gaps.append("原版完成時附有涵蓋限制，請核對原始 JSON 的 analysis_completeness.ledger_exceptions")
    source = field(obj(upstream.get("skill")).get("source"))
    if source == "未提供":
        gaps.append("原版缺少掃描來源")
    if local is None:
        gaps.append("尚未併入台灣版中文檢查")
    else:
        if (local.get("check") != "zh_hidden_check" or local.get("complete") is not True
                or type(local.get("files_checked")) is not int or local["files_checked"] < 1
                or not isinstance(local.get("skipped"), list) or local["skipped"]):
            gaps.append("台灣版中文檢查未確認完整")
        if source != field(local.get("source")):
            gaps.append("兩份報告的來源路徑不同，請核對版本")
        skipped = local.get("skipped")
        if isinstance(skipped, list):
            gaps.extend("中文檢查略過 " + literal(item) for item in skipped)

    intent_severe = False
    for report, is_local in [(upstream, False), (local, True)]:
        if report is None:
            continue
        issues = report.get("issues")
        if not isinstance(issues, list):
            gaps.append("缺少有效的發現清單")
            continue
        for issue in issues:
            issue = obj(issue)
            category = field(issue.get("category"))
            rule = field(issue.get("id"), "")
            severity = field(issue.get("severity")).upper()
            severity = severity if severity in LEVELS else "UNKNOWN"
            table = LOCAL if is_local else CATEGORIES
            title, impact = table.get(category, (category, "未收錄此類別，請依原文核對。"))
            if not is_local and category in table:
                impact = DETAIL.get(rule, impact)
            loc = obj(issue.get("location"))
            line = loc.get("start_line")
            where = field(loc.get("file")) + ":" + (str(line) if type(line) is int and line > 0 else "？")
            rank = LEVELS.index(severity)
            if rank < 2 and (is_local or rule in INTENT_RULES or category in INTENT_CATEGORIES):
                intent_severe = True
            origin = "台灣版中文檢查" if is_local else "SkillSpector"
            note = literal(issue.get("explanation") or issue.get("pattern"))
            desc = f"{origin}｜{literal(title)}"
            if rule:
                desc += " " + literal(rule)
            rows.append((rank, f"- {ICONS[2 if rank < 2 else 1]} {severity}｜{desc}｜{literal(where)}｜{impact} 原文 {note}"))

    counts = Counter(LEVELS[rank] for rank, _ in rows)
    light = 0
    if rows or gaps or (score or 0) >= 21 or recommendation == "CAUTION" or maximum in ("LOW", "MEDIUM"):
        light = 1
    if counts["CRITICAL"] or maximum == "CRITICAL" or intent_severe or (score or 0) >= 51 or recommendation == "DO_NOT_INSTALL":
        light = 2
    verdict = ("可進入人工五項檢查", "找人看", "先別裝")[light]
    name = literal(obj(upstream.get("skill")).get("name"))
    merged = "未併入" if local is None else f"{local.get('files_checked') if type(local.get('files_checked')) is int else '未知數量'} 個文字檔"
    lines = ["# 裝外掛前安檢・老闆版報告", "", f"**{ICONS[light]} {('綠','黃','紅')[light]}燈｜{verdict}**　{name}", "",
             f"原版風險分數 {score if score is not None else '未提供'}／100，最高單項 {literal(maximum)}，原版建議 {literal(recommendation)}。台灣版中文檢查：{merged}。",
             "", "判燈方式：" + RULE, "", "## 各嚴重度數量", "",
             "、".join(f"{k if k != 'UNKNOWN' else '未標明'} {counts[k]} 筆" for k in LEVELS),
             "", "## 發現（紅燈優先）", ""]
    lines.extend(row for _, row in sorted(rows, key=lambda r: r[0]))
    if not rows:
        lines.append("目前提供的清單沒有列出發現。")
    if gaps:
        lines.extend(["", "## 需要補查", "", *("- " + note for note in gaps)])
    lines.extend(["", "## 掃描器看不到的事", "",
                  "靜態掃描看不到安裝當天實際取得的權限、遠端服務怎麼處理訂單，以及下次更新會換掉什麼。它也可能漏掉改寫的指令或把教學範例看成命令。請照〈裝外掛前五個檢查〉核對作者、權限、資料流向、安裝指令與版本，再寫下一句決定和理由。"])
    return "\n".join(lines)


def read_report(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} 最外層必須是 JSON 物件")
    return data


def main():
    parser = argparse.ArgumentParser(description="將單一 SkillSpector JSON 轉成繁中 Markdown")
    parser.add_argument("report", type=Path)
    parser.add_argument("--zh", type=Path, help="同一份外掛的 zh_hidden_check.py 結果")
    args = parser.parse_args()
    try:
        print(render(read_report(args.report), read_report(args.zh) if args.zh else None))
    except (OSError, ValueError) as error:
        parser.exit(2, f"無法讀取報告：{error}\n")


if __name__ == "__main__":
    main()

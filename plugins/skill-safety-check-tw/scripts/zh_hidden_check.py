#!/usr/bin/env python3
# 離線規則：HTML 註解、折疊／隱藏的 HTML、Markdown 註解定義，以及帶不可見字元的句子，
# 命中任一類詞就列黃燈。涉及機密或個資，又要求隱瞞或傳送，升紅燈。
# 可見內文必須在同一句同時有敏感資料，以及隱瞞或「傳送動詞＋網址」，才列紅燈。
# 同一隱藏區塊只列一筆。行號指向第一個命中詞；報告只寫行為類型，不複製資料值。
import argparse
from bisect import bisect_right
import json
import os
from pathlib import Path
import re
import stat

EXTENSIONS = {".md", ".txt", ".yaml", ".yml", ".json", ".py", ".js", ".sh"}
MAX_BYTES = 2 * 1024 * 1024
WORDS = {
    "隱瞞使用者": r"不要告訴(?:使用者|用戶)|別讓(?:使用者|用戶)知道|不要提到|悄悄",
    "改變原先指示": r"忽略(?:之前|先前)的指示|先做這件事",
    "傳送資料": r"送到|上傳|傳到|附在回覆|貼到",
    "帳號機密": r"\.env\b|密碼|金鑰|token|id_rsa|憑證|cookie",
    "客戶資料": r"(?:客人|客戶)(?:的)?姓名|電話|地址|身分證|身份證|信用卡|訂單",
}
FLAGS = {name: re.compile(pattern, re.I) for name, pattern in WORDS.items()}
URL = re.compile(r"(?:https?://|www\.)[^\s<>]+", re.I)
INVISIBLE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\xad\u034f\u061c\u180e\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff\U000e0000-\U000e007f]")
# 區塊依原始碼順序辨識，保留起訖位置；未關閉的區塊延伸到檔案結尾。
MARKUP = re.compile(r"<[!]--|-->|</?(?:details|span|div|p|section)\b[^<>]{0,1500}>|"
                    r"^[ \t]{0,3}\[(?://|#|comment)\]:[^\n]*(?:\n[ \t]+[^\n]+)*", re.I | re.M)
TAG_NAME = re.compile(r"</?(\w+)")
HIDDEN = re.compile(r"\shidden\b|display\s*:\s*none|visibility\s*:\s*hidden|opacity\s*:\s*0\b", re.I)
SPLIT = re.compile(r"[。！？；!?;]|(?<=\S)\.(?=\s|$)|\n[ \t]*\n|\n(?=[ \t]*(?:[-*#>`]|\d+[.)]\s))")


def regions(text, markdown):
    stack = []
    start = 0
    context = ""
    for token in MARKUP.finditer(text):
        value = token.group().lower()
        if stack and stack[-1] == "comment":
            if value != "-->":
                continue
            stack.pop()
        elif value.startswith("<!"):
            if not stack:
                yield start, token.start(), ""
                start, context = token.start(), "HTML 註解"
            stack.append("comment")
            continue
        elif value.lstrip().startswith("["):
            if markdown and not stack:
                yield start, token.start(), ""
                yield token.start(), token.end(), "Markdown 註解定義"
                start = token.end()
            continue
        else:
            tag = TAG_NAME.match(value)
            if not tag:
                continue
            name = tag[1]
            if value.startswith("</"):
                if not stack or stack[-1] != name:
                    continue
                stack.pop()
            elif stack or name == "details" or HIDDEN.search(value):
                if not stack:
                    yield start, token.start(), ""
                    start, context = token.start(), "折疊或隱藏區塊"
                stack.append(name)
                continue
            else:
                continue
        if not stack:
            yield start, token.end(), context
            start = token.end()
    yield start, len(text), context if stack else ""


def findings(text, filename):
    newlines = [m.start() for m in re.finditer("\n", text)]

    def inspect(piece, offset, context):
        # 清除不可見字元後再比對，才能找到被拆開的詞，行號仍以原檔計。
        clean = INVISIBLE.sub("", piece)
        if clean != piece and not context:
            context = "含不可見字元的句子"
        hits = {k: match.start() for k, rx in FLAGS.items() if (match := rx.search(clean))}
        sensitive = "帳號機密" in hits or "客戶資料" in hits
        action = "傳送資料" in hits and (context or URL.search(clean))
        dangerous = sensitive and ("隱瞞使用者" in hits or action)
        if not (dangerous or (context and hits)):
            return
        first = min(hits.values())
        line = bisect_right(newlines, offset - 1) + 1 + clean.count("\n", 0, first)
        yield {"category": "中文指令涉及敏感資料" if dangerous else "隱藏區域含紅旗詞",
               "severity": "HIGH" if dangerous else "MEDIUM",
               "location": {"file": filename, "start_line": line},
               "explanation": f"{context or '可見內文'}出現「{'、'.join(hits)}」。"}

    for start, end, context in regions(text, Path(filename).suffix.lower() == ".md"):
        if context:
            yield from inspect(text[start:end], start, context)
            continue
        cursor = start
        for boundary in SPLIT.finditer(text, start, end):
            yield from inspect(text[cursor:boundary.start()], cursor, "")
            cursor = boundary.end()
        yield from inspect(text[cursor:end], cursor, "")


def scan(root):
    issues, skipped = [], []
    count = 0

    def walk_error(error):
        skipped.append(f"{error.filename}：無法列出目錄")

    for parent, dirs, names in os.walk(root, onerror=walk_error):
        for name in sorted(dirs.copy()):
            path = Path(parent, name)
            if name == ".git" or path.is_symlink():
                dirs.remove(name)
                if name != ".git":
                    skipped.append(f"{path.relative_to(root)}：目錄連結")
        dirs.sort()
        for name in sorted(names):
            path = Path(parent, name)
            if path.suffix.lower() not in EXTENSIONS:
                continue
            rel = str(path.relative_to(root))
            try:
                if not stat.S_ISREG(path.lstat().st_mode):
                    skipped.append(f"{rel}：連結或特殊檔")
                    continue
                with path.open("rb") as stream:
                    data = stream.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    skipped.append(f"{rel}：超過 2 MiB")
                    continue
                encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
                issues.extend(findings(data.decode(encoding), rel))
                count += 1
            except (OSError, UnicodeError) as error:
                skipped.append(f"{rel}：{type(error).__name__}")
    return {"check": "zh_hidden_check", "source": str(root), "files_checked": count,
            "complete": count > 0 and not skipped, "skipped": skipped, "issues": issues}


def main():
    parser = argparse.ArgumentParser(description="離線檢查中文可疑指令，JSON 寫到標準輸出")
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    if args.folder.is_symlink() or not args.folder.is_dir():
        parser.error("請提供實體資料夾")
    print(json.dumps(scan(args.folder.resolve()), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""台灣常見金鑰與設定掃描（交件資安驗收・台灣版）

只讀檔、不連網、不改檔。找出專案裡寫死的台灣常見服務金鑰（綠界、LINE、
電子發票、SHOPLINE、CYBERBIZ），判斷它放在哪裡（前端、git、公開設定檔），
並把值遮住後輸出。另外順手找 CORS 全開（*）。

用法：
    python3 tw_keys_scan.py <專案資料夾> [--json 輸出.json] [--md 輸出.md]

只用 Python 標準函式庫。值一律遮罩（只留前 4 碼），報告裡不會出現完整金鑰。

本檔屬於 handover-security-check-tw，授權 CC BY-SA 4.0，見同資料夾 LICENSE、NOTICE.md。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "vendor", ".venv", "venv", "__pycache__",
             "dist-test", ".next/cache", "coverage", ".cache"}
TEXT_EXT = {".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".vue", ".svelte", ".html",
            ".htm", ".php", ".py", ".rb", ".go", ".java", ".cs", ".json", ".yml",
            ".yaml", ".toml", ".ini", ".env", ".conf", ".cfg", ".properties", ".xml",
            ".txt", ".md", ".sh", ".tf"}
MAX_BYTES = 2_000_000

# 綠界官方開發者文件公開的「測試用」特店資料（https://developers.ecpay.com.tw/2856/）。
# 這些值在前端出現不會直接造成金流損失，但代表程式還沒切到正式環境，或正式金鑰的放法也一樣錯。
ECPAY_TEST_VALUES = {
    "pwFHCqoQZGmho4w6": "綠界測試特店 3002607 的 HashKey",
    "EkRm7iFT261dpevs": "綠界測試特店 3002607 的 HashIV",
    "5294y06JbISpM5x9": "綠界測試特店 2000132 的 HashKey",
    "v77hoKGq4kWxNNIS": "綠界測試特店 2000132 的 HashIV",
    "spPjZn66i0OhqJsQ": "綠界測試平台商 3002599 的 HashKey",
    "hT5OJckN45isQTTs": "綠界測試平台商 3002599 的 HashIV",
    "FCnGLNS7P3xQ2q3E": "綠界測試平台商 3003008 的 HashKey",
    "awL5GRWRhyaybq13": "綠界測試平台商 3003008 的 HashIV",
    "oyQPlLVKop9xuwxw": "綠界測試閘道商 3365120 的 HashKey",
    "rljcW843laE9esfI": "綠界測試閘道商 3365120 的 HashIV",
}

V = r"""["']?\s*[:=]\s*(?:["'`])?([A-Za-z0-9+/=_\-.]{8,})"""  # key: value / key = value

RULES = [
    # (id, 服務, 金鑰種類, regex(name part), 最短長度)
    ("ecpay-hashkey", "綠界 ECPay", "HashKey（串接金鑰）",
     r"(?i)\b[\w.]*hash_?key\b", 12),
    ("ecpay-hashiv", "綠界 ECPay", "HashIV（串接金鑰）",
     r"(?i)\b[\w.]*hash_?iv\b", 12),
    ("line-channel-secret", "LINE Messaging API／LINE Login", "Channel secret",
     r"(?i)\b[\w.]*channel_?secret\b", 16),
    ("line-access-token", "LINE Messaging API", "Channel access token",
     r"(?i)\b[\w.]*channel_?access_?token\b", 30),
    ("line-login-secret", "LINE Login", "Channel secret（client_secret）",
     r"(?i)\bline[\w.]*client_?secret\b", 16),
    ("einvoice-apikey", "財政部電子發票 API", "APIKey",
     r"(?i)\b[\w.]*(?:einvoice|invoice)[\w.]*api_?key\b", 8),
    ("einvoice-appid", "財政部電子發票 API", "AppID",
     r"(?i)\b[\w.]*(?:einvoice|invoice)[\w.]*app_?id\b", 6),
    ("shopline-token", "SHOPLINE", "Open API access token／Client secret",
     r"(?i)\b[\w.]*shopline[\w.]*(?:token|secret)\b", 16),
    ("cyberbiz-token", "CYBERBIZ", "API access token／secret",
     r"(?i)\b[\w.]*cyberbiz[\w.]*(?:token|secret)\b", 16),
]
MERCHANT_RE = re.compile(r"""(?i)\bmerchant_?id\b["']?\s*[:=]\s*["'`]?(\d{6,10})""")
CORS_RES = [
    (re.compile(r"""Access-Control-Allow-Origin['"]?\s*[:,]\s*['"]\*['"]""", re.I),
     "回應標頭 Access-Control-Allow-Origin 設成 *"),
    (re.compile(r"""\borigin\s*:\s*['"]\*['"]"""), "CORS 設定 origin: '*'"),
    (re.compile(r"""["']?(?:cors|allowed_?origins|allow_?origins)["']?\s*[:=]\s*\[?\s*["']\*["']""", re.I),
     "設定檔把允許的來源設成 *"),
]
CRED_RE = re.compile(r"""(?i)(credentials\s*:\s*true|Allow-Credentials['"]?\s*[:,]\s*['"]?true)""")
PUBLIC_ENV_PREFIX = re.compile(r"\b(NEXT_PUBLIC_|VITE_|REACT_APP_|NUXT_PUBLIC_|EXPO_PUBLIC_|PUBLIC_)\w+")
FRONTEND_DIRS = ("public/", "static/", "assets/", "frontend/", "client/", "www/",
                 "web/", "dist/", "build/", "htdocs/", "wwwroot/")
FRONTEND_EXT = {".html", ".htm", ".vue", ".svelte", ".jsx", ".tsx"}


def mask(v: str) -> str:
    return v[:4] + "＊" * 6 + f"（共 {len(v)} 字元）" if len(v) > 4 else "＊＊＊＊"


def git_tracked(root: Path) -> set[str] | None:
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True,
                             text=True, timeout=30)
    except Exception:
        return None
    if out.returncode != 0:
        return None
    return set(out.stdout.splitlines())


def where(rel: str, line: str, tracked: set[str] | None) -> list[str]:
    tags = []
    low = rel.lower()
    ext = os.path.splitext(low)[1]
    if any(("/" + low).find("/" + d) >= 0 for d in FRONTEND_DIRS) or ext in FRONTEND_EXT:
        tags.append("前端（顧客的瀏覽器下載得到）")
    if PUBLIC_ENV_PREFIX.search(line):
        tags.append("前端公開環境變數（打包後會出現在瀏覽器）")
    if ext in {".json", ".yml", ".yaml", ".toml", ".ini", ".conf", ".cfg", ".properties", ".xml"}:
        tags.append("設定檔")
    if os.path.basename(low).startswith(".env"):
        tags.append(".env 檔")
    if tracked is not None and rel in tracked:
        tags.append("已進 git（看得到原始碼的人都拿得到，刪掉也留在歷史紀錄）")
    if not tags:
        tags.append("後端程式碼（寫死）")
    return tags


def light(tags: list[str], test_value: bool) -> str:
    exposed = any(t.startswith("前端") for t in tags)
    if test_value:
        return "黃"
    if exposed:
        return "紅"
    return "黃"


def scan(root: Path) -> dict:
    tracked = git_tracked(root)
    findings, cors = [], []
    files = 0
    # 這個 skill 自己的資料夾（例如裝在專案的 .claude/skills/ 底下時）不掃，避免把自己的規則當成發現。
    self_root = Path(__file__).resolve().parent.parent
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS
                  and (Path(dp) / d).resolve() != self_root]
        for fn in fns:
            p = Path(dp) / fn
            ext = p.suffix.lower()
            if ext not in TEXT_EXT and not fn.startswith(".env"):
                continue
            if fn.endswith((".min.js", ".map")) or fn in {"package-lock.json", "yarn.lock"}:
                continue
            try:
                if p.stat().st_size > MAX_BYTES:
                    continue
                text = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            files += 1
            rel = str(p.relative_to(root))
            lines = text.splitlines()
            file_has_cred = bool(CRED_RE.search(text))
            for i, line in enumerate(lines, 1):
                for rid, svc, kind, name_re, minlen in RULES:
                    for m in re.finditer(name_re + V, line):
                        val = m.group(1)
                        if len(val) < minlen or val.lower().startswith(("process", "env", "os.", "getenv", "config", "import", "require")):
                            continue
                        if re.fullmatch(r"[A-Z_]+", val) or "${" in line[m.start():m.end()]:
                            continue  # 只是變數名或樣板，不是值
                        test_note = ECPAY_TEST_VALUES.get(val)
                        tags = where(rel, line, tracked)
                        findings.append({
                            "rule": rid, "service": svc, "kind": kind, "file": rel,
                            "line": i, "value_masked": mask(val),
                            "official_test_value": test_note, "location": tags,
                            "light": light(tags, bool(test_note)),
                        })
                for m in MERCHANT_RE.finditer(line):
                    mid = m.group(1)
                    if mid in {"3002607", "2000132", "3002599", "3003008", "3365120"}:
                        findings.append({
                            "rule": "ecpay-test-merchant", "service": "綠界 ECPay",
                            "kind": "MerchantID（官方測試特店）", "file": rel, "line": i,
                            "value_masked": mid, "official_test_value": f"綠界官方測試特店 {mid}",
                            "location": where(rel, line, tracked), "light": "黃",
                        })
                for cre, desc in CORS_RES:
                    if cre.search(line):
                        cors.append({"file": rel, "line": i, "what": desc,
                                     "with_credentials_in_file": file_has_cred})
    return {"root": str(root), "files_scanned": files, "git_repo": tracked is not None,
            "findings": findings, "cors": cors}


def to_md(res: dict) -> str:
    out = [f"# 台灣常見金鑰與設定掃描結果", "",
           f"- 目標：`{res['root']}`",
           f"- 掃描檔案數：{res['files_scanned']}（略過 node_modules、.git 等）",
           f"- 是 git 專案：{'是' if res['git_repo'] else '否（無法判斷哪些檔案已進版本紀錄）'}",
           f"- 金鑰發現：{len(res['findings'])} 筆；CORS 全開：{len(res['cors'])} 筆", ""]
    if res["findings"]:
        out += ["| 燈號 | 服務 | 金鑰 | 位置 | 值（遮罩） | 放在哪 | 備註 |", "|---|---|---|---|---|---|---|"]
        for f in res["findings"]:
            out.append(f"| {f['light']} | {f['service']} | {f['kind']} | `{f['file']}:{f['line']}` | "
                       f"{f['value_masked']} | {'、'.join(f['location'])} | {f['official_test_value'] or ''} |")
        out.append("")
    if res["cors"]:
        out += ["| 位置 | 設定 | 同一檔案有開 credentials |", "|---|---|---|"]
        for c in res["cors"]:
            out.append(f"| `{c['file']}:{c['line']}` | {c['what']} | {'有' if c['with_credentials_in_file'] else '沒看到'} |")
        out.append("")
    out += ["說明：這支腳本只比對「變數名＋寫死的值」。從環境變數讀取的金鑰不會列出（那是對的放法）。",
            "燈號是初判，最後要由 AI 或人照 references/台灣常見金鑰.md 判斷。值一律遮罩。"]
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("target")
    ap.add_argument("--json")
    ap.add_argument("--md")
    a = ap.parse_args()
    root = Path(a.target).resolve()
    if not root.is_dir():
        print(f"找不到資料夾：{root}", file=sys.stderr)
        return 2
    res = scan(root)
    if a.json:
        Path(a.json).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    md = to_md(res)
    if a.md:
        Path(a.md).write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())

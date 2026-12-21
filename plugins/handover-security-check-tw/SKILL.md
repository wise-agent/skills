---
name: handover-security-check-tw
description: "交件資安驗收・台灣版：外包工程師或 AI 寫好的網站、會員系統、內部小工具，上線前用 Trail of Bits 開源的 supply-chain-risk-auditor 和 insecure-defaults 檢查，再加查綠界、LINE、電子發票、SHOPLINE、CYBERBIZ 等台灣常見金鑰有沒有放錯地方，最後產出老闆看得懂的紅黃綠燈報告。使用者說「幫我檢查工程師交的程式安不安全」「上線前資安檢查」「外包交件驗收」「AI 寫的程式有沒有資安問題」「金鑰有沒有外洩」「網站上線前檢查」「交件資安驗收」時使用。"
---

# 交件資安驗收・台灣版

外包或 AI 寫好的程式，上線前跑一次，產出一份老闆看得懂的報告。

這個 skill 不重寫 Trail of Bits 的檢查方法，而是：**先用原版跑，再加上台灣在地的檢查，最後翻成老闆的話**。

## 0. 先確認可以檢查

開始前問清楚，或從對話判斷：

1. **目標是使用者自己有權檢查的專案**：自己公司的程式、外包交給自己的程式、或官方示範專案（例如 OWASP Juice Shop）。不是的話就停下來說明原因。
2. **只做靜態檢查**：讀程式碼和套件清單。不要 `npm install`、不要啟動專案、不要對任何網站或主機發送測試請求。
3. **不要用真的客戶資料**；也不要把找到的完整金鑰寫進報告或回覆，一律遮罩（只留前 4 碼）。
4. 使用者只用蝦皮、SHOPLINE、CYBERBIZ 這類平台後台，**手上沒有程式碼**：直接說這個 skill 幫不上忙，建議先檢查平台帳號的權限、兩步驟驗證、員工匯出資料的權限。

## 1. 找到或安裝 Trail of Bits 原版

這個 skill 依賴兩個原版 skill（授權 CC BY-SA 4.0）：

- supply-chain-risk-auditor：<https://github.com/trailofbits/skills/tree/main/plugins/supply-chain-risk-auditor>
- insecure-defaults：<https://github.com/trailofbits/skills/tree/main/plugins/insecure-defaults>

先找有沒有裝過（例如 `~/.claude/plugins/` 或專案的 `.claude/skills/` 底下）。沒有的話，**請使用者自己決定**用哪種方式裝，不要擅自改全域設定：

```sh
# 方式 A：Claude Code 外掛市集（會裝進使用者的 Claude Code）
/plugin marketplace add trailofbits/skills
/plugin install supply-chain-risk-auditor
/plugin install insecure-defaults

# 方式 B：只下載到一個資料夾，不安裝
git clone --depth 1 https://github.com/trailofbits/skills ~/tob-skills
# insecure-defaults 只在這次載入：
claude --plugin-dir ~/tob-skills/plugins/insecure-defaults
```

supply-chain-risk-auditor 需要 `uv` 和連網（查 OSV 等公開資料庫，只送出套件名稱和版本，不送程式碼）；建議先 `gh auth status` 確認 GitHub 已登入，否則查詢會被限流。

## 2. 依原版方法跑

### 2a. 套件風險（supply-chain-risk-auditor）

照原版 SKILL.md 的步驟，輸出放在被檢查專案**外面**：

```sh
S=<原版路徑>/plugins/supply-chain-risk-auditor/skills/supply-chain-risk-auditor/scripts
uv run --project $S $S/collect.py <專案資料夾> --json <輸出資料夾>/findings.json
uv run --project $S $S/render.py <輸出資料夾>/findings.json --out <輸出資料夾>/report.md
```

- 大約每 50 個套件要幾分鐘，跑的時候沒有進度顯示，先告訴使用者「會安靜幾分鐘」。
- collector 非 0 結束時，照原文轉述，不要繞過。
- 報告只列 GHSA 編號。挑最重要的 3 到 5 個，用 `gh api /advisories/<GHSA>` 查名稱和嚴重度，再翻成白話。
- 注意「量不到」不等於安全；鎖檔不完整時，沒檢查到的間接套件數量要寫進報告的「這次沒檢查到的」。

### 2b. 危險的預設設定（insecure-defaults）

優先用官方指令：

```
/insecure-defaults:audit <專案資料夾或子資料夾>
```

它會開多個子代理（驗證階段用 Opus），大專案會用掉不少額度，**先告訴使用者再跑**。

不能用指令時（例如沒有 Workflow 功能），照原版 `plugins/insecure-defaults/references/*.md`（這個 plugin 沒有 `skills/` 資料夾）的「Report when／Skip when」和 `references/*.json` 的種子規則手動檢查，並依專案的技術自訂搜尋（種子規則只是下限）。報告裡要寫明「這部分是照它的規則手動檢查」。

## 3. 台灣常見金鑰與設定

跑這個 skill 附的腳本（只讀檔、不連網、值會遮罩）：

```sh
python3 {baseDir}/scripts/tw_keys_scan.py <專案資料夾> --json <輸出資料夾>/tw-keys.json --md <輸出資料夾>/tw-keys.md
```

然後照 `references/台灣常見金鑰.md` 逐筆判斷：

- 放在前端（`public/`、前端 JS、`NEXT_PUBLIC_` 等）→ 紅燈。
- 寫死在後端、進了 git → 黃燈（repo 公開過或給外人看過 → 紅燈）。
- 綠界官方測試金鑰 → 黃燈，註明「正式金鑰照這個放法就是紅燈」。
- CORS `*`：照 insecure-defaults 的 permissive-access 規則判斷「誰拿到了存取權」。同時開 credentials、而且 API 回傳會員資料 → 紅燈；只是公開資料、沒有帶 cookie → 綠燈（誤報）。

腳本只抓「變數名＋寫死的值」。另外手動看一眼：`.env` 有沒有被 `.gitignore` 排除、有沒有把整包設定檔放進網站公開目錄。

## 4. 產出老闆版報告

用 `templates/老闆版報告.md` 的格式，寫成一份 Markdown：

1. **總結燈號**：有任何紅燈 → 紅；沒有紅、有黃 → 黃；都沒有 → 綠。
2. **每個發現一句「客戶資料可能被誰看到或拿走」**。不會洩漏個資的（例如只洩漏系統資訊），要直接寫「不直接洩漏客戶資料」，不要誇大。
3. **查過、判定不算的**也列出來（至少列 2 到 3 筆代表性的）。
4. **要問工程師的問題**：針對這次的發現寫，不要只貼範本。
5. **修好後怎麼驗收**、**這次沒檢查到的**（照實寫工具的限制）。
6. **法規**：只用 `references/台灣法規對照.md` 裡的條文，並附「這不是法律意見」。不要自己補條文或數字。

寫作規則：繁體中文、白話、短句；不用「嚴重」「可怕」這類字眼；技術名詞第一次出現時加一句解釋；完整金鑰永遠不出現。

報告存在專案外面（例如 `<輸出資料夾>/老闆版報告.md`），回覆使用者時只給：燈號、紅燈幾件、最重要的一件是什麼、報告路徑。

## 5. 不要做的事

- 不要修改被檢查的專案（除非使用者另外要求）。
- 不要對任何線上網站、API、主機做測試。
- 不要把金鑰送到任何外部服務驗證「是不是真的能用」。
- 不要宣稱「檢查通過就安全」。這套檢查看的是程式碼和套件，不等於滲透測試。

# 交件資安驗收・台灣版（handover-security-check-tw）

外包工程師或 AI 幫你寫好的網站、會員系統、內部小工具，上線前用資安公司 Trail of Bits 開源的檢查流程跑一次，再加查台灣常見的金鑰和設定，最後給你一份**老闆看得懂的紅黃綠燈報告**。

## 它做什麼

1. 用 Trail of Bits 的 **supply-chain-risk-auditor** 檢查程式用到的套件：有沒有已知漏洞、有沒有被原作者放棄。
2. 用 Trail of Bits 的 **insecure-defaults** 檢查危險的預設設定：寫死的密鑰、預設管理員帳密、過時的密碼儲存方式、公開不該公開的網址。
3. 加查**台灣常見金鑰**有沒有放錯地方：綠界 ECPay、LINE Messaging API、LINE Login、財政部電子發票 API、SHOPLINE、CYBERBIZ。
4. 產出**老闆版報告**：紅黃綠燈總結、每一項「客戶資料可能被誰看到或拿走」、要問工程師的問題、修好後怎麼驗收。

## 適合誰

- 請外包或用 AI 做了網站、會員系統、訂單小工具，**手上拿得到程式碼**的老闆。
- 要在交件、上線、改版前做一次驗收的工程師或專案負責人。

## 不適合誰

- **只用蝦皮、SHOPLINE、CYBERBIZ 這類平台後台、自己沒有程式碼的老闆**：這個工具幫不上忙。你該檢查的是平台帳號的權限、兩步驟驗證、員工能不能匯出客戶資料。
- 要找「任何漏洞」的人：它看的是套件和預設設定，**抓不到** SQL injection、權限判斷寫錯、價格可以改成負數這類漏洞。它不是滲透測試。

## 怎麼裝

### Claude Code

1. 先裝 Trail of Bits 原版（擇一）：
   ```sh
   # A. 外掛市集
   /plugin marketplace add trailofbits/skills
   /plugin install supply-chain-risk-auditor
   /plugin install insecure-defaults

   # B. 只下載、不安裝
   git clone --depth 1 https://github.com/trailofbits/skills ~/tob-skills
   ```
2. 把這個資料夾複製到你的專案或個人 skill 資料夾：
   ```sh
   cp -R handover-security-check-tw <你的專案>/.claude/skills/
   # 或 ~/.claude/skills/
   ```
3. 在 Claude Code 裡說：「幫我檢查工程師交的程式安不安全」或「上線前資安檢查」。

需要：`uv`（跑套件檢查）、`python3`、`git`；建議 `gh auth login`（不登入 GitHub 會被限流）。

### Claude 桌面版

1. 把這個資料夾壓成 zip（zip 裡第一層就是 `handover-security-check-tw/`，裡面有 `SKILL.md`）。
2. Claude 桌面版：先開啟程式執行功能，新版在 Plugins → Add → Upload plugin 上傳 zip；仍是舊版側欄的話，走 Customize → Skills → + → Upload a skill。
3. 桌面版不能直接跑 Trail of Bits 的腳本和外掛指令時，它會照規則讀你上傳的程式碼，並清楚標出「哪些是照規則人工檢查」。要完整跑，建議用 Claude Code。

## 台灣版改了哪裡

| 原版 | 台灣版 | 為什麼 |
|---|---|---|
| 兩個獨立的 skill，各自出英文報告 | 一個流程串起兩個原版，加上台灣金鑰檢查，出一份合併報告 | 老闆要的是「能不能上線」，不是兩份技術報告 |
| 報告寫給資安人員（嚴重度、CVE、GHSA 編號） | 老闆版：紅黃綠燈、每項一句「客戶資料可能被誰看到或拿走」、要問工程師的問題、怎麼驗收 | 讀者是老闆，要能拿去跟工程師對話 |
| 種子規則偏通用（大寫 `SECRET`、`TOKEN`），不認得台灣服務 | 加 `scripts/tw_keys_scan.py` 和 `references/台灣常見金鑰.md`：綠界、LINE、電子發票、SHOPLINE、CYBERBIZ 的變數名、放錯的後果、正確放法，附官方文件 | 台灣小店最常串的就是這些；外洩的後果（假付款通知、用你的官方帳號傳詐騙訊息）要用台灣的情境講 |
| 不知道哪些是官方公開的測試金鑰 | 認得綠界官方文件公開的測試特店（例如 3002607），標黃燈並提醒「正式金鑰照這個放法就是紅燈」 | 避免誤判，也避免老闆以為「測試的沒關係」 |
| 沒有法規對照 | `references/台灣法規對照.md`：個資法第 27、29、48 條（現行有效版）、數位發展部個資安全維護管理辦法 | 讓老闆知道為什麼要處理；註明不是法律意見 |
| 英文 | 繁體中文 | 台灣使用者 |

原版的檢查方法、腳本、規則**沒有改**，也沒有複製進來；這個資料夾只加上面這一層。

## 免費版和進階服務

| | 免費版（這個資料夾） | 進階服務（WISE-Agent 瑋偲） |
|---|---|---|
| 內容 | skill、台灣金鑰腳本、報告範本、法規對照 | 我們幫你跑一次、陪你看報告、把問題翻成給工程師的修正清單 |
| 誰來跑 | 你自己或你的工程師 | 我們 |
| 授權 | CC BY-SA 4.0，可以自由使用、修改、再分享 | 服務，不是檔案 |
| 怎麼拿 | 就是這裡 | 加 LINE：<https://lin.ee/Pt4lODS> |

另外有一份瑋偲原創的〈外包交件資安驗收單〉，可以放進外包合約附件，在 LINE 輸入「驗收單」領取。

## 原作者與授權

- 改作自 **Trail of Bits** 的 [trailofbits/skills](https://github.com/trailofbits/skills)（commit `c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5`）中的 `supply-chain-risk-auditor` 與 `insecure-defaults`，原作授權 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。
- 本資料夾由 WISE-Agent 瑋偲（瑋偲有限公司）改作，**整個資料夾以 CC BY-SA 4.0 授權**，全文見 [`LICENSE`](LICENSE)；改了哪些見 [`NOTICE.md`](NOTICE.md)。
- 你可以自由使用、修改、再分享（包括商業用途），但要標示原作者與改作者、附上授權、標明你改了哪裡，而且改作也要用 CC BY-SA 4.0。
- Trail of Bits 沒有參與、也沒有背書這個台灣版。

## 免責

這不是法律意見，也不保證檢查過的程式沒有漏洞。網站有會員、金流、大量客戶資料時，上線前建議另外請專業資安公司做滲透測試。

# NOTICE

## 原作

- 作者：Trail of Bits（<https://www.trailofbits.com/>）
- 原 repo：<https://github.com/trailofbits/skills>
- 依據的版本：commit `c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5`（2026-12-10）
- 依據的部分：
  - `plugins/supply-chain-risk-auditor`（plugin 版本 2.0.4；作者 Spencer Michaels、Eric Quintero）
  - `plugins/insecure-defaults`（plugin 版本 2.0.3；作者 Trail of Bits）
- 原作授權：Creative Commons Attribution-ShareAlike 4.0 International（CC BY-SA 4.0），<https://creativecommons.org/licenses/by-sa/4.0/>

## 改作

- 改作者：WISE-Agent 瑋偲（瑋偲有限公司），<https://www.wise-agent.tw>
- 改作日期：2026-12-21
- 改作授權：CC BY-SA 4.0（全文見同資料夾 `LICENSE`）

### 改了哪些

1. **新寫 `SKILL.md`（繁體中文）**：把原版兩個 skill 串成一個「交件驗收」流程（確認有權檢查 → 找到或安裝原版 → 依原版方法跑 → 台灣金鑰檢查 → 老闆版報告）。原版的檢查方法與判斷規則（supply-chain-risk-auditor 的 collect／render 流程、insecure-defaults 的六類與 Report when／Skip when、驗證步驟）以摘要方式引用。
2. **新增 `templates/老闆版報告.md`**：把原版給資安人員的報告格式，改成紅黃綠燈、「客戶資料可能被誰看到或拿走」、要問工程師的問題、修好後怎麼驗收。
3. **新增 `references/台灣常見金鑰.md`**：台灣常見服務金鑰的辨識、外洩影響與正確放法（綠界 ECPay、LINE Messaging API、LINE Login、財政部電子發票 API、SHOPLINE、CYBERBIZ），附官方文件網址。
4. **新增 `references/台灣法規對照.md`**：個人資料保護法（現行有效條文）與數位發展部個資安全維護管理辦法的對照。
5. **新增 `scripts/tw_keys_scan.py`**：只讀檔、不連網的台灣金鑰與 CORS 掃描腳本，值一律遮罩。
6. 原版的程式碼、規則檔沒有複製進本資料夾，也沒有修改；使用時需要另外取得原版。

### 之前的修改紀錄

無（這是第一版改作）。

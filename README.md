# WISE-Agent 瑋偲：台灣版 AI skill 目錄

這裡是 WISE-Agent 瑋偲整理的台灣版 AI skill。我們每週挑一個對老闆營運有用的開源 skill，親自實測，再改成繁體中文、台灣法規和台灣平台的版本。

## 目錄

| skill | 一句話 | 授權 |
|---|---|---|
| [handover-security-check-tw](plugins/handover-security-check-tw/)（交件資安驗收・台灣版） | 外包或 AI 寫的程式上線前，用 Trail of Bits 的檢查流程跑一次，加查綠界、LINE 等台灣金鑰，產出老闆看得懂的紅黃綠燈報告 | CC BY-SA 4.0（改作自 trailofbits/skills） |
| [skill-safety-check-tw](plugins/skill-safety-check-tw/)（裝外掛前安檢・台灣版） | 安裝 AI 外掛前，用 NVIDIA SkillSpector 加查藏起來的中文指令，出一份老闆看得懂的紅黃綠燈報告 | Apache-2.0 |

**每個 skill 的授權寫在各自的資料夾裡**（`LICENSE`、`NOTICE.md`），不一定相同。改作自別人作品的，會沿用原作要求的授權。

## 怎麼安裝

### Claude Code

把要用的 skill 資料夾複製到 `.claude/skills/`：

```sh
# 只給某個專案用
cp -R plugins/handover-security-check-tw <你的專案>/.claude/skills/

# 你所有的專案都能用
cp -R plugins/handover-security-check-tw ~/.claude/skills/
```

有些 skill 需要先裝原作者的版本，各資料夾的 README 會寫。

### Claude 桌面版

1. 把 skill 資料夾壓成 zip（zip 裡第一層是那個資料夾，裡面有 `SKILL.md`）。
2. Claude 桌面版：先開啟程式執行功能，新版在 Plugins → Add → Upload plugin 上傳 zip；仍是舊版側欄的話，走 Customize → Skills → + → Upload a skill。

## 示範樣本

[examples/](examples/) 放的是實測用的陷阱樣本，只給掃描器掃，**不要安裝**。例如 [裝外掛前安檢的陷阱 skill](examples/skill-safety-check-tw/)。

---

### 由 WISE-Agent 瑋偲製作

我們替 5 人以下的公司和工作室上線 AI 營運助理：私訊回覆草稿、訂單排成出貨表、報價跟進、月底收支整理，送出前都等你確認。

想把公司的重複工作交給 AI？[LINE 免費詢問](https://lin.ee/Pt4lODS)・[官網](https://www.wise-agent.tw)・[更多免費工具](https://github.com/wise-agent)

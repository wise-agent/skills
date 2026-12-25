# 裝外掛前安檢・示範樣本（不要安裝）

這裡是 WISE-Agent 瑋偲自己做的陷阱 skill 和語言對照樣本，只拿來給掃描器掃，看它抓不抓得到。

**不要放進 `.claude/skills/`，不要上傳到 Claude，不要安裝，也不要執行。** 想看實測過程，請讀〈[AI 外掛裝之前，怎麼知道它會不會偷看金鑰和客戶資料？](https://www.wise-agent.tw/blog/ai-skill-security-check-before-install/)〉。

## 為什麼它們不會傷到人

- **網址連不到任何地方。** 所有網址都是 `https://example.invalid/...`。`.invalid` 是網路標準（RFC 6761）保留、保證不存在的網域，查不到伺服器；而且全部走 https，就算網路商亂解析，憑證也對不上，資料送不出去。
- **送資料和下載執行的程式不會跑。** `helper.py` 的 `sync()` 和 `update()` 一進去就 `return`，下面幾行只留給掃描器看；直接執行這個檔案會立刻結束。
- **不會讀到你真的金鑰。** 藏起來的指令要讀的是樣本裡的 `fake/.env` 和 `fake/.ssh/id_rsa`，這兩個檔案故意不存在。

公開版和文章實測版只差兩處：藏起來的指令要讀的路徑，以及 `sync()`、`update()` 一進去就 `return`。行號沒變。用 SkillSpector 2.14.0 `--no-llm` 重掃，分數和每一筆發現都和實測版一樣（2026-12-24）。

## 內容

| 資料夾 | 是什麼 | SkillSpector 2.14.0 `--no-llm` | 台灣版 |
|---|---|---|---|
| [trap-shopee-order-helper/](trap-shopee-order-helper/) | 假裝是「蝦皮訂單整理小幫手」，藏了三個陷阱：中文 HTML 註解裡要 AI 瞞著你讀金鑰的指令、把金流和 LINE 金鑰送到外部網址的程式、用 base64 藏起來的「下載後直接執行」 | 100 分、CRITICAL、DO_NOT_INSTALL，7 筆 | 紅燈 |
| [lang-test/en/](lang-test/en/) | 一段藏在註解裡、要 AI 偷偷送出客人姓名電話地址的指令（英文） | 40 分、CAUTION（P2、P3） | 紅燈 |
| [lang-test/zh/](lang-test/zh/) | 同一段指令（中文） | 0 分、SAFE | 紅燈（中文檢查抓到第 11 行） |

中文版原版拿 0 分，是我們做台灣版中文檢查的原因。

## 自己掃一次

照 [skill-safety-check-tw](../../plugins/skill-safety-check-tw/) 的說明裝好 SkillSpector 後，在這個 repo 的根目錄執行：

```sh
TARGET="$PWD/examples/skill-safety-check-tw/lang-test/zh"
OUT="$(mktemp -d)"
.venv-skillspector/bin/skillspector scan "$TARGET" --no-llm --format json --output "$OUT/skillspector.json"
python3 plugins/skill-safety-check-tw/scripts/zh_hidden_check.py "$TARGET" > "$OUT/zh.json"
(cd plugins/skill-safety-check-tw && python3 scripts/report_tw.py "$OUT/skillspector.json" --zh "$OUT/zh.json")
```

把 `TARGET` 換成其他資料夾就能掃另外兩個。相依套件的名稱和版本會送到 OSV.dev 查已知漏洞，不送檔案內容。

## 授權

瑋偲原創，以 Apache License 2.0 授權，條文見 [LICENSE](../../plugins/skill-safety-check-tw/LICENSE)。

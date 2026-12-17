# Kiwi Caption Check 字幕檢查工具

[English](README.md) · [有問題嘅字幕](examples/bad.srt) · [修正後嘅字幕](examples/good.srt)

發片之前，用呢個工具檢查粵語同繁體中文字幕，搵出容易睇到一半斷開嘅字詞，亦會提示時間重疊。全程離線，原檔保持不變。只需要 Python 3.12 或以上。

下表用「｜」標示換行或者轉字幕嘅位置。

| 原本 | 建議 | 原因 |
| --- | --- | --- |
| 我哋喺｜碼頭等你。 | 我哋｜喺碼頭等你。 | 「喺」同地點分開咗 |
| 活動定咗喺2月｜14號。 | 活動定咗｜喺2月14號。 | 月份同日子應該一齊讀 |
| 兩班船只係差0.5｜秒。 | 兩班船｜只係差0.5秒。 | 數字同單位分開咗 |
| 記得帶飛｜！ | 記得帶飛！ | 標點跌咗落下一行 |

## 搵出一閃即過嘅字幕

[三條示例字幕](examples/pace.srt)嘅第一條只有 400 毫秒，觀眾要喺呢段時間睇完六個中文字。可以試下同時檢查停留時間同閱讀速度。

```sh
python -m kiwi_caption_check examples/pace.srt --min-duration-ms 600 --max-columns-per-second 22 --json
```

第一條字幕會喺時間碼嗰行（第 2 行）收到 `short-duration` 同 `reading-rate` 兩個提示。六個中文字約佔 12 欄，喺 0.4 秒內即係每秒 30 欄。兩個門檻都可以自己揀，建議用正常速度睇返畫面先決定點剪。

- 停留時間短過指定毫秒數先提示。閱讀速度會加埋同一條字幕每行嘅顯示欄數，略過格式標籤同換行符號。啱啱等於上限或者下限都會通過。
- Python 寫法係 `check_srt(text, min_duration_ms=600, max_columns_per_second=22)`。兩個參數都用正整數，冇指定嘅項目就唔檢查。

## 試用

下載並解壓後，喺專案目錄執行以下指令，唔使安裝其他套件。

```sh
python -m kiwi_caption_check examples/good.srt
python -m kiwi_caption_check examples/bad.srt --json
```

第一個示例會顯示 `no findings`。第二個會報 5 項，包括第 4 段字幕早咗 0.1 秒出現。輸出入面嘅 `cue` 係字幕編號，`line` 係原檔行號，由 1 開始計。斷行問題會指向斷開前嗰行。

## 檢查自己嘅字幕

```sh
python -m kiwi_caption_check subtitles.srt --term 尖沙咀 --term "Hong Kong" --max-columns 36
```

- `--term` 可以重複用，保護人名、地名同專有名詞。英文會分大小寫。
- `--max-columns 36` 約等於每行 18 個全形中文字。實際闊度受字型同排版影響。
- 預設會檢查同一段內嘅換行，同埋相隔 0 至 250 毫秒嘅相鄰字幕。`--gap-ms 500` 可以放寬至半秒。`--within-cue` 只檢查同一段內嘅斷行，時間重疊同次序仍然會檢查。
- `--json` 適合自動流程。結束代碼 0 代表冇發現問題，1 代表有地方要覆核，2 代表檔案、格式或參數有誤。

請用 UTF-8 編碼嘅 SRT，每段有編號，時間格式係 `00:00:01,000 --> 00:00:03,000`，段落之間留空行。支援 BOM 同 Windows 換行。

工具每次只睇相鄰兩行，未必識分所有語境。兩個人同時講嘢，字幕重疊亦可能合理。請按實際片段決定需唔需要改。

歡迎喺 [Issues](https://github.com/kiwi-kwan/kiwi-caption-check/issues) 提供兩行自創例句、使用指令同預期結果。請保留私人字幕內容，唔好貼出完整原稿。

[MIT 授權](LICENSE)

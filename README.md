# Kiwi Caption Check

[繁體中文](README.zh-Hant.md) · [Try the sample](examples/bad.srt) · [Corrected subtitles](examples/good.srt)

Catch awkward line breaks in Cantonese and Traditional Chinese SRT subtitles
before publishing. Runs offline with Python 3.12+ and the standard library.
The checker reads one file and leaves the subtitles untouched.

A subtitle can be valid SRT and still be hard to read. These examples show
where to look. The vertical bar marks a line break or a change of cue.

| Before | Suggested edit | Rule |
| --- | --- | --- |
| 我哋喺｜碼頭等你。 | 我哋｜喺碼頭等你。 | `dangling-joiner` |
| 活動定咗喺2月｜14號。 | 活動定咗｜喺2月14號。 | `split-date` |
| 兩班船只係差0.5｜秒。 | 兩班船｜只係差0.5秒。 | `split-number` |
| 記得帶飛｜！ | 記得帶飛！ | `punctuation` |

## Run the examples

From the repository root, no installation is necessary.

```sh
python -m kiwi_caption_check examples/good.srt
python -m kiwi_caption_check examples/bad.srt --json
```

The first command exits with 0. The second intentionally exits with 1 and
reports five findings, including a 100 ms overlap. The first finding is

```json
{"code":"dangling-joiner","cue":1,"line":3,"message":"Keep 喺 with the following phrase."}
```

To install the command in a virtual environment, run `python -m pip install .`.
Then try it on your own UTF-8 SRT file.

```sh
kiwi-caption-check my-film.srt --term 尖沙咀 --term "Hong Kong" --max-columns 36
```

## Find captions that flash past

Try [a three-cue example](examples/pace.srt). The first cue shows six Chinese
characters in 400 ms. To check both display time and reading rate, run

```sh
python -m kiwi_caption_check examples/pace.srt --min-duration-ms 600 --max-columns-per-second 22 --json
```

Cue 1 triggers `short-duration` and `reading-rate` on timing line 2. Its
12 display columns in 0.4 seconds work out to 30 columns per second.
Both checks are optional. Choose thresholds for your audience and try
watching the flagged cues at normal speed before editing.

- The duration check flags cues shorter than the requested number of milliseconds.
- The rate check sums all visible lines using the same column estimate as
  `--max-columns`. It excludes formatting tags and line breaks. The comparison
  uses exact milliseconds. A cue exactly at either limit passes.
- In Python use `check_srt(text, min_duration_ms=600, max_columns_per_second=22)`.
  Both limits accept positive integers. Omit either to disable its check.

## Review settings

- **Breaks** are checked inside each cue and between successive cues with a
  gap of 0 to 250 ms, inclusive. Use `--gap-ms 500` for longer pauses or
  `--within-cue` for independent speakers. A finding points to the line before
  the break. Cue indexes come from the file and line numbers start at 1.
- **Terms** are literal and case-sensitive. Repeat `--term` to protect names
  and phrases (`split-term`). Cantonese checks cover 喺, 同 and 由 with
  exceptions for common words such as 自由 and 相同.
- **Width** is optional. `--max-columns 36` flags lines over about 18 full-width
  characters. Most Han characters count as two columns and ASCII as one.
  Font metrics, emoji and actual video layout can differ.
- **Timing** reports `overlap` and `out-of-order` even with `--within-cue`.
  Simultaneous speakers can overlap intentionally.
- **Automation** uses exit 0 for clean input, 1 for findings and 2 for a file,
  format or argument error. `--json` emits an array to stdout on 0 or 1.
  Errors go to stderr.

Use numbered UTF-8 SRT blocks with comma milliseconds and a blank line between
cues. BOM and CRLF are supported. Basic i, b, u and font tags are ignored.
These checks use patterns over two adjacent lines. They cannot determine
speaker intent, validate calendar dates or fully segment Chinese words.

## Python API

```python
from pathlib import Path
from kiwi_caption_check import check_srt

text = Path("examples/bad.srt").read_text(encoding="utf-8")
for finding in check_srt(text, terms=("尖沙咀",), max_columns=36, gap_ms=250):
    print(finding.line, finding.code, finding.message)
```

Pass `gap_ms=None` to check line breaks only within a cue. Malformed input
raises `kiwi_caption_check.SrtError`.

## Contributing

To report a missed break or a false alarm, open an issue with two invented
subtitle lines, the expected result and your command. Please keep private
transcripts out of reports. For tests, install pytest in a virtual environment
and run `python -m pytest -q` at the repository root.

[MIT license](LICENSE)

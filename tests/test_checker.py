import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from kiwi_caption_check import SrtError, check_srt
from kiwi_caption_check.__main__ import main


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
ONE = "1\n00:00:00,000 --> 00:00:01,000\n"
TWO = "2\n00:00:01,250 --> 00:00:02,000\n"


@pytest.fixture
def scratch():
    root = EXAMPLES.parent / "temp"
    root.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=root) as directory:
        yield Path(directory)


def test_bom_crlf_and_formatting_tags():
    source = "\ufeff\r\n7\r\n00:00:01,000 --> 00:00:02,000\r\n<i>聽日喺</i>\r\n海邊見"
    result = check_srt(source, max_columns=6)
    assert [(f.cue, f.line, f.code) for f in result] == [(7, 4, "dangling-joiner")]


def test_cross_cue_gap_and_custom_term():
    source = ONE + "我去尖沙\n\n" + TWO + "咀站"
    terms = ("尖沙咀",)
    assert check_srt(source) == []
    assert check_srt(source, terms=terms, gap_ms=249) == []
    assert check_srt(source, terms=terms, gap_ms=None) == []
    result = check_srt(source, terms=terms)
    assert [(f.cue, f.line, f.code) for f in result] == [(1, 3, "split-term")]


def test_touching_cues_and_within_cue_mode():
    source = ONE + "2月\n\n" + TWO.replace("01,250", "01,000") + "14號\n。"
    assert [f.code for f in check_srt(source, gap_ms=0)] == ["split-date", "punctuation"]
    assert [f.code for f in check_srt(source, gap_ms=None)] == ["punctuation"]


def test_nested_overlaps_and_reverse_order():
    source = ONE.replace("01,000", "05,000") + "喺\n\n" + TWO + "香港"
    source += "\n\n3\n00:00:03,000 --> 00:00:04,000\n第三句\n\n" + TWO + "第四句"
    assert [(f.line, f.code) for f in check_srt(source)] == [
        (6, "overlap"), (10, "overlap"), (14, "out-of-order")
    ]


@pytest.mark.parametrize("bad", [
    "", "\n", "WEBVTT", "1", ONE, ONE + "<i></i>",
    ONE.replace("01,000", "00,000") + "字幕",
    ONE.replace("01,000", "61,000") + "字幕",
    ONE.replace("00,000", "02,000") + "字幕",
    ONE.replace(",", ".") + "字幕",
    ONE + "字幕\n" + TWO + "缺少空行",
])
def test_malformed_srt(bad):
    with pytest.raises(SrtError):
        check_srt(bad)


def test_cli_examples(capsys):
    assert main([str(EXAMPLES / "bad.srt"), "--json"]) == 1
    issues = json.loads(capsys.readouterr().out)
    assert [(i["code"], i["line"]) for i in issues] == [
        ("dangling-joiner", 3), ("split-date", 8), ("split-number", 13),
        ("overlap", 17), ("punctuation", 18),
    ]
    assert main([str(EXAMPLES / "good.srt")]) == 0
    assert "no findings" in capsys.readouterr().out


def test_cli_options_and_preserving_source(scratch, capsys):
    path = scratch / "字幕.srt"
    text = ONE + "去銅鑼\n灣玩"
    path.write_text(text, encoding="utf-8")
    assert main([str(path), "--term", "銅鑼灣", "--max-columns", "5", "--within-cue"]) == 1
    output = capsys.readouterr().out
    assert "width" in output and "split-term" in output
    assert path.read_text(encoding="utf-8") == text


@pytest.mark.parametrize("args", [["--gap-ms", "-1"], ["--max-columns", "0"]])
def test_cli_limits(args, capsys):
    assert main([str(EXAMPLES / "good.srt"), *args]) == 2
    assert capsys.readouterr().err


def test_unreadable_file(scratch, capsys):
    path = scratch / "missing.srt"
    assert main([str(path), "--json"]) == 2
    path.write_bytes(b"\xff\xfe")
    assert main([str(path)]) == 2
    output = capsys.readouterr()
    assert output.out == "" and output.err

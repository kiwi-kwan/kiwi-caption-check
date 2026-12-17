import json
from pathlib import Path

import pytest

from kiwi_caption_check import check_srt
from kiwi_caption_check.__main__ import main
from kiwi_caption_check.rules import boundary_issues


def cue(milliseconds, text):
    return f"7\n00:00:00,000 --> 00:00:00,{milliseconds:03d}\n{text}"


def test_same_cue_different_checks():
    text = cue(400, "<i>聽朝</i>\n記得帶遮")
    assert check_srt(text) == []
    result = check_srt(text, min_duration_ms=600, max_columns_per_second=22, gap_ms=None)
    assert [(f.cue, f.line, f.code) for f in result] == [
        (7, 2, "short-duration"), (7, 2, "reading-rate")
    ]
    assert "12 columns in 400 ms" in result[1].message
    assert all("聽朝" not in f.message for f in result)


@pytest.mark.parametrize("duration,codes", [
    (599, ["short-duration", "reading-rate"]), (600, []), (601, []),
])
def test_precise_limits(duration, codes):
    result = check_srt(cue(duration, "巴士A1"), min_duration_ms=600, max_columns_per_second=10)
    assert [f.code for f in result] == codes


@pytest.mark.parametrize("key", ["min_duration_ms", "max_columns_per_second"])
@pytest.mark.parametrize("invalid", [0, -1, True, 1.2])
def test_positive_integer_limits(key, invalid):
    with pytest.raises(ValueError, match=key):
        check_srt(cue(400, "出發"), **{key: invalid})


def test_adjective_and_joiner():
    assert boundary_issues("顏色唔同", "形狀一樣") == []
    assert boundary_issues("佢同", "朋友出發")[0][0] == "dangling-joiner"


def test_pace_example(capsys):
    path = str(Path(__file__).resolve().parents[1] / "examples" / "pace.srt")
    assert main([path, "--json", "--min-duration-ms", "600", "--max-columns-per-second", "22"]) == 1
    assert [(f["cue"], f["code"]) for f in json.loads(capsys.readouterr().out)] == [
        (1, "short-duration"), (1, "reading-rate")
    ]
    assert main([path, "--min-duration-ms", "0"]) == 2
    assert "positive integer" in capsys.readouterr().err

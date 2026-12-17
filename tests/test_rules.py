"""Exercise boundary rules on synthetic Traditional Chinese captions."""

import pytest

from kiwi_caption_check.rules import boundary_issues, display_width


@pytest.mark.parametrize(
    "value, code",
    [
        ("2月4日", "split-date"),
        ("二月十四號", "split-date"),
        ("二〇二六年十二月三十一日", "split-date"),
        ("2026年10月1號", "split-date"),
        ("2026 年 10 月 1 日", "split-date"),
        ("2026-12-08", "split-date"),
        ("2026/1/4", "split-date"),
        ("差0.5秒", "split-number"),
        ("HK$3,300.25", "split-number"),
        ("9.5億美元", "split-number"),
        ("三點五公里", "split-number"),
        ("60 GB", "split-number"),
        ("17:30:15", "split-number"),
        ("12％", "split-number"),
    ],
)
def test_all_internal_breaks(value, code):
    for pos in range(1, len(value)):
        issues = boundary_issues("例子：" + value[:pos], value[pos:] + "左右")
        assert [issue[0] for issue in issues] == [code], (value, pos)


@pytest.mark.parametrize("left", ["我喺", "明天由", "你同"])
def test_cantonese_joiners(left):
    assert boundary_issues(left, "朋友")[0][0] == "dangling-joiner"


@pytest.mark.parametrize(
    "left, right",
    [
        ("佢有理由", "保持沉默"),
        ("答案相同", "先進下一輪"),
        ("書名係", "《春天》"),
        ("已經過咗2月4日", "下個月再見"),
        ("我等咗10分鐘", "終於開門"),
        ("", "  ，"),
        ("  喺 ", "  "),
    ],
)
def test_no_warning(left, right):
    assert boundary_issues(left, right) == []


@pytest.mark.parametrize("left, right", [("佢話「  ", "好」"), ("未完", " ，繼續")])
def test_punctuation(left, right):
    assert boundary_issues(left, right)[0][0] == "punctuation"


def test_terms_are_literal_and_only_match_across_a_break():
    terms = ("A+B", "哈哈")
    assert boundary_issues("A+", "B", terms)[0][0] == "split-term"
    assert boundary_issues("哈哈", "哈", terms)[0][0] == "split-term"
    assert boundary_issues("A+B", "哈哈", terms) == []
    assert boundary_issues("AA", "B", terms) == []
    assert boundary_issues("到達New", "York後", ("New York",))[0][0] == "split-term"
    assert boundary_issues("你", "好", (" ", "", "好")) == []


def test_width():
    assert display_width("中文，A1 e\u0301") == 10
    assert display_width("a\u200bb") == 2

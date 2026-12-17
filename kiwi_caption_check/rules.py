"""Heuristics for line and cue boundaries in Traditional Chinese subtitles."""

import re
import unicodedata


_YEAR = r"[\d零〇一二三四五六七八九]{4}"
_MONTH = r"[\d一二三四五六七八九十]{1,2}"
_DAY = r"[\d一二三四五六七八九十廿卅]{1,3}"
_DATE = re.compile(
    rf"{_YEAR}\s*年(?:\s*{_MONTH}\s*月(?:\s*{_DAY}\s*[日號])?)?"
    rf"|{_MONTH}\s*月\s*{_DAY}\s*[日號]"
    r"|\d{4}[-/]\d{1,2}[-/]\d{1,2}"
)
_QUANTITY = re.compile(
    r"\d{1,2}:\d{2}(?::\d{2})?"
    r"|(?:差\s*)?(?:(?:HK\$|US\$|NT\$|[$€£¥]|港幣|新台幣|人民幣)\s*)?"
    r"(?:\d+(?:,\d{3})*(?:\.\d+)?|[零〇一二兩三四五六七八九十百千萬億]+(?:點[零一二三四五六七八九]+)?)"
    r"(?:\s*(?:萬億|[百千][萬億]?|萬|億))?"
    r"(?:\s*(?:港元|美元|台幣|日圓|英鎊|歐元|元|%|％|分鐘|秒|小時|個鐘|天|日|號|月|年|"
    r"公里|公尺|公斤|人|個|次|[KMGT]B(?![A-Za-z])))?"
)
_OPENING = tuple("「『（《〈【〔([“")
_CLOSING = tuple("，。！？；：、」』）》〉】〕)]”.,!?;:")
_JOINER_EXCEPTIONS = (
    "理由", "自由", "緣由", "事由", "原由", "來由",
    "不同", "唔同", "相同", "一同", "共同", "合同", "認同", "贊同", "如同", "等同",
)


def display_width(text: str) -> int:
    """Estimate terminal columns. Font shaping and emoji clusters may vary."""
    return sum(
        2 if unicodedata.east_asian_width(ch) in "WF" else 1
        for ch in text
        if unicodedata.category(ch) not in {"Mn", "Me", "Cf"}
    )


def _crosses(pattern: re.Pattern[str], text: str, cut: int) -> bool:
    return any(m.start() < cut < m.end() for m in pattern.finditer(text))


def boundary_issues(
    left: str, right: str, terms: tuple[str, ...] = ()
) -> list[tuple[str, str]]:
    """Return one finding per applicable rule at a single break."""
    left, right = left.rstrip(), right.lstrip()
    if not left or not right:
        return []
    text = left + right
    cut = len(left)
    issues = []
    if _crosses(_DATE, text, cut):
        issues.append(("split-date", "Keep the calendar date together."))
    elif _crosses(_QUANTITY, text, cut):
        issues.append(("split-number", "Keep the time or quantity together."))
    elif left.endswith(_OPENING) or right.startswith(_CLOSING):
        issues.append(("punctuation", "Keep punctuation with its adjacent text."))

    # Search for occurrences straddling the break, even with repeated text.
    # A space inside a Latin name may have been replaced by the line break.
    for term in terms:
        term = term.strip()
        if len(term) < 2:
            continue
        start = max(0, cut - len(term) + 1)
        end = cut + len(term) - 1
        if text.find(term, start, end) >= 0 or (
            " " in term and term in left[start:] + " " + right[:len(term) - 1]
        ):
            issues.append(("split-term", f"Keep the term {term!r} together."))
            break
    if left.endswith(("喺", "同", "由")) and not left.endswith(_JOINER_EXCEPTIONS):
        issues.append(("dangling-joiner", f"Keep {left[-1]} with the following phrase."))
    return issues

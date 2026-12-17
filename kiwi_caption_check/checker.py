"""Parse SRT blocks without changing the source or losing file line numbers."""

from collections.abc import Iterator
from dataclasses import dataclass
import re

from .rules import boundary_issues, display_width


class SrtError(ValueError):
    """The input cannot be reliably interpreted as numbered SRT cues."""


@dataclass(frozen=True)
class Finding:
    code: str
    cue: int
    line: int
    message: str


@dataclass(frozen=True)
class _Cue:
    number: int
    start: int
    end: int
    timing_line: int
    lines: tuple[str, ...]


_TIME = r"([0-9]{2,6}):([0-5][0-9]):([0-5][0-9]),([0-9]{3})"
_TIMING = re.compile(rf"{_TIME}\s*-->\s*{_TIME}")
_TAG = re.compile(r"</?(?:i|b|u|font)(?:\s+[^>]*)?>", re.IGNORECASE)


def _millis(hours: str, minutes: str, seconds: str, millis: str) -> int:
    return ((int(hours) * 60 + int(minutes)) * 60 + int(seconds)) * 1000 + int(millis)


def _parse(source: str) -> Iterator[_Cue]:
    rows = source.removeprefix("\ufeff").splitlines()
    pos = 0
    while pos < len(rows):
        if not rows[pos].strip():
            pos += 1
            continue
        index = rows[pos].strip()
        if not re.fullmatch(r"[0-9]{1,9}", index):
            raise SrtError(f"Line {pos + 1} needs a numeric cue index.")
        pos += 1
        timing_line = pos + 1
        match = _TIMING.fullmatch(rows[pos].strip()) if pos < len(rows) else None
        if not match:
            raise SrtError(f"Line {timing_line} needs HH:MM:SS,mmm --> HH:MM:SS,mmm.")
        start = _millis(*match.groups()[:4])
        end = _millis(*match.groups()[4:])
        if end <= start:
            raise SrtError(f"Line {timing_line} needs an end time after its start.")
        pos += 1
        lines = []
        while pos < len(rows) and rows[pos].strip():
            if _TIMING.fullmatch(rows[pos].strip()):
                raise SrtError(f"Missing blank line before the cue at line {pos + 1}.")
            lines.append(_TAG.sub("", rows[pos]).strip())
            pos += 1
        if not any(lines):
            raise SrtError(f"Missing subtitle text after line {timing_line}.")
        yield _Cue(int(index), start, end, timing_line, tuple(lines))


def check_srt(
    source: str,
    *,
    terms: tuple[str, ...] = (),
    max_columns: int | None = None,
    gap_ms: int | None = 250,
    min_duration_ms: int | None = None,
    max_columns_per_second: int | None = None,
) -> list[Finding]:
    """Return review suggestions. Line numbers start at one, before tag removal.

    Use gap_ms=None to skip linguistic checks across cues. Timing and width
    checks remain active. A break belongs to the line on its left. Duration
    and reading-rate checks are opt-in and point to the cue's timing line.
    """
    if max_columns is not None and max_columns <= 0:
        raise ValueError("max_columns must be positive")
    if gap_ms is not None and gap_ms < 0:
        raise ValueError("gap_ms cannot be negative")
    for name, limit in (("min_duration_ms", min_duration_ms),
                        ("max_columns_per_second", max_columns_per_second)):
        if limit is not None and (type(limit) is not int or limit <= 0):
            raise ValueError(f"{name} must be a positive integer")
    findings = []
    previous = None
    latest_end = 0
    for cue in _parse(source):
        if previous is not None:
            gap = cue.start - previous.end
            if gap_ms is not None and 0 <= gap <= gap_ms:
                for code, message in boundary_issues(previous.lines[-1], cue.lines[0], terms):
                    findings.append(Finding(
                        code, previous.number, previous.timing_line + len(previous.lines), message
                    ))
            if cue.start < previous.start:
                findings.append(Finding(
                    "out-of-order", cue.number, cue.timing_line, "Start time moves backwards."
                ))
            elif cue.start < latest_end:
                findings.append(Finding(
                    "overlap", cue.number, cue.timing_line, "An earlier cue is still visible."
                ))
        duration = cue.end - cue.start
        if min_duration_ms is not None and duration < min_duration_ms:
            findings.append(Finding(
                "short-duration", cue.number, cue.timing_line,
                f"Visible for {duration} ms, minimum {min_duration_ms} ms."
            ))
        if max_columns_per_second is not None:
            columns = sum(display_width(line) for line in cue.lines)
            # Compare exact products so a rounded speed never masks a finding.
            if columns * 1000 > max_columns_per_second * duration:
                findings.append(Finding(
                    "reading-rate", cue.number, cue.timing_line,
                    f"{columns} columns in {duration} ms, limit {max_columns_per_second} columns/s."
                ))
        for i, line in enumerate(cue.lines):
            line_number = cue.timing_line + 1 + i
            if max_columns is not None and (width := display_width(line)) > max_columns:
                findings.append(Finding(
                    "width", cue.number, line_number, f"Estimated {width} columns, limit {max_columns}."
                ))
            if i + 1 < len(cue.lines):
                for code, message in boundary_issues(line, cue.lines[i + 1], terms):
                    findings.append(Finding(code, cue.number, line_number, message))
        previous = cue
        latest_end = max(latest_end, cue.end)
    if previous is None:
        raise SrtError("No subtitle cues found.")
    return findings

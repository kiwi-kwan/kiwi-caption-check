"""Console entry point."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from .checker import check_srt


def main(argv: list[str] | None = None) -> int:
    # Windows can otherwise use a legacy code page for redirected output.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure") and not stream.isatty():
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Check UTF-8 SRT subtitles offline.")
    parser.add_argument("path", type=Path, help="numbered SRT file")
    parser.add_argument("--term", action="append", default=[], help="protect a phrase (repeatable)")
    parser.add_argument("--max-columns", type=int, help="maximum estimated line width")
    parser.add_argument("--min-duration-ms", type=int, help="minimum cue duration in milliseconds")
    parser.add_argument("--max-columns-per-second", type=int, help="maximum estimated reading rate for the whole cue")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--gap-ms", type=int, default=250, help="maximum cue gap in ms (default 250)")
    group.add_argument("--within-cue", action="store_true", help="skip breaks between cues")
    parser.add_argument("--json", action="store_true", help="write findings as a JSON array")
    args = parser.parse_args(argv)
    try:
        findings = check_srt(
            args.path.read_text(encoding="utf-8-sig"),
            terms=tuple(args.term),
            max_columns=args.max_columns,
            min_duration_ms=args.min_duration_ms,
            max_columns_per_second=args.max_columns_per_second,
            gap_ms=None if args.within_cue else args.gap_ms,
        )
    except (OSError, ValueError) as exc:
        print(f"{args.path}: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps([asdict(item) for item in findings], ensure_ascii=False, indent=2))
    elif findings:
        for item in findings:
            print(f"{args.path}:{item.line} [cue {item.cue}] {item.code}: {item.message}")
    else:
        print(f"{args.path}: no findings")
    return int(bool(findings))


if __name__ == "__main__":
    raise SystemExit(main())

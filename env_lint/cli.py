"""CLI entry point for env-lint."""
from __future__ import annotations

import sys
from pathlib import Path

import argparse

from . import __version__
from .rules import Severity, lint


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="env-lint",
        description="Lint .env files for missing keys, weak secrets, and common mistakes.",
    )
    p.add_argument("env_file", nargs="?", default=".env", help="Path to .env file (default: .env)")
    p.add_argument(
        "--example",
        "-e",
        metavar="FILE",
        default=None,
        help="Path to .env.example to check for missing/undocumented keys",
    )
    p.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero on warnings as well as errors",
    )
    p.add_argument(
        "--check-lowercase",
        action="store_true",
        help="Warn when key names contain lowercase letters",
    )
    p.add_argument(
        "--undocumented",
        action="store_true",
        help="Warn about keys not present in .env.example (requires --example)",
    )
    p.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI color output",
    )
    p.add_argument(
        "--version", "-V", action="version", version=f"env-lint {__version__}"
    )
    return p


# ANSI colors
_RESET = "\033[0m"
_RED = "\033[31m"
_YELLOW = "\033[33m"
_CYAN = "\033[36m"
_BOLD = "\033[1m"
_GREEN = "\033[32m"


def colorize(text: str, color: str, no_color: bool) -> str:
    if no_color or not sys.stdout.isatty():
        return text
    return f"{color}{text}{_RESET}"


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    env_path = Path(args.env_file)
    if not env_path.exists():
        print(
            colorize(f"Error: file not found: {env_path}", _RED, args.no_color),
            file=sys.stderr,
        )
        return 2

    # Auto-detect .env.example if not specified and not disabled
    example_path: Path | None = None
    if args.example:
        example_path = Path(args.example)
        if not example_path.exists():
            print(
                colorize(f"Error: example file not found: {example_path}", _RED, args.no_color),
                file=sys.stderr,
            )
            return 2
    else:
        # Auto-detect: look for .env.example next to the env file
        candidate = env_path.parent / ".env.example"
        if candidate.exists():
            example_path = candidate

    if args.undocumented and example_path is None:
        print(
            colorize("Error: --undocumented requires --example or a sibling .env.example", _RED, args.no_color),
            file=sys.stderr,
        )
        return 2

    issues = lint(
        env_path,
        example_path=example_path,
        check_lowercase=args.check_lowercase,
        check_undocumented=args.undocumented,
    )

    if not issues:
        print(colorize(f"✓ {env_path}: no issues found", _GREEN, args.no_color))
        return 0

    error_count = 0
    warning_count = 0
    info_count = 0

    for issue in issues:
        if issue.severity == Severity.ERROR:
            color = _RED
            error_count += 1
        elif issue.severity == Severity.WARNING:
            color = _YELLOW
            warning_count += 1
        else:
            color = _CYAN
            info_count += 1

        label = colorize(f"[{issue.severity.value.upper()}]", color, args.no_color)
        loc = f"line {issue.line_num}: " if issue.line_num else ""
        key_tag = f"[{issue.key}] " if issue.key else ""
        rule_tag = colorize(f"({issue.rule})", _CYAN, args.no_color)
        print(f"{label} {loc}{key_tag}{issue.message} {rule_tag}")

    print()
    parts = []
    if error_count:
        parts.append(colorize(f"{error_count} error{'s' if error_count > 1 else ''}", _RED, args.no_color))
    if warning_count:
        parts.append(colorize(f"{warning_count} warning{'s' if warning_count > 1 else ''}", _YELLOW, args.no_color))
    if info_count:
        parts.append(colorize(f"{info_count} info{'s' if info_count > 1 else ''}", _CYAN, args.no_color))

    summary = f"{env_path}: " + ", ".join(parts)
    print(summary)

    if error_count > 0:
        return 1
    if args.strict and warning_count > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

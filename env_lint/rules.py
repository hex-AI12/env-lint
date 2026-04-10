"""Lint rules for .env files."""
from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from .parser import EnvEntry, ParseResult, parse_env_file


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class LintIssue:
    severity: Severity
    rule: str
    message: str
    line_num: int | None = None
    key: str | None = None

    def __str__(self) -> str:
        loc = f"line {self.line_num}: " if self.line_num else ""
        key = f"[{self.key}] " if self.key else ""
        return f"[{self.severity.value.upper()}] {loc}{key}{self.message}"


# ── Individual rule functions ─────────────────────────────────────────────────

def rule_duplicate_keys(entries: list[EnvEntry]) -> list[LintIssue]:
    """Detect keys defined more than once."""
    seen: dict[str, int] = {}
    issues = []
    for e in entries:
        if e.is_comment or e.is_blank:
            continue
        if e.key in seen:
            issues.append(
                LintIssue(
                    Severity.ERROR,
                    "duplicate-key",
                    f"Key '{e.key}' is already defined at line {seen[e.key]}",
                    line_num=e.line_num,
                    key=e.key,
                )
            )
        else:
            seen[e.key] = e.line_num
    return issues


def rule_empty_value(entries: list[EnvEntry]) -> list[LintIssue]:
    """Warn about keys with empty values (common mistake)."""
    issues = []
    for e in entries:
        if e.is_comment or e.is_blank:
            continue
        if e.value is not None and e.value == "":
            issues.append(
                LintIssue(
                    Severity.WARNING,
                    "empty-value",
                    f"Value for '{e.key}' is empty",
                    line_num=e.line_num,
                    key=e.key,
                )
            )
    return issues


def rule_no_value(entries: list[EnvEntry]) -> list[LintIssue]:
    """Warn about bare keys with no equals sign."""
    issues = []
    for e in entries:
        if e.is_comment or e.is_blank:
            continue
        if e.value is None:
            issues.append(
                LintIssue(
                    Severity.WARNING,
                    "no-value",
                    f"Key '{e.key}' has no value (missing '=')",
                    line_num=e.line_num,
                    key=e.key,
                )
            )
    return issues


# Patterns that suggest a key contains sensitive data
_SECRET_KEY_PATTERNS = re.compile(
    r"(SECRET|PASSWORD|PASSWD|PASS|TOKEN|API_KEY|APIKEY|PRIVATE|AUTH|CREDENTIAL|CERT|KEY)",
    re.IGNORECASE,
)

# Placeholder/example values that should never go to prod
_PLACEHOLDER_VALUES = {
    "changeme",
    "password",
    "secret",
    "example",
    "test",
    "dummy",
    "todo",
    "fixme",
    "replace_me",
    "your_secret_here",
    "your-secret-here",
    "xxx",
    "abc123",
    "1234",
    "12345",
    "123456",
    "admin",
    "root",
    "letmein",
}


def rule_weak_secret(entries: list[EnvEntry]) -> list[LintIssue]:
    """Flag secrets that look suspiciously short or are obvious placeholders."""
    issues = []
    for e in entries:
        if e.is_comment or e.is_blank or e.value is None or e.value == "":
            continue
        if not _SECRET_KEY_PATTERNS.search(e.key):
            continue
        val = e.value.strip()
        if val.lower() in _PLACEHOLDER_VALUES:
            issues.append(
                LintIssue(
                    Severity.ERROR,
                    "weak-secret",
                    f"'{e.key}' looks like a placeholder value: {val!r}",
                    line_num=e.line_num,
                    key=e.key,
                )
            )
        elif len(val) < 8:
            issues.append(
                LintIssue(
                    Severity.WARNING,
                    "weak-secret",
                    f"'{e.key}' value seems too short for a secret ({len(val)} chars)",
                    line_num=e.line_num,
                    key=e.key,
                )
            )
    return issues


def rule_invalid_key_name(entries: list[EnvEntry]) -> list[LintIssue]:
    """Warn about keys with lowercase letters (convention: ALL_CAPS)."""
    issues = []
    for e in entries:
        if e.is_comment or e.is_blank:
            continue
        if e.key and re.search(r"[a-z]", e.key):
            issues.append(
                LintIssue(
                    Severity.INFO,
                    "lowercase-key",
                    f"Key '{e.key}' uses lowercase letters (convention is ALL_CAPS)",
                    line_num=e.line_num,
                    key=e.key,
                )
            )
    return issues


def rule_unquoted_special_chars(entries: list[EnvEntry]) -> list[LintIssue]:
    """Flag values with special characters that should probably be quoted."""
    issues = []
    _SPECIAL = re.compile(r"[\s#&|;<>$`\\!]")
    for e in entries:
        if e.is_comment or e.is_blank or e.value is None or e.value == "":
            continue
        raw_val = e.raw.split("=", 1)[1] if "=" in e.raw else ""
        # If already quoted, skip
        if raw_val and raw_val.strip() and raw_val.strip()[0] in ('"', "'"):
            continue
        if _SPECIAL.search(e.value):
            issues.append(
                LintIssue(
                    Severity.WARNING,
                    "unquoted-special",
                    f"'{e.key}' value contains special characters and should be quoted",
                    line_num=e.line_num,
                    key=e.key,
                )
            )
    return issues


def rule_missing_from_example(
    entries: list[EnvEntry], example_result: ParseResult
) -> list[LintIssue]:
    """Report keys in .env.example that are missing from .env."""
    issues = []
    present_keys = {e.key for e in entries if not e.is_comment and not e.is_blank}
    for e in example_result.entries:
        if e.is_comment or e.is_blank:
            continue
        if e.key not in present_keys:
            issues.append(
                LintIssue(
                    Severity.ERROR,
                    "missing-key",
                    f"Key '{e.key}' is in .env.example but missing from .env",
                    key=e.key,
                )
            )
    return issues


def rule_extra_not_in_example(
    entries: list[EnvEntry], example_result: ParseResult
) -> list[LintIssue]:
    """Report keys in .env that aren't in .env.example (might be undocumented)."""
    issues = []
    example_keys = {
        e.key for e in example_result.entries if not e.is_comment and not e.is_blank
    }
    for e in entries:
        if e.is_comment or e.is_blank:
            continue
        if e.key not in example_keys:
            issues.append(
                LintIssue(
                    Severity.INFO,
                    "undocumented-key",
                    f"Key '{e.key}' is not in .env.example (undocumented)",
                    line_num=e.line_num,
                    key=e.key,
                )
            )
    return issues


# ── Main lint function ────────────────────────────────────────────────────────

def lint(
    env_path: Path,
    example_path: Path | None = None,
    check_lowercase: bool = False,
    check_undocumented: bool = False,
) -> list[LintIssue]:
    """Run all rules against an env file. Returns sorted list of issues."""
    result = parse_env_file(env_path)
    issues: list[LintIssue] = []

    # Parse errors become lint errors
    for err in result.errors:
        issues.append(LintIssue(Severity.ERROR, "parse-error", err))

    entries = result.entries
    issues += rule_duplicate_keys(entries)
    issues += rule_empty_value(entries)
    issues += rule_no_value(entries)
    issues += rule_weak_secret(entries)
    issues += rule_unquoted_special_chars(entries)

    if check_lowercase:
        issues += rule_invalid_key_name(entries)

    if example_path and example_path.exists():
        example_result = parse_env_file(example_path)
        issues += rule_missing_from_example(entries, example_result)
        if check_undocumented:
            issues += rule_extra_not_in_example(entries, example_result)

    # Sort by line number (issues with no line go last)
    issues.sort(key=lambda i: (i.line_num is None, i.line_num or 0))
    return issues

"""Parser for .env files."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class EnvEntry:
    key: str
    value: str | None  # None = key with no value (bare key)
    line_num: int
    raw: str
    is_comment: bool = False
    is_blank: bool = False


@dataclass
class ParseResult:
    entries: list[EnvEntry] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def keys(self) -> list[str]:
        return [e.key for e in self.entries if not e.is_comment and not e.is_blank]


# Strips an unquoted inline comment from a raw value string.
# Matches whitespace followed by '#' and anything after, but only when the
# value is not already surrounded by quotes (handled separately).
_INLINE_COMMENT_RE = re.compile(r"(?:^|(?<=\S))[ \t]+#.*$")

# Matches: KEY=value, KEY="value", KEY='value', export KEY=value
_ENTRY_RE = re.compile(
    r"""^
    (?:export\s+)?          # optional export
    ([A-Za-z_][A-Za-z0-9_]*)  # key
    \s*=\s*                 # equals with optional spaces
    (.*)                    # value (may be quoted or empty)
    $""",
    re.VERBOSE,
)

_KEY_ONLY_RE = re.compile(r"^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)$")


def _strip_quotes(value: str) -> str:
    """Strip surrounding single or double quotes from a value."""
    if len(value) >= 2:
        if (value[0] == '"' and value[-1] == '"') or (
            value[0] == "'" and value[-1] == "'"
        ):
            return value[1:-1]
    return value


def parse_env_file(path: Path) -> ParseResult:
    result = ParseResult()
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        result.errors.append(f"File is not valid UTF-8: {path}")
        return result
    except OSError as e:
        result.errors.append(str(e))
        return result

    for line_num, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()

        if not line:
            result.entries.append(
                EnvEntry(key="", value=None, line_num=line_num, raw=raw, is_blank=True)
            )
            continue

        if line.startswith("#"):
            result.entries.append(
                EnvEntry(
                    key=line, value=None, line_num=line_num, raw=raw, is_comment=True
                )
            )
            continue

        m = _ENTRY_RE.match(line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            # Remove inline comment — only for unquoted values.
            # Use a regex that requires whitespace before '#' so URLs
            # containing bare '#' (e.g. https://host/path#anchor) are
            # not accidentally truncated.
            if val and not (val[0] in ('"', "'") and val.endswith(val[0])):
                val = _INLINE_COMMENT_RE.sub("", val).rstrip()
            val = _strip_quotes(val)
            result.entries.append(
                EnvEntry(key=key, value=val, line_num=line_num, raw=raw)
            )
            continue

        m2 = _KEY_ONLY_RE.match(line)
        if m2:
            result.entries.append(
                EnvEntry(key=m2.group(1), value=None, line_num=line_num, raw=raw)
            )
            continue

        result.errors.append(f"Line {line_num}: unparseable: {raw!r}")

    return result

"""Tests for lint rules."""
import pytest
from pathlib import Path
from env_lint.rules import lint, Severity


def write_env(tmp_path: Path, content: str, name: str = ".env") -> Path:
    f = tmp_path / name
    f.write_text(content)
    return f


# ── duplicate-key ─────────────────────────────────────────────────────────────

def test_duplicate_key(tmp_path):
    f = write_env(tmp_path, "FOO=bar\nFOO=baz\n")
    issues = lint(f)
    rules = [i.rule for i in issues]
    assert "duplicate-key" in rules


def test_no_duplicate_key(tmp_path):
    f = write_env(tmp_path, "FOO=bar\nBAZ=baz\n")
    issues = lint(f)
    assert not any(i.rule == "duplicate-key" for i in issues)


# ── empty-value ──────────────────────────────────────────────────────────────

def test_empty_value_warning(tmp_path):
    f = write_env(tmp_path, "SOME_KEY=\n")
    issues = lint(f)
    assert any(i.rule == "empty-value" for i in issues)


def test_empty_value_not_secret_is_warning(tmp_path):
    f = write_env(tmp_path, "SOME_KEY=\n")
    issues = lint(f)
    issue = next(i for i in issues if i.rule == "empty-value")
    assert issue.severity == Severity.WARNING


# ── weak-secret ──────────────────────────────────────────────────────────────

def test_placeholder_password(tmp_path):
    f = write_env(tmp_path, "DB_PASSWORD=changeme\n")
    issues = lint(f)
    assert any(i.rule == "weak-secret" and i.severity == Severity.ERROR for i in issues)


def test_short_secret(tmp_path):
    f = write_env(tmp_path, "API_KEY=abc\n")
    issues = lint(f)
    assert any(i.rule == "weak-secret" and i.severity == Severity.WARNING for i in issues)


def test_good_secret(tmp_path):
    f = write_env(tmp_path, "API_KEY=s3cur3long_r4ndom_v4lu3\n")
    issues = lint(f)
    assert not any(i.rule == "weak-secret" for i in issues)


def test_non_secret_key_not_flagged(tmp_path):
    f = write_env(tmp_path, "PORT=changeme\n")
    issues = lint(f)
    assert not any(i.rule == "weak-secret" for i in issues)


# ── missing-key ──────────────────────────────────────────────────────────────

def test_missing_key_from_example(tmp_path):
    env_file = write_env(tmp_path, "FOO=bar\n")
    example_file = write_env(tmp_path, "FOO=\nBAR=\n", ".env.example")
    issues = lint(env_file, example_path=example_file)
    assert any(i.rule == "missing-key" and i.key == "BAR" for i in issues)


def test_no_missing_key(tmp_path):
    env_file = write_env(tmp_path, "FOO=bar\nBAR=baz\n")
    example_file = write_env(tmp_path, "FOO=\nBAR=\n", ".env.example")
    issues = lint(env_file, example_path=example_file)
    assert not any(i.rule == "missing-key" for i in issues)


# ── undocumented-key ──────────────────────────────────────────────────────────

def test_undocumented_key(tmp_path):
    env_file = write_env(tmp_path, "FOO=bar\nSECRET_KEY=abc123xyz\n")
    example_file = write_env(tmp_path, "FOO=\n", ".env.example")
    issues = lint(env_file, example_path=example_file, check_undocumented=True)
    assert any(i.rule == "undocumented-key" and i.key == "SECRET_KEY" for i in issues)


# ── lowercase-key ─────────────────────────────────────────────────────────────

def test_lowercase_key_info(tmp_path):
    f = write_env(tmp_path, "myKey=value\n")
    issues = lint(f, check_lowercase=True)
    assert any(i.rule == "lowercase-key" for i in issues)


def test_uppercase_key_no_issue(tmp_path):
    f = write_env(tmp_path, "MY_KEY=value\n")
    issues = lint(f, check_lowercase=True)
    assert not any(i.rule == "lowercase-key" for i in issues)


# ── clean file ────────────────────────────────────────────────────────────────

def test_clean_file_no_issues(tmp_path):
    f = write_env(tmp_path, "# App config\nDATABASE_URL=postgresql://localhost/mydb\nPORT=5432\nDEBUG=false\n")
    issues = lint(f)
    assert issues == []


# ── unquoted-special ─────────────────────────────────────────────────────────

def test_unquoted_special_chars(tmp_path):
    f = write_env(tmp_path, "GREETING=hello world\n")
    issues = lint(f)
    assert any(i.rule == "unquoted-special" for i in issues)


def test_quoted_special_chars_ok(tmp_path):
    f = write_env(tmp_path, 'GREETING="hello world"\n')
    issues = lint(f)
    assert not any(i.rule == "unquoted-special" for i in issues)

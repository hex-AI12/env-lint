"""Tests for the .env parser."""
import pytest
from pathlib import Path
from env_lint.parser import parse_env_file, EnvEntry


def write_env(tmp_path: Path, content: str) -> Path:
    f = tmp_path / ".env"
    f.write_text(content)
    return f


def test_basic_key_value(tmp_path):
    f = write_env(tmp_path, "FOO=bar\nBAZ=qux\n")
    result = parse_env_file(f)
    assert len(result.entries) == 2
    assert result.entries[0].key == "FOO"
    assert result.entries[0].value == "bar"
    assert result.entries[1].key == "BAZ"
    assert result.entries[1].value == "qux"


def test_quoted_values(tmp_path):
    f = write_env(tmp_path, 'SECRET="my secret value"\nTOKEN=\'abc\'\n')
    result = parse_env_file(f)
    assert result.entries[0].value == "my secret value"
    assert result.entries[1].value == "abc"


def test_empty_value(tmp_path):
    f = write_env(tmp_path, "EMPTY=\n")
    result = parse_env_file(f)
    assert result.entries[0].value == ""


def test_comment_lines(tmp_path):
    f = write_env(tmp_path, "# This is a comment\nFOO=bar\n")
    result = parse_env_file(f)
    assert result.entries[0].is_comment
    assert result.entries[1].key == "FOO"


def test_blank_lines(tmp_path):
    f = write_env(tmp_path, "FOO=bar\n\nBAZ=qux\n")
    result = parse_env_file(f)
    assert result.entries[1].is_blank


def test_export_prefix(tmp_path):
    f = write_env(tmp_path, "export API_KEY=abc123\n")
    result = parse_env_file(f)
    assert result.entries[0].key == "API_KEY"
    assert result.entries[0].value == "abc123"


def test_inline_comment_stripped(tmp_path):
    f = write_env(tmp_path, "PORT=8080 # http port\n")
    result = parse_env_file(f)
    assert result.entries[0].value == "8080"


def test_keys_property(tmp_path):
    f = write_env(tmp_path, "# comment\nFOO=bar\nBAZ=qux\n")
    result = parse_env_file(f)
    assert result.keys == ["FOO", "BAZ"]


def test_file_not_found():
    result = parse_env_file(Path("/nonexistent/.env"))
    assert len(result.errors) > 0


def test_inline_comment_preserves_hash_in_value(tmp_path):
    """A '#' not preceded by whitespace must NOT be treated as a comment.

    Old code: val.split(' #')[0] would incorrectly chop
    'postgres://host/db#sslmode=require' at the bare '#'.
    """
    f = write_env(tmp_path, "DATABASE_URL=postgres://host/db#sslmode=require\n")
    result = parse_env_file(f)
    assert result.entries[0].value == "postgres://host/db#sslmode=require"


def test_inline_comment_with_whitespace_before_hash(tmp_path):
    """A '#' preceded by whitespace should still be stripped as a comment."""
    f = write_env(tmp_path, "PORT=8080 # web port\n")
    result = parse_env_file(f)
    assert result.entries[0].value == "8080"

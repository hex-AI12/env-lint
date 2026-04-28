"""Tests for env-lint CLI behavior."""
from pathlib import Path

from env_lint.cli import main


def write_env(tmp_path: Path, content: str, name: str = ".env") -> Path:
    f = tmp_path / name
    f.write_text(content)
    return f


def test_missing_explicit_example_is_an_error(tmp_path, capsys):
    env_file = write_env(tmp_path, "FOO=bar\n")
    missing_example = tmp_path / "missing.example"

    code = main([str(env_file), "--example", str(missing_example), "--no-color"])

    captured = capsys.readouterr()
    assert code == 2
    assert "example file not found" in captured.err


def test_undocumented_requires_example_context(tmp_path, capsys):
    env_file = write_env(tmp_path, "FOO=bar\n")

    code = main([str(env_file), "--undocumented", "--no-color"])

    captured = capsys.readouterr()
    assert code == 2
    assert "--undocumented requires" in captured.err


def test_undocumented_uses_autodetected_example(tmp_path, capsys):
    env_file = write_env(tmp_path, "FOO=bar\nEXTRA=yes\n")
    write_env(tmp_path, "FOO=\n", ".env.example")

    code = main([str(env_file), "--undocumented", "--no-color"])

    captured = capsys.readouterr()
    assert code == 0
    assert "undocumented-key" in captured.out

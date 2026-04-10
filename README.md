# env-lint

A fast, zero-dependency CLI linter for `.env` files. Catch missing required keys, weak secrets, duplicate definitions, and common formatting mistakes before they bite you in production.

## Features

- 🔑 **Missing key detection** — compare against `.env.example` to ensure all required keys are set
- 🔐 **Weak secret detection** — flags placeholder passwords and short secrets
- 📋 **Duplicate key warnings** — catches keys defined multiple times (last-wins bugs)
- ⚠️ **Empty value warnings** — highlights unset vars that might cause runtime errors
- 🔤 **Special character warnings** — values with spaces/special chars that need quoting
- 📌 **Undocumented key detection** — find keys in `.env` not in `.env.example`
- 🎨 **Color output** — severity-coded terminal output (errors red, warnings yellow, info cyan)

## Installation

```bash
pip install env-lint
```

Or run directly:

```bash
pipx install env-lint
```

## Usage

```bash
# Lint .env in current directory (auto-detects .env.example)
env-lint

# Lint a specific file
env-lint path/to/.env

# Specify example file
env-lint .env --example .env.example

# Fail on warnings too (good for CI)
env-lint --strict

# Show undocumented keys
env-lint --undocumented

# Check for lowercase key names
env-lint --check-lowercase

# No color (for CI logs)
env-lint --no-color
```

## Example Output

```
[ERROR] line 3: [DB_PASSWORD] 'DB_PASSWORD' looks like a placeholder value: 'changeme' (weak-secret)
[ERROR] line 7: [API_KEY] Key 'API_KEY' is already defined at line 2 (duplicate-key)
[WARNING] line 9: [REDIS_URL] Value for 'REDIS_URL' is empty (empty-value)
[ERROR] [STRIPE_SECRET] Key 'STRIPE_SECRET' is in .env.example but missing from .env (missing-key)

.env: 3 errors, 1 warning
```

## Rules

| Rule | Severity | Description |
|------|----------|-------------|
| `duplicate-key` | ERROR | Key defined more than once |
| `missing-key` | ERROR | Key in `.env.example` missing from `.env` |
| `weak-secret` | ERROR/WARNING | Placeholder or too-short secret value |
| `parse-error` | ERROR | File cannot be parsed |
| `empty-value` | WARNING | Key has an empty value |
| `no-value` | WARNING | Key has no `=` (bare key) |
| `unquoted-special` | WARNING | Value has special chars and should be quoted |
| `undocumented-key` | INFO | Key in `.env` not found in `.env.example` |
| `lowercase-key` | INFO | Key name uses lowercase letters |

## Exit Codes

| Code | Meaning |
|------|---------|
| `0` | No issues (or only info/warnings without `--strict`) |
| `1` | Errors found (or warnings with `--strict`) |
| `2` | File not found |

## Pre-commit Integration

```yaml
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: env-lint
        name: env-lint
        entry: env-lint
        language: python
        files: '\.env$'
        args: [--strict]
```

## License

MIT

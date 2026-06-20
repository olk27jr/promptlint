# promptlint

promptlint checks prompt markdown files before they reach a model: empty
sections, duplicated headings, oversized lines, and an approximate token
budget. It is stdlib Python only, so the whole tool is one small package.

## Quick start

```console
$ python -m promptlint.cli prompts/*.md --max-tokens 800
prompts/system.md:14: empty-section: section 'Examples' has no body
prompts/system.md:22: duplicate-heading: heading 'Rules' first used on line 4
checked 3 file(s), 2140 estimated tokens, 2 finding(s)
```

Exit code 0 means clean, 1 means findings, 2 means the invocation itself was
wrong.

## Rules

Each file is parsed into sections at `#`..`######` headings, then every rule
runs over the parsed document or the raw text:

| Rule | Trigger |
| --- | --- |
| `empty-section` | heading with no non-blank body lines |
| `duplicate-heading` | same heading text, case and spacing folded |
| `long-line` | single line longer than `--max-line` |
| `token-budget` | file estimate above `--max-tokens` |
| `no-headings` | file contains no markdown heading |

Token counts assume four characters per token. They are for catching drift,
not for billing.

## Options

| Flag | Default | Purpose |
| --- | --- | --- |
| `--max-tokens N` | 800 | per-file token budget |
| `--max-line N` | 200 | longest allowed line |
| `--json` | off | print findings as JSON |
| `--db PATH` | off | record the run in a sqlite file |
| `--history N` | off | print the last N runs and exit |

Directory arguments expand recursively for `*.md`, so `promptlint prompts`
works without shell globs. JSON output is one object per finding:

```console
$ python -m promptlint.cli prompts --max-line 120 --json
[
  {
    "path": "prompts/review.md",
    "line": 31,
    "rule": "long-line",
    "message": "line is 168 chars, limit 120"
  }
]
```

## Run history

Passing `--db` keeps one row per run in a sqlite table, which helps when
linting runs in a loop over a prompt directory:

```console
$ python -m promptlint.cli prompts --db .promptlint.db
$ python -m promptlint.cli prompts --db .promptlint.db --history 3
2024-05-02T09:14:11+00:00  files=4  findings=0  tokens=1830
```

The database is a single plain file; copy it aside like any other backup.

## Project layout

- `promptlint/rules.py` parses markdown and holds the rule functions
- `promptlint/cli.py` handles arguments, reporting, exit codes, history
- `tests/test_rules.py` unittest coverage for every rule

## Development

```console
$ python -m unittest discover -s tests -v
$ python -m py_compile promptlint/*.py
```

Source and issues: https://github.com/olk27jr/promptlint

Released under the MIT license; see `LICENSE`.

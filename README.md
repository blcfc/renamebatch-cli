# renamebatch-cli

`renamebatch-cli` is a small command-line utility for batch file renaming. It builds a deterministic plan, prints the preview, and only then applies changes. The implementation uses the Python standard library and keeps the naming rule deliberately narrow: one prefix, one zero-padded sequence, and the original file suffix.

## Quick start

Run a preview first:

```sh
python -m src.renamebatch photos/ --prefix trip- --start 1 --dry-run
```

Example output:

```text
photos/IMG_0042.jpg -> trip-001.jpg
photos/IMG_0043.jpg -> trip-002.jpg
photos/IMG_0044.jpg -> trip-003.jpg
```

Remove `--dry-run` to apply the plan.

```sh
python -m src.renamebatch photos/ --prefix trip- --start 1
```

## How it works

1. `collect_files` selects regular files with a glob pattern.
2. `build_plan` sorts candidates by parent directory and lowercase name.
3. Each target is formed from the prefix, a zero-padded number, and the source suffix.
4. `apply_plan` checks for existing targets before each rename.

The plan is computed before any filesystem change, so a conflict stops the command before the first rename.

## Options

| Option | Default | Purpose |
| --- | --- | --- |
| `directory` | required | Directory to scan. |
| `--prefix` | required | Text before the sequence number. |
| `--start` | `1` | First number in the sequence. |
| `--digits` | `3` | Zero-padding width. |
| `--pattern` | `*` | Glob used to select files. |
| `--recursive` | off | Include nested directories. |
| `--dry-run` | off | Print the plan without renaming. |
| `--json` | off | Emit the plan as JSON. |

Exit codes are `0` for a completed or previewed plan and `2` for invalid input or a target conflict.

## Examples

Rename only JPEG files:

```sh
python -m src.renamebatch photos/ --prefix trip- --pattern '*.jpg' --start 10
```

Inspect the machine-readable plan:

```sh
python -m src.renamebatch photos/ --prefix trip- --json --dry-run
```

## Project layout

- `src/renamebatch.py` contains the planner, renderer, CLI, and rename loop.
- `tests/test_renamebatch.py` covers ordering, conflicts, previews, and real renames.
- `pyproject.toml` records package metadata.

## Development and tests

```sh
python -m unittest discover -s tests
```

The test suite uses temporary directories and does not touch the working tree.

## Limitations

The tool does not recurse into hidden directories unless `--recursive` is set, and it does not rewrite file contents. Existing targets are treated as conflicts rather than overwritten. The MIT license is in `LICENSE`.

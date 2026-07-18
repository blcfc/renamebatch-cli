'''Batch rename files with a numbered prefix and a dry-run preview.'''

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

DEFAULT_DIGITS = 3


@dataclass(frozen=True)
class RenamePlan:
    '''One source and target pair.'''

    source: Path
    target: Path

    def as_dict(self) -> dict[str, str]:
        return {'source': str(self.source), 'target': str(self.target)}


class RenameBatchError(Exception):
    '''Raised when input or a target conflicts with the current tree.'''


def _sort_key(path: Path) -> tuple[str, str]:
    return (str(path.parent).lower(), path.name.lower())


def collect_files(
    directory: Path,
    pattern: str = '*',
    recursive: bool = False,
) -> list[Path]:
    '''Return regular files in a stable order.'''
    if not directory.exists():
        raise RenameBatchError(f'directory does not exist: {directory}')
    if not directory.is_dir():
        raise RenameBatchError(f'not a directory: {directory}')
    iterator: Iterable[Path] = (
        directory.rglob(pattern) if recursive else directory.glob(pattern)
    )
    files = [path for path in iterator if path.is_file()]
    return sorted(files, key=_sort_key)


def _target_name(source: Path, prefix: str, number: int, digits: int) -> str:
    width = max(1, digits)
    return f'{prefix}{number:0{width}d}{source.suffix}'


def build_plan(
    directory: Path,
    prefix: str,
    start: int = 1,
    digits: int = DEFAULT_DIGITS,
    pattern: str = '*',
    recursive: bool = False,
) -> list[RenamePlan]:
    '''Build a rename plan without touching the filesystem.'''
    if start < 0:
        raise RenameBatchError('start must be zero or greater')
    if digits < 1:
        raise RenameBatchError('digits must be at least one')
    files = collect_files(directory, pattern=pattern, recursive=recursive)
    plan: list[RenamePlan] = []
    seen: set[Path] = set()
    for offset, source in enumerate(files):
        target = source.with_name(
            _target_name(source, prefix, start + offset, digits)
        )
        if target in seen:
            raise RenameBatchError(f'duplicate target: {target}')
        if target.exists():
            raise RenameBatchError(f'target already exists: {target}')
        if target == source:
            raise RenameBatchError(f'target matches source: {target}')
        seen.add(target)
        plan.append(RenamePlan(source=source, target=target))
    return plan


def render_plan(plan: Sequence[RenamePlan], as_json: bool = False) -> str:
    '''Render a plan for a terminal or JSON consumer.'''
    if as_json:
        return json.dumps([item.as_dict() for item in plan], indent=2)
    if not plan:
        return 'no files matched'
    return '\n'.join(f'{item.source} -> {item.target.name}' for item in plan)


def apply_plan(
    plan: Sequence[RenamePlan],
    dry_run: bool = False,
) -> list[RenamePlan]:
    '''Apply a plan, or return it unchanged in dry-run mode.'''
    if dry_run:
        return list(plan)
    completed: list[RenamePlan] = []
    for item in plan:
        if item.target.exists():
            raise RenameBatchError(
                f'target appeared before rename: {item.target}'
            )
        item.source.rename(item.target)
        completed.append(item)
    return completed


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog='renamebatch',
        description='Rename files with a numbered prefix.',
    )
    parser.add_argument(
        'directory',
        type=Path,
        help='directory containing files to rename',
    )
    parser.add_argument(
        '--prefix',
        required=True,
        help='text placed before the number',
    )
    parser.add_argument(
        '--start',
        type=int,
        default=1,
        help='first number in the sequence',
    )
    parser.add_argument(
        '--digits',
        type=int,
        default=DEFAULT_DIGITS,
        help='zero-padding width',
    )
    parser.add_argument(
        '--pattern',
        default='*',
        help='glob pattern used to select files',
    )
    parser.add_argument(
        '--recursive',
        action='store_true',
        help='include nested directories',
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='preview without renaming',
    )
    parser.add_argument(
        '--json',
        action='store_true',
        help='print the plan as JSON',
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        plan = build_plan(
            directory=args.directory,
            prefix=args.prefix,
            start=args.start,
            digits=args.digits,
            pattern=args.pattern,
            recursive=args.recursive,
        )
        print(render_plan(plan, as_json=args.json))
        apply_plan(plan, dry_run=args.dry_run)
    except RenameBatchError as exc:
        print(f'renamebatch: {exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

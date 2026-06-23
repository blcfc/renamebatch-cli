'''Batch rename files with a numbered prefix.'''

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

DEFAULT_DIGITS = 3


@dataclass(frozen=True)
class RenamePlan:
    '''One source and target pair.'''

    source: Path
    target: Path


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

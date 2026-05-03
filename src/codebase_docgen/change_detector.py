from __future__ import annotations

import subprocess
from pathlib import Path


def detect_changed_files(root: Path) -> list[Path]:
    git_root = _git_root(root)
    if git_root is None:
        return []

    commands = [
        ["git", "diff", "--name-only", "HEAD"],
        ["git", "diff", "--name-only", "--cached"],
        ["git", "ls-files", "--others", "--exclude-standard"],
    ]
    changed: list[Path] = []
    for command in commands:
        result = subprocess.run(
            command,
            cwd=git_root,
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            continue
        for line in result.stdout.splitlines():
            candidate = (git_root / line.strip()).resolve()
            if candidate.exists() and candidate not in changed:
                changed.append(candidate)
    return changed


def _git_root(root: Path) -> Path | None:
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    return Path(result.stdout.strip())

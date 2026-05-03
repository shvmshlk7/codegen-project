from __future__ import annotations

import subprocess
from pathlib import Path

from .change_detector import _git_root


def generate_changelog(root: Path, limit: int = 20) -> str:
    git_root = _git_root(root)
    if git_root is None:
        return "# Changelog\n\nGit history is not available for this folder.\n"

    result = subprocess.run(
        ["git", "log", f"-n{limit}", "--pretty=format:%h|%ad|%s", "--date=short"],
        cwd=git_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0 or not result.stdout.strip():
        return "# Changelog\n\nNo git commit history could be read.\n"

    lines = ["# Changelog", ""]
    for entry in result.stdout.splitlines():
        commit_hash, commit_date, subject = entry.split("|", maxsplit=2)
        lines.append(f"- `{commit_date}` `{commit_hash}` {subject}")
    lines.append("")
    return "\n".join(lines)

"""Find SKILL.md files under a path."""

from __future__ import annotations

import os
from typing import List

SKIP_DIRS = {
    ".git",
    ".hg",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    ".mypy_cache",
    ".pytest_cache",
    "dist",
    "build",
    ".tox",
}
SKILL_FILENAME = "SKILL.md"


def find_skills(root: str) -> List[str]:
    """Return every SKILL.md under ``root`` (or the file itself)."""
    root = os.path.abspath(os.path.expanduser(root))
    if os.path.isfile(root):
        return [root]
    found: List[str] = []
    for current, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(name for name in dirnames if name not in SKIP_DIRS and not name.startswith("."))
        for filename in sorted(filenames):
            if filename == SKILL_FILENAME:
                found.append(os.path.join(current, filename))
    return found

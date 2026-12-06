"""Create a new skill folder that already passes the linter."""

from __future__ import annotations

import os
import re

from .rules import lint_text

TEMPLATE = """---
name: {name}
description: {description}
---

# {title}

One paragraph on what this skill does, then the steps. Keep the body short:
anything long belongs in `references/` and gets linked from here.

## When to use it

- The user asks to ...
- You need to ...

## Steps

1. Read `references/checklist.md` if it exists.
2. Do the work.
3. Report what changed.

## Output

What the finished result should look like.
"""

DEFAULT_DESCRIPTION = (
    "Use when the user asks for {name}. Replace this sentence with what the skill "
    "does and the exact moment an agent should load it."
)


def title_from(name: str) -> str:
    return " ".join(part.capitalize() for part in name.split("-"))


def create(name: str, directory: str = ".", description: str = "", force: bool = False) -> str:
    """Write a new skill and return the path of the SKILL.md."""
    if not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", name):
        raise ValueError("name must be lowercase kebab-case, for example pdf-tools")
    skill_dir = os.path.join(os.path.abspath(directory), name)
    path = os.path.join(skill_dir, "SKILL.md")
    if os.path.exists(path) and not force:
        raise FileExistsError(f"{path} already exists (use --force to overwrite)")
    os.makedirs(os.path.join(skill_dir, "references"), exist_ok=True)
    text = TEMPLATE.format(
        name=name,
        title=title_from(name),
        description=(description or DEFAULT_DESCRIPTION.format(name=name)).strip(),
    )
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    guide = os.path.join(skill_dir, "references", "checklist.md")
    if not os.path.exists(guide):
        with open(guide, "w", encoding="utf-8") as handle:
            handle.write(f"# {title_from(name)} checklist\n\n- [ ] Replace this file with the real material.\n")
    return path


def self_check(path: str) -> str:
    with open(path, "r", encoding="utf-8") as handle:
        text = handle.read()
    directory = os.path.basename(os.path.dirname(path))
    report = lint_text(path, text, directory=directory)
    return f"created {path} ({report.score}/100, {report.grade})"

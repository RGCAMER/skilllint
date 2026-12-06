"""skilllint command line entry point."""

from __future__ import annotations

import argparse
import os
import sys
from typing import List, Optional

from . import __version__
from .discovery import find_skills
from .frontmatter import FrontmatterError, parse
from .report import render_json, render_rules, render_text
from .rules import lint_file
from .scaffold import create as create_skill
from .scaffold import self_check

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_USAGE = 2


def _names_by_file(paths: List[str]) -> dict:
    names = {}
    for path in paths:
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as handle:
                data, _ = parse(handle.read())
        except (OSError, FrontmatterError):
            continue
        name = data.get("name")
        if isinstance(name, str) and name:
            names[path] = name
    return names


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="skilllint",
        description="Lint Agent Skills (SKILL.md) and scaffold new ones that already pass.",
    )
    parser.add_argument("paths", nargs="*", help="Files or folders to scan (default: the current folder).")
    parser.add_argument("--json", action="store_true", help="JSON output.")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures.")
    parser.add_argument("--min-score", type=int, default=0, metavar="N", help="Fail below this score (0-100).")
    parser.add_argument("--quiet", action="store_true", help="Print only the summary line.")
    parser.add_argument("--no-color", action="store_true", help="Disable ANSI colors.")
    parser.add_argument("--list-rules", action="store_true", help="Print the rule table and exit.")
    parser.add_argument("--version", action="version", version=f"skilllint {__version__}")
    return parser


def run_lint(args) -> int:
    roots = args.paths or ["."]
    paths: List[str] = []
    for root in roots:
        if not os.path.exists(root):
            print(f"skilllint: {root} does not exist", file=sys.stderr)
            return EXIT_USAGE
        paths.extend(find_skills(root))
    paths = sorted(dict.fromkeys(paths))
    if not paths:
        print(f"skilllint: no SKILL.md found under {', '.join(roots)}")
        return EXIT_OK
    names = _names_by_file(paths)
    reports = []
    for path in paths:
        siblings = [name for other, name in names.items() if other != path]
        reports.append(lint_file(path, siblings=siblings))
    if args.json:
        print(render_json(reports))
    else:
        color = sys.stdout.isatty() and not args.no_color
        print(render_text(reports, color=color, quiet=args.quiet))
    if any(report.errors for report in reports):
        return EXIT_FINDINGS
    if args.strict and any(report.warnings for report in reports):
        return EXIT_FINDINGS
    if args.min_score and any(report.score < args.min_score for report in reports):
        return EXIT_FINDINGS
    return EXIT_OK


def run_new(argv: List[str]) -> int:
    parser = argparse.ArgumentParser(prog="skilllint new", description="Create a new skill folder.")
    parser.add_argument("name", help="Skill name, lowercase kebab-case.")
    parser.add_argument("--dir", default=".", help="Where to create the skill folder (default: .).")
    parser.add_argument("--description", default="", help="Frontmatter description.")
    parser.add_argument("--force", action="store_true", help="Overwrite an existing skill.")
    args = parser.parse_args(argv)
    try:
        path = create_skill(args.name, directory=args.dir, description=args.description, force=args.force)
    except (ValueError, FileExistsError) as exc:
        print(f"skilllint: {exc}", file=sys.stderr)
        return EXIT_USAGE
    print(self_check(path))
    return EXIT_OK


def main(argv: Optional[List[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "new":
        return run_new(argv[1:])
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.list_rules:
        print(render_rules())
        return EXIT_OK
    return run_lint(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

"""Output rendering for skilllint."""

from __future__ import annotations

import json
import os
from typing import List

from . import __version__
from .rules import RULES, SkillReport

COLORS = {
    "error": "\033[31m",
    "warning": "\033[33m",
    "info": "\033[36m",
    "bold": "\033[1m",
    "dim": "\033[2m",
    "reset": "\033[0m",
}


def _paint(text: str, color: str, enabled: bool) -> str:
    if not enabled:
        return text
    return f"{COLORS[color]}{text}{COLORS['reset']}"


def render_text(reports: List[SkillReport], color: bool = False, quiet: bool = False) -> str:
    lines: List[str] = []
    errors = sum(report.errors for report in reports)
    warnings = sum(report.warnings for report in reports)
    infos = sum(report.infos for report in reports)
    if not quiet:
        lines.append(_paint(f"skilllint {__version__}: {len(reports)} skill(s) checked", "bold", color))
        lines.append("")
        for report in sorted(reports, key=lambda item: item.path):
            grade_color = "error" if report.errors else ("warning" if report.warnings else "info")
            title = f"{os.path.relpath(report.path)}  {report.score}/100 {report.grade}"
            lines.append(_paint(title, grade_color if report.findings else "dim", color))
            for finding in report.findings:
                label = _paint(f"{finding.severity:<7}", finding.severity, color)
                location = f":{finding.line}" if finding.line else ""
                lines.append(f"  {label} {finding.rule}{location} {finding.message}")
                if finding.hint:
                    lines.append(_paint(f"          hint: {finding.hint}", "dim", color))
            if not report.findings:
                lines.append(_paint("  clean", "dim", color))
            lines.append("")
    summary = f"{errors} error(s), {warnings} warning(s), {infos} info across {len(reports)} skill(s)"
    lines.append(_paint(summary, "bold" if errors else "dim", color))
    return "\n".join(lines)


def render_json(reports: List[SkillReport]) -> str:
    payload = {
        "tool": "skilllint",
        "version": __version__,
        "skills": [report.to_dict() for report in reports],
        "summary": {
            "skills": len(reports),
            "errors": sum(report.errors for report in reports),
            "warnings": sum(report.warnings for report in reports),
            "infos": sum(report.infos for report in reports),
            "average_score": round(sum(report.score for report in reports) / len(reports), 1) if reports else 0,
        },
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def render_rules() -> str:
    rows = ["RULE   SEVERITY  NAME                       TITLE"]
    for rule in sorted(RULES):
        meta = RULES[rule]
        rows.append(f"{rule}  {meta['severity']:<9} {meta['name']:<26} {meta['title']}")
    return "\n".join(rows)

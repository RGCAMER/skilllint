"""The checks. Each rule is a plain function over the parsed skill."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional

from .frontmatter import FrontmatterError, parse

RULES: Dict[str, Dict[str, str]] = {
    "SK001": {"name": "missing-frontmatter", "severity": "error", "title": "SKILL.md does not start with a --- block"},
    "SK002": {"name": "invalid-frontmatter", "severity": "error", "title": "Frontmatter cannot be parsed"},
    "SK003": {"name": "missing-name", "severity": "error", "title": "No name in the frontmatter"},
    "SK004": {"name": "invalid-name", "severity": "error", "title": "Name is not lowercase kebab-case"},
    "SK005": {"name": "name-too-long", "severity": "error", "title": "Name is longer than 64 characters"},
    "SK006": {"name": "name-mismatch", "severity": "warning", "title": "Name does not match the folder name"},
    "SK007": {"name": "missing-description", "severity": "error", "title": "No description in the frontmatter"},
    "SK008": {"name": "description-too-long", "severity": "error", "title": "Description is longer than 1024 characters"},
    "SK009": {"name": "description-too-short", "severity": "warning", "title": "Description is too short to trigger reliably"},
    "SK010": {"name": "description-first-person", "severity": "warning", "title": "Description speaks in the first or second person"},
    "SK011": {"name": "description-no-trigger", "severity": "warning", "title": "Description never says when to use the skill"},
    "SK012": {"name": "body-too-long", "severity": "warning", "title": "Body is too large to load on every turn"},
    "SK013": {"name": "missing-reference", "severity": "error", "title": "Referenced file does not exist"},
    "SK014": {"name": "absolute-path", "severity": "warning", "title": "Body hardcodes an absolute path"},
    "SK015": {"name": "duplicate-name", "severity": "error", "title": "Two skills share the same name"},
    "SK016": {"name": "description-markup", "severity": "warning", "title": "Description contains markup"},
    "SK017": {"name": "allowed-tools-not-list", "severity": "error", "title": "allowed-tools is not a list"},
    "SK018": {"name": "empty-body", "severity": "error", "title": "Skill has no instructions"},
    "SK019": {"name": "body-no-headings", "severity": "info", "title": "Body has no headings to skim"},
}

NAME_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TRIGGER_CUES = ("use when", "use this", "use for", "use it when", "when the user", "when a user", "use whenever")
FIRST_PERSON = ("i ", "i'", "you ", "you'", "we ", "my ", "our ")
MARKUP = re.compile(r"(<[a-z/][^>]*>|\[[^\]]+\]\([^)]+\))")
MD_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
BACKTICK_PATH = re.compile(r"`([^`\n]+)`")
ABSOLUTE = re.compile(r"(/Users/|/home/|/var/|C:\\\\|~/|\$HOME)")
TOKEN_DIVISOR = 4
MAX_BODY_TOKENS = 5000

SEVERITY_PENALTY = {"error": 20, "warning": 5, "info": 1}


@dataclass
class Finding:
    rule: str
    message: str
    path: str
    line: int = 0
    hint: str = ""

    @property
    def severity(self) -> str:
        return RULES[self.rule]["severity"]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule": self.rule,
            "severity": self.severity,
            "message": self.message,
            "path": self.path,
            "line": self.line,
            "hint": self.hint,
        }


@dataclass
class SkillReport:
    path: str
    name: str = ""
    description: str = ""
    findings: List[Finding] = field(default_factory=list)

    @property
    def errors(self) -> int:
        return sum(1 for finding in self.findings if finding.severity == "error")

    @property
    def warnings(self) -> int:
        return sum(1 for finding in self.findings if finding.severity == "warning")

    @property
    def infos(self) -> int:
        return sum(1 for finding in self.findings if finding.severity == "info")

    @property
    def score(self) -> int:
        penalty = sum(SEVERITY_PENALTY[finding.severity] for finding in self.findings)
        return max(0, 100 - penalty)

    @property
    def grade(self) -> str:
        score = self.score
        if score >= 90:
            return "A"
        if score >= 80:
            return "B"
        if score >= 70:
            return "C"
        if score >= 60:
            return "D"
        return "F"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "path": self.path,
            "name": self.name,
            "score": self.score,
            "grade": self.grade,
            "errors": self.errors,
            "warnings": self.warnings,
            "infos": self.infos,
            "findings": [finding.to_dict() for finding in self.findings],
        }


def _add(report: SkillReport, rule: str, message: str, line: int = 0, hint: str = "") -> None:
    report.findings.append(Finding(rule=rule, message=message, path=report.path, line=line, hint=hint))


def _check_name(report: SkillReport, name: Any, directory: str) -> None:
    if name in (None, ""):
        _add(report, "SK003", "frontmatter has no 'name'", hint="Add name: my-skill-name")
        return
    if not isinstance(name, str):
        _add(report, "SK004", "name must be a string")
        return
    report.name = name
    if not NAME_PATTERN.match(name):
        _add(
            report,
            "SK004",
            f"name '{name}' is not lowercase kebab-case",
            hint="Use lowercase letters, digits and single hyphens, for example pdf-tools.",
        )
    if len(name) > 64:
        _add(report, "SK005", f"name is {len(name)} characters, the limit is 64")
    if directory and name != directory:
        _add(
            report,
            "SK006",
            f"name '{name}' does not match folder '{directory}'",
            hint="Agents load skills by folder; a mismatch makes the skill hard to find.",
        )


def _check_description(report: SkillReport, description: Any) -> None:
    if description in (None, "") or (isinstance(description, str) and not description.strip()):
        _add(
            report,
            "SK007",
            "frontmatter has no 'description'",
            hint="The description is the only thing the agent sees before loading the skill.",
        )
        return
    if not isinstance(description, str):
        _add(report, "SK007", "description must be a string")
        return
    text = description.strip()
    report.description = text
    if len(text) > 1024:
        _add(report, "SK008", f"description is {len(text)} characters, the limit is 1024")
    if len(text) < 40:
        _add(
            report,
            "SK009",
            f"description is only {len(text)} characters",
            hint="Say what the skill does and when to reach for it.",
        )
    lowered = text.lower()
    if lowered.startswith(FIRST_PERSON):
        _add(
            report,
            "SK010",
            "description starts in the first or second person",
            hint="Write it in the third person: 'Extracts text from PDFs. Use when ...'.",
        )
    if not any(cue in lowered for cue in TRIGGER_CUES):
        _add(
            report,
            "SK011",
            "description never says when to use the skill",
            hint="Include a trigger, for example 'Use when the user asks to ...'.",
        )
    if MARKUP.search(text):
        _add(report, "SK016", "description contains HTML or a markdown link")


def _iter_references(body: str) -> Iterable[str]:
    seen = set()
    for pattern in (MD_LINK, BACKTICK_PATH):
        for match in pattern.finditer(body):
            ref = match.group(1).strip()
            if ref in seen:
                continue
            seen.add(ref)
            yield ref


def _looks_like_path(ref: str) -> bool:
    if not ref or ref.startswith(("http://", "https://", "mailto:", "#", "tel:")):
        return False
    if any(token in ref for token in ("<", ">", "${", "*", " ", "|")):
        return False
    if "/" not in ref and "." not in ref:
        return False
    return bool(re.search(r"\.[A-Za-z0-9]{1,6}$", ref.split("#")[0]))


def _check_references(report: SkillReport, body: str, skill_dir: str) -> None:
    for ref in _iter_references(body):
        if not _looks_like_path(ref):
            continue
        target = ref.split("#", 1)[0]
        if os.path.isabs(target) or target.startswith("~"):
            continue
        if not os.path.exists(os.path.join(skill_dir, target)):
            _add(
                report,
                "SK013",
                f"references '{target}', which does not exist",
                hint="Broken references make the agent stop and ask instead of working.",
            )


def lint_text(path: str, text: str, directory: str = "", siblings: Iterable[str] = ()) -> SkillReport:
    """Lint one SKILL.md worth of text."""
    report = SkillReport(path=path)
    try:
        data, body = parse(text)
    except FrontmatterError as exc:
        rule = "SK001" if exc.message.startswith("file does not start") else "SK002"
        _add(report, rule, exc.message, line=exc.lineno, hint="Start the file with ---, the keys, then ---.")
        return report

    _check_name(report, data.get("name"), directory)
    _check_description(report, data.get("description"))

    allowed = data.get("allowed-tools", data.get("allowed_tools"))
    if allowed is not None and not isinstance(allowed, list):
        _add(report, "SK017", "allowed-tools should be a list, for example [Bash, Read]")

    body = body.strip()
    if len(body) < 20:
        _add(report, "SK018", "skill body has no instructions")
    else:
        tokens = len(body) // TOKEN_DIVISOR
        if tokens > MAX_BODY_TOKENS:
            _add(
                report,
                "SK012",
                f"body is about {tokens} tokens, over the {MAX_BODY_TOKENS} budget",
                hint="Move long material into references/ and link it from the body.",
            )
        if not re.search(r"^#{1,6} ", body, re.MULTILINE):
            _add(report, "SK019", "body has no markdown headings")
        if ABSOLUTE.search(body):
            _add(report, "SK014", "body hardcodes an absolute path", hint="Use paths relative to the skill folder.")
        _check_references(report, body, os.path.dirname(path) or ".")

    if report.name and report.name in set(siblings):
        _add(
            report,
            "SK015",
            f"another skill is also named '{report.name}'",
            hint="Give each skill a unique name so the agent knows which one to load.",
        )

    order = {"error": 0, "warning": 1, "info": 2}
    report.findings.sort(key=lambda finding: (order[finding.severity], finding.rule))
    return report


def lint_file(path: str, siblings: Iterable[str] = ()) -> SkillReport:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            text = handle.read()
    except OSError as exc:
        report = SkillReport(path=path)
        _add(report, "SK001", f"cannot read file: {exc.strerror or exc}")
        return report
    directory = os.path.basename(os.path.dirname(os.path.abspath(path)))
    return lint_text(path, text, directory=directory, siblings=siblings)

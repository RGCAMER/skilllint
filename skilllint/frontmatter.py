"""Read the YAML frontmatter of a SKILL.md file.

Skills are supposed to carry a tiny, predictable header: ``name``,
``description``, and a couple of optional keys. Pulling in PyYAML for that
would make a linter heavier than the files it checks, so this module parses the
small YAML subset skills actually use: scalars, quoted strings, block scalars
(``>``, ``|``), inline lists, and one level of nested maps or lists.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple


class FrontmatterError(ValueError):
    """Raised when the frontmatter cannot be read."""

    def __init__(self, message: str, lineno: int = 0) -> None:
        super().__init__(f"{message} (line {lineno})" if lineno else message)
        self.message = message
        self.lineno = lineno


BLOCK_MARKERS = {">", ">-", ">+", "|", "|-", "|+"}
INLINE_LIST = re.compile(r"^\[(.*)\]$")


def parse(text: str) -> Tuple[Dict[str, Any], str]:
    """Split a SKILL.md into (frontmatter dict, body)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise FrontmatterError("file does not start with a --- frontmatter block", 1)
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        raise FrontmatterError("frontmatter block is never closed with ---", 1)
    block = lines[1:end]
    body = "\n".join(lines[end + 1 :])
    return _parse_block(block, offset=2), body


def parse_file(path: str) -> Tuple[Dict[str, Any], str]:
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        return parse(handle.read())


def _strip_comment(value: str) -> str:
    out = []
    quote = ""
    for char in value:
        if quote:
            out.append(char)
            if char == quote:
                quote = ""
            continue
        if char in "\"'":
            quote = char
            out.append(char)
            continue
        if char == "#":
            break
        out.append(char)
    return "".join(out).rstrip()


def _scalar(raw: str, lineno: int) -> Any:
    value = _strip_comment(raw).strip()
    if not value:
        return ""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        inner = value[1:-1]
        if value[0] == '"':
            return inner.replace('\\"', '"').replace("\\\\", "\\")
        return inner.replace("''", "'")
    match = INLINE_LIST.match(value)
    if match:
        inner = match.group(1).strip()
        if not inner:
            return []
        return [_scalar(part.strip(), lineno) for part in _split_list(inner)]
    if value in {"true", "True"}:
        return True
    if value in {"false", "False"}:
        return False
    if value in {"null", "~", "None"}:
        return None
    return value


def _split_list(text: str) -> List[str]:
    parts: List[str] = []
    current = []
    quote = ""
    for char in text:
        if quote:
            current.append(char)
            if char == quote:
                quote = ""
            continue
        if char in "\"'":
            quote = char
            current.append(char)
            continue
        if char == ",":
            parts.append("".join(current))
            current = []
            continue
        current.append(char)
    parts.append("".join(current))
    return [part for part in parts if part.strip()]


def _fold(lines: List[str], style: str, chomp: str) -> str:
    indents = [len(line) - len(line.lstrip()) for line in lines if line.strip()]
    indent = min(indents) if indents else 0
    stripped = [line[indent:] if line.strip() else "" for line in lines]
    if style == ">":
        text = " ".join(line.strip() for line in stripped if line.strip())
    else:
        text = "\n".join(stripped)
    if chomp == "-":
        return text.rstrip()
    return text + "\n"


def _dedent(lines: List[str]) -> List[str]:
    indents = [len(line) - len(line.lstrip()) for line in lines if line.strip()]
    indent = min(indents) if indents else 0
    return [line[indent:] if line.strip() else "" for line in lines]


def _parse_nested(lines: List[str], offset: int) -> Any:
    dedented = _dedent(lines)
    first = next((line for line in dedented if line.strip()), "")
    if first.lstrip().startswith("- "):
        items: List[Any] = []
        for position, line in enumerate(dedented):
            text = line.strip()
            if not text:
                continue
            if not text.startswith("- "):
                raise FrontmatterError("expected a list item starting with '- '", offset + position)
            items.append(_scalar(text[2:], offset + position))
        return items
    return _parse_block(dedented, offset)


def _parse_block(lines: List[str], offset: int) -> Dict[str, Any]:
    data: Dict[str, Any] = {}
    index = 0
    while index < len(lines):
        raw = lines[index]
        if not raw.strip() or raw.lstrip().startswith("#"):
            index += 1
            continue
        if raw[0] in " \t":
            raise FrontmatterError("unexpected indentation", offset + index)
        if ":" not in raw:
            raise FrontmatterError("expected 'key: value'", offset + index)
        key, _, rest = raw.partition(":")
        key = key.strip()
        rest = rest.strip()
        if not key:
            raise FrontmatterError("empty key", offset + index)
        if rest in BLOCK_MARKERS:
            collected: List[str] = []
            cursor = index + 1
            while cursor < len(lines) and (not lines[cursor].strip() or lines[cursor][0] in " \t"):
                collected.append(lines[cursor])
                cursor += 1
            data[key] = _fold(collected, rest[0], rest[1:])
            index = cursor
            continue
        if not _strip_comment(rest).strip():
            collected = []
            cursor = index + 1
            while cursor < len(lines) and (not lines[cursor].strip() or lines[cursor][0] in " \t"):
                collected.append(lines[cursor])
                cursor += 1
            if any(line.strip() for line in collected):
                data[key] = _parse_nested(collected, offset + index + 1)
            else:
                data[key] = ""
            index = cursor
            continue
        data[key] = _scalar(rest, offset + index)
        index += 1
    return data

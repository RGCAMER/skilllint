# skilllint

**An agent only loads your skill if the `description` in `SKILL.md` convinces it to. Most descriptions do not. This checks yours in one second.**

[![CI](https://github.com/RGCAMER/skilllint/actions/workflows/ci.yml/badge.svg)](https://github.com/RGCAMER/skilllint/actions/workflows/ci.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero dependencies](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](#why-zero-dependencies)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Agent Skills are just folders with a `SKILL.md`: frontmatter the agent reads on every turn, and a body it loads only when the skill fires. That makes two failure modes expensive and invisible:

- The description is vague or written in the first person, so the agent never decides to load the skill. You shipped a skill nobody uses.
- The body points at `references/guide.md` that was renamed, so the agent stops mid-task and asks a question it should have answered itself.

`skilllint` finds both, scores each skill out of 100, and scaffolds new ones that already pass.

## Quick start

```bash
pipx install git+https://github.com/RGCAMER/skilllint.git
skilllint                     # every SKILL.md under the current folder
skilllint ~/.claude/skills    # or point it somewhere
```

Or from a clone, no install:

```bash
git clone https://github.com/RGCAMER/skilllint.git
cd skilllint
python3 -m skilllint examples
```

Output for [`examples/`](examples):

```text
skilllint 0.1.0: 2 skill(s) checked

examples/broken-skill/SKILL.md  45/100 F
  error   SK004 name 'PDF_Tools' is not lowercase kebab-case
          hint: Use lowercase letters, digits and single hyphens, for example pdf-tools.
  error   SK018 skill body has no instructions
  warning SK006 name 'PDF_Tools' does not match folder 'broken-skill'
          hint: Agents load skills by folder; a mismatch makes the skill hard to find.
  warning SK009 description is only 5 characters
          hint: Say what the skill does and when to reach for it.
  warning SK011 description never says when to use the skill
          hint: Include a trigger, for example 'Use when the user asks to ...'.

examples/pdf-tools/SKILL.md  100/100 A
  clean

2 error(s), 3 warning(s), 0 info across 2 skill(s)
```

Exit code is `1` on any error, so it works as a pre-commit hook or a CI gate.

## Create a skill that passes

```bash
skilllint new csv-cleaner
```

```text
created /your/project/csv-cleaner/SKILL.md (100/100, A)
```

It writes the folder, a `SKILL.md` with valid frontmatter, and a `references/checklist.md` placeholder, then lints what it wrote.

## Rules

| Rule | Severity | What it catches |
| --- | --- | --- |
| `SK001` | error | No `---` frontmatter block |
| `SK002` | error | Frontmatter that will not parse |
| `SK003` | error | No `name` |
| `SK004` | error | `name` is not lowercase kebab-case |
| `SK005` | error | `name` longer than 64 characters |
| `SK006` | warning | `name` does not match the folder name |
| `SK007` | error | No `description` |
| `SK008` | error | `description` longer than 1024 characters |
| `SK009` | warning | `description` under 40 characters |
| `SK010` | warning | `description` starts with I/you/we |
| `SK011` | warning | `description` never says when to use the skill |
| `SK012` | warning | Body over ~5000 tokens, so it cannot be loaded cheaply |
| `SK013` | error | Body links a file that does not exist |
| `SK014` | warning | Body hardcodes an absolute path |
| `SK015` | error | Two skills share the same name |
| `SK016` | warning | `description` contains HTML or a markdown link |
| `SK017` | error | `allowed-tools` is not a list |
| `SK018` | error | No instructions in the body |
| `SK019` | info | Body has no headings |

`skilllint --list-rules` prints the same table from the terminal.

## What a passing description looks like

```yaml
# no: the agent has no reason to load this
description: PDFs.

# no: first person, no trigger, and it repeats the name
description: I help with PDF files and document tasks.

# yes: what it does, then the exact moment to load it
description: Fills, splits, merges and extracts text from PDF files. Use when the user asks to work with a PDF, fill a form, split a document or pull text out of one.
```

Same for references. A body that says "read `references/checklist.md`" is only useful if that file still exists, which is `SK013`.

## Usage

```bash
skilllint                          # current folder
skilllint path/to/skill            # one skill folder
skilllint path/to/SKILL.md         # one file
skilllint skills --strict          # warnings fail too
skilllint skills --min-score 90    # fail below a score
skilllint skills --json            # machine readable
skilllint new my-skill --dir skills --description "Use when the user asks to ..."
```

Scores start at 100: an error costs 20, a warning 5, an info 1. Grades: A >= 90, B >= 80, C >= 70, D >= 60.

## In CI

```yaml
- name: Lint skills
  run: |
    pip install git+https://github.com/RGCAMER/skilllint.git
    skilllint skills --strict --min-score 80
```

## Why zero dependencies

A linter that drags in PyYAML to read five lines of frontmatter is bigger than the thing it checks. `skilllint` ships a small YAML-subset reader (scalars, quotes, block scalars, inline lists, one level of nesting) and nothing else. Standard library only, works offline, Python 3.8+.

## Tests

```bash
python3 -m unittest discover -s tests -t . -v
```

48 tests: the frontmatter reader, every rule, discovery, scoring, and the CLI contract including the scaffolder. CI runs them on Linux, macOS and Windows across Python 3.8, 3.10 and 3.12.

## License

MIT. See [LICENSE](LICENSE).

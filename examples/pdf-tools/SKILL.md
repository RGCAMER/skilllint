---
name: pdf-tools
description: Fills, splits, merges and extracts text from PDF files. Use when the user asks to work with a PDF, fill a form, split a document or pull text out of one.
allowed-tools: [Bash, Read, Write]
---

# PDF tools

## When to use it

- The user hands over a PDF and wants something changed or extracted.
- A form has to be filled and flattened.

## Steps

1. Read `references/checklist.md` before touching the file.
2. Run `scripts/fill.py` for forms, or `scripts/split.py --pages 1-3` for a split.
3. Open the result to confirm it is not corrupt.

## Output

A new file next to the original, plus a one-line summary of what changed.

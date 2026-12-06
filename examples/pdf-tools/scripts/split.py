#!/usr/bin/env python3
"""Split a PDF into single pages. Requires pypdf: pip install pypdf."""

import argparse
import os

from pypdf import PdfReader, PdfWriter


def main() -> None:
    parser = argparse.ArgumentParser(description="Split a PDF into one file per page.")
    parser.add_argument("pdf")
    parser.add_argument("--out", default=".", help="Output folder.")
    args = parser.parse_args()
    reader = PdfReader(args.pdf)
    stem = os.path.splitext(os.path.basename(args.pdf))[0]
    for index, page in enumerate(reader.pages, start=1):
        writer = PdfWriter()
        writer.add_page(page)
        target = os.path.join(args.out, f"{stem}-{index}.pdf")
        with open(target, "wb") as handle:
            writer.write(handle)
        print(target)


if __name__ == "__main__":
    main()

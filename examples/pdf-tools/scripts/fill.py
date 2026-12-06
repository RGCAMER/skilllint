#!/usr/bin/env python3
"""Fill an AcroForm PDF from a JSON file. Requires pypdf: pip install pypdf."""

import argparse
import json

from pypdf import PdfReader, PdfWriter


def main() -> None:
    parser = argparse.ArgumentParser(description="Fill PDF form fields from JSON.")
    parser.add_argument("pdf")
    parser.add_argument("values", help="JSON file of field name to value.")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    with open(args.values, encoding="utf-8") as handle:
        values = json.load(handle)
    reader = PdfReader(args.pdf)
    writer = PdfWriter()
    writer.append(reader)
    writer.update_page_form_field_values(writer.pages[0], values)
    with open(args.out, "wb") as handle:
        writer.write(handle)
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()

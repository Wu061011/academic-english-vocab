#!/usr/bin/env python3
"""Extract raw text from the Academic English PDF into a page-indexed JSON file."""
from __future__ import annotations

import json
import re
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
PDF_PATH = Path("/Users/wuzijun/Downloads/Acadamic english lessons.pdf")
OUT_PATH = ROOT / "data" / "raw_pages.json"


def clean_line(line: str) -> str:
    line = line.replace("\u00a0", " ").replace("\uf0a7", "•").replace("\uf0d8", "•")
    line = line.replace("\u25aa", "•")
    return re.sub(r"[ \t]+", " ", line).strip()


def main() -> None:
    doc = fitz.open(PDF_PATH)
    pages = []
    for i, page in enumerate(doc):
        raw = page.get_text("text")
        lines = [clean_line(line) for line in raw.splitlines() if clean_line(line)]
        pages.append(
            {
                "page": i + 1,
                "text": "\n".join(lines),
                "lines": lines,
                "chars": len(raw),
                "images": len(page.get_images(full=True)),
            }
        )
    OUT_PATH.write_text(json.dumps(pages, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(pages)} pages to {OUT_PATH}")


if __name__ == "__main__":
    main()

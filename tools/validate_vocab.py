#!/usr/bin/env python3
"""Data-integrity checks for the combined vocabulary dataset."""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "vocab.json"
CJK = re.compile(r"[\u3400-\u9fff]")


def main() -> None:
    payload = json.loads(DATA.read_text(encoding="utf-8"))
    words = payload["words"]
    meta = payload["meta"]
    errors: list[str] = []

    if len(words) != meta["total"]:
        errors.append(f"meta total {meta['total']} != {len(words)}")
    kinds = Counter(w["kind"] for w in words)
    for kind in ("core", "term", "phrase"):
        if kinds[kind] != meta[kind]:
            errors.append(f"meta {kind} {meta[kind]} != {kinds[kind]}")
    tiers = Counter(w.get("tier") for w in words)
    for tier in ("must", "recognize"):
        if tiers[tier] != meta.get(tier):
            errors.append(f"meta {tier} {meta.get(tier)} != {tiers[tier]}")
        if not tiers[tier]:
            errors.append(f"no cards in tier {tier}")
    ids = [w["id"] for w in words]
    if len(ids) != len(set(ids)):
        errors.append("duplicate ids")
    if sorted({w["chapter"] for w in words}) != list(range(1, 8)):
        errors.append("chapters are not 1..7")
    if len(meta["sections"]) != 20:
        errors.append(f"expected 20 sections, got {len(meta['sections'])}")
    if sum(s["count"] for s in meta["sections"]) != len(words):
        errors.append("section counts do not sum to total")

    for w in words:
        for field in ("id", "term", "pos", "meaning_zh", "chapter", "section", "chapter_title", "section_title", "kind", "tier"):
            if w.get(field) in (None, ""):
                errors.append(f"{w.get('id')}: empty {field}")
        if w.get("tier") not in ("must", "recognize"):
            errors.append(f"{w.get('id')}: bad tier {w.get('tier')}")
        if not (1 <= int(w["page"]) <= 366):
            errors.append(f"{w['id']}: page out of range {w['page']}")
        for field in ("definition_en", "example_en"):
            if CJK.search(w.get(field, "")):
                errors.append(f"{w['id']}: CJK leaked into {field}: {w[field][:60]}")
        for field in ("term", "meaning_zh", "definition_zh", "example_zh"):
            text = w.get(field, "")
            if "•" in text or "" in text or "▪" in text:
                errors.append(f"{w['id']}: bullet left in {field}")
            if "  " in text:
                errors.append(f"{w['id']}: double space in {field}")
        if w["kind"] == "core":
            for field in ("definition_en", "example_en"):
                if not w.get(field):
                    errors.append(f"{w['id']}: core missing {field}")
        if w["section"] not in {s["section"] for s in meta["sections"]}:
            errors.append(f"{w['id']}: unknown section {w['section']}")

    if errors:
        print(f"FAILED with {len(errors)} issues")
        for err in errors[:50]:
            print(" -", err)
        raise SystemExit(1)
    print(
        f"VOCAB OK: {len(words)} cards = {kinds['core']} core + "
        f"{kinds['term']} terms + {kinds['phrase']} phrases; "
        f"tier must={tiers['must']} / recognize={tiers['recognize']}; "
        f"{len(meta['sections'])} sections / 7 chapters"
    )


if __name__ == "__main__":
    main()

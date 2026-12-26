#!/usr/bin/env python3
"""Merge the core New Words deck and the curated glossary into the app dataset."""
from __future__ import annotations

import json
import re
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NW_PATH = ROOT / "data" / "nw_entries.json"
EXTRA_PATH = ROOT / "data" / "extra_entries.json"
OUT_JSON = ROOT / "data" / "vocab.json"
OUT_JS = ROOT / "data" / "vocab.js"

CHAPTER_TITLES = {
    1: "世界淡水资源",
    2: "给水系统",
    3: "水质",
    4: "水净化过程",
    5: "废水收集",
    6: "污水处理",
    7: "科学研究写作",
}

SECTION_BY_PAGE = [
    (1, "1.1", "世界淡水资源", 1, 18),
    (1, "1.2", "水资源短缺", 19, 42),
    (1, "1.3", "水文循环", 43, 65),
    (2, "2.1", "给水系统构建", 66, 108),
    (2, "2.2", "需水量", 109, 124),
    (3, "3.1", "法规框架与标准体系", 125, 140),
    (3, "3.2", "水质指标", 141, 158),
    (3, "3.3", "差异化标准", 159, 164),
    (3, "3.4", "水质评价与 WQI", 165, 179),
    (4, "4.1", "水净化过程", 180, 214),
    (5, "5.1", "废水来源", 215, 222),
    (5, "5.2", "废水收集系统", 223, 229),
    (5, "5.3", "系统组成与设计", 230, 240),
    (5, "5.4", "运行与维护", 241, 257),
    (6, "6.1", "废水特性", 258, 263),
    (6, "6.2", "污水处理阶段", 264, 283),
    (6, "6.3", "污泥处理", 284, 299),
    (7, "7.1", "研究基础与报告类型", 300, 320),
    (7, "7.2", "论文引言与方法", 321, 330),
    (7, "7.3", "结果、讨论与摘要", 331, 366),
]


def section_info(page: int) -> tuple[int, str, str]:
    for chapter, section, title, start, end in SECTION_BY_PAGE:
        if start <= page <= end:
            return chapter, section, title
    raise ValueError(f"page out of range: {page}")


def normalize_term(term: str) -> str:
    term = re.sub(r"\s+", " ", term).strip()
    term = re.sub(r"\s*/\s*", " / ", term)
    return term


# Active-recall / spelling track for the final exam. Everything else is recognition-only:
# the learner only needs to recognise the English term and recall its Chinese meaning.
MUST_TERMS = [
    # Water & hydrological cycle
    "Surface Water", "Fresh Water", "Ground water", "Aquifer", "Hydrological cycle",
    "Evaporation", "Transpiration", "Condensation", "Precipitation",
    "Runoff", "Infiltration", "Water scarcity", "Water stress", "Water demand", "Water consumption",
    # Supply system & treatment
    "Intake structure", "Water treatment plant", "Transmission main",
    "Distribution main", "Storage facility", "Pump", "Water Meter",
    "Coagulation", "Coagulant", "Flocculation", "Flocculating agent",
    "Sedimentation", "Filtration", "Disinfection", "Chlorination",
    "Pathogen", "Turbidity", "pH", "Alkalinity", "Hardness",
    "Biogas", "Anaerobic digestion", "Activated sludge", "Aeration", "Sludge",
    "Primary Treatment", "Secondary Treatment", "Tertiary treatment",
    # Wastewater collection / processes
    "Sewage", "Sewer", "Sewerage", "Influent", "Effluent",
    "Sanitary Sewer", "Storm Sewer", "Manhole", "Bar screens", "Grit chamber",
    "Primary sedimentation tank", "Aeration tank", "Secondary clarifiers",
    "Sludge cake", "Dewatering", "Thickening", "Corrosion", "Leak",
    # Research writing / hedging
    "IMRAD", "Plagiarism", "Research gap", "Suggests", "Indicates",
    "May / Might", "Could", "Relatively", "Nutrients", "Irrigation",
]


def main() -> None:
    nw = json.loads(NW_PATH.read_text(encoding="utf-8"))
    extra = json.loads(EXTRA_PATH.read_text(encoding="utf-8"))
    vocab: list[dict] = []

    for e in nw:
        chapter, section, section_title = section_info(e["page"])
        vocab.append(
            {
                "id": e["id"],
                "term": normalize_term(e["term"]),
                "pos": e["pos"],
                "meaning_zh": e["meaning_zh"],
                "definition_en": e["definition_en"],
                "definition_zh": e["definition_zh"],
                "example_en": e["example_en"],
                "example_zh": e["example_zh"],
                "page": e["page"],
                "chapter": chapter,
                "chapter_title": CHAPTER_TITLES[chapter],
                "section": section,
                "section_title": section_title,
                "kind": "core",
            }
        )
    for e in extra:
        vocab.append(
            {
                "id": e["id"],
                "term": normalize_term(e["term"]),
                "pos": e["pos"],
                "meaning_zh": e["meaning_zh"],
                "definition_en": e["definition_en"],
                "definition_zh": e["definition_zh"],
                "example_en": e["example_en"],
                "example_zh": e["example_zh"],
                "page": e["page"],
                "chapter": e["chapter"],
                "chapter_title": CHAPTER_TITLES[e["chapter"]],
                "section": e["section"],
                "section_title": e["section_title"],
                "kind": e["kind"],
            }
        )

    must_keys = {t.lower() for t in MUST_TERMS}
    vocabulary_terms = {e["term"].lower() for e in vocab}
    missing_must = sorted(must_keys - vocabulary_terms)
    if missing_must:
        raise ValueError(f"MUST_TERMS not found in vocabulary: {missing_must}")
    for e in vocab:
        e["tier"] = "must" if e["term"].lower() in must_keys else "recognize"

    kind_order = {"core": 0, "term": 1, "phrase": 2}
    vocab.sort(
        key=lambda x: (
            x["chapter"],
            x["section"],
            kind_order.get(x["kind"], 9),
            x["page"],
            x["term"].lower(),
        )
    )
    # Enforce globally unique ids and terms; identical terms across the two decks are
    # expected only when the source deck legitimately repeats a word in two lessons.
    ids = [e["id"] for e in vocab]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate ids in combined vocab")
    dup_terms = [t for t, n in Counter(e["term"].lower() for e in vocab).items() if n > 1]

    sections: "OrderedDict[str, dict]" = OrderedDict()
    for e in vocab:
        s = sections.setdefault(
            e["section"],
            {
                "section": e["section"],
                "title": e["section_title"],
                "chapter": e["chapter"],
                "chapter_title": e["chapter_title"],
                "count": 0,
                "core": 0,
                "term": 0,
                "phrase": 0,
            },
        )
        s["count"] += 1
        s[e["kind"]] += 1

    payload = {
        "meta": {
            "title": "学术英语 · 给水排水词汇",
            "source": "Acadamic english lessons.pdf",
            "total": len(vocab),
            "core": sum(1 for e in vocab if e["kind"] == "core"),
            "term": sum(1 for e in vocab if e["kind"] == "term"),
            "phrase": sum(1 for e in vocab if e["kind"] == "phrase"),
            "must": sum(1 for e in vocab if e["tier"] == "must"),
            "recognize": sum(1 for e in vocab if e["tier"] == "recognize"),
            "sections": list(sections.values()),
        },
        "words": vocab,
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_JS.write_text(
        "// Generated by tools/build_vocab.py — do not edit by hand.\n"
        "window.VOCAB_DATA = "
        + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        + ";\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(vocab)} entries to {OUT_JSON} and {OUT_JS}")
    print("counts:", {k: payload["meta"][k] for k in ("total", "core", "term", "phrase", "must", "recognize")})
    print("chapters:")
    for chapter in sorted(CHAPTER_TITLES):
        c = sum(1 for e in vocab if e["chapter"] == chapter)
        print(f"  {chapter}. {CHAPTER_TITLES[chapter]}: {c}")
    print("duplicate terms across decks:", dup_terms)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Parse all New Words and Expressions entries from the extracted page text.

The source deck is regular: each vocabulary slide has one or two entries, each with
a part-of-speech marker on the term line or on the next line. We anchor on those
markers, split entries at the next anchor, and separate the bilingual fields.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES_PATH = ROOT / "data" / "raw_pages.json"
OUT_PATH = ROOT / "data" / "nw_entries.json"

SKIP_PAGES = {2, 66, 125, 215, 258, 300, 337, 156, 172, 176}
CJK = "\u3400-\u9fff"
POS_RE = re.compile(
    rf"(?:(?<![A-Za-z])|^)(?P<pos>"
    rf"n\s*\.(?:\s*/\s*v\s*\.)?|v\s*\.|adj\s*\.|adv\s*\.|Ph\s*\.|n\s*/\s*v\s*\.|"
    rf"n(?=\s+[{CJK}])"
    rf")"
)
CJK_RE = re.compile(f"[{CJK}]")
EXAMPLE_RE = re.compile(r"(?:Example|例子)\s*[:：]?", re.IGNORECASE)
BULLETS = "•▪\uf0a7\uf0d8"
TRAILING_ZH_FIXES = [
    (re.compile(r"\s*例子\s*[:：]?\s*$"), ""),
    (re.compile(r"\s*[•▪]\s*[。.]?\s*$"), ""),
    (re.compile(r"\s+([，。；：！？、）》”’])"), r"\1"),
    (re.compile(r"([（《“‘])\s+"), r"\1"),
]


def norm_space(s: str) -> str:
    s = s.replace("\u00a0", " ").replace("・", "·")
    for ch in BULLETS:
        s = s.replace(ch, "")
    return re.sub(r"\s+", " ", s).strip()


def join_lines(lines: list[str]) -> str:
    """Join PDF lines without inserting spaces inside Chinese text or after hyphens."""
    out = ""
    for raw in lines:
        line = norm_space(raw)
        if not line:
            continue
        if not out:
            out = line
            continue
        a, b = out[-1], line[0]
        if out.endswith("-") and b.islower():
            out += line
        elif CJK_RE.match(a) and (CJK_RE.match(b) or b in "，。；：！？、）》”’"):
            out += line
        elif a in "（《“‘" and CJK_RE.match(b):
            out += line
        else:
            out += " " + line
    return out


def normalize_zh(s: str) -> str:
    s = norm_space(s).replace("・", "·")
    for pattern, repl in TRAILING_ZH_FIXES:
        s = pattern.sub(repl, s)
    # Chinese text hugs inline abbreviations, numbers and punctuation.
    s = re.sub(r"\s*/\s*", "/", s)
    s = re.sub(r"\s+([，。；：！？、）》”’])", r"\1", s)
    s = re.sub(r"([，。；：！？、])\s+", r"\1", s)
    s = re.sub(r"([（《“‘])\s+", r"\1", s)
    s = re.sub(rf"(?<=[{CJK}])\s+(?=[{CJK}A-Za-z0-9(])", "", s)
    s = re.sub(rf"(?<=[A-Za-z0-9)])\s+(?=[{CJK}])", "", s)
    s = re.sub(r"\(\s*", "（", s)
    s = re.sub(r"\s*\)", "）", s)
    s = s.replace("|", "")
    # Remove stray trailing punctuation left by slide line breaks.
    s = re.sub(r"\s*[.．]\s*$", "", s)
    s = s.strip(" :：-—")
    if s and not s.endswith(("。", "！", "？")):
        s += "。"
    return s


def normalize_en(s: str, terminal: bool = True) -> str:
    s = norm_space(s).replace("|", " ")
    s = s.replace("( ", "(").replace(" )", ")")
    s = re.sub(r"\s+([,.;:!?])", r"\1", s)
    s = s.strip(" :：-—•")
    # Remove a dangling open parenthesis created where a Chinese translation starts.
    s = re.sub(r"\s*\(\s*$", "", s)
    if terminal and s and not s.endswith((".", "!", "?", ":", ";")):
        s += "."
    return s


def normalize_meaning(s: str) -> str:
    s = normalize_zh(s)
    s = re.sub(r"\s*/\s*", "/", s)
    s = re.sub(r"\s*;\s*", "；", s)
    return s.strip("。 ")


def strip_bullets(s: str) -> str:
    s = s.strip()
    while s and s[0] in BULLETS:
        s = s[1:].lstrip()
    return norm_space(s)


def split_bilingual(text: str) -> tuple[str, str]:
    """Split English first, Chinese second.

    A Chinese translation can begin with an ASCII year or abbreviation (for example
    ``2022年``, ``BOD和COD``, ``pH计``). When that token is glued to the first Chinese
    character and follows sentence punctuation, it belongs to the Chinese side.
    """
    text = norm_space(text)
    if not text:
        return "", ""
    m = CJK_RE.search(text)
    if not m:
        return text.strip(" :：-—"), ""
    i = m.start()
    split = i
    j = i
    # Move an ASCII parenthesis directly glued to Chinese into the Chinese side.
    if j > 0 and text[j - 1] == "(":
        j -= 1
    # Move a glued ASCII token leftward, but only if sentence punctuation precedes it.
    k = j
    while k > 0 and (text[k - 1].isalnum() or text[k - 1] in "%°"):
        k -= 1
    if k < j:
        token = text[k:j]
        before = text[:k].rstrip()
        if token and before and before[-1] in ".?!:":
            if before[-1] != "." or not (len(before) >= 2 and before[-2].isdigit()):
                split = k
    en = text[:split].strip(" :：-—")
    en = re.sub(r"\s*\(\s*$", "", en).strip()
    zh = text[split:].strip(" :：")
    if zh.startswith("("):
        zh = "（" + zh[1:]
    return en, zh


def split_meaning(body: str) -> tuple[str, str]:
    """Split the Chinese gloss after the POS from the definition body."""
    body = body.lstrip(" :：\n\t")
    m = re.match(
        rf"^(?P<zh>[{CJK}][{CJK}（）()、/；;，。·\s_\-\u2080-\u2089\u00b2\u00b3\u00b9\u2070-\u207fA-Za-z0-9]*?)"
        rf"(?=\s*[:：]|\s*[A-Za-z]|$)",
        body,
    )
    if not m:
        return "", body.strip(" :：")
    zh = normalize_meaning(m.group("zh"))
    rest = body[m.end() :].lstrip(" :：")
    return zh, rest


def parse_entry(term_line: str, pos_line: str, body_lines: list[str]) -> dict:
    m = POS_RE.search(pos_line)
    assert m is not None
    prefix = strip_bullets(pos_line[: m.start()])
    term = prefix or strip_bullets(term_line)
    term = norm_space(term).strip(" :：.;")
    raw_pos = norm_space(m.group("pos"))
    if raw_pos in {"n", "."}:
        pos = "n."
    else:
        pos = raw_pos.replace(" .", ".").replace("n .", "n.").replace("v .", "v.")
        pos = pos.replace("Ph.", "phr.").replace("n/v.", "n./v.").replace(" ", "")
    after_pos = pos_line[m.end() :]
    body = join_lines([after_pos] + body_lines).strip()

    ex_match = EXAMPLE_RE.search(body)
    if ex_match:
        main_part = body[: ex_match.start()].strip()
        example_part = body[ex_match.end() :].strip()
    else:
        main_part = body
        example_part = ""
    example_part = re.sub(r"^(?:Example|例子)\s*[:：]?\s*", "", example_part, flags=re.IGNORECASE)

    meaning_zh, definition = split_meaning(main_part)
    definition_en, definition_zh = split_bilingual(definition)
    definition_en = normalize_en(definition_en, terminal=True)
    definition_zh = normalize_zh(definition_zh)
    example_en, example_zh = split_bilingual(example_part)
    example_en = normalize_en(example_en, terminal=True)
    example_zh = normalize_zh(example_zh)

    return {
        "term": term,
        "pos": pos,
        "meaning_zh": meaning_zh,
        "definition_en": definition_en,
        "definition_zh": definition_zh,
        "example_en": example_en,
        "example_zh": example_zh,
    }


def apply_curation(entries: list[dict]) -> None:
    """Fix obvious deck typos/truncations found during manual QA."""
    by_key = {(e["page"], e["term"]): e for e in entries}

    def patch(page: int, term: str, **fields: str) -> None:
        key = (page, term)
        if key not in by_key:
            raise KeyError(f"curation target missing: {key}")
        by_key[key].update(fields)

    patch(14, "Chlorinated", pos="adj.")
    patch(17, "Accessible", definition_en="Easy to reach or obtain.")
    patch(40, "Finite", definition_en="Limited; not infinite.")
    patch(57, "Impervious Surface", definition_en="Hard surfaces (concrete, asphalt).")
    patch(82, "Consumer", definition_en="End user of water (home, business, industry).")
    patch(85, "Transmission main",
          example_en="The transmission main delivers water from the treatment plant to the city's storage facility.",
          example_zh="输水干管将水从净水厂输送至城市储水设施。")
    patch(89, "Pipe Network",
          example_en="The pipe network has 800 km of water mains.",
          example_zh="该管网包含800公里长的供水干管。")
    patch(220, "Domestic wastewater", definition_en="Wastewater from homes (showers, toilets, kitchen sinks).")
    patch(227, "Sanitary Sewer",
          example_en="A sanitary sewer is officially designed to carry only household wastewater to treatment plants.")
    patch(228, "Excrement",
          example_en="Discarding human excrement into ditches was illegal in London.")
    patch(234, "Gravity flow",
          example_en="Sewerage systems are almost always operated as open channels or gravity flow.")
    patch(236, "Manhole",
          example_en="Sewers must have manholes, usually every 120 to 180 m, to facilitate cleaning and repair.")
    patch(240, "Cement",
          example_en="Common materials of sewer systems are vitrified clay and concrete, although asbestos cement, cast-iron, galvanized steel and plastic are also widely used.",
          example_zh="下水道系统的常见材料是陶土和混凝土，尽管石棉水泥、铸铁、镀锌钢和塑料也广泛使用。")
    patch(247, "Leaching",
          definition_en="Water dissolves and washes soluble substances out of soil or rock.",
          example_en="When rainwater passes through a landfill, it causes the leaching of heavy metals into the groundwater.")
    patch(316, "Purpose",
          definition_zh="为什么做这项研究。",
          example_en="The purpose of this study is to find a cheaper treatment method.",
          example_zh="本研究的目的是寻找一种更便宜的处理方法。")
    patch(318, "Lack", definition_zh="缺少证据或数据。")
    patch(326, "Procedure", definition_en="Specific steps, as opposed to methodology.")
    patch(328, "Sample", definition_en="The group studied.")
    patch(226, "Ditch", definition_zh="在地面挖出的用于排水的狭窄渠道。")

    for e in entries:
        # Chapter 3.2-3.4 slides intentionally omit Chinese definitions; keep them blank.
        if e["definition_zh"]:
            e["definition_zh"] = normalize_zh(e["definition_zh"])
        if e["example_zh"]:
            e["example_zh"] = normalize_zh(e["example_zh"])
        e["meaning_zh"] = normalize_meaning(e["meaning_zh"])
        e["definition_en"] = normalize_en(e["definition_en"])
        e["example_en"] = normalize_en(e["example_en"])


def main() -> None:
    pages = json.loads(PAGES_PATH.read_text(encoding="utf-8"))
    entries: list[dict] = []
    for p in pages:
        n = p["page"]
        if n in SKIP_PAGES or "new words" not in p["text"].lower():
            continue
        lines = [ln for ln in p["lines"] if "new words and expressions" not in ln.lower()]
        # One slide prints a bare full stop where ``n.`` should be.
        lines = [
            re.sub(r"(?<=[A-Za-z)])\s+\.\s+(?=[" + CJK + r"])", " n. ", ln)
            if ln.lstrip().startswith("•") and "Example" not in ln and not POS_RE.search(ln)
            else ln
            for ln in lines
        ]
        anchors: list[dict] = []
        for idx, line in enumerate(lines):
            m = POS_RE.search(line)
            if not m:
                continue
            prefix = strip_bullets(line[: m.start()])
            start = idx - 1 if not prefix and idx > 0 else idx
            anchors.append({"pos_idx": idx, "start": start})
        for j, anchor in enumerate(anchors):
            idx = anchor["pos_idx"]
            next_start = anchors[j + 1]["start"] if j + 1 < len(anchors) else len(lines)
            assert next_start > idx, (n, j, idx, next_start)
            term_line = lines[anchor["start"]] if anchor["start"] < idx else ""
            body_lines = lines[idx + 1 : next_start]
            e = parse_entry(term_line, lines[idx], body_lines)
            e["page"] = n
            e["id"] = f"nw-{n:03d}-{j + 1}"
            entries.append(e)

    apply_curation(entries)
    OUT_PATH.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(entries)} entries to {OUT_PATH}")

    for field in ("term", "meaning_zh", "definition_en", "example_en"):
        missing = [e for e in entries if not e[field]]
        print(f"missing {field}: {len(missing)}")
        for e in missing[:10]:
            print(" ", e["page"], e["id"], e["term"], repr(e[field]))
    for field in ("definition_zh", "example_zh"):
        print(f"empty {field}: {sum(1 for e in entries if not e[field])}")


if __name__ == "__main__":
    main()

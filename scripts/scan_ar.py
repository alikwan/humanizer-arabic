#!/usr/bin/env python3
"""Measure AI tells, facts, and kept sentences in Arabic text.

This tool is for evaluation and maintenance. The skill never calls it, because
the skill must work in every agent and judges text by reading it.

    python3 scripts/scan_ar.py FILE...             tells per 100 words, from SKILL.md watch lists
    python3 scripts/scan_ar.py --heldout FILE...   tells per 100 words, from a list the skill never sees
    python3 scripts/scan_ar.py --facts INPUT OUTPUT    numbers dropped from or added to OUTPUT
    python3 scripts/scan_ar.py --diff INPUT OUTPUT     share of INPUT sentences kept in OUTPUT, and length ratio

The counts are diagnostic. A high count is a reason to read the text, not a verdict.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SKILL_PATH = ROOT / "SKILL.md"

# These patterns depend on structure or meaning, not on phrases, so a regular
# expression would mislead. An LLM grader judges them instead.
STRUCTURAL = {6, 7, 11, 24, 25, 26, 29, 31, 32, 33}

# Words more frequent in the model abstracts of KFUPM-JRCAI/arabic-generated-abstracts
# (GPT-4, Jais, Llama, ALLaM; 40 rows) than in the human originals, and absent from
# the SKILL.md watch lists. Use it to measure the skill without grading it on its own lists.
HELDOUT = [
    "فهم", "نهج", "شامل", "رئيسي", "تطوير", "الحفاظ على", "أبعاد",
    "دقيق", "استراتيجيات", "الجوانب", "العوامل", "لا سيما",
]

DIACRITICS = re.compile("[ً-ْٰ]")
ARABIC_LETTER = "ء-ي"
SENTENCE_END = re.compile(r"[.!?؟\n]+")


def normalize(text: str) -> str:
    """Return NFC text without diacritics, with one alef and one final ya.

    The kashida stays after ه, because «هـ» marks the Hijri year.
    """
    text = unicodedata.normalize("NFC", text)
    text = DIACRITICS.sub("", text)
    text = re.sub("(?<!ه)ـ", "", text)
    text = re.sub("[أإآٱ]", "ا", text)
    return text.replace("ى", "ي")


def phrase_regex(item: str) -> str | None:
    """Turn one watch-list item into a regular expression, or None to skip it."""
    item = normalize(item).strip()
    item = re.sub(r"^[…\s،.:]+|[…\s،.:]+$", "", item)
    if len(re.findall(f"[{ARABIC_LETTER}]", item)) < 2:
        return None
    parts = []
    for token in re.split(r"(…|\s*\+\s*\S+|\s+)", item):
        if not token:
            continue
        if token == "…":
            parts.append(r"[^.!?؟\n]{0,80}?")
        elif "+" in token:
            # «قام بـ + مصدر» joins the noun to ب; «تم + مصدر» puts a space before it.
            parts.append(r"\S+" if parts and parts[-1].endswith("ب") else r"\s+\S+")
        elif token.isspace():
            parts.append(r"\s+")
        elif "/" in token:
            parts.append("(?:" + "|".join(re.escape(t) for t in token.split("/")) + ")")
        else:
            parts.append(re.escape(token.replace("بـ", "ب")))
    body = "".join(parts)
    # A third-person verb also appears with ت for a feminine subject.
    if body.startswith("ي"):
        body = "[يت]" + body[1:]
    # Allow the proclitics و، ف، ب، ل، ك and the article before the phrase.
    left = rf"(?<![{ARABIC_LETTER}])(?:[وف])?(?:[بلك])?(?:ال)?"
    # Short words need a hard end, or يعد would match يعدل. Longer ones may take a suffix.
    letters = len(re.findall(f"[{ARABIC_LETTER}]", item))
    right = rf"(?![{ARABIC_LETTER}])" if letters <= 3 or not item[-1].isalpha() else rf"[{ARABIC_LETTER}]{{0,3}}(?![{ARABIC_LETTER}])"
    if body.endswith("ب"):
        right = rf"[{ARABIC_LETTER}]+"
    # Without diacritics «يُعدّ» looks like «يعد» from عاد, as in «لم يعد».
    if item == "يعد":
        left = "(?<!لم )" + left
    return left + body + right


def watch_lists(skill: str) -> dict[int, list[str]]:
    """Read the quoted items of each pattern's **راقب:** line in SKILL.md."""
    lists: dict[int, list[str]] = {}
    for number, section in re.findall(r"(?ms)^### ([0-9]+)\. [^\n]*\n(.*?)(?=^### |^## |\Z)", skill):
        line = re.search(r"(?m)^\*\*راقب:\*\*(.*)$", section)
        if not line:
            continue
        # An item that follows «بمعنى» is the meaning, not the tell.
        items = re.findall(r"(?<!بمعنى )«([^»]+)»", line.group(1))
        lists[int(number)] = items
    return lists


def compile_lists(lists: dict[int, list[str]]) -> dict[int, list[re.Pattern[str]]]:
    compiled = {}
    for number, items in lists.items():
        if number in STRUCTURAL:
            continue
        patterns = [phrase_regex(item) for item in items]
        compiled[number] = [re.compile(p) for p in patterns if p]
    return compiled


def strip_code(text: str) -> str:
    text = re.sub(r"(?ms)^```.*?^```", " ", text)
    return re.sub(r"`[^`\n]+`", " ", text)


def form_hits(text: str) -> dict[int, int]:
    """Count the tells that show in form rather than in phrases."""
    prose = strip_code(text)
    hits = {}
    # §8: a dash used as a connector. A range between digits or § marks is fine.
    hits[8] = 0
    for dash in re.finditer("[—–]", prose):
        before = prose[:dash.start()].rstrip()[-1:]
        after = prose[dash.end():].lstrip()[:1]
        if not (re.match("[0-9٠-٩]", before) and re.match("[0-9٠-٩§]", after)):
            hits[8] += 1
    # §10: the same foreign term in parentheses more than once.
    terms = Counter(re.findall(r"\(([A-Za-z][A-Za-z .-]*)\)", prose))
    hits[10] = sum(count - 1 for count in terms.values() if count > 1)
    hits[19] = len(re.findall(r"\*\*[^*\n]+\*\*", prose))
    hits[20] = len(re.findall("[\U0001F300-\U0001FAFF☀-➿←→⬅➡]", prose))
    latin = len(re.findall(rf"[{ARABIC_LETTER}]\s*[,;?](?=\s*[{ARABIC_LETTER}\s]|$)", normalize(prose), re.M))
    mixed_digits = int(bool(re.search("[0-9]", prose)) and bool(re.search("[٠-٩]", prose)))
    mixed_quotes = int(bool(re.search("[“”]", prose)) and bool(re.search("[«»]", prose)))
    hits[21] = latin + mixed_digits + mixed_quotes
    return hits


def scan(text: str, compiled: dict[int, list[re.Pattern[str]]], forms: bool = True) -> dict[int, int]:
    prose = normalize(strip_code(text))
    hits = {number: sum(len(p.findall(prose)) for p in patterns) for number, patterns in compiled.items()}
    if forms:
        for number, count in form_hits(text).items():
            hits[number] = hits.get(number, 0) + count
    return {number: count for number, count in sorted(hits.items()) if count}


def numbers(text: str) -> Counter[str]:
    """Return the numbers in text, written with Latin digits and a dot for decimals."""
    text = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩٫٬", "0123456789.,"))
    found = re.findall(r"[0-9]+(?:[.,][0-9]+)*", text)
    return Counter(n.replace(",", "") if re.fullmatch(r"[0-9]{1,3}(?:,[0-9]{3})+", n) else n for n in found)


def facts(source: str, output: str) -> dict[str, list[str]]:
    before, after = numbers(source), numbers(output)
    return {
        "dropped": sorted((before - after).elements()),
        "added": sorted((after - before).elements()),
    }


def sentences(text: str) -> list[str]:
    plain = re.sub(rf"[^{ARABIC_LETTER}0-9٠-٩\s.!?؟\n]", " ", normalize(strip_code(text)))
    parts = (re.sub(r"\s+", " ", s).strip() for s in SENTENCE_END.split(plain))
    return [s for s in parts if len(s.split()) >= 3]


def kept_share(source: str, output: str) -> float:
    """Return the share of source sentences that appear unchanged in output."""
    source_sentences = sentences(source)
    if not source_sentences:
        return 1.0
    target = " ".join(sentences(output))
    return sum(s in target for s in source_sentences) / len(source_sentences)


def length_ratio(source: str, output: str) -> float:
    """Return the output length as a share of the source length, in words of prose.

    A ratio far below the norm for the genre is a reason to check what was cut.
    """
    words = len(strip_code(source).split())
    return len(strip_code(output).split()) / words if words else 1.0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--heldout", action="store_true", help="use the held-out list")
    mode.add_argument("--facts", action="store_true", help="compare numbers in INPUT and OUTPUT")
    mode.add_argument("--diff", action="store_true", help="kept sentences and length ratio of OUTPUT to INPUT")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args()
    texts = [path.read_text(encoding="utf-8") for path in args.files]

    if args.facts or args.diff:
        if len(texts) != 2:
            parser.error("give INPUT and OUTPUT")
        result = facts(*texts) if args.facts else {
            "kept": round(kept_share(*texts), 3),
            "length_ratio": round(length_ratio(*texts), 3),
        }
        print(json.dumps(result, ensure_ascii=False) if args.json else
              "\n".join(f"{key}: {value}" for key, value in result.items()))
        return 0

    if args.heldout:
        compiled = {0: [re.compile(phrase_regex(item)) for item in HELDOUT]}
    else:
        compiled = compile_lists(watch_lists(SKILL_PATH.read_text(encoding="utf-8")))
    report = {}
    for path, text in zip(args.files, texts):
        words = len(text.split())
        hits = scan(text, compiled, forms=not args.heldout)
        total = sum(hits.values())
        report[str(path)] = {
            "words": words,
            "per_100_words": round(100 * total / words, 2) if words else 0.0,
            "hits": {("heldout" if n == 0 else f"§{n}"): c for n, c in hits.items()},
        }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for path, row in report.items():
            hits = " ".join(f"{k}={v}" for k, v in row["hits"].items()) or "none"
            print(f"{path}: {row['words']} words, {row['per_100_words']} per 100 words; {hits}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

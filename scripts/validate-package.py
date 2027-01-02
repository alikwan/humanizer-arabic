#!/usr/bin/env python3
"""Check Humanizer Arabic's package files without external dependencies."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def read_package_file(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as error:
        raise SystemExit(f"Cannot read {path.relative_to(ROOT)}: {error}")


SKILL_PATH = ROOT / "SKILL.md"
SKILL = read_package_file(SKILL_PATH)
README = read_package_file(ROOT / "README.md")
SOURCES = read_package_file(ROOT / "references" / "sources.md")
CHANGELOG = read_package_file(ROOT / "CHANGELOG.md")
try:
    PLUGIN = json.loads(read_package_file(ROOT / ".claude-plugin" / "plugin.json"))
except json.JSONDecodeError as error:
    raise SystemExit(f"Fix the JSON in .claude-plugin/plugin.json: {error}")
try:
    CURSOR_PLUGIN = json.loads(
        read_package_file(ROOT / ".cursor-plugin" / "plugin.json")
    )
except json.JSONDecodeError as error:
    raise SystemExit(f"Fix the JSON in .cursor-plugin/plugin.json: {error}")

try:
    CODEX_PLUGIN = json.loads(read_package_file(ROOT / ".codex-plugin" / "plugin.json"))
except json.JSONDecodeError as error:
    raise SystemExit(f"Fix the JSON in .codex-plugin/plugin.json: {error}")


def numbered_patterns(matches: list[tuple[str, str]], where: str) -> dict[int, str]:
    # A dict keeps only the last entry for a number, so check for repeats first.
    numbers = [int(number) for number, _ in matches]
    repeated = sorted({number for number in numbers if numbers.count(number) > 1})
    if repeated:
        raise SystemExit(f"Use each pattern number once in {where}: {repeated}")
    return {int(number): name for number, name in matches}


def require_match(match: re.Match[str] | None, message: str) -> re.Match[str]:
    if match is None:
        raise SystemExit(message)
    return match


yaml_metadata = require_match(
    re.match(r"\A---\n(.*?)\n---\n", SKILL, re.DOTALL),
    "SKILL.md must begin with YAML metadata",
).group(1)

for unsupported_field in ("version:", "compatibility:", "allowed-tools:"):
    if re.search(rf"(?m)^{re.escape(unsupported_field)}", yaml_metadata):
        raise SystemExit(f"Remove unsupported YAML field: {unsupported_field[:-1]}")

skill_version = require_match(
    re.search(r'(?m)^\s+version:\s*["\']?([0-9]+\.[0-9]+\.[0-9]+)["\']?\s*$', yaml_metadata),
    "Add metadata.version to SKILL.md as a three-part version",
).group(1)
changelog_version = require_match(
    re.search(r"(?m)^## ([0-9]+\.[0-9]+\.[0-9]+)$", CHANGELOG),
    "Add a version heading to CHANGELOG.md",
).group(1)

package_versions = {
    skill_version,
    changelog_version,
    str(PLUGIN.get("version", "")),
    str(CURSOR_PLUGIN.get("version", "")),
    str(CODEX_PLUGIN.get("version", "")),
}
if len(package_versions) != 1:
    raise SystemExit(
        f"Use one package version in all files: {sorted(package_versions)}"
    )

# GitHub CLI finds skills only inside a named directory, and it reads blobs directly,
# so a symlink would install its target path as text. The ZIP download omits the copy.
CLI_COPY = ROOT / "humanizer-arabic"
expected_skills = {SKILL_PATH}
if (ROOT / ".git").exists() or CLI_COPY.exists():
    expected_skills.add(CLI_COPY / "SKILL.md")
    originals = [
        SKILL_PATH,
        ROOT / "scripts" / "lint_ui.py",
        ROOT / "scripts" / "replace_ui.py",
        *sorted(path for path in (ROOT / "references").iterdir() if path.suffix in (".md", ".csv")),
    ]
    copies = {path.relative_to(CLI_COPY) for path in CLI_COPY.rglob("*") if path.is_file()}
    if copies != {path.relative_to(ROOT) for path in originals} or any(
        (CLI_COPY / path.relative_to(ROOT)).is_symlink()
        or (CLI_COPY / path.relative_to(ROOT)).read_bytes() != path.read_bytes()
        for path in originals
    ):
        raise SystemExit("Refresh the GitHub CLI copy: python3 scripts/sync-cli-copy.py")
# نسخ العمل التي ينشئها الوكيل داخل المستودع ليست من الحزمة.
worktrees = ROOT / ".claude" / "worktrees"
if SKILL_PATH.is_symlink() or {p for p in ROOT.rglob("SKILL.md") if worktrees not in p.parents} != expected_skills:
    raise SystemExit("Keep only the root SKILL.md and its GitHub CLI copy")
if PLUGIN.get("skills") != ["./"]:
    raise SystemExit("Point the Claude plugin skill loader at the repo root")
if CURSOR_PLUGIN.get("name") != "humanizer-arabic":
    raise SystemExit("Set the Cursor plugin name to humanizer-arabic")
if "skills" in CURSOR_PLUGIN:
    raise SystemExit("Omit skills from the Cursor plugin so it loads the root SKILL.md")

# Arabic text can arrive in different Unicode forms, so compare it after NFC.
def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


skill_description = nfc(" ".join(
    require_match(
        re.search(r"(?m)^description: \|\n((?:  .*\n)+)", yaml_metadata + "\n"),
        "Write the SKILL.md description as an indented block",
    ).group(1).split()
))
if len(skill_description) > 1024 or re.search(r"[<>]", skill_description):
    raise SystemExit("Keep the SKILL.md description under 1,024 characters, without < or >")
MARKETPLACE = json.loads(read_package_file(ROOT / ".claude-plugin" / "marketplace.json"))
package_descriptions = {
    nfc(str(PLUGIN.get("description", ""))),
    nfc(str(CURSOR_PLUGIN.get("description", ""))),
    nfc(str(CODEX_PLUGIN.get("description", ""))),
    *(nfc(str(plugin.get("description", ""))) for plugin in MARKETPLACE.get("plugins", [])),
}
if len(package_descriptions) != 1 or not skill_description.startswith(
    next(iter(package_descriptions))
):
    raise SystemExit(
        "Use the first sentence of the SKILL.md description in every plugin manifest: "
        f"{sorted(package_descriptions)}"
    )

# Headings and section references use Latin digits, so the checks below can count them.
indic_numbers = re.findall(r"(?m)^### [٠-٩۰-۹]+\.|§[٠-٩۰-۹]+", SKILL)
if indic_numbers:
    raise SystemExit(f"Use Latin digits in pattern headings and § references: {indic_numbers}")

# Hidden direction marks, presentation forms, and Persian letters look right on
# screen but break search and matching. The Quran brackets ﴾ ﴿ are punctuation, not forms.
BAD_CHARACTERS = {
    "direction control": r"[\u061C\u200E\u200F\u202A-\u202E\u2066-\u2069]",
    "Arabic presentation form": r"[\uFB50-\uFD3D\uFD40-\uFDFF\uFE70-\uFEFF]",
    "Persian ya or kaf": r"[\u06CC\u06A9]",
}
for name, text in (("SKILL.md", SKILL), ("README.md", README)):
    for kind, pattern in BAD_CHARACTERS.items():
        found = re.search(pattern, text)
        if found:
            line = text.count("\n", 0, found.start()) + 1
            raise SystemExit(f"Remove the {kind} character U+{ord(found.group()):04X} from {name}, line {line}")

skill_patterns = numbered_patterns(
    re.findall(r"(?m)^### ([0-9]+)\. (.+)$", SKILL), "SKILL.md"
)
pattern_numbers = list(skill_patterns)
pattern_count = len(pattern_numbers)
if pattern_count == 0 or pattern_numbers != list(range(1, pattern_count + 1)):
    raise SystemExit(f"Number SKILL.md patterns from 1 upward without gaps: {pattern_numbers}")

readme_patterns = numbered_patterns(
    re.findall(r"(?m)^\| ([0-9]+) \| \*\*(.+?)\*\*", README), "the README tables"
)
if sorted(readme_patterns) != pattern_numbers:
    raise SystemExit(
        f"List patterns 1 through {pattern_count} once each in the README tables: {sorted(readme_patterns)}"
    )
renamed = [
    f"{number}: {readme_patterns[number]!r} should be {name!r}"
    for number, name in skill_patterns.items()
    if readme_patterns[number] != name
]
if renamed:
    raise SystemExit("Match the README pattern names to SKILL.md: " + "; ".join(renamed))
if f"## الأنماط ({pattern_count})" not in README:
    raise SystemExit(f"Title the README pattern section '## الأنماط ({pattern_count})'")

# A renumber can leave a section reference pointing at the wrong pattern or at
# nothing. CHANGELOG.md keeps the numbers each release used, so read SKILL.md only.
skill_references = sorted({int(number) for number in re.findall(r"§([0-9]+)", SKILL)})
missing_patterns = [
    number for number in skill_references if not 1 <= number <= pattern_count
]
if missing_patterns:
    raise SystemExit(
        f"Point every SKILL.md section reference at a pattern from 1 to "
        f"{pattern_count}: {missing_patterns}"
    )

# Every word of SKILL.md is read on each use, so the budget is in words. Arabic
# joins prefixes to words, so a character budget catches growth that words miss.
skill_words = len(SKILL.split())
if skill_words > 5500:
    raise SystemExit(f"Keep SKILL.md at 5,500 words or fewer; it has {skill_words}")
skill_characters = len(SKILL)
if skill_characters > 36000:
    raise SystemExit(f"Keep SKILL.md at 36,000 characters or fewer; it has {skill_characters}")


# SKILL.md and references/ui.md send the agent to these files by name.
for source in (SKILL_PATH, ROOT / "references" / "ui.md"):
    text = read_package_file(source)
    named = set(re.findall(r"`((?:references|scripts)/[\w.-]+)`", text))
    named |= {f"references/{name}" for name in re.findall(r"\]\((ui[\w.-]+)\)", text)}
    named |= set(re.findall(r"python3 (scripts/[\w.-]+)", text))
    absent = sorted(name for name in named if not (ROOT / name).is_file())
    if absent:
        raise SystemExit(f"Add the files that {source.relative_to(ROOT)} names: {absent}")


# Each heritage witness needs a book_id/page_id key, links to Turath and Shamela
# for that key, and an edition card. Each modern source needs a key and a card.
# These checks read the file only; they do not open the links.
def sources_section(title: str) -> str:
    return require_match(
        re.search(rf"(?ms)^## {re.escape(title)}[^\n]*\n(.*?)(?=^## |\Z)", SOURCES),
        f"Add the section '## {title}' to references/sources.md",
    ).group(1)


edition_ids = set(re.findall(r"(?m)^\| ([0-9]+) \|", sources_section("ثالثًا")))
witness_rows = [
    line for line in sources_section("أولًا").splitlines() if line.startswith("| ")
][2:]
if not witness_rows:
    raise SystemExit("List the heritage witnesses in references/sources.md")
for row in witness_rows:
    key = require_match(
        re.match(r"\| `([0-9]+)/([0-9]+)(?:–[0-9]+)?` \|", row),
        f"Start each heritage witness with a `book_id/page_id` key: {row[:60]}",
    ).groups()
    turath = re.search(r"\(https://app\.turath\.io/book/([0-9]+)\?page=([0-9]+)\)", row)
    shamela = re.search(r"\(https://shamela\.ws/book/([0-9]+)/([0-9]+)\)", row)
    if not turath or not shamela or turath.groups() != key or shamela.groups() != key:
        raise SystemExit(f"Link heritage witness {'/'.join(key)} to Turath and Shamela at the same key")
    if key[0] not in edition_ids:
        raise SystemExit(f"Add an edition card for book {key[0]} in references/sources.md")
modern_rows = [
    line for line in sources_section("ثانيًا").splitlines() if line.startswith("| ")
][2:]
for row in modern_rows:
    book = require_match(
        re.match(r"\| `([0-9]+)/[^`]+` \|", row),
        f"Start each modern source with a `book_id/page_id` key: {row[:60]}",
    ).group(1)
    if book not in edition_ids:
        raise SystemExit(f"Add an edition card for book {book} in references/sources.md")

print(f"Humanizer Arabic package v{skill_version} is valid")

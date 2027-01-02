<div align="center">

<img src=".github/assets/banner-en.jpg" alt="Uniform grey bars turn, from left to right, into living ink strokes drawn by a reed pen" width="100%">

# Humanizer Arabic

Rewrite AI-sounding Arabic text so it reads like the writer, without changing what it says.

[![Version](https://img.shields.io/badge/version-1.10.1-0f5257)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-0f5257)](LICENSE)
[![Patterns](https://img.shields.io/badge/patterns-33-0f5257)](README.md#الأنماط-33)
[![Based on humanizer](https://img.shields.io/badge/based_on-humanizer_5.0.2-5b6b70)](https://github.com/blader/humanizer)

[Website](https://humanizer-arabic.com/en/) · [العربية](README.md) · [Install](#install) · [Use](#use) · [How it works](#how-it-works) · [Patterns](#patterns) · [FAQ](#faq)

</div>

Humanizer Arabic is the Arabic adaptation of [Humanizer](https://github.com/blader/humanizer) 5.0.2. It works in Claude Code, Codex, Cursor, and any other agent that supports skills. The skill's instructions are in Arabic, and the main README is [README.md](README.md).

## Example

<div dir="rtl">

| قبل | بعد |
|---|---|
| يسعدنا أن نعلن أن مكتبة الحي لم تعد مجرد مكان لاستعارة الكتب، بل أصبحت منصة ثقافية متكاملة! 📚 فقد تم تمديد ساعات العمل حتى العاشرة مساءً طوال أيام الأسبوع، مما يعكس التزامنا الراسخ بخدمة المجتمع. وعلاوة على ذلك، تمت إضافة قاعة للمذاكرة تتسع لأربعين طالبًا — في خطوة تلعب دورًا محوريًّا في تعزيز ثقافة القراءة. والأجمل؟ الاشتراك ما زال مجانيًّا. فالمعرفة حق للجميع. | يسعدنا أن نخبركم أن مكتبة الحي صارت تفتح أبوابها حتى العاشرة مساءً طوال أيام الأسبوع، وأن فيها الآن قاعة للمذاكرة تتسع لأربعين طالبًا. ويبقى الاشتراك مجانيًّا للجميع كما كان. |

</div>

The rewrite keeps every fact (the new hours, every day of the week, a study room for forty students, free membership) and the warm tone of an announcement. It drops the "not just X but Y" contrast, the inflated significance, the staged question, the dash, the emoji, and the closing slogan, and joins what was left into two connected sentences.

## What it does

- Finds 33 patterns. Patterns 1–26 keep Humanizer's numbers and apply them to Arabic prose. Patterns 27–33 are new: translation calques (27–30) and ornament the context does not call for (31–33), such as synonym pairs and forced rhymed prose.
- Preserves facts, negation, uncertainty, conditions, actors, timing, and quantities. It adds no name, number, date, quote, or source, and no provision or obligation to legal or official text. In personal writing only, it may add an explicitly hypothetical example and discloses the addition. It must not invent the writer's experiences or feelings.
- Keeps Quran verses, hadith, poetry, and other quotations letter for letter, with their diacritics and attribution. Keeps inherited formulas, such as letter openings and closings, and the terms of each field.
- Keeps Modern Standard Arabic as Modern Standard Arabic and dialect as dialect, unless the writer asks otherwise.
- Rebuilds each genre its own way. Posts keep the writer's voice, news follows the inverted pyramid, and articles move from the issue to the argument to the conclusion.
- Writes contemporary Modern Standard Arabic, the language of today's Arabic press, not bookish Arabic. Then it checks for stiffness and compares the facts with the original.
- Localizes interfaces. It translates language files into Arabic, repairs machine-generated interface text, and writes the text of new screens, under [rules of their own](#interface-text).
- Edits style. It does not mark as an error a usage that the Arabic Language Academy accepts or that usage dictionaries call correct.

Getting past AI detectors is not a goal.

## Install

Call the skill by name after you install it. The name depends on the tool:

| Tool | Call |
|---|---|
| Claude Code | `/humanizer-arabic` |
| Codex | `$humanizer-arabic` |

If you have another skill with the same name in Claude Code, call the plugin by its full name: `/humanizer-arabic:humanizer-arabic`.

**Claude Code** (2.1.275 or newer). Type this inside Claude Code:

```text
/plugin install humanizer-arabic --marketplace alikwan/humanizer-arabic
```

From 2.1.142 to 2.1.274, type two commands, one after the other. The first adds the marketplace and installs nothing:

```text
/plugin marketplace add alikwan/humanizer-arabic
```

The second installs the plugin:

```text
/plugin install humanizer-arabic@humanizer-arabic
```

To check, type `/` and look for `humanizer-arabic`. If it is missing, type `/reload-plugins`.

The plugin usually does not update itself. To update it, run these in a terminal:

```bash
claude plugin marketplace update humanizer-arabic
claude plugin update humanizer-arabic@humanizer-arabic
```

**Codex, Cursor, and other agents**, with the [Skills CLI](https://www.npmjs.com/package/skills):

```bash
npx skills add alikwan/humanizer-arabic --global --agent codex
npx skills add alikwan/humanizer-arabic --global --agent cursor
npx skills add alikwan/humanizer-arabic --global --agent '*'
```

**GitHub CLI** (2.90.0 or newer; `gh skill` is in preview):

```bash
gh skill install alikwan/humanizer-arabic humanizer-arabic --agent claude-code --scope user
```

**Claude.ai and Claude Desktop:** download [the skill file](https://humanizer-arabic.com/download/humanizer-arabic.zip) and upload it as it is. The website has [every step](https://humanizer-arabic.com/en/install/#claude). Do not use GitHub's **Download ZIP**: Claude wants the folder inside the file to be named `humanizer-arabic`, and GitHub adds the branch name to it.

## Use

```text
/humanizer-arabic

[paste Arabic text]
```

To match your voice, include two or three paragraphs of your own writing before the text. A plain request such as "make this Arabic paragraph sound human" also works, but a short request often gets rewritten without the skill, so call it by name when you want it.

For feedback without a rewrite, ask it to review the text and not rewrite it.

By default, the skill returns the final text only. Ask explicitly for an explanation of the edits or a draft. It still flags hypothetical additions and unresolved points outside the edited text.

### Interface text

Buttons, fields, errors, notifications, and language files follow a separate route in [`references/ui.md`](references/ui.md):

```text
/humanizer-arabic
Translate lang/en.json into Arabic in lang/ar.json. It is a sales system used in Iraq.
```

The prose patterns do not apply there: «تم حفظ الفاتورة» is the standard success message, and consistency matters more than variety. Terms come from a [448-term glossary](references/ui-glossary.csv) for sales, stock, accounting, and HR systems. Terms already settled in your project take priority. The default market is Iraq, so name your country if it is another.

A linter checks JSON, ARB, PO, CSV, YAML, TXT, and Android `strings.xml` for missing keys, untranslated text, lost placeholders and tags, incomplete Arabic plural forms, translated filler, and wrong terms. It also reads Arabic strings inside PHP, Blade, Vue, JS, TS, Python, and HTML source, `--terms` and `--words` count competing words for the same thing, `--dump` lists every string with its place, and `--lines` prints the whole source line. It exits with 1 on an error, so it can run in CI:

```bash
python3 scripts/lint_ui.py ar.json --en en.json
python3 scripts/lint_ui.py app resources/views --summary
python3 scripts/lint_ui.py app resources/views --terms
```

`replace_ui.py` applies a list of wording changes. It writes nothing unless every count matches, and it lists the tests that still hold the old text. `--write-tests` updates them, except assertions that a text is absent:

```bash
python3 scripts/replace_ui.py changes.txt --tests tests
python3 scripts/replace_ui.py changes.txt --write --write-tests tests/Orders
```

The linter does not understand meaning, so a file that passes still needs a reader.

## How it works

```mermaid
flowchart LR
    A["Text"] --> B["Read the context"] --> C["Mark the tells"] --> D["Rebuild without inventing"] --> E["Check for stiff or clumsy sentences"] --> F["Compare the facts with the original"] --> G["Final version"]
```

A language model picks what fits the widest range of readers. A writer writes for one reader in one situation, which Arabic rhetoric calls matching speech to its occasion. Each pattern is a form of that default choice. The skill first reads the context (news, contract, letter, post, speech), marks every tell, strongest first, drafts without keeping the original structure fixed, checks the draft against the patterns and the original's claims, and then writes the final version.

## Patterns

| Section | Patterns | What they catch |
|---|---|---|
| A. Staging instead of stating | 1–5 | Not X but Y, one-line closers, deep-sounding sayings, staged run-ups, arguing with no one |
| B. Rhythm by rule | 6–11 | Forced triads, repeated openings, dashes, stacked qualifiers, foreign terms after every mention, passive voice |
| C. Inflation and borrowed authority | 12–18 | Overused words, inflated significance, vague connections, shallow riders, sales language, borrowed authority |
| D. Formatting by rule | 19–21 | Decorative bold and headings, Latin punctuation and mixed digits |
| E. Leftovers from the chat and the draft | 22–25 | Chatbot residue, knowledge-limit guesses, headings repeated in the first line, writing about the document |
| F. Writing for the wrong reader | 26 | Re-explaining what the reader knows |
| G. Calques | 27–30 | Empty verbs (تم + مصدر), translated collocations, emphasis without purpose, stock paragraph connectors |
| H. Ornament without occasion | 31–33 | Synonym pairs, forced rhymed prose, mixed registers |

The full list, with an example for each pattern, is in the [Arabic README](README.md#الأنماط-33).

## FAQ

<details>
<summary><b>Does it help get past AI detectors?</b></summary>

No. It edits for human readers, and detectors still flag much of its output.

</details>

<details>
<summary><b>Does it change or add facts?</b></summary>

The skill forbids it, but the model can slip in a word or a small inference, so check the text before you publish it. Names, numbers, dates, quotes, and sources come from the text or from the writer. In personal writing only, it may add an example it declares hypothetical, and it tells you so.

</details>

<details>
<summary><b>Does it correct grammar and spelling?</b></summary>

It fixes clear spelling errors, such as a missing hamza or a Persian ya. It is a style editor, not a proofreader, so it does not mark accepted usage as an error.

</details>

<details>
<summary><b>What does it do with text a person wrote?</b></summary>

It usually leaves it as it is. The eval suite includes human-written control texts that measure whether the skill changes what needs no change.

</details>

## Sources

Every classical witness in [`references/sources.md`](references/sources.md) was checked letter for letter in Shamela and Turath, with a `book_id/page_id` key, links, and an edition card. Modern books are paraphrased. See [`references/upstream-mapping.md`](references/upstream-mapping.md) for how each pattern maps to Humanizer.

## Results

On Opus 5.6, version 1.4.0 passed 97.8% of graders with the skill versus 92.1% without it on 44 development cases, and all graders versus 90.5% on 6 holdout cases. These are close to the 1.3.0 scores: what changed is the language, which the automatic graders do not measure. A rewrite can occasionally contain a word that was not in the original, so check it before you publish. See the [evaluation report](docs/evaluation.md) for the failures, the owner's verdicts on the language, and the limits of these measurements. The scanner's `--facts` option compares numbers only; semantic preservation requires separate evaluation.

The interface route in 1.5.0 passed 104 of 105 graders on three new cases, versus 62 of 70 without the skill. This is a small measurement, and the full suite has not been run since 1.4.0. The route has also reviewed four real interfaces: an admin console, its public site, and a call center and field visits in another system. Linter errors fell from 213 to 5, 42 to 21, 31 to 0, and 37 to 0. See [the trials](docs/evaluation.md).

Invocation is measured separately from output quality; the evaluation report records the limitations of the earlier trigger result.

## Contributing

- Report a rewrite problem or a new tell with the [issue templates](https://github.com/alikwan/humanizer-arabic/issues/new/choose).
- Read [`AGENTS.md`](AGENTS.md) before you change anything. It covers numbering, versions, length, the protocol for a new pattern, and how to verify a witness.
- Run the checks before you commit:

```bash
python3 scripts/validate-package.py
python3 -m unittest discover tests
npx skills add . --list
claude plugin validate .
```

## Acknowledgments

- [Humanizer](https://github.com/blader/humanizer) by Siqi Chen (blader), the base for patterns 1–26.
- Wikipedia's [WikiProject AI Cleanup](https://en.wikipedia.org/wiki/Wikipedia:WikiProject_AI_Cleanup) and its page "Signs of AI writing".
- [Shamela](https://shamela.ws) and [Turath](https://app.turath.io), where the classical witnesses were checked.

## License

MIT. Based on [Humanizer](https://github.com/blader/humanizer) by Siqi Chen (blader), under the MIT License. Two texts in the eval cases have other terms, listed in [`NOTICE`](NOTICE).

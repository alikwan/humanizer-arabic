# Humanizer Arabic

Humanizer Arabic rewrites AI-sounding Arabic text so it reads like the writer, without changing what it says. It is the Arabic adaptation of [Humanizer](https://github.com/blader/humanizer) 3.1.0 and works in Claude Code, Codex, Cursor, and any other agent that supports skills.

The skill's instructions are in Arabic. The main README is [README.md](README.md).

## What it does

- Finds 33 patterns. Patterns 1–26 keep Humanizer's numbers and apply them to Arabic prose. Patterns 27–33 are new: translation calques (27–30) and ornament the context does not call for (31–33), such as synonym pairs and forced rhymed prose.
- Preserves facts, negation, uncertainty, conditions, actors, timing, and quantities. It adds no name, number, date, quote, or source, and no provision or obligation to legal or official text. In personal writing only, it may add an explicitly hypothetical example and discloses the addition. It must not invent the writer's experiences or feelings.
- Keeps Quran verses, hadith, poetry, and other quotations letter for letter, with their diacritics and attribution. Keeps inherited formulas, such as letter openings and closings, and the terms of each field.
- Keeps Modern Standard Arabic as Modern Standard Arabic and dialect as dialect, unless the writer asks otherwise.
- Edits style. It does not mark as an error a usage that the Arabic Language Academy accepts or that usage dictionaries call correct.

Getting past AI detectors is not a goal.

## Install

```text
/plugin marketplace add alikwan/humanizer-arabic
/plugin install humanizer-arabic@humanizer-arabic
```

```bash
npx skills add alikwan/humanizer-arabic --global --agent '*'
```

For Claude.ai and Claude Desktop, download the repository as a ZIP and upload it as a skill in Settings.

## Use

```text
/humanizer-arabic

[paste Arabic text]
```

To match your voice, include two or three paragraphs of your own writing before the text.

By default, the skill returns the final text only. Ask explicitly for an explanation of the edits or a draft. It still flags hypothetical additions and unresolved points outside the edited text.

## Sources

Every classical witness in [`references/sources.md`](references/sources.md) was checked letter for letter in Shamela and Turath, with a `book_id/page_id` key, links, and an edition card. Modern books are paraphrased. See [`references/upstream-mapping.md`](references/upstream-mapping.md) for how each pattern maps to Humanizer.

## Results

Version 1.0.0 reported grader pass rates of 99.2% versus 86.2% on development cases, and 100% versus 90.9% on holdout cases. The original run artifacts are unavailable in this repository, so these figures cannot be audited here and do not describe the current version. See the [evaluation report](docs/evaluation.md) for methods, commands, available results, and limitations. The scanner's `--facts` option compares numbers only; semantic preservation requires separate evaluation.

Call the skill by name, `/humanizer-arabic`, when you want it. Invocation is measured separately from output quality; the evaluation report records the limitations of the earlier trigger result.

## License

MIT. Based on [Humanizer](https://github.com/blader/humanizer) by Siqi Chen (blader), under the MIT License.

# Humanizer Arabic

Humanizer Arabic rewrites AI-sounding Arabic text so it reads like the writer, without changing what it says. It is the Arabic adaptation of [Humanizer](https://github.com/blader/humanizer) 3.1.0 and works in Claude Code, Codex, Cursor, and any other agent that supports skills.

The skill's instructions are in Arabic. The main README is [README.md](README.md).

## What it does

- Finds 33 patterns. Patterns 1–26 keep Humanizer's numbers and apply them to Arabic prose. Patterns 27–33 are new: translation calques (27–30) and ornament the context does not call for (31–33), such as synonym pairs and forced rhymed prose.
- Keeps every fact. It adds no name, number, date, quote, or source, and it adds no provision or obligation to legal or official text. In personal writing only, such as a speech or a post, it may add an example in the writer's voice and tells the user.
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

## Sources

Every classical witness in [`references/sources.md`](references/sources.md) was checked letter for letter in Shamela and Turath, with a `book_id/page_id` key, links, and an edition card. Modern books are paraphrased. See [`references/upstream-mapping.md`](references/upstream-mapping.md) for how each pattern maps to Humanizer.

## Results

On 26 development cases with three runs each (Opus 5.5), output with the skill passed 99.2% of graders, and output from the same model without it passed 86.2%. On 6 holdout cases the figures were 100% and 90.9%. No number was added to any text.

For a short request, the model usually rewrites the text itself without opening the skill (about 20% in the trigger test). Call it by name, `/humanizer-arabic`, when you want it.

## License

MIT. Based on [Humanizer](https://github.com/blader/humanizer) by Siqi Chen (blader), under the MIT License.

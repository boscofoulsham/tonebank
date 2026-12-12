# Changelog

## 0.1.0 - 2026-12-03

First release.

tonebank is deliberately narrow: it no longer decides which of your statements is current.

- `harvest` groups every rule-like statement by scope and topic (greeting, sign-off, length, sentence length, subject lines, paragraphs, bullets, formality, person, spelling, emojis, hashtags, exclamation marks, formatting, one topic per phrase, tone and wording, unsorted) and writes the full history of each topic to `candidates.md`: every statement, oldest first, each with its date, chat title, your exact words and the number of chats that state the same rule, each with its own `- [ ]` box. Nothing is merged, dropped or judged current or retracted. Sentences that talk about an earlier rule ("that's fine again") are kept as `kind: mention` lines.
- `build` uses only ticked statements. A topic whose whole history is one rule said in two or more chats is pre-ticked; every other topic starts unticked. When two ticked statements of one topic disagree, `build` builds both and warns; `--strict` exits `1`.
- `AGENTS.md` (also `tonebank guide`) tells a coding agent how to read a topic history and which boxes to tick, with worked examples; the README has the same section.
- Measured on invented fixture sets (also used to develop the topic assignment): recall of topic assignment 197/197, precision 198/200. `tests/measure_topics.py` prints it; `tests/test_histories.py` fails if a statement is lost, out of order, quoted inexactly or filed under another scope.
- Removed: the take-back "net", recency and supersede logic, rule clustering and merging, promotion of a rule to an `everywhere` skill, `drafts.json` and the clash checks that used it, `harvest --min-seen` and `--no-promote`, the `## Conflicts to resolve` and `## Superseded` sections, confidence labels, and the frozen-evaluation test sets built for them. `similarity` in `tonebank.toml` is still read and ignored.
- Unchanged: parsers, correction detection, rule-kind extraction, redaction, scopes, skill, zip and `STYLE.md` output, `--polish`, and the safety defaults (dry run, no overwrite of edited files without `--force`, no telemetry).

- Edit protection no longer depends on a state file: every generated file carries a `sha256=` stamp, and a file is regenerated only if it still matches it.
- `build --no-examples` leaves the redacted chat excerpts out of the skills. The source note no longer claims that no chat content is stored.

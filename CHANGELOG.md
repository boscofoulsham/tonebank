# Changelog

## 0.1.0 - 2026-12-03

First release.

tonebank is deliberately narrow: it no longer decides which of your statements is current.

- `harvest` groups every rule-like statement by scope and topic (greeting, sign-off, length, sentence length, subject lines, paragraphs, bullets, formality, person, spelling, emojis, hashtags, exclamation marks, formatting, one topic per phrase, tone and wording, unsorted) and writes the full history of each topic to `candidates.md`: every statement, oldest first, each with its date, chat title, your exact words and the number of chats that state the same rule, each with its own `- [ ]` box. Nothing is merged, dropped or judged current or retracted. Sentences that talk about an earlier rule or state a rule in words no rule shape reads are kept too, labelled `kind: ban`, `release` or `mention` by their wording.
- `build` uses only ticked statements. A topic whose whole history is one rule said in two or more chats is pre-ticked; every other topic starts unticked. When two ticked statements of one topic disagree, `build` builds both and warns; `--strict` exits `1`.
- `AGENTS.md` (also `tonebank guide`) tells a coding agent how to read a topic history and which boxes to tick, with worked examples; the README has the same section.
- Measured on invented fixture sets (also used to develop the topic assignment): recall of topic assignment 197/197, precision 198/200. `tests/measure_topics.py` prints it; `tests/test_histories.py` fails if a statement is lost, out of order, quoted inexactly or filed under another scope.
- Removed: the take-back "net", recency and supersede logic, rule clustering and merging, promotion of a rule to an `everywhere` skill, `drafts.json` and the clash checks that used it, `harvest --min-seen` and `--no-promote`, the `## Conflicts to resolve` and `## Superseded` sections, confidence labels, and the frozen-evaluation test sets built for them. `similarity` in `tonebank.toml` is still read and ignored.
- Review fixes: a rule-like sentence is filed even when said only once (including take-backs and bans in correction turns and first messages); labels and rule texts no longer contradict their quote (`not allowed any more` is a ban, a lift with a limit keeps the limit, a sign-off line is not a sign-off, a rule that cannot be read safely is the sentence itself); `date:` is the day of the message (UTC), `(chat date)` when only the chat has one, and no line when nothing is known; `build` warns for every pair of ticked rules that disagree unless a quote limits one to a kind of writing or occasion, never for `Make it shorter.` beside a word limit; an identical rule ticked for general and one kind of writing is built once; `harvest --merge` reports pre-ticks and your own ticks separately; `AGENTS.md` covers occasion exceptions, undated lines and kind-specific limits.
- Unchanged: parsers, correction detection, rule-kind extraction, redaction, scopes, skill, zip and `STYLE.md` output, `--polish`, and the safety defaults (dry run, no overwrite of edited files without `--force`, no telemetry).

- Edit protection no longer depends on a state file: every generated file carries a `sha256=` stamp, and a file is regenerated only if it still matches it.
- `build --no-examples` leaves the redacted chat excerpts out of the skills. The source note no longer claims that no chat content is stored.

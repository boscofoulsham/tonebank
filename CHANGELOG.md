# Changelog

## 0.1.0 - 2026-12-03

First release.

tonebank is deliberately narrow: it lists what you wrote, and leaves reading it to you or your coding agent.

- `harvest` writes `candidates.md`: for each scope, every sentence you wrote (the first message of each chat and every message that follows an assistant message), oldest first, exactly as written apart from redaction, with the UTC day of the message and the chat title. It does not test whether a sentence looks like a rule, writes no rule text or kind label, and ticks nothing.
- Nothing is left out: greetings, thanks, sign-offs and lines with no letters are listed like every other sentence. `--keep-all` is accepted and does nothing. Skipped by the file's own marks only: `isMeta`, sidechain, compaction summaries, tool results, Claude Code wrapper blocks (words after a slash command are kept) and `<system-reminder>` blocks; never by what a message says.
- Every transcript and every Claude Code file is read in full, identified by its full path, also when names or session ids repeat. A message with no time keeps its place in its chat and shows `(estimated)`; consecutive messages are never merged.
- Redaction: UK postcodes in capitals and street lines (`12 Mill Lane`) are replaced; names match other accents, case, hyphens and spaces; only amounts with a currency sign or word are replaced, never bare numbers, dates or decimals. Other forms of address are not redacted.
- `scopes` suggests every business it finds, whatever its share of chats, and `scopes --write` writes them all. The clients-of-one-business heuristic and the closing-line name heuristic are removed. The unused modules `detect`, `rulekinds`, `releases` and `topics` are deleted (the `topic guess` hint lives in `guess.py`).
- Exact duplicates in one scope are one line with `said N times:` and every date, placed at the place of the last time. Ids are a hash of the scope and the text, so they are stable across runs and when chats are added. `--since` keeps sentences written on or after a day. `topic guess` lines are hints only.
- `build` uses only ticked lines, in the words of the line (your own, or the rewording the reader put in it), and does not compare them. The conflict warning and `--strict` are removed, and so are the before/after examples and `--no-examples`.
- `AGENTS.md` (also `tonebank guide`, and the README section) tells a coding agent how to read the list: pick out the style rules, group them by point, apply the current-rule rules (latest wins, standing statements replace, explicit limits narrow, general lines that say "anywhere" replace kind-specific ones, a release limited to the same kind of writing is a retraction, one-offs, undated lines), tick or reword lines, and ask when unsure. It has seventeen worked examples, a section on reading long lists, and rules for a rule whose value is on the next line, a general release after a kind-specific ban, same-day order and when to add `writing:`.
- Tests fail if a sentence is lost, altered, misdated, out of order, in another scope, unredacted or given an unstable id. On the two reviewers' invented data sets, every statement they counted (126 and 133) is listed, and all 284 sentences of the third review's data.
- Measured: the guide as it was for earlier list formats scored 36/37 and 37/37 on a development set and 25/31 and 29/32 on two held-out sets. For the present format, the guide and list at commit a34a991 scored 14/14 cases exact, 60/60 decided points and 0 forbidden lines ticked on 14 unseen invented one-scope lists (one model, one run). The guide and list have changed since, so the current guide has not been measured.
- Unchanged: parsers, redaction, scopes, skill, zip and `STYLE.md` output, `--polish`, and the safety defaults (dry run, no overwrite of edited files without `--force`, no telemetry).
- Edit protection does not depend on a state file: every generated file carries a `sha256=` stamp, and a file is regenerated only if it still matches it.

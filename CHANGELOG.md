# Changelog

## 0.1.0 - 2026-12-03

First release.

tonebank is deliberately narrow: it lists what you wrote, and leaves reading it to you or your coding agent.

- `harvest` writes `candidates.md`: for each scope, every sentence you wrote (the first message of each chat and every message that follows an assistant message), oldest first, exactly as written apart from redaction, with the UTC day of the message and the chat title. It does not test whether a sentence looks like a rule, writes no rule text or kind label, and ticks nothing.
- The only sentences left out are those made entirely of greeting, thanks and praise words, or with no letter or digit (`NOISE_WORDS` in `src/tonebank/harvest.py`; the rule fails open, the summary counts what was left out, and `--keep-all` turns it off).
- Exact duplicates in one scope are one line with `said N times:` and every date, placed at the place of the last time. Ids are a hash of the scope and the text, so they are stable across runs and when chats are added. `--since` keeps sentences written on or after a day. `topic guess` lines are hints only.
- `build` uses only ticked lines, in the words of the line (your own, or the rewording the reader put in it), and does not compare them. The conflict warning and `--strict` are removed, and so are the before/after examples and `--no-examples`.
- `AGENTS.md` (also `tonebank guide`, and the README section) tells a coding agent how to read the list: pick out the style rules, group them by point, apply the current-rule rules (latest wins, standing statements replace, explicit limits narrow, general lines that say "anywhere" replace kind-specific ones, a release limited to the same kind of writing is a retraction, one-offs, undated lines), tick or reword lines, and ask when unsure. It has twelve worked examples.
- Tests fail if a sentence is lost, altered, misdated, out of order, in another scope, unredacted or given an unstable id. On the two reviewers' invented data sets, every statement they counted (126 and 133) is listed.
- Measured: the guide as it was for an earlier list format scored 36/37 and 37/37 on a development set and 25/31 and 29/32 on two held-out sets. The present guide and list format have not been measured.
- Unchanged: parsers, redaction, scopes, skill, zip and `STYLE.md` output, `--polish`, and the safety defaults (dry run, no overwrite of edited files without `--force`, no telemetry).
- Edit protection does not depend on a state file: every generated file carries a `sha256=` stamp, and a file is regenerated only if it still matches it.

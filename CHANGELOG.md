# Changelog

## 0.1.0 - 2026-12-03

First release, including the fixes from independent review round 1.

- `tonebank harvest`: reads a claude.ai export (zip, folder or conversations.json), Claude Code sessions and `User:`/`Assistant:` text transcripts; detects correcting turns with a fixed list of lexical cues; extracts, redacts and clusters rule sentences; writes a reviewable `candidates.md`.
- `tonebank build`: writes `SKILL.md` files (Agent Skills frontmatter), `STYLE.md` and a build changelog from the rules you ticked. Dry run, `--check`, `--force`, `--prune`.
- `tonebank stats`, `tonebank demo`, optional `build --polish`.
- `build` also writes `zips/<skill>.zip` for upload to claude.ai (`<skill>/SKILL.md` at the top level); `--no-zip` skips them. The upload itself is untested.
- Rules corrected in two or more scopes are promoted to an `everywhere` skill, with a `promoted from:` line; `harvest --no-promote` turns this off.
- Edit protection no longer depends on a state file: every generated file carries a `sha256=` stamp, and a file is regenerated only if it still matches it.
- `build --no-examples` leaves the redacted chat excerpts out of the skills. The source note no longer claims that no chat content is stored.
- Skill descriptions are 200 characters or fewer, use no private scope keywords, and call the default scope general.
- Fixed: a "too long" rule accepting a longer next draft as an example; `--claude-code` failing when `~/.claude/projects` does not exist (now a warning); duplicate and mismatched examples; quadratic regexes on long lines and titles; Ctrl-C traceback (now exit 130); non-atomic writes; misleading errors for `~/.claude` and corrupt zips; `stats` lines now show `[scope/task]`; the example zip is now byte-reproducible.
- Round 2 fixes: the CI smoke step now checks files the demo really writes (and a test keeps it honest); rules whose quoted phrases, numbers or capitalised names differ are never merged (two different banned words stay two rules); `harvest --merge` carries ticks onto a rule promoted since the last harvest; a zip with extra files is no longer overwritten; more top-level domains are redacted; promoted rules leave out examples that name a business; feature-ban examples no longer pair unrelated sentences; `--polish` redacts rules you typed; accented scope names are transliterated in skill names; dead code removed.

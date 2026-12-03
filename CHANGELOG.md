# Changelog

## 0.1.0 - 2026-12-03

First release.

- `tonebank harvest`: reads a claude.ai export (zip, folder or conversations.json), Claude Code sessions and `User:`/`Assistant:` text transcripts; detects correcting turns with a fixed list of lexical cues; extracts, redacts and clusters rule sentences; writes a reviewable `candidates.md`.
- `tonebank build`: writes `SKILL.md` files (Agent Skills frontmatter), `STYLE.md` and a build changelog from the rules you ticked. Dry run, `--check`, `--force`, `--prune`.
- `tonebank stats`, `tonebank demo`, optional `build --polish`.

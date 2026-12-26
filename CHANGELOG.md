# Changelog

## 0.1.0 - 2026-12-26

First release.

- `tonebank harvest` lists what you wrote in your claude.ai export and Claude Code sessions, oldest first, with the date and chat title. Exact repeats become one line. It lists every sentence and doesn't guess which ones are style rules.
- `tonebank guide` prints instructions that a coding agent can follow to pick out your style rules, tick or reword them, and ask you when it's unsure.
- `tonebank build` turns the ticked lines into a skill, a zip and a `STYLE.md`. It starts as a dry run and won't overwrite a file you edited unless you pass `--force`.
- `tonebank scopes` suggests separate lists for each business it finds in your chats.
- Names you list are always replaced. Emails, phone numbers, amounts, postcodes, street lines and web addresses are replaced on a best-effort basis, so read the lines before you share them. The README gives the measured leak rates.
- Everything runs on your machine and there is no telemetry. The one exception is `--polish`, which is off by default and sends the text of the lines you ticked to the Anthropic API.

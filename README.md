# tonebank

Collect the tone and style corrections you keep giving Claude ("shorter", "less formal", "never say 'I hope this finds you well'"), keep the whole history of each topic in order, and turn the statements that are still true into a skill that every chat and agent can use. It reads your claude.ai data export and your Claude Code sessions, writes `candidates.md`, you (or a coding agent) tick what applies today, and `build` writes `SKILL.md` files plus a ready-to-upload zip of each one for claude.ai. It runs entirely on your machine.

## Why

I kept spending an hour in one chat getting email tone right, then opening a fresh chat and watching the same mistakes come back. The corrections were already sitting in my chat history, so this tool collects them, files them by topic with the full history of what I said and when, and lets me (or an agent) pick the ones that are in force today and build a skill from them. Other people have asked for the same loop for coding agents:

- [anthropics/claude-code#23075](https://github.com/anthropics/claude-code/issues/23075), "Self-Improving Instructions - Auto-suggest CLAUDE.md updates": asks for suggestions when the user corrects Claude or the same question recurs, with the user approving each change.
- [anthropics/claude-code#44506](https://github.com/anthropics/claude-code/issues/44506), "Claude Code makes unauthorized layout changes and doesn't learn from corrections": a user repeating the same correction in one session.
- [Show HN: Turn repeated coding-agent corrections into rules/skills](https://news.ycombinator.com/item?id=49511274): a desktop app with the same idea for coding agents (3 points when I checked, so modest interest).

Those are about code. tonebank is aimed at writing style, and at claude.ai web chats, which have no equivalent today. I checked the three links above on 3 December 2026; I have not measured how many people want this.

## Real output

This is the whole of `tonebank demo`, copied from a real run against the invented data in `examples/` (two made-up businesses, a bakery and a bike-repair shop). The demo builds only what `harvest` pre-ticked, with no edits from me. It prints the first lines of `candidates.md` and one topic history (the longest, `length`), and trims its own long skill text with `...`.

```text
Read 13 conversations (12 claude.ai, 1 Claude Code).
Found 30 rule-like statements, filed under 14 topics. Each topic lists them oldest first; none is merged or dropped.
9 statements ticked by the pre-tick rule (topics whose whole history is one rule said in two or more chats); read the other topics and tick the ones that apply now.
1 statement is in the unscoped section, unticked: add the missing business's keyword to tonebank.toml and harvest again.
Demo only: no edits made, so only the pre-ticked rules are built.

== tonebank-demo/candidates.md (excerpt) ==
# tonebank candidates

<!-- tonebank:candidates v2 -->
<!-- tonebank:harvest conversations=13 claude_ai=12 claude_code=1 transcripts=0 corrections=16 statements=30 topics=14 -->

Every rule-like statement you made, by scope and topic, oldest first. tonebank does not decide which one is
current: you do (or the coding agent helping you: `tonebank guide`). Tick `- [x]` the statements that should be
in your skill now. A later statement can change, narrow or take back an earlier one, so read each topic from
top to bottom. Ticked already: a topic whose whole history is one rule said in two or more chats.
`quote` is your own wording; `seen` is how many chats state the same rule. You can edit the rule text, delete
lines, or add your own as `- [x] Your rule.` under a `### Topic:` heading. Then run `tonebank build`.

## Scope: bakery

...
### Topic: length

- [ ] Make it shorter. <!-- id:d9f91196 -->
  - date: 2026-02-24
  - chat: "Quote email for [name]"
  - quote: "Shorter."
  - seen: 2 chats state this rule
  - writing: email
  - instead of: Dear Mr [name], I hope this finds you well. Further to your enquiry, please find below our quotation for the full service of your bicycle. The total cost will be [amount]. Please do not hesitate to...
  - write: Hi Mr [name], A full service for your bike is [amount]. Want me to book you in?
- [ ] Make it shorter. <!-- id:55edaa4a -->
  - date: 2026-03-30
  - chat: "Parts delay email"
  - quote: "Shorter please."
  - seen: 2 chats state this rule
  - writing: email
  - instead of: Dear customer, We regret to inform you that the chainring for your bicycle has been delayed by approximately one week due to supplier issues. We apologise for any inconvenience this may cause!
  - write: Hi, The chainring for your bike is a week late. I'll message you the day it arrives.
- [ ] Avoid being too long. <!-- id:f689bf0e -->
  - date: 2026-07-14
  - chat: "Booking confirmation email"
  - quote: "Too long."
  - seen: 1 chat states this rule
  - writing: email
...

== tonebank build: wrote 6 files ==
  tonebank-demo/skills/bakery-style/SKILL.md
  tonebank-demo/zips/bakery-style.zip
  tonebank-demo/skills/bike-shop-style/SKILL.md
  tonebank-demo/zips/bike-shop-style.zip
  tonebank-demo/STYLE.md
  tonebank-demo/BUILD-CHANGELOG.md

== tonebank-demo/skills/bakery-style/SKILL.md ==
---
name: bakery-style
description: "Style rules for bakery, learned from the user's own corrections. Use when writing social posts or other text for bakery (mentions: Crumb & Co, bakery, sourdough)."
---
<!-- generated by tonebank 0.1.0; sha256=92ea916519cd8c20bf926251d4b3f56d660b6d2b5e08f3bf1dfbb3d067136670; edit candidates.md and run `tonebank build` rather than editing this file -->

# Style: bakery

These rules come from corrections the user made again and again. Apply every rule in every draft, without announcing that you are doing so. A section named after a kind of writing applies only to that kind of writing.

## Rules

1. Never use 'I hope this finds you well'.

## Social post rules

1. No hashtags.

## Instead of / Write

- Instead of: Dear Ms [name], I hope this finds you well. Thank you for your enquiry regarding a weekly standing order. We would be delighted to supply forty sourdough loaves each week and would welcome the...
  Write: Hi [name], Thanks for getting in touch. Forty sourdough loaves a week works for us. Shall we say Tuesday and Friday deliveries?
- Instead of: Dear [name] Mills team, I hope this finds you well. I am writing to bring to your attention that our scheduled flour delivery has not yet arrived. This is now three days overdue, and it is...
  Write: Hello, Our flour delivery is three days late. Can you give me a firm delivery date today?
- Instead of: Introducing our NEW seeded sourdough!!! 🍞✨ Baked fresh every morning, it's the loaf you've been waiting for. Don't miss out, order now! #sourdough #bakery #freshbread
  Write: New this week: a seeded sourdough with a crisp crust and a soft, nutty crumb. Baked each morning at Crumb & Co.
- Instead of: Treat yourself this Saturday!!! Our irresistible pastries are baked fresh and going FAST. Grab yours before they're gone! #pastries #crumbandco
  Write: Saturday pastries are out of the oven at 8am. Cinnamon buns, almond croissants and a few cardamom knots.

## Source note

Built by tonebank 0.1.0 from 2 accepted rules. This note is counts only: conversations in which each rule was corrected, in rule order: 3, 2. The examples above are redacted excerpts from your own chats. Redaction is pattern-based and misses names you did not list, so read them before you share this skill.

== tonebank-demo/zips/bakery-style.zip (upload it at claude.ai: Customize > Skills) ==
  bakery-style/SKILL.md

Note: the bundled Claude Code session contains one deliberately malformed line; it is skipped.
```

## Quickstart

You need Python 3.10 or newer and [uv](https://docs.astral.sh/uv/).

```bash
# 1. See it work on the bundled invented data (writes ./tonebank-demo)
uvx tonebank demo

# 2. Export your chats from claude.ai (Settings > Privacy > Export data).
#    Do you run more than one business, brand or client? Then tell tonebank which chats belong to which first:
uvx tonebank scopes ~/Downloads/your-export.zip --write      # finds recurring business names, writes tonebank.toml

# 3. Harvest. Add --claude-code to include ~/.claude/projects
uvx tonebank harvest ~/Downloads/your-export.zip --claude-code

# 4. Open tonebank/candidates.md and tick the statements that apply now (or ask your coding agent: it reads
#    AGENTS.md, which `uvx tonebank guide` prints)
# 5. Build the skills straight into Claude Code's personal skills folder
uvx tonebank build --skills-dir ~/.claude/skills
```

## What `candidates.md` is

For each scope (one business or client) and each topic, `harvest` writes **every rule-like statement you made, oldest first**. Topics are things like greeting, sign-off, length, sentence length, subject lines, paragraphs, bullets, formality, person (I or we), spelling, emojis, hashtags, exclamation marks, formatting, one topic for each banned or requested phrase, tone and wording, and `unsorted`. Each statement is one line with its own checkbox, the date and title of the chat, your exact words (`quote`), and `seen`, the number of chats that state the same rule:

```text
### Topic: greeting

- [ ] Open with 'Hello hive friends'. <!-- id:d4913d6f -->
  - date: 2026-01-06
  - chat: "Honey order email"
  - quote: "Open with 'Hello hive friends'."
  - seen: 2 chats state this rule
- [ ] From now on open with 'Buzz buzz, friends'. <!-- id:2d062669 -->
  - date: 2026-04-14
  - chat: "Swarm notice email"
  - quote: "From now on open with 'Buzz buzz, friends'."
  - seen: 1 chat states this rule
```

tonebank never merges two statements, never drops one it recognises as rule-like (see below), and never judges one current or retracted. A sentence is recognised when it is a correction, or is an instruction or a reply sentence that names what it is about (a topic word such as hashtags or sign-off, a quoted phrase, a number with a unit, a prohibition or release wording), even if it was said only once. One that no shape reads as a rule is filed with its own words as the rule text and `kind: mention`. A later statement that contradicts, narrows or takes back an earlier one is in the same topic, after it. Sentences that talk about an earlier rule without being a rule ("that's fine again", "still no emojis") are kept too, marked `kind: ban`, `kind: release` or `kind: mention` according to their wording (a release also covers lines such as "No word limit.").

**What `build` uses.** Only ticked statements. The one thing tonebank ticks for you: a scope-and-topic whose whole history is a single rule, said in two or more chats (or in a rules list) and never changed. Everything else starts unticked. If two ticked statements of one topic disagree (for example two sign-offs), `build` still builds both, prints `warning: ticked rules of one topic that disagree ...` and `--strict` exits `1`. It does not choose between them.

## Which boxes to tick

`AGENTS.md` in this repository (and `tonebank guide`, which prints the same text) tells a coding agent how to read a topic history. In short:

1. **Latest explicit statement wins.** A later greeting, sign-off, limit or spelling replaces the earlier one; tick the later line only.
2. **A standing statement replaces; only an explicit limit narrows.** "From now on ...", "instead", "no longer", or just a different value on the same point replaces the earlier rule, even if the earlier one came from a different kind of writing. A later line narrows the earlier one only when its own words limit it to a kind of writing or an occasion ("on social posts, at most 2 emojis"); then tick both. The reverse also holds: a general "from now on" line does not replace an earlier rule that names its own kind of writing ("on Snapboard, captions under 50 words"). The `writing` line is a guess from the chat, so read the quote.
3. **A retraction removes the earlier ban, unless it is limited to an occasion.** "Actually 'bespoke' is fine again" cancels "never say bespoke"; tick neither. If the ban comes back later, tick the new ban. A release limited by its own words ("'featherlight' is fine when it's the product name", "emojis are fine in the changelog") is an exception: tick the ban and the exception.
4. **When it is unclear, ask you.** Two chats on one day that disagree, or a line that could be a one-off, are left unticked with a question.

`kind:` lines describe wording only, so read the quote: `kind: ban` is a statement like any other, `kind: release` gives something back ("use it if it fits", "your call now") and is a retraction, `kind: mention` is a sentence tonebank could not read as a rule and may still carry one. A line with no `date:` has an unknown place in time: ask rather than treat it as the newest.

Worked example, invented data. Greeting history for one scope:

```text
- [ ] Open with 'Dear customer'.   2026-01-06  "Start with Dear customer, please."
- [ ] Open with 'Hello there'.     2026-02-10  "Let's open with Hello there instead."
- [ ] Open with 'Hi friend'.       2026-04-02  "From now on it's Hi friend."
```

Tick only the third line. Length history:

```text
- [ ] Keep it under 120 words.   2026-01-15  "Keep emails under 120 words."   writing: email
- [ ] Keep it under 40 words.    2026-03-03  "Posts: 40 words at most."       writing: social post
```

Tick both: the later rule limits itself to posts in its own words, so it narrows the earlier one instead of replacing it. (If it read "From now on keep emails under 40 words", it would replace the first and only it would be ticked.) Banned phrases:

```text
- [ ] Never use 'bespoke'.        2026-01-20  "Never say bespoke."
- [ ] Never use 'synergy'.        2026-02-11  "No synergy, ever."
- [ ] Bespoke is fine again.      2026-05-09  "Actually bespoke is fine again."   kind: release
```

Tick `synergy` only: `bespoke` was banned and then released. More examples, including the unclear case, are in `AGENTS.md`. Then run `tonebank build --dry-run`: if it warns about a topic, read that topic again.

**What has been measured.** In every run a fresh Sonnet 5.5 agent was given only the guide and one topic history at a time, and asked which boxes to tick. A history counts as right when every current rule is ticked and nothing else is. All runs are one model on invented data.
- Development set, 37 histories (19 from the round 18 evolving-user set, 18 invented), which I had seen before writing the guide. On 2026-12-12: run 1, on the first version of the guide, 36 of 37 right (the miss kept a "less formal" line for social posts that a later "From now on make it more formal" replaced); run 2, on the revised guide at commit 89ac7fb, 37 of 37 right. I revised the guide after seeing run 1's miss, so run 2 is a development-set number, not a held-out one.
- Held-out set, 31 histories from the round 19 reviewer's invented data, which neither I nor the guide's author had seen. On 2026-12-12, on the guide as at commit 639a5ea (two lines longer than run 2's): 25 of 31 right with nothing wrongly ticked. By the reviewer's key: 22 of 22 on the histories the guide decides, 2 of 2 on those it partly decides, 1 of 7 on those it did not decide. The 7 were: a release limited to one occasion ("fine when it's the product name"), undated lines, and a general "from now on" limit after a limit that names its own kind of writing.
- The guide has been revised since to cover those 7 (the occasion exception, undated lines, kind-specific limits that survive a general standing line). **That revised guide has not been measured.** It will be re-run on fresh held-out histories.

**Using the skills in claude.ai (web).** `build` also writes `tonebank/zips/<skill-name>.zip`, one per skill. Each zip has `<skill-name>/SKILL.md` at its top level, which is the layout [Anthropic's skills guide](https://claude.com/docs/skills/how-to.md) describes. Upload it in claude.ai under Customize > Skills ([use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude.md)). Anthropic's help article says skills need code execution enabled in your claude.ai settings, so switch that on first. I could not upload to claude.ai from this workspace, so the upload step is unverified. Anthropic's pages disagree on the description limit (the specification says 1,024 characters, an older help article says 200), so tonebank keeps every description to 200 characters or fewer. Skip the zips with `--no-zip`.

**Try it before it's published.** tonebank is not on PyPI yet, so `uvx tonebank` will not resolve until it is. From a clone of this repository:

```bash
uv build
uvx --from dist/tonebank-0.1.0-py3-none-any.whl tonebank demo
```

Replace `tonebank` with `--from dist/tonebank-0.1.0-py3-none-any.whl tonebank` in any command above.

## Usage

| Command | What it does |
| --- | --- |
| `tonebank harvest [SOURCE ...]` | Reads chats, finds rule-like statements, writes `tonebank/candidates.md`. Writes nothing into skills. |
| `tonebank scopes [SOURCE ...]` | Suggests one scope per business from names that recur in your chats; `--write` appends them to `tonebank.toml` (existing scopes are never changed). |
| `tonebank build` | Writes one `skills/<scope>-style/SKILL.md` per scope (with a section per kind of writing), a `zips/<skill>.zip` for claude.ai, `STYLE.md` and `BUILD-CHANGELOG.md` from the statements you ticked. |
| `tonebank guide` | Prints the guide for coding agents (the same text as `AGENTS.md`). |
| `tonebank stats` | Summarises the last harvest and build. |
| `tonebank demo` | Runs the whole flow on the bundled invented data. |

Every command takes `--help` and `--version`.

**harvest** options:

- `SOURCE`: a claude.ai export `.zip`, the extracted folder, a `conversations.json`, a Claude Code `.jsonl` file or projects folder, or `.md`/`.txt` transcripts with `User:` / `Assistant:` markers. Several sources can be given; conversations are de-duplicated by id.
- `--claude-code` and `--claude-code-dir DIR`: include Claude Code sessions (default `~/.claude/projects`, or `$CLAUDE_CONFIG_DIR/projects`).
- `--since YYYY-MM-DD`: only conversations created on or after that date. Undated conversations are skipped when this is set.
- `--scope NAME` (repeatable): only conversations assigned to that scope.
- `--redact-name NAME` (repeatable): extra names to redact.
- `--merge` / `--force` / `--dry-run`: what to do when `candidates.md` already exists (see Safety).
- `--json`: machine-readable summary on stdout, one entry per statement.

**build** options: `--candidates FILE`, `--skills-dir DIR` (default `tonebank/skills`), `--dry-run`, `--check`, `--strict`, `--force`, `--prune`, `--polish`, `--model ID`, `--split-by-task` (one skill per scope and task type instead of one per scope), `--no-zip`, `--no-examples` (rules only; leave the redacted before/after excerpts out of the skills), `--json`.

Shared: `--config FILE` (default `./tonebank.toml`), `--out DIR` (default `tonebank`).

Version 0.1.0 had `harvest --min-seen` and `--no-promote`, and it merged and promoted rules; those are gone (see the changelog).

**Exit codes.** `0`: success, including a build with a topic warning. `1`: the build refused because it would overwrite files it did not write; or `--check` found the skills out of date; or a ticked rule sits under no `## Scope:` heading; or nothing could be built; or `--strict` was given and ticked rules of one topic disagree. `2`: usage or input error. Errors are one-line messages, not stack traces. Output has no colour codes.

### Safety

- `harvest` refuses to touch an existing `candidates.md` unless you pass `--merge` (keeps your ticks and edited wording; keeps ticked or hand-written rules even if they were not seen this time) or `--force` (replaces it). `--dry-run` shows what would happen and writes nothing.
- Every file `build` writes carries a content hash inside it (a `sha256=` stamp in the generated-by line; a zip is checked through the stamp in the `SKILL.md` inside it). `build` regenerates a file only if its content still matches its own stamp. It will not overwrite a file you edited, or a file it did not write, and if any file is in that state it writes nothing at all and exits `1`. The check lives in the file itself, so it still protects you if you move or copy the skills folder or delete `.tonebank-state.json`. `--force` overrides. `--dry-run` prints what it would write. `--check` is a dry run that exits `1` if anything would change, for CI.
- A zip is regenerated only if it holds exactly the one `SKILL.md` tonebank wrote and that file still verifies; a zip you added files to is left alone.
- Skills that no longer have ticked rules are kept and reported. `--prune` deletes them (and their zips), and only if you have not edited them.
- Writes go to a temporary file and are renamed into place, so an interrupted run does not leave a half-written file. Ctrl-C exits with status 130.
- No network access unless you pass `--polish`.

## Configuration

An optional `tonebank.toml` in the working directory (or `--config`):

```toml
redact_names = ["Rosa", "Tomasz"]   # replaced with [name] in everything tonebank harvests from your chats
threshold = 3                       # correction score needed to count a turn (default 3)
default_scope = "everywhere"        # the one skill when no scopes are set
polish_model = "claude-sonnet-5-5"  # only used with build --polish

[scopes.bakery]
keywords = ["Crumb & Co", "bakery", "sourdough"]

[scopes.bike-shop]
keywords = ["Spoke & Chain", "bike", "bicycle"]

[scopes.hazel]
keywords = ["Hazel"]
proper_noun = true                  # "Hazel" is also an ordinary word: match it only when it is used as a name
```

A conversation goes to the scope whose keywords appear most often in its title (counted three times) and text, whole words, case-insensitive. With no `[scopes.*]` at all, every chat is in `default_scope`. Once any scope is configured, a chat that matches none of them is `unscoped` (a section of `candidates.md` that is never built), not `default_scope`. A scope may not be named `unscoped` or the same as `default_scope`. With `proper_noun = true`, a keyword counts only where it is used as a name: in the chat title in the case you wrote it, capitalised as written in the middle of a sentence, or followed by a business word (team, crew, studio, shop and similar). "I need a new hazel hedge" then does not put a chat in the Hazel scope; "Write a post for Hazel" does. Matching ignores accents and treats the letters that carry no separable accent (ø, ł, æ, đ, ð, ß, œ, þ, ı, ħ) as their plain forms, so a keyword `Brøndum` also matches `Brondum`, `Łabuda Bikes` matches `Labuda Bikes` and `Železný` matches `Zelezny`; skill names are transliterated the same way (`brondum-style`, not `brndum-style`). `tonebank scopes --write` sets `proper_noun` for you only when a name it found is an ordinary English word from its general word list; an invented name, however you type it, matches without it. Each scope becomes part of a skill name, so two scope names that slug to the same text are rejected. `tonebank scopes SOURCE --write` writes a first draft of these blocks for you (see Quickstart).

## How it works

1. **Parse.** claude.ai exports are read in memory (a zip is never extracted). Claude Code lines that are tool results, meta, sidechain, compaction summaries, slash-command wrappers or malformed are dropped.
2. **Detect.** A human turn that directly follows an assistant turn (and a "my rules" list with bullets in the first message of a chat) is split into sentences and scored against a fixed list of lexical cues (`CUES` in `src/tonebank/detect.py`): "no,", "don't", "never", "stop", "too formal/long/salesy", "shorter", "I said", "instead", "sign off with 'x'", "no emojis", length limits and so on. A score of 3 or more is a correction.
3. **Extract.** Corrective sentences that state something reusable become short imperative rules ("It's too formal." becomes "Avoid being too formal."), and parameterised ones keep their value exactly: banned phrases, sign-offs and greetings, length limits, British or American spelling, first person singular or plural, a few formatting rules. Everything harvested is redacted: emails, phone numbers, URLs, money-like numbers and the names you list. The quote is your own sentence (or the shortest neighbouring sentences that contain it), redacted the same way.
4. **File.** Each statement goes under its scope (from `tonebank.toml`) and its topic. Sentences that talk about a topic in release or confirmation wording ("you can use emojis now", "that's still fine") are found too, and filed by the topic noun in the sentence or, for a pronoun ("use it whenever you like"), by the single phrase in the draft it answered. Statements are sorted by the time of the message they came from (UTC), then by position in the message. `date:` is that message's day; when a message has no time of its own the chat's day is shown with `(chat date)`, and a statement with no date at all (a plain transcript) has no `date:` line and comes after the dated ones in the order it was read. Ids are a hash of scope, topic, chat, turn, position and rule, so they stay the same between harvests and `--merge` can carry ticks over.
5. **Review.** You, or an agent following `AGENTS.md`, tick `candidates.md`.
6. **Build.** One `SKILL.md` per scope (an `unscoped-style` skill only if you tick something in the unscoped section), with a section per task type (email, social, code, docs) when rules differ by task; `--split-by-task` gives one skill per scope and task. Ticked rules, a zip of each for claude.ai, `STYLE.md` to paste into Project instructions, and a changelog of what changed since the previous build. Banned phrases in one scope are pooled into one `Never use these words or phrases: ...` rule.

A statement of the same rule in two chats stays two lines, with the same `seen` count on both. Two chats in different scopes never share a history. With scopes configured, a chat that matches none of them is `unscoped`: its statements go to a separate `## Scope: unscoped` section, are never pre-ticked, and `build` writes anything you tick there to its own `unscoped-style` skill.

The generated `SKILL.md` frontmatter follows the [Agent Skills specification](https://agentskills.io/specification) (`name`: 1-64 characters, lowercase letters, digits and single hyphens, equal to the directory name; `description`: 1-1024 characters, though tonebank writes 200 or fewer) and Claude Code's [skills documentation](https://code.claude.com/docs/en/skills). The tests check every generated file against those rules.

### `--polish`

Optional, off by default. `tonebank build --polish` makes one `POST https://api.anthropic.com/v1/messages` request per skill, using `ANTHROPIC_API_KEY`. **What is sent:** a short fixed instruction and the JSON list of that skill's tone rules. A rule that redaction would change is not sent and is not rewritten, and `build` warns; banned-phrase, sign-off, limit and other parameterised rules are never rewritten. Not sent: conversation titles, examples, sources, file paths, your config. If the reply is not a JSON array of the right length, your wording is kept.

## How well it works

What is measured is the part tonebank is responsible for: that every statement tonebank recognises as rule-like ends up in the history of the right scope and topic, in order, with your exact words. Whether a statement is current is not tonebank's call, so it is not scored.

| Fixture set (invented) | True statements | Recall | Precision |
| --- | --- | --- | --- |
| Evolving user (one user, 36 chats, 69 statements; the round 18 reviewer's set) | 69 | 69/69 = 100% | 69/70 = 98.6% |
| Scoped businesses (four businesses; the round 18 reviewer's set) | 74 | 74/74 = 100% | 75/75 = 100% |
| 18 invented evolving cases (one invented business each) | 54 | 54/54 = 100% | 54/55 = 98.2% |
| **All** | **197** | **197/197 = 100%** | **198/200 = 99.0%** |

Recall: the share of true statements that appear under the right scope and topic. Precision: the share of produced statements that match a true statement under the right topic. The two spurious statements are a sentence that confirms a draft ("Perfect, you can send it as it is." filed under `unsorted`), and a "Too formal." complaint, filed under formality, that the truth table does not list. `python tests/measure_topics.py` prints these numbers; the tests fail if recall drops below 100% or precision below 97 to 98% on a set.

The round 19 reviewer's data (invented: two businesses with Claude Code sessions, one evolving writer, six undated plain transcripts; 126 true statements, which I did not write) is in `tests/fixtures/review19/` and is scored by the reviewer's own scorer in `tests/test_review19.py`. On it, every statement lands under the right scope and topic: 126/126 recall, 128/128 precision (62/62 and 62/62 when the writer's chats and the transcripts are harvested together). The first harvest of that data lost 6 of 126 statements (4.8%) that had been said only once; those losses are fixed, and I fixed them with the data in front of me, so this is not a blind number any more. The tests fail if any statement is lost, misfiled, leaked into another scope, quoted inexactly or out of order.

**These numbers are optimistic.** I tuned the topic assignment on all three sets while building it (the first two are the reviewer's fixtures from the previous round, the third I wrote), so none of them is a blind test. Real exports will be worse in ways I cannot quantify; the fixtures are English, short, and written by me or a reviewer in similar wording.

The tests also fail if any of these stops being true on the fixtures: no statement is lost between `harvest`, `candidates.md` and a re-read of it; every topic history is in date order (also when the input order is shuffled); every quote is a slice of your own message, character for character; no statement lands in another scope; two scopes never share a history.

## Limits

- **The claude.ai export format is not officially documented.** Anthropic's [export help article](https://support.claude.com/en/articles/9450526-how-can-i-export-my-claude-data) says how to export but gives no file schema. The parser follows the shape other open-source importers use (`conversations.json`: `uuid`, `name`, `created_at`, `chat_messages[]` with `sender` `human`/`assistant`, `text` and/or `content[]` text blocks), based on the export format as of 2026, and is deliberately tolerant. I could not test it against a real export, only against invented fixtures of that shape. If your export differs, `harvest` will tell you "no conversations.json found" or skip what it cannot read; please open an issue with the (redacted) field names.
- **Claude Code's session JSONL is not officially documented either.** Field names (`type`, `message.content`, `isMeta`, `isSidechain` and so on) come from community write-ups and were not checked against an official source. Not run against a real `~/.claude/projects` here.
- **Detection is lexical, English only.** A rule phrased with none of the shapes above and no corrective cue is missed. It will count "Write a shorter follow-up email" as a correction, and miss a correction phrased without any cue ("Hmm, I'd have gone with something like..."). Questions are ignored even when they are really complaints ("Why is it so long?"). One-off content instructions are a larger source of false positives than I first claimed: "Avoid the M4 please, it's always jammed on Fridays", "Stop at route 5" or "Don't include prices" become candidate rules when phrased with don't, avoid or stop (a plain "change the date to Friday" does not, and neither does `Change 'Mum' to 'Mam'`, `Remove the bit about ...` or anything naming a date, price or file to rename, because those are read as edits to that draft; a one-off phrased some other way still gets through). Rules written as a list in the first message of a chat ("my rules:" and bullets) are read, but only the structured kinds (bans, sign-offs, limits, spelling, person, formatting); a first message that merely asks for something is not. Expect to untick or reword some statements; that is the point of the review step.
- **claude.ai artifacts are ignored.** Only plain text blocks are read. If Claude drafted an email inside an artifact, tonebank sees the surrounding chat text, not the draft, so before/after examples for that chat are missing or meaningless (the corrections themselves are still found). I have not confirmed how artifacts appear in a real export.
- **Redaction is pattern-based.** Names are only redacted if you list them (and then also inside sign-offs and banned phrases, which become `[name]`), and a draft quoted as an example can still contain details no pattern recognises, such as a street name. Read `candidates.md` before you share any skill. Bare domains (no `https://` or `www.`) are only redacted for common top-level domains (about 50, including `.ie`, `.de`, `.dev`, `.ai`); an unusual one is kept. Money-like patterns also catch some non-money decimals (a price-shaped `4.50`).
- **Scope suggestions are a guess from capitalised names.** `tonebank scopes` looks for capitalised names that recur in several chats or in chat titles, and for organisation clues ("the X team", "X crew", "Sam at X", a last word such as Studio or Bakery). It skips common first names, well-known places, the first word of a closing line ("Bright days, ...") and words that are mostly written in lower case elsewhere (those lists are general, in `src/tonebank/wordlists.py`, not drawn from any test data), keeps the shortest form that covers a longer one ("Acme" for "Acme Kayak Tours"; a distinctive name followed by a generic descriptor ("Acme Signs", "Acme Kitchens") is always shortened to the name alone, whatever share of the chats the longer form covers, so a lower-case `acme` matches too), leaves out a keyword made only of ordinary words ("Supper Club") when a distinctive name stands beside it, and merges names that appear together in the same chats or messages (a product and its company, "Tallyfox by Acme Labs", "Acme's Tallyfox") into one scope with both names as keywords, reads accented names as one name ("Železný" and "Zelezny", "Brøndum" and "Brondum", including ø and ł; `Đ` and `đ` also match `dj`, so a surname written with them and its `dj` spelling are one name, and the usual alternative transliterations of German, Nordic and Slavic letters match), and never offers a rule fragment such as "Use British" or a word from its general English list as a business. It misses a business that is named in only a few chats, mostly in dictated or lower-case text (a roofing firm named in 6 chats was missed on my tenth set; a yoga studio that the user types in lower case and that only the drafts capitalise, at the start of a sign-off line, is found since review 11 because its lower-case form counts as the same name), and a business that is never named in a chat, and it can still offer a person with an unusual name, a product on its own, a place that is not on the list, or a capitalised word. When the chats name only one business, `harvest` and `scopes` say "Found one business in N chats (...), so scopes are not needed" and do not advise adding scopes. A capitalised chat title counts as evidence for a name, and weekdays and months are never offered as businesses. Read `tonebank.toml` before you rely on it.
- **Task type is a keyword guess.** A chat counts as code only on code-shaped evidence: `class` alone no longer does (a yoga class is not code), `class Account(Base):` does. Other ambiguous words (`script`, `function`, `bug`) still count, so check the `### Task:` headings.
- **Skills are validated, not run.** I validated generated skills against the specification rules and Claude Code's documented frontmatter; I could not load them into Claude Code or claude.ai from this Linux workspace. For claude.ai (web), I built the zip to the documented layout but did not upload it; `STYLE.md` is the paste-into-Project-instructions route.
- **`--polish` has only been tested against a mocked HTTP layer,** never the live API, and I have not confirmed that the default model ID `claude-sonnet-5-5` is available to your key; set `--model` or `polish_model` if not.
- **Platforms.** Developed and tested on Linux with Python 3.10 and 3.13. The code uses only portable standard-library calls, but I have not run it on macOS or Windows.
- **Scope keywords are published.** Your scope keywords are written into the skill description ("mentions of ..."), so do not put anything private there. A keyword that redaction would change (a name in `redact_names`, an email address) is left out of the description.
- **tonebank does not decide which statement is current.** That is the design: it files and orders, you (or an agent following `AGENTS.md`) choose. The one exception is the pre-tick described above, which is deliberately narrow. If you run `build` without opening `candidates.md`, you get only the topics where you never changed your mind.
- **Topic assignment is a keyword guess, measured only on invented data.** It is checked on the fixture sets listed under "How well it works", which I also used to develop it, so those numbers are optimistic. A statement with no topic noun and no banned phrase (`Perfect, you can send it as it is.`) goes to `unsorted` or is dropped; a pronoun-only take-back (`Use it whenever you like now.`) is attached to a topic only when exactly one phrase in the draft it answers fits. Check `unsorted`.
- **"Rule-like" is a test, not a promise.** A sentence with no topic word, no quoted phrase, no number with a unit and no ban or release wording (for example `Be a bit warmer.` in a reply that no correction cue marks) is not filed. On the round 19 reviewer's held-out data (126 invented statements) none was lost; that data was also used to fix the detector, so I do not know the rate on real chats.
- **One-off sentences are not statements.** "This time", "for this piece" and similar are skipped on purpose, so they never appear in a history. A one-off phrased some other way can appear as one.
- **Conflict warnings are partial.** `build` compares only ticked statements of one scope and topic that it can read as a value (a sign-off, a greeting, a banned or requested word, a count limit, spelling, person, formality, a few formatting rules). Two free-text tone rules that disagree are both built without a warning.
- **The agent guide has one held-out measurement, on an earlier wording.** 25 of 31 histories right on the reviewer's held-out set, with the 6 misses all in the cases the guide did not decide; the guide has been changed to decide them and the new wording is unmeasured (see "Which boxes to tick"). One model, invented histories. Expect worse on real ones.
- **Size.** `conversations.json` is loaded whole with the standard-library JSON parser, so memory grows with file size, and files over 1 GiB are refused. I have not re-timed a large export since the round 19 rewrite. Names are looked for in the first 40,000 characters of each chat; task type and scope are judged from the first 10,000.

## Contributing

```bash
git clone https://github.com/boscofoulsham/tonebank && cd tonebank
uv venv && uv pip install -e ".[dev]"
.venv/bin/pytest --cov=tonebank          # tests and coverage
.venv/bin/ruff check . && .venv/bin/ruff format --check .
python tests/measure_topics.py           # recall and precision of topic assignment
python examples/make_example.py          # regenerate the invented example data
```

Tests cover the parsers, the detector, extraction, scope assignment, redaction, the history guarantees above, `candidates.md` round trips, conflict warnings, `SKILL.md` validity, build idempotence and the real CLI end to end. One test fails if the "Real output" block above stops matching what `tonebank demo` prints. `AGENTS.md` and `src/tonebank/guide.md` must stay identical (a test checks).

## License

MIT. See [LICENSE](LICENSE).

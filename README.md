# tonebank

Collect the tone and style corrections you keep giving Claude ("shorter", "less formal", "never say 'I hope this finds you well'") and turn the ones that are still true into a skill that every chat and agent can use. `harvest` reads your claude.ai data export and your Claude Code sessions and writes `candidates.md`: **every sentence you wrote, by scope, oldest first, with its date and chat title**. It does not decide which sentences are rules. You, or your coding agent, read the list and tick the lines that are rules that hold today; `build` writes `SKILL.md` files, plus a ready-to-upload zip of each one for claude.ai, from the ticked lines only. It runs entirely on your machine.

## Why

I kept spending an hour in one chat getting email tone right, then opening a fresh chat and watching the same mistakes come back. The corrections were already sitting in my chat history, so this tool lists everything I said, in order, with dates, and lets me (or an agent) pick the rules that are in force today and build a skill from them. Other people have asked for the same loop for coding agents:

- [anthropics/claude-code#23075](https://github.com/anthropics/claude-code/issues/23075), "Self-Improving Instructions - Auto-suggest CLAUDE.md updates": asks for suggestions when the user corrects Claude or the same question recurs, with the user approving each change.
- [anthropics/claude-code#44506](https://github.com/anthropics/claude-code/issues/44506), "Claude Code makes unauthorized layout changes and doesn't learn from corrections": a user repeating the same correction in one session.
- [Show HN: Turn repeated coding-agent corrections into rules/skills](https://news.ycombinator.com/item?id=49511274): a desktop app with the same idea for coding agents (3 points when I checked, so modest interest).

Those are about code. tonebank is aimed at writing style, and at claude.ai web chats, which have no equivalent today. I checked the three links above on 3 December 2026; I have not measured how many people want this.

## Real output

This is the whole of `tonebank demo`, copied from a real run against the invented data in `examples/` (two made-up businesses, a bakery and a bike-repair shop). `harvest` ticks nothing, so the demo ticks ten lines for you, chosen by hand the way a reader would (the latest line on each point), and rewords one of them; then it builds. It prints the first lines of `candidates.md` and a stretch of the bakery list around the first ticked line, and trims its own long skill text with `...`.

```text
Read 13 conversations (12 claude.ai, 1 Claude Code).
Listed 58 lines from 59 sentences you wrote, in 3 scopes, oldest first. Nothing is left out; identical sentences share one line with every date.
Nothing is ticked: you, or your coding agent (`tonebank guide`), tick the lines that are rules.
4 lines are in the unscoped section: add the missing business's keyword to tonebank.toml and harvest again.
Demo only: nobody is here to read the list, so 10 lines are ticked for you, chosen by hand.

== tonebank-demo/candidates.md (excerpt) ==
# tonebank candidates

<!-- tonebank:candidates v3 -->
<!-- tonebank:harvest conversations=13 claude_ai=12 claude_code=1 transcripts=0 sentences=59 lines=58 -->

Every sentence you wrote, by scope, oldest first, exactly as you wrote it, except that some personal details are
replaced by [placeholders]. The names you listed are always replaced. Emails, phone numbers, web addresses, UK
postcodes in capitals, street lines (such as at 12 Mill Lane) and amounts with a currency sign or word are replaced
on a best-effort basis: some forms get past, so read every line for personal details before you tick it, and
read the built skill before you upload it. tonebank has not read the list for rules and has ticked nothing: you
do (or the coding agent helping you: `tonebank guide`). Pick out the lines that state a rule that holds now and tick them `- [x]`.
A later line can change, narrow or take back an earlier one, so read from top to bottom. You can reword a ticked
line (the skill then says what you wrote), add `  - writing: email` (or social, code, docs, or a word or two
of your own such as newsletter) under a line that applies to one kind of writing, or add your own `- [x] Your
...
- [ ] Thanks, that's good. <!-- id:15a4f982 -->
  - date: 2026-02-17
  - chat: "Flour supplier delay email"
- [ ] Write a short email to our regular customers about Christmas bread orders opening on 1 November. <!-- id:af8c03b1 -->
  - date: 2026-03-09
  - chat: "Christmas order email to regulars"
  - topic guess: length
- [ ] It's for the bakery. <!-- id:9cd29f68 -->
  - date: 2026-03-09
  - chat: "Christmas order email to regulars"
- [x] Stop opening with 'I hope this finds you well'. <!-- id:25b4f77f -->
  - date: 2026-03-09
  - chat: "Christmas order email to regulars"
  - topic guess: greeting
- [ ] It sounds like AI. <!-- id:675e220b -->
  - date: 2026-03-09
  - chat: "Christmas order email to regulars"
- [ ] Also less formal. <!-- id:eeffb9b2 -->
  - date: 2026-03-09
  - chat: "Christmas order email to regulars"
  - topic guess: formality
- [ ] A customer's birthday cake from Crumb & Co was collected 40 minutes late. <!-- id:f1b5e9ea -->
  - date: 2026-04-21
  - chat: "Late cake apology email"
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
description: "Style rules for bakery, learned from the user's own corrections. Use when writing emails or social posts or other text for bakery (mentions: Crumb & Co, bakery, sourdough)."
---
<!-- generated by tonebank 0.1.0; sha256=7453ec322c022949347100b253c552608c5fc746f5b33acf3dfe71b956979af1; edit candidates.md and run `tonebank build` rather than editing this file -->

# Style: bakery

These rules are the user's own instructions, picked out of what they wrote in their chats. Apply every rule in every draft, without announcing that you are doing so. A section named after a kind of writing applies only to that kind of writing.

## Rules

1. Stop opening with 'I hope this finds you well'.
2. That's too formal, more casual please.

## Email rules

1. Keep it under 30 words.

## Social post rules

1. No emojis please.
2. No hashtags.

## Source note

Built by tonebank 0.1.0 from 5 ticked lines of candidates.md. Each rule is the user's own wording of a sentence they wrote in a chat, or a rewording the reader of the list put in the ticked line.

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

# 4. Open tonebank/candidates.md and tick the lines that are rules that hold now (or ask your coding agent: it
#    reads AGENTS.md, which `uvx tonebank guide` prints)
# 5. Build the skills straight into Claude Code's personal skills folder
uvx tonebank build --skills-dir ~/.claude/skills
```

## What `candidates.md` is

For each scope (one business or client), `harvest` writes **every sentence you wrote, oldest first**: every message you wrote (consecutive messages of yours included). Each sentence is one checkbox line, exactly as you wrote it, with the day you wrote it (UTC, per message, so a chat that runs for months has several dates) and the chat title.

```text
- [ ] Never say 'bespoke'. <!-- id:5cfd9a09 -->
  - said 2 times: 2026-01-20, 2026-04-14
  - chats: ["Honey order email", "Swarm notice email"]
- [ ] You can say bespoke again. <!-- id:3b7a1f20 -->
  - date: 2026-03-01
  - chat: "Jar label wording"
```

What `harvest` guarantees, and what the tests check on the reviewers' invented data and on built chats:

- **Nothing is left out.** Every sentence of every message you wrote is a line, with no test of whether it looks like a rule: greetings, thanks, sign-offs and lines with no letters are listed too ("Hi all," and "Many thanks," can themselves be rules). There is no filter to switch off; `--keep-all` is accepted for old scripts and does nothing. Messages you typed while Claude Code was still working are listed too. The only things not read are messages that are not yours or not typed by you (see "What is skipped" in Limits), and a record of a kind tonebank does not know is counted and named in a warning when it could hold words of yours.
- **Exact words.** A line is the sentence as you wrote it, cut after `.`, `!`, `?` or at a line break (also U+2028 and the other Unicode line separators) (a list number or `e.g.` does not cut), with runs of white space made one space and half an emoji (a lone surrogate, left where a program cut a text) shown as `�`. The whole message is redacted first and cut afterwards, and white space is not changed before the patterns run (so a no-break space inside an amount still counts). Redaction has two parts that make different promises.
- **Guaranteed: the names you list.** Every name in `redact_names` (and `--redact-name`) is replaced by `[name]` in every line, chat title and message printed by tonebank, in the forms below. If a listed name survives in one of them, that is a bug. A name you did **not** list is not found: the tool does not recognise names.
  - **How it is typed:** in any case; with its accents or without them, typed as one letter or as a letter and a combining accent; in Unicode compatibility forms; with letters such as `ß`, `æ` and `þ` as `ss`, `ae` and `th`; with invisible format characters inside it.
  - **Between its parts:** white space (a line break too), an apostrophe or prime, a hyphen or dash of any length, underscore, full stop, slash, backslash, plus sign, middle dot, or nothing.
  - **What stands beside it:** anything but a letter. `_`, digits, `/`, `.`, `@`, `#` and the like end a name, and so does the change from a lower-case letter to a capital. Letters with no such change make it a different word.
  - **Middle names and initials.** A listed name of two words or more is also found without its middle words, and with one or two middle names or initials that are not in the list, whichever form you listed. An unlisted middle word counts as a name when it is set off by white space (at most one line break beside a full middle name), a hyphen, an underscore, a full stop after an initial, or a change of case, and starts with a capital (or the first and last name are in lower case too). A word such as `and`, `to`, `for`, `with` or `called` is never taken as a middle name. A listed name that itself holds `&`, `and`, `of`, `the`, `for`, `at`, `to`, `my` or `our` is taken as a business name and matched only with all its words.
  - **Beside an address.** Names are found before anything else, so an email or web address typed straight after a name leaves no part of it.

  <!-- name forms -->
  - listed `Wendeline J. Quabbenhurst`: `Wendeline J. Quabbenhurst`, `Wendeline J Quabbenhurst`, `Wendeline Quabbenhurst`, `Wendeline\nQuabbenhurst`, `Wendeline J.\nQuabbenhurst`, `Wendeline Jane Quabbenhurst`
  - listed `Wendeline Quabbenhurst`: `Wendeline J. Quabbenhurst`, `Wendeline\nJ. Quabbenhurst`, `Wendeline Jane Quabbenhurst`, `WendelineJQuabbenhurst`, `wendeline_jane_quabbenhurst`
  - listed `Quorrina Velsthwaite`: `QUORRINA VELSTHWAITE`, `Quorrina-Velsthwaite`, `quorrina.velsthwaite`, `invoice_quorrina_velsthwaite.pdf`, `@QuorrinaVelsthwaite2`, `/home/dev/quorrina_velsthwaite_site`, `sendQuorrinaVelsthwaite`, `QuorrinaVelsthwaiteInvoice`
  - listed `Ilvessa D'Arcavel`: `Ilvessa D’Arcavel`, `Ilvessa DʼArcavel`, `ILVESSA DARCAVEL`
  - listed `Anne-Marie Tolliday`: `Anne Marie Tolliday`, `Annemarie Tolliday`
  - listed `Léontine`: `Leontine`, `LÉONTINE`, `Le\u0301ontine`
  - listed `Ysolde Marrowkin`: `Ysolde Marrowkin@example.com`, `Ysolde Marrowkin|ysolde@example.com`, `Ysolde Marrowkin/ysolde@example.com`, `ysolde marrowkin.com`
  <!-- /name forms -->

  Kept apart, because it is or may be something else: <!-- kept apart -->`Annabelle` for listed `Anna`, `Banna` for listed `Anna`, `Wendeline and Quabbenhurst` for listed `Wendeline Quabbenhurst`, `Wendeline called Quabbenhurst` for listed `Wendeline Quabbenhurst`<!-- /kept apart -->. **Not claimed:** a first name or surname alone, the surname first, `W. Quabbenhurst`, a comma, colon, digit, bullet, `|` or `**` between the parts, three or more unlisted middle names, look-alike letters from another alphabet, and other spellings (`Aasa` for `Åsa`). List those forms too if you use them.

  The same holds for chat titles, the project folder name added to a Claude Code title, and file names printed in warnings. A scope is never suggested or written for a listed name or a word of one (`scopes` leaves it out and says how many it left out, without printing them), a configured scope whose name holds one is refused, and `build` replaces a listed name in any ticked line by `[name]` and refuses a `writing:` line that holds one.
- **Best effort: everything else, kept narrow on purpose.** Emails, phone numbers, amounts, UK postcodes, street lines and web addresses are replaced by patterns for common forms, and many forms get past them. They are a safety net, not a promise. tonebank also reads coding sessions, so a pattern that changed ordinary text was dropped or made to wait for a clear sign, and the cost is a higher leak rate (measured below). **Read every line before you tick it, and read the built skill before you upload it anywhere.** What the patterns cover:
  - **Emails** (`[email]`), also with accents, `&`, `=`, `/` or `'` before the `@`. Not `pkg@1.2.0`, `icon@2x.png` or `git@host:owner/repo`.
  - **Phone numbers** (`[phone]`): a UK number with its leading 0 (11 digits, or 10 in three groups or more, with spaces, dots, hyphens, dashes, a slash or brackets between the groups); a number with a leading `+` or `00` and a country code; a 3-3-4 number with brackets round the first group, or with hyphens or dots after a word such as `call`, `ring`, `phone`, `tel` or `text`. Not after a word such as `SKU`, `part`, `order`, `ref`, `batch`, `code` or `ISBN`, and not four hyphen groups that pass the ISBN-10 check.
  - **Web addresses** (`[url]`): anything that starts with a scheme (`https://`, `ftp://`) or `www.`, except `localhost` and template slots (`https://{host}/`); a bare lower-case name that ends in one of the few endings listed under Limits (`shop.example.com`); and one that ends in `.org` or `.net` only after `visit`, `website`, `site`, `web`, `url`, `homepage`, `domain`, or `book at` and the like, because `team.org` and `invoice.net` are also code names.
  - **UK postcodes** (`[postcode]`): in capitals, with white space between the halves, when the area is a real UK one (without white space only after the word `postcode`). Not when the end reads as a size, a unit or a place in a list (`Z1 1GB`, `Z8 5MM`, `Z2 4TH`), and not `V8 4WD` or `A4 2PP`.
  - **Street lines** (`[address]`): a house number or range (`14`, `14/2`, `14-16`, `14 to 16`), one to four name words with a capital, and a street word with a capital (Street, Road, Lane, Avenue, Crescent, Boulevard, Gardens, Close, Court, Drive, Way, Place, Square, Grove, Hill, Park, Row, Walk, Mews, Parade, Rise, Green, Yard, Lodge, Terrace and the usual short forms), **only** after `to`, `at`, `from`, `address`, `c/o`, `deliver`, `ship`, `post` or `send` (`Deliver to 14 Example Street`), or before a UK postcode with up to three place names between them. Without such a sign `14 Example Street` stays, because `3 Carbon Road` and `10 Reasons To Hit The Road` have the same shape. It also stays after a count word (`3 Bed Terrace`), near a word such as `title`, `headline`, `rename` or `compare`, and before a word that carries it on (`at 3 Carbon Road bikes`).
  - **Amounts with a currency marker** (`[amount]`): `£ € ¥` before or after the number; `$` before it, but `$` and two digits (`$40`, `$10-$20`) only after a word about paying (`costs`, `price`, `fee`, `budget`), `$` and one digit never, and never after a letter or another `$` (`$B$40`); `gbp`, `usd`, `eur` before or after it; `quid`, `dollars`, `bucks`, `euros`, `pence`, `cents` after it; `pounds` after it only when a word about paying comes shortly before and no `of` follows.

  A bare number, a date, a decimal, a version, a video size such as `1080p`, a file name, a code name such as `logger.info`, `user.email` or `df.org_id`, a digit run such as `0004512` and a word such as `Frobnic.NET` stay as written. **What leaks**, among others: all of the above without the sign it needs; a postcode in lower case or with a hyphen; a street line with a lower-case street word, no house number, or the number last; a flat or house name, a non-UK address, a place name; an amount in words (`fifty pounds`), `99p`, another currency word (`5 CHF`); an email written as words or with spaces round the `@`; a web address with a capital letter (`Example.com`) or another ending (`shop.example.io`, `example.ie`); a phone number right after a digit and a space (`Rooms 1 to 3 01632 960555`; of several numbers in a row with only spaces between them, only the first is replaced), with an extension, or as `202 555 0143` or `1234567890`; and a name you did not list.
- **How well that holds, measured.** Three reviewers wrote variants of the forms above (`tests/review23_variants.py`, `tests/review24_variants.py`, `tests/fixtures/review25/R-rows.json`); the tests pin these numbers.
  - **Listed names:** 0 of 66 leak on review 23's list, 0 of 335 and 0 of 48 (glued to an underscore, digit, slash or `@`) on review 24's, 0 of 290 on review 25's.
  - **Best effort, forms the README claimed when the reviewers wrote their lists:** 13 of 295 leak on review 23's list, 13 of 224 on review 24's, and 23 of 147 on review 25's (15.6%). Of those 23, 18 of 24 are street lines written with no `to`, `at` or postcode; the others are `$75`, a postcode with no space, `202-555-0143`, and two `.org` and `.net` addresses, each without its sign. Before round 25 these were 6, 10 and 0: this is the price of leaving ordinary text alone.
  - **Ordinary strings changed:** 0 of the 30 ordinary strings on review 23's list, 0 of the 45 on review 24's, 0 of the 72 on my own list of round 24, and 0 of the 75 on review 25's (15 of 75 before round 25: `df.org_id`, `$B$40`, `10 Reasons To Hit The Road` and the like). **I tuned the patterns with all four lists in front of me,** so these zeros are not a measure of text nobody has tried. I then wrote 55 more strings of the same kinds after the patterns were changed (`tests/keepers25.py`): 0 of the 55 changed on the first run, and the code before round 25 changes 43 of them. I wrote those too, knowing the patterns, so expect some ordinary text to be changed in your data. Review 26 tried 60 ordinary work messages (0 changed) and 20 strings made to look like the patterns: 9 changed, and 7 still do, among them two `s3://` paths and `x.com` (`[url]`), `B1 2AA cells` (`[postcode]`), an 11-digit account number and a spaced barcode that start with 0 (`[phone]`), and `from 12 Column Row to 8` (`[address]`).
  - **Forms the README does not claim** leak as documented: 21 of the 31 forms on review 23's list, 25 of 59 name forms and 9 of 10 others on review 24's.
- **In order, with dates.** Lines are ordered by the time of the message (UTC). A message with no time of its own keeps its place in its chat: it is sorted with the time of the message before it and shown as `2026-03-01 (estimated)`. Consecutive messages of yours are never merged; each keeps its own date. Lines with no date at all (a plain transcript) come last, ordered by the full path of their file (so the order does not depend on the order of the sources on the command line), with no `date:` line.
- **Said twice is one line.** Exact duplicates (same characters, same scope) share one line with `said N times:` and every date, placed at the place of its last dated time (an undated time adds no date and does not move the line). Sentences that differ in any character, even case, stay separate.
- **Scopes stay apart.** A sentence is only ever in the scope of the chat it came from, and the same sentence in two scopes is two lines.
- **Stable ids.** The id of a line is a hash of its scope and its text, so it is the same on every run, in any input order, however many other chats are added. `harvest --merge` uses it to keep your ticks, rewording and `writing:` lines.
- **`topic guess` is a hint.** It is read from topic words in the sentence and is often absent or wrong. Nothing depends on it.

tonebank does not pick out rules, label them, write rule text or judge which one is current. That is for the reader.

## Which boxes to tick

`AGENTS.md` in this repository (and `tonebank guide`, which prints the same text) tells a coding agent how to read the list. In short, the agent:

1. reads one scope at a time, top to bottom, and picks out the sentences that are style rules (a greeting, a banned phrase, a length limit, spelling, formatting) and skips the rest (what to write about, comments on one draft);
2. groups them by point (the greeting, the sign-off, the ban on 'leverage', the word limit for emails) and decides each point on its own;
3. applies the current-rule rules: the latest explicit statement on a point wins; a standing statement ("from now on", "instead") replaces, and only an explicit limit to a kind of writing or an occasion narrows; a general line does not replace a rule that names a kind unless it says "anywhere" or "everything"; a retraction cancels the ban it names (a general one does not cancel a ban that names a kind, unless it says so); a release limited to an occasion is an exception, but one limited to the same kind of writing as the limit it cancels is a retraction; one-offs are not rules; undated lines are not the newest;
4. ticks the line that states each current rule, rewords it where the sentence needs its context ("Use it again." becomes "'Sparkly' is allowed again."), and adds `  - writing: email` under a rule that is only for one kind of writing;
5. asks you when the dates and quotes leave a point open, in one message that quotes the lines, and checks the list of scopes with you before it ticks anything (the scope list is a suggestion);
6. takes names, contact details, addresses, amounts and client names out of the rules it ticks or rewords, reads the dry run (which prints the whole text) and the built `SKILL.md` before suggesting an upload, and does not rely on the redaction net;
7. joins a rule that the splitter cut from its value ("Sign off with:" and the lines after it), reads a long list one scope at a time and in chunks, and keeps a note per point.

Worked example, invented data. Greeting lines for one scope:

```text
- [ ] Start with Dear customer, please.      2026-01-06
- [ ] Let's open with Hello there instead.   2026-02-10
- [ ] From now on it's Hi friend.            2026-04-02
```

Tick only the third line. `AGENTS.md` has twenty-two examples, including the unclear case.

**What has been measured, and what has not.** Earlier formats of this tool wrote rule texts, kind labels and topic histories, and a fresh Sonnet 5.5 agent was given the guide for that format and one topic history at a time. On invented data: a development set of 37 histories I had seen scored 36 of 37 on the first guide and 37 of 37 on the revised one; a held-out set of 31 scored 25 of 31 (22 of 22 on the histories the guide decided, 2 of 2 partly, 1 of 7 on those it did not); a second held-out set of 32 scored 29 of 32 (22 of 25 decided; one miss was a wrongly ticked undated line, two were cases where the agent asked the person instead of deciding). Those measured earlier formats.

For the present format ("every sentence, oldest first, nothing ticked") there are five measurements, each of a different version of the guide; the fifth is of the current one. On 2026-12-12 a fresh Sonnet 5.5 agent was given the guide and lists of unseen invented data three times, each time at a different commit of the guide, and each time scored 100% on the reviewer's answer key: **14 of 14** cases exact (60 of 60 points, 0 forbidden lines ticked) with the guide **at a34a991**; **13 of 13** (48 of 48 points, 0 forbidden) with the guide **at ccd7bcf**; **13 of 13** (41 of 41 points, 0 forbidden lines ticked, `writing:` labels right in 40 of 40, 3 questions asked) with the guide **at 19b69f9**. Each is one model, one run, invented data, the guide as the only instruction, and each describes only the commit it measured (the hashes name the tree as it was then; the history has since been rewritten, so they may not resolve in a clone). A fourth run, on 2026-12-13, was made by the coordinator, not by me, on 14 unseen invented lists (104 lines) that the round 24 reviewer wrote and keyed from the guide **at 05d31ed**: **14 of 14** cases exact, **41 of 41** points, 0 forbidden lines ticked, `writing:` labels right on **40 of 41** (the miss: it labelled "no puns" `headline`), personal details removed in 2 of 2 cases, list numbers dropped in 4 of 4, 7 questions asked. One model, one run, invented data, the guide as the only instruction, and it describes only the guide at 05d31ed. It also reported seven gaps in that guide, and **the guide has changed since** to close them: a greeting or sign-off value is the rule's content (the business's own name stays; only third parties and their contact details go); a rule line with contact details is reworded to keep the rule, and the person is told; `writing:` takes any short noun for a kind of output the person named, an occasion stays in the rule text, and a ban on a feature of a kind gets the kind only when the words name it and the rule applies to it alone; a rule that names another business than its scope is not ticked there and the person is asked whether that business needs a scope; rule 4 now says what rule 7 says about a general retraction; an undated time in a `said N times:` line adds no date and does not move the line (the code does the same); and example 2 no longer says that a bare "Shorter." replaces a numeric limit (it does not: it is a comment, step 2 of "What to do"). Round 25 changed three wordings in it again: which street lines are replaced, that a bare greeting line is never ticked itself, and which list a reference points to. **The current guide is that version (d8fdbfd), and it has been measured once:** on 2026-12-26 the coordinator gave it to a fresh Sonnet agent with 14 unseen invented lists that the round 25 reviewer wrote and keyed: **14 of 14** cases exact, **35 of 35** points, 0 forbidden lines ticked, `writing:` labels right on **32 of 32**, personal details removed in 4 of 4 cases. Again one model, one run, invented data, the guide as the only instruction. Each result describes only the commit it measured (the hashes name the tree as it was then; the history has since been rewritten, so they may not resolve in a clone).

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
| `tonebank harvest [SOURCE ...]` | Reads chats and writes `tonebank/candidates.md`: every sentence you wrote, by scope, oldest first. Ticks nothing. Writes nothing into skills. |
| `tonebank scopes [SOURCE ...]` | Suggests one scope per business from names that recur in your chats; `--write` appends them to `tonebank.toml` (existing scopes are never changed). |
| `tonebank build` | Writes one `skills/<scope>-style/SKILL.md` per scope (with a section per kind of writing), a `zips/<skill>.zip` for claude.ai, `STYLE.md` and `BUILD-CHANGELOG.md` from the lines you ticked. |
| `tonebank guide` | Prints the guide for coding agents (the same text as `AGENTS.md`). |
| `tonebank stats` | Summarises the last harvest and build. |
| `tonebank demo` | Runs the whole flow on the bundled invented data. |

Every command takes `--help` and `--version`.

**harvest** options:

- `SOURCE`: a claude.ai export `.zip`, the extracted folder, a `conversations.json`, a Claude Code `.jsonl` file or projects folder, or `.md`/`.txt` transcripts with `User:` / `Assistant:` markers. Several sources can be given; a folder is read for everything in it (claude.ai export files, Claude Code sessions and transcripts, side by side); every copy of a chat that appears in several files is read, and messages are merged by their own id, so a later snapshot of a chat adds its newer messages and nothing is dropped. A file that cannot be read is named in a warning (see "Which files are read" in Limits), and the summary says how many warnings there were.
- `--claude-code` and `--claude-code-dir DIR`: include Claude Code sessions (default `~/.claude/projects`, or `$CLAUDE_CONFIG_DIR/projects`).
- `--since YYYY-MM-DD`: only sentences written on or after that day (UTC, per message). A message with no time of its own is kept when a neighbouring message of its chat is inside the window; a message with no date at all (a plain transcript) is skipped and the summary says how many; if nothing is left, `harvest` stops with an error.
- `--scope NAME` (repeatable): only conversations assigned to that scope.
- `--keep-all`: deprecated, does nothing (nothing is left out any more).
- `--redact-name NAME` (repeatable): extra names to redact.
- `--merge` / `--force` / `--dry-run`: what to do when `candidates.md` already exists (see Safety).
- `--json`: machine-readable summary on stdout, one entry per line.

**build** options: `--candidates FILE`, `--skills-dir DIR` (default `tonebank/skills`), `--dry-run` (prints the whole text of every file it would write, so it can be read first), `--check`, `--force`, `--prune`, `--polish`, `--model ID`, `--split-by-task` (one skill per scope and task type instead of one per scope), `--no-zip`, `--json`.

Shared: `--config FILE` (default `./tonebank.toml`), `--out DIR` (default `tonebank`).



**Exit codes.** `0`: success. `1`: the build refused because it would overwrite files it did not write; or `--check` found the skills out of date; or a ticked rule sits under no `## Scope:` heading; or nothing could be built. `2`: usage or input error. Errors are one-line messages, not stack traces. Output has no colour codes.

### Safety

- `harvest` refuses to touch an existing `candidates.md` unless you pass `--merge` (keeps your ticks, rewording and `writing:` lines, matched by id; keeps ticked or hand-written lines even if they were not seen this time) or `--force` (replaces it). `--dry-run` shows what would happen and writes nothing.
- Every file `build` writes carries a content hash inside it (a `sha256=` stamp in the generated-by line; a zip is checked through the stamp in the `SKILL.md` inside it). `build` regenerates a file only if its content still matches its own stamp. It will not overwrite a file you edited, or a file it did not write, and if any file is in that state it writes nothing at all and exits `1`. The check lives in the file itself, so it still protects you if you move or copy the skills folder or delete `.tonebank-state.json`. `--force` overrides. `--dry-run` prints what it would write. `--check` is a dry run that exits `1` if anything would change, for CI.
- A zip is regenerated only if it holds exactly the one `SKILL.md` tonebank wrote and that file still verifies; a zip you added files to is left alone.
- Skills that no longer have ticked lines are kept and reported. `--prune` deletes them (and their zips), and only if you have not edited them.
- Writes go to a temporary file and are renamed into place, so an interrupted run does not leave a half-written file. Ctrl-C exits with status 130.
- No network access unless you pass `--polish`.

## Configuration

An optional `tonebank.toml` in the working directory (or `--config`):

```toml
redact_names = ["Rosa", "Tomasz"]   # replaced with [name] in everything tonebank harvests from your chats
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

A conversation goes to the scope whose keywords appear most often in its title (counted three times) and text, whole words, case-insensitive. With no `[scopes.*]` at all, every chat is in `default_scope`. Once any scope is configured, a chat that matches none of them is `unscoped` (a section of `candidates.md` that is never built), not `default_scope`. A scope may not be named `unscoped` or the same as `default_scope`. A scope name may not hold a name from `redact_names` or a word of one (three letters or more), because the name becomes a heading in `candidates.md`, a skill name, a folder and a zip name: the config is refused with a message that does not repeat the name. With `proper_noun = true`, a keyword counts only where it is used as a name: in the chat title in the case you wrote it, capitalised as written in the middle of a sentence, or followed by a business word (team, crew, studio, shop and similar). "I need a new hazel hedge" then does not put a chat in the Hazel scope; "Write a post for Hazel" does. Matching ignores accents and treats the letters that carry no separable accent (ø, ł, æ, đ, ð, ß, œ, þ, ı, ħ) as their plain forms, so a keyword `Brøndum` also matches `Brondum`, `Łabuda Bikes` matches `Labuda Bikes` and `Železný` matches `Zelezny`; skill names are transliterated the same way (`brondum-style`, not `brndum-style`). `tonebank scopes --write` sets `proper_noun` for you only when a name it found is an ordinary English word from its general word list; an invented name, however you type it, matches without it. Each scope becomes part of a skill name, so two scope names that slug to the same text are rejected. `tonebank scopes SOURCE --write` writes a first draft of these blocks for you (see Quickstart).

## How it works

1. **Parse.** claude.ai exports are read in memory (a zip is never extracted; zips inside folders and zips inside zips, three levels down, are opened). Text is read as UTF-8 (a byte-order mark is dropped; UTF-16 with a mark is read too); in a UTF-8 file each byte that is not UTF-8 is read alone as Windows-1252; a file with no sign of UTF-8 is read as Windows-1252, then Latin-1; a warning says so. Claude Code lines that are tool results, `isMeta`, sidechain, compaction summaries, slash-command and shell wrapper blocks (the words after a slash command are kept), task notifications or messages marked as another program's are not read, and neither is a line that is not JSON (counted in a warning); nothing else is dropped because of what it says. A line, attachment or block of a kind that is not in tonebank's lists is counted and named in a warning when it could hold text. Every transcript file and every Claude Code session file is a chat of its own, identified by its full path.
2. **Assign scopes.** A chat goes to the scope whose keywords appear most in its title and text (see Configuration).
3. **List.** Every message you wrote is redacted whole (the names you list are exact; emails, phone numbers, URLs, amounts with a currency marker, UK postcodes and street lines are a best-effort net), then cut into sentences (after `.`, `!`, `?` and at line breaks), and filed under its scope with the day you wrote it and the chat title. Nothing is left out; exact duplicates are joined. Lines are sorted by message time, undated ones last.
4. **Review.** You, or an agent following `AGENTS.md`, tick `candidates.md`.
5. **Build.** One `SKILL.md` per scope (an `unscoped-style` skill only if you tick something in the unscoped section), with a section per kind of writing when ticked lines carry a `writing:` line; `--split-by-task` gives one skill per scope and kind. Each rule is the text of a ticked line, tidied to a sentence. A zip of each skill for claude.ai, `STYLE.md` to paste into Project instructions, and a changelog of what changed since the previous build are written too. `build` does not compare ticked lines with each other, except that a line with the same text as one already built (white space, a first capital and a closing full stop aside) is built once, and a listed name in a ticked line is replaced by `[name]`.

The generated `SKILL.md` frontmatter follows the [Agent Skills specification](https://agentskills.io/specification) (`name`: 1-64 characters, lowercase letters, digits and single hyphens, equal to the directory name; `description`: 1-1024 characters, though tonebank writes 200 or fewer) and Claude Code's [skills documentation](https://code.claude.com/docs/en/skills). The tests check every generated skill against those rules.

### `--polish`

Optional, off by default. `tonebank build --polish` makes one `POST https://api.anthropic.com/v1/messages` request per skill, using `ANTHROPIC_API_KEY`. **What is sent:** a short fixed instruction and the JSON list of that skill's rules (the text of the ticked lines). A rule that redaction would change is not sent and is not rewritten, and `build` warns. Not sent: conversation titles, dates, file paths, your config. If the reply is not a JSON array of the right length, your wording is kept.

## What the tests guarantee

`harvest` has no recognition step that can miss a rule, so what is checked is that nothing is lost, altered, misplaced or leaked. The reviewers' invented data sets (businesses with Claude Code sessions, one evolving writer, plain transcripts; I did not write them) are in `tests/fixtures/`, with the reviewers' lists of what they counted. `tests/lossless_lib.py` reads the chats itself, not with tonebank's parsers.

| Data | Chats | Sentences you wrote | Lines | Left out | Statements the review counted | Lost | Wrong scope | Wrong date | Out of order |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Review 19 data (sets a, b, c) | 100 | 322 | 232 | 0 | 126 | 0 | 0 | not in its list | 0 |
| Review 20 data (sets a, b, c) | 94 | 347 | 269 | 0 | 133 | 0 | 0 | 0 | 0 |
| Review 21 data (sets a, b, k) | 79 | 284 | 266 | 0 | 284 (every sentence) | 0 | 0 | 0 | 0 |
| Review 22 data (sets a, b, k) | 70 | 256 | 240 | 0 | 256 (every occurrence) | 0 | 0 | 0 | 0 |
| Review 23 data (sets a, b, k) | 60 | 202 | 196 | 0 | 202 (every occurrence) | 0 | 0 | 0 | 0 |
| Review 24 data (sets L, K) | 63 | 421 | 416 | 0 | 421 (every occurrence) | 0 | 0 | 0 | 0 |
| Review 25 data (sets M, K) | 50 | 407 | 131 | 0 | 407 (every occurrence) | 0 | 0 | 0 | 0 |
| Review 26 data | 20 | 146 | 144 | 0 | 146 (every occurrence) | 0 | 0 | 0 | 0 |

Review 25 counted every occurrence of its data (407): set M is a Downloads folder with zips three deep, linked folders, old line ends, UTF-16 and a 24,506-character draft (which repeats one sentence, hence few lines), beside a `.claude` folder; set K is 13 small businesses. Review 24 counted every occurrence of its data too (421, five more are copies of messages that are one occurrence each): set L is a Downloads folder (an export zip with its file two folders down and a zip inside it, a renamed snapshot, transcripts in UTF-8 with a mark, Windows-1252 and UTF-16, a PDF, a Word file and an image, `.DS_Store` and `__MACOSX`, and a session five folders down) beside a `.claude` folder (sessions, a resumed copy, tool outputs, subagent logs, `history.jsonl`), with times in several offsets and a 16,000-character pasted draft with names across the chunk joins; set K is 13 small businesses in 50 chats. Review 23 counted every occurrence of its data (202, 15 more are copies of messages that are one occurrence each) in three layouts: a folder with two export snapshots, sessions and transcripts in sub-folders beside a zip and a Claude Code folder; one writer's export with old notes in nested folders; and 13 businesses across an export, a transcript and a Claude Code session. Review 22 counted every occurrence of its data too (256, two of them copies of messages in a resumed Claude Code file, which are one occurrence each). Review 21 counted every sentence of its data, including 23 greeting and thanks sentences that an earlier version left out: all 284 are lines now, each exactly as written apart from redaction (one address in it is replaced by `[address]` and `[postcode]`, as intended). Rows with an estimated date are checked on the day and order (the `(estimated)` mark is the intended difference). The tests also fail if any of these stops being true: the same file comes out on every run and for any input order; ids do not change when other chats are added; a duplicate collapses to one line with its count and every date, at the place of its last dated time; dates are the UTC day of each message, also for a chat that runs for months and for messages with a time zone; a message with no time keeps its place in its chat and says its date is estimated; consecutive messages of yours keep their own dates; two transcript files with the same name, two Claude Code files with the same session id, a "Caveat:" message and the words after a slash command are all read; no line appears in another scope; no listed name (also with other accents, case, hyphens, spaces, full stops or line breaks) appears in `candidates.md` or in a built skill, also in a sentence of 10,000 characters or more; the emails, phone numbers, street lines, amounts, web addresses and capital-letter postcodes of the test sets are replaced, or leak in the numbers given above (that is a test of those forms, not a promise about others); plain numbers, dates, decimals, video sizes and file names are not redacted.

What the tests do **not** measure: whether an agent, reading these lists with `AGENTS.md`, ticks the right lines. The five measurements of this format (see "Which boxes to tick") are one run each, with one model, on invented lists; the last is of the current guide. These numbers are on invented data in English, written by me and by the reviewers.

## Limits

- **The claude.ai export format is not officially documented.** Anthropic's [export help article](https://support.claude.com/en/articles/9450526-how-can-i-export-my-claude-data) says how to export but gives no file schema. The parser follows the shape other open-source importers use (`conversations.json`: `uuid`, `name`, `created_at`, `chat_messages[]` with `sender` `human`/`assistant`, `text` and/or `content[]` text blocks), based on the export format as of 2026, and is deliberately tolerant. I could not test it against a real export, only against invented fixtures of that shape. If your export differs, `harvest` will tell you "no conversations.json found" or skip what it cannot read; please open an issue with the (redacted) field names.
- **Claude Code's session JSONL is not officially documented either.** Field names (`type`, `message.content`, `isMeta`, `isSidechain` and so on) come from community write-ups and were not checked against an official source. Not run against anybody's real `~/.claude/projects`. I did check the queue format below against Claude Code 2.1.358 itself: I ran it without a terminal (`-p`, streamed input) against a local stand-in for the API, typed messages in while it was working, and read the session files it wrote. All of them are listed, also one that was still waiting when I stopped the program, and none of its own lines gave a false warning. An interactive session in a terminal was not tried.
- **Messages typed while Claude Code is working** are kept in a queue. It writes each one again when it takes it up, as an attachment of type `queued_command` or as an ordinary message; both are read, and a message written both ways is listed once. Shell commands, task notifications and messages that other programs or agents put in the queue are left out, going by their `commandMode` and `origin` marks (or the tag they start with). A message that only the queue log holds, because the session ended first or an older version wrote nothing else, is listed as well, even if you had taken it back out of the queue. If its words also stand elsewhere in that session it is not counted a second time. A queued message followed directly by an ordinary message with the same words counts as one.
- **claude.ai artifacts are ignored.** Only plain text blocks are read. If Claude drafted an email inside an artifact, tonebank sees the surrounding chat text, not the draft, so the draft is not in the list (only what you wrote is). I have not confirmed how artifacts appear in a real export.
- **Redaction: only the names you list are guaranteed.** Everything else is a best-effort net of patterns (see "Exact words" above for what each covers and what it does not), and forms get past it (the measured rates are under "How well that holds"; rounds 24 and 25 traded leaks for not changing ordinary text, and a street line without `to` or `at` before it is the largest of them). **Read every line before you tick it, and read the built skill before you upload it anywhere:** every sentence you wrote is in `candidates.md`. `build --dry-run` prints the whole text it would write so that it can be read first. Chat titles are redacted whole and only then cut (to 60 characters when a chat has no name and the title is the start of your first message, 200 when it has one), and a cut never falls inside a placeholder. An unlisted middle name is recognised by how it is typed, so a capitalised word that happens to stand between a listed first and last name (`Wendeline Meets Quabbenhurst` in a headline) can be taken for one and go into `[name]`. Generated tests (`tests/test_redaction_generated.py`) run thousands of variants over six categories and count how many leave any part of the secret in the output; those are forms I thought of, so 0 is not a promise about forms I did not think of.
- **Bare web addresses: only a few endings are covered.** A web address with no `http://` and no `www.` is replaced only when it is written in lower case and ends in one of these endings: <!-- endings -->`.com` `.co.uk` `.org.uk` `.ac.uk` `.gov.uk`<!-- /endings -->, or in `.org` or `.net` after a word such as `visit` or `website`. A `.com` name with a code sign beside it (`settings.com_port`, `x.com()`) or that starts with a common code word (`self.com`, `config.com`) is left. Not covered (so left as written): any other ending, for example `.info`, `.email`, `.io`, `.app`, `.dev`, `.co`, `.shop`, `.ie`, `.de`, `.ai`, `.cc`, `.pt`, `.me`, `.studio` and `.london` (these are also the last word of a code name such as `logger.info`, `user.email`, `self.app` or `data.co`, and a pattern that took them changed ordinary text), and a name with a capital letter (`Example.com`). An address that starts `http://`, `https://`, `ftp://` or `www.` is covered whatever its ending.
- **Scope suggestions are a guess from capitalised names.** `tonebank scopes` looks for capitalised names that recur in several chats or in chat titles, and for organisation clues ("the X team", "X crew", "Sam at X", a last word such as Studio or Bakery). It skips common first names, well-known places, the first word of a closing line ("Bright days, ...") and words that are mostly written in lower case elsewhere (those lists are general, in `src/tonebank/wordlists.py`, not drawn from any test data), keeps the shortest form that covers a longer one ("Acme" for "Acme Kayak Tours"; a distinctive name followed by a generic descriptor ("Acme Signs", "Acme Kitchens") is always shortened to the name alone, whatever share of the chats the longer form covers, so a lower-case `acme` matches too), leaves out a keyword made only of ordinary words ("Supper Club") when a distinctive name stands beside it, and merges names that appear together in the same chats or messages (a product and its company, "Tallyfox by Acme Labs", "Acme's Tallyfox") into one scope with both names as keywords, reads accented names as one name ("Železný" and "Zelezny", "Brøndum" and "Brondum", including ø and ł; `Đ` and `đ` also match `dj`, so a surname written with them and its `dj` spelling are one name, and the usual alternative transliterations of German, Nordic and Slavic letters match), and never offers a rule fragment such as "Use British" or a word from its general English list as a business. It misses a business that is named in only a few chats, mostly in dictated or lower-case text (a roofing firm named in 6 chats was missed on my tenth set; a yoga studio that the user types in lower case and that only the drafts capitalise, at the start of a sign-off line, is found since review 11 because its lower-case form counts as the same name), and a business that is never named in a chat, and it can still offer a person with an unusual name, a product on its own, a place that is not on the list, or a capitalised word. `harvest` and `scopes` always list every name they found, with the number of chats each is in, and say that the list is a suggestion that can miss a business and can include a name that is not one: a business named in most of your chats is listed too (and `--write` writes it), and one business among thirty personal chats gets a scope. A capitalised chat title counts as evidence for a name when you typed the name in those chats too, and weekdays and months are never offered as businesses. Check the list with the person it is for (`AGENTS.md` tells the agent to) and read `tonebank.toml` before you rely on it.
- **Every business that is found gets a scope, with one exception that is reported.** `scopes` offers a scope for each business it finds: there is no cap on the number, and it does not matter how few of your chats name it or how many are personal chats (two businesses in 7 of 29 chats get two scopes; on the review-23 set 13 of 13 businesses get a scope, including six that are only named at the start of sentences and chat titles and one that is only in a Claude Code session). `scopes --write` writes what was listed. The one name it still drops is one whose chats sit mostly inside another business's chats (a client named in that business's mail); the message then says `X looks like a client of Y, not a separate business`. It still cannot find a business that is named in few chats or in none, and it can offer a name that is not a business.
- **Which files are read.** A folder is read at any depth, and a link to a folder is followed (a link that points back up the tree, or a second link to a folder that is read already, is named in a warning and not read twice). Read: `conversations*.json` (any suffix, any case: `conversations (1).json`, `conversations-june.json`), `.zip` files (also a zip inside a zip, three levels down, and a zip inside a folder), Claude Code sessions (`.jsonl`; a `.claude` folder reads its `projects` folder whenever it exists), and `.md`, `.txt` and `.markdown` transcripts (any case of the extension). Every other file is named in a warning, one per folder with a count and the first few names, and so is a folder that cannot be listed, a hidden folder (a name that starts with a dot, also inside a zip: it is not read unless you give it as a source), a file that cannot be read, and a zip member that is corrupt, password-protected or in an unsupported compression (the rest of the zip is still read). **Only hidden files and `__MACOSX` are skipped without a word.** A `history.jsonl` (the prompt history, not a session) and the logs of agents that Claude Code started (`subagents` folders, which an agent wrote) are named in a warning and not read. **Beside Claude Code sessions only session `.jsonl` files are read, on disk and inside a zip:** anything under a `tool-results` folder, anything in a folder named after a session beside its `.jsonl` (`<project>/<session>/` next to `<session>.jsonl`), and any other file below a `projects` folder that holds sessions (a `.jsonl` file counts as one when its first 50 lines show a session line; test data does not) (`projects/<project>/<session>.jsonl`, or `.claude/projects`), or below a project folder with sessions under the name Claude Code gives it (`-home-dev-site`), is Claude Code's own storage: it is named in a warning and never read as a transcript. A `conversations*.json` or a `.zip` that lies loose in such a `projects` folder is still read. A folder of yours that is merely called `projects` is an ordinary folder. A copy of the storage with none of those marks is read like any other folder. A named pipe, socket or device is named in a warning and not opened. `--claude-code-dir` reads only `.jsonl` files and does not name the other files in the folder. **Project instructions are not read:** an export's `projects.json` (with its `prompt_template`, the instructions you wrote for a project) is named in a warning and not listed, so rules you only wrote there are not in `candidates.md`. Text that is not UTF-8 is read as UTF-16 (when it has a byte-order mark, or every other byte is zero). In a file that is otherwise UTF-8, only the bytes that are not are read as Windows-1252, so accents and listed names in the rest are safe. A file with no sign of UTF-8 is read as Windows-1252 whole (then Latin-1). Which of the two it is, is a judgement: a Windows-1252 file that by chance holds a pair such as `Ä“` is read byte by byte, and that pair comes out wrong. A warning says so for all but UTF-8 and UTF-16 with a mark.
- **What is skipped.** `harvest` reads only what you typed. It skips the text of attachments on claude.ai messages (pasted or uploaded files; a warning counts the messages that carry them; I have not seen a real export, so how a long paste appears there is unverified) and, by the file's own marks and never by what the text says, Claude Code lines marked `isMeta`, sidechain (subagent) lines, compaction summaries, tool results, lines shown only in the transcript, and messages whose `origin` mark names another program or agent (task notifications, a coordinator, a plugin and the like); the wrapper blocks Claude Code puts around slash commands and shell output (the words you type after a slash command are kept); `<system-reminder>` blocks inside a message; and assistant turns. A message that starts "Caveat:" or "[Request interrupted" is kept like any other. In a plain transcript, a line that begins `User:`, `Human:`, `Assistant:` or `Claude:` starts a new turn, so a sentence of yours that begins with one of those words and a colon is read as a marker and not listed. Every transcript is identified by its full path, so two files with the same name are both read; a chat with the same id in two claude.ai exports is one chat, and a chat without ids in two files (same title, start time and first message) is one chat too.
- **Skills are validated, not run.** I validated generated skills against the specification rules and Claude Code's documented frontmatter; I could not load them into Claude Code or claude.ai from this Linux workspace. For claude.ai (web), I built the zip to the documented layout but did not upload it; `STYLE.md` is the paste-into-Project-instructions route.
- **`--polish` has only been tested against a mocked HTTP layer,** never the live API, and I have not confirmed that the default model ID `claude-sonnet-5-5` is available to your key; set `--model` or `polish_model` if not.
- **Platforms.** Developed and tested on Linux with Python 3.10 and 3.13. The code uses only portable standard-library calls, but I have not run it on macOS or Windows.
- **Scope keywords are published.** Your scope keywords are written into the skill description ("mentions of ..."), so do not put anything private there. A keyword that redaction would change (a name in `redact_names`, an email address) is left out of the description.
- **The list is long and mostly not rules.** Every sentence you wrote is in it, including what you asked for ("Write an email to the mill."), questions and comments on single drafts. Reading it, and ticking the rules, is work: that is what the coding agent is for. A long export gives a long list: `AGENTS.md` tells the agent to work per scope, in chunks, with `--since` and `--merge`, and to keep a note per point.
- **tonebank does not decide which sentence is a rule or which is current.** That is the design, and it is the weak point: the quality of the skill is the quality of the reading. The agent guide was measured five times, one run each on invented lists, the last time in its present version (see "Which boxes to tick"); that says little about other models or your own data. If you run `build` without ticking anything it refuses; tonebank never builds a skill you have not ticked.
- **Sentence splitting is simple.** Sentences are cut after `.`, `!` and `?` and at line breaks. A list number or `e.g.`, `i.e.`, `Mr.`, `Mrs.`, `Ms.`, `Dr.`, `vs.`, `approx.` and `St.` does not cut; other abbreviations, and a clause cut by a full stop, give two lines for one sentence. Nothing is lost by that, but the agent has to join them (it may reword the ticked line).
- **No conflict check.** An earlier version warned when two ticked rules of one topic disagreed. It is removed: lines are free text, so any such check would be a guess, and a wrong warning is worse than none. `build` writes every ticked line, in file order, and compares them only for sameness: a line whose text is the same as one already built (white space, a first capital letter and a closing full stop aside, so `keep it short` and `Keep it short.` are one) is built once, a line ticked both for general writing and for one kind is built once in the general section, and a note says how many. Run `tonebank build --dry-run` and read the skill.
- **`topic guess` is a hint.** It is read from topic words in the sentence, covers a minority of lines, and is sometimes wrong.
- **Long pasted text is listed too.** A pasted draft in your message is a sentence you wrote, so it is in the list, redacted like the rest. Nothing is dropped for being long.
- **Dates are UTC.** A message written late in the evening west of Greenwich shows the next day. A message with no time of its own (some transcripts) is sorted with the time of the message before it in its chat and shown with `(estimated)`; with none before it, it takes the chat's creation time, else the time of the message after it, also marked `(estimated)`; a chat with no date at all has no `date:` line.
- **Scope suggestions use word lists.** `tonebank scopes` and the scope assignment use word lists and a few heuristics; they are checked on invented data only. A business name that looks like a person's name is skipped, and no scope is left out because of how many chats it has (the one reported exception is under "Every business gets a scope").
- **Reading edges.** Text before the first `User:` / `Assistant:` marker of a transcript is not listed. A resumed Claude Code file that repeats earlier messages without ids counts them again (`said 2 times` with the same date). One sentence that runs across two text blocks of a claude.ai message is listed as two lines (the blocks are joined with a blank line). A claude.ai chat that appears in several files is read from every file, and the copies of its messages are merged by their own ids; a copy of a message without an id is merged only when its chat, time and text are the same.

## Contributing

```bash
git clone https://github.com/boscofoulsham/tonebank && cd tonebank
uv venv && uv pip install -e ".[dev]"
.venv/bin/pytest --cov=tonebank          # tests and coverage
.venv/bin/ruff check . && .venv/bin/ruff format --check .
python examples/make_example.py          # regenerate the invented example data
```

Tests cover the parsers, scope assignment, redaction, the guarantees of `harvest` above (nothing lost, exact words, order, dates, scopes, redaction, ids, duplicates, on the reviewers' data and on built chats), `candidates.md` round trips, `SKILL.md` validity, build idempotence and the real CLI end to end. One test fails if the "Real output" block above stops matching what `tonebank demo` prints. `AGENTS.md` and `src/tonebank/guide.md` must stay identical (a test checks).

## License

MIT. See [LICENSE](LICENSE).
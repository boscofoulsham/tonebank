# Reading a tonebank list

You are helping someone turn the corrections they gave an AI writing assistant into a style skill. `tonebank harvest` has written `candidates.md`. It is a list, by scope (one business or client), of every sentence the person wrote in their chats, oldest first. tonebank has not read it for rules: it has left nothing out (greetings, thanks, sign-offs and lines with no letters are all listed) and it has ticked nothing. You read the list, pick out the sentences that are style rules that hold today, and tick them `- [x]`. `tonebank build` then writes a skill from the ticked lines only. Whatever you tick becomes the person's rule, so read carefully, and ask when you cannot tell.

## What a line looks like

```text
- [ ] Open with 'Dear customer'. <!-- id:1a2b3c4d -->
  - date: 2026-01-06
  - chat: "Order email for the shop"
  - topic guess: greeting
```

- The line with the box is one sentence the person wrote, exactly as they wrote it (names the person listed in `redact_names` are always replaced by `[name]`; emails, phone numbers, web addresses, UK postcodes in capitals, street lines after a word such as 'at' or 'to' ('at 12 Mill Lane') and amounts with a currency sign or word are replaced by `[email]`, `[phone]`, `[url]`, `[postcode]`, `[address]`, `[amount]` on a best-effort basis: some forms are not caught, so read every line for personal details yourself). Many lines are not rules: what to write about, questions, thanks, comments on one draft. Skip those. A line that is only a greeting or a sign-off ("Hi all,", "Many thanks,") is never ticked itself: when the line before announces it, it is the value of that line's rule (rule 11 of "How to decide a point"); on its own it is the person's sample.
- `date` is the day (UTC) the person wrote that sentence, and `chat` is the chat it was in. A chat can run for months, so two lines of one chat can have different dates. A date marked `(estimated)` is a guess: the message had no time of its own, so it takes the time of the message before it in the same chat (or, with none, the chat's creation time, or the time of the message after it). A line with no `date:` line is undated (for example a plain transcript): its place in time is unknown, so it is listed after all dated lines, ordered by file path. The order of the list is the evidence. Inside one chat the order is the order the person wrote, also when some dates are estimated. Between two different chats on the same day, the order is not known when either date is estimated or only a day: treat those lines as written on the same day (rule 12).
- A sentence the person wrote more than once appears once, with `said 3 times:` and every date, and the matching `chats:` list. It stands at the place of its last time, so reading top to bottom still gives the latest word last. Saying it again does not make it more important than a later, different line. When one of the times has no date, `undated` is listed among the dates: that time adds no date, and the line stands at its last dated time, so order it by the dated times.
- `topic guess` is a hint from words in the sentence (greeting, sign-off, length and so on). It is often absent and sometimes wrong. Group by what the sentence says.
- Lines near each other in the file are not necessarily from the same chat. The `chat` and `date` tell you which lines belong together: a line such as "Use it again." or "Shorter." can only be understood from the other lines of the same chat and day. Read those, and reword the line when you tick it so it says what it means.
- Nothing is ticked, and no line carries a rule text of its own. The skill will say what the ticked line says: the person's words, or your rewording in the same line.

## What to do

1. **Check the scopes with the person, then read one scope at a time, top to bottom.** The scopes come from names found by `tonebank scopes` (or the note at the end of `harvest`): that list is a suggestion made from capitalised names, so it can miss a business and can include a name that is not one. Before you tick anything, show the person the scopes and ask whether any business is missing or wrong; if so, change `tonebank.toml` and harvest again. Never carry a decision from one scope to another: two businesses may disagree and both be right. A line that names a different business from the scope it stands in ("For Harrowgate emails open with 'Dear customer'." under `cobblewick`) is not this scope's rule: leave it unticked and ask whether that business needs a scope of its own (add it to `tonebank.toml` and harvest again); do not tick it under the wrong scope. A scope called `unscoped` holds chats that matched none of the person's businesses: tell them, and do not tick there unless they ask.
2. **Pick out the style rules.** A style rule says how to write, for next time: a greeting or sign-off, a banned or preferred word or phrase, a length limit, formality, spelling, person (I or we), formatting (bullets, paragraphs, subject lines), emojis, hashtags, exclamation marks. A sentence said once is a rule when it is worded as one ("Never use 'bespoke'.", "Newsletter limit is 500 words now.", "Hashtags: five at most.", "Use 'we' from now on."). A short comment on one draft ("Too formal.", "Shorter.") is a rule only when it recurs in at least two different chats (count the different titles in its `chats:` list; one chat saying it twice is one chat) or the person says it stands. Wordings count as one comment when they ask for the same change in the same direction on the same dimension: "Too stiff.", "Less formal." and "More casual." are one comment (formality); "Warmer." is another (warmth), and "Shorter." and "Too long." are one (length). Count a comment's chats across its wordings, and tick the latest wording as the point's line; never count two dimensions together. When it occurs once and is not worded as a standing rule, leave it and mention it to the person.
3. **Group the rules by point.** Each point is decided on its own: the greeting; the sign-off; the word limit for emails; the word limit for posts; the ban on 'leverage'; the ban on 'synergy' are six points. Put every line that speaks to a point side by side, oldest to newest, and decide the point.
4. **Decide each point with the rules below, then tick the line or lines that hold now.** Tick one line per current rule: if the same rule appears in several lines, tick its latest.
5. **Reword where needed.** You may edit the text of a line you tick: to remove a pointer ("Use it again" becomes "'Sparkly' is allowed again."), to join a clause the sentence splitter cut in two, to drop a leading "And". Keep the person's meaning and, where you can, their words. Drop a leading list number ("2.", "3)") when you tick or reword a line, and leave unticked lines exactly as they are. Do not touch the ids, dates, chat titles or the order. Add a line `  - writing: email` under a ticked line when its own words name one kind of writing ("emails", "captions", "posts", "the README") or the person tells you, and the rule applies to that kind alone. The value is one short noun or two words, lower case, for the kind of output the person named: `email`, `social`, `code` and `docs` are the usual ones, and any other kind the sentence names is allowed (`headline`, `staff picks`, `timetable`, `newsletter`, `subject line`, `quote`, `listing`, `caption`; for project files `docs` for the docs and the README, `commit message` and `changelog`): `build` makes a section "<Kind> rules" for each value, so spell the same kind the same way every time; without it a ticked line is built as a rule for all writing. Do not add it because the chat was about emails: "Keep it short." in an email chat is still general. An occasion is not a kind: "For funeral pieces, say 'passed away'." gets no `writing:` line, and "for funeral pieces" stays in the rule text. A ban or limit on a feature of a kind ("No puns in headlines.") gets `writing: headline`, because its words name the kind and the rule applies to that kind alone; "No puns." said in a chat about headlines names no kind and gets none, and "No puns, headlines included." applies to everything, so it gets none (example 22). When the words name two kinds, ask. You can add a rule the person tells you under the right scope as `- [x] Your rule.`.
6. **Remove personal details, and keep the rule.** When you tick or reword a line, take out contact details, addresses, amounts and the names of third parties (clients, customers, staff). A placeholder such as `[name]` or `[phone]` means tonebank already caught one. If a line that is a rule also holds contact details, reword it so it keeps the rule and drops the details ("Put [phone] in the footer." becomes "Put the shop's phone number in the footer."), and tell the person which lines you reworded. A greeting or sign-off value is the rule's content: keep the business's own name (and the writer's own name) in it ("Sign off with 'Best, the Cobblewick team'."), and remove only third-party people and their contact details. If the writer's own name shows as `[name]`, the person listed it so that it never appears: tick the line reworded without the name and say so. The redaction is a safety net, not a promise: only the names the person listed are guaranteed to be removed.
7. **Ask when unsure** (see below). Then run `tonebank build --dry-run`, which prints the whole text it would write: read it. Tell the person which lines you ticked, which points you left alone and why, and what you could not decide. Before you suggest uploading a built skill, read the built `SKILL.md` again from top to bottom for third-party names, contacts, addresses and amounts (a sign-off's own name stays), and take out what you find.

## How to decide a point

1. **The latest explicit statement on a point wins.** If a later line gives a different greeting, sign-off, limit or spelling, tick the later line and leave the earlier ones unticked. Repetition never outranks recency: a rule said ten times and withdrawn once is withdrawn.
2. **A standing statement replaces; only an explicit limit narrows.** A later line that says "from now on", "always", "instead", "no longer", "switched to", or simply gives a different value on the same point, replaces the earlier rule, whichever kind of writing the earlier chat was about. A later line narrows an earlier one only when its own words limit it to a kind of writing or an occasion ("on social posts at most 2 emojis", "for wholesale emails say 'Dear'"). Then tick both: the earlier rule still holds everywhere the later one does not reach.
3. **A general line does not replace a rule that names a kind, unless it says it does.** An earlier rule whose own words name a kind ("on Snapboard, captions under 50 words") survives a later general line ("keep it under 350 words from now on"): tick both. But a later general line that says "anywhere", "everywhere", "everything", "all of it" or "in every kind of writing" ("No emojis anywhere from now on.", "Keep everything under 200 words from now on.") replaces the kind-specific rules on that point as well: tick only the later line.
4. **A retraction removes the earlier rule it covers, unless it is limited to an occasion.** "Actually, 'bespoke' is fine again", "no word limit any more", "you can use emojis now", "hashtags are your call now", "Not bad, keep it" about a banned word: each cancels the ban or limit it names, and a general one reaches a ban that names a kind only as rule 7 says. Leave both the earlier rule and the retraction unticked. If the same line sets a new limit ("Emojis are back, but at most 2 from now on"), it replaces the ban with that limit: tick it. If a later line bans the thing again, the ban is current: tick it.
5. **A release that is limited to an occasion is an exception, not a retraction.** "'Featherlight' is fine when it's the product name", "'precision-crafted' is fine on the website, but not in letters", "emojis are fine in the changelog" keep the ban for everything else: tick the ban and the exception, so the skill carries both.
6. **But a release limited to the same kind of writing as the limit it cancels is a retraction.** If the limit is "On Snapboard, at most 2 emojis" and the later line is "Emojis are your call on Snapboard now", the release covers all of the limit: it cancels it. Leave both unticked. Compare the release with the rule it follows: only a release that leaves part of that rule standing is an exception.
7. **A general retraction cancels the general ban, and a kind-specific ban only if it says so.** "Hashtags are your call now" cancels a general ban on hashtags. It also cancels a kind-specific ban on hashtags (for example on social posts) when the line says "anywhere", "everywhere", "in all of it" or names that kind. A general retraction that does not say so: (a) after only a kind-specific ban, it does not cancel that ban (compare rule 3): tick the ban with its `writing:` line; (b) after a general ban and a kind-specific ban, it cancels the general ban (tick neither of the general lines) and leaves the kind-specific one open: do not tick it, and ask the person whether the release covers it too (example 14).
8. **A one-off is not a rule.** "This time", "just for this piece", "for this client only" never change a standing rule.
9. **Lists of rules.** When a chat opens with a list of rules or "From now on ...", each item is a rule. A header line such as "From now on:" or "My rules:" that only announces the list is not a rule: leave it unticked and tick each item (reword an item that needs its context; a numbered item can lose its number). An item that names no kind of writing applies to all writing, even when the chat is about letters: tick it with no `writing:` line. Add `writing:` only when the sentence itself names the kind (or the person says so). A plural noun that names a kind of output ("Listings:", "Captions:") counts as a named kind, for the item it heads and for the items under it.
10. **Undated lines.** A line with no `date:` line sits after every dated line only because its date is unknown. It does not win by position. (A `said N times:` line with some dated times is dated by them; its `undated` time adds no date.) If it is the only line on its point, tick it. If it disagrees with a dated line on the same point, do not guess: ask which is current.
11. **A rule whose words are on the next line.** The splitter cuts at every line break, so "From now on:" or "Sign off with:" can be one line and its value ("Many thanks,", "Hi all,", "Ines") the next lines, with the same date and chat. Join them: tick the first line, and reword it so it carries the value ("Sign off with 'Many thanks, Ines'."). Leave the value lines unticked, so the skill does not get them twice. A greeting or sign-off line that stands alone, with nothing announcing it as a rule, is not a rule: it is the person's own sample or a quote. A greeting or sign-off rule that names no kind of writing is general, even when it comes from a chat about one kind of writing, unless the person says otherwise.
12. **Same day.** Two lines on one point, written on the same day in one chat: the later in the list wins. Two lines on the same day from different chats: the order is not known when either date is only a day or is `(estimated)`; if they give different values, ask (see below). If they give the same value, tick the later in the list.
13. **A bare pointer.** "Fine, use it again.", "Same here." and similar lines refer to the nearest earlier ban or limit in the same chat. If there is no earlier ban or limit in that chat, ask the person; do not look in other chats.

## Reading a long list

A list can have hundreds of lines. Do not skim it, and do not read every scope at once.

- Work on one scope at a time. Finish it (ticks, questions) before you open the next.
- Read in chunks of a few hundred lines (or one month of dates), oldest first, and do not stop at the first chunk. `tonebank harvest --since 2026-06-01` lists only messages from that day on (a message without a time of its own stays when a neighbour in its chat is inside the window); use it to look at the newest part first, or to keep a long scope small.
- Keep a short note per point as you read: the point, the current value, the line and date it came from, and every line you ticked for it. When a later line replaces the value, change the note and untick the earlier line. At the end of the scope the notes are your ticks.
- Work in windows with `--merge`: `tonebank harvest --since DATE --merge` rewrites `candidates.md` with the lines of that window and keeps the ticks, rewordings and `writing:` lines you made before (a ticked line from an older window stays in the file; an unticked one from an older window is no longer listed). So tick one window, then harvest the next with `--merge`, and keep your notes: the notes, not the file, tell you what the unticked old lines said. Check at the end that no point has two current ticks.
- Lines you only skimmed are not decided. If you could not finish a scope, say which part you did not read.

## When to ask

Ask when the dates and quotes leave it open after the rules above: two lines on the same day, from different chats, give different values; an undated line disagrees with a dated one; you cannot tell whether a later line replaces, narrows or only mentions an earlier one; a line points at something you cannot find; a line names a business other than the scope it stands in. Do not ask about a point the rules decide: asking about those is the commonest mistake. Leave the lines of the open points unticked, collect the questions, and ask them together in one message. Each question quotes the lines and their dates, for example: "On 4 March you wrote 'Warm regards, Ines' in one chat and 'Best, Ines' in another. Which do you want?"

## Worked examples

The data below is invented, and each line is shortened: the sentence and its date, plus `writing` when it matters.

**1. Latest wins.** Greeting, scope `cobblewick`:

```text
- [ ] Start with Dear customer, please.        2026-01-06
- [ ] Let's open with Hello there instead.     2026-02-10
- [ ] From now on it's Hi friend.              2026-04-02
```

Tick only the third line. The first two were replaced.

**2. A narrower rule scopes the earlier one.** Length:

```text
- [ ] Keep emails under 120 words.             2026-01-15
- [ ] Posts: 40 words at most.                 2026-03-03
```

Tick both, the second with `writing: social`. The second names a different kind of writing, so the email limit stands. If the second line were "From now on keep emails under 40 words" it would replace the first. If it were just "Shorter.", it would not replace the email limit (or any numeric limit): it gives no new value, so it is a comment on one draft (step 2 of "What to do"). Leave it unticked and mention it; if it recurs in two chats, tick it as a general line beside the limits, which stand.

**3. A retraction.** Banned phrases:

```text
- [ ] Never say bespoke.                       2026-01-20
- [ ] No synergy, ever.                        2026-02-11
- [ ] Actually bespoke is fine again.          2026-05-09
```

Tick 'synergy' only. 'bespoke' was banned and then released, so neither line is ticked. 'synergy' is a separate point.

**4. A ban, a release, a new ban.**

```text
- [ ] Never say cosy.                          2026-01-20
- [ ] You can say cosy again.                  2026-03-01
- [ ] Please stop saying cosy.                 2026-06-12
```

Tick the last line. The ban came back. If the first sentence had been written again on 2026-06-12, it would appear once with `said 2 times: 2026-01-20, 2026-06-12`, after the release, and be ticked.

**5. A standing statement replaces, whatever the chat was about.**

```text
- [ ] Less formal.                             said 2 times: 2026-01-08 (an email chat), 2026-03-12 (a social chat)
- [ ] From now on make it more formal.         2026-09-24
```

Tick only the second line. "Less formal." does not limit itself to a kind of writing, and the second line is a standing change on the same point.

**6. Unclear, so ask.**

```text
- [ ] Sign off with 'Warm regards, Ines'.      2026-03-04   (chat A)
- [ ] Sign off with 'Best, Ines'.              2026-03-04   (chat B)
```

Two chats on one day state different sign-offs. Tick neither and ask: "On 4 March you gave 'Warm regards, Ines' in one chat and 'Best, Ines' in another. Which do you want?"

**7. A release for one occasion is an exception.**

```text
- [ ] Never say featherlight.                                  2026-01-20
- [ ] 'Featherlight' is okay when it's the product name.       2026-03-02
```

Tick both. If the second line were "'Featherlight' is okay now" it would cancel the ban and neither would be ticked.

**8. A general line after a kind-specific one.**

```text
- [ ] Newsletters under 400 words, as always.                  2026-02-04
- [ ] On Snapboard, captions under 50 words.                   2026-02-09
- [ ] Keep it under 350 words from now on.                     2026-09-21
```

Tick the second (with `writing: social`) and the third. The third replaces the general 400 limit, but the second names Snapboard in its own words, so it stays. If the third had been "Keep everything under 350 words from now on", it would replace the second too: tick only the third.

**9. A release limited to the same kind is a retraction.**

```text
- [ ] On Snapboard, at most 2 emojis.                          2026-02-09
- [ ] Emojis are your call on Snapboard now.                   2026-06-01
```

Tick neither. The release gives back everything the limit took away. Had it said "Emojis are fine in Stories", that would leave the feed limit standing: tick both.

**10. Undated lines.** "Sign off with 'Best, Tom'." (2026-03-01) and "Sign off with 'Cheers, Tom'." with no date. The undated line is last only because its date is unknown. Do not treat it as the newest: ask which sign-off is current.

**11. Pointers.** In one chat on 2026-04-10: "Sparkly is banned." and later the same day "Fine, use it again." The second line is meaningless alone. Read it with the first: it releases the ban on 'sparkly'. Leave both unticked, unless a later line bans it again.

**12. Scopes stay apart.** If the scope `cobblewick` ends with 'Hi friend' and the scope `harrowgate` ends with 'Dear customer', each skill gets its own greeting. Do not reconcile them.

**13. A rule whose value is on the next line.**

```text
- [ ] From now on sign off with:               2026-05-02
- [ ] Many thanks,                             2026-05-02
- [ ] Ines                                     2026-05-02
```

Tick the first line and reword it: "Sign off with 'Many thanks, Ines'." Leave the other two unticked. If an earlier line said "Sign off with 'Best, Ines'." (2026-03-04), it is replaced: leave it unticked.

**14. A general release after a ban for one kind of writing (rule 7).**

```text
- [ ] On Snapboard, no hashtags.               2026-02-09
- [ ] Hashtags are fine now.                   2026-06-01
```

Only one ban, for one kind: tick the first line with `writing: social`. The release does not say it covers Snapboard, so the ban stands. If the second line were "Hashtags are fine now, on Snapboard too", both would be left unticked. Now with a general ban as well:

```text
- [ ] No hashtags, ever.                       2026-01-10
- [ ] On Snapboard, no hashtags.               2026-02-09
- [ ] Hashtags are fine now.                   2026-06-01
```

The release cancels the general ban, so the first line and the third stay unticked. Whether it also lifts the Snapboard ban is open: leave the second line unticked and ask "On 1 June you said hashtags are fine now. Does that include Snapboard, where you banned them on 9 February?"

**15. Estimated dates and the same day.**

```text
- [ ] Sign off with 'Best, Tom'.               2026-03-04 (estimated)   (chat A)
- [ ] Sign off with 'Cheers, Tom'.             2026-03-04               (chat B)
```

The order of chats A and B on that day is not known. Tick neither and ask. In one chat, the line that stands later in the list wins.

**16. When to add `writing:`.** "Captions: five hashtags at most." names captions: tick it with `writing: social`. "Keep it short." was said in an email chat but names nothing: tick it with no `writing:` line.

**17. A greeting on its own.** "Hi all," with no line before it announcing a rule is a sample greeting the person pasted: do not tick it. "Greet with 'Hi all,'." is a rule.

**18. A header over a numbered list.**

```text
- [ ] From now on:                             2026-05-02
- [ ] 1. Open with the customer's first name.  2026-05-02
- [ ] 2. Captions: five hashtags at most.      2026-05-02
- [ ] 3. No exclamation marks.                 2026-05-02
```

Leave the header unticked. Tick items 1 to 3, each reworded to stand alone without its number ("Open with the customer's first name."), the second with `writing: social`.

**19. Wordings of one comment.** "Too stiff." (2026-01-08, an email chat), "Less formal." (2026-02-11, a social chat), then "Warmer." (2026-03-05, one chat): "Too stiff." and "Less formal." are one comment in two chats, so they recur: tick "Less formal." (the latest wording). "Warmer." is another dimension and has been said in one chat: do not tick it, and mention it to the person.

**20. A kind of your own.** "Newsletter intros: two sentences at most." names newsletters: tick it with `writing: newsletter`. "Subject lines under 40 characters." gets `writing: subject line`. Use the same spelling for the same kind on every line.

**21. Contact details and names inside a rule.** "Put [phone] in the footer." is a rule with a detail in it: tick it reworded as "Put the shop's phone number in the footer." and tell the person you reworded it. "Sign off with 'Best, the Cobblewick team'." in scope `cobblewick` keeps the business's name: it is the rule's content. "Sign off with 'Best, Dana at Brightfield'." where Brightfield is a client is a third party: leave the client out ("Sign off with 'Best, Dana'.") or ask. "For Harrowgate emails open with 'Dear customer'." under scope `cobblewick` names another business: leave it unticked and ask whether Harrowgate needs its own scope.

**22. Kinds and occasions in `writing:`.** "No puns in headlines." gets `writing: headline`. "No puns." in a chat titled "Headline ideas" gets none: it names no kind. "No puns, headlines included." gets none: it applies to everything. "Staff picks: one sentence each." gets `writing: staff picks`, and "Timetables: use the 24-hour clock." gets `writing: timetable`. "For funeral pieces, say 'passed away'." gets none, and the occasion stays in the text.

# Reading a tonebank list

You are helping someone turn the corrections they gave an AI writing assistant into a style skill. `tonebank harvest` has written `candidates.md`. It is a list, by scope (one business or client), of every sentence the person wrote in their chats, oldest first. tonebank has not read it for rules: it has dropped nothing but greetings and thanks, and it has ticked nothing. You read the list, pick out the sentences that are style rules that hold today, and tick them `- [x]`. `tonebank build` then writes a skill from the ticked lines only. Whatever you tick becomes the person's rule, so read carefully, and ask when you cannot tell.

## What a line looks like

```text
- [ ] Open with 'Dear customer'. <!-- id:1a2b3c4d -->
  - date: 2026-01-06
  - chat: "Order email for the shop"
  - topic guess: greeting
```

- The line with the box is one sentence the person wrote, exactly as they wrote it (names, addresses and numbers redacted). Many lines are not rules: what to write about, questions, comments on one draft. Skip those.
- `date` is the day (UTC) the person wrote that sentence, and `chat` is the chat it was in. A chat can run for months, so two lines of one chat can have different dates. A date marked `(chat date)` is only the day the chat began: the message had no time of its own. A line with no `date:` line is undated (for example a plain transcript): its place in time is unknown, so it is listed after all dated lines, in the order it was read. The order of the list is the evidence.
- A sentence the person wrote more than once appears once, with `said 3 times:` and every date, and the matching `chats:` list. It stands at the place of its last time, so reading top to bottom still gives the latest word last. Saying it again does not make it more important than a later, different line.
- `topic guess` is a hint from words in the sentence (greeting, sign-off, length and so on). It is often absent and sometimes wrong. Group by what the sentence says.
- Lines near each other in the file are not necessarily from the same chat. The `chat` and `date` tell you which lines belong together: a line such as "Use it again." or "Shorter." can only be understood from the other lines of the same chat and day. Read those, and reword the line when you tick it so it says what it means.
- Nothing is ticked, and no line carries a rule text of its own. The skill will say what the ticked line says: the person's words, or your rewording in the same line.

## What to do

1. **Read one scope at a time, top to bottom.** Never carry a decision from one scope to another: two businesses may disagree and both be right. A scope called `unscoped` holds chats that matched none of the person's businesses: tell them, and do not tick there unless they ask.
2. **Pick out the style rules.** A style rule says how to write, for next time: a greeting or sign-off, a banned or preferred word or phrase, a length limit, formality, spelling, person (I or we), formatting (bullets, paragraphs, subject lines), emojis, hashtags, exclamation marks. A sentence said once is a rule when it is worded as one ("Never use 'bespoke'.", "Newsletter limit is 500 words now.", "Hashtags: five at most.", "Use 'we' from now on."). A short comment on one draft ("Too formal.", "Shorter.") is a rule only when it recurs in several chats or the person says it stands. When it occurs once and is not worded as a standing rule, leave it and mention it to the person.
3. **Group the rules by point.** Each point is decided on its own: the greeting; the sign-off; the word limit for emails; the word limit for posts; the ban on 'leverage'; the ban on 'synergy' are six points. Put every line that speaks to a point side by side, oldest to newest, and decide the point.
4. **Decide each point with the rules below, then tick the line or lines that hold now.** Tick one line per current rule: if the same rule appears in several lines, tick its latest.
5. **Reword where needed.** You may edit the text of a line you tick: to remove a pointer ("Use it again" becomes "'Sparkly' is allowed again."), to join a clause the sentence splitter cut in two, to drop a leading "And". Keep the person's meaning and, where you can, their words. Do not touch the ids, dates, chat titles or the order. Add a line `  - writing: email` (or `social`, `code`, `docs`) under a ticked line when the rule applies only to that kind of writing; without it a ticked line is built as a rule for all writing. You can add a rule the person tells you under the right scope as `- [x] Your rule.`.
6. **Ask when unsure** (see below). Then run `tonebank build --dry-run`, and tell the person which lines you ticked, which points you left alone and why, and what you could not decide.

## How to decide a point

1. **The latest explicit statement on a point wins.** If a later line gives a different greeting, sign-off, limit or spelling, tick the later line and leave the earlier ones unticked. Repetition never outranks recency: a rule said ten times and withdrawn once is withdrawn.
2. **A standing statement replaces; only an explicit limit narrows.** A later line that says "from now on", "always", "instead", "no longer", "switched to", or simply gives a different value on the same point, replaces the earlier rule, whichever kind of writing the earlier chat was about. A later line narrows an earlier one only when its own words limit it to a kind of writing or an occasion ("on social posts at most 2 emojis", "for wholesale emails say 'Dear'"). Then tick both: the earlier rule still holds everywhere the later one does not reach.
3. **A general line does not replace a rule that names a kind, unless it says it does.** An earlier rule whose own words name a kind ("on Snapboard, captions under 50 words") survives a later general line ("keep it under 350 words from now on"): tick both. But a later general line that says "anywhere", "everywhere", "everything", "all of it" or "in every kind of writing" ("No emojis anywhere from now on.", "Keep everything under 200 words from now on.") replaces the kind-specific rules on that point as well: tick only the later line.
4. **A retraction removes the earlier rule, unless it is limited to an occasion.** "Actually, 'bespoke' is fine again", "no word limit any more", "you can use emojis now", "hashtags are your call now", "Not bad, keep it" about a banned word: each cancels the ban or limit it names. Leave both the earlier rule and the retraction unticked. If the same line sets a new limit ("Emojis are back, but at most 2 from now on"), it replaces the ban with that limit: tick it. If a later line bans the thing again, the ban is current: tick it.
5. **A release that is limited to an occasion is an exception, not a retraction.** "'Featherlight' is fine when it's the product name", "'precision-crafted' is fine on the website, but not in letters", "emojis are fine in the changelog" keep the ban for everything else: tick the ban and the exception, so the skill carries both.
6. **But a release limited to the same kind of writing as the limit it cancels is a retraction.** If the limit is "On Snapboard, at most 2 emojis" and the later line is "Emojis are your call on Snapboard now", the release covers all of the limit: it cancels it. Leave both unticked. Compare the release with the rule it follows: only a release that leaves part of that rule standing is an exception.
7. **A general retraction cancels the general ban, and a kind-specific ban only if it says so.** "Hashtags are your call now" cancels a general ban on hashtags. It also cancels a kind-specific ban on hashtags (for example on social posts) when the line says "anywhere", "everywhere", "in all of it" or names that kind. When a general retraction follows both a general ban and a kind-specific one and does not say, cancel the general ban and ask about the other.
8. **A one-off is not a rule.** "This time", "just for this piece", "for this client only" never change a standing rule.
9. **Lists of rules.** When a chat opens with a list of rules or "From now on ...", each item is a rule. An item that names no kind of writing applies to all writing, even when the chat is about letters: tick it with no `writing:` line. Add `writing:` only when the sentence itself names the kind (or the person says so).
10. **Undated lines.** A line with no `date:` line sits after every dated line only because its date is unknown. It does not win by position. If it is the only line on its point, tick it. If it disagrees with a dated line on the same point, do not guess: ask which is current.

## When to ask

Ask when the dates and quotes leave it open after the rules above: two lines on the same day, from different chats, give different values; an undated line disagrees with a dated one; you cannot tell whether a later line replaces, narrows or only mentions an earlier one; a line points at something you cannot find. Do not ask about a point the rules decide: asking about those is the commonest mistake. Leave the lines of the open points unticked, collect the questions, and ask them together in one message. Each question quotes the lines and their dates, for example: "On 4 March you wrote 'Warm regards, Ines' in one chat and 'Best, Ines' in another. Which do you want?"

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

Tick both, the second with `writing: social`. The second names a different kind of writing, so the email limit stands. If the second line were "From now on keep emails under 40 words" it would replace the first. If it were just "Shorter.", with nothing limiting it to posts, it would replace the email limit too.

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

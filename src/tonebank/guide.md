# Reading a tonebank topic history

You are helping someone turn the corrections they gave an AI writing assistant into a style skill. `tonebank harvest` has written `candidates.md`. It lists, for each scope (one business or client) and each topic (greeting, sign-off, length, formality, a banned phrase, formatting and so on), every rule-like statement the person made, oldest first. tonebank has not decided which statement is current. Your job is to read each topic from top to bottom and tick `- [x]` the statements that are in force today. `tonebank build` then writes a skill from the ticked statements only.

## What a statement looks like

```text
### Topic: greeting

- [ ] Open with 'Dear customer'. <!-- id:1a2b3c4d -->
  - date: 2026-01-06
  - chat: "Order email for the shop"
  - quote: "Start with Dear customer, please."
  - seen: 1 chat states this rule
  - writing: email
```

- The line with the box is the rule as tonebank read it. The `quote` line is the person's own words, exact. When the two seem to differ, trust the quote.
- `date` is the day (UTC) the person wrote that message, and `chat` is the chat it was in. A chat can run for months, so two lines of one chat can have different dates. A date marked `(chat date)` is only the day the chat began: the message had no time of its own. A line with no `date:` line is undated (for example a plain transcript): its place in time is unknown, so it is listed after the dated lines in the order it was read. The list is in time order; the order is the evidence.
- `seen` counts the chats that state the same rule. It is not a vote: a rule said ten times and then withdrawn once is withdrawn.
- `writing` is the kind of writing the statement applies to (email, social post, or `general` for all of it).
- A `kind:` line appears when the rule line is not an ordinary rule. It describes the wording only, so always read the `quote`:
  - `kind: ban` starts with a prohibition or refuses something ("Never use 'x' again, I was wrong to relax.", "Hashtags aren't allowed any more."). It is a statement like any other: if it is the latest word on its point, tick it.
  - `kind: release` gives something back ("use it if it fits", "hashtags are your call now", "You may use 'x' again", "No word limit."). It is a retraction: it cancels the ban or limit it names. Do not tick it, unless its own words limit it to an occasion (see rule 4).
  - `kind: mention` is a sentence tonebank could not read as a rule. It may only say that something still holds ("that's still fine"), or it may state a rule in words tonebank did not parse ("Hashtags: five at most."; then the rule line is the sentence itself). If it reaffirms a rule, leave that rule's latest line ticked and do not tick the mention; if it states a rule that is the latest word on its point, tick it.
  A retraction can also appear without any `kind:` line, because its text reads as a rule (for example "No word limit."). Read every line's quote, not only the labels.
- The box may already be ticked. tonebank ticks a topic only when its whole history is one rule said in two or more chats. Check it anyway, and untick it if a later line in the topic changes it.

## How to choose what to tick

Work one scope and one topic at a time. Never carry a decision from one scope to another: two businesses may disagree and both be right.

1. **List the separate points.** A topic can hold several independent rules (banned phrases 'leverage' and 'synergy' are two points; a greeting and the sign-off are two topics). Decide each point on its own.
2. **The latest explicit statement on a point wins.** If a later line gives a different greeting, sign-off, limit or spelling, tick the later line and leave the earlier ones unticked. Repetition never outranks recency.
3. **A standing statement replaces; only an explicit limit narrows.** A later line that says "from now on", "always", "instead", "no longer", "switched to", or simply gives a different value on the same point, replaces the earlier rule, even when the earlier rule came from a different kind of writing. The `writing` line is a guess from the chat, so it is not enough on its own: look at the quote. A later line narrows the earlier one only when its own words limit it to a kind of writing or an occasion ("on social posts at most 2 emojis", "for wholesale emails say 'Dear'"). Then tick both: the earlier rule still holds everywhere the later one does not reach. The reverse also holds: an earlier rule whose own words name a kind of writing ("on Snapboard, captions under 50 words") is not replaced by a later general standing line ("keep it under 350 words from now on"). The general line replaces only the earlier general rule; tick the later general line and the earlier kind-specific one.
4. **A retraction removes the earlier rule, unless it is limited to an occasion.** "Actually, 'bespoke' is fine again", "no word limit any more", "you can use emojis now", "hashtags are your call now" cancel the ban or limit they name, whatever label the line has. Leave both the earlier rule and the retraction unticked. If the same line sets a new limit ("Emojis are back, but at most 2 from now on"), it replaces the ban with that limit: tick it. If a later line then bans the thing again, the ban is current: tick it. A release whose own words limit it to an occasion or a kind of writing ("'Featherlight' is fine when it's the product name", "'precision-crafted' is fine on the website, but not in letters", "emojis are fine in the changelog", "contractions are fine in short replies") is an exception, not a retraction: tick the ban and the exception. The ban still holds everywhere else, and `build` writes the exception's own words into the skill.
5. **A one-off is not a rule.** "This time", "just for this piece", "for this client only" never change a standing rule.
6. **Tick one line per current rule.** If the same rule is stated in several chats, tick its latest line. Ticking an earlier repeat as well is harmless, because `build` joins identical rules; ticking a line that states a different rule is not.
7. **When it is unclear, ask.** If you cannot tell from the dates and the quotes whether a later line replaces, narrows or merely mentions an earlier one, or two lines on the same day disagree, or an undated line is the only thing that could change a dated rule, do not guess. Leave the lines unticked and ask the person one short question that quotes both lines, with their dates.
8. Do not edit the quotes, dates, ids or the order. You may edit the rule text of a line you tick if it is clearly a mis-reading, and you may add a rule the person tells you under the right `### Topic:` heading as `- [x] Your rule.`.

After ticking, run `tonebank build --dry-run`. If it warns that ticked rules of one topic disagree, read that topic again: either you ticked a replaced rule, or the person really has two rules that apply to different writing (then the `writing` lines tell you which). Tell the person which statements you ticked, and which topics you left for them to decide.

## Worked examples

The data below is invented, and each statement is shortened to one line: rule, date, quote, and the `writing` or `kind` when it matters.

**1. Latest wins.** Greeting history for the scope `cobblewick`:

```text
- [ ] Open with 'Dear customer'.      2026-01-06  "Start with Dear customer, please."
- [ ] Open with 'Hello there'.        2026-02-10  "Let's open with Hello there instead."
- [ ] Open with 'Hi friend'.          2026-04-02  "From now on it's Hi friend."
```

Tick only the third line. The first two were replaced.

**2. A narrower rule scopes the earlier one.** Length history:

```text
- [ ] Keep it under 120 words.                    2026-01-15  "Keep emails under 120 words."   writing: email
- [ ] Keep it under 40 words.                     2026-03-03  "Posts: 40 words at most."       writing: social post
```

Tick both. The second one names a different kind of writing, so the email limit stands.

If the second line were "From now on keep emails under 40 words", it would replace the first and only it would be ticked. If it were just "Shorter." with `writing: social post`, the quote does not limit it to posts, so it replaces the email limit too.

**3. A retraction.** Banned phrases:

```text
- [ ] Never use 'bespoke'.                        2026-01-20  "Never say bespoke."
- [ ] Never use 'synergy'.                        2026-02-11  "No synergy, ever."
- [ ] Bespoke is fine again.                      2026-05-09  "Actually bespoke is fine again."   kind: release
```

Tick 'synergy' only. 'bespoke' was banned and then released, so neither line is ticked. 'synergy' is a separate point and stays.

**4. A ban, a release, a new ban.**

```text
- [ ] Never use 'cosy'.                           2026-01-20
- [ ] Cosy is fine again.                         2026-03-01  "You can say cosy again."   kind: release
- [ ] Never use 'cosy'.                           2026-06-12  "Please stop saying cosy."
```

Tick the last line. The ban came back.

**5. A standing statement replaces, whatever the earlier `writing`.**

```text
- [ ] Make it less formal.   2026-01-08  "Less formal."                   writing: email
- [ ] Make it less formal.   2026-03-12  "Less formal."                   writing: social post
- [ ] Make it more formal.   2026-09-24  "From now on make it more formal."   writing: email
```

Tick only the third line. The second line does not limit itself to posts in its own words, and the third is a standing change on the same point.

**6. Unclear, so ask.**

```text
- [ ] Sign off with 'Warm regards, Ines'.        2026-03-04
- [ ] Sign off with 'Best, Ines'.                2026-03-04  (a different chat, the same day)
```

Two chats on one day state different sign-offs. Tick neither and ask: "On 4 March you gave 'Warm regards, Ines' in one chat and 'Best, Ines' in another. Which do you want?"

**7. A release for one occasion is an exception.**

```text
- [ ] Never use 'featherlight'.                       2026-01-20  "Never say featherlight."
- [ ] 'Featherlight' is okay when it's the product name.   2026-03-02  "'Featherlight' is okay when it's the product name."   kind: release
```

Tick both. The ban holds except where the person said it does not; the second line is a scoped exception, not a retraction. If the second line were "'Featherlight' is okay now", it would cancel the ban and neither line would be ticked.

**8. A general line after a kind-specific one.**

```text
- [ ] Keep it under 400 words.    2026-02-04  "Newsletters under 400 words, as always."
- [ ] Keep it under 50 words.     2026-02-09  "On Snapboard, captions under 50 words."
- [ ] Keep it under 350 words.    2026-09-21  "Keep it under 350 words from now on."
```

Tick the second line and the third. The third replaces the general 400 limit, but the second names Snapboard in its own words, so it stays.

**9. Undated lines.** Two lines, the second with no `date:` line (a plain transcript): "Sign off with 'Best, Tom'." (2026-03-01) and "Sign off with 'Cheers, Tom'." (no date). The undated line is listed last only because its date is unknown. Do not treat it as the newest: ask which sign-off is current.

**10. Scopes stay apart.** If the scope `cobblewick` ends with 'Hi friend' and the scope `harrowgate` ends with 'Dear customer', each skill gets its own greeting. Do not reconcile them.

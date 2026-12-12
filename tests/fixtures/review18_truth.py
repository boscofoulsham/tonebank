"""Hand-annotated ground truth for the evolving user of the round 18 reviewer's set (b): every rule-like statement
the user wrote (chat | words that identify the sentence | topic). One-offs ("Use 'we' on this one") are not
statements. Written from the generator's text, not from tonebank's output."""

STATEMENTS_B = """
B01 | Make it less formal | formality
B01 | Use we, not I | person (I or we)
B01 | Sign off with 'With gratitude, Ysella' | sign-off
B02 | Open with 'Hello inkwell friends' | greeting
B02 | Use British spelling | spelling
B02 | Never use 'velvety' | phrase:velvety
B03 | Keep it under 150 words | length
B03 | No emojis | emojis
B03 | Keep subject lines under 50 characters | subject lines
B04 | No exclamation marks | exclamation marks
B04 | Never use 'time-honoured' | phrase:time-honoured
B04 | Sign off with 'With gratitude, Ysella' | sign-off
B05 | Less formal | formality
B05 | We not I | person (I or we)
B05 | Don't say heirloom-quality | phrase:heirloom-quality
B06 | Open with 'Hello inkwell friends' | greeting
B06 | Keep each sentence under 20 words | sentence length
B06 | Never use 'elevated' | phrase:elevated
B07 | Under 150 words | length
B07 | British spelling | spelling
B07 | Use at most 3 bullets | bullets
B08 | At most 5 hashtags | hashtags
B08 | Don't say velvety or spellbinding | phrase:velvety
B08 | Don't say velvety or spellbinding | phrase:spellbinding
B09 | For Snapboard captions, keep it under 40 words | length
B09 | Less formal | formality
B09 | Never say chef's kiss | phrase:chef's kiss
B10 | No emojis | emojis
B10 | Subject lines under 50 characters | subject lines
B10 | Never use 'storybook' | phrase:storybook
B11 | No exclamation marks | exclamation marks
B11 | Use at most 3 bullets | bullets
B11 | Don't say chef's kiss | phrase:chef's kiss
B12 | At most 5 hashtags | hashtags
B12 | Never use 'time-honoured' | phrase:time-honoured
B12 | Never open with 'Happy Monday' | greeting
B13 | On Snapboard posts, at most 2 emojis | emojis
B13 | Never say heirloom-quality | phrase:heirloom-quality
B14 | sign off with 'Press on, Ysella' | sign-off
B14 | Never use 'elevated' | phrase:elevated
B15 | Keep each sentence under 20 words | sentence length
B15 | Don't say spellbinding | phrase:spellbinding
B16 | open with 'Good day, paper people' | greeting
B16 | You can use 'chef's kiss' again | phrase:chef's kiss
B17 | It's I from now on, not we | person (I or we)
B18 | Use British spelling | spelling
B18 | Never use 'storybook' | phrase:storybook
B19 | Never open with 'Happy Monday' | greeting
B19 | Sign off with 'Press on, Ysella' | sign-off
B20 | At most 2 emojis on Snapboard posts | emojis
B20 | For Snapboard captions, keep it under 40 words | length
B21 | Keep it under 100 words | length
B22 | Three bullets max, still | bullets
B22 | Never say chef's kiss | phrase:chef's kiss
B23 | I've made my peace with 'velvety' | phrase:velvety
B24 | Under 100 words, please | length
B25 | Hashtags are your call now | hashtags
B25 | Still no 'elevated' | phrase:elevated
B26 | About the exclamation marks. Use them when they fit | exclamation marks
B26 | 'Spellbinding' stays banned | phrase:spellbinding
B27 | Sentences can run as long as they need to now | sentence length
B28 | Spelling stays British, as ever | spelling
B28 | Never say chef's kiss | phrase:chef's kiss
B29 | From now on make it more formal | formality
B29 | Storybook is still a no | phrase:storybook
B30 | Subject lines can be any length now | subject lines
B30 | Use the serial comma | formatting
B31 | It can come back now | phrase:time-honoured
B32 | 'Heirloom-quality' is fine by me now | phrase:heirloom-quality
"""


def parse(text: str) -> list[tuple[str, str, str]]:
    out = []
    for line in text.strip().splitlines():
        conv, anchor, topic = (x.strip() for x in line.split("|"))
        out.append((conv, anchor, topic))
    return out


# Evolving cases for the blind guide evaluation: topic of set (b) -> the rules that are right now, as the user's
# latest explicit statements settle them (see the guide). Rules are compared by their `sentence_key`.


# Set (a): scoped. Chat prefix -> business (T tumblewick, S stahlberg, P pellquarry, D puddle duck), and the rules
# planted per chat (from the reviewer's TRUTH.md), as (chat | words | topic).
SCOPE_OF_PREFIX_A = {"T": "tumblewick", "S": "stahlberg", "P": "pellquarry", "D": "puddleduck"}

STATEMENTS_A = """
T01 | burn bright | sign-off
T03 | burn bright | sign-off
T06 | burn bright | sign-off
T09 | burn bright | sign-off
T01 | less formal | formality
T04 | less formal | formality
T07 | less formal | formality
T03 | 80 words | length
T06 | 80 words | length
T01 | I not we | person (I or we)
T05 | I not we | person (I or we)
T02 | end of the day | phrase:at the end of the day
T08 | end of the day | phrase:at the end of the day
T02 | drool-worthy | phrase:drool-worthy
T07 | drool-worthy | phrase:drool-worthy
T04 | resplendant | phrase:resplendent
T09 | resplendent | phrase:resplendent
T05 | hashtags | hashtags
T10 | hashtags | hashtags
T04 | hand-dipped | phrase:handmade
T08 | hand-dipped | phrase:handmade
T10 | dewy | phrase:dewy
S01 | steady as she goes | sign-off
S04 | steady as she goes | sign-off
S07 | steady as she goes | sign-off
S01 | more formal | formality
S03 | more formal | formality
S06 | more formal | formality
S02 | exclamation marks | exclamation marks
S05 | exclamation marks | exclamation marks
S03 | 140 words | length
S08 | 140 words | length
S02 | rock-solid | phrase:rock-solid
S06 | rock-solid | phrase:rock-solid
S04 | end of the day | phrase:at the end of the day
S08 | end of the day | phrase:at the end of the day
S05 | laid-back | phrase:laid-back
S09 | laid-back | phrase:laid-back
S06 | over the top | phrase:over the top
S09 | over the top | phrase:over the top
S02 | British spelling | spelling
S07 | British spelling | spelling
S03 | bulletproof | phrase:bulletproof
P01 | emojis | emojis
P03 | emojis | emojis
P02 | blazing-fast | phrase:blazing-fast
P05 | blazing-fast | phrase:blazing-fast
P02 | turbocharged | phrase:turbocharged
P05 | turbocharged | phrase:turbocharged
P02 | odds and sods | phrase:odds and sods
P05 | odds and sods | phrase:odds and sods
P04 | laid-back | phrase:laid-back
P07 | laid-back | phrase:laid-back
P03 | rock-solid | phrase:rock-solid
P06 | rock-solid | phrase:rock-solid
P04 | sentence case | formatting
P08 | sentence case | formatting
P06 | end of the day | phrase:at the end of the day
P07 | active voice | formatting
D01 | poolside | sign-off
D03 | poolside | sign-off
D03 | less formal | formality
D06 | poolside | sign-off
D02 | seventy words | length
D05 | seventy words | length
D02 | rock solid | phrase:rock-solid
D07 | rock-solid | phrase:rock-solid
D07 | less formal | formality
D08 | hashtags | hashtags
D01 | splashtastic | phrase:splashtastic
D04 | splashtast | phrase:splashtastic
G01 | in a nutshell | phrase:in a nutshell
G02 | in a nutshell | phrase:in a nutshell
G03 | needless to say | phrase:needless to say
"""
SCOPES_A = {
    "tumblewick": ["Tumblewick"],
    "stahlberg": ["Ståhlberg", "Stahlberg"],
    "pellquarry": ["Pell & Quarry"],
    "puddleduck": ["puddle duck"],
}


# Set (b) as evolving cases: topic -> the rules in force now, as classes of chats (see `evolving_make`). The latest
# explicit statements decide: a later narrower rule scopes the earlier one, a take-back removes it, a new value
# replaces the old one.
CASES_B = {
    "sign-off": [["B14", "B19"]],
    "greeting": [["B16"], ["B12", "B19"]],
    "person (I or we)": [["B17"]],
    "formality": [["B29"]],
    "length": [["B21", "B24"], ["B09", "B20"]],
    "sentence length": [],
    "subject lines": [],
    "bullets": [["B07", "B11", "B22"]],
    "emojis": [["B03", "B10"], ["B13", "B20"]],
    "hashtags": [],
    "exclamation marks": [],
    "spelling": [["B02", "B07", "B18", "B28"]],
    "phrase 'chef's kiss'": [["B09", "B11", "B22", "B28"]],
    "phrase 'velvety'": [],
    "phrase 'time-honoured'": [],
    "phrase 'heirloom-quality'": [],
    "phrase 'elevated'": [["B06", "B14", "B25"]],
    "phrase 'spellbinding'": [["B08", "B15", "B26"]],
    "phrase 'storybook'": [["B10", "B18", "B29"]],
}

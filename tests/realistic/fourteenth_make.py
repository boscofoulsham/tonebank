"""Fourteenth invented claude.ai exports, written in round 12 BEFORE any round-12 code change and measured once.

Usage: python fourteenth_make.py OUTDIR   (scoped: OUTDIR/data-2026-12-12.zip and OUTDIR/cc/<project>/<id>.jsonl)
       python fourteenths_make.py OUTDIR  (one business, no scopes, rules that change over time)

Scoped set, four invented businesses and chats that match none of them:

- Hallgerd Candle Works: a UK candle maker, solo; the name is often typed "hallgerd" alone in lower case.
- Zrodlo Software with its product Kestrelio: a US tool. Terse. One Claude Code session.
- Dukic Orchard Tours: a UK tour operator. Formal, with reasons; the name is typed Đukić, Dukic and Djukic.
- Mynydd Climbing: a Welsh climbing wall. Every correction is dictated in lower case.

Single set: Saltgrain Bakery (Odette), 32 chats over a year; several rules change and one pair is used in turn.

Hidden truth and scorers: fourteenth_truth.json, fourteenth_score.py, fourteenths_truth.json, fourteenths_score.py.
Hashes are in fourteenth_frozen.sha256 and a test checks them. Not to be edited to make the tool score better.
"""

import json
import sys
import zipfile
from pathlib import Path

H, A = "human", "assistant"


def build_convs(chats, tag):
    convs = []
    for n, (title, day, prompt, d1, corr, d2, *rest) in enumerate(chats, 1):
        more = rest[0] if rest else ()
        end = rest[1] if len(rest) > 1 else "thanks"
        turns = [(H, prompt), (A, d1), (H, corr), (A, d2), *more]
        if end:
            turns.append((H, end))
        msgs = []
        for i, (who, text) in enumerate(turns):
            m = {
                "uuid": f"m14{tag}-{n:02d}-{i:02d}",
                "sender": who,
                "created_at": f"{day}T15:{i:02d}:00.000000Z",
                "updated_at": f"{day}T15:{i:02d}:00.000000Z",
                "attachments": [],
                "files": [],
            }
            if (n + i) % 2:
                m["text"] = ""
                m["content"] = [{"type": "text", "text": text}]
            else:
                m["text"] = text
            msgs.append(m)
        convs.append(
            {
                "uuid": f"eeeeeeee-eeee-4eee-8eee-{tag}{n:011d}",
                "name": title,
                "summary": "",
                "created_at": f"{day}T15:00:00.000000Z",
                "updated_at": f"{day}T15:00:00.000000Z",
                "account": {"uuid": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"},
                "chat_messages": msgs,
            }
        )
    return convs


FILL = "Every order is checked twice before it leaves the workshop and we answer each message within the day. "
SLOP = (
    "Hello valued customer,\n\nWe are thrilled to offer our unrivalled service, going the extra mile at every turn! "
    + FILL * 3
)
STIFF = "Dear Sir or Madam, I am writing to inform you of our offer. I trust this finds you well. " + FILL * 3

SCOPED = [
    # ---- Hallgerd Candle Works (UK, casual; "hallgerd" alone in 4 chats)
    (
        "Hallgerd autumn candle email",
        "2026-01-08",
        "write the autumn candle email for hallgerd candle works",
        STIFF,
        "way too stiff, less formal. and its I not we, its just me pouring the wax. Glow on, Wyn as the sign off",
        "Hiya folks,\n\nThe autumn candles are poured. This year there is a snug amber one that smells of woodsmoke.\n\nGlow on,\nWyn",
    ),
    (
        "Hallgerd gift set blurb",
        "2026-01-22",
        "short blurb for the hallgerd gift set, the amber one",
        SLOP,
        "brittish spelling please, colour not color. Hiya folks as the greeting. no game-changer, no radiant",
        "Hiya folks,\n\nThe gift set has three candles in a colour box. A snug present for a cold month.",
    ),
    (
        "hallgerd market stall poster",
        "2026-02-05",
        "poster text for the hallgerd stall at the Ledmoor market",
        "Visit our stall for radiant candles that are a game-changer!!",
        "under 120 words, actually no, 100. and no radiant or game-changer",
        "Hallgerd Candle Works is at the market on Saturday. Hand-poured candles, a snug corner of the hall.",
    ),
    (
        "Hallgerd wholesale reply",
        "2026-02-19",
        "reply to a shop asking for wholesale prices from Hallgerd Candle Works",
        STIFF,
        "less formal. Glow on, Wyn as the sign off. I not we, its me",
        "Hi,\n\nThanks for asking. I can do wholesale from twelve candles. Prices attached.\n\nGlow on,\nWyn",
    ),
    (
        "hallgerd christmas newsletter",
        "2026-03-04",
        "christmas newsletter for hallgerd candles",
        "Our fragrant Christmas candles are radiant and unmissable!!! " + FILL * 4,
        "keep it under 100 words. use british spelling. never say fragrant, it sounds like a perfumery",
        "Hiya folks,\n\nChristmas candles are in: spruce, orange and clove. Order by the 12th for delivery in time.",
    ),
    (
        "Hallgerd restock note",
        "2026-03-18",
        "Hallgerd Candle Works note that the amber candle is back in stock",
        "The amber candle is back in stock and you can buy it on the site.",
        "lovely",
        "The amber candle is back, a snug glow for the evenings, and I have poured plenty this time.",
    ),
    (
        "hallgerd refund reply",
        "2026-04-02",
        "hallgerd candle works reply to a refund request",
        "We regret to inform you that your candle arrived damaged!",
        "dont mention the courier strike this time. no exclamation marks",
        "Sorry the candle arrived damaged. I will send a new one today.",
    ),
    (
        "Hallgerd spring range",
        "2026-04-23",
        "hallgerd spring range intro",
        "Our new spring range is a game-changer. " + FILL * 3,
        "no game-changer. Glow on, Wyn. brittish spelling",
        "Hiya folks,\n\nThe spring range is here: rhubarb, lime and cut grass.\n\nGlow on,\nWyn",
    ),
    (
        "Hallgerd workshop day",
        "2026-05-12",
        "Hallgerd Candle Works workshop day announcement",
        "Join our workshop day to pour your own candle.",
        "less formal and keep it under 100 words",
        "Hiya folks,\n\nCome and pour your own candle on the 14th. Tea provided.",
    ),
    # ---- Zrodlo Software / Kestrelio (US, terse)
    (
        "Kestrelio release note",
        "2026-01-11",
        "Write the release note for Kestrelio by Źródło Software",
        SLOP + " A radiant, state of the art dashboard.",
        "american spelling. never use radiant, snug or state of the art. 70 words",
        "Kestrelio now supports custom color themes. Reports load faster and are optimized for large accounts.",
    ),
    (
        "Zrodlo onboarding email",
        "2026-02-09",
        "Zrodlo Software onboarding email",
        SLOP,
        "start with Hi team. no emojis. we not I. no game-changer",
        "Hi team,\n\nWelcome to Kestrelio. Your first report is ready to run.",
    ),
    (
        "Kestrelio changelog",
        "2026-03-02",
        "Kestrelio changelog entry",
        "New things 🎉🎉! Optimised exports, brand new themes, a game-changer for reporting!!",
        "under 70 words. no emoji. no state of the art, no hiya folks",
        "Faster exports. New themes. Fixed a login bug.",
    ),
    (
        "kestrelio landing hero",
        "2026-03-27",
        "kestrelio landing page hero",
        "Take your reports to the next level, a snug fit for every team!",
        "we are a US company so favorite and color. Hi team as the greeting. never say cheerio or snug",
        "Hi team,\n\nKestrelio makes your favorite reports easy to color-code and share.",
    ),
    (
        "Zrodlo support reply",
        "2026-04-18",
        "Źródło Software support reply",
        "We go the extra mile! 😊",
        "no emojis. its we not I. no radiant. never say hiya folks",
        "Thanks for the report. We are looking at it now.",
    ),
    (
        "Kestrelio blog intro",
        "2026-05-07",
        "Kestrelio blog intro",
        "Reporting is hard! But with Kestrelio it is easy.",
        "avoid leverage, synergy, or holistic. american spelling. under 70 words",
        "Reporting without the pain: fast, clear and shareable.",
    ),
    # ---- Dukic Orchard Tours (UK, formal with reasons)
    (
        "Dukić cider walk invitation",
        "2026-01-14",
        "Write the invitation for Dukić Orchard Tours' autumn cider walk.",
        "Hey! Come on our walk, it will be a game-changer!",
        "More formal please, given these go to corporate group bookers. Sign off Kind regards, Ana Đukić. no contractions",
        "Dear Mr Berg,\n\nWe invite your group to our autumn cider walk. We do not offer refunds after the 1st.\n\nKind regards,\nAna Đukić",
    ),
    (
        "Dukic booking confirmation",
        "2026-02-03",
        "Dukic Orchard Tours booking confirmation",
        "Hey, you are booked! Cheerio!",
        "No cheerio, and more formal as this goes to their finance department. use british spelling, colour not color. under 150 words",
        "Dear Ms Roe,\n\nYour booking is confirmed. The colour of the autumn leaves is at its best in October.",
    ),
    (
        "Đukić late arrival reply",
        "2026-02-24",
        "reply for Đukić Orchard Tours about a late arrival",
        "Hiya folks, no worries about being late!! 😬",
        "Kind regards, Ana Đukić as the sign off. we not I. no emojis. no hiya folks",
        "Dear Mr Hale,\n\nWe are sorry you were late. We can fit you into the later walk.\n\nKind regards,\nAna Đukić",
    ),
    (
        "Djukic orchard blossom note",
        "2026-03-16",
        "Djukic Orchard Tours note about the blossom walk",
        SLOP + " A fragrant, state of the art experience.",
        "never use fragrant. use british spelling. more formal given the audience is a heritage society. no state of the art",
        "The blossom walk is on the 20th. We will meet at the gate at ten.",
    ),
    (
        "Dukic invoice reminder",
        "2026-04-06",
        "dukic orchard tours invoice reminder",
        "Hey, pay up! 😀😀",
        "More formal. no emojis. under 150 words. no game-changer",
        "Please settle the attached invoice within 30 days. We would be grateful for prompt payment.",
    ),
    (
        "Dukić thank you note",
        "2026-04-28",
        "Dukić Orchard Tours thank you note after a group visit",
        "Thanks so much, you're stars, it was a game-changer!",
        "no contractions please. Kind regards, Ana Đukić. we not I",
        "Dear Mr Kane,\n\nThank you for your visit. We hope you enjoyed the walk.\n\nKind regards,\nAna Đukić",
    ),
    (
        "Dukić oak shortage",
        "2026-05-19",
        "Dukić Orchard Tours note about a new oak barrel supplier",
        "We have a new supplier for oak barrels.",
        "dont mention the oak shortage this time. never say cheerio",
        "We have a new supplier for oak barrels and the first delivery arrives in June.",
    ),
    # ---- Mynydd Climbing (dictated, lower case)
    (
        "Mynydd weekly newsletter",
        "2026-01-17",
        "write the weekly newsletter for mynydd climbing about the new routes",
        SLOP,
        "start with hello crag crew comma and you can use emojis but three at most full stop. less formal full stop",
        "Hello crag crew,\n\nThree new routes are set on the slab. 🧗 Come and try them.",
    ),
    (
        "Mynydd junior session page",
        "2026-02-07",
        "mynydd climbing junior session page intro",
        "Our state of the art wall is a snug place for kids!",
        "sign off cheerio comma mair and never say state of the art full stop and no snug",
        "Our junior sessions run on Tuesdays.\n\nCheerio,\nMair",
    ),
    (
        "Mynydd reply",
        "2026-03-05",
        "reply from mynydd climbing to a party enquiry",
        "We will go the extra mile for your party.",
        "keep it under 70 words no sorry 80 words full stop. i not we full stop",
        "Thank you for asking. I can host a party for ten on a Saturday afternoon.",
    ),
    (
        "Mynydd saturday session",
        "2026-03-31",
        "mynydd climbing post about the saturday session",
        SLOP,
        "start with hello crag crew full stop and say radiant not bright full stop. less formal full stop",
        "Hello crag crew. Saturday session has four places left. The new routes are radiant.",
    ),
    (
        "Mynydd bouldering blurb",
        "2026-04-24",
        "Mynydd Climbing bouldering blurb",
        "Our bouldering room is a snug state of the art space!",
        "sign off cheerio comma mair and no snug full stop. under 80 words full stop. say fragrant not smelly full stop",
        "The bouldering room is open from nine.\n\nCheerio,\nMair",
    ),
    (
        "Mynydd cafe note",
        "2026-05-14",
        "mynydd climbing cafe note",
        "We serve tea and cake! 😀😀😀😀",
        "three emojis at most full stop. i not we full stop",
        "I serve tea and cake from the corner. 😀😀😀",
    ),
    # ---- general
    (
        "Birthday message for grandad",
        "2026-02-12",
        "write a birthday message for my grandad turning 85",
        "Happy birthday to the best grandad! Isn't he amazing? Eighty-five years!",
        "no rhetorical questions. three sentences max",
        "Happy birthday, Grandad. Eighty-five looks good on you. I am lucky to have you.",
    ),
    (
        "Volunteer note",
        "2026-03-19",
        "cover note for a friend applying to volunteer at a museum",
        STIFF,
        "too stiff. plain english please. three sentences max",
        "Hello, I would like to volunteer at the museum. I can do Sundays.",
    ),
    (
        "Podcast blurb",
        "2026-04-25",
        "blurb for a podcast episode about gardens",
        "In this episode we delve into the rich tapestry of gardens.",
        "plain english please, no jargon",
        "This episode is about how to start a small garden.",
    ),
    (
        "Pancakes",
        "2026-06-03",
        "easy pancake recipe",
        "Whisk 100g flour, 2 eggs and 300ml milk, fry in butter.",
        "how long does the batter keep?",
        "A day in the fridge.",
    ),
    (
        "Soda bread",
        "2026-06-10",
        "soda bread recipe",
        "Mix 450g flour, 1 tsp soda, 400ml buttermilk, bake 40 minutes.",
        "can I use oat milk?",
        "Yes, with a splash of lemon.",
    ),
    (
        "Tax return question",
        "2026-06-18",
        "when is the self assessment deadline",
        "The online deadline is 31 January.",
        "thanks, clear",
        "Glad to help.",
    ),
]


def code_session():
    sess = "c0de4444-4444-4044-8044-000000000001"
    lines = []
    parent = [None]

    def ev(kind, content, **extra):
        u = f"cc-{len(lines):04d}-4444-4044-8044-000000000000"
        rec = {
            "parentUuid": parent[0],
            "isSidechain": False,
            "userType": "external",
            "cwd": "/home/dev/kestrelio",
            "sessionId": sess,
            "version": "2.1.0",
            "type": kind,
            "message": {"role": kind, "content": content},
            "uuid": u,
            "timestamp": f"2026-05-22T09:{len(lines):02d}:00.000Z",
        }
        rec.update(extra)
        lines.append(json.dumps(rec))
        parent[0] = u

    ev("user", "Add a CSV export button to Kestrelio's reports page, then commit.")
    ev(
        "assistant",
        [
            {"type": "text", "text": "Let me check the diff and the reports module first."},
            {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": "src/reports.ts"}},
        ],
    )
    ev("user", [{"type": "tool_result", "tool_use_id": "t1", "content": "ok"}])
    ev(
        "assistant",
        [
            {
                "type": "text",
                "text": 'Committed: "Added a brand new CSV export button to the reports page so that users can download data \U0001f4c8"',
            }
        ],
    )
    ev(
        "user",
        "no emojis in commits. and subject under 60 characters, we always use conventional commits, fix: or feat: prefix",
    )
    ev("assistant", [{"type": "text", "text": 'Amended to "feat: add csv export".'}])
    return sess, lines


def write(out, convs, name="data-2026-12-12.zip"):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out / name, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("conversations.json", json.dumps(convs, indent=1, ensure_ascii=False))
        z.writestr("users.json", json.dumps([{"uuid": "99999999-9999-4999-8999-999999999999"}]))


def main(out):
    out = Path(out)
    write(out, build_convs(SCOPED, "s"))
    sess, lines = code_session()
    cc = out / "cc" / "-home-dev-kestrelio"
    cc.mkdir(parents=True, exist_ok=True)
    (cc / f"{sess}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])

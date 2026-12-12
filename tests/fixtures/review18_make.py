# ruff: noqa: B023, E731
"""Round 18 reviewer's held-out export generator, kept as a fixture (invented data). Every name, business, place and person is invented.
Usage: python3 make.py OUTDIR
  OUTDIR/a/export.zip + OUTDIR/a/claude/projects/...  scoped: 4 businesses + general + no-rule chats
  OUTDIR/b/export.zip                                  single letterpress printer whose rules change over 2026
  OUTDIR/c/export.zip                                  freelancer grant writer, own business, two recurring clients
  OUTDIR/d/export.zip                                  one person, two separate businesses sharing two clients
"""

import json
import sys
import zipfile
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 and __name__ == "__main__" else None
H, A = "human", "assistant"
PAD = (
    "Orders leave the workshop within two working days, and every message gets an answer before the evening. "
    "Changes can be made up to a day ahead at no extra cost to you. "
)


def pad(t, n=3):
    return t + " " + PAD * n


SETS = {"a": [], "b": [], "c": [], "d": []}


def chat(s, cid, title, date, turns):
    SETS[s].append((cid, title, date, turns))


def one(s, cid, title, date, ask, draft, fix, good, end="thanks"):
    turns = [(H, ask), (A, draft), (H, fix), (A, good)]
    if end:
        turns.append((H, end))
    chat(s, cid, title, date, turns)


# =============================== SET A (scoped) ===============================
# T Tumblewick Candles (Pernille): lower case, typos, casual. Accepted drafts say "rock-solid" (trap).
SO_T = "\n\nBurn bright,\nPernille"


def a(*x, **kw):
    one("a", *x, **kw)


a(
    "T01",
    "tumblewick candles stockist reply",
    "2026-01-07",
    "write a reply from tumblewick candles to a gift shop that wants to stock us",
    pad(
        "Dear Sir or Madam,\n\nWe at Tumblewick Candles are honoured to present our range to your esteemed establishment.",
        4,
    )
    + "\n\nYours faithfully,\nThe Tumblewick Team",
    "way too stiff, less formal pls. its I not we, its just me. sign off with Burn bright, Pernille",
    "Hi Aurelie,\n\nI'd love to see my candles on your shelves. I can drop off a box of the fig and the cedar on Friday. The wicks are rock-solid this year, I promise."
    + SO_T,
    "cheers",
)
a(
    "T02",
    "tumblewick winter newsletter",
    "2026-01-21",
    "draft the winter newsletter for tumblewick",
    pad("Hello candle lovers! At the end of the day, our new drool-worthy fig candle is what winter is all about."),
    "dont say at the end of the day. and never drool-worthy, its a candle not a cake",
    "Hello all,\n\nThe fig candle is poured and curing. It burns for forty hours on a rock-solid cotton wick." + SO_T,
    "lovely",
)
a(
    "T03",
    "tumblewick trade price email",
    "2026-02-04",
    "email to a florist with the tumblewick trade prices",
    pad(
        "Dear Sir,\n\nFurther to your enquiry, we are delighted to enclose our comprehensive trade schedule for your perusal.",
        5,
    )
    + "\n\nKind regards,\nTumblewick Candles",
    "keep it under 80 words. sign off Burn bright, Pernille",
    "Hi Lorcan,\n\nHere are my trade prices for the fig and the cedar. I deliver on Fridays and can leave a tester."
    + SO_T,
    "great",
)
a(
    "T04",
    "Tumblewick website blurb",
    "2026-02-18",
    "short blurb for the tumblewick website",
    "Our handmade, resplendent candles are crafted with care. We pour every one.",
    "less formal. dont say resplendant. and say hand-dipped not handmade",
    "Hand-dipped candles from a shed at the bottom of my garden, poured in small runs.",
    "ok",
)
a(
    "T05",
    "tumblewick snapboard post",
    "2026-03-04",
    "snapboard post for tumblewick about the cedar batch",
    "We are SO pleased with our cedar batch! #candles #cedar #handmade #cosy #winter #shoplocal",
    "max 3 hashtags. its I not we",
    "The cedar batch is curing and the shed smells like a forest. Rock-solid wicks, slow burn. #candles #cedar #shoplocal",
)
a(
    "T06",
    "tumblewick delivery delay email",
    "2026-03-18",
    "email to a customer saying the parcel is late",
    pad(
        "Dear Valued Customer,\n\nIt is with the deepest regret that we must advise you of a delay to your consignment.",
        5,
    ),
    "under 80 words please. sign off with Burn bright, Pernille",
    "Hi Saffi,\n\nThe courier missed me today, so your parcel will go out on Monday. Sorry, I'll pop a tealight in."
    + SO_T,
    "perfect",
)
a(
    "T07",
    "Tumblewick email to the craft fair",
    "2026-04-01",
    "email to the craft fair organisers about my stall",
    "Dear Organising Committee,\n\nPlease be advised that our drool-worthy candles will be exhibited at the forthcoming fair.",
    "much less formal than that. and dont say drool-worthy",
    "Hi Teodor,\n\nI'll bring the table and my own lighter. See you on the green at nine." + SO_T,
    "good",
)
a(
    "T08",
    "tumblewick pub menu blurb",
    "2026-04-15",
    "blurb about tumblewick for the cafe menu card",
    "At the end of the day, nothing beats our handmade candles.",
    "never say at the end of the day. say hand-dipped not handmade",
    "Hand-dipped candles on every table, made two streets away.",
)
a(
    "T09",
    "tumblewick reply to a wholesaler",
    "2026-04-29",
    "reply to the wholesaler who wants tumblewick in tins",
    pad(
        "Dear esteemed partner,\n\nWe acknowledge receipt of your resplendent proposal and shall respond in due course.",
        4,
    ),
    "never use resplendent. sign off with Burn bright, Pernille",
    "Hi Ruaridh,\n\nThanks for this. I can do tins from June if the printer is quick." + SO_T,
)
a(
    "T10",
    "tumblewick gift tag caption",
    "2026-05-13",
    "caption for a gift tag post",
    "Dewy fresh scents for your home! #candles #gift #home #cosy #shoplocal",
    "three hashtags max. dont use dewy. no sign-off this time, its for a label",
    "Fig and cedar, wrapped and ready to give. #candles #gift #shoplocal",
)

# S Ståhlberg Ropeworks (Iolo): formal, British, reason clauses; also typed "Stahlberg".
SO_S = "\n\nSteady as she goes,\nIolo"
a(
    "S01",
    "Reply from Ståhlberg Ropeworks to a harbour enquiry",
    "2026-01-12",
    "Reply from Ståhlberg Ropeworks to a harbour authority asking about mooring lines.",
    "Hey! Great question, our lines can totally sort you out!",
    "Far more formal, please; harbour authorities read these. Sign off with 'Steady as she goes, Iolo'.",
    "Dear Ms Venn-Atherley,\n\nThank you for your enquiry about mooring lines. I should be glad to send samples of the three-strand and the braided line."
    + SO_S,
)
a(
    "S02",
    "Ståhlberg Ropeworks newsletter",
    "2026-01-26",
    "Newsletter for Ståhlberg Ropeworks about the winter splicing season.",
    "Rock-solid winter news! Our new colors are in!",
    "Use British spelling: harbour, colour. No exclamation marks, harbourmasters find them flippant. Never say rock-solid.",
    "Dear friends of the ropeworks,\n\nThe winter splicing season begins in February. The colours of the new lines are tan and navy."
    + SO_S,
)
a(
    "S03",
    "Stahlberg quote email",
    "2026-02-09",
    "Quote email from Stahlberg Ropeworks for replacing a yacht's running rigging.",
    pad("Hi there, our bulletproof rope is the best around and we can do your whole boat cheap.", 6),
    "More formal, because these are port engineers. Keep it under 140 words because skippers read it on deck. Don't say bulletproof.",
    "Dear Mr Penhaligon-Rees,\n\nReplacing the running rigging on your yacht will take two weeks. The quote is attached."
    + SO_S,
)
a(
    "S04",
    "Ståhlberg Ropeworks website text",
    "2026-02-23",
    "Website text for Ståhlberg Ropeworks.",
    "At the end of the day, rope is rope, and ours is the best. Cheers, the team",
    "Never use 'at the end of the day'. Sign off with 'Steady as she goes, Iolo'.",
    "Ståhlberg Ropeworks has spun and spliced rope by hand on the quay since 1971." + SO_S,
)
a(
    "S05",
    "Ståhlberg Ropeworks reply to a sailing school",
    "2026-03-09",
    "Reply from Ståhlberg Ropeworks to a sailing school about training lines.",
    "Hi! Our laid-back team will sort you out in no time!!",
    "No exclamation marks; they read as shouting. Never use 'laid-back'.",
    "Dear Mrs Okonedo-Byrne,\n\nWe can supply twenty training lines by the end of March." + SO_S,
)
a(
    "S06",
    "Ståhlberg Ropeworks letter to the port engineer",
    "2026-03-23",
    "Letter from Ståhlberg Ropeworks to the port engineer about a new hawser.",
    "Hey, this hawser is rock-solid, honestly a bit over the top for your needs.",
    "This needs to be more formal. Never say over the top. Don't use rock-solid.",
    "Dear Mr Achterberg,\n\nI enclose the specification for the new hawser, which exceeds the load you require." + SO_S,
)
a(
    "S07",
    "Ståhlberg Ropeworks invoice email",
    "2026-04-06",
    "Email from Ståhlberg Ropeworks with an invoice for the sailing school.",
    "Here's the invoice, mate. The color of the lines is navy.",
    "Use British spelling. Sign off with 'Steady as she goes, Iolo'.",
    "Dear Mrs Okonedo-Byrne,\n\nPlease find the invoice for the training lines attached. The colour is navy, as agreed."
    + SO_S,
)
a(
    "S08",
    "Stahlberg Ropeworks reply to a chandlery",
    "2026-04-20",
    "Reply from Stahlberg Ropeworks to a chandlery that wants to stock our lines.",
    pad("At the end of the day, Stahlberg lines sell themselves and you will make a fortune.", 6),
    "Under 140 words, please. Never say 'at the end of the day'. Just for this client, sign off with 'Regards, Iolo'.",
    "Dear Mr Quayle,\n\nThank you for your interest in stocking our lines. I attach the trade list and can send samples.\n\nRegards,\nIolo",
)
a(
    "S09",
    "Ståhlberg Ropeworks safety notice",
    "2026-05-04",
    "Safety notice from Ståhlberg Ropeworks about inspecting old lines.",
    "Our laid-back advice: don't go over the top, just look at your ropes now and then.",
    "don't say over the top. and never laid-back",
    "Inspect every working line each month for chafe, stiffness and discolouring, and replace any that show all three."
    + SO_S,
)

# P Pell & Quarry (data pipeline software); chats plus three Claude Code sessions.
a(
    "P01",
    "Pell & Quarry release notes 3.2",
    "2026-01-14",
    "Release notes for Pell & Quarry 3.2.",
    "🚀 Pell & Quarry 3.2 is here! 🎉 Scheduled exports now retry on failure.",
    "No emojis.",
    "Pell & Quarry 3.2: scheduled exports now retry on failure, and the audit log records every retry.",
)
a(
    "P02",
    "Pell & Quarry landing page",
    "2026-01-28",
    "Landing page copy for Pell & Quarry.",
    "Blazing-fast, turbocharged pipelines for all your odds and sods of data.",
    "never say blazing-fast, turbocharged, odds and sods",
    "Pipelines that move data from your warehouse to your reports on a schedule you set.",
)
a(
    "P03",
    "Pell & Quarry onboarding email",
    "2026-02-11",
    "Onboarding email for new Pell & Quarry customers.",
    "Welcome aboard! 👋 Our rock-solid platform is ready for you.",
    "No emojis. And never use rock-solid.",
    "Welcome to Pell & Quarry. Your workspace is ready, and the first pipeline takes about ten minutes to set up.",
)
a(
    "P04",
    "Pell & Quarry docs page on connectors",
    "2026-02-25",
    "Docs page on connectors for Pell & Quarry.",
    "# Connecting Your Warehouse To Pell & Quarry\n\nIt's a laid-back setup.",
    "Use sentence case for headings. Don't say laid-back.",
    "# Connecting your warehouse\n\nAdd the warehouse host, a read-only user and the schema to read.",
)
a(
    "P05",
    "Pell & Quarry product hunt blurb",
    "2026-03-11",
    "Short launch blurb for Pell & Quarry.",
    "Blazing-fast and turbocharged, Pell & Quarry handles all your odds and sods.",
    "dont use blazing-fast, turbocharged or odds and sods",
    "Pell & Quarry runs your data pipelines on a schedule and tells you when one fails.",
)
a(
    "P06",
    "Pell & Quarry status page update",
    "2026-03-25",
    "Status page update for Pell & Quarry after the outage.",
    "At the end of the day our rock-solid infrastructure bounced back.",
    "Never say at the end of the day. Don't say rock-solid.",
    "Between 09:10 and 09:52 UTC scheduled exports were delayed. All delayed exports have now run.",
)
a(
    "P07",
    "Pell & Quarry blog intro",
    "2026-04-08",
    "Intro for a Pell & Quarry blog post about lineage.",
    "Lineage was added by the team in a laid-back sprint.",
    "Never use 'laid-back'. Use the active voice.",
    "The team added lineage in a two-week sprint.",
)
a(
    "P08",
    "Pell & Quarry pricing page",
    "2026-04-22",
    "Pricing page headings for Pell & Quarry.",
    "## Plans And Pricing For Every Team",
    "Headings in sentence case, please. Leave out the pricing table for now.",
    "## Plans for every team",
)

# D puddle duck swims (Morwyth): dictated, lower case, self-corrections.
SO_D = "\n\nSee you poolside,\nMorwyth"
a(
    "D01",
    "puddle duck swims welcome email",
    "2026-01-16",
    "write a welcome email for a new puddle duck swims family",
    pad("Dear Parent,\n\nWelcome to our splashtastic family! We are thrilled to have your child.", 4),
    "dont say splashtastic full stop sign off with see you poolside comma morwyth",
    "Hi Ingrid,\n\nWelcome to puddle duck swims. Bring a towel and a snack for after the lesson." + SO_D,
)
a(
    "D02",
    "puddle duck swims term dates",
    "2026-01-30",
    "email with the spring term dates for puddle duck swims",
    pad("Dear families, our rock-solid timetable for spring is below.", 5),
    "keep it under seventy words full stop dont say rock solid full stop",
    "Hi all,\n\nSpring term starts on 9 February. Lessons are on Saturday mornings." + SO_D,
)
a(
    "D03",
    "puddle duck swims price change",
    "2026-02-13",
    "email about the new prices at puddle duck swims",
    "Dear Valued Parents, kindly be advised of a revision to our tariff.",
    "much less formal full stop sign off splash on comma morwyth no wait see you poolside comma morwyth",
    "Hi everyone,\n\nFrom March a lesson costs a little more because the pool hire went up." + SO_D,
)
a(
    "D04",
    "puddle duck swims poster",
    "2026-02-27",
    "text for a puddle duck swims poster",
    "Splashtastic lessons for little ones!",
    "dont say splashtastik full stop",
    "Swimming lessons for little ones, Saturday mornings at the leisure centre.",
)
a(
    "D05",
    "puddle duck swims gala email",
    "2026-03-13",
    "email about the puddle duck swims gala",
    pad("Dear Parents, we are pleased to announce our annual gala.", 6),
    "under eighty no sorry seventy words full stop",
    "Hi all,\n\nThe gala is on 4 April. Every child gets a medal." + SO_D,
)
a(
    "D06",
    "puddle duck swims missed lesson",
    "2026-03-27",
    "email to a parent about a missed lesson",
    "Dear Sir, your child failed to attend.",
    "sign off see you poolside comma morwyth full stop",
    "Hi Sunniva,\n\nWe missed Freya on Saturday. Shall I book her into the Sunday catch-up?" + SO_D,
)
a(
    "D07",
    "puddle duck swims summer camp",
    "2026-04-10",
    "email about the puddle duck swims summer camp",
    "Dear Sirs, our rock-solid camp programme is enclosed herewith.",
    "less formal please full stop never say rock-solid full stop",
    "Hi everyone,\n\nSummer camp runs for a week in August. Places are limited." + SO_D,
)
a(
    "D08",
    "puddle duck swims snapboard",
    "2026-04-24",
    "snapboard post for puddle duck swims",
    "Little swimmers, big smiles! #swim #kids #pool #saturday " + "and so much more fun in the water " * 6,
    "no hashtags full stop keep it under forty words this time",
    "Little swimmers, big smiles, every Saturday morning.",
)

# General chats (no business named) and chats with no rules.
a(
    "G01",
    "Letter to the council about the bins",
    "2026-02-02",
    "Write a letter to the council about the missed bin collection.",
    "In a nutshell, the bins were not collected.",
    "Never say 'in a nutshell'.",
    "Dear Sir or Madam,\n\nThe bins on our road were not collected on Tuesday.",
)
a(
    "G02",
    "Note to my neighbour",
    "2026-03-02",
    "Write a note to my neighbour about the hedge.",
    "In a nutshell, the hedge is too tall.",
    "Never say 'in a nutshell'.",
    "Hi Wilhelmina,\n\nWould you mind if I trimmed the top of the hedge on my side?",
)
a(
    "G03",
    "Speech for a leaving do",
    "2026-04-02",
    "Write a short speech for a friend's leaving do.",
    "Needless to say, we will miss her.",
    "Never use 'needless to say'.",
    "We will miss her, and her biscuits even more.",
)
chat(
    "a",
    "X01",
    "Houseplant question",
    "2026-02-16",
    [(H, "Why are my fern's leaves going brown?"), (A, "Usually dry air or too much sun."), (H, "thanks")],
)
chat(
    "a",
    "X02",
    "Bread maths",
    "2026-03-16",
    [(H, "How much yeast for 500g of flour?"), (A, "About 7g of dried yeast."), (H, "great, thanks")],
)
chat(
    "a",
    "X03",
    "Train question",
    "2026-04-16",
    [(H, "Is a return cheaper than two singles usually?"), (A, "Often, but not always; check both."), (H, "ok thanks")],
)


def write_cc(path):
    pdir = path / "claude" / "projects" / "-home-dev-pellquarry-etl"
    pdir.mkdir(parents=True, exist_ok=True)
    for sid, day, task, draft, fix, good in [
        (
            "s-pq-1",
            "2026-05-06",
            "Write the 3.4 section of CHANGELOG.md for Pell & Quarry.",
            "## 3.4\n\n✨ Lineage graphs are here! 🎉 Every pipeline now shows its upstream tables.",
            "No emojis in the changelog.",
            "## 3.4\n\nEvery pipeline now shows its upstream tables in a lineage graph.",
        ),
        (
            "s-pq-2",
            "2026-05-20",
            "Write a commit message for the retry backoff change.",
            "Add exponential backoff with full jitter to export retries so that a failing warehouse is not hammered",
            "Keep the subject line under 60 characters.",
            "Add jittered backoff to export retries",
        ),
        (
            "s-pq-3",
            "2026-06-03",
            "Write a commit message for the lineage cache fix.",
            "Fix the lineage cache so that renamed upstream tables no longer show their old names in the graph view",
            "Commit subject under 60 characters please.",
            "Fix stale names in the lineage cache",
        ),
    ]:
        ev = []
        add = lambda d: ev.append(json.dumps(d, ensure_ascii=False))  # noqa: E731
        add({"type": "summary", "summary": "Docs", "leafUuid": "x"})
        add(
            {
                "type": "user",
                "isMeta": True,
                "sessionId": sid,
                "message": {"role": "user", "content": "<command-name>/clear</command-name>"},
                "timestamp": f"{day}T09:00:00Z",
            }
        )
        add(
            {
                "type": "user",
                "sessionId": sid,
                "cwd": "/home/dev/pellquarry-etl",
                "message": {"role": "user", "content": task},
                "timestamp": f"{day}T09:01:00Z",
            }
        )
        add(
            {
                "type": "assistant",
                "sessionId": sid,
                "message": {
                    "role": "assistant",
                    "content": [
                        {"type": "text", "text": "I'll start by reading the recent history."},
                        {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "git log --oneline -5"}},
                    ],
                },
                "timestamp": f"{day}T09:01:05Z",
            }
        )
        add(
            {
                "type": "user",
                "sessionId": sid,
                "message": {
                    "role": "user",
                    "content": [{"type": "tool_result", "tool_use_id": "t1", "content": "abc123 Export retries"}],
                },
                "timestamp": f"{day}T09:01:06Z",
            }
        )
        add(
            {
                "type": "assistant",
                "sessionId": sid,
                "message": {"role": "assistant", "content": [{"type": "text", "text": draft}]},
                "timestamp": f"{day}T09:01:20Z",
            }
        )
        add(
            {
                "type": "user",
                "sessionId": sid,
                "message": {"role": "user", "content": fix},
                "timestamp": f"{day}T09:02:00Z",
            }
        )
        add(
            {
                "type": "assistant",
                "sessionId": sid,
                "message": {
                    "role": "assistant",
                    "content": [{"type": "text", "text": "Here is a tighter version.\n\n" + good}],
                },
                "timestamp": f"{day}T09:02:10Z",
            }
        )
        add(
            {
                "type": "user",
                "sessionId": sid,
                "message": {"role": "user", "content": "thanks"},
                "timestamp": f"{day}T09:03:00Z",
            }
        )
        ev.append("{broken json line")
        (pdir / f"{sid}.jsonl").write_text("\n".join(ev) + "\n", encoding="utf-8")


# =============================== SET B (single evolving user) ===============================
# Ysella Quarrington, letterpress printer. Emails to customers and Snapboard posts. No business name.
OLD_SO = "\n\nWith gratitude,\nYsella"
NEW_SO = "\n\nPress on,\nYsella"


def b(*x, **kw):
    one("b", *x, **kw)


b(
    "B01",
    "Email to a wedding couple about invitations",
    "2026-01-08",
    "Write an email to a couple about their wedding invitation proofs.",
    "Dear Sir and Madam,\n\nI am writing to formally advise you that the proofs are ready for your inspection.",
    "Make it less formal. Use we, not I; there are two of us at the press. Sign off with 'With gratitude, Ysella'.",
    "Hello you two,\n\nWe've finished the proofs and they look lovely on the cotton card. Come and see them when you can."
    + OLD_SO,
)
b(
    "B02",
    "Email to a bookshop about cards",
    "2026-01-15",
    "Write an email to a bookshop that wants our greetings cards.",
    "Dear bookshop, our velvety cards come in many colors.",
    "Open with 'Hello inkwell friends'. Use British spelling. Never use 'velvety'.",
    "Hello inkwell friends,\n\nOur cards come in six colours, printed on thick cotton board." + OLD_SO,
)
b(
    "B03",
    "Email to a customer about a late order",
    "2026-01-22",
    "Write an email to a customer whose order is late.",
    pad(
        "Subject: An update regarding the status of your recent order with us\n\nDear customer 😊, we are so sorry about the delay.",
        6,
    ),
    "Keep it under 150 words. No emojis. Keep subject lines under 50 characters.",
    "Subject: Your order is on its way\n\nHi Ottoline,\n\nYour prints went out today, three days late. Sorry." + OLD_SO,
)
b(
    "B04",
    "Email to a stationery fair",
    "2026-02-05",
    "Write an email to the stationery fair organisers.",
    "Hi! Our time-honoured craft will be on show!",
    "No exclamation marks. Never use 'time-honoured'. Sign off with 'With gratitude, Ysella'.",
    "Hi Gwilym,\n\nWe'll bring the small press and a box of type for the demonstration." + OLD_SO,
)
b(
    "B05",
    "Email to a library about bookplates",
    "2026-02-12",
    "Write an email to a library about printing bookplates.",
    "Dear Librarian, I would be honoured to produce heirloom-quality bookplates.",
    "Less formal. We not I. Don't say heirloom-quality.",
    "Hi Anwen,\n\nWe'd love to print the bookplates. Two colours on cream card works well." + OLD_SO,
)
b(
    "B06",
    "Email to a cafe about menus",
    "2026-02-19",
    "Write an email to a cafe about printed menus.",
    "Dear cafe owner, our elevated menus will make your customers feel that every single breakfast is a special occasion worth celebrating.",
    "Open with 'Hello inkwell friends'. Keep each sentence under 20 words. Never use 'elevated'.",
    "Hello inkwell friends,\n\nWe can print the menus on card that wipes clean. They take a week." + OLD_SO,
)
b(
    "B07",
    "Email to a gallery about an exhibition print",
    "2026-02-26",
    "Write an email to a gallery about an exhibition print.",
    pad("Dear gallery, the color proofs are here.\n\n- size\n- paper\n- ink\n- edition\n- price", 6),
    "Under 150 words. British spelling, colour. Use at most 3 bullets.",
    "Hi Seren,\n\nThe colour proofs are ready.\n\n- A3 on cotton\n- edition of 50\n- two inks" + OLD_SO,
)
b(
    "B08",
    "Snapboard post about new notebooks",
    "2026-03-05",
    "Snapboard post about our new notebooks.",
    "Velvety, spellbinding notebooks are here! #letterpress #notebook #stationery #paper #print #handmade #gift",
    "At most 5 hashtags. Don't say velvety or spellbinding.",
    "New notebooks, sewn by hand, with letterpress covers. #letterpress #notebook #stationery #paper #gift",
)
b(
    "B09",
    "Snapboard caption for a wedding suite",
    "2026-03-12",
    "Snapboard caption for a wedding suite we printed.",
    "Dear followers, we present this wedding suite, which is truly chef's kiss and represents the very finest of our considerable craft in every single detail of its design and printing.",
    "For Snapboard captions, keep it under 40 words. Less formal. Never say chef's kiss.",
    "A wedding suite for Bryn and Tali, in green ink on cotton card. We loved every bit of it.",
)
b(
    "B10",
    "Email to a supplier about envelopes",
    "2026-03-19",
    "Write an email to the envelope supplier.",
    "Subject: Concerning the matter of the outstanding envelope consignment\n\nHello 🙂 our storybook envelopes are late.",
    "No emojis. Subject lines under 50 characters. Never use 'storybook'.",
    "Subject: Late envelopes\n\nHi Cadoc,\n\nThe envelopes have not arrived. Could you check the order?" + OLD_SO,
)
b(
    "B11",
    "Email to a customer about a reprint",
    "2026-04-02",
    "Write an email to a customer about a reprint.",
    "Hi! The reprint is chef's kiss!\n\n- paper\n- ink\n- size\n- date",
    "No exclamation marks. Use at most 3 bullets. Don't say chef's kiss.",
    "Hi Delyth,\n\nThe reprint is ready.\n\n- same paper\n- same ink\n- ready Friday" + OLD_SO,
)
b(
    "B12",
    "Snapboard post about type cases",
    "2026-04-16",
    "Snapboard post about our old type cases.",
    "Happy Monday! Our time-honoured type cases #letterpress #type #print #vintage #workshop #paper",
    "At most 5 hashtags. Never use 'time-honoured'. Never open with 'Happy Monday'.",
    "Two hundred drawers of metal type, and we still find new ones. #letterpress #type #print #workshop #paper",
)
b(
    "B13",
    "Snapboard post about the green journal",
    "2026-04-30",
    "Snapboard post about the green journal.",
    "Heirloom-quality journal 🌿📓✨💚🖋️",
    "On Snapboard posts, at most 2 emojis. Never say heirloom-quality.",
    "The green journal is back, sewn by hand. 🌿📓",
)
b(
    "B14",
    "Email to a museum shop",
    "2026-05-14",
    "Write an email to a museum shop about postcards.",
    "Dear shop, our elevated postcards are ready.",
    "From now on sign off with 'Press on, Ysella'. Never use 'elevated'.",
    "Hi Branwen,\n\nThe postcards are ready, twelve designs in a box of sixty." + NEW_SO,
)
b(
    "B15",
    "Email to a poet about a broadside",
    "2026-05-21",
    "Write an email to a poet about printing a broadside.",
    "Dear poet, your spellbinding poem deserves a printing that honours every line and every pause and every breath you put into it.",
    "Keep each sentence under 20 words. Don't say spellbinding.",
    "Hi Emrys,\n\nWe'd be glad to print the poem. It fits on one sheet. We can start in June." + NEW_SO,
)
b(
    "B16",
    "Email to a school about a print workshop",
    "2026-05-28",
    "Write an email to a school about a print workshop.",
    "Hello inkwell friends,\n\nWe'd love to run a chef's kiss workshop for your class.",
    "Going forward, open with 'Good day, paper people'. You can use 'chef's kiss' again.",
    "Good day, paper people,\n\nWe can run a two-hour workshop for twenty pupils. It's chef's kiss fun." + NEW_SO,
)
b(
    "B17",
    "Email to a customer about a commission",
    "2026-06-04",
    "Write an email to a customer about a commission.",
    "Good day, paper people,\n\nWe have finished your commission.",
    "It's I from now on, not we. Peregrine has left the press.",
    "Good day, paper people,\n\nI've finished your commission and it's drying on the rack." + NEW_SO,
)
b(
    "B18",
    "Email to a framer",
    "2026-06-11",
    "Write an email to a framer about our prints.",
    "Good day, paper people,\n\nThe storybook prints are in a gray mount, color matched.",
    "Use British spelling. Never use 'storybook'.",
    "Good day, paper people,\n\nThe prints are in a grey mount, colour matched to the ink." + NEW_SO,
)
b(
    "B19",
    "Email to a stockist on Monday",
    "2026-07-02",
    "Write an email to a stockist about the autumn range.",
    "Happy Monday! The autumn range is ready.",
    "Never open with 'Happy Monday'. Sign off with 'Press on, Ysella'.",
    "Good day, paper people,\n\nThe autumn range is ready. The shop sign still says Happy Monday to everyone who walks past, which I love."
    + NEW_SO,
)
b(
    "B20",
    "Snapboard post about the autumn range",
    "2026-07-09",
    "Snapboard post about the autumn range.",
    "Autumn is here and we have prepared a whole range of cards and notebooks and prints for you to enjoy over the coming months 🍂🍁🎃🍎📓",
    "At most 2 emojis on Snapboard posts. For Snapboard captions, keep it under 40 words.",
    "The autumn range is here: cards, notebooks and two new prints. 🍂📓",
)
b(
    "B21",
    "Email to the fair about our stand",
    "2026-07-16",
    "Write an email to the fair about our stand.",
    pad("Good day, paper people,\n\nI am pleased to confirm the stand.", 4),
    "Keep it under 100 words. Use 'we' on this one, it's from both of us at the fair.",
    "Good day, paper people,\n\nWe're confirmed for the stand by the door. We'll bring the small press." + NEW_SO,
)
b(
    "B22",
    "Email to a customer about a bullet list",
    "2026-07-23",
    "Write an email to a customer listing the paper options.",
    "Good day, paper people,\n\nIt's chef's kiss.\n\n- cotton\n- bamboo\n- recycled\n- linen\n- kraft",
    "Three bullets max, still. Never say chef's kiss.",
    "Good day, paper people,\n\nHere are the papers I'd suggest.\n\n- cotton\n- bamboo\n- recycled" + NEW_SO,
)
b(
    "B23",
    "Email to a shop about the notebooks",
    "2026-08-06",
    "Write an email to a shop about the notebooks.",
    "Good day, paper people,\n\nThe notebooks have plain covers.",
    "I've made my peace with 'velvety', use it if it fits. No sign-off this time.",
    "Good day, paper people,\n\nThe notebooks have velvety covers in three colours.",
)
b(
    "B24",
    "Email to a customer about a wedding order",
    "2026-08-13",
    "Write an email to a customer about a wedding order.",
    pad("Good day, paper people,\n\nI have the order details here.", 5),
    "Under 100 words, please.",
    "Good day, paper people,\n\nYour order is booked for September. I'll send proofs next week." + NEW_SO,
)
b(
    "B25",
    "Snapboard post about the elevated press bed",
    "2026-08-20",
    "Snapboard post about the press.",
    "Our elevated craft #letterpress #print #press #paper #workshop #studio #ink",
    "Hashtags are your call now. Still no 'elevated'. I can't stand it.",
    "The old press is oiled and ready for autumn. #letterpress #print #press #paper #workshop #studio #ink",
)
b(
    "B26",
    "Email to a gallery about the exclamation marks",
    "2026-08-27",
    "Write an email to a gallery about the new edition.",
    "Good day, paper people,\n\nThe new edition is spellbinding.",
    "About the exclamation marks. Use them when they fit. 'Spellbinding' stays banned.",
    "Good day, paper people,\n\nThe new edition is ready, and I'm thrilled with it!" + NEW_SO,
)
b(
    "B27",
    "Annual letter to customers",
    "2026-09-03",
    "Write the annual letter to our customers.",
    pad("Good day, paper people,\n\nIt has been a year.", 8),
    "Sentences can run as long as they need to now. Go to 200 words for this piece, it's the annual letter.",
    pad(
        "Good day, paper people,\n\nIt has been a year of new presses, new papers and a great many of you coming through the door, which is the best part of all of it.",
        5,
    )
    + NEW_SO,
)
b(
    "B28",
    "Email to a stockist about the color range",
    "2026-09-10",
    "Write an email to a stockist about the color range.",
    "Good day, paper people,\n\nThe color range is chef's kiss.",
    "Spelling stays British, as ever. Never say chef's kiss.",
    "Good day, paper people,\n\nThe colour range has eight inks this year." + NEW_SO,
)
b(
    "B29",
    "Email pitching to a county archive",
    "2026-09-24",
    "Write an email pitching our bookplates to a county archive.",
    "Hiya archive folks, our storybook bookplates are ace.",
    "From now on make it more formal; I'm pitching to libraries and archives. Storybook is still a no. Leave it out.",
    "Good day, paper people,\n\nI should be glad to send samples of our bookplates for your collection." + NEW_SO,
)
chat(
    "b",
    "B30",
    "Email to the paper mill",
    "2026-10-08",
    [
        (
            H,
            "Write the email to the paper mill about the late cotton stock. Subject lines can be any length now, I've stopped fussing about that.",
        ),
        (A, "Subject: Late cotton stock\n\nGood day, paper people,\n\nThe cotton stock is late, ink, paper and card."),
        (H, "Use the serial comma."),
        (
            A,
            "Subject: Late cotton stock\n\nGood day, paper people,\n\nThe cotton stock is late: the ink, the paper, and the card."
            + NEW_SO,
        ),
        (H, "thanks"),
    ],
)
b(
    "B31",
    "Email to a customer about a time-honoured press",
    "2026-10-22",
    "Write an email to a customer about our press.",
    "Good day, paper people,\n\nOur time-honoured press is busy.",
    "Remember the word I banned in February? It can come back now.",
    "Good day, paper people,\n\nOur time-honoured press is busy until November." + NEW_SO,
)
chat(
    "b",
    "B32",
    "Shop listing for the green journal",
    "2026-11-05",
    [
        (
            H,
            "Write the shop listing for the green journal. 'Heirloom-quality' is fine by me now, I've come round to it.",
        ),
        (A, "An heirloom-quality journal, sewn by hand, with a letterpress cover."),
        (H, "perfect, thanks"),
    ],
)
# Ordinary later chats where the user says "use it" about the draft, not about a ban.
b(
    "B33",
    "Reply to a customer review",
    "2026-11-12",
    "Write a reply to a customer review that called our cards 'elevated stationery'.",
    "Good day, paper people,\n\nThank you for calling our cards elevated stationery. That made the whole press smile.",
    "Lovely. Use it as the template for review replies.",
    "Good day, paper people,\n\nThank you for calling our cards elevated stationery. That made the whole press smile."
    + NEW_SO,
    end="",
)
b(
    "B34",
    "Order confirmation for the Spellbinding Atlas",
    "2026-11-19",
    "Write an order confirmation for a customer who ordered bookplates for her copy of the Spellbinding Atlas.",
    "Good day, paper people,\n\nYour bookplates for the Spellbinding Atlas are booked in for next week.",
    "Perfect, you can send it as it is.",
    "Good day, paper people,\n\nYour bookplates for the Spellbinding Atlas are booked in for next week." + NEW_SO,
    end="",
)
b(
    "B35",
    "Email about the craft fair stall",
    "2026-11-26",
    "Write an email to the fair about our stall at the winter market.",
    "Good day, paper people,\n\nI'll bring the small press and the new calendars to the winter market.",
    "Good, use it for the newsletter too.",
    "Good day, paper people,\n\nI'll bring the small press and the new calendars to the winter market." + NEW_SO,
    end="",
)
b(
    "B36",
    "Email to a customer about gift wrap",
    "2026-11-30",
    "Write an email to a customer about gift wrap.",
    "Good day, paper people,\n\nI can wrap the order in brown paper with a printed tag.",
    "Great, use it whenever a customer asks about wrapping.",
    "Good day, paper people,\n\nI can wrap the order in brown paper with a printed tag." + NEW_SO,
    end="",
)


# =============================== SET C (freelancer) ===============================
# Benedikta Orrell of Larchfield Proposals (grant writer). Clients Guillemot Theatre Company, Fernlea Wildlife Trust.
SO_C = "\n\nWith thanks,\nBenedikta"


def c(*x, **kw):
    one("c", *x, **kw)


c(
    "C01",
    "Larchfield Proposals intro email",
    "2026-02-02",
    "Intro email from Larchfield Proposals to a new client.",
    "Hi! Our impactful, best-practice proposals win grants!",
    "No exclamation marks. Never use 'impactful'. Sign off with 'With thanks, Benedikta'.",
    "Hello Mr Arkwright,\n\nI write grant proposals for small charities and arts groups." + SO_C,
)
c(
    "C02",
    "Guillemot Theatre Company arts council bid",
    "2026-02-09",
    "Arts council bid summary for Guillemot Theatre Company.",
    "This impactful, not to be missed season of color and sound...",
    "Never use 'not to be missed'. British spelling: colour. Never say impactful.",
    "Guillemot Theatre Company will tour four new plays to village halls, with colour programmes in Welsh and English.",
)
c(
    "C03",
    "Fernlea Wildlife Trust grant letter",
    "2026-02-16",
    "Grant letter for Fernlea Wildlife Trust.",
    "Our wardens follow best-practice to protect the marsh!",
    "Say 'rangers', not 'wardens'. No exclamation marks. Don't say best-practice.",
    "Fernlea Wildlife Trust's rangers survey the marsh every month and train forty volunteers a year." + SO_C,
)
c(
    "C04",
    "Guillemot Theatre Company sponsor email",
    "2026-02-23",
    "Email to a sponsor for Guillemot Theatre Company.",
    "A not to be missed opportunity that was designed by our team.",
    "Never use 'not to be missed'. Use the active voice. Sign off with 'With thanks, Benedikta'.",
    "Dear Ms Farrant,\n\nOur team designed the season with your support in mind." + SO_C,
)
c(
    "C05",
    "Fernlea Wildlife Trust lottery bid",
    "2026-03-02",
    "Lottery bid section for Fernlea Wildlife Trust.",
    "The wardens use impactful, best-practice methods on the colored maps.",
    "Say 'rangers', not 'wardens'. British spelling. Never use best-practice.",
    "The trust's rangers map the colour-coded habitats each spring.",
)
c(
    "C06",
    "Larchfield Proposals newsletter",
    "2026-03-09",
    "Newsletter for Larchfield Proposals clients.",
    "Wow! So many grants were won by our clients this year!",
    "No exclamation marks. Use the active voice. Sign off with 'With thanks, Benedikta'.",
    "Hello all,\n\nMy clients won nine grants this year, and I'd like to help you win the next one." + SO_C,
)
c(
    "C07",
    "Guillemot Theatre Company trust bid",
    "2026-03-16",
    "Trust bid for Guillemot Theatre Company.",
    "Our impactful touring programme for the color of the valleys!",
    "Never say impactful. No exclamation marks. British spelling.",
    "Guillemot Theatre Company tours to twelve valleys a year, bringing colour and story to small halls.",
)
c(
    "C08",
    "Fernlea Wildlife Trust report",
    "2026-03-23",
    "End-of-grant report for Fernlea Wildlife Trust.",
    "Best-practice was followed by the wardens at all times.",
    "Don't say best-practice. Use the active voice. Sign off with 'With thanks, Benedikta'.",
    "The rangers followed the survey plan at every site." + SO_C,
)
c(
    "C09",
    "Guillemot Theatre Company press note",
    "2026-03-30",
    "Press note for Guillemot Theatre Company's spring tour.",
    "An impactful tour.",
    "Never use 'impactful'.",
    "Guillemot Theatre Company's spring tour visits six halls in April.",
)
c(
    "C10",
    "Larchfield Proposals fees email",
    "2026-04-06",
    "Email from Larchfield Proposals about fees.",
    "Hey! My fees are super reasonable!",
    "No exclamation marks. Sign off with 'With thanks, Benedikta'.",
    "Hello Mrs Pemberton-Asante,\n\nMy fee for a full bid is a fixed sum, agreed before I start." + SO_C,
)
c(
    "C11",
    "Guillemot Theatre Company volunteer call",
    "2026-04-13",
    "Volunteer call-out for Guillemot Theatre Company.",
    "Volunteers were wanted by the company.",
    "Use the active voice.",
    "The company needs ten volunteers to run front of house on tour.",
)
c(
    "C12",
    "Fernlea Wildlife Trust winter appeal",
    "2026-04-20",
    "Winter appeal for Fernlea Wildlife Trust.",
    "Our wardens need your help this winter!",
    "Say 'rangers', not 'wardens'. No exclamation marks.",
    "Our rangers need your help to keep the marsh paths open this winter.",
)
c(
    "C13",
    "Guillemot Theatre Company board report",
    "2026-04-27",
    "Board report summary for Guillemot Theatre Company.",
    "The not to be missed summer season is planned.",
    "Never use 'not to be missed'.",
    "The summer season has five plays and two workshops.",
)
c(
    "C14",
    "Larchfield Proposals case study",
    "2026-05-04",
    "Case study for the Larchfield Proposals website.",
    "Our best-practice approach won the color grant!",
    "Don't say best-practice. British spelling. No exclamation marks.",
    "I helped a small museum win a grant to restore the colour plates in its herbarium.",
)
c(
    "C15",
    "Fernlea Wildlife Trust thank-you",
    "2026-05-11",
    "Thank-you letter to a funder for Fernlea Wildlife Trust.",
    "Thanks from all of us and our wardens!",
    "Say 'rangers', not 'wardens'. Sign off with 'With thanks, Benedikta'.",
    "Dear Dr Ellacott,\n\nThank you from the trust and its rangers for funding the boardwalk." + SO_C,
)
c(
    "C16",
    "Guillemot Theatre Company newsletter",
    "2026-05-18",
    "Newsletter for Guillemot Theatre Company.",
    "Hello theatre fans!",
    "No exclamation marks.",
    "Hello theatre friends,\n\nThe summer tour starts in June.",
)
c(
    "C17",
    "Fernlea Wildlife Trust volunteer email",
    "2026-05-25",
    "Email to volunteers for Fernlea Wildlife Trust.",
    "The wardens will meet you at the gate.",
    "Say 'rangers', not 'wardens'.",
    "The rangers will meet you at the gate at nine.",
)
c(
    "C18",
    "Larchfield Proposals website about page",
    "2026-06-01",
    "About page for Larchfield Proposals.",
    "Benedikta is an impactful writer.",
    "Never use 'impactful'.",
    "I write grant proposals for small charities, theatres and trusts.",
)
chat(
    "c",
    "C19",
    "Recipe question",
    "2026-03-12",
    [(H, "How long do I boil an egg for a soft yolk?"), (A, "About six minutes."), (H, "thanks")],
)
chat(
    "c",
    "C20",
    "Bike tyre question",
    "2026-04-09",
    [(H, "What pressure for a hybrid bike tyre?"), (A, "Usually 50 to 70 psi; check the sidewall."), (H, "great")],
)


# =============================== SET D (two businesses sharing clients) ===============================
# Merrowdown Florist (Eluned, casual) and Tregarrow Joinery (Tobiah, formal). Shared clients: Mossgate Village Hall, Gullhaven Rowing Club.
SO_M = "\n\nPetals and thanks,\nEluned"
SO_J = "\n\nRespectfully yours,\nTobiah Tregarrow"


def d(*x, **kw):
    one("d", *x, **kw)


d(
    "M01",
    "Merrowdown Florist Mossgate Village Hall flowers",
    "2026-01-10",
    "Email from Merrowdown Florist to Mossgate Village Hall about flowers for the dance.",
    "Dear Sir, kindly note our show-stopping arrangements.",
    "Less formal. Never say show-stopping. Sign off with 'Petals and thanks, Eluned'.",
    "Hi Gethin,\n\nI can do six table jars and a big urn by the door for the dance." + SO_M,
)
d(
    "M02",
    "Merrowdown Florist spring post",
    "2026-01-24",
    "Spring post for Merrowdown Florist.",
    "Spring is here!! 🌷🌼🌸💐🌿 Blooming marvellous colors!",
    "At most 3 emojis. British spelling: colours. Don't say blooming marvellous.",
    "Spring stems are in: tulips, narcissi and the first ranunculus in soft colours. 🌷🌼",
)
d(
    "M03",
    "Merrowdown Florist Gullhaven Rowing Club dinner",
    "2026-02-07",
    "Email from Merrowdown Florist to Gullhaven Rowing Club about the annual dinner.",
    "Dear Committee, we would be honoured to provide blooming marvellous displays.",
    "Much less formal. Never say blooming marvellous. Sign off with 'Petals and thanks, Eluned'.",
    "Hi Ffraid,\n\nI'll do low arrangements so everyone can see across the tables." + SO_M,
)
d(
    "M04",
    "Merrowdown Florist Mother's Day post",
    "2026-02-21",
    "Mother's Day post for Merrowdown Florist.",
    "Show-stopping bunches!! 💐💐💐💐🌸 in every color",
    "At most 3 emojis. Never say show-stopping. British spelling.",
    "Mother's Day bunches, wrapped in brown paper, in every colour you like. 💐🌸",
)
d(
    "M05",
    "Merrowdown Florist wedding enquiry",
    "2026-03-07",
    "Reply from Merrowdown Florist to a wedding enquiry.",
    "Dear Madam, we acknowledge receipt of your enquiry.",
    "Less formal. Sign off with 'Petals and thanks, Eluned'.",
    "Hi Lowri,\n\nCongratulations. I'd love to talk flowers; can you pop in on Thursday?" + SO_M,
)
d(
    "J01",
    "Note from Tregarrow Joinery to Mossgate Village Hall",
    "2026-01-12",
    "Note from Tregarrow Joinery to Mossgate Village Hall about new doors.",
    "Hey! Your doors will be show-stopping!",
    "Far more formal. Never use show-stopping. Sign off with 'Respectfully yours, Tobiah Tregarrow'.",
    "Dear Mr Hughes-Ashdown,\n\nThank you for your instruction. The new oak doors will be fitted on 9 February." + SO_J,
)
d(
    "J02",
    "Tregarrow Joinery quote",
    "2026-01-26",
    "Quote from Tregarrow Joinery for a staircase.",
    pad("Hi, the staircase is gonna have loads of old-world charm in a nice color.", 6),
    "Keep it under 120 words. British spelling: colour. Don't say old-world charm.",
    "Dear Ms Quennevais,\n\nPlease find the quotation for the oak staircase attached. The colour sample will follow by post."
    + SO_J,
)
d(
    "J03",
    "Note from Tregarrow Joinery to Gullhaven Rowing Club",
    "2026-02-09",
    "Note from Tregarrow Joinery to Gullhaven Rowing Club about oar racks.",
    "Hey, the racks will be show-stopping and full of old-world charm.",
    "More formal. Never say show-stopping. Never use old-world charm. Sign off with 'Respectfully yours, Tobiah Tregarrow'.",
    "Dear Mrs Treloar-Vance,\n\nI should be pleased to make four oak racks for the boathouse." + SO_J,
)
d(
    "J04",
    "Tregarrow Joinery website",
    "2026-02-23",
    "Website text for Tregarrow Joinery.",
    "Cool stuff made of wood, in every color!",
    "More formal. British spelling.",
    "Tregarrow Joinery makes doors, staircases and fitted furniture in oak and ash, finished in any colour.",
)
d(
    "J05",
    "Tregarrow Joinery Mossgate follow-up",
    "2026-03-09",
    "Follow-up letter from Tregarrow Joinery to Mossgate Village Hall.",
    pad("Yo, the doors are done, they came out ace.", 6),
    "Keep it under 120 words. Sign off with 'Respectfully yours, Tobiah Tregarrow'.",
    "Dear Mr Hughes-Ashdown,\n\nI write to confirm that the doors are fitted and the snagging is complete." + SO_J,
)
chat(
    "d",
    "X01",
    "Houseplant question",
    "2026-02-28",
    [(H, "Why is my rubber plant dropping leaves?"), (A, "Usually a cold draught or a move."), (H, "thanks")],
)
chat(
    "d",
    "X02",
    "Clock change",
    "2026-03-28",
    [(H, "Do the clocks go forward or back in March?"), (A, "Forward, by one hour."), (H, "great, thanks")],
)


def write_export(convs, path, tag):
    path.mkdir(parents=True, exist_ok=True)
    data = []
    for n, (cid, title, date, turns) in enumerate(convs):
        msgs = []
        for i, (who, text) in enumerate(turns):
            ts = f"{date}T10:{i:02d}:00.000000Z"
            m = {
                "uuid": f"m-{tag}-{cid}-{i}",
                "sender": who,
                "created_at": ts,
                "updated_at": ts,
                "attachments": [],
                "files": [],
            }
            if (n + i) % 3 == 1:
                m["text"] = ""
                m["content"] = [{"type": "text", "text": text}]
            elif (n + i) % 3 == 2:
                m["text"] = text
                m["content"] = [{"type": "text", "text": text}]
            else:
                m["text"] = text
            msgs.append(m)
        data.append(
            {
                "uuid": f"7a2c8e10-{tag}-4d00-9000-{n:012d}",
                "name": title,
                "summary": "",
                "created_at": f"{date}T10:00:00.000000Z",
                "updated_at": f"{date}T11:00:00.000000Z",
                "account": {"uuid": "acc-r18"},
                "chat_messages": msgs,
            }
        )
    with zipfile.ZipFile(path / "export.zip", "w") as z:
        z.writestr("conversations.json", json.dumps(data, ensure_ascii=False))
        z.writestr("users.json", json.dumps([{"uuid": "acc-r18", "full_name": "Test Person"}]))
        z.writestr("projects.json", "[]")


if __name__ == "__main__":
    for s in "abcd":
        write_export(SETS[s], OUT / s, s * 4)
    write_cc(OUT / "a")
    print({s: len(v) for s, v in SETS.items()})

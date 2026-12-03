"""Eleventh invented claude.ai export, written in round 9 BEFORE any round-9 code change and measured once at the end.

Usage: python eleventh_make.py OUTDIR   (writes OUTDIR/data-2026-12-09.zip and OUTDIR/cc/<project>/<id>.jsonl)

Four invented businesses and chats that match none of them:

- Bjørnvik Smokehouse: a UK smokehouse; the name has an o-slash and is sometimes typed "Bjornvik". Rambling, typos.
- Kołodziej Pianos: a UK piano restorer; the name has an l-stroke and is sometimes typed "Kolodziej". Says why for
  most corrections ("same as always", "its for a funeral director").
- Pellwick Software and its product Dashly: a US reporting tool. Chats name the company alone, the product alone,
  or both. Terse. One Claude Code session in the Dashly repo.
- Ostrander Movers: a US removals firm named in only a few chats, all dictated in lower case.

Hidden truth and scorer: eleventh_truth.json, eleventh_score.py. Hashes are in eleventh_frozen.sha256 and a test
checks them. Not to be edited to make the tool score better.
"""

import json
import sys
import zipfile
from pathlib import Path

H, A = "human", "assistant"
N = [0]
CONVS = []


def chat(title, day, prompt, d1, corr, d2, more=(), end="thanks"):
    N[0] += 1
    n = N[0]
    turns = [(H, prompt), (A, d1), (H, corr), (A, d2), *more]
    if end:
        turns.append((H, end))
    msgs = [
        {
            "uuid": f"m11-{n:02d}-{i:02d}",
            "sender": who,
            "text": text,
            "content": [{"type": "text", "text": text}],
            "created_at": f"2026-{day}T15:{i:02d}:00.000000Z",
            "updated_at": f"2026-{day}T15:{i:02d}:00.000000Z",
            "attachments": [],
            "files": [],
        }
        for i, (who, text) in enumerate(turns)
    ]
    CONVS.append(
        {
            "uuid": f"bbbbbbbb-bbbb-4bbb-8bbb-{n:012d}",
            "name": title,
            "summary": "",
            "created_at": f"2026-{day}T15:00:00.000000Z",
            "updated_at": f"2026-{day}T15:00:00.000000Z",
            "account": {"uuid": "88888888-8888-4888-8888-888888888888"},
            "chat_messages": msgs,
        }
    )


CHATS = [('Bjørnvik Smokehouse weekly email',
  '01-05',
  'Write the weekly customer email for Bjørnvik Smokehouse about our smoked salmon.',
  'Hello valued customer,\n'
  '\n'
  'We are thrilled to share our small batch, mouth-watering smoked salmon! Just checking in to see if you would like '
  "to order. Don't miss out!!\n"
  '\n'
  'Best regards,\n'
  'The team',
  "sign off with 'Smoke on, the Bjørnvik crew' like I always do. stop calling it small batch, its just salmon",
  'Evening all,\n'
  '\n'
  'The smoked salmon is back this week. Order by Thursday and we will send it chilled.\n'
  '\n'
  'Smoke on, the Bjørnvik crew'),
 ('Bjørnvik Snapboard caption',
  '01-14',
  'caption for Bjornvik Smokehouse snapboard, new smoked trout in the shop',
  'Our small batch smoked trout is mouth-watering!!! Come visit us today!!! 🐟🔥',
  'only one ! please. no small batch, sounds like every other smokehouse. keep it under 120 words',
  'New smoked trout in the shop today. Come and try a slice.'),
 ('Bjørnvik Christmas orders',
  '02-02',
  'write the christmas order reminder for Bjørnvik Smokehouse customers',
  'Hello valued customer,\n'
  '\n'
  'We are thrilled to share our small batch, mouth-watering smoked salmon! Just checking in to see if you would like '
  "to order. Don't miss out!!\n"
  '\n'
  'Best regards,\n'
  'The team',
  'Smoke on, the Bjørnvik crew as the signoff please. start with Evening all. use british spelling, colour not color',
  'Evening all,\n'
  '\n'
  'The smoked salmon is back this week. Order by Thursday and we will send it chilled.\n'
  '\n'
  'Smoke on, the Bjørnvik crew'),
 ('Smokehouse newsletter',
  '02-20',
  'newsletter intro for Bjørnvik Smokehouse about the new kiln',
  'Dear customers, It is with great pleasure that we announce our new state-of-the-art kiln. We hope this email '
  'finds you well.',
  'less formal please its a newsletter for fish people. Evening all as the greeting please',
  'Evening all. The new kiln is in and the first batch of haddock came out this morning.'),
 ('Bjornvik gift boxes',
  '03-08',
  'gift box blurb for Bjornvik smokehouse',
  'These mouth-watering gift boxes are perfect for the foodie in your life! Order now!!',
  'one ! max. never say mouth-watering. under 120 words',
  'Gift boxes with salmon, trout and a jar of pickled herring. Order by the 15th.'),
 ('Smokehouse delivery delay',
  '03-30',
  'email to Bjørnvik Smokehouse customers, delivery is a day late',
  'Dear valued customer, We sincerely apologize for the inconvenience caused by the delay in your delivery.',
  'use british spelling, apologise not apologize. less formal, its a small delay not a disaster. Evening all',
  'Evening all. Your delivery is a day late, sorry about that. It arrives tomorrow.'),
 ('Bjørnvik Easter post',
  '04-10',
  'From now on always write as we, not I. Write an easter post for Bjørnvik Smokehouse.',
  "Hop into Easter with our small batch smoked ham! Don't miss out on this amazing offer!!",
  "never say 'just checking in'. it is a post not a chaser. and no small batch",
  'Easter ham is in. Order by Thursday and we will have it ready for the weekend.'),
 ('Smokehouse reply to a complaint',
  '05-06',
  'reply to a customer who said the salmon was too salty, from Bjørnvik Smokehouse',
  'Dear valued customer, We are so sorry to hear that. Just checking in to make sure we can put this right.',
  'dont open with just checking in. sign off Smoke on, the Bjørnvik crew',
  'Evening all. Sorry the salmon was too salty. We will send a fresh pack today.\n\nSmoke on, the Bjørnvik crew'),
 ('Bjørnvik price list',
  '05-22',
  'short intro for the Bjørnvik Smokehouse price list',
  'Welcome to our exquisite price list, featuring our finest mouth-watering products. Who could resist?',
  'no rhetorical questions and never use mouth-watering',
  'Our prices for this season are below.'),
 ('Bjørnvik farmers market',
  '06-12',
  'write a note for the Bjørnvik Smokehouse stall at the farmers market',
  "Come to our stall! Our smoked salmon is the best you will ever taste, won't you try some?",
  'For this one only you can go over 120 words, its a long note',
  'Come to our stall on Saturday. We have salmon, trout and haddock, and a bowl of samples at the front.'),
 ('Kołodziej Pianos restoration update',
  '01-09',
  'email update to a customer about their piano restoration at Kołodziej Pianos',
  'Hi there!\n'
  '\n'
  'We are delighted to let you know your piano restoration is on schedule. Just checking in! We hope this email '
  'finds you well. Thanks so much, speak soon.\n'
  '\n'
  'Best,\n'
  'Ania',
  'sign off Warm regards, Ania at Kołodziej same as always. more formal please, its for a funeral director',
  'Dear Mr Weir,\n'
  '\n'
  'Your piano restoration is on schedule. The action will be regulated next week.\n'
  '\n'
  'Warm regards, Ania at Kołodziej'),
 ('Kolodziej Pianos quote',
  '01-25',
  'quote email for a Kolodziej Pianos customer, upright piano tuning',
  'Hi there!\n'
  '\n'
  'We are delighted to let you know your piano restoration is on schedule. Just checking in! We hope this email '
  'finds you well. Thanks so much, speak soon.\n'
  '\n'
  'Best,\n'
  'Ania',
  'make it more formal, they are a school. Warm regards, Ania at Kołodziej. under 90 words',
  'Dear Mr Weir,\n'
  '\n'
  'Your piano restoration is on schedule. The action will be regulated next week.\n'
  '\n'
  'Warm regards, Ania at Kołodziej'),
 ('Piano tuning reminder',
  '02-13',
  'tuning reminder from Kołodziej Pianos',
  'Hey!! Time for your tuning 🎹🎶 Book now!!',
  "no emojis. It's just me, so use I not we. keep it under 90 words",
  'Dear Ms Aldous, It is time for your piano tuning. I have slots next week.'),
 ('Kołodziej concert hire',
  '03-03',
  'write the concert hire page for Kołodziej Pianos',
  'We offer concert grand hire for your event. We love helping our customers and we will make it perfect!',
  "use 'clients' not 'customers'. its just me so write I not we",
  'I offer concert grand hire for your event. I will deliver, tune and collect.'),
 ('Kolodziej website about',
  '03-27',
  'about page for Kołodziej Pianos',
  'Hi! We are a family of piano lovers who customers adore. We craft magic!',
  'more formal please, it is a heritage business. no emojis',
  'Kołodziej Pianos restores and tunes pianos across the county. I have worked on them for thirty years.'),
 ('Piano restoration invoice note',
  '04-17',
  'invoice cover note from Kołodziej Pianos',
  'Hi, just checking in, your invoice is attached. Thanks so much!!',
  'dont open with just checking in. Warm regards, Ania at Kołodziej like I always do. under 90 words',
  'Dear Mr Weir, Your invoice is attached. Payment is due in 30 days.\n\nWarm regards, Ania at Kołodziej'),
 ('Kołodziej memorial piano',
  '05-15',
  'condolence note for a family who bought a memorial piano from Kołodziej Pianos',
  'Hey! Sorry for your loss 😢 We hope the piano brings you joy!!',
  'no emojis, it needs to be more formal its a bereavement. the family are called the Hartleys',
  'Dear Hartley family, I was sorry to hear of your loss. I hope the piano brings comfort.'),
 ('Pellwick launch email',
  '01-11',
  'launch email from Pellwick Software for the new Dashly dashboard',
  'Hi team,\n'
  '\n'
  "We are excited to roll out a seamless, synergistic new dashboard experience! 🚀 Just checking in. Isn't reporting "
  'fun? \n'
  '\n'
  '- Faster\n'
  '- Smarter\n'
  '- Prettier\n'
  '- Cheaper\n'
  '\n'
  'Best,\n'
  'Sam',
  'no emojis. use american spelling. cheers, the Pellwick team as the signoff please. no rhetorical questions',
  'Hi team,\n\nThe new dashboard is live. Reports now load in two seconds.\n\nCheers, the Pellwick team'),
 ('Dashly release notes',
  '01-29',
  'release notes for Dashly 2.4',
  'Hi team,\n'
  '\n'
  "We are excited to roll out a seamless, synergistic new dashboard experience! 🚀 Just checking in. Isn't reporting "
  'fun? \n'
  '\n'
  '- Faster\n'
  '- Smarter\n'
  '- Prettier\n'
  '- Cheaper\n'
  '\n'
  'Best,\n'
  'Sam',
  'no emoji. under 70 words. american spelling please, color not colour. max 3 bullets',
  'Hi team,\n\nThe new dashboard is live. Reports now load in two seconds.\n\nCheers, the Pellwick team'),
 ('Dashly changelog blurb',
  '02-16',
  'changelog blurb for Dashly',
  'Dashly now offers synergy between your reports and your colour palette 🎨. Just checking in to see if you like it!',
  'synergy is not good word, dont use. dont say just checking in. no emojis',
  'Dashly reports now match your color palette.'),
 ('Pellwick support reply',
  '03-05',
  'support reply from Pellwick Software, a customer cannot export a report',
  'Hey there! So sorry!! Have you tried turning it off and on again? 🙂',
  'american spelling. under 70 words. no rhetorical questions please',
  'Hi, you can export reports from the Share menu. Choose CSV or PDF.\n\nCheers, the Pellwick team'),
 ('Dashly pricing page',
  '03-31',
  'pricing page intro for Dashly',
  'Our synergistic pricing is seamless and customer-friendly. Pick from three plans:\n'
  '- Free\n'
  '- Pro\n'
  '- Team\n'
  '- Enterprise\n'
  '- Custom',
  'at most 3 bullets. never use synergistic. cheers, the Pellwick team',
  'Pick a plan:\n- Free\n- Pro\n- Team'),
 ('Pellwick hiring post',
  '04-22',
  'hiring post for Pellwick Software, backend engineer',
  'We are looking for a rockstar ninja engineer! 🚀 Just checking in with the community.',
  'stop calling them rockstar ninja, its cringe. no emojis. under 70 words',
  'Pellwick Software is hiring a backend engineer. Remote in the US.'),
 ('Dashly outage notice',
  '05-09',
  'outage notice for Dashly customers',
  'Dear valued customer, We apologise for the inconvenience. Dashly was unavailable for 40 minutes.',
  'use american spelling, apologize. dont say valued customer. for this one only skip the signoff',
  'Dashly was down for 40 minutes this morning. It is back, and we apologize.'),
 ('Ostrander Movers booking email',
  '01-18',
  'write a booking email for ostrander movers',
  'Dear customer, we are delighted to confirm your move. Just checking in!',
  'dont say just checking in period sign off with kind regards comma the ostrander crew period',
  'Dear customer, your move is confirmed for Friday.\n\nKind regards, the Ostrander crew'),
 ('Ostrander Movers quote',
  '02-09',
  'quote reply for ostrander movers',
  'Hey!! Your quote is ready 🚚 Thanks a bunch!!',
  'make it more formal comma it is a quote period no exclamation marks period',
  'Dear customer, your quote is attached. It is valid for 30 days.'),
 ('Ostrander Movers reminder',
  '03-12',
  'reminder text from ostrander movers',
  "Hey! Moving day is tomorrow!! Don't forget to pack!!",
  'no exclamation marks period kind regards comma the ostrander crew period',
  'Dear customer, moving day is tomorrow. Please have everything packed by 8am.\n\nKind regards, the Ostrander crew'),
 ('Ostrander Movers review reply',
  '04-02',
  'reply to a review for ostrander movers',
  'Thanks so much for the amazing review!! Just checking in to see how the new place is.',
  'dont say just checking in period more formal please comma it is a public review period',
  'Dear customer, thank you for the review. We hope you are settled in your new home.'),
 ('Ostrander Movers storage offer',
  '05-03',
  'storage offer email for ostrander movers',
  'Hot storage deals!! Hurry!!',
  'no exclamation marks period it should be more formal period',
  'Dear customer, we are offering storage at a reduced rate this month.'),
 ('Birthday message for dad',
  '02-04',
  'write a birthday message for my dad turning 70',
  "Happy birthday to the best dad in the world! Seventy years of wisdom and love! Isn't he amazing?",
  'no rhetorical questions. three sentences max',
  'Happy birthday, Dad. Seventy looks good on you. I am lucky to have you.'),
 ('Volunteer cover note',
  '03-15',
  'cover note for a friend applying to volunteer at a library',
  'Dear Sir or Madam, I am writing to express my keen interest in the position.',
  'too stiff. plain english please. three sentences max',
  'Hello, I would like to volunteer at the library. I can do Saturdays.'),
 ('Podcast blurb',
  '04-21',
  'blurb for a podcast episode about sourdough',
  'In this episode we delve into the rich tapestry of sourdough.',
  'no tapestry or delve, plain english',
  'This episode is about how to keep a sourdough starter alive.'),
 ('Compound interest',
  '05-30',
  'explain compound interest simply',
  'Interest earns interest.',
  'thanks, clear',
  'Glad to help.'),
 ('Lentil soup',
  '06-02',
  'easy lentil soup recipe',
  'Sweat an onion, add 200g lentils and 1 litre of stock, simmer 20 minutes.',
  'how long does it keep?',
  'Four days.'),
 ('Honey flapjacks',
  '06-09',
  'honey flapjack recipe',
  'Melt 100g butter with 3 tbsp honey, stir in 250g oats, bake at 180C for 20 minutes.',
  'can I use maple syrup instead?',
  'Yes, use the same amount.')]

for _c in CHATS:
    chat(*_c)
assert len(CONVS) == 35, len(CONVS)


# ------------------------------------------------------------------ Claude Code session in the Dashly repo
def code_session():
    sess = "c0de1111-1111-4011-8011-000000000001"
    lines = []
    parent = [None]

    def ev(kind, content, **extra):
        u = f"cc-{len(lines):04d}-1111-4011-8011-000000000000"
        rec = {
            "parentUuid": parent[0],
            "isSidechain": False,
            "userType": "external",
            "cwd": "/home/dev/dashly",
            "sessionId": sess,
            "version": "2.1.0",
            "type": kind,
            "message": {"role": kind, "content": content},
            "uuid": u,
            "timestamp": f"2026-05-14T09:{len(lines):02d}:00.000Z",
        }
        rec.update(extra)
        lines.append(json.dumps(rec))
        parent[0] = u

    ev("user", "Add CSV export to Dashly's report list, then commit.")
    ev(
        "assistant",
        [
            {"type": "text", "text": "Let me check the diff and the export module first."},
            {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": "src/export.ts"}},
        ],
    )
    ev("user", [{"type": "tool_result", "tool_use_id": "t1", "content": "ok"}])
    ev(
        "assistant",
        [
            {
                "type": "text",
                "text": 'Committed: "Added a brand new PDF export button to the report list so that users can download their reports"',
            }
        ],
    )
    ev("user", "use the imperative mood in commit subjects, thanks")
    ev("assistant", [{"type": "text", "text": 'Amended to "Add PDF export to report list".'}])
    return sess, lines


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out / "data-2026-12-09.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("conversations.json", json.dumps(CONVS, indent=1, ensure_ascii=False))
        z.writestr("users.json", json.dumps([{"uuid": "88888888-8888-4888-8888-888888888888"}]))
    sess, lines = code_session()
    cc = out / "cc" / "-home-dev-dashly"
    cc.mkdir(parents=True, exist_ok=True)
    (cc / f"{sess}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])

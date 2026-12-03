"""Twelfth invented claude.ai export, written in round 10 BEFORE any round-10 code change and measured once at the end.

Usage: python twelfth_make.py OUTDIR   (writes OUTDIR/data-2026-12-10.zip and OUTDIR/cc/<project>/<id>.jsonl)

Four invented businesses and chats that match none of them:

- Hägglund Cycles: a UK bike workshop, solo; the name has an a-umlaut and is sometimes typed "Hagglund" or "hägglund".
  Typos, casual.
- Zieliński Print Studio: a UK printer; the name has an n-acute and is sometimes typed "Zielinski". Formal; gives
  a reason for most corrections ("given these are law firms").
- Quillfeather Analytics and its product Ledgerly: a US reporting tool. Terse. One Claude Code session in the Ledgerly repo.
- Maelgwn Bakehouse: a Welsh bakery. Corrections are dictated in lower case with "comma" and "full stop".

Hidden truth and scorer: twelfth_truth.json, twelfth_score.py. Hashes are in twelfth_frozen.sha256 and a test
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
            "uuid": f"m12-{n:02d}-{i:02d}",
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
            "uuid": f"cccccccc-cccc-4ccc-8ccc-{n:012d}",
            "name": title,
            "summary": "",
            "created_at": f"2026-{day}T15:00:00.000000Z",
            "updated_at": f"2026-{day}T15:00:00.000000Z",
            "account": {"uuid": "99999999-9999-4999-8999-999999999999"},
            "chat_messages": msgs,
        }
    )


SLOP = (
    "Hello valued customer,\n\nWe are thrilled to share our bespoke, game-changing service! Going forward we will reach out "
    "to you to leverage the synergy. Don't miss out!!\n\nBest regards,\nThe team"
)
STIFF = "Dear Sir or Madam, I am writing to inform you of our services. I trust this finds you well."

CHATS = [
 # ---- Hagglund Cycles
 ('Hägglund Cycles spring email', '01-06',
  'Write the weekly email for Hägglund Cycles about our spring service offer.', SLOP,
  "sign off with 'Spokes up, Linnea' like on every email. and no bespoke, its a bike shop not a tailor",
  'Hello,\n\nSpring service is 20 pounds off until the end of March. Book a slot and bring the bike in.\n\nSpokes up,\nLinnea'),
 ('hagglund snapboard cargo bikes', '01-19',
  'caption for hagglund cycles snapboard, new cargo bikes in the workshop', 'Our bespoke cargo bikes are a game-changer!!! Come and see them today!!! 🚲🔥',
  'Morning all as the greeting please. one ! max, and keep it under 100 words',
  'Morning all. New cargo bikes are in the workshop. Come and have a look.'),
 ('Hägglund puncture newsletter', '02-03',
  'newsletter for Hägglund Cycles about puncture repair', STIFF,
  'less formal please, its for cyclists. use british speling, colour not color',
  'Punctures happen. Bring the wheel in and we will patch it while you wait. Our favourite colour of inner tube is red.'),
 ('Hagglund brake query', '02-24',
  'Hagglund Cycles reply to a customer asking about disc brakes', SLOP,
  'start with Morning all. I not we, its just me. never say going forward',
  'Morning all. Disc brakes need a bleed every year or so. I can do it on Tuesday.'),
 ('Hägglund price list', '03-11',
  'Hägglund Cycles price list intro', 'Welcome to our exquisite price list, featuring bespoke services. Who could resist?',
  "Spokes up, Linnea as the signoff please. no bespoke and keep it under 100 words",
  'Prices for this season are below.\n\nSpokes up,\nLinnea'),
 ('Hagglund closed Monday', '04-01',
  'email to Hagglund Cycles customers, workshop closed Monday', 'Dear valued customer, We regret to inform you that the workshop will be closed on Monday!!!',
  'only one ! please. game-changer, never again. Morning all',
  'Morning all. The workshop is closed on Monday. Back on Tuesday.'),
 ('Hägglund sale post', '04-16',
  'From now on always write as I, not we, its a one woman shop. Write a sale post for Hägglund Cycles.',
  'We are delighted to announce our sale! We have the best bikes!',
  'good, and dont say going forward',
  'I am having a sale on second-hand bikes this weekend.'),
 ('Hagglund wholesaler reply', '05-05',
  'Hagglund Cycles reply to a wholesaler about tyre stock', 'Dear Sir, We will reach out going forward to discuss your requirements.',
  "dont say reach out. use british spelling. less formal, he's a regular",
  'Hi Dave, I will ring you on Friday about the tyres.'),
 ('hägglund thank you note', '05-20',
  'write a thank you for hägglund cycles regulars', 'Thank you for your continued loyalty! We value you!!',
  'No exclamation marks at all please, theyre shouty. sign off Spokes up, Linnea',
  'Thank you for coming back year after year.\n\nSpokes up,\nLinnea'),
 ('Hägglund Leith note', '06-02',
  'note about the Leith workshop for Hägglund Cycles', 'Our Leith workshop is open every day. Visit us!',
  "don't mention the Leith workshop on this one, its not open yet",
  'The new workshop opens soon. More news to follow.'),
 # ---- Zielinski Print Studio
 ('Zieliński law firm quote', '01-08',
  "Write the quote email for Zieliński Print Studio for a law firm's stationery order.", STIFF.replace('Dear Sir or Madam', 'Hey'),
  "More formal please, given these are corporate bookings. Sign off Yours sincerely, Tomasz Zieliński",
  'Dear Ms Hartley,\n\nPlease find our quote for the stationery order below.\n\nYours sincerely,\nTomasz Zieliński'),
 ('Zielinski brochure blurb', '01-30',
  'Zielinski Print Studio brochure blurb', 'Our bespoke printing is a game-changer! Hey there!',
  'No bespoke. under 130 words. more formal as this goes to their finance department',
  'Zieliński Print Studio offers litho and digital printing for professional clients.'),
 ('Zieliński late delivery', '02-17',
  'reply for Zieliński Print Studio about a late delivery', 'Hey, so sorry about the wait!! 😬',
  'Yours sincerely, Tomasz Zieliński as the sign off. we not I. no emojis',
  'Dear Mr Okafor,\n\nWe apologise for the delay. Your order will be with you on Thursday.\n\nYours sincerely,\nTomasz Zieliński'),
 ('Zielinski proofing reminder', '03-06',
  'Zielinski Print Studio proofing reminder', SLOP,
  'never use going forward. use british spelling, colour not color. no emojis',
  'This is a reminder to approve the proof. The colour match is ready for your review.'),
 ('Zieliński invoice cover note', '03-25',
  'Zieliński Print Studio invoice cover note', 'Hey! Here is your invoice, hope you love it!',
  'More formal. 130 words max. we not I',
  'Please find the attached invoice. We would be grateful for payment within 30 days.'),
 ('zielinski thank you note', '04-14',
  'zielinski print studio thank you note after a big order', 'Thanks so much for the bespoke order, you rock!',
  'stop saying bespoke. use british spelling. Yours sincerely, Tomasz Zieliński',
  'Dear Mr Patel,\n\nThank you for your order. It was a pleasure to work on.\n\nYours sincerely,\nTomasz Zieliński'),
 ('Zieliński welcome letter', '05-02',
  'Zieliński Print Studio welcome letter for a new account', 'Welcome! We are excited to have you as our customer.',
  'say clients not customers',
  'Welcome to Zieliński Print Studio. We are pleased to have you as our client.'),
 ('Zielinski paper stock', '05-28',
  'Zielinski Print Studio paper stock explainer', 'Paper Stock Options\n\nOur Range Of Papers.',
  'Use sentence case for headings, always.',
  'Paper stock options\n\nOur range of papers.'),
 ('Zieliński proof apology', '06-10',
  'Zieliński Print Studio apology for a misprint', 'We will reach out going forward to fix this.',
  'dont say going forward. 130 words max',
  'We apologise for the misprint. A corrected proof is on its way.'),
 # ---- Quillfeather / Ledgerly
 ('Ledgerly release note', '01-12',
  'Write the release note for Ledgerly by Quillfeather Analytics', 'We are excited to leverage our synergy to optimise your colour themes!',
  'american spelling. no leverage. 60 words',
  'Ledgerly now supports custom color themes. Reports load faster, optimized for large accounts.'),
 ('Quillfeather onboarding email', '02-09',
  'Quillfeather onboarding email', SLOP,
  'Cheers, the Quillfeather team as signoff. no emojis. no going forward',
  'Welcome to Ledgerly. Your first report is ready to run.\n\nCheers,\nthe Quillfeather team'),
 ('Ledgerly changelog', '03-02',
  'Ledgerly changelog entry', 'Lots of new things 🎉🎉! Optimised exports, brand new themes, faster everything!!',
  'max 4 bullets. no exclamation marks at all please, theyre shouty. no emoji',
  '- Faster exports\n- New themes\n- Fixed a login bug\n- Smaller bundles'),
 ('ledgerly landing hero', '03-27',
  'ledgerly landing page hero', 'Leverage Ledgerly to supercharge your favourite reports!',
  "no leverage. 60 words. We're a US company so favorite and color",
  'Ledgerly makes your favorite reports easy to color-code and share.'),
 ('Quillfeather support reply', '04-18',
  'Quillfeather Analytics support reply', 'We will reach out shortly! 😊',
  'Cheers, the Quillfeather team. never say reach out. no emojis',
  'Thanks for the report. We are looking at it now.\n\nCheers,\nthe Quillfeather team'),
 ('Ledgerly blog intro', '05-07',
  'Ledgerly blog intro', 'Reporting is hard! But with Ledgerly it is easy, and we have lots to say about it.',
  'four bullets at most. american spelling. no exclamation marks',
  'Reporting without the pain:\n- Fast\n- Clear\n- Shareable\n- Cheap'),
 ('Quillfeather newsletter', '06-04',
  'Quillfeather newsletter', 'This Month In Reporting\n\nNew Features.',
  'Use sentence case for headings, always.',
  'This month in reporting\n\nNew features.'),
 # ---- Maelgwn Bakehouse (dictated)
 ('Maelgwn welsh cakes email', '01-15',
  'write the weekly email for maelgwn bakehouse about our welsh cakes', SLOP,
  'start with bore da lovelies comma and you can use emojis but two at most full stop',
  'Bore da lovelies,\n\nWelsh cakes are fresh on the griddle today. 🥞'),
 ('Maelgwn custom cakes', '02-05',
  'maelgwn bakehouse custom cake page intro', 'Our custom made cakes are a game-changer!',
  'sign off with hwyl fawr comma cerys full stop and say bespoke not custom made full stop',
  'Our bespoke cakes are made to order.\n\nHwyl fawr,\nCerys'),
 ('Maelgwn reply', '03-03',
  'reply from maelgwn bakehouse to a wedding enquiry', 'We will reach out to you going forward.',
  'never say reach out full stop it sounds like a recruiter',
  'Thank you for asking. I will ring you tomorrow.'),
 ('Maelgwn bread post', '03-29',
  'maelgwn bakehouse sourdough post', SLOP,
  'start with bore da lovelies full stop and keep it under 90 words full stop',
  'Bore da lovelies. Sourdough is out of the oven.'),
 ('Maelgwn bespoke cakes', '04-22',
  'Maelgwn Bakehouse birthday cake blurb', 'Custom made birthday cakes for all ages!',
  'say bespoke not custom made full stop and sign off hwyl fawr comma cerys',
  'Bespoke birthday cakes for all ages.\n\nHwyl fawr,\nCerys'),
 ('maelgwn catering', '05-12',
  'maelgwn catering note', 'We will reach out with a quote! 😀😀😀😀',
  'no reach out full stop two emojis at most full stop',
  'We will send you a quote by Friday. 😀😀'),
 ('Maelgwn tea room', '06-06',
  'Maelgwn Bakehouse tea room intro', 'Welcome to our wonderful tea room! Lots of lovely things to see and eat here every day.',
  'use british spelling and under 90 words. sign off hwyl fawr comma cerys',
  'Welcome to our tea room. Come in for tea and cake.\n\nHwyl fawr,\nCerys'),
 # ---- general
 ('Birthday message for mum', '02-12',
  'write a birthday message for my mum turning 65', "Happy birthday to the best mum in the world! Isn't she amazing? Sixty-five years of love!",
  'no rhetorical questions. three sentences max',
  'Happy birthday, Mum. Sixty-five looks good on you. I am lucky to have you.'),
 ('Volunteer note', '03-18',
  'cover note for a friend applying to volunteer at a museum', STIFF,
  'too stiff. plain english please. three sentences max',
  'Hello, I would like to volunteer at the museum. I can do Sundays.'),
 ('Podcast blurb two', '04-24',
  'blurb for a podcast episode about bread', 'In this episode we delve into the rich tapestry of bread.',
  'plain english please, no jargon',
  'This episode is about how to bake a loaf at home.'),
 ('Compound interest again', '05-31', 'explain inflation simply', 'Prices rise over time.', 'thanks, clear', 'Glad to help.'),
 ('Pancakes', '06-03', 'easy pancake recipe', 'Whisk 100g flour, 2 eggs and 300ml milk, fry in butter.', 'how long does batter keep?', 'A day in the fridge.'),
 ('Rice pudding', '06-11', 'rice pudding recipe', 'Simmer 100g rice in 1 litre milk for 40 minutes with sugar.', 'can I use oat milk?', 'Yes, use the same amount.'),
]

for _c in CHATS:
    chat(*_c)
assert len(CONVS) == 39, len(CONVS)


# ------------------------------------------------------------------ Claude Code session in the Ledgerly repo
def code_session():
    sess = "c0de2222-2222-4022-8022-000000000001"
    lines = []
    parent = [None]

    def ev(kind, content, **extra):
        u = f"cc-{len(lines):04d}-2222-4022-8022-000000000000"
        rec = {
            "parentUuid": parent[0],
            "isSidechain": False,
            "userType": "external",
            "cwd": "/home/dev/ledgerly",
            "sessionId": sess,
            "version": "2.1.0",
            "type": kind,
            "message": {"role": kind, "content": content},
            "uuid": u,
            "timestamp": f"2026-05-21T09:{len(lines):02d}:00.000Z",
        }
        rec.update(extra)
        lines.append(json.dumps(rec))
        parent[0] = u

    ev("user", "Add a dark mode toggle to Ledgerly's settings page, then commit.")
    ev(
        "assistant",
        [
            {"type": "text", "text": "Let me check the diff and the settings module first."},
            {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": "src/settings.ts"}},
        ],
    )
    ev("user", [{"type": "tool_result", "tool_use_id": "t1", "content": "ok"}])
    ev(
        "assistant",
        [
            {
                "type": "text",
                "text": 'Committed: "Added a brand new dark mode toggle to the settings page so that users can switch themes \U0001F319"',
            }
        ],
    )
    ev("user", "no emojis in commits. and subject under 60 characters, we always use conventional commits, fix: or feat: prefix")
    ev("assistant", [{"type": "text", "text": 'Amended to "feat: add dark mode toggle".'}])
    return sess, lines


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out / "data-2026-12-10.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("conversations.json", json.dumps(CONVS, indent=1, ensure_ascii=False))
        z.writestr("users.json", json.dumps([{"uuid": "88888888-8888-4888-8888-888888888888"}]))
    sess, lines = code_session()
    cc = out / "cc" / "-home-dev-ledgerly"
    cc.mkdir(parents=True, exist_ok=True)
    (cc / f"{sess}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])

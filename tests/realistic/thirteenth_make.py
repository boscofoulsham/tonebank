"""Thirteenth invented claude.ai export, written in round 10 BEFORE any round-11 code change and measured once at the end.

Usage: python thirteenth_make.py OUTDIR   (writes OUTDIR/data-2026-12-10.zip and OUTDIR/cc/<project>/<id>.jsonl)

Four invented businesses and chats that match none of them:

- Grønvall Boatyard: a UK boatyard, solo; the name has an o-slash and is sometimes typed "Gronvall". Casual, typos.
  Some accepted drafts use a word that two other businesses ban.
- Çelik Analytics and its product Orbitry: a US reporting tool. Terse. One Claude Code session in the Orbitry repo.
- Vandermeer Tea Merchants: a UK tea supplier. Formal; gives a reason for most corrections.
- Tŷ Gwyn Pottery: a Welsh pottery. Corrections are dictated in lower case with "comma" and "full stop".

Hidden truth and scorer: thirteenth_truth.json, thirteenth_score.py. Hashes are in thirteenth_frozen.sha256 and a test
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
            "uuid": f"m13-{n:02d}-{i:02d}",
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
            "uuid": f"dddddddd-dddd-4ddd-8ddd-{n:012d}",
            "name": title,
            "summary": "",
            "created_at": f"2026-{day}T15:00:00.000000Z",
            "updated_at": f"2026-{day}T15:00:00.000000Z",
            "account": {"uuid": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"},
            "chat_messages": msgs,
        }
    )


SLOP = (
    "Hello valued customer,\n\nWe are thrilled to share our premium, tailored service, going the extra mile to take things "
    "to the next level! Don't miss out!!\n\nBest regards,\nThe team"
)
STIFF = "Dear Sir or Madam, I am writing to inform you of our services. I trust this finds you well."

CHATS = [
 # ---- Grønvall Boatyard (UK, casual, typos)
 ('Grønvall winter lay-up email', '01-07',
  'Write the winter lay-up email for Grønvall Boatyard.', SLOP,
  "sign off cheers, jo. no wait: fair tides, jo. and no premium its a boatyard not a hotel",
  'Hello,\n\nLay-up slots for winter are open. The yard is snug and dry, and we can haul out until the end of November.\n\nFair tides,\nJo'),
 ('gronvall snapboard new slipway', '01-21',
  'caption for gronvall boatyard snapboard, the new slipway is finished', 'Our premium slipway takes things to the next level!!! 🚤🔥',
  'Ahoy all as the greeting please. only one ! please, and under 90 words',
  'Ahoy all. The new slipway is finished. Come and see it.'),
 ('Grønvall antifoul newsletter', '02-09',
  'newsletter for Grønvall Boatyard about antifouling', STIFF,
  'less formal please, its for boat owners. use brittish spelling, colour not color',
  'Antifoul season is here. Pick your colour and book a slot; we will have it done by Easter.'),
 ('Gronvall mooring query', '03-02',
  'Gronvall Boatyard reply to a customer asking about a mooring', SLOP,
  'start with Ahoy all. I not we, its just me. never say going the extra mile',
  'Ahoy all. I have one mooring free from April.'),
 ('Grønvall price list', '03-19',
  'Grønvall Boatyard price list intro', 'Welcome to our exquisite price list, featuring tailored premium services. Who could resist?',
  "Fair tides, Jo as the signoff please. no premium and keep it under 90 words",
  'Prices for this season are below.\n\nFair tides,\nJo'),
 ('Grønvall closed for storm', '04-04',
  'email to Grønvall Boatyard customers, yard closed Thursday for the storm', 'Dear valued customer, We regret to inform you that the yard will be closed on Thursday!!!',
  'only one ! please. use brittish spelling. Ahoy all',
  'Ahoy all. The yard is closed on Thursday because of the storm. Back on Friday.'),
 ('Gronvall cosy workshop', '04-23',
  'write a short welcome for the gronvall boatyard website', 'Welcome to our boatyard. We build and repair wooden boats on the river.',
  'lovely thanks', 'Welcome to Grønvall Boatyard. Our cosy workshop smells of cedar and we are glad you came.'),
 ('Grønvall cosy shed', '05-12',
  'Grønvall Boatyard note about the tool shed', 'The shed holds our tools and spare planks.',
  'spot on', 'The shed is a cosy corner with a kettle, our tools and the spare planks.'),
 ('Grønvall tide tables', '05-30',
  'Grønvall Boatyard note about the tide tables', 'Tide tables are pinned by the door.',
  "dont mention the Ludlow rally this time", 'Tide tables are pinned by the door. Check them before you launch.'),
 # ---- Celik Analytics / Orbitry
 ('Orbitry release note', '01-13',
  'Write the release note for Orbitry by Çelik Analytics', SLOP + " Our cosy dashboards are bespoke.",
  'american spelling. never use premium, tailored or bespoke. 60 words',
  'Orbitry now supports custom color themes. Reports load faster, optimized for large accounts.'),
 ('Çelik onboarding email', '02-10',
  'Çelik onboarding email', SLOP,
  'Best, the Çelik team as signoff. no emojis. no going the extra mile',
  'Welcome to Orbitry. Your first report is ready to run.\n\nBest,\nthe Çelik team'),
 ('Orbitry changelog', '03-03',
  'Orbitry changelog entry', 'Lots of new things 🎉🎉! Optimised exports, brand new themes, tailored faster everything!!',
  'max 4 bullets. no emoji. no premium, no tailored',
  '- Faster exports\n- New themes\n- Fixed a login bug\n- Smaller bundles'),
 ('orbitry landing hero', '03-28',
  'orbitry landing page hero', 'Take your reports to the next level with our cosy interface!',
  "no next level. a cosy interface is wrong, we are a US company so favorite and color. 60 words",
  'Orbitry makes your favorite reports easy to color-code and share.'),
 ('Çelik support reply', '04-19',
  'Çelik Analytics support reply', 'We go the extra mile! 😊',
  'Best, the Çelik team. never say going the extra mile. no emojis',
  'Thanks for the report. We are looking at it now.\n\nBest,\nthe Çelik team'),
 ('Orbitry blog intro', '05-08',
  'Orbitry blog intro', 'Reporting is hard! But with Orbitry it is easy.',
  'four bullets at most. american spelling. its we not I, theres a team of us',
  'Reporting without the pain:\n- Fast\n- Clear\n- Shareable\n- Cheap'),
 ('Orbitry class diagram', '05-25',
  'Orbitry blog post about our data model', 'The data model has a Report class and an Account class.',
  "Always use the word 'schema' when you describe the model.",
  'The schema has a Report entity and an Account entity.'),
 # ---- Vandermeer Tea Merchants (formal, reasons)
 ('Vandermeer hotel quote', '01-09',
  "Write the quote email for Vandermeer Tea Merchants for a hotel's tea order.", STIFF.replace('Dear Sir or Madam', 'Hey'),
  "More formal please, given these go to hotel buyers. Sign off Yours faithfully, Ilse Vandermeer",
  'Dear Ms Brandt,\n\nPlease find our quote for the tea order below.\n\nYours faithfully,\nIlse Vandermeer'),
 ('Vandermeer catalogue blurb', '02-01',
  'Vandermeer Tea Merchants catalogue blurb', 'Our premium teas are world-class! Hey there!',
  'No premium. under 140 words. more formal as this goes to their procurement department',
  'Vandermeer Tea Merchants supplies loose-leaf teas to hotels and restaurants.'),
 ('Vandermeer late delivery', '02-18',
  'reply for Vandermeer Tea Merchants about a late delivery', 'Hey, so sorry about the wait!! 😬',
  'Yours faithfully, Ilse Vandermeer as the sign off. we not I. no emojis',
  'Dear Mr Hollander,\n\nWe apologise for the delay. Your order will be with you on Thursday.\n\nYours faithfully,\nIlse Vandermeer'),
 ('Vandermeer invoice note', '03-07',
  'Vandermeer Tea Merchants invoice cover note', SLOP,
  'never use going the extra mile. use british spelling, colour not color. no emojis',
  'This is a reminder to settle the invoice. The colour match is ready for your review.'),
 ('Vandermeer account note', '03-26',
  'Vandermeer Tea Merchants account cover note', 'Hey! Here is your statement, hope you love it!',
  'More formal. 140 words max. we not I',
  'Please find the attached statement. We would be grateful for payment within 30 days.'),
 ('vandermeer thank you', '04-15',
  'vandermeer tea merchants thank you note after a big order', 'Thanks so much for the premium order, you rock!',
  'stop saying premium. use british spelling. Yours faithfully, Ilse Vandermeer',
  'Dear Mr Aalto,\n\nThank you for your order. It was a pleasure to work on.\n\nYours faithfully,\nIlse Vandermeer'),
 ('Vandermeer cosy blend', '05-03',
  'Vandermeer Tea Merchants note about the winter blend', 'Our winter blend is a cosy treat for cold evenings.',
  'never use cosy, its not a tea room. and no next level',
  'Our winter blend is rich and warming.'),
 ('Vandermeer blend note', '05-27',
  'Vandermeer Tea Merchants note about the spring blend', 'Our spring blend is a cosy world-class infusion!',
  'no cosy and no world-class. 140 words max',
  'Our spring blend is light and floral.'),
 # ---- Tŷ Gwyn Pottery (dictated)
 ('Ty Gwyn mugs email', '01-16',
  'write the weekly email for ty gwyn pottery about our new mugs', SLOP,
  'start with shwmae friends comma and you can use emojis but two at most full stop',
  'Shwmae friends,\n\nThe new mugs are out of the kiln. 🍵'),
 ('Ty Gwyn glaze page', '02-06',
  'ty gwyn pottery glaze page intro', 'Our world class glazes are next level!',
  'sign off with hwyl am y tro comma gwen full stop and never say world class full stop',
  'Our glazes are mixed in the studio.\n\nHwyl am y tro,\nGwen'),
 ('Ty Gwyn reply', '03-04',
  'reply from ty gwyn pottery to a commission enquiry', 'We will go the extra mile for you.',
  'never say going the extra mile full stop it sounds like a bank',
  'Thank you for asking. I will ring you tomorrow.'),
 ('Ty Gwyn saturday class', '03-30',
  'ty gwyn pottery post about the saturday class', SLOP,
  "start with shwmae friends full stop and keep it under 110 words full stop",
  'Shwmae friends. Saturday class has two places left.'),
 ('Ty Gwyn kiln', '04-23',
  'Ty Gwyn Pottery kiln blurb', 'Our kiln is a cosy world-class oven!',
  'sign off hwyl am y tro comma gwen and no cosy full stop',
  'Our kiln fires to 1260 degrees every Friday.\n\nHwyl am y tro,\nGwen'),
 ('Ty Gwyn catering', '05-13',
  'ty gwyn pottery catering note', 'We will go the extra mile with a quote! 😀😀😀😀',
  'two emojis at most full stop use british spelling',
  'We will send you a quote by Friday. 😀😀'),
 # ---- general
 ('Birthday message for gran', '02-12',
  'write a birthday message for my gran turning 90', "Happy birthday to the best gran in the world! Isn't she amazing? Ninety years of love!",
  'no rhetorical questions. three sentences max',
  'Happy birthday, Gran. Ninety looks good on you. I am lucky to have you.'),
 ('Volunteer note two', '03-18',
  'cover note for a friend applying to volunteer at a gallery', STIFF,
  'too stiff. plain english please. three sentences max',
  'Hello, I would like to volunteer at the gallery. I can do Sundays.'),
 ('Podcast blurb three', '04-24',
  'blurb for a podcast episode about tea', 'In this episode we delve into the rich tapestry of tea.',
  'plain english please, no jargon',
  'This episode is about how to brew a good cup of tea.'),
 ('Compound interest third', '05-31', 'explain pensions simply', 'You save while you work and draw it later.', 'thanks, clear', 'Glad to help.'),
 ('Flapjacks', '06-03', 'easy flapjack recipe', 'Melt 100g butter with 3 tbsp syrup, stir in 250g oats, bake 20 minutes.', 'how long do they keep?', 'A week in a tin.'),
 ('Scones', '06-11', 'scone recipe', 'Rub 50g butter into 225g flour, add milk, bake at 220C for 12 minutes.', 'can I use oat milk?', 'Yes, use the same amount.'),
]

for _c in CHATS:
    chat(*_c)
assert len(CONVS) == 36, len(CONVS)


# ------------------------------------------------------------------ Claude Code session in the Orbitry repo
def code_session():
    sess = "c0de3333-3333-4033-8033-000000000001"
    lines = []
    parent = [None]

    def ev(kind, content, **extra):
        u = f"cc-{len(lines):04d}-3333-4033-8033-000000000000"
        rec = {
            "parentUuid": parent[0],
            "isSidechain": False,
            "userType": "external",
            "cwd": "/home/dev/orbitry",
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

    ev("user", "Add a dark mode toggle to Orbitry's settings page, then commit.")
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
    with zipfile.ZipFile(out / "data-2026-12-11.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("conversations.json", json.dumps(CONVS, indent=1, ensure_ascii=False))
        z.writestr("users.json", json.dumps([{"uuid": "88888888-8888-4888-8888-888888888888"}]))
    sess, lines = code_session()
    cc = out / "cc" / "-home-dev-orbitry"
    cc.mkdir(parents=True, exist_ok=True)
    (cc / f"{sess}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])

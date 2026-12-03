"""Tenth invented claude.ai export, written in round 8 BEFORE any round-8 code change and measured once at the end.

Usage: python tenth_make.py OUTDIR   (writes OUTDIR/data-2026-12-06.zip and OUTDIR/cc/<project>/<id>.jsonl)

Four invented businesses and chats that match none of them:

- Wren Joinery: a UK joiner whose name is a common word (one unrelated chat is about wrens, the birds). Rambling.
- Altamira Labs: a US invoicing company with a product, Ledgerly. Chats name the company alone, the product alone,
  or both in one message ("new Ledgerly users at Altamira"); a few type the company in lower case. Terse owner,
  a "my rules:" list, and one Claude Code session in the Ledgerly repo.
- Šimek Bakery: a UK bakery with an accented name, sometimes typed "Simek". The owner writes non-native English.
- Dunmore Roofing: a US roofer who dictates everything ("comma", "period", "quote ... end quote").

Hidden truth and scorer: tenth_truth.json, tenth_score.py. Hashes are in tenth_frozen.sha256 and a test checks
them. Not to be edited to make the tool score better.
"""

import json
import sys
import zipfile
from pathlib import Path

H, A = "human", "assistant"
N = [0]
CONVS = []


def chat(title, day, prompt, d1, corr, d2, more=(), end="ok great"):
    N[0] += 1
    n = N[0]
    turns = [(H, prompt), (A, d1), (H, corr), (A, d2), *more]
    if end:
        turns.append((H, end))
    msgs = [
        {
            "uuid": f"m10-{n:02d}-{i:02d}",
            "sender": who,
            "text": text,
            "content": [{"type": "text", "text": text}],
            "created_at": f"2026-{day}T16:{i:02d}:00.000000Z",
            "updated_at": f"2026-{day}T16:{i:02d}:00.000000Z",
            "attachments": [],
            "files": [],
        }
        for i, (who, text) in enumerate(turns)
    ]
    CONVS.append(
        {
            "uuid": f"aaaaaaaa-aaaa-4aaa-8aaa-{n:012d}",
            "name": title,
            "summary": "",
            "created_at": f"2026-{day}T16:00:00.000000Z",
            "updated_at": f"2026-{day}T16:00:00.000000Z",
            "account": {"uuid": "77777777-7777-4777-8777-777777777777"},
            "chat_messages": msgs,
        }
    )


# ------------------------------------------------------------------ Wren Joinery (UK, common-word name)
chat("Wren Joinery quote follow-up", "01-06",
     "Write a follow-up email from Wren Joinery to a customer who has our quote for a bespoke oak staircase.",
     "Dear Mr Hale,\n\nI hope this email finds you well. We are delighted to follow up on our bespoke oak staircase quote. Please let us know how you would like to proceed.\n\nKind regards,\nTom",
     "Never say 'I hope this email finds you well'. dont say bespoke, every joiner on earth says bespoke. sign off with 'Best wishes, Tom at Wren Joinery'",
     "Hello Mr Hale,\n\nHere is a follow-up on the oak staircase quote. Tell us how you would like to proceed.\n\nBest wishes,\nTom at Wren Joinery")
chat("Wren Joinery Snapboard post", "01-19",
     "Write an Snapboard caption for Wren Joinery about our new kitchen fitted in Wexmoor.",
     "Our bespoke kitchens are crafted with passion — every drawer a labour of love! 🪵🔨✨",
     "no bespoke!! its so cheesy. no em dashes. less formal and more human please",
     "New kitchen in Wexmoor, built by us, and we love how it turned out. Come and see it.")
chat("Wren Joinery window repair reply", "02-03",
     "Reply to a customer asking when we can repair her sash windows. Write as Wren Joinery.",
     "Dear Mrs Okoye,\n\nThank you for your enquiry regarding the repair of your sash windows. We would be happy to attend at your earliest convenience and will provide a written estimate following our site visit, which usually takes about an hour.\n\nKind regards,\nTom",
     "too long. under 100 words, thats my rule. open w/ Hello there. we spell it the british way",
     "Hello there Mrs Okoye,\n\nWe can come and look at your sash windows next week and send a written estimate after.\n\nBest wishes,\nTom at Wren Joinery")
chat("Wren Joinery apology email", "02-21",
     "Write an apology email from Wren Joinery for a late delivery of a door.",
     "Dear Mr Patel,\n\nI hope this email finds you well. We sincerely apologise for the delay to the delivery of your door. Our craftsmanship takes time and we appreciate your patience.\n\nKind regards,\nTom",
     "dont say hope this email finds you well again. use british spelling, apologise not apologize. keep it under 100 words",
     "Hello there Mr Patel,\n\nSorry your door is late. It will be with you on Friday.\n\nBest wishes,\nTom at Wren Joinery")
chat("Wren Joinery website about page", "03-08",
     "From now on always write as we, not I. Write the about page for the Wren Joinery website.",
     "At Wren Joinery our craftsmanship and passion for timber shine through in every piece — we are a family firm in Wexmoor.",
     "no em dashes please. remove craftsmanship, its overused",
     "We are a family firm in Wexmoor. We make doors, windows and stairs from timber we choose ourselves.")
chat("Wren Joinery invoice reminder", "03-27",
     "Write an invoice reminder from Wren Joinery.",
     "Dear Mr Lund,\n\nJust a friendly reminder that invoice 2201 is now due. Please settle at your earliest convenience.\n\nKind regards,\nTom",
     "for this one only keep it under 150 words. this one is fine to be formal. no need to keep it short this time",
     "Dear Mr Lund,\n\nThis is a reminder that invoice 2201 is now due. Please pay when you can and let us know if you have any questions.\n\nKind regards,\nTom")
chat("Wren Joinery staff notice", "04-12",
     "Write a short notice for the Wren Joinery workshop about the new rota.",
     "Dear team,\n\nWe are delighted to share that the new rota starts on Monday. Please check the board for details of the hours at your earliest convenience.",
     "less formal and more casual, it is the lads. hello there, start with that. never use 'I hope this email finds you well'",
     "Hello there,\n\nNew rota starts Monday. Check the board.")
chat("Wren Joinery newsletter", "05-09",
     "Write a short customer newsletter intro for Wren Joinery.",
     "Hi everyone — summer is here and our bespoke joinery has never looked better, crafted with passion in our Wexmoor workshop.",
     "no em dashes, no bespoke. and under one hundred words in all emails",
     "Hello there everyone, summer is here and the workshop is busy. Here is what we have made this month.")
chat("Garden birds", "05-30",
     "Which wren species is smallest and how do I attract wrens to my garden?",
     "The Eurasian wren is tiny. Plant dense shrubs and leave ivy to grow, and put up a nest box with a small hole.",
     "ok thanks. we spell it the British way btw, so grey not gray",
     "Understood: grey it is.", end="")

# ------------------------------------------------------------------ Altamira Labs / Ledgerly (US SaaS)
chat("Altamira onboarding email", "01-08",
     "write the onboarding email for new Ledgerly users at Altamira. goal: first invoice sent.",
     "Hi there,\n\nWelcome to Ledgerly! We're thrilled to offer a frictionless invoicing experience. Customers can send invoices in a few clicks 🎉 — it's turnkey.\n\nBest,\nAltamira Labs",
     "no emojis. no frictionless. 'customers' -> 'users'. sign off with 'Thanks, the Ledgerly team'. Hey there not Hi there",
     "Hey there,\n\nWelcome to Ledgerly. Users can send an invoice in a few clicks. Send your first one today.\n\nThanks,\nthe Ledgerly team")
chat("Ledgerly release notes 3.2", "01-24",
     "release notes for Ledgerly 3.2: recurring invoices, CSV export, faster sync.",
     "Ledgerly 3.2 is here! Customers can now enjoy a frictionless recurring invoices flow, plus CSV export, plus faster sync — all in one release. We're so excited. 🚀✨",
     "no frictionless, american spelling, no emojis. max 3 bullets. under 80 words",
     "Ledgerly 3.2:\n\n- Recurring invoices\n- CSV export\n- Faster sync")
chat("Altamira support macro", "02-11",
     "support macro for a user whose invoice PDF did not render. from altamira support.",
     "Hello,\n\nThanks for reaching out and I hope this email finds you well. We apologise for the trouble with the rendering of your invoice PDF. Our team has fixed the problem and a new copy has been generated for you.\n\nBest,\nAltamira Support",
     "never 'I hope this email finds you well'. no em dashes. use american spelling. 80 words max",
     "Hey there,\n\nSorry about the PDF. It is fixed and a new copy is attached.\n\nThanks,\nthe Ledgerly team")
chat("Ledgerly landing page hero", "02-26",
     "hero copy for the Ledgerly landing page.",
     "Ledgerly: the frictionless, turnkey way for customers to send invoices and get paid faster than ever before.",
     "hey customers is wrong, use users. no frictionless. no em dashes",
     "Ledgerly: send invoices and get paid faster.")
chat("Altamira pricing page", "03-15",
     "write the pricing page intro for altamira.",
     "Altamira Labs offers a turnkey invoicing platform that empowers customers to get paid faster, with plans for every stage of growth and a frictionless sign-up.",
     "my rules:\n- use American spelling\n- at most 3 bullets\n- no emojis\n- sign off with 'Thanks, the Ledgerly team'\n\nrewrite it with those. also use active voice",
     "Altamira Labs makes invoicing simple. Pick a plan, sign up in minutes and send your first invoice today.")
chat("Ledgerly changelog email", "04-02",
     "short changelog email for Ledgerly users.",
     "Hi there!\n\nWe're delighted to tell you that Ledgerly now supports multi-currency invoices. Customers asked and we delivered! 🎉\n\nBest,\nAltamira Labs",
     "hey there instead of hi there. no emojis. under 80 words, keep it. thanks the Ledgerly team as sign off",
     "Hey there,\n\nLedgerly now supports multi-currency invoices.\n\nThanks,\nthe Ledgerly team")
chat("altamira supplier email", "04-19",
     "write a supplier email for altamira about the new office chairs.",
     "Dear supplier,\n\nI hope this email finds you well. We would like to order 12 ergonomic chairs for the Altamira office at your earliest convenience.\n\nKind regards,\nAltamira Labs",
     "american spelling. never use I hope this email finds you well",
     "Hey there,\n\nWe would like to order 12 ergonomic chairs for our office. Please send a quote.\n\nThanks,\nthe Ledgerly team")
chat("altamira meeting recap", "05-04",
     "write a meeting recap for altamira. keep it short",
     "Hi team,\n\nThanks for joining. We discussed the roadmap and agreed to ship the CSV import in Q3. Next steps below, in no particular order of priority.",
     "use american spelling, and use at most 3 bullets",
     "Hey team,\n\n- Roadmap agreed\n- CSV import ships Q3\n- Owners assigned")
chat("altamira partner note", "05-21",
     "write a note to a partner about the altamira webinar.",
     "Dear partner,\n\nWe are delighted to invite you to a turnkey webinar about invoicing at your earliest convenience.",
     "no turnkey. active voice please. no em dashes — keep it plain",
     "Hey there,\n\nJoin our webinar on invoicing next week.\n\nThanks,\nthe Ledgerly team")
chat("Ledgerly app store text", "06-03",
     "app store description for Ledgerly.",
     "Ledgerly is a frictionless invoicing app that empowers customers to get paid, with a brand new design 🎨✨ and so much more.",
     "no emojis and 'customers' -> 'users' again",
     "Ledgerly is an invoicing app that helps users get paid, with a new design.")

# ------------------------------------------------------------------ Šimek Bakery (UK, accented name, non-native)
chat("Šimek Bakery Snapboard caption", "01-10",
     "write snapboard caption for Šimek Bakery new sourdough",
     "Our artisanal sourdough is handmade with love every morning 🍞🥖🥐😍✨ #sourdough #bakery #bread #artisanal #handmade #london #yum",
     "artisanal is not good word, dont use. not more than four hashtags please. 2 emojis max. we are in UK, english spelling please not american",
     "New sourdough, baked this morning 🍞🥖 #sourdough #bakery #bread #london")
chat("Šimek Bakery customer email", "01-29",
     "Write email to customer for Šimek Bakery about wedding cake order.",
     "Hi Anna,\n\nI hope this email finds you well. Your wedding cake is handmade and ready on Saturday.\n\nBest,\nŠimek Bakery",
     "start always Dear friends. signoff shoud be Warm regards, Eva not best. I not we, I am alone here",
     "Dear friends,\n\nYour wedding cake is ready on Saturday. I will see you then.\n\nWarm regards,\nEva")
chat("Simek bakery newsletter", "02-18",
     "newsletter for simek bakery spring",
     "Spring is here — our artisanal loaves are back, handmade with care and so much love! 🌸🍞🥖🥰",
     "no em dashes. emoji max two. artisanal no good, remove it",
     "Spring is here and the loaves are back. 🌸🍞")
chat("Šimek Bakery Chatterwall event", "03-06",
     "Chatterwall event text for Šimek Bakery open day.",
     "Join us for our open day! Handmade bread, artisanal cakes and much more to taste on the day for all the family to enjoy together.",
     "Dear friends start please. not more than four hashtags. and I not we",
     "Dear friends, join me for the open day. Come and taste the bread. #openday #bakery #bread")
chat("Šimek Bakery thank you note", "03-25",
     "thank you note to customer, from Šimek Bakery",
     "Hi,\n\nThank you for your order. We hope you enjoy your cakes.\n\nBest,\nŠimek Bakery",
     "sign off Warm regards, Eva. I not we. hope-you-well line is not wanted",
     "Dear friends,\n\nThank you for your order. I hope you enjoy the cakes.\n\nWarm regards,\nEva")
chat("Šimek Bakery product caption", "04-14",
     "caption for new croissants Šimek Bakery",
     "Our handmade croissants are layered with butter, baked fresh every day in our oven here, come and try one with your morning coffee 🥐😍🔥",
     "short, captions under fifty words. no em dashes",
     "Fresh croissants, baked this morning. Come and try one. 🥐")
chat("Simek Bakery supplier email", "05-02",
     "email to flour supplier from simek bakery",
     "Hi,\n\nWe need 50kg of flour on Monday. Thank you.\n\nBest,\nŠimek Bakery",
     "hand-made is not okay word also remove. dear friends start. warm regards eva end",
     "Dear friends,\n\nI need 50kg of flour on Monday.\n\nWarm regards,\nEva")

# ------------------------------------------------------------------ Dunmore Roofing (US, dictates)
chat("Dunmore Roofing estimate email", "01-12",
     "write an estimate email for dunmore roofing to a homeowner",
     "Hey Dave!\n\nThanks for having us out. Our hassle-free roof replacement is top-notch, and our workers will be there Monday!\n\nBest,\nDunmore",
     "never say hassle free period sign off with sincerely comma dunmore roofing period more formal please period no exclamation marks period",
     "Dear Mr Dave,\n\nThank you for having us out. Our roof replacement can begin on Monday.\n\nSincerely,\nDunmore Roofing")
chat("Dunmore Roofing storm damage reply", "02-05",
     "reply to a customer with storm damage, from dunmore roofing",
     "Hey Mary!\n\nSo sorry about the storm! Our hassle-free repairs are top-notch and our workers can come tomorrow.\n\nBest,\nDunmore",
     "don't use the phrase hassle free period too casual comma make it more formal period keep it under sixty words period",
     "Dear Ms Mary,\n\nWe are sorry about the storm damage. We can send a crew tomorrow.\n\nSincerely,\nDunmore Roofing")
chat("Dunmore Roofing invoice", "02-28",
     "invoice email from dunmore roofing",
     "Hey Tom!\n\nHere is your invoice, thanks a million! Pay whenever.\n\nBest,\nDunmore",
     "no exclamation marks period sign off with open quote sincerely comma dunmore roofing close quote period",
     "Dear Mr Tom,\n\nPlease find your invoice attached.\n\nSincerely,\nDunmore Roofing")
chat("Dunmore Roofing warranty letter", "03-20",
     "warranty letter for dunmore roofing",
     "Hi,\n\nYour roof has a ten year warranty. Our workers stand behind the work and it is top-notch, so call us with any problem at all.\n\nBest,\nDunmore",
     "workers is wrong comma say technicians period and no top notch period it is a ban",
     "Dear customer,\n\nYour roof has a ten year warranty. Our technicians stand behind the work.\n\nSincerely,\nDunmore Roofing")
chat("Dunmore Roofing scheduling note", "04-09",
     "scheduling note for dunmore roofing crew",
     "Hey guys!\n\nWe start at 7 on Monday and I hope this email finds you well. Bring your gear, it will be a long day for all of us!",
     "good morning comma start with that period never use I hope this email finds you well period under sixty words period",
     "Good morning,\n\nWe start at 7 on Monday. Bring your gear.\n\nSincerely,\nDunmore Roofing")
chat("Dunmore Roofing review reply", "05-16",
     "reply to a five star review for dunmore roofing",
     "Hey there!!\n\nThanks so much for the awesome review! Our team loves hearing it!\n\nBest,\nDunmore",
     "more formal period no exclamation marks period sign off with sincerely comma dunmore roofing period",
     "Dear customer,\n\nThank you for the review. Our team appreciates it.\n\nSincerely,\nDunmore Roofing")

# ------------------------------------------------------------------ chats that match no business
chat("Birthday message for my brother", "02-08",
     "write a birthday message for my brother turning 40",
     "Happy birthday to my wonderful brother! Forty years of laughter and love! Here's to many more!",
     "plain english please, no jargon. and three sentences max",
     "Happy birthday. You are forty and still the funniest person I know.")
chat("Cover letter feedback", "03-02",
     "a friend asked me to write a cover note for her volunteering application, can you draft it",
     "Dear Sir or Madam, I am writing to express my keen interest in the volunteering position advertised.",
     "ok that is too stiff, plain english please. keep it to three sentences max",
     "Hello, I would like to volunteer. I have time on weekends and I enjoy working with people.")
chat("Podcast summary", "04-04",
     "summarise this podcast episode in a paragraph: the guest talks about running marathons after 50",
     "In this episode the guest explores the physical and psychological dimensions of marathon running in later life.",
     "no intro line, just the summary",
     "The guest began marathons at 52 and has run nine since.")
chat("Explain compound interest", "05-11",
     "explain compound interest like I'm 12",
     "If you save money, the bank pays you a bit extra, and next year it pays extra on the extra too.",
     "thanks, that is clear",
     "Glad to help.")
chat("Python date regex", "05-25",
     "what is a regex for ISO dates in python",
     "Use r'^\\d{4}-\\d{2}-\\d{2}$' and then validate with datetime.date.fromisoformat.",
     "thanks that works",
     "Great.")
chat("Lentil soup recipe", "06-05",
     "easy lentil soup recipe please",
     "Sweat an onion and a carrot in oil, add 200g red lentils and 1 litre of stock, simmer for 20 minutes.",
     "how long does it keep?",
     "Four days in the fridge.")

assert len(CONVS) == 38, len(CONVS)


# ------------------------------------------------------------------ Claude Code session in the Ledgerly repo
def code_session():
    sess = "c0de1010-1010-4010-8010-000000000001"
    lines = []
    parent = [None]

    def ev(kind, content, **extra):
        u = f"cc-{len(lines):04d}-1010-4010-8010-000000000000"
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
            "timestamp": f"2026-05-12T09:{len(lines):02d}:00.000Z",
        }
        rec.update(extra)
        lines.append(json.dumps(rec))
        parent[0] = u

    ev("user", "Add CSV export to Ledgerly's invoice list, then commit.")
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
                "text": 'Committed: "Added a brand new CSV export button to the invoice list so that users can download their invoices"',
            }
        ],
    )
    ev("user", "commit subject line under 72 characters")
    ev("assistant", [{"type": "text", "text": 'Amended to "Add CSV export to invoice list".'}])
    return sess, lines


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out / "data-2026-12-06.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("conversations.json", json.dumps(CONVS, indent=1, ensure_ascii=False))
        z.writestr("users.json", json.dumps([{"uuid": "77777777-7777-4777-8777-777777777777"}]))
    sess, lines = code_session()
    cc = out / "cc" / "-home-dev-ledgerly"
    cc.mkdir(parents=True, exist_ok=True)
    (cc / f"{sess}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])

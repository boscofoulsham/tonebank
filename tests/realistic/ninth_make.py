"""Ninth invented claude.ai export, written in round 7 BEFORE any round-7 code change and measured once at the end.

Usage: python ninth_make.py OUTDIR   (writes OUTDIR/data-2026-12-05.zip and OUTDIR/cc/<project>/<id>.jsonl)

Four invented businesses and chats that match none of them:

- Lantern: a design studio whose name is a common word (one unrelated chat is about making a paper lantern).
  British, rambling, typos, and some limits that are suspended for one email only.
- Tidewell: a software company with a product, Quillbox, that several chats name on its own ("Quillbox by
  Tidewell", "Tidewell's Quillbox"). Terse American owner, plus one Claude Code session in the Quillbox repo.
- Halvorsen Marine Supply: American, formal, and the owner dictates ("open quote", "comma", "period").
- Zaytuna Rugs: a British rug shop whose owner writes non-native English.

Hidden truth and scorer: ninth_truth.json, ninth_score.py. Hashes are in ninth_frozen.sha256 and a test checks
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
            "uuid": f"m9-{n:02d}-{i:02d}",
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
            "uuid": f"99999999-9999-4999-8999-{n:012d}",
            "name": title,
            "summary": "",
            "created_at": f"2026-{day}T15:00:00.000000Z",
            "updated_at": f"2026-{day}T15:00:00.000000Z",
            "account": {"uuid": "88888888-8888-4888-8888-888888888888"},
            "chat_messages": msgs,
        }
    )


# ------------------------------------------------------------------ Lantern (a design studio in Cobbleford, British)
chat("Lantern proposal follow-up", "03-02",
     "Write a follow-up email from Lantern, our design studio, to a client who has our proposal.",
     "Dear Mr Marsh,\n\nWe are passionate about your brand and delighted to offer a holistic identity. I hope this email finds you well.\n\nKind regards,\nLantern",
     "ok so greeting should be Hi folks, we are a small studio and sign off with 'Warm wishes, the Lantern studio'. and dont say i hope this email finds you well, hate it",
     "Hi folks,\n\nWe are delighted to offer a holistic identity. Proposal attached.\n\nWarm wishes,\nthe Lantern studio")
chat("Lantern website copy", "03-09",
     "Write the About page intro for the Lantern website. We are a branding studio.",
     "At Lantern we craft bold color palettes and favorite logos for brands that want to stand out in a crowded market, and we have done so for ten years across food, retail, music and charity clients, always starting with a long conversation about what matters most to the people behind the work.",
     "british spelling pls, we are in Cobbleford. and keep it under 120 words, its web copy not a novel",
     "At Lantern we craft bold colour palettes and favourite logos for brands that want to stand out. Ten years, from food to music to charity.")
chat("Lantern newsletter", "03-16",
     "Write this month's Lantern newsletter opener.",
     "Hello everyone!!! Spring is here!!! We have some exciting news about our new portfolio!!!",
     "no exclamation marks, we are a calm studio. also bit too formal for us, make it less formal",
     "Hello everyone. Spring is here and the new portfolio is up. Come and have a look.")
chat("Lantern quick reply to a supplier", "03-23",
     "Reply to our print supplier, Lantern needs the posters by Friday.",
     "Dear Ms Adeyemi,\n\nWe need the posters by Friday. Thank you.\n\nBest wishes,\nLantern",
     "You don't need to keep it under 120 words this time, it is a long brief. And use 'Dear Ms Adeyemi' for this one only, since I am writing to her.",
     "Dear Ms Adeyemi,\n\nWe need the posters by Friday. Here is the full brief, with sizes, stock and the proof deadline.\n\nBest wishes,\nthe Lantern studio")
chat("Lantern invoice email", "03-30",
     "Invoice cover email from Lantern for the Marsh rebrand.",
     "Hi Mr Marsh,\n\nI am passionate about getting this right. I attach the invoice and I hope it is clear.\n\nBest,\nLantern",
     "sign off Warm wishes, the Lantern studio. 'passionate' is banned. and we not I, theres four of us",
     "Hi Mr Marsh,\n\nWe attach the invoice and hope it is clear.\n\nWarm wishes,\nthe Lantern studio")
chat("Lantern project kickoff email", "04-06",
     "Kickoff email from Lantern to a new client, the Bluebell Cafe.",
     "Dear Bluebell team,\n\nWe are excited to begin your branding project and will be sending a detailed timetable with the milestones, the review dates, the people involved on both sides and how we like to work.\n\nKind regards,\nLantern",
     "Keep it under 120 words please. and no em dashes",
     "Dear Bluebell team,\n\nWe are excited to begin. A timetable follows tomorrow.\n\nKind regards,\nLantern")
chat("Lantern brief summary", "04-13",
     "Summarise the Lantern brief from the Harwood family for the team.",
     "The customers want a modern look, simple, with a warm palette. Budget is flexible — timeline is tight.",
     "say clients not customers. and I want british spelling, write it as we not I",
     "The clients want a modern look, simple, with a warm palette. Budget is flexible, timeline is tight.")
chat("Lantern case study blurb", "04-20",
     "Write a case study blurb about the Lantern work for a toy shop.",
     "Our pixel-perfect rebrand for Fennick Toys was designed by passionate people who love toys.",
     "never use 'pixel-perfect' and avoid passionate, ugh again",
     "Our rebrand for Fennick Toys was designed by people who love toys.")
chat("Lantern pitch deck copy", "04-27",
     "Slide copy for a Lantern pitch deck about our process.",
     "Our holistic process starts with listening. Then we sketch, test and refine.",
     "holisitc is banned for us, remove it. and under 120 words for any email or slide text",
     "Our process starts with listening. Then we sketch, test and refine.")
chat("Lantern Rungboard post", "05-04",
     "Rungboard post from Lantern about our studio's tenth birthday.",
     "Ten years! We are thrilled to celebrate a decade of design! Thank you all!",
     "no exclamation marks. we talk like humans, less formal",
     "Ten years of Lantern. Thank you to everyone who has worked with us.")
chat("Lantern quote reply", "05-11",
     "Reply to a quote request for a Lantern logo project from Mrs Okeke.",
     "Dear Mrs Okeke,\n\nWe would be honoured to work with you — a logo is from £1,200.\n\nKind regards,\nLantern",
     "make it less formal, honoured is a bit much. no em dashes",
     "Hi Mrs Okeke,\n\nWe would love to work with you. A logo is from £1,200.\n\nBest wishes,\nLantern")
chat("Lantern thank you email", "05-18",
     "Thank-you email from Lantern to the Bluebell Cafe after the launch.",
     "Dear Bluebell team,\n\nThank you for a lovely project. I hope this email finds you well and that the new signs look great.\n\nKind regards,\nLantern",
     "remove the hope bit, I hope this email finds you well. keep it short",
     "Dear Bluebell team,\n\nThank you for a lovely project. We hope the new signs look great.\n\nKind regards,\nLantern")

# ------------------------------------------------------------------ Tidewell and its product Quillbox (US software)
chat("Quillbox release notes email", "03-03",
     "Release notes email for Quillbox by Tidewell, version 4.",
     "Hi team,\n\nQuillbox 4 is a seamless, robust update with a new color picker.\n\nBest,\nTidewell",
     "never use seamless or robust. sign off Thanks, the Tidewell team",
     "Hi team,\n\nQuillbox 4 adds a new color picker and a faster sync.\n\nThanks,\nthe Tidewell team")
chat("Quillbox onboarding email", "03-10",
     "Onboarding email for new Quillbox customers.",
     "Hi \U0001f389\n\nWelcome to Quillbox! \U0001f680 Here is how to start.\n\nBest,\nTidewell",
     "Hey there not Hi. no emojis",
     "Hey there,\n\nWelcome to Quillbox. Here is how to start.\n\nBest,\nTidewell")
chat("Tidewell's Quillbox changelog post", "03-17",
     "Changelog post for Tidewell's Quillbox, spring release, with the new dashboards and the faster search that people asked for.",
     "This spring we have rolled out a number of improvements to the dashboards and to search, including a redesign of the colour scheme — here is the full list of everything that changed in this release for you to read.",
     "under 80 words. american spelling. no em dashes",
     "Spring release: new dashboards, faster search, a new color scheme.")
chat("Quillbox support reply", "03-24",
     "Support reply for a Quillbox customer who cannot export.",
     "Hello,\n\nHere are the steps: open Settings, click Export, pick a format, choose a folder, and wait for the email.\n\nBest,\nTidewell",
     "users not customers. 2 bullets max",
     "Hello,\n\n- Open Settings and click Export.\n- Pick a format and wait for the email.\n\nBest,\nTidewell")
chat("Quillbox launch tweet", "03-31",
     "Tweet for the Quillbox launch of version 4.",
     "Quillbox 4 is here, seamless and fast \U0001f680\U0001f389",
     "no emojis pls. 'seamless' again, ugh",
     "Quillbox 4 is here. Faster sync, new dashboards.")
chat("Tidewell investor update", "04-07",
     "Investor update email from Tidewell for March.",
     "Hi all,\n\nThe new dashboards were shipped by the team and the feedback was received well.\n\nBest,\nTidewell",
     "sign off Thanks, the Tidewell team. active voice",
     "Hi all,\n\nThe team shipped the new dashboards and users loved them.\n\nThanks,\nthe Tidewell team")
chat("Quillbox pricing page copy", "04-14",
     "Pricing page copy for Quillbox.",
     "Choose the plan that suits your organisation. All plans include unlimited projects, priority support, a free trial, and access to the full set of integrations that we maintain.",
     "american spelling, we are in Pellford. and keep it under 80 words",
     "Choose the plan for your organization. Unlimited projects, support and a free trial.")
chat("Quillbox feature announcement", "04-21",
     "Announcement for the new Quillbox templates feature.",
     "Hi everyone,\n\nTemplates are live. You can reuse layouts, share them, version them and lock them.\n\nThanks,\nthe Tidewell team",
     "start with Hey there. 2 bullets max",
     "Hey there,\n\n- Templates are live.\n- Reuse and share layouts.\n\nThanks,\nthe Tidewell team")
chat("Quillbox sales email", "04-28",
     "Cold email about Quillbox for a design agency.",
     "Hi,\n\nEmpower your team and supercharge your workflow with Quillbox.\n\nThanks,\nthe Tidewell team",
     "ban both of those words",
     "Hi,\n\nQuillbox helps your team plan and ship design work.\n\nThanks,\nthe Tidewell team")
chat("Quillbox outage note", "05-05",
     "Outage note for Quillbox customers.",
     "Hey there,\n\nWe restored a seamless experience after the outage. Customers can sign in again.\n\nThanks,\nthe Tidewell team",
     "'seamless' no. And users not customers",
     "Hey there,\n\nWe restored service after the outage. Users can sign in again.\n\nThanks,\nthe Tidewell team")
chat("Tidewell hiring post", "05-12",
     "Short hiring post for Tidewell, we want a designer.",
     "Hi all,\n\nI hope you are well. Tidewell is hiring a product designer.\n\nThanks,\nthe Tidewell team",
     "dont say i hope you are well",
     "Hi all,\n\nTidewell is hiring a product designer.\n\nThanks,\nthe Tidewell team")

# ------------------------------------------------------------------ Halvorsen Marine Supply (US, formal, dictated)
chat("Halvorsen quote email", "03-04",
     "Write a quote email for Halvorsen Marine Supply, two anchors and a bilge pump.",
     "Hey Tom,\n\nHere's your quote: two anchors and a bilge pump, total $840. No problem on delivery!\n\nCheers,\nHalvorsen",
     "sign off with open quote sincerely comma Halvorsen Marine Supply close quote period and the greeting is Dear",
     "Dear Tom,\n\nHere is your quote: two anchors and a bilge pump, total $840.\n\nSincerely,\nHalvorsen Marine Supply")
chat("Halvorsen order confirmation", "03-11",
     "Order confirmation for Halvorsen Marine Supply, the customer ordered rope.",
     "Hi Ana,\n\nWe've got your rope order and it'll ship Monday.\n\nCheers,\nHalvorsen",
     "more formal please period no contractions period",
     "Dear Ana,\n\nWe have received your rope order and it will ship on Monday.\n\nSincerely,\nHalvorsen Marine Supply")
chat("Halvorsen delay notice", "03-18",
     "Delay notice from Halvorsen Marine Supply about a late shipment of fenders.",
     "Dear Mr Lund,\n\nYour fenders are late because of a supplier delay at the port and we are working with the carrier to find out when they will arrive, and we will let you know as soon as there is news, and we apologise again for the trouble.\n\nSincerely,\nHalvorsen Marine Supply",
     "keep it under 150 words period and never say quote no problem end quote",
     "Dear Mr Lund,\n\nYour fenders are delayed at the port. We will update you as soon as we know.\n\nSincerely,\nHalvorsen Marine Supply")
chat("Halvorsen standing rules for emails", "03-25",
     "my rules:\n- Sign off with Sincerely, Halvorsen Marine Supply\n- American spelling\n- No exclamation marks\n- Keep it under 150 words\n\nNow write a short email to a customer about the winter storage service at Halvorsen.",
     "Dear customer,\n\nWinter storage at Halvorsen Marine Supply runs from November to March. Please book early.\n\nSincerely,\nHalvorsen Marine Supply",
     "good but add the price, forty dollars a week",
     "Dear customer,\n\nWinter storage runs from November to March at $40 a week. Please book early.\n\nSincerely,\nHalvorsen Marine Supply")
chat("Halvorsen invoice reminder", "04-01",
     "Invoice reminder from Halvorsen Marine Supply to a late payer.",
     "Hey there, just a friendly nudge about the invoice!",
     "that is too casual comma make it more formal period",
     "Dear Sir,\n\nThis is a reminder that your invoice is overdue.\n\nSincerely,\nHalvorsen Marine Supply")
chat("Halvorsen customer apology", "04-08",
     "Apology email from Halvorsen Marine Supply for a wrong part.",
     "Hi Rob,\n\nSorry!!! We sent the wrong part and we're so sorry!!! We'll fix it.\n\nCheers,\nHalvorsen",
     "no exclamation marks. dont use contractions",
     "Dear Rob,\n\nWe apologise. We sent the wrong part and we will replace it.\n\nSincerely,\nHalvorsen Marine Supply")
chat("Halvorsen vendor email", "04-15",
     "Email to a vendor from Halvorsen Marine Supply about boat trailers.",
     "Hi Kim,\n\nWe need three trailers for the boats we are selling this spring.\n\nThanks,\nHalvorsen",
     "call them vessels not boats. open with Dear",
     "Dear Kim,\n\nWe need three trailers for the vessels we are selling this spring.\n\nSincerely,\nHalvorsen Marine Supply")
chat("Halvorsen safety notice", "04-22",
     "Safety notice from Halvorsen Marine Supply about flare expiry.",
     "Heads up: flares expire after 42 months and many customers forget to check theirs, so please look at the date on yours and replace them if needed, and bring the old ones to us for safe disposal at no charge during opening hours.",
     "no heads up. under 150 words",
     "Dear customers,\n\nFlares expire after 42 months. Please check yours and bring old ones to us.\n\nSincerely,\nHalvorsen Marine Supply")
chat("Halvorsen customer welcome", "04-29",
     "Welcome email for a new Halvorsen Marine Supply account holder.",
     "Dear Mr Berg,\n\nI hope this email finds you well. Welcome to Halvorsen Marine Supply.\n\nSincerely,\nHalvorsen Marine Supply",
     "remove I hope this email finds you well",
     "Dear Mr Berg,\n\nWelcome to Halvorsen Marine Supply.\n\nSincerely,\nHalvorsen Marine Supply")
chat("Halvorsen newsletter", "05-06",
     "Spring newsletter intro for Halvorsen Marine Supply.",
     "Dear customers,\n\nThe colour of the season is navy and the favourite paint is back in stock.\n\nSincerely,\nHalvorsen Marine Supply",
     "american spelling please period",
     "Dear customers,\n\nThe color of the season is navy and the favorite paint is back in stock.\n\nSincerely,\nHalvorsen Marine Supply")

# ------------------------------------------------------------------ Zaytuna Rugs (a rug shop in Ashwick, non-native English)
chat("Zaytuna Snapboard caption sale", "03-05",
     "Snapboard caption for Zaytuna Rugs spring sale.",
     "Our artisanal rugs are on sale this week. Come and see. #rugs #sale #leeds #handmade #interior #zaytuna",
     "too many hashtag, maximum 3 please. word artisanal is not for me please remove",
     "Our rugs are on sale this week. Come and see. #rugs #sale #handmade")
chat("Zaytuna Snapboard new arrivals", "03-12",
     "Caption for the new arrivals at Zaytuna Rugs, kilim from Marenne.",
     "New arrivals at Zaytuna Rugs! Beautiful kilim from the mountains of Marenne, woven by hand by women in small villages, each with its own story and patterns that have been passed down for many generations. \U0001f9f6\U0001f33f✨\U0001f3e1\U0001f60d",
     "please caption not more than 40 word. and 2 emoji maximum",
     "New kilims from Marenne, woven by hand. \U0001f9f6✨")
chat("Zaytuna customer email", "03-19",
     "Email to a Zaytuna Rugs customer about her rug order.",
     "Hi Laura,\n\nYour rug is on the way. Thank you for the order.\n\nBest wishes,\nZaytuna Rugs",
     "Start with Salaam friends always. And finish with With love Amal.",
     "Salaam friends,\n\nYour rug is on the way. Thank you for the order.\n\nWith love,\nAmal")
chat("Zaytuna shipping email", "03-26",
     "Shipping delay email from Zaytuna Rugs.",
     "Hi Ben,\n\nWe are sorry, we have a delay and we will send it next week.\n\nBest wishes,\nZaytuna Rugs",
     "please I not we, because is only me. british spelling",
     "Hi Ben,\n\nI am sorry, there is a delay and I will send it next week.\n\nBest wishes,\nZaytuna Rugs")
chat("Zaytuna Snapboard story", "04-02",
     "Snapboard story text for Zaytuna Rugs about Saturday's open day.",
     "Carpets open day this Saturday! #rugs #openday #leeds #kilim #zaytuna",
     "3 hashtag max. we say rugs, not carpets",
     "Rugs open day this Saturday! #rugs #openday #leeds")
chat("Zaytuna reply to a wholesale enquiry", "04-09",
     "Reply to a wholesale enquiry for Zaytuna Rugs.",
     "Dear Mr Evans,\n\nThank you for your interest. Wholesale prices are attached.\n\nBest wishes,\nZaytuna Rugs",
     "sign off With love, Amal. not Best wishes",
     "Dear Mr Evans,\n\nThank you for your interest. Wholesale prices are attached.\n\nWith love,\nAmal")
chat("Zaytuna Snapboard reel caption", "04-16",
     "Reel caption for Zaytuna Rugs, a video of a loom.",
     "An exquisite rug takes six weeks on the loom. \U0001f9f6✨\U0001f33f\U0001f60d",
     "max 2 emoji please. exqusite is not good word, remove",
     "A rug takes six weeks on the loom. \U0001f9f6✨")
chat("Zaytuna email about the cleaner", "04-23",
     "Email to our rug cleaner from Zaytuna Rugs about three rugs.",
     "Hi Sue,\n\nWe have three rugs for you to clean this week. We will bring them on Tuesday.\n\nBest wishes,\nZaytuna Rugs",
     "I not we, is always me. british english",
     "Hi Sue,\n\nI have three rugs for you to clean this week. I will bring them on Tuesday.\n\nBest wishes,\nZaytuna Rugs")
chat("Zaytuna Chatterwall post", "04-30",
     "Chatterwall post for Zaytuna Rugs about the wool range.",
     "Every rug in our wool range is unique, a unique piece for a unique home.",
     "no more unique please",
     "Every rug in our wool range is woven by hand, one piece at a time.")
chat("Zaytuna Snapboard sale post", "05-07",
     "Snapboard post for the Zaytuna Rugs summer sale.",
     "Summer sale at Zaytuna Rugs \U0001f525\U0001f9f6✨\U0001f33f\U0001f3e1 Up to half price. #rugs #summer",
     "emoji 2 max",
     "Summer sale at Zaytuna Rugs \U0001f525\U0001f9f6 Up to half price. #rugs #summer")
chat("Zaytuna thank-you note", "05-14",
     "Thank-you note for Zaytuna Rugs customers who left a review.",
     "Thank you — your review means so much to us at Zaytuna Rugs.",
     "no em dash please",
     "Thank you, your review means so much to me.")
chat("Zaytuna price reply", "05-21",
     "Reply to a Zaytuna Rugs customer asking the price of the red kilim.",
     "Hi Dee,\n\nThe red kilim is £420 and it measures two metres by three. It is in the shop now.\n\nWith love,\nAmal",
     "dont say the price of the kilim. and change Saturday to Sunday for the viewing",
     "Hi Dee,\n\nThe red kilim measures two metres by three. Come and see it on Sunday.\n\nWith love,\nAmal")

# ------------------------------------------------------------------ chats that match no business
chat("Summarise an article on index funds", "03-06",
     "Summarise this article about index funds in a short paragraph: index funds track a market, cost little, and tend to beat most managers over twenty years.",
     "Index funds track a market at low cost and, over long periods, tend to beat most active managers. They suit people who want a simple plan. Fees are the main difference between them. Past returns do not guarantee future ones.",
     "keep it to 3 sentences",
     "Index funds track a market at low cost. Over long periods they tend to beat most active managers. Fees are the main difference.")
chat("Explain compound interest", "03-13",
     "Explain compound interest.",
     "Compound interest is the exponential accrual of returns on both principal and previously accumulated interest, leveraging amortisation schedules.",
     "no jargon. plain english",
     "Compound interest means you earn interest on your interest as well as on your savings.")
chat("How do I make a paper lantern for school", "03-20",
     "How do I make a paper lantern for my daughter's school craft day?",
     "Great question! Paper lanterns are a lovely craft. You will need coloured paper, scissors, glue and a ribbon. Fold the paper, cut slits, unfold, glue the ends and add a handle.",
     "no intro please",
     "You need coloured paper, scissors, glue and ribbon. Fold the paper, cut slits, unfold, glue the ends and add a handle.")
chat("Birthday message for my sister", "03-27",
     "Write a birthday message for my sister who is turning 40.",
     "Happy 40th, Jo! You are the heart of our family, a rare soul whose love has shaped every one of our days. Here is to forty more years of laughter.",
     "less soppy",
     "Happy 40th, Jo! Cake, gin and no speeches. Love you.")
chat("Plan a weekend in Tarnholt", "04-03",
     "Suggest a weekend in Tarnholt.",
     "Try the Alfama district, a tram ride on the 28, and pastel de nata at a local bakery.",
     "No, I meant for a couple who like hiking",
     "Try the Orrenval hills on Saturday and the coastal path from Cassavel on Sunday.")
chat("Python regex for dates", "04-10",
     "What is a regex for ISO dates in Python?",
     "Use r'^\\d{4}-\\d{2}-\\d{2}$' and then validate with datetime.date.fromisoformat.",
     "thanks that works",
     "Great.")
chat("Easy lentil soup recipe", "04-17",
     "Give me an easy lentil soup recipe.",
     "Sweat an onion and a carrot in oil, add 200g red lentils and 1 litre of stock, simmer for 20 minutes and blend.",
     "how long does it keep?",
     "Four days in the fridge or three months in the freezer.")

assert len(CONVS) == 52, len(CONVS)


# ------------------------------------------------------------------ Claude Code session in the Quillbox repo
def code_session():
    sess = "c0de9999-9999-4999-8999-000000000001"
    lines = []
    parent = [None]

    def ev(kind, content, **extra):
        u = f"cc-{len(lines):04d}-9999-4999-8999-000000000000"
        rec = {
            "parentUuid": parent[0],
            "isSidechain": False,
            "userType": "external",
            "cwd": "/home/dev/quillbox",
            "sessionId": sess,
            "version": "2.1.0",
            "type": kind,
            "message": {"role": kind, "content": content},
            "uuid": u,
            "timestamp": f"2026-04-30T09:{len(lines):02d}:00.000Z",
        }
        rec.update(extra)
        lines.append(json.dumps(rec))
        parent[0] = u

    ev("user", "Fix the export button in Quillbox so it uses the new endpoint, then commit.")
    ev(
        "assistant",
        [
            {"type": "text", "text": "I'll update the handler and commit."},
            {"type": "tool_use", "id": "t1", "name": "Edit", "input": {"file_path": "src/export.ts"}},
        ],
    )
    ev("user", [{"type": "tool_result", "tool_use_id": "t1", "content": "ok"}])
    ev(
        "assistant",
        [
            {
                "type": "text",
                "text": 'Committed: "Fixed the export button so that it now calls the new endpoint instead of the old one"',
            }
        ],
    )
    ev("user", "commit subject under 60 characters please")
    ev("assistant", [{"type": "text", "text": 'Amended to "Fix export button endpoint".'}])
    return sess, lines


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out / "data-2026-12-05.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("conversations.json", json.dumps(CONVS, indent=1, ensure_ascii=False))
        z.writestr("users.json", json.dumps([{"uuid": "88888888-8888-4888-8888-888888888888"}]))
    sess, lines = code_session()
    cc = out / "cc" / "-home-dev-quillbox"
    cc.mkdir(parents=True, exist_ok=True)
    (cc / f"{sess}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])

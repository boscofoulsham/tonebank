"""Eighth invented claude.ai export, written in round 6 BEFORE any round-6 code change and measured once at the end.

Usage: python eighth_make.py OUTDIR   (writes OUTDIR/data-2026-12-04.zip)

Four invented businesses (a candle maker, a climbing gym, a bookkeeper, a small game studio), chats that
match no business, content-edit traps and chats with no rules: 57 chats. Written to measure the tool on
phrasing and shapes it was not built against (replacements without a verb, bare multi-word bans, limits on
countable things, dictated punctuation, businesses named in sign-offs). Hidden truth and scorer:
eighth_truth.json, eighth_score.py. Hashes are in eighth_frozen.sha256 and a test checks them. Not to be
edited to make the tool score better.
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
            "uuid": f"m8-{n:02d}-{i:02d}",
            "sender": who,
            "text": text,
            "content": [{"type": "text", "text": text}],
            "created_at": f"2026-{day}T14:{i:02d}:00.000000Z",
            "updated_at": f"2026-{day}T14:{i:02d}:00.000000Z",
            "attachments": [],
            "files": [],
        }
        for i, (who, text) in enumerate(turns)
    ]
    CONVS.append(
        {
            "uuid": f"88888888-8888-4888-8888-{n:012d}",
            "name": title,
            "summary": "",
            "created_at": f"2026-{day}T14:00:00.000000Z",
            "updated_at": f"2026-{day}T14:00:00.000000Z",
            "account": {"uuid": "99999999-9999-4999-8999-999999999999"},
            "chat_messages": msgs,
        }
    )


# ------------------------------------------------------------------ Harbourlight Candle Works (Pellmouth, British)
chat("Harbourlight autumn newsletter", "02-03",
     "Write a short newsletter intro for Harbourlight Candle Works about the autumn Seaglass range.",
     "Hi friends!!! Get ready for a luxurious scent journey this autumn, with cosy vibes and our new Seaglass candles!!! We hope you love them!!!\n\nGlow well,\nHarbourlight",
     "two exclamation marks max please. also no cosy vibes, no scent journey",
     "Hi friends, autumn is here and the Seaglass range is out! We hope you love it!\n\nGlow well,\nHarbourlight")
chat("Harbourlight Snapboard caption sampler", "02-10",
     "Snapboard caption for the new wax tarts sampler at Harbourlight.",
     "Our wax tarts sampler is here! 🕯️🔥✨🌊🐚 Pick your favourite scent today. #candles #waxtarts #cosy #seaglass #handpoured",
     "wax melts not wax tarts. and 3 emojis max, 3 hashtags max",
     "Our wax melts sampler is here! 🕯️🔥✨ Pick your favourite scent today. #candles #waxmelts #seaglass")
chat("Harbourlight product page blurb", "02-17",
     "Write a product page blurb for the Harbourlight sampler box with wax tarts.",
     "Treat yourself to our luxurious sampler of wax tarts, a true scent journey for the home.",
     "call them wax melts, not wax tarts. and 'luxurious' is banned",
     "Treat yourself to our sampler of wax melts, six scents for the home.")
chat("Harbourlight customer reply about the box", "02-24",
     "Reply to a customer asking what is in the Seaglass box from Harbourlight.",
     "Dear Sam,\n\nThanks for asking! Your box has two candles and four wax tarts.\n\nWarm regards,\nHarbourlight Candle Works",
     "Say 'wax melts' not 'wax tarts' pls. and sign off 'Glow well, the Harbourlight crew'",
     "Dear Sam,\n\nThanks for asking! Your box has two candles and four wax melts.\n\nGlow well,\nthe Harbourlight crew")
chat("Harbourlight email order delay", "03-02",
     "Email to a customer about a delayed Harbourlight order.",
     "Dear Jo,\n\nI am sorry your order is delayed. I will chase the courier today and I hope that helps.\n\nBest wishes,\nHarbourlight",
     "we not I, there are four of us. Sign it Glow well, the Harbourlight crew.",
     "Dear Jo,\n\nWe are sorry your order is delayed. We will chase the courier today.\n\nGlow well,\nthe Harbourlight crew")
chat("Harbourlight trade enquiry reply", "03-09",
     "Reply to a shop that wants to stock Harbourlight candles.",
     "Hello Priya,\n\nOur luxurious candles are hand poured in Pellmouth. Trade prices are attached.\n\nBest wishes,\nHarbourlight",
     "Close with Glow well, the Harbourlight crew every time. And no luxurious.",
     "Hello Priya,\n\nOur candles are hand poured in Pellmouth. Trade prices are attached.\n\nGlow well,\nthe Harbourlight crew")
chat("Harbourlight stockist email", "03-16",
     "Write an email to Harbourlight stockists about the new colour range and favourite scents.",
     "Hi all,\n\nThe new color range is in, and the favorite scent is lavender and sea salt.\n\nGlow well,\nthe Harbourlight crew",
     "British English please.",
     "Hi all,\n\nThe new colour range is in, and the favourite scent is lavender and sea salt.\n\nGlow well,\nthe Harbourlight crew")
chat("Harbourlight Christmas orders email", "03-23",
     "Email Harbourlight customers about Christmas orders.",
     "Hello,\n\nI am taking Christmas orders until the 10th. I make every candle by hand. I will post them in tissue. I will include a card. I will add a note if you like. I hope that suits.\n\nGlow well,\nthe Harbourlight crew",
     "write it as we not I, and 5 sentences max",
     "Hello,\n\nWe are taking Christmas orders until the 10th. We make every candle by hand. We will post them in tissue. We will include a card.\n\nGlow well,\nthe Harbourlight crew")
chat("Harbourlight blog intro", "03-30",
     "Write a blog intro about Harbourlight and how to choose a scent.",
     "Choosing a scent should feel luxurious. Here is how to find the one for your colour scheme.",
     "drop 'luxurious', we said this already. and use UK spelling",
     "Choosing a scent should feel easy. Here is how to find the one for your colour scheme.")
chat("Harbourlight Snapboard story", "04-06",
     "Write the text for a Harbourlight Snapboard story about the pouring day.",
     "Pouring day at Harbourlight 🕯️🔥🌊✨🐚🎉🧡 Come and watch!",
     "max 3 emojis",
     "Pouring day at Harbourlight 🕯️🔥🌊 Come and watch!")
chat("Harbourlight team update email", "04-13",
     "Write a team update email for the Harbourlight crew about the Easter rush.",
     "Hi team,\n\nEaster is busy. We have 40 orders to pour. Please check the rota. Stock is low on wax. The courier comes at four. Thanks for your hard work. Rest up.\n\nGlow well,\nthe Harbourlight crew",
     "5 sentences max.",
     "Hi team,\n\nEaster is busy, with 40 orders to pour. Please check the rota. The courier comes at four.\n\nGlow well,\nthe Harbourlight crew")
chat("Harbourlight gift note", "04-20",
     "Write a gift note for a Harbourlight order going to a wedding.",
     "Dear Mr and Mrs Okoye,\n\nWe extend our sincere congratulations on your forthcoming nuptials.\n\nGlow well,\nthe Harbourlight crew",
     "bit too stiff for us",
     "Dear Mr and Mrs Okoye,\n\nCongratulations on the wedding! We hope you love the candle.\n\nGlow well,\nthe Harbourlight crew")
chat("Harbourlight thank-you card", "04-27",
     "Write a thank-you card message for Harbourlight regulars.",
     "Dear customer,\n\nWe wish to express our gratitude for your continued patronage.\n\nGlow well,\nthe Harbourlight crew",
     "less stiff, we are not a bank",
     "Dear friend,\n\nThank you for coming back to us so often. It means a lot.\n\nGlow well,\nthe Harbourlight crew")
chat("Harbourlight supplier email", "05-04",
     "Write an email to the Harbourlight wax supplier about the next order.",
     "Hello Dan,\n\nWe would like 200 kilos of soy wax. We are also changing our wick supplier, as you know.\n\nGlow well,\nthe Harbourlight crew",
     "don't mention the wick supplier switch",
     "Hello Dan,\n\nWe would like 200 kilos of soy wax.\n\nGlow well,\nthe Harbourlight crew")
chat("Harbourlight press note", "05-11",
     "Write a short press note about the Harbourlight summer range.",
     "Harbourlight launches its summer range, stocked at the Quillhaven shop and online.",
     "never mention the Quillhaven stockist",
     "Harbourlight launches its summer range, available online.")

# ------------------------------------------------------------------ Cobalt Ridge Climbing (Haldermere, American)
chat("Cobalt Ridge member newsletter", "02-05",
     "Write the member newsletter intro for Cobalt Ridge Climbing about the new bouldering wall.",
     "Hello customers,\n\nThe new wall is open and you will be crushing it in no time. Remember, no pain no gain!\n\nBest regards,\nCobalt Ridge",
     "members not customers. and no pain no gain. start it Hey team",
     "Hey team,\n\nThe new wall is open for members. Come and try it.\n\nSend it,\nMarcus")
chat("Cobalt Ridge Snapboard caption", "02-12",
     "Snapboard caption for Cobalt Ridge about the Saturday comp.",
     "Join our fitness journey this Saturday! 🧗💪🔥🏔️ Comp starts at 10. #climbing #comp #denver #bouldering",
     "1 emoji max, 2 hashtags max",
     "Comp this Saturday, starts at 10. 🧗 #climbing #comp")
chat("Cobalt Ridge email to members", "02-19",
     "Email Cobalt Ridge members about the Saturday comp and the new route setting schedule.",
     "Dear customers,\n\nWe are delighted to announce the competition on Saturday, with an exciting programme of new routes being set throughout the week, including some projects for experienced climbers and a few easier lines for newcomers.\n\nBest regards,\nCobalt Ridge",
     "under 90 words, and call them members, not customers",
     "Hey team,\n\nComp on Saturday. New routes all week, hard and easy.\n\nSend it,\nMarcus")
chat("Cobalt Ridge sign-off fix", "02-26",
     "Reply to a member who asked about day passes at Cobalt Ridge.",
     "Hi Alex,\n\nA day pass is on the website.\n\nBest,\nCobalt Ridge staff",
     "sign off with Send it, Marcus",
     "Hi Alex,\n\nA day pass is on the website.\n\nSend it,\nMarcus")
chat("Cobalt Ridge youth programme post", "03-05",
     "Chatterwall post for the Cobalt Ridge youth programme.",
     "Embark on a fitness journey with our youth programme! No pain no gain!",
     "No fitness journey. And US spelling pls",
     "Youth programme starts in April. Kids 8 and up, come climb.")
chat("Cobalt Ridge gym closure email", "03-12",
     "Email members about Cobalt Ridge opening hours over Memorial Day.",
     "Dear members,\n\nWe are pleased to inform you that the gym will be open on Memorial Day from 9 to 5. Please contact the front desk with any questions.\n\nBest regards,\nCobalt Ridge",
     "under 90 words and the greeting is Hey team",
     "Hey team,\n\nOpen Memorial Day, 9 to 5.\n\nSend it,\nMarcus")
chat("Cobalt Ridge belay class blurb", "03-19",
     "Blurb for the Cobalt Ridge belay class.",
     "Customers love our belay class. You will be crushing it by the end!",
     "ugh. use 'members' instead of 'customers'. And stop saying crushing it",
     "Members love our belay class. You will be belaying by the end.")
chat("Cobalt Ridge tweet", "03-26",
     "Tweet about the Cobalt Ridge auto-belay repair.",
     "Our auto-belays are fixed! Come climb! #climbing #fixed #denver #cobaltridge",
     "I not we, it's me writing. 2 hashtags tops",
     "I fixed the auto-belays. Come climb. #climbing #fixed")
chat("Cobalt Ridge staff email", "04-02",
     "Email to the Cobalt Ridge staff about the new shift rota.",
     "Hello colleagues,\n\nPlease find attached the rota. You will be crushing it this month.\n\nBest regards,\nCobalt Ridge",
     "make it shorter",
     "Hey team,\n\nRota's attached.\n\nSend it,\nMarcus")
chat("Cobalt Ridge gear sponsor post", "04-09",
     "Post about the Cobalt Ridge gear sale.",
     "Gear sale this weekend, thanks to our sponsor Altitude Gear! Tag them.",
     "dont tag the sponsor",
     "Gear sale this weekend.")
chat("Cobalt Ridge wall closure email", "04-16",
     "Email about closing the Cobalt Ridge back wall.",
     "Hi team,\n\nThe back wall closes on the 14th for resetting. Sorry for the trouble.\n\nSend it,\nMarcus",
     "leave out the date of the wall closure for now",
     "Hi team,\n\nThe back wall closes soon for resetting.\n\nSend it,\nMarcus")

# ------------------------------------------------------------------ Ledgerwell Bookkeeping (Gannerby, British, formal)
chat("Ledgerwell client email about receipts", "02-06",
     "Write an email from Ledgerwell Bookkeeping asking a client for missing receipts.",
     "Hey Dave,\n\nCan't find your March receipts, can you send them over? Hassle-free and gives you peace of mind!\n\nCheers,\nLedgerwell",
     "far too casual. more formal please. no contractions. no peace of mind",
     "Dear Dave,\n\nWe cannot find your March receipts. Please would you send them.\n\nKind regards,\nthe Ledgerwell team")
chat("Ledgerwell invoice reminder", "02-13",
     "Write a payment reminder for Ledgerwell Bookkeeping to send to a client.",
     "Hi Mo,\n\nJust a quick nudge about the bill from February, it's still open. Thanks!\n\nBest,\nLedgerwell",
     "invoice not bill. sign off Kind regards, the Ledgerwell team",
     "Dear Mo,\n\nThis is a reminder that the invoice from February remains unpaid.\n\nKind regards,\nthe Ledgerwell team")
chat("Ledgerwell VAT explainer email", "02-20",
     "Explain the VAT flat rate scheme in an email from Ledgerwell Bookkeeping.",
     "Hi Rosa,\n\nWith our cutting-edge approach we'll delve into the flat rate scheme. It's a bit of a game, really. Unfortunately it isn't for everyone.\n\nBest,\nLedgerwell",
     "never use 'delve' or 'cutting-edge'. also use British spelling, and open with Dear",
     "Dear Rosa,\n\nThe flat rate scheme is not for everyone. Here is how it works.\n\nKind regards,\nthe Ledgerwell team")
chat("Ledgerwell year-end checklist email", "02-27",
     "Year-end checklist email for Ledgerwell Bookkeeping clients.",
     "Dear client,\n\nBefore year end please gather everything including bank statements, receipts, mileage logs, payroll summaries, and any loan paperwork so that we can start preparing your accounts as early as possible in the new year.\n\nKind regards,\nthe Ledgerwell team",
     "keep each sentence under 22 words. and no cutting-edge",
     "Dear client,\n\nBefore year end please gather your bank statements, receipts and mileage logs. Send payroll summaries and loan paperwork too. We will then start your accounts.\n\nKind regards,\nthe Ledgerwell team")
chat("Ledgerwell welcome email", "03-06",
     "Welcome email for a new Ledgerwell Bookkeeping client.",
     "Hi Ben!! Welcome aboard 🎉 We're thrilled to help you, and we promise total peace of mind!!",
     "No emojis. no exclamation marks. no peace of mind. more formal, and don't use contractions",
     "Dear Ben,\n\nWelcome to Ledgerwell. We are pleased to help you.\n\nKind regards,\nthe Ledgerwell team")
chat("Ledgerwell tax return email", "03-13",
     "Email a Ledgerwell client that their tax return is ready.",
     "Dear Ana,\n\nYour tax filing is ready for approval. Please review it and reply.\n\nKind regards,\nthe Ledgerwell team",
     "tax return not tax filing",
     "Dear Ana,\n\nYour tax return is ready for approval. Please review it and reply.\n\nKind regards,\nthe Ledgerwell team")
chat("Ledgerwell late filing email", "03-20",
     "Email a Ledgerwell client about a late filing.",
     "Hey Tom,\n\nYour accounts are late, but don't worry, we'll sort it. 😊\n\nCheers,\nLedgerwell",
     "never start with 'Hey'. no emojis. and it's too casual",
     "Dear Tom,\n\nYour accounts are late. We will arrange the filing.\n\nKind regards,\nthe Ledgerwell team")
chat("Ledgerwell exclamation fix", "03-27",
     "Write a thank-you email from Ledgerwell Bookkeeping for a referral.",
     "Dear Isla,\n\nThank you so much for the referral!! We really appreciate it!\n\nKind regards,\nthe Ledgerwell team",
     "No exclamation marks.",
     "Dear Isla,\n\nThank you for the referral. We appreciate it.\n\nKind regards,\nthe Ledgerwell team")
chat("Ledgerwell subject line help", "04-03",
     "Suggest a subject line for the Ledgerwell Bookkeeping quarterly update email.",
     "Your quarterly bookkeeping update from Ledgerwell is ready and here is everything you need to know this quarter",
     "keep the subject line under 60 characters",
     "Your Ledgerwell quarterly update")
chat("Ledgerwell clients not customers", "04-10",
     "Write a short note to Ledgerwell Bookkeeping clients about the new portal.",
     "Dear customer,\n\nThe new portal is live. Delve into it today.\n\nKind regards,\nthe Ledgerwell team",
     "Never use the word delve. more formal.",
     "Dear client,\n\nThe new portal is live.\n\nKind regards,\nthe Ledgerwell team")
chat("Ledgerwell HMRC letter", "04-17",
     "Draft an email for a Ledgerwell client about the tax enquiry.",
     "Dear Sir,\n\nHMRC have opened an enquiry into your return. Please call us.\n\nKind regards,\nthe Ledgerwell team",
     "don't mention the HMRC enquiry in the email, tell him on the phone",
     "Dear Sir,\n\nPlease call us when you have a minute.\n\nKind regards,\nthe Ledgerwell team")

# ------------------------------------------------------------------ Pixelmoss Studio (Illowby, American spelling)
chat("Pixelmoss Mossy Quest announcement", "02-08",
     "Write the announcement post for Mossy Quest from Pixelmoss Studio.",
     "Gamers, get ready for a next-level, immersive adventure! Mossy Quest is out now. #indiegame #mossyquest #pixelart #cozy #gamedev\n\nMossy regards,\nthe Pixelmoss gang",
     "players not gamers. no next-level. 3 hashtags max",
     "Players, Mossy Quest is out now. #indiegame #mossyquest #pixelart\n\nMossy regards,\nthe Pixelmoss gang")
chat("Pixelmoss patch notes tweet", "02-15",
     "Tweet about the Mossy Quest 1.2 patch notes from Pixelmoss.",
     "Gamers! The next-level 1.2 patch is here, with a groundbreaking new forest area. We fixed 40 bugs and added a cozy campfire.",
     "call them players, not gamers. and under 280 characters. drop groundbreaking",
     "Players, patch 1.2 adds a forest area and a campfire. 40 bugs fixed.")
chat("Pixelmoss newsletter", "02-22",
     "Newsletter intro for Pixelmoss Studio about the Mossy Quest update.",
     "We are excited to unveil an immersive, game-changing update for our gamers. 😀🎮🌿✨",
     "no immersive. 2 emojis max. and it's too salesy",
     "The Mossy Quest update is out. 🌿🎮",
     end="thanks")
chat("Pixelmoss support reply", "03-01",
     "Reply to a Mossy Quest player who lost their save, for Pixelmoss Studio.",
     "Dear gamer,\n\nSorry about the lost save! Please send the log file.\n\nMossy regards,\nPixelmoss",
     "sign off with Mossy regards, the Pixelmoss gang. and use US spelling",
     "Hi there,\n\nSorry about the lost save. Please send the log file.\n\nMossy regards,\nthe Pixelmoss gang")
chat("Pixelmoss Murmurhall post", "03-08",
     "Murmurhall post for Pixelmoss Studio about the Mossy Quest weekend event.",
     "Hey gamers, join the next-level weekend event! Prizes!! Fun!! 😄🎉🌿",
     "one exclamation mark max, no next-level, 2 emojis max",
     "Hey players, join the weekend event! Prizes for everyone 🌿🎉")
chat("Pixelmoss dictated sign-off", "03-15",
     "Write a thank-you to the Mossy Quest beta testers from Pixelmoss.",
     "Dear beta testers,\n\nThank you for your feedback. It has been very useful.\n\nBest wishes,\nPixelmoss",
     "sign off with Mossy regards comma the Pixelmoss gang period",
     "Dear beta testers,\n\nThank you for your feedback. It has been very useful.\n\nMossy regards,\nthe Pixelmoss gang")
chat("Pixelmoss house rules", "03-22",
     "Here are my rules for everything Pixelmoss writes:\n- never use 'next-level'\n- 3 hashtags max\n- sign off 'Mossy regards, the Pixelmoss gang'\n- we say 'players' not 'gamers'\nNow write a one-line teaser for Mossy Quest.",
     "Mossy Quest: explore a cozy forest, one campfire at a time.",
     "perfect, thanks",
     "Glad you like it.")
chat("Pixelmoss press kit blurb", "03-29",
     "Press kit blurb for Pixelmoss Studio and Mossy Quest.",
     "Pixelmoss is a team of two making immersive games. Mossy Quest is our groundbreaking debut. We love cozy games and we delve into every detail.",
     "never use 'delve' and I want it less salesy",
     "Pixelmoss is a team of two making cozy games. Mossy Quest is our first.")
chat("Pixelmoss trailer script", "04-05",
     "Trailer voiceover for Mossy Quest by Pixelmoss.",
     "Enter an immersive world. Prepare for a next-level quest. Mossy Quest.",
     "I'd drop 'immersive'. and write it as us, 'we', not 'I'",
     "Come into the forest. Mossy Quest.")

# ------------------------------------------------------------------ chats that match no business (rules from them are not business rules)
chat("Birthday message for my sister", "05-14",
     "Write a birthday message for my sister Hannah, she loves hiking.",
     "Happy birthday Hannah! I hope your day is full of colour and fun on the trails.",
     "use American spelling please",
     "Happy birthday Hannah! I hope your day is full of color and fun on the trails.")
chat("Letter to the council about the bins", "05-16",
     "Write a letter to the council about missed bin collections.",
     "Hey there,\n\nOur bins have been missed three weeks running. Please sort it.\n\nRegards,\nAlex",
     "Never start with 'Hey'.",
     "Dear Sir or Madam,\n\nOur bins have been missed three weeks running. Please sort it.\n\nRegards,\nAlex")
chat("Poem for my mum's birthday", "05-18",
     "A short poem for my mum's birthday.",
     "Roses are red 🌹 violets are blue 💙 you are the best 🎂",
     "No emojis.",
     "Roses are red, violets are blue, you are the best.")
chat("Cover letter feedback for a friend", "05-20",
     "Tidy this cover letter opening for a friend: I am keen to delve into the role of analyst.",
     "I am keen to delve into the analyst role at your firm.",
     "Never use 'delve'.",
     "I am keen to take on the analyst role at your firm.")
chat("Email to landlord about the boiler", "05-22",
     "Write an email to my landlord about the boiler.",
     "Dear Mr Hale,\n\nThe boiler has been broken for a week now and the flat is very cold, and I would be grateful if you could arrange a repair at your earliest convenience.\n\nRegards,\nAlex",
     "keep it under 60 words",
     "Dear Mr Hale,\n\nThe boiler has been broken for a week. Please arrange a repair soon.\n\nRegards,\nAlex")
chat("Note to the allotment society", "05-24",
     "Write a note to the allotment society about the shed key.",
     "Dear all,\n\nThe shed key has gone missing again. Please check your pockets.\n\nRegards,\nAlex",
     "make it shorter",
     "Dear all,\n\nThe shed key is missing.\n\nRegards,\nAlex")
chat("Reply to a neighbour about parking", "05-26",
     "Write a reply to my neighbour about the parking space.",
     "Dear Ed,\n\nI would be grateful if you could leave the space free on Sundays, as we have visitors.\n\nRegards,\nAlex",
     "make it shorter",
     "Dear Ed,\n\nPlease leave the space free on Sundays.\n\nRegards,\nAlex")
chat("Thank you note to a colleague", "05-28",
     "Write a thank-you note to a colleague.",
     "Hi Tess,\n\nThank you for covering my shift.\n\nBest,\nAlex",
     "that's perfect thanks",
     "Glad to hear it.")

# ------------------------------------------------------------------ ordinary chats, no rules
chat("Banana bread recipe", "06-01",
     "Give me a banana bread recipe.",
     "Mix three bananas with 100g butter, 150g sugar, two eggs and 200g flour. Bake at 180C for 50 minutes.",
     "how long should it cool?",
     "About 20 minutes in the tin.")
chat("Regex for postcodes", "06-03",
     "What is a regex for UK postcodes?",
     "A rough one is ^[A-Z]{1,2}[0-9][A-Z0-9]? ?[0-9][A-Z]{2}$.",
     "thanks, that works",
     "Great.")
chat("Weekend in Cobbleford", "06-05",
     "Suggest a weekend in Cobbleford.",
     "Try the harbourside, the suspension bridge and a food market on Saturday.",
     "never been to Cobbleford before, any tips for trains?",
     "Book an advance ticket from Padwick.")

assert len(CONVS) == 57, len(CONVS)


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out / "data-2026-12-04.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("conversations.json", json.dumps(CONVS, indent=1))
        z.writestr("users.json", json.dumps([{"uuid": "99999999-9999-4999-8999-999999999999"}]))


if __name__ == "__main__":
    main(sys.argv[1])

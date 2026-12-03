#!/usr/bin/env python3
"""Round-8 reviewer generator for tonebank. Invented data only.

Writes <out>/export.zip (claude.ai shape: conversations.json + users.json) and
<out>/home/.claude/projects/-home-dev-tallyhook/<id>.jsonl (one Claude Code session).

Businesses:
  Magpie Studio      UK wedding photographer; common-word name; rambling with typos; British.
  Halvard Systems    US invoicing SaaS; its product Tallyhook is often named alone; terse; American.
  Corvo Plumbing     US plumbing firm; owner dictates with spoken punctuation; American.
  Kovač Ceramics     UK pottery studio (Snapboard); owner writes non-native English; sometimes types "Kovac".
Plus unscoped personal chats that carry rules and ordinary chats with none.
"""

import json
import sys
import zipfile
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "rev8-data")
CONVS = []


def conv(cid, title, date, *turns):
    msgs = []
    for i, t in enumerate(turns):
        sender = "human" if i % 2 == 0 else "assistant"
        ts = f"{date}T10:{i:02d}:00.000000Z"
        m = {"uuid": f"m-{cid}-{i}", "sender": sender, "created_at": ts, "updated_at": ts, "attachments": [], "files": []}
        # mix of text-only, content-only and both, as exports vary
        if i % 3 == 0:
            m["text"] = t
            m["content"] = [{"type": "text", "text": t}]
        elif i % 3 == 1:
            m["content"] = [{"type": "text", "text": t}]
            m["text"] = ""
        else:
            m["text"] = t
        msgs.append(m)
    CONVS.append(
        {
            "uuid": f"8e8e8e8e-0000-4000-8000-{cid:012d}",
            "name": title,
            "summary": "",
            "created_at": f"{date}T10:00:00.000000Z",
            "updated_at": f"{date}T11:00:00.000000Z",
            "account": {"uuid": "acc-rev8"},
            "chat_messages": msgs,
        }
    )


# ---------------------------------------------------------------- Magpie Studio (UK, rambling, typos)
conv(101, "Magpie Studio enquiry reply - Harrowby wedding", "2026-03-02",
     "Can you draft a reply to a couple who enquired about wedding photography with Magpie Studio, theyre getting married at a barn near Harrowby in September and want a full day package",
     "Dear Jamie and Priya,\n\nThank you so much for reaching out to Magpie Studio regarding your upcoming wedding. We are absolutely thrilled to hear about your special day and would be honored to capture it. Our full-day package includes coverage from bridal prep through to the first dance, an online gallery, and a complimentary engagement session. We would love to schedule a call at your earliest convenience to discuss your vision in greater detail and ensure every aspect of the day is documented beautifully.\n\nKind regards,\nMagpie Studio",
     "hmm its way too long and honestly a bit stiff, nobody talks like that. keep it under 120 words and make it more relaxed, less formal. oh and sign off with Warmly, Magpie Studio",
     "Hi Jamie and Priya,\n\nThanks so much for getting in touch, a September barn wedding near Harrowby sounds lovely. Our full-day package covers everything from getting ready to the first dance, plus an online gallery and a free engagement shoot. Fancy a quick call next week to chat it through?\n\nWarmly,\nMagpie Studio",
     "perfect thats it")

conv(102, "Follow up email for Magpie couples who went quiet", "2026-03-09",
     "need a short follow up email for couples who enquired with Magpie but never replied to our quote",
     "Dear [Couple],\n\nI hope this email finds you well. I wanted to follow up on the quote we sent for your magical day. Our team would love to be part of your story.\n\nBest wishes,\nMagpie Studio",
     "ugh no. start with Hi both, not Dear. and never say I hope this email finds you well, its so corporate. also dont say magical, every photographer on earth says magical",
     "Hi both,\n\nJust checking in on the quote we sent over. If you have any questions or want to tweak the package, we're happy to help.\n\nWarmly,\nMagpie Studio",
     "better thanks")

conv(103, "Magpie Studio pricing page copy", "2026-03-20",
     "write the intro paragraph for our pricing page at Magpie Studio, we shoot weddings and elopements mostly in Brindleshire and Westholt",
     "At Magpie Studio, we specialize in candid, colorful wedding photography for clients across Wexmoor and Trellingshire. Every package is customized to fit your day, and our clients love how relaxed the experience feels.",
     "use british spelling, your using american (specialise, colourful, customised). and call them couples not clients, theyre not hiring a solicitor lol",
     "At Magpie Studio, we specialise in candid, colourful wedding photography for couples across Wexmoor and Trellingshire. Every package is customised to fit your day, and our couples love how relaxed the whole thing feels.",
     "yes great")

conv(104, "Thank you email after the Ashdown wedding", "2026-04-05",
     "Draft a thank you email to Tom and Eleri after their wedding at Ashdown, from us at Magpie, gallery will be ready in 6 weeks",
     "Hi Tom and Eleri!\n\nWhat an incredible day! Thank you so much for having us! Your gallery will be ready in six weeks and we can't wait for you to see it!\n\nBest,\nMagpie Studio",
     "way too many exclamation marks, one exclamation mark max. and end it with 'Warmly, Magpie Studio' like always",
     "Hi Tom and Eleri,\n\nWhat a day. Thank you so much for having us at Ashdown. Your gallery will be ready in six weeks and we can't wait for you to see it!\n\nWarmly,\nMagpie Studio",
     "thanks")

conv(105, "Magpie Studio - package breakdown email", "2026-04-18",
     "can you write an email explaining our three packages to an enquiry, the Magpie Studio half day, full day and elopement packages",
     "Hi both,\n\nThank you for your interest in Magpie Studio. For a once-in-a-lifetime celebration you deserve once-in-a-lifetime photographs. Our Half Day package covers the ceremony and portraits. Our Full Day package covers everything from prep to the first dance, with a second shooter and a printed album. Our Elopement package is designed for intimate ceremonies of up to twenty guests, anywhere in the UK, with travel included up to two hundred miles and a sneak peek within forty-eight hours. Every package includes a private online gallery that you can share with family and friends, and high-resolution downloads with a personal print release.\n\nWarmly,\nMagpie Studio",
     "too long again. 120 words max pls. and never use once in a lifetime, it's naff",
     "Hi both,\n\nThanks for your interest in Magpie Studio. Half Day covers the ceremony and portraits. Full Day covers prep to first dance, with a second shooter and an album. Elopement is for ceremonies of up to twenty guests anywhere in the UK, with travel included. Every package comes with a private online gallery and high-resolution downloads.\n\nWarmly,\nMagpie Studio",
     "spot on")

conv(106, "Snapboard caption for Magpie styled shoot", "2026-05-01",
     "caption for an snapboard post from Magpie, styled shoot at a walled garden with florist Petal & Moss",
     "What a magical afternoon in the walled garden! We are delighted to have collaborated with the incredibly talented Petal & Moss on this enchanting styled shoot. Every frame is pure magic.",
     "no magical!! its so cheesy. and its too formal again, we're not a bank",
     "An afternoon in the walled garden with Petal & Moss. Their flowers did half the work for us, honestly. More from this shoot over on the blog.",
     "love it")

conv(107, "Reply to Magpie Studio venue partner", "2026-05-14",
     "write a quick email to the events manager at Thornfield House about being on their recommended suppliers list, from Magpie Studio",
     "Dear Ms Okoro,\n\nI am writing to express our interest in joining your recommended suppliers list.\n\nRegards,\nMagpie Studio",
     "open with 'Hi both' - no wait, she's one person, ignore that. open with Hi Funmi. otherwise fine",
     "Hi Funmi,\n\nWe'd love to be on the Thornfield House recommended suppliers list. We've shot four weddings there this year and know the grounds well.\n\nWarmly,\nMagpie Studio",
     "thanks. for couples emails remember to open with 'Hi both' though, thats our thing")

conv(108, "Magpie blog post intro - autumn weddings", "2026-06-02",
     "Draft the opening of a Magpie Studio blog post about why autumn weddings photograph so well",
     "Autumn weddings are a photographer's dream — golden light, rich colors, and moody skies. At Magpie Studio, we've found that the fall season brings out a warmth in every image — something summer just can't match.",
     "UK spelling please not US (colours, autumn not fall). and no em dashes, use commas or full stops",
     "Autumn weddings are a photographer's dream. The light is golden, the colours are rich and the skies are moody. At Magpie Studio we've found that autumn brings a warmth to every image that summer just can't match.",
     "nice one")

conv(109, "Magpie Studio quote email - Dunmere", "2026-06-20",
     "quote email for a couple in Dunmere, full day, £2,400, from Magpie. Dont mention the drone fee yet, we'll talk about that on the call",
     "Hi both,\n\nThanks for your enquiry. A full day with Magpie Studio is £2,400, which covers prep to first dance, a second shooter and your online gallery.\n\nKind regards,\nMagpie Studio",
     "signoff shoud be Warmly, Magpie Studio not kind regards. otherwise good",
     "Hi both,\n\nThanks for your enquiry. A full day with Magpie Studio is £2,400, which covers prep to first dance, a second shooter and your online gallery.\n\nWarmly,\nMagpie Studio",
     "thank you")

conv(110, "Magpie Studio about page", "2026-07-08",
     "write a short about us section for the Magpie Studio website, its me (Mia) and my partner Dev",
     "We're Mia and Dev, the husband-and-wife team behind Magpie Studio. We capture memories that last a lifetime, telling the story of your day through relaxed, documentary-style photography.",
     "i hate 'capture memories', cut it. for this one only sign off with just Mia and Dev x",
     "We're Mia and Dev, the team behind Magpie Studio. We photograph weddings the way they actually feel: relaxed, a bit chaotic and full of people you love.\n\nMia and Dev x",
     "good")

conv(111, "Magpie - reply to couple asking about second shooter", "2026-07-30",
     "reply to a couple who asked if Magpie Studio can add a second shooter to the half day package",
     "Hi both,\n\nAbsolutely. We can add a second shooter to your half day package for our clients at £350.\n\nWarmly,\nMagpie Studio",
     "couples, not clients. good otherwise",
     "Hi both,\n\nAbsolutely. We can add a second shooter to your half day package for £350.\n\nWarmly,\nMagpie Studio",
     "ta")

conv(112, "Full wedding timeline advice email for Magpie couple", "2026-08-14",
     "can you write a detailed timeline advice email for a Magpie couple, they asked for every detail about how the day runs with us",
     "Hi both,\n\nHere's a rough timeline. We arrive at prep around 11.\n\nWarmly,\nMagpie Studio",
     "No need to keep it under 120 words this time, they asked for every detail, go long. Leave out the bit about the confetti cannon too",
     "Hi both,\n\nHere's how the day usually runs with us. We arrive at bridal prep around 11am and spend about an hour on details and getting-ready shots. We then head to the ceremony venue thirty minutes early to photograph guests arriving. After the ceremony we take group shots for around twenty minutes, then steal you away for portraits during the drinks reception. We stay through the speeches and first dance, and leave about an hour after.\n\nWarmly,\nMagpie Studio",
     "perfect")

conv(113, "Magpie Studio newsletter", "2026-09-03",
     "Write this months Magpie Studio newsletter intro. From now on always write as we, not I - its the two of us now",
     "I've had such a busy summer, and I can't wait to share some of my favourite moments with you.",
     "see I said we not I",
     "We've had such a busy summer, and we can't wait to share some of our favourite moments with you.",
     "thank you")

# ---------------------------------------------------------------- Halvard Systems / Tallyhook (US, terse)
conv(201, "Tallyhook onboarding email", "2026-03-04",
     "my rules:\n- no emojis\n- American spelling\n- max 3 bullet points\n- never say 'seamless'\n\nwrite the onboarding email for new Tallyhook users from Halvard Systems",
     "Welcome to Tallyhook! 🎉\n\nWe're thrilled to have you. Here's how to get started:\n- Connect your bank\n- Import your customers\n- Send your first invoice\n- Set up reminders\n- Invite your team\n\nEnjoy a seamless invoicing experience!",
     "you broke my rules. emojis, 5 bullets, seamless.",
     "Welcome to Tallyhook.\n\nHere's how to get started:\n- Connect your bank\n- Import your customers\n- Send your first invoice\n\nYou can set up reminders and invite your team from Settings.",
     "ok")

conv(202, "Halvard churn save email", "2026-03-15",
     "email to a Halvard customer who cancelled. ask why, offer a call.",
     "Dear valued customer,\n\nWe noticed that you recently cancelled your subscription, and we wanted to reach out personally to understand what happened. Your feedback is incredibly important to us, and we would be grateful for any insights you could share about your experience. If it would be helpful, we would also be happy to arrange a call with a member of our team to discuss your needs and explore whether there is anything we could do differently.\n\nBest regards,\nHalvard Systems",
     "under 80 words. sign off with Thanks, the Tallyhook team",
     "Hi,\n\nWe saw you cancelled and wanted to ask why. Was something missing or broken? If a 15-minute call would help, reply and we'll set one up.\n\nThanks, the Tallyhook team",
     "good")

conv(203, "Halvard Systems partner intro email", "2026-03-27",
     "intro email to an accounting firm about a Halvard Systems partnership",
     "Dear Ms Reyes,\n\nI hope this email finds you well. I am reaching out because I believe Halvard Systems offers a robust solution for your clients.\n\nBest,\nDan",
     "never say I hope this email finds you well. don't use robust. we not I.",
     "Dear Ms Reyes,\n\nWe're reaching out because Halvard Systems helps accounting firms get client invoices paid faster, and we think your clients would benefit.\n\nThanks, the Tallyhook team",
     "fine")

conv(204, "Tallyhook feature announcement", "2026-04-10",
     "announce Tallyhook recurring invoices to users",
     "Dear users,\n\nWe're excited to announce recurring invoices. Users can now schedule invoices to send automatically every week or month.",
     "open w/ Hey there. customers not users.",
     "Hey there,\n\nRecurring invoices are live. Customers can now schedule invoices to send automatically every week or month.",
     "ok")

conv(205, "Halvard investor update", "2026-04-22",
     "monthly investor update for Halvard Systems, MRR up 12%, 3 new hires",
     "It's been a seamless month — MRR grew 12%, and we welcomed three new hires to the team — all while maintaining our focus on product.",
     "seamless again. stop. stop using em dashes. more direct.",
     "MRR grew 12% in April. We hired three people: two engineers and a designer. Focus for May is the accountant portal.",
     "good")

conv(206, "Tallyhook payment failed email", "2026-05-06",
     "email when a Tallyhook card payment fails",
     "Hi there,\n\nYour payment didn't go through. We want to empower you to keep your account in good standing, so please update your card.\n\nCheers,\nTallyhook",
     "never use empower. sign off with Thanks, the Tallyhook team",
     "Hi there,\n\nYour payment didn't go through. Please update your card in Settings so your invoices keep sending.\n\nThanks, the Tallyhook team",
     "ok")

conv(207, "Tallyhook late payment reminder template", "2026-05-19",
     "reminder template Tallyhook sends to clients with an overdue bill",
     "Dear client,\n\nThis is a friendly reminder that your bill is now overdue. We kindly ask that you settle the outstanding bill at your earliest convenience to avoid any disruption to your service. If you have already paid, please disregard this message. Should you have any questions regarding this bill, please do not hesitate to contact our support team, who will be happy to assist you with any queries you may have.",
     "80 words max. say invoices not bills.",
     "Hi,\n\nYour invoice is now overdue. Please pay it when you can to avoid any disruption. If you've already paid, ignore this. Questions? Reply to this email.",
     "ok")

conv(208, "Halvard changelog post", "2026-06-03",
     "changelog post for Halvard Systems release 4.2: recurring invoices, CSV export, dark mode, faster search, new API endpoints",
     "Release 4.2:\n- Recurring invoices\n- CSV export\n- Dark mode 🌙\n- Faster search",
     "no emojis. this time it's fine to use 5 bullets, it's a changelog. add the API one.",
     "Release 4.2:\n- Recurring invoices\n- CSV export\n- Dark mode\n- Faster search\n- New API endpoints",
     "ok")

conv(209, "Tallyhook sales email to agencies", "2026-06-18",
     "cold email to design agencies about Tallyhook",
     "Dear Sir or Madam,\n\nTallyhook is a robust invoicing platform built for agencies.",
     "Hey there not Dear. 'robust' is banned.",
     "Hey there,\n\nTallyhook gets agency invoices out the door in two minutes and chases late payers for you.",
     "ok")

conv(210, "Halvard support macro - refund", "2026-07-02",
     "support macro for a Halvard refund request",
     "Your refund has been processed by our team and it will be received by you within 5 to 7 business days. We appreciate your patience while this request was being handled by our billing department, and we apologize for any inconvenience that may have been caused by the delay in processing.",
     "too long. 80 words. use active voice.",
     "We've processed your refund. You'll get it within 5 to 7 business days. Sorry for the wait.",
     "ok")

conv(211, "Tallyhook landing page hero", "2026-07-21",
     "hero text for the Tallyhook landing page",
     "Invoicing that users love. Tallyhook helps users get paid faster.",
     "say customers, not users",
     "Invoicing your customers will actually pay. Tallyhook gets you paid faster.",
     "ok")

conv(212, "Halvard Systems hiring post", "2026-08-11",
     "rungboard post: Halvard Systems is hiring a senior backend engineer. Don't mention the Q3 pricing change",
     "I'm excited to share that I'm hiring a senior backend engineer to join me at Halvard Systems!",
     "use we, not I. it's a company.",
     "We're hiring a senior backend engineer at Halvard Systems. You'd own our payments pipeline and work with a team of nine. Remote in the US.",
     "ok")

conv(213, "Tallyhook downtime notice", "2026-09-09",
     "downtime notice: Tallyhook maintenance Saturday 2-4am ET",
     "Hey there,\n\nTallyhook will be down for maintenance this Saturday from 2 to 4am ET.\n\nThanks, the Tallyhook team",
     "for this one only skip the sign-off, it goes in the app banner",
     "Tallyhook will be down for maintenance this Saturday from 2 to 4am ET.",
     "ok")

# ---------------------------------------------------------------- Corvo Plumbing (US, dictated)
conv(301, "Corvo Plumbing water heater follow up", "2026-03-06",
     "write an email to Mrs Alvarez comma following up on her water heater install for Corvo Plumbing period",
     "Hi Mrs. Alvarez,\n\nThanks for choosing Corvo Plumbing for your water heater install! We hope everything is running smoothly. We pride ourselves on a hassle-free experience.\n\nBest,\nCorvo Plumbing",
     "never say hassle free period sign off with talk soon comma the Corvo crew period",
     "Hi Mrs. Alvarez,\n\nThanks for choosing Corvo Plumbing for your water heater install. We hope it's running well. If anything seems off, call us and we'll come back out.\n\nTalk soon, the Corvo crew",
     "that's good thanks")

conv(302, "Corvo Plumbing estimate email", "2026-03-19",
     "draft an estimate email for a bathroom repipe at the Nguyen house comma from Corvo Plumbing period",
     "Hey there!\n\nI hope this email finds you well! Thanks so much for having us out! Your bathroom repipe estimate comes to $4,200, which covers all materials, labor, permits, cleanup and a one-year warranty on our work! We can start as early as next Tuesday and expect the job to take about three days! Let us know if you have any questions at all!\n\nTalk soon, the Corvo crew",
     "keep it under sixty words period no exclamation marks period and never say I hope this email finds you well period",
     "Hi Mr. Nguyen,\n\nYour bathroom repipe estimate is $4,200, covering materials, labor, permits and a one-year warranty. We can start next Tuesday and expect three days.\n\nTalk soon, the Corvo crew",
     "good")

conv(303, "Corvo Plumbing commercial bid cover letter", "2026-04-02",
     "write a cover letter for our bid on the Riverside Plaza maintenance contract for Corvo Plumbing period",
     "Hey Riverside folks,\n\nWe'd love to handle your plumbing! We're a fun, friendly crew and we'd be stoked to work with you.",
     "this is too casual comma make it more professional period open with good morning comma",
     "Good morning,\n\nCorvo Plumbing would like to submit our bid for the Riverside Plaza maintenance contract. We have served commercial properties in the county for eleven years and hold all required licenses.\n\nTalk soon, the Corvo crew",
     "thanks")

conv(304, "Corvo Plumbing website services blurb", "2026-04-16",
     "write a services blurb for the Corvo Plumbing website period",
     "Our guys provide top-notch plumbing for homes and businesses, from leaks to full repipes.",
     "drop top notch period call them technicians not guys period",
     "Our licensed technicians handle plumbing for homes and businesses, from small leaks to full repipes.",
     "ok good")

conv(305, "Corvo Plumbing review thank you", "2026-05-03",
     "write a reply to a five star plainsearch review from Dana about Corvo Plumbing fixing her sump pump period",
     "Thanks so much, Dana! We're so glad we could help with your sump pump.\n\nCheers,\nCorvo",
     "end with quote talk soon comma the Corvo crew end quote period",
     "Thanks, Dana. We're glad we could get your sump pump running again before the storm.\n\nTalk soon, the Corvo crew",
     "good")

conv(306, "Corvo Plumbing appointment reminder text", "2026-05-20",
     "write an appointment reminder email for Corvo Plumbing customers period",
     "Hi there! Just a friendly reminder from your pals at Corvo Plumbing that we'll be stopping by tomorrow between 8 and 10am to take care of your plumbing needs. Please make sure someone over 18 is home, clear the area under the sink, and secure any pets. If you need to reschedule, just give us a call and we'll find a new time that works for you!",
     "sixty words max period",
     "Hi,\n\nCorvo Plumbing will arrive tomorrow between 8 and 10am. Please have an adult home, clear the area under the sink and secure pets. Need to reschedule? Call us.\n\nTalk soon, the Corvo crew",
     "good")

conv(307, "Corvo Plumbing drain cleaning promo", "2026-06-09",
     "write a promo email for Corvo Plumbing spring drain cleaning special period",
     "Spring is here! Get hassle-free drain cleaning from Corvo Plumbing for just $99!",
     "don't use the phrase hassle free period",
     "Spring drain cleaning from Corvo Plumbing is $99 through May. Book online or call the office.",
     "ok")

conv(308, "Corvo Plumbing emergency service email", "2026-07-01",
     "write an email about our new 24 hour emergency service at Corvo Plumbing period",
     "Big news! Corvo Plumbing now offers 24/7 emergency service! Burst pipe at 2am? We've got you!",
     "lose the exclamation points period",
     "Corvo Plumbing now offers 24-hour emergency service. If a pipe bursts at 2am, call our main number and a technician will be on the way.",
     "good")

conv(309, "Corvo Plumbing HOA letter", "2026-07-25",
     "write a letter to the Oakmont HOA board about Corvo Plumbing's annual inspection program period",
     "Hey Oakmont crew! Wanna make sure your pipes are good to go this winter? We got you.",
     "too casual period",
     "Dear Oakmont HOA Board,\n\nCorvo Plumbing offers an annual inspection program for HOA communities. We check main lines, shutoff valves and water heaters before winter.\n\nTalk soon, the Corvo crew",
     "thanks")

conv(310, "Corvo Plumbing full remodel quote", "2026-08-19",
     "write a quote email for the full kitchen and bath remodel at the Park house for Corvo Plumbing period",
     "Hi Ms. Park,\n\nYour quote is $18,500.\n\nTalk soon, the Corvo crew",
     "you don't have to keep it under sixty words this time comma it's the full quote period list every line item period don't mention the Henley Street job period",
     "Hi Ms. Park,\n\nHere is the full quote for your kitchen and bath remodel. Rough-in plumbing for the kitchen island sink: $3,200. Relocating the dishwasher line: $900. Full bathroom repipe: $4,200. New tankless water heater, installed: $3,800. Fixtures and finish plumbing: $4,100. Permits and inspections: $1,100. Cleanup and haul-away: $1,200. Total: $18,500.\n\nTalk soon, the Corvo crew",
     "good")

conv(311, "Corvo Plumbing job posting", "2026-09-12",
     "write a job posting for a licensed plumber at Corvo Plumbing period",
     "Corvo Plumbing is hiring! Join our awesome team!",
     "thanks that's fine actually",
     "Glad it works.",
     "")

# ---------------------------------------------------------------- Kovač Ceramics (UK market, non-native English)
conv(401, "Snapboard post Kovač Ceramics new mugs", "2026-03-08",
     "Please write snapboard post for Kovač Ceramics, we have new speckled mugs in shop",
     "New in at Kovač Ceramics: our speckled mugs, glazed in-house and fired in small batches. #ceramics #pottery #handmade #mug #speckled #stoneware #shopsmall #handmadeceramics",
     "too many hashtag, maximum 4 hashtag. and finish with Love, Kovač Ceramics",
     "New in: speckled mugs, glazed in-house and fired in small batches.\n\nLove, Kovač Ceramics\n\n#ceramics #pottery #handmade #stoneware",
     "thank you so much")

conv(402, "Kovač Ceramics newsletter to customers", "2026-03-22",
     "Write newsletter for my customers of Kovač Ceramics about spring workshop",
     "Hello everyone,\n\nWe are so excited to announce our spring wheel-throwing workshop! Our team can't wait to welcome you to the studio.",
     "begin with Dear friends. and write as I not we, it is only me in studio",
     "Dear friends,\n\nI'm running a spring wheel-throwing workshop in the studio and I'd love to see you there.",
     "yes good")

conv(403, "Kovac Ceramics shop description", "2026-04-07",
     "can you write shop description for Kovac Ceramics on Crafthaven",
     "Kovac Ceramics creates handmade stoneware in a small studio. Each piece is glazed in our signature colors and finished by hand. #pottery #ceramics #handmade #stoneware #crafthaven #gift",
     "we are in UK, english spelling please not american. not more than four hashtags please",
     "Kovac Ceramics makes handmade stoneware in a small studio. Each piece is glazed in signature colours and finished by hand. #pottery #ceramics #handmade #stoneware",
     "perfect")

conv(404, "Kovač Ceramics Christmas market post", "2026-04-28",
     "snapboard post Kovač Ceramics, we are at Christmas market Saturday",
     "Our artisanal ceramics are coming to the Christmas market — find us at stall 12 this Saturday 🎄✨🎁🧡",
     "artisanal is not good word, dont use. only 2 emoji maximum. please no long dash — em dash",
     "My ceramics are coming to the Christmas market. Find me at stall 12 this Saturday 🎄✨",
     "great")

conv(405, "Kovač Ceramics wholesale email", "2026-05-12",
     "email to a shop in Wexmoor who want wholesale from Kovač Ceramics",
     "Hi Sarah,\n\nThank you for your interest! Our pieces elevate any table setting.\n\nBest,\nAna",
     "never write elevate. sign off must be Love, Kovač Ceramics",
     "Hi Sarah,\n\nThank you for your interest. I'd be happy to send my wholesale price list and some photos of the current range.\n\nLove, Kovač Ceramics",
     "thanks")

conv(406, "Kovač Ceramics workshop caption", "2026-05-30",
     "short caption for photo from the workshop at Kovač Ceramics",
     "Hello all! What a wonderful day at the studio yesterday, where our wonderful students threw their very first pots on the wheel and learned how to centre the clay, open it up and pull the walls. We are so proud of everyone. #workshop #pottery",
     "start always Dear friends. caption under 50 words",
     "Dear friends, yesterday my students threw their first pots on the wheel. So proud of everyone. #workshop #pottery",
     "good")

conv(407, "Kovač Ceramics about me page", "2026-06-24",
     "write the about page for Kovač Ceramics website",
     "We are a small team of potters based in Ashwick, making functional stoneware for everyday use.",
     "I, not we",
     "I'm a potter based in Ashwick, making functional stoneware for everyday use.",
     "thank you")

conv(408, "Kovac Ceramics new glaze post", "2026-07-15",
     "write post about new glaze in Kovac Ceramics, colour is called Sea Fog",
     "Introducing Sea Fog, our new artisanal glaze, inspired by the northern coast.",
     "please no artisanal",
     "Introducing Sea Fog, my new glaze, inspired by the northern coast.",
     "good")

conv(409, "Kovač Ceramics market weekend post", "2026-08-21",
     "post for Kovač Ceramics christmas market weekend with all the info",
     "Find me at the market. #ceramics #pottery #handmade #christmasmarket",
     "for this post only you can use 6 hashtags, it is the big market. dont mention the kiln problem",
     "Find me at the Ashwick Christmas market this weekend, stall 12. #ceramics #pottery #handmade #christmasmarket #leeds #shopsmall",
     "thanks")

conv(410, "Kovač Ceramics customer reply broken mug", "2026-09-18",
     "reply to customer of Kovač Ceramics whose mug arrived broken",
     "Dear friends,\n\nI'm so sorry your mug arrived broken. I'll send a replacement today.\n\nLove, Kovač Ceramics",
     "good thank you",
     "You're welcome.",
     "")

# ---------------------------------------------------------------- unscoped chats with rules
conv(501, "Birthday message for my sister", "2026-04-11",
     "write a birthday message for my sister Hen, she's turning 30",
     "Happy 30th birthday, Hen! 🎉🎂 Wishing you a year full of love, laughter and adventure. You deserve the world! 🥳💖",
     "shorter, and no emojis",
     "Happy 30th, Hen. Love you loads.",
     "aw perfect")

conv(502, "Why do magpies chatter at my cat", "2026-05-09",
     "Why do magpies chatter at my cat every morning? Magpies seem to follow her around the garden",
     "Magpies are highly social corvids and will mob predators such as cats to drive them away from nests. The chattering call is an alarm signal that alerts other birds. In spring and early summer, when they have chicks, this behaviour is especially intense. They may also follow the cat to keep track of where it is, which is a common anti-predator strategy known as mobbing.",
     "shorter please",
     "Magpies mob cats to protect their nests. The chatter is an alarm call, and following her lets them keep an eye on the threat.",
     "thanks")

conv(503, "Cover letter for a friend", "2026-06-12",
     "help my friend write a cover letter for a junior analyst role at a bank",
     "Hey! I'm super keen on this analyst gig and reckon I'd crush it.",
     "more formal please, it's a bank",
     "Dear Hiring Manager,\n\nI am writing to apply for the Junior Analyst position.",
     "good")

conv(504, "Summarise this podcast episode", "2026-07-04",
     "summarise this podcast transcript about sleep and caffeine: [long transcript pasted]",
     "The episode explores how caffeine affects sleep. The host explains adenosine, half-life and timing, and argues that a cut-off of eight hours before bed works for most people.",
     "use bullet points not paragraphs, keep it to 5 bullets",
     "- Caffeine blocks adenosine\n- Half-life is about five hours\n- Cut off eight hours before bed\n- Tolerance varies\n- Decaf still has some caffeine",
     "thanks")

# ---------------------------------------------------------------- ordinary chats with no rules
conv(601, "Quick pasta for two", "2026-03-30",
     "what can I cook with pasta, lemons, parmesan and spinach for two people",
     "Lemon spinach pasta: cook 200g pasta, wilt the spinach in the pan with garlic, toss with lemon zest, juice, parmesan and a splash of pasta water.",
     "thanks, perfect",
     "Enjoy!")

conv(602, "Python list comprehension question", "2026-04-20",
     "how do I flatten a list of lists in python",
     "Use a nested comprehension: [x for sub in lists for x in sub], or itertools.chain.from_iterable(lists).",
     "why is the order of the for clauses like that?",
     "The clauses read in the same order as nested for loops: outer first, then inner.",
     "makes sense")

conv(603, "Packing list for Tarnholt", "2026-05-25",
     "packing list for 4 days in Tarnholt in June",
     "Light layers, comfortable walking shoes for the hills, sunscreen, a light jacket for evenings, and a reusable water bottle.",
     "can you add things for a day trip to Orrenval?",
     "For Orrenval: a warmer layer (it's cooler and misty), snacks, and your train tickets from Rossel.",
     "great thanks")

conv(604, "Explain compound interest", "2026-06-29",
     "explain compound interest like I'm 12",
     "Compound interest is when you earn interest on your interest. If you save £100 at 10%, next year you have £110, and the year after you earn 10% on £110, not £100.",
     "nice, thanks",
     "You're welcome.")

conv(605, "Cat name ideas", "2026-08-02",
     "name ideas for a grey kitten",
     "Smudge, Pebble, Ash, Mist, Earl Grey, Dusty, Storm.",
     "no, something funnier",
     "Sir Fluffington, Meowtini, Catrick Swayze, Purrlock Holmes.",
     "haha Purrlock it is")


def write_claude_code(home: Path):
    d = home / ".claude" / "projects" / "-home-dev-tallyhook"
    d.mkdir(parents=True, exist_ok=True)
    sid = "8e8e-cc-tallyhook"
    base = {"sessionId": sid, "cwd": "/home/dev/tallyhook", "version": "2.1.0"}
    lines = []

    def ev(t, ts, content, **kw):
        e = dict(base, type=t, timestamp=f"2026-10-01T10:{ts:02d}:00.000Z", message={"role": t, "content": content})
        e.update(kw)
        lines.append(json.dumps(e))

    ev("user", 0, "write a commit message for the Tallyhook CSV export change")
    ev("assistant", 1, [{"type": "text", "text": "Let me check the diff."}, {"type": "tool_use", "id": "tu1", "name": "Bash", "input": {"command": "git diff --stat"}}])
    ev("user", 2, [{"type": "tool_result", "tool_use_id": "tu1", "content": "src/export/csv.ts | 120 +++"}])
    ev("assistant", 3, [{"type": "text", "text": "✨ Added a brand new CSV export feature that lets customers download all of their invoices as a CSV file from the dashboard\n\nThis adds an export button and a background job."}])
    ev("user", 4, "keep the subject line under 72 characters. use imperative mood, 'Add' not 'Added'. no emojis.")
    ev("assistant", 5, [{"type": "text", "text": "Add CSV export for invoices\n\nAdds an export button to the dashboard and a background job that builds the file."}])
    ev("user", 6, "<command-name>/clear</command-name>", isMeta=True)
    ev("user", 7, "good. now the one for the dark mode fix")
    ev("assistant", 8, [{"type": "text", "text": "Fix dark mode contrast on invoice table\n\nRaises text contrast to meet WCAG AA."}])
    ev("user", 9, "ok")
    (d / f"{sid}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT / "export.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("conversations.json", json.dumps(CONVS, ensure_ascii=False, indent=1))
        z.writestr("users.json", json.dumps([{"uuid": "acc-rev8", "full_name": "Test User"}]))
    write_claude_code(OUT / "home")
    print(f"wrote {len(CONVS)} conversations to {OUT/'export.zip'} and one Claude Code session")


if __name__ == "__main__":
    main()

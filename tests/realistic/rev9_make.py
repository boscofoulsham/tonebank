#!/usr/bin/env python3
"""Round-9 reviewer generator. Writes an invented claude.ai export + one Claude Code session.

usage: python3 make.py OUTDIR
  OUTDIR/export.zip                (conversations.json inside)
  OUTDIR/conversations.json
  OUTDIR/home/.claude/projects/-home-dev-rotalo-app/<id>.jsonl
All businesses, people and places are invented.
"""
import json
import os
import sys
import uuid
import zipfile

H, A = "human", "assistant"

def u(seed):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "rev9tb/" + seed))

# Each chat: (id, title, date, [(sender, text), ...])
CHATS = []

def chat(cid, title, date, *turns):
    CHATS.append((cid, title, date, list(turns)))

# ---------------- Business A: Wrenfield Apiary (UK honey, rambling, typos) ----------------
chat("A01", "Wholesale honey email to a farm shop", "2026-02-02T09:10:00Z",
 (H, "can you write an email to Brackley Farm Shop offering them our spring honey for wholesale, we're Wrenfield Apiary in Marrowshire, small family beekeepers, we have about 300 jars spare"),
 (A, "Dear Sir or Madam,\n\nI hope you are well! My name is Nell and I run Wrenfield Apiary, a small family beekeeping business based in the rolling hills of Marrowshire. We have been producing raw, unfiltered honey for over fifteen years and we are absolutely delighted to be able to offer our spring harvest to a select number of independent retailers this year.\n\nOur spring honey is light, floral and creamy, gathered from hawthorn, apple blossom and oilseed. Every jar is extracted cold and never heated, so all the natural goodness stays in. We currently have around 300 jars available in 340g and 227g sizes, and we would love for Brackley Farm Shop to be one of our stockists. We can deliver locally free of charge and offer point-of-sale materials and tasting samples for your customers.\n\nIf this sounds of interest, I would be very happy to send over a price list and some samples at your convenience. Please do not hesitate to get in touch.\n\nBest regards,\nNell"),
 (H, "its far too long, keep it under 150 words. and sign off with Bee well, the Wrenfield hive not best regards"),
 (A, "Dear Brackley Farm Shop team,\n\nWe're Wrenfield Apiary, a small family beekeeping business in Marrowshire, and we have around 300 jars of this year's spring honey to offer for wholesale.\n\nIt's light, floral and creamy, from hawthorn and apple blossom, cold-extracted and never heated. We have 340g and 227g jars, can deliver locally for free, and can send tasting samples for your counter.\n\nWould you like a price list and a few samples?\n\nBee well,\nthe Wrenfield hive"),
 (H, "perfect thanks"),
)
chat("A02", "May newsletter intro", "2026-02-11T18:40:00Z",
 (H, "write the intro for wrenfield's may newsletter, about the first honey flow of the year, the bees went mad on the rapeseed"),
 (A, "Dear Valued Customers,\n\nWe are pleased to inform you that the first honey flow of the season has now commenced. Our colonies have been exceptionally productive on the local oilseed rape, and we anticipate that the first extraction will take place in the coming weeks. We would like to take this opportunity to thank you for your continued custom and to advise that pre-orders are now open.\n\nYours faithfully,\nWrenfield Apiary"),
 (H, "this is way too formal, its a newsletter for honey people not a letter from the bank. start it with Hello honey lovers"),
 (A, "Hello honey lovers,\n\nThe bees have gone a bit mad on the rapeseed this month, and the first honey flow of the year is well and truly on. The supers are filling up fast, so we'll be extracting in a couple of weeks. Pre-orders are open now if you want first dibs on the spring jars."),
 (H, "lovely"),
)
chat("A03", "Heather honey product description", "2026-02-20T12:00:00Z",
 (H, "Need a product description for our heather honey for the website, its thick and jelly like and quite strong"),
 (A, "Our heather honey has a rich, bold flavor and a deep amber color. I harvest it every August from hives I move up onto the moors, and its unique jelly-like texture comes from the heather nectar itself. It's perfect on toast, in porridge or simply by the spoonful."),
 (H, "its flavour and colour, we're a uk company, british spelling please. and from now on always write as we not I, there are three of us"),
 (A, "Our heather honey has a rich, bold flavour and a deep amber colour. We harvest it every August from hives we move up onto the moors, and its jelly-like texture comes from the heather nectar itself. Thick, strong and wonderful on toast or straight from the spoon."),
 (H, "thats it"),
)
chat("A04", "Reply to a deli asking about prices", "2026-03-03T10:25:00Z",
 (H, "Reply to Marta at Olive & Ash deli who asked about our prices, short and friendly. we're wrenfield apiary"),
 (A, "Hi Marta,\n\nThanks so much for getting in touch! Our honey is pure liquid gold, straight from our hives in Marrowshire. Our wholesale prices start at £4.20 for a 227g jar and £5.80 for a 340g jar, and we also do 1kg tubs of set honey.\n\nKind regards,\nNell"),
 (H, "pls dont call it liquid gold, its so naff. and sign off Bee well, the Wrenfield hive like always"),
 (A, "Hi Marta,\n\nThanks so much for getting in touch! Our honey comes straight from our hives in Marrowshire. Wholesale prices start at £4.20 for a 227g jar and £5.80 for a 340g jar, and we also do 1kg tubs of set honey. We also have a small amount of manuka-style blend at £9 a jar.\n\nBee well,\nthe Wrenfield hive"),
 (H, "also dont mention the price of the manuka blend yet, we havent decided"),
 (A, "Hi Marta,\n\nThanks so much for getting in touch! Our honey comes straight from our hives in Marrowshire. Wholesale prices start at £4.20 for a 227g jar and £5.80 for a 340g jar, and we also do 1kg tubs of set honey.\n\nBee well,\nthe Wrenfield hive"),
)
chat("A05", "Christmas gift box email", "2026-03-15T16:05:00Z",
 (H, "email to our regulars about the wrenfield christmas gift boxes, three jars plus a beeswax candle and a wooden dipper, £28"),
 (A, "Dear Customers,\n\nChristmas is coming!! And we have the perfect gift for the honey lover in your life! Our brand new Wrenfield Christmas gift box contains three of our most popular honeys (spring blossom, summer wildflower and our famous heather), a hand-poured beeswax candle and a turned wooden honey dipper, all wrapped in recycled paper and tied with ribbon! Each box costs just £28, and we can post them anywhere in the UK! Boxes are limited this year because the summer was so wet and the bees had a hard time, so we would really encourage you to order early to avoid disappointment! We will be taking orders from the first of November and posting up until the eighteenth of December, and local collection from the farm gate will be possible right up to Christmas Eve! Thank you so much for all your support this year!\n\nWarm wishes,\nNell"),
 (H, "too many exclamation marks, one exclamation mark max. and 150 words max. open with Hello honey lovers like the newsletter"),
 (A, "Hello honey lovers,\n\nOur Christmas gift boxes are back. Each one holds three of our honeys (spring blossom, summer wildflower and heather), a hand-poured beeswax candle and a wooden dipper, wrapped in recycled paper, for £28. We post anywhere in the UK until 18 December, and you can collect from the farm gate up to Christmas Eve. Boxes are limited after the wet summer, so order early!\n\nBee well,\nthe Wrenfield hive"),
 (H, "this time you can go a bit over the word count if you need to, the box contents list is long"),
 (A, "Understood. I'll keep it as it is for now; it's well within the limit, so there's room if you want to add anything."),
)
chat("A06", "Snapboard caption for swarm season", "2026-03-28T08:50:00Z",
 (H, "insta caption for swarm season for wrenfield apiary, if people see a swarm they should call us not kill them"),
 (A, "🐝🐝🐝 It's buzzworthy news, swarm season is here! 🌸🍯 If you spot a cluster of bees hanging from a branch, don't panic and please don't spray them. Give us a call and we'll come and rehome them for free! 🐝💛 #swarmseason #bees #beekeeping #herefordshire #savethebees"),
 (H, "never use buzzworthy, its cringe. and no more than two emojis"),
 (A, "Swarm season is here 🐝 If you spot a cluster of bees hanging from a branch, don't panic and please don't spray them. Give us a call and we'll come and rehome them for free 🍯 #swarmseason #bees #beekeeping #herefordshire #savethebees"),
 (H, "ta"),
)
chat("A07", "Follow-up to Brackley Farm Shop", "2026-04-09T14:30:00Z",
 (H, "they havent replied to the wholesale email, write a follow up to brackley farm shop from us at wrenfield"),
 (A, "Hi there,\n\nJust checking in to see if you had a chance to look at my email about our spring honey. We'd still love to be stocked at Brackley Farm Shop and can drop off samples any time.\n\nBest,\nNell"),
 (H, "dont start with just checking in, everyone hates that. and sign off Bee well, the Wrenfield hive"),
 (A, "Hi there,\n\nWe wrote a couple of weeks ago about stocking our spring honey at Brackley Farm Shop. We'd be glad to drop off a few sample jars this week if that would help you decide.\n\nBee well,\nthe Wrenfield hive"),
)
chat("A08", "Beeswax candle launch email", "2026-04-22T19:15:00Z",
 (H, "write an email announcing our new beeswax candles, wrenfield apiary, pillar and taper, made from our own wax"),
 (A, "Exciting news!!! I have been working away all winter on something new, and I'm so pleased to finally share it! I have hand-poured a small batch of pillar and taper candles from the wax my bees made last summer! They burn clean and slow and smell faintly of honey!\n\nWarm regards,\nNell"),
 (H, "only one ! please. and we not I"),
 (A, "We've been busy all winter, and we're pleased to share something new. We've hand-poured a small batch of pillar and taper candles from the wax our bees made last summer. They burn clean and slow and smell faintly of honey. Have a look in the shop!\n\nBee well,\nthe Wrenfield hive"),
 (H, "great"),
)
chat("A09", "Thank-you note to the Ledmoor fair organiser", "2026-05-06T11:45:00Z",
 (H, "thank you email to the Ledmoor summer fair organiser for having wrenfield at the fair, we sold out of comb honey"),
 (A, "Dear Sir,\n\nWe would like to formally express our gratitude for the opportunity to exhibit at the Ledmoor Summer Fair. The organization of the event was excellent and we were pleased to report that our comb honey sold out by mid-afternoon. We would welcome the opportunity to participate again next year.\n\nYours faithfully,\nWrenfield Apiary"),
 (H, "bit stiff, less formal please its a thank you not a complaint. and organisation with an s, british spelling"),
 (A, "Hi Jo,\n\nThank you so much for having us at the Ledmoor Summer Fair. The organisation was brilliant and our comb honey had sold out by mid-afternoon, so we went home very happy. We'd love to come back next year.\n\nBee well,\nthe Wrenfield hive"),
)
chat("A10", "Chatterwall post for the honey tasting day", "2026-05-19T09:00:00Z",
 (H, "chatterwall post for our honey tasting day at wrenfield on 14 september, 10 till 4, free entry"),
 (A, "Ever wondered what liquid gold really tastes like? Join us at Wrenfield Apiary on 14 September from 10 till 4 for our free honey tasting day. Try six different honeys, meet the bees (from a safe distance) and take home a jar or two."),
 (H, "no rhetorical questions and stop calling it liquid gold"),
 (A, "Come and taste six different honeys at Wrenfield Apiary on 14 September, 10 till 4, free entry. Meet the bees from a safe distance and take home a jar or two."),
)
chat("A11", "About us page", "2026-06-02T13:20:00Z",
 (H, "write an about us page for wrenfield apiary, three of us, started with two hives in 2010, now 60 hives across Marrowshire"),
 (A, "We started Wrenfield Apiary in 2010 with two hives inherited from Grandad Ted, whose old hives still stand at the bottom of the orchard. Today the three of us look after sixty colonies across Marrowshire, moving some to the heather each August."),
 (H, "remove the bit about grandad's hives, he'd hate that"),
 (A, "We started Wrenfield Apiary in 2010 with two hives. Today the three of us look after sixty colonies across Marrowshire, moving some to the heather each August."),
 (H, "great"),
)

# ---------------- Business B: Quennell Labs (US SaaS) + its product Rotalo ----------------
chat("B01", "Quennell Labs investor update", "2026-02-05T15:00:00Z",
 (H, "Draft a short investor update email from Quennell Labs. MRR up 12% this month, 41 new clinics, hired a second support engineer."),
 (A, "Dear Investors,\n\nI'm pleased to share our progress for February. Monthly recurring revenue grew 12% month over month, driven by 41 new clinic sign-ups, our strongest month since launch. Net revenue retention remains above 110%, and churn fell for the third consecutive month. On the team side, we hired a second support engineer, which has brought our median first-response time under two hours. Next month we will focus on the integrations roadmap, particularly the two practice-management systems our largest prospects have requested, and on preparing for the seed extension conversations we discussed in January. As always, introductions to multi-site physiotherapy groups are the most valuable help you can give us.\n\nBest regards,\nPriya Raman\nCEO, Quennell Labs"),
 (H, "Too long. 90 words max. Sign off: Cheers, the Rotalo team."),
 (A, "Hi all,\n\nFebruary in brief: MRR up 12%, 41 new clinics, churn down for the third month running. We hired a second support engineer and first-response time is now under two hours. Next up: two practice-management integrations and the seed extension. Intros to multi-site physio groups help most.\n\nCheers,\nthe Rotalo team"),
)
chat("B02", "Rotalo v2 launch email", "2026-02-14T17:30:00Z",
 (H, "Write the launch email for Rotalo v2 going to clinic owners. Key features: waitlist auto-fill, SMS reminders, two-way calendar sync."),
 (A, "Dear Clinic Owner,\n\nRotalo v2 is here, and it will revolutionize the way your front desk works. With automatic waitlist fill, SMS reminders and two-way calendar sync, empty slots fill themselves and no-shows drop.\n\nBest,\nThe Rotalo Team"),
 (H, "Don't say revolutionize. Open with Hi {{first_name}}."),
 (A, "Hi {{first_name}},\n\nRotalo v2 is here. Waitlist auto-fill puts patients into cancelled slots, SMS reminders cut no-shows, and two-way calendar sync keeps every diary in step.\n\nCheers,\nthe Rotalo team"),
)
chat("B03", "Quennell Labs onboarding sequence, email 1", "2026-02-25T10:10:00Z",
 (H, "My rules:\n- American spelling\n- no emojis\n- max 3 bullets\n\nWrite email 1 of the Quennell Labs onboarding sequence. Goal: get the clinic to import their patient list in the first day."),
 (A, "Hi {{first_name}},\n\nWelcome to Quennell Labs. The fastest way to see value is to import your patient list today:\n\n- Go to Settings > Import\n- Upload your CSV or connect your practice system\n- Check the preview and click Import\n\nIt takes about ten minutes.\n\nCheers,\nthe Rotalo team"),
 (H, "Good."),
)
chat("B04", "Rotalo Pro pricing page blurb", "2026-03-06T13:40:00Z",
 (H, "Pricing page blurb for Rotalo Pro. $149/month per location, unlimited practitioners, priority support."),
 (A, "Rotalo Pro is the best-in-class scheduling platform for growing physiotherapy practices. For $149 per location per month, you get unlimited practitioners, priority support with a dedicated success manager, advanced reporting on utilization and no-shows, custom intake forms, automated waitlist fill, two-way calendar sync with every major provider, and SMS and email reminders in your clinic's own voice. Whether you run one site or twenty, Rotalo Pro grows with you, and there are no setup fees, no long contracts and no surprise charges, ever. Start a free 30-day trial today and see why clinics across the country are switching."),
 (H, "Drop best-in-class. Keep it to 90 words."),
 (A, "Rotalo Pro is scheduling for growing physiotherapy practices. $149 per location per month gets you unlimited practitioners, priority support, utilization and no-show reports, custom intake forms, waitlist auto-fill, two-way calendar sync and SMS and email reminders. No setup fees, no long contracts. Start a free 30-day trial."),
)
chat("B05", "Quennell Labs Rungboard post: 500 clinics", "2026-03-18T09:30:00Z",
 (H, "Rungboard post: Quennell Labs just passed 500 clinics. Thank the team and the early customers."),
 (A, "Can you believe it? 🎉 Quennell Labs now powers scheduling for 500 clinics! 🚀 Huge thanks to our incredible team and to the early adopters who took a chance on us. 🙏"),
 (H, "No emojis. No rhetorical questions either."),
 (A, "Quennell Labs now runs scheduling for 500 clinics. Thank you to our team, and to the early clinics who trusted a product with a handful of users and a lot of promises."),
)
chat("B06", "Rotalo win-back email for cancelled accounts", "2026-04-01T11:00:00Z",
 (H, "Email to Rotalo customers who cancelled in the last 90 days. Win them back with the new waitlist feature."),
 (A, "Hi there,\n\nWe noticed you left Rotalo recently, and we wanted to let our valued customers know about our new waitlist feature, which fills cancelled slots automatically. Come back this month and get 30 days free.\n\nThanks,\nPriya"),
 (H, "Call them clinics, not customers. Sign off with Cheers, the Rotalo team."),
 (A, "Hi there,\n\nSince you left, Rotalo has learned to fill cancelled slots on its own: the new waitlist sends the gap to the next patient by SMS. Clinics that come back this month get 30 days free.\n\nCheers,\nthe Rotalo team"),
)
chat("B07", "Webinar invite for Rotalo users from Quennell Labs", "2026-04-15T16:20:00Z",
 (H, "Webinar invite for Rotalo users from Quennell Labs: 'Cutting no-shows in half', May 6, 1pm ET."),
 (A, "Dear user,\n\nA webinar will be hosted by the Quennell Labs team on May 6 at 1pm ET. Strategies for reducing no-shows will be presented, and questions will be answered by our product specialists.\n\nRegards,\nQuennell Labs"),
 (H, "Use active voice. And open with Hi {{first_name}}, same as always."),
 (A, "Hi {{first_name}},\n\nJoin us on May 6 at 1pm ET for 'Cutting no-shows in half'. We'll show the reminder settings our best clinics use, and our product team will take your questions live.\n\nCheers,\nthe Rotalo team"),
)
chat("B08", "Rotalo help article: rescheduling", "2026-04-29T10:05:00Z",
 (H, "Help article: how to reschedule an appointment in Rotalo."),
 (A, "To reschedule an appointment, open the colour-coded calendar and drag the appointment to a new slot. Rotalo will ask whether to notify the patient. If the slot was cancelled, the waitlist will offer it to the next patient automatically. Cancelled appointments stay greyed out for your records."),
 (H, "We're a US company. American spelling: color, not colour, grayed not greyed."),
 (A, "To reschedule an appointment, open the color-coded calendar and drag the appointment to a new slot. Rotalo will ask whether to notify the patient. If the slot was canceled, the waitlist will offer it to the next patient automatically. Canceled appointments stay grayed out for your records."),
)
chat("B09", "Follow-up to Harbourview Physio after the demo", "2026-05-12T14:45:00Z",
 (H, "Follow-up email from Quennell Labs to Dana at Harbourview Physio after yesterday's demo."),
 (A, "Hi Dana,\n\nJust checking in after our demo yesterday. Rotalo will revolutionize how Harbourview handles cancellations. Let me know if you have any questions.\n\nBest,\nPriya"),
 (H, "Never 'just checking in'. And no revolutionize, I keep saying this."),
 (A, "Hi Dana,\n\nThanks for your time yesterday. You mentioned Mondays lose four or five slots to late cancellations; the waitlist would offer each of those to the next patient by SMS. Happy to set up a two-week trial for Harbourview.\n\nCheers,\nthe Rotalo team"),
)
chat("B10", "Rotalo 2.3 release notes", "2026-05-27T09:15:00Z",
 (H, "Release notes for Rotalo 2.3: bulk reschedule, Spanish SMS templates, faster calendar load."),
 (A, "Rotalo 2.3 makes life easier for our customers:\n- Bulk reschedule: move a whole day of appointments in one step\n- Spanish SMS templates for reminders\n- The calendar now loads twice as fast"),
 (H, "clinics not customers."),
 (A, "Rotalo 2.3 makes life easier for clinics:\n- Bulk reschedule: move a whole day of appointments in one step\n- Spanish SMS templates for reminders\n- The calendar now loads twice as fast"),
)
chat("B11", "Quennell Labs support engineer job ad", "2026-06-08T12:00:00Z",
 (H, "Job ad for a support engineer at Quennell Labs. Remote, US time zones, SQL a plus."),
 (A, "Quennell Labs is hiring a Support Engineer (remote, US time zones). You'll help clinics get the most out of our scheduling product, debug integrations and turn tickets into product fixes. SQL is a plus. Salary $85k–$100k plus equity."),
 (H, "Don't mention the salary band yet, we're still deciding."),
 (A, "Quennell Labs is hiring a Support Engineer (remote, US time zones). You'll help clinics get the most out of our scheduling product, debug integrations and turn tickets into product fixes. SQL is a plus."),
 (H, "thanks"),
)

# ---------------- Business C: Søndergård Tailoring (UK bespoke tailor, solo, sometimes types Sondergard) ----------------
chat("C01", "Søndergård Tailoring fitting reminder email", "2026-02-08T10:30:00Z",
 (H, "Write a reminder email for a client's second fitting at Søndergård Tailoring, Thursday at 3pm."),
 (A, "Dear valued customer,\n\nWe look forward to welcoming you back to Søndergård Tailoring on Thursday at 3pm for your second fitting. Our team will have your garment ready for adjustments.\n\nKind regards,\nThe Søndergård Team"),
 (H, "It's just me, so use I not we. Sign off With thanks, Mads at Søndergård."),
 (A, "Dear Mr Achebe,\n\nI look forward to seeing you on Thursday at 3pm for your second fitting. I'll have the jacket basted and ready to adjust.\n\nWith thanks,\nMads at Søndergård"),
)
chat("C02", "Autumn cloth arrivals email", "2026-02-22T09:00:00Z",
 (H, "Email to my mailing list: the autumn tweeds and flannels have arrived at Søndergård."),
 (A, "Hi all,\n\nTimeless cloth for timeless gentlemen: the autumn bunches have landed at Søndergård Tailoring. This season I've brought in Harris and Shetland tweeds in heather, moss and slate, a run of soft grey and navy flannels from a small Ridingshire mill, and a handful of heavier overcoatings for those who want one coat to last twenty winters. Every length is limited, and once a cloth has gone I won't be able to get it again until next year. Drop in to the shop on Park Row to see and handle them, or reply to this email and I'll post you a few swatches of the ones that catch your eye.\n\nWith thanks,\nMads at Søndergård"),
 (H, "Start with Good morning. Don't use timeless, everyone in tailoring says it. And keep it under 70 words."),
 (A, "Good morning,\n\nThe autumn cloth has arrived: Harris and Shetland tweeds in heather, moss and slate, soft grey and navy flannels, and a few heavy overcoatings. Lengths are limited. Come to Park Row to handle them, or reply and I'll post swatches.\n\nWith thanks,\nMads at Søndergård"),
)
chat("C03", "Sondergard website: about the cutter", "2026-03-09T20:10:00Z",
 (H, "about page for sondergard tailoring, about me as the cutter, trained in london, moved to bristol in 2019"),
 (A, "I trained as a cutter in Aldermoor, where I specialized in soft-shouldered jackets, and opened my own workroom in Cobbleford in 2019. I cut every pattern by hand and choose each color and cloth with the client."),
 (H, "British spelling please. specialised, colour."),
 (A, "I trained as a cutter in Aldermoor, where I specialised in soft-shouldered jackets, and opened my own workroom in Cobbleford in 2019. I cut every pattern by hand and choose each colour and cloth with the client."),
)
chat("C04", "Snapboard caption: a finished overcoat", "2026-03-24T18:00:00Z",
 (H, "Snapboard caption for a finished overcoat in navy melton, Søndergård Tailoring."),
 (A, "Who says winter has to be dull? 🧥✨🔥🙌🎉 We are proud to present this navy melton overcoat, cut and sewn entirely in our Cobbleford workroom."),
 (H, "No rhetorical questions. I, not we. Three emojis at most."),
 (A, "Navy melton overcoat, cut and sewn by hand in my Cobbleford workroom 🧥✂️ Twenty winters in it, at least ❄️"),
)
chat("C05", "Søndergård deposit policy email", "2026-04-07T11:20:00Z",
 (H, "Email explaining my deposit policy to a new customer: 50% on ordering, rest at final fitting."),
 (A, "Dear customer,\n\nThank you for choosing Søndergård Tailoring. As is standard, we require a 50% deposit when the order is placed, with the balance due at the final fitting.\n\nBest wishes,\nSøndergård Tailoring"),
 (H, "Clients, not customers. And sign off With thanks, Mads at Søndergård like I always do."),
 (A, "Dear Ms Varga,\n\nThank you for your order. I take a 50% deposit when the cloth is ordered, and the balance at the final fitting.\n\nWith thanks,\nMads at Søndergård"),
)
chat("C06", "søndergård christmas opening hours", "2026-04-20T09:40:00Z",
 (H, "christmas opening hours email for søndergård, closed 24 dec to 2 jan, last orders for christmas delivery 20 nov"),
 (A, "Hello everyone,\n\nOur timeless service continues through the festive season. The workroom will close on 24 December and reopen on 2 January. Last orders for Christmas delivery are 20 November.\n\nWith thanks,\nMads at Søndergård"),
 (H, "good morning as the greeting please. no timeless."),
 (A, "Good morning,\n\nThe workroom closes on 24 December and reopens on 2 January. Last orders for Christmas delivery are 20 November.\n\nWith thanks,\nMads at Søndergård"),
)
chat("C07", "Sondergard wedding suit package email", "2026-05-04T08:15:00Z",
 (H, "write an email about the wedding suit package at sondergard tailoring period three fittings comma groom and two ushers comma from two thousand four hundred pounds period"),
 (A, "Dear Sir or Madam,\n\nIt is with great pleasure that I present the Søndergård wedding package. The package comprises a bespoke suit for the groom together with matching suits for two ushers, each made entirely by hand in the Cobbleford workroom. Each garment is fitted three times to ensure an impeccable result on the day. The package is available from £2,400, and I would recommend that commissions are placed no later than four months before the wedding in order to allow sufficient time for the cloth to be ordered and the fittings to be completed. I would be delighted to arrange an initial consultation at your convenience.\n\nWith thanks,\nMads at Søndergård"),
 (H, "this is too stiff comma make it a bit more relaxed period and keep it under seventy words period"),
 (A, "Good morning,\n\nGetting married? My wedding package covers a suit for the groom and two ushers, all made by hand in Cobbleford with three fittings each, from £2,400. Book four months ahead so there's time for cloth and fittings. Pop in for a chat.\n\nWith thanks,\nMads at Søndergård"),
)
chat("C08", "Snapboard caption: new cloth swatches", "2026-05-21T17:50:00Z",
 (H, "insta caption showing the new cloth swatches at Søndergård, summer linens and fresco"),
 (A, "Fresh cloth just landed 🧵✂️🧥👔🎩😍 Summer linens and fresco in the workroom now, come and have a feel."),
 (H, "max three emojis"),
 (A, "Fresh cloth just landed 🧵✂️ Summer linens and fresco in the workroom now, come and have a feel 👔"),
)
chat("C09", "Reply to a client about a late jacket", "2026-06-10T10:00:00Z",
 (H, "Reply to a client whose jacket is a week late. Søndergård Tailoring. He's been coming to me for years."),
 (A, "Dear Customer,\n\nWe regret to inform you that the completion of your garment has been delayed due to a disruption at the cloth mill. The delay of the garment shall be approximately one week.\n\nWith thanks,\nMads at Søndergård"),
 (H, "Clients not customers. Less formal, he's a regular. Don't mention the mill strike."),
 (A, "Hi Tom,\n\nI'm sorry, your jacket is running about a week behind. I'll ring you as soon as it's ready for the last fitting.\n\nWith thanks,\nMads at Søndergård"),
)

# ---------------- Business D: Tarnwick Removals (6 chats, dictated, lower-case) ----------------
chat("D01", "Tarnwick Removals quote email", "2026-03-01T07:30:00Z",
 (H, "write a quote email for a two bed flat move from bath to bristol for tarnwick removals comma price is four hundred and fifty pounds period"),
 (A, "Hi there!\n\nGreat news! We can move your two-bed flat from Wexmoor to Cobbleford for £450, including loading, transport and unloading! Just let us know a date that suits!\n\nCheers,\nTom"),
 (H, "no exclamation marks period sign off with kind regards comma tarnwick removals period"),
 (A, "Hello,\n\nWe can move your two-bed flat from Wexmoor to Cobbleford for £450, including loading, transport and unloading. Please let us know a date that suits you.\n\nKind regards,\nTarnwick Removals"),
)
chat("D02", "Chatterwall ad for a removals firm", "2026-03-20T07:45:00Z",
 (H, "chatterwall ad for tarnwick removals comma we do house moves across the south west period"),
 (A, "No job too big or too small! Hey folks, moving house? We've got you covered across the whole South West, from a studio flat to a five-bed farmhouse. Give us a shout!"),
 (H, "too casual comma make it more formal period and dont use no job too big period"),
 (A, "Tarnwick Removals provides house moves across the South West, from studio flats to five-bedroom homes. Fully insured, experienced crews. Contact us for a free quote."),
)
chat("D03", "Moving date confirmation email", "2026-04-11T07:20:00Z",
 (H, "email confirming the moving date for mrs okafor's move on the third of june from tarnwick period"),
 (A, "Hey Mrs Okafor,\n\nJust a quick note to confirm that your move is booked in for 3 June! Our crew of three will arrive at 8am with the large van, and we'll start with the furniture in the upstairs rooms before moving on to the kitchen and the garage. Please make sure that parking is available outside the property, as we'll need space for a 7.5 tonne vehicle, and that any items you are taking yourself are clearly marked. Our insurance covers goods in transit up to £50,000, and a copy of the policy is attached for your records. If anything changes, please let us know as soon as possible so we can adjust the schedule.\n\nThanks,\nTom"),
 (H, "open with dear customer period keep it under a hundred words period sign off kind regards comma tarnwick removals period for this one leave out the insurance paragraph period"),
 (A, "Dear customer,\n\nThis is to confirm your move on 3 June. Our crew of three will arrive at 8am with the large van and start upstairs. Please keep parking free outside for a 7.5 tonne vehicle and mark anything you are moving yourself. If anything changes, let us know.\n\nKind regards,\nTarnwick Removals"),
)
chat("D04", "Tarnwick Removals packing service email", "2026-05-02T07:10:00Z",
 (H, "email about our new packing service for tarnwick customers period we bring boxes and pack everything the day before period"),
 (A, "Stress-free packing is here! The day before your move, our team will arrive with all the boxes, paper and tape you need and pack your whole home for you!"),
 (H, "no exclamation marks period never say stress free period"),
 (A, "Our new packing service: the day before your move, our team arrives with boxes, paper and tape and packs your home for you."),
)
chat("D05", "Follow-up on an unanswered moving quote", "2026-05-23T07:35:00Z",
 (H, "follow up on the quote we sent to the hendersons from tarnwick removals period"),
 (A, "Hi,\n\nJust checking in on the quote we sent last week. We're a friendly bunch and would love to help with your move.\n\nThanks,\nTom"),
 (H, "dont say just checking in period this needs to be more formal comma it is a quote period"),
 (A, "Dear Mr and Mrs Henderson,\n\nFurther to our quotation of 16 May, we would be pleased to confirm a date for your move at your convenience.\n\nKind regards,\nTarnwick Removals"),
)
chat("D06", "Storage options email", "2026-06-14T07:05:00Z",
 (H, "email explaining storage options at tarnwick removals period"),
 (A, "Stress-free storage for every stage of your move. Whether you are between homes, renovating, or simply short of space, we offer secure, dry containerised storage at our depot near Kelmsham. Each container holds the contents of a typical two-bedroom home, is sealed in your presence, and can only be opened with you or your written permission. Storage is charged weekly, with a minimum of four weeks, and we can collect from your home, store, and deliver to your new address as a single booking. Insurance cover is included while your goods are in our care, and you can visit your container by appointment."),
 (H, "under a hundred words please period and no stress free period"),
 (A, "We offer secure, dry containerised storage at our depot near Kelmsham. Each container holds a typical two-bedroom home, is sealed in front of you and opened only with your permission. Storage is charged weekly, minimum four weeks, and we can collect, store and deliver as one booking. Insurance is included, and you can visit by appointment."),
)

# ---------------- General chats (no business) ----------------
chat("G01", "Best man speech", "2026-03-12T21:00:00Z",
 (H, "write a best man speech for my mate Leon, we met at uni, he once got lost in Flatpackia for three hours"),
 (A, "Ladies and gentlemen, Leon and I share a rich tapestry of memories, from our first week at university to the infamous three hours he spent lost in FLATPACKIA."),
 (H, "dont say tapestry, nobody talks like that. and make it funnier"),
 (A, "Ladies and gentlemen, I've known Leon since freshers' week, which means I was there for the three hours he spent lost in FLATPACKIA, looking for the exit and finding only more candles."),
)
chat("G02", "Letter to the council about bin collections", "2026-04-03T19:30:00Z",
 (H, "letter to the council complaining that our recycling hasn't been collected for 3 weeks"),
 (A, "I am writing in utter despair. For three weeks now our recycling has sat rotting on the pavement, an insult to every taxpayer on this street."),
 (H, "too emotional, keep it factual"),
 (A, "I am writing to report that the recycling on our street has not been collected for three weeks, since 13 March. Please let me know when it will be collected."),
)
chat("G03", "Birthday message for Zoë", "2026-05-15T22:10:00Z",
 (H, "birthday message for my sister Zoë, she's 30"),
 (A, "Happy 30th to the most amazing, wonderful, sparkling sister in the whole universe! You light up every room!"),
 (H, "less cheesy please"),
 (A, "Happy 30th, Zoë. Thanks for still answering my calls after three decades of me. Drinks are on me."),
)
chat("N01", "Honey flapjack recipe", "2026-03-30T15:00:00Z",
 (H, "recipe for flapjacks using honey instead of golden syrup"),
 (A, "Melt 125g butter with 100g light brown sugar and 4 tbsp honey, stir in 250g oats, press into a lined tin and bake at 180C for 20 to 25 minutes."),
 (H, "thanks, perfect"),
)
chat("N02", "How tides work", "2026-04-26T10:00:00Z",
 (H, "how do tides work, simply"),
 (A, "The Moon's gravity pulls the ocean towards it, making a bulge on the near side and another on the far side. As the Earth turns, places pass through both bulges, so most coasts get two high tides a day."),
 (H, "makes sense, thank you"),
)
chat("N03", "Python list comprehension question", "2026-06-01T20:00:00Z",
 (H, "whats the list comprehension for squaring only the even numbers in a list"),
 (A, "[x * x for x in numbers if x % 2 == 0]"),
 (H, "cheers"),
)


def to_message(i, cid, sender, text, date):
    # Alternate between the text-only and content-block shapes, and add empty attachments.
    m = {"uuid": u(f"{cid}-{i}"), "sender": sender, "created_at": date, "updated_at": date,
         "attachments": [], "files": []}
    if i % 2 == 0:
        m["text"] = text
        m["content"] = [{"type": "text", "text": text}]
    else:
        m["text"] = ""
        m["content"] = [{"type": "text", "text": text, "citations": []}]
    return m


def build(out):
    os.makedirs(out, exist_ok=True)
    convs = []
    for cid, title, date, turns in CHATS:
        convs.append({
            "uuid": u(cid), "name": title, "created_at": date, "updated_at": date,
            "account": {"uuid": u("account")},
            "chat_messages": [to_message(i, cid, s, t, date) for i, (s, t) in enumerate(turns)],
        })
    data = json.dumps(convs, ensure_ascii=False, indent=1)
    with open(os.path.join(out, "conversations.json"), "w", encoding="utf-8") as f:
        f.write(data)
    with zipfile.ZipFile(os.path.join(out, "export.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("conversations.json", data)
        z.writestr("users.json", json.dumps([{"uuid": u("account"), "full_name": "Test User"}]))
        z.writestr("projects.json", "[]")

    # Claude Code session in the Rotalo repo, with a preamble, tool use and meta lines.
    sid = u("cc-session")
    d = os.path.join(out, "home", ".claude", "projects", "-home-dev-rotalo-app")
    os.makedirs(d, exist_ok=True)
    base = {"sessionId": sid, "cwd": "/home/dev/rotalo-app", "version": "2.1.0", "gitBranch": "reminders"}
    ev = []
    def add(t, ts, msg, **kw):
        e = dict(base, type=t, timestamp=f"2026-05-30T10:{ts}:00.000Z", uuid=u(f"cc-{len(ev)}"), message=msg)
        e.update(kw)
        ev.append(e)
    add("user", "00", {"role": "user", "content": "write a commit message for the reminders refactor in rotalo"})
    add("assistant", "01", {"role": "assistant", "content": [
        {"type": "text", "text": "Let me look at the staged changes first."},
        {"type": "tool_use", "id": "toolu_1", "name": "Bash", "input": {"command": "git diff --cached --stat"}}]})
    add("user", "02", {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_1",
        "content": " src/reminders/scheduler.ts | 120 ++++---\n src/reminders/sms.ts | 40 +-"}]})
    add("user", "02", {"role": "user", "content": "<local-command-stdout>ok</local-command-stdout>"}, isMeta=True)
    add("assistant", "03", {"role": "assistant", "content": [
        {"type": "text", "text": "Here's a commit message:\n\n\U0001F527 Refactored the reminder scheduler so that it now batches outgoing SMS sends and automatically retries the failed ones\n\nThe scheduler previously sent one SMS per appointment and dropped failures."}]})
    add("user", "04", {"role": "user", "content": "commit subject under 50 chars, imperative mood, no emojis."})
    add("assistant", "05", {"role": "assistant", "content": [
        {"type": "text", "text": "Batch reminder SMS sends and retry failures\n\nThe scheduler previously sent one SMS per appointment and dropped failures."}]})
    add("user", "06", {"role": "user", "content": "good, commit it"})
    with open(os.path.join(d, sid + ".jsonl"), "w", encoding="utf-8") as f:
        for e in ev:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(f"wrote {len(convs)} claude.ai chats and 1 Claude Code session to {out}")


if __name__ == "__main__":
    build(sys.argv[1])

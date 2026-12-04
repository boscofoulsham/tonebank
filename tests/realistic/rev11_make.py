"""Review-11 held-out export generator (invented data only; written by the round-11 reviewer, kept as a regression set).
Usage: python3 make.py OUTDIR   -> OUTDIR/export.zip and OUTDIR/claude/projects/...
"""
import json, sys, zipfile
from pathlib import Path

OUT = Path(sys.argv[1])
H, A = "human", "assistant"
FILL = ("We keep things simple and we answer every message ourselves. "
        "Orders placed before noon usually go out the same day. ")

def long(base, n=2):
    return base + " " + FILL * n

CONVS = []
def chat(cid, title, date, turns):
    CONVS.append((cid, title, date, turns))

# ---------------- A: Brøsund Apiary (UK honey, solo beekeeper Tove) ----------------
chat("A01", "Brøsund Apiary wholesale email to deli", "2026-03-02", [
 (H, "write an email for brøsund apiary to the Marlowe Street Deli offering them our heather honey wholesale"),
 (A, long("Dear Sir or Madam,\n\nWe at Brøsund Apiary are delighted to introduce our heritage heather honey! Without further ado, we would like to offer you wholesale terms on our range. We believe our product would complement your shelves.", 3) + "\n\nYours faithfully,\nBrøsund Apiary"),
 (H, "way too stiff, loosen it up. and keep it under 90 words, deli owners skim. its just me so I not we"),
 (A, "Hi there,\n\nI'm Tove from Brøsund Apiary. I keep bees on the moors and I'd love to get my heather honey onto your shelves. I can do wholesale jars from twelve upwards and I'll drop samples round whenever suits.\n\nStay sweet,\nTove"),
 (H, "good. sign off Stay sweet, Tove always"),
 (A, "Noted, I'll sign off with 'Stay sweet, Tove'."),
])
chat("A02", "Honey hamper launch email", "2026-03-06", [
 (H, "Draft a newsletter email announcing the Brøsund christmas hampers"),
 (A, long("Hello honey lovers!\n\nWithout further ado, we are thrilled to announce our heritage hamper collection! Each hamper is a curated honey flight with three jars, a dipper and a beeswax candle. We have organized the range by flavor.", 2) + "\n\nBest wishes,\nThe Brøsund Team"),
 (H, "no exclamation marks. dont use witout further ado. and brittish spelling please, organised and flavour"),
 (A, "Hello,\n\nThe Brøsund hampers are here. Each one is a curated honey flight: three jars, a dipper and a beeswax candle, organised by flavour. I pack every one myself.\n\nStay sweet,\nTove"),
 (H, "lovely thanks"),
])
chat("A03", "Farmers market sign copy", "2026-03-11", [
 (H, "need a short blurb for my brosund apiary stall sign at the farmers market"),
 (A, "Brøsund Apiary: heritage honey, handled with love by our family of beekeepers since 2019. We are proud to share our craft with you!"),
 (H, "dont call it heritage, its not, I started in 2019. and we -> I, its just me"),
 (A, "Brøsund Apiary: raw honey from my own hives on the moor. I've kept bees here since 2019."),
 (H, "perfect"),
])
chat("A04", "Reply to honey complaint", "2026-03-15", [
 (H, "a customer says the brøsund jar arrived crystallised, write a reply"),
 (A, long("Dear valued customer,\n\nWe sincerely apologise for any inconvenience caused. Crystallisation is a natural process! We would be happy to provide guidance on restoring the honey to its liquid state.", 3) + "\n\nKind regards,\nBrøsund Apiary"),
 (H, "Too formal again, less formal pls its a regular. Under 90 words. And never use heritage, I keep saying this"),
 (A, "Hi Jo,\n\nSorry the jar set on you. That's just raw honey being raw. Pop it in a warm water bath for ten minutes and it'll run again. If it doesn't, tell me and I'll swap it.\n\nStay sweet,\nTove"),
 (H, "thanks"),
])
chat("A05", "Brøsund pollinator open day email", "2026-03-22", [
 (H, "email inviting local schools to the Brøsund Apiary open day"),
 (A, long("Dear Headteacher,\n\nWithout further ado, we invite you to our pollinator open day! Our morning ritual of hive checks is a wonderful learning experience for children. We will provide protective suits.", 2) + "\n\nWarm regards,\nBrøsund Apiary"),
 (H, "never use without further ado. Also no ritual, it sounds like a cult. Dont mention the Ludlow stall this time."),
 (A, "Hello,\n\nI'm opening my hives to school groups on 14 May. Children can watch a hive check from behind the mesh, taste honey from the comb and plant wildflowers. Suits are provided.\n\nStay sweet,\nTove"),
])
chat("A06", "Snapboard caption for brøsund comb honey", "2026-04-01", [
 (H, "snapboard caption for brøsund comb honey, short"),
 (A, "Golden, glorious comb honey is back! Our heritage method makes every bite a ritual worth savouring!"),
 (H, "no exclamation marks at all, they look desperate. and drop ritual"),
 (A, "Comb honey is back on the stall. Cut straight from the frame, wax and all."),
])
chat("A07", "Restaurant supply follow up", "2026-04-08", [
 (H, "follow up email to the Fenwick Arms chef about brosund honey for their cheeseboard"),
 (A, long("Dear Chef,\n\nWe hope our previous correspondence reached you. We would welcome the opportunity to discuss a curated supply arrangement.", 2) + "\n\nKind regards,\nThe Brøsund Apiary Team"),
 (H, "make it under 90 words and use British spelling, also its I not we, theres only me"),
 (A, "Hi Chef,\n\nJust following up on the honey for your cheeseboard. I can do a curated trio of heather, borage and wildflower in 340g jars, delivered fortnightly. Happy to bring samples round on a Monday.\n\nStay sweet,\nTove"),
 (H, "spot on"),
])
chat("A08", "Brøsund price list email", "2026-04-14", [
 (H, "write the email that goes with my new brøsund price list. keep paragraphs to two sentences"),
 (A, long("Hello,\n\nPlease find attached our updated price list. Prices reflect our handmade approach and the nectar of the gods that is heather honey. We have kept increases to a minimum.", 2) + "\n\nStay sweet,\nTove"),
 (H, "never say nectar of the gods. bit shorter"),
 (A, "Hello,\n\nMy new price list is attached. Prices are up 20p a jar because of the wet summer.\n\nStay sweet,\nTove"),
])
chat("A09", "brøsund wedding favours enquiry reply", "2026-04-20", [
 (H, "reply to a couple asking about honey wedding favours from brøsund"),
 (A, "Dear Couple,\n\nCongratulations on your upcoming nuptials! We offer a curated range of miniature honey jars for weddings.\n\nBest regards,\nThe Brøsund Team"),
 (H, "less formal please, and sign off cheers, tove. no wait: stay sweet, tove"),
 (A, "Hi both,\n\nCongratulations. I do 40g favour jars with a little card tied on, from 60p each. Tell me your date and numbers and I'll put some aside.\n\nStay sweet,\nTove"),
])
chat("A10", "Bee talk poster", "2026-04-27", [
 (H, "Poster text for a talk I'm giving at the village hall about bees, Brøsund Apiary"),
 (A, "Join us for an evening with the bees! Brøsund Apiary presents a talk on the secret life of the hive."),
 (H, "lose the exclamation mark, and its me not us"),
 (A, "An evening with the bees. Tove of Brøsund Apiary talks about the secret life of the hive. Village hall, 7pm, Thursday 21 May."),
])

# ---------------- B: Weißdorn Labs + Plinthly (US SaaS, team) ----------------
chat("B01", "Plinthly launch email to beta users", "2026-03-03", [
 (H, "Write a launch email for Plinthly, the inventory app from Weißdorn Labs, to our beta users."),
 (A, long("Hi team,\n\nWithout further ado, Plinthly is live! Our beautiful, best-in-class dashboards give you a heritage-grade view of stock. Cheers to a sweet launch.", 2) + "\n\nCheers,\nThe Plinthly team"),
 (H, "Don't say without further ado. Don't say best-in-class. Keep it under 60 words since these are busy ops managers."),
 (A, "Hi team,\n\nPlinthly is live. You can see stock across every warehouse on one screen and set reorder alerts in two clicks. Your beta data has carried over.\n\nThe Plinthly team at Weißdorn Labs"),
 (H, "Good."),
])
chat("B02", "Weißdorn Labs investor update", "2026-03-09", [
 (H, "Draft our monthly investor update for Weißdorn Labs. Plinthly hit 400 paying accounts."),
 (A, long("Hi everyone,\n\nWhat a sweet month! I am delighted to share that Plinthly reached 400 paying accounts. I believe our heritage of craft is paying off. Our customer journey has been optimised.", 2) + "\n\nCheers,\nAnneliese"),
 (H, "Use American spelling, optimized not optimised. Use we, not I, it's a team update. And never say sweet, investors hate it."),
 (A, "Hi everyone,\n\nWe reached 400 paying accounts on Plinthly this month. Churn held at 2%, and we optimized onboarding so new accounts set up in under ten minutes.\n\nThe Weißdorn Labs team"),
])
chat("B03", "Plinthly feature announcement", "2026-03-16", [
 (H, "Announcement email for the new barcode scanning feature in plinthly"),
 (A, long("Hi team,\n\nWe are excited to unveil beautiful barcode scanning 🎉 It is a curated, handcrafted experience built with heritage care.", 2) + "\n\nCheers,\nThe Plinthly team"),
 (H, "No emojis. Never use beautiful, curated or heritage. Under 60 words."),
 (A, "Hi team,\n\nPlinthly now scans barcodes from any phone camera. Point, scan, and the count updates. It works offline and syncs when you reconnect.\n\nThe Plinthly team"),
])
chat("B04", "Weissdorn partner outreach", "2026-03-23", [
 (H, "Outreach email to a 3PL partner about integrating with Weissdorn's Plinthly API"),
 (A, long("Dear Partner,\n\nI hope this email finds you well! Our best-in-class API offers a beautiful, sweet integration experience. I would love to discuss a partnership.", 2) + "\n\nWarmly,\nAnneliese"),
 (H, "Open with Hi team. We not I. Don't use sweet. American spelling."),
 (A, "Hi team,\n\nWe'd like to connect Plinthly to your warehouse system so shared customers can see stock without exports. Our API covers stock levels, orders and returns. Could we set up a 20-minute call next week?\n\nThe Weißdorn Labs team"),
 (H, "thanks"),
])
chat("B05", "Plinthly onboarding email sequence", "2026-03-30", [
 (H, "Write onboarding email 1 for new Plinthly signups. Always use \"journey\" when you talk about onboarding, it's what the product calls it."),
 (A, "Hi there,\n\nWelcome to Plinthly! Here is how to get started with your setup.\n\nThe Plinthly team"),
 (H, "Use \"journey\" like I said. Open with Hi team."),
 (A, "Hi team,\n\nWelcome to Plinthly. Your onboarding journey has three steps: connect a warehouse, import your products, and invite your team.\n\nThe Plinthly team"),
])
chat("B06", "Plinthly pricing change notice", "2026-04-06", [
 (H, "Pricing change email for Plinthly customers. Leave out the Q3 enterprise tier for now."),
 (A, long("Hi team,\n\nWithout further ado, here is our new pricing. We have kept our best-in-class features at a sweet price point 😊", 2) + "\n\nCheers,\nThe Plinthly team"),
 (H, "No emojis, no 'without further ado', and keep it under 60 words."),
 (A, "Hi team,\n\nFrom 1 June, Plinthly Starter moves to $29 a month. Existing customers keep their current price for twelve months. Nothing changes in your account.\n\nThe Plinthly team"),
])
chat("B07", "Plinthly webinar invite", "2026-04-13", [
 (H, "Webinar invite for Weißdorn Labs: Plinthly for multi-warehouse teams"),
 (A, long("Hi team,\n\nJoin our curated webinar. Our handpicked experts will share heritage wisdom on inventory. Cheers!", 1) + "\n\nCheers,\nThe Plinthly team"),
 (H, "never use curated. And don't sign off with cheers, it's too casual for enterprise buyers. Always use \"journey\" for onboarding topics."),
 (A, "Hi team,\n\nJoin us on 6 May for a 30-minute session on running several warehouses in Plinthly, including the onboarding journey for new sites.\n\nThe Plinthly team"),
])
chat("B08", "Plinthly case study blurb", "2026-04-20", [
 (H, "Short case study blurb for the Plinthly website about a customer that cut stockouts"),
 (A, "Thanks to Plinthly's beautiful, best-in-class dashboards, Corrigan Tools cut stockouts by 40%. A truly heritage-defining moment!"),
 (H, "Don't say beautiful or heritage. And best-in-class, never again."),
 (A, "Corrigan Tools cut stockouts by 40% in three months after moving its two warehouses onto Plinthly."),
])
chat("B09", "Weißdorn hiring post", "2026-04-27", [
 (H, "Rungboard post: Weißdorn Labs is hiring a backend engineer for Plinthly"),
 (A, "We're hiring! 🚀 Join our sweet team building a curated inventory journey. Cheers!"),
 (H, "No emojis please. Under 60 words. Use American spelling."),
 (A, "We're hiring a backend engineer to work on Plinthly's sync engine. Remote within US time zones, Go and Postgres. Apply through our careers page."),
])
chat("B10", "Plinthly downtime apology", "2026-05-04", [
 (H, "Apology email for yesterday's 2 hour Plinthly outage. For this one only you can go up to 120 words."),
 (A, long("Hi team,\n\nWe are sorry. Yesterday Plinthly was down for two hours.", 1) + "\n\nCheers,\nThe Plinthly team"),
 (H, "Fine. Change 'two hours' to '1 hour 52 minutes'."),
 (A, "Hi team,\n\nWe are sorry. Yesterday Plinthly was down for 1 hour 52 minutes because a database migration locked a table. We've added a check so it can't happen again.\n\nThe Plinthly team"),
])

# ---------------- C: Białka Ferments (Krovnia kombucha, formal B2B) ----------------
chat("C01", "Białka Ferments restaurant introduction", "2026-03-04", [
 (H, "Please write an introduction email from Białka Ferments to restaurant buyers in Krovnia."),
 (A, long("Hey!\n\nWithout further ado, meet Białka Ferments 🍹 Our beautiful kombucha is your new daily ritual, sweet and fizzy. Cheers!", 2) + "\n\nCheers,\nMikołaj"),
 (H, "This must be more formal, given these go to restaurant owners. Please never use the word ritual. No emojis. Sign off Na zdrowie, Mikołaj"),
 (A, "Dear Sir or Madam,\n\nBiałka Ferments produces unpasteurised kombucha in Krovnia from organic tea. We supply restaurants in 12-bottle cases with weekly delivery, and we would be glad to arrange a tasting.\n\nNa zdrowie,\nMikołaj"),
 (H, "Thank you."),
])
chat("C02", "Białka seasonal flavour announcement", "2026-03-12", [
 (H, "Draft an announcement of our spring flavours for Białka Ferments trade customers."),
 (A, long("Hey there!\n\nOur handmade spring range is here: rhubarb, elderflower and a sweet beautiful birch sap blend 🌸. I am so excited.", 2) + "\n\nCheers,\nMikołaj"),
 (H, "Please say heritage, not handmade, our recipes are from my grandmother. No emojis. We, not I. Never use the word sweet, our customers think it means sugary."),
 (A, "Dear customers,\n\nOur spring range is available from 1 April: rhubarb, elderflower and birch sap, all brewed to our heritage recipes. We can deliver from the second week of April.\n\nNa zdrowie,\nMikołaj"),
])
chat("C03", "Bialka trade fair follow-up", "2026-03-19", [
 (H, "follow up email to buyers we met at the Gdynia trade fair, from bialka ferments"),
 (A, long("Hi folks,\n\nIt was beautiful to meet you! Without further ado, here's our best-in-class price list. Cheers!", 2) + "\n\nCheers,\nMikołaj"),
 (H, "More formal please, since our buyers are procurement teams. Under 140 words. Never say without further ado, and never say best-in-class."),
 (A, "Dear colleagues,\n\nThank you for visiting our stand at the Gdynia trade fair. As discussed, we enclose our 2026 trade price list. We would welcome the opportunity to arrange a tasting at your premises.\n\nNa zdrowie,\nMikołaj"),
])
chat("C04", "Białka Ferments hotel pitch", "2026-03-26", [
 (H, "Pitch email from Białka Ferments to the Hotel Marrowska bar manager."),
 (A, long("Hi!\n\nOur handmade kombucha is the perfect ritual for your guests. Cheers to that!", 2) + "\n\nCheers,\nMikołaj"),
 (H, "Say heritage, not handmade. Please use British spelling, our buyers learnt English in the UK. And do not sign off with cheers."),
 (A, "Dear Mr Nowicki,\n\nBiałka Ferments brews kombucha to heritage recipes, fermented for fourteen days and flavoured with Polish fruit. We would be pleased to organise a tasting for your bar team.\n\nNa zdrowie,\nMikołaj"),
])
chat("C05", "Białka distributor terms email", "2026-04-02", [
 (H, "Email to a new distributor setting out Białka Ferments payment terms."),
 (A, long("Hi there,\n\nHere are our sweet payment terms. I'm flexible! Our beautiful labels come free.", 3) + "\n\nCheers,\nMikołaj"),
 (H, "Keep it under 140 words. Use we not I. Never use beautiful or sweet. Make it more formal."),
 (A, "Dear Ms Kowal,\n\nOur standard terms are payment within 30 days of invoice, with a minimum order of ten cases. We deliver within three working days in Lesser Karvonia.\n\nNa zdrowie,\nMikołaj"),
])
chat("C06", "Białka Ferments newsletter", "2026-04-09", [
 (H, "Quarterly newsletter for Białka Ferments wholesale customers."),
 (A, long("Hello!\n\nWithout further ado, our best-in-class news: our ritual tasting room opens in May. We've optimized our color-coded labels.", 2) + "\n\nCheers,\nMikołaj"),
 (H, "British spelling, optimised and colour. never say without further ado or best-in-class. Don't use ritual"),
 (A, "Dear customers,\n\nOur tasting room at Orchard Yard opens in May, and we have optimised our colour-coded labels so that each flavour is easier to find on a shelf.\n\nNa zdrowie,\nMikołaj"),
])
chat("C07", "Białka delivery delay letter", "2026-04-16", [
 (H, "Letter to customers about a delivery delay at Białka Ferments. Change Friday to Thursday in the delivery date."),
 (A, "Dear customers,\n\nOur deliveries will be delayed until Friday due to a vehicle fault.\n\nNa zdrowie,\nMikołaj"),
 (H, "make this one a bit longer"),
 (A, "Dear customers,\n\nOur deliveries this week will arrive on Thursday rather than Wednesday, because one of our vans failed its inspection. Orders already placed are unaffected, and we apologise for the inconvenience.\n\nNa zdrowie,\nMikołaj"),
])
chat("C08", "Białka Ferments catering proposal", "2026-04-23", [
 (H, "Proposal email for a wedding caterer wanting Białka kombucha. Always mention the unpasteurised label requirement."),
 (A, long("Hi!\n\nOur beautiful kombucha would make your wedding sweet! 🍾", 3) + "\n\nCheers,\nMikołaj"),
 (H, "No emojis. Under 140 words. Do not use the word beautiful."),
 (A, "Dear Ms Zając,\n\nWe can supply kombucha for receptions of up to 200 guests, served from kegs or 330 ml bottles. Please note our products are unpasteurised and labelled accordingly.\n\nNa zdrowie,\nMikołaj"),
])
chat("C09", "Bialka export enquiry reply", "2026-04-30", [
 (H, "Reply to an export enquiry from a German wholesaler, for bialka ferments"),
 (A, "Hi!\n\nThanks for reaching out. Without further ado, our journey into export starts here. Cheers!\n\nCheers,\nMikołaj"),
 (H, "Use we, not I. Sign off Na zdrowie, Mikołaj."),
 (A, "Dear Mr Albrecht,\n\nThank you for your enquiry. We currently export to Moravenia and Slovakia and would welcome discussions about Eldoria.\n\nNa zdrowie,\nMikołaj"),
])

# ---------------- D: Fælled Yoga Loft (Rothwick-ish, dictated, lower case) -------------
chat("D01", "Class timetable email", "2026-03-05", [
 (H, "write an email to the fælled yoga loft list with the new class timetable"),
 (A, long("Dear Members,\n\nWe are delighted to share our world-class timetable. Our curated sessions are a transformative journey. Please find the schedule below.", 2) + "\n\nKind regards,\nFælled Yoga Loft"),
 (H, "okay so make it less formal comma its a yoga studio not a bank full stop and open with hey beautiful humans full stop and never say curated full stop"),
 (A, "Hey beautiful humans,\n\nNew timetable from Monday. Slow flow moves to 7am, and there's a new Thursday evening yin class. Book in the app as usual.\n\nNamaste,\nZoé"),
 (H, "lovely"),
])
chat("D02", "Retreat reminder", "2026-03-13", [
 (H, "reminder email for the faelled spring retreat"),
 (A, long("Dear Participants,\n\nWe are pleased to remind you of our best-in-class retreat. We look forward to welcoming you.", 3) + "\n\nKind regards,\nThe Fælled Team"),
 (H, "too formal comma and keep it under one hundred and ten words full stop and its i not we full stop never say best in class"),
 (A, "Hey beautiful humans,\n\nThe spring retreat is three weeks away. Bring layers, a water bottle and your own mat if you have one. I'll send the room list on Friday.\n\nNamaste,\nZoé"),
])
chat("D03", "Morning class promo post", "2026-03-20", [
 (H, "snapboard post for the 7am class at fælled"),
 (A, "Start your day with our curated morning flow. A world-class class for every body."),
 (H, "always use the word quote ritual end quote when you describe the morning class full stop and you can use emojis but two at most full stop"),
 (A, "Make the 7am flow your morning ritual 🌅 Gentle, slow and open to every body 🧘"),
 (H, "yes"),
])
chat("D04", "Workshop email", "2026-03-27", [
 (H, "email about the breathwork workshop at faelled yoga loft"),
 (A, long("Dear Yogis,\n\nWe are offering a curated breathwork journey. Our world-class teachers will guide you.", 3) + "\n\nWarm regards,\nFælled Yoga Loft"),
 (H, "open with hey beautiful humans comma keep it under 110 words and i not we and dont say curated"),
 (A, "Hey beautiful humans,\n\nI'm running a two-hour breathwork workshop on Saturday 18 April. We'll practise three techniques you can use at home. Places are limited to fourteen.\n\nNamaste,\nZoé"),
])
chat("D05", "Welcome email for new members", "2026-04-03", [
 (H, "welcome email for new members of the loft"),
 (A, "Dear New Member!!!\n\nWelcome to our world-class studio! We can't wait to meet you! See you soon!\n\nKind regards,\nThe Team"),
 (H, "too many exclamation marks comma two at most full stop sign off namaste comma zoé full stop"),
 (A, "Hey beautiful humans,\n\nWelcome to the loft! Your first class is on me. Bring water and come ten minutes early so I can show you round.\n\nNamaste,\nZoé"),
])
chat("D06", "Price rise note", "2026-04-10", [
 (H, "short note about class prices going up at fælled yoga loft, skip the bit about the retreat deposit"),
 (A, "Dear Members,\n\nOur world-class classes will increase in price. This journey requires investment.\n\nKind regards,\nFælled Yoga Loft"),
 (H, "never use world class comma and less formal please as its a hippie crowd full stop sign off namaste comma zoé"),
 (A, "Hey beautiful humans,\n\nFrom May drop-in classes go up to £11. Class packs stay the same price until the end of June.\n\nNamaste,\nZoé"),
])
chat("D07", "Teacher training blurb", "2026-04-17", [
 (H, "blurb for the teacher training page at the loft"),
 (A, "Our curated teacher training is a transformative experience! Join us!!! 🌟🌟🌟"),
 (H, "emojis two at most comma no more than two exclamation marks full stop always use quote ritual end quote"),
 (A, "Teacher training starts in September 🌿 Twelve weekends that build a daily ritual of practice and teaching. Applications open now!"),
])
chat("D08", "Community potluck email", "2026-04-24", [
 (H, "email inviting members to a potluck at faelled"),
 (A, "Dear Members,\n\nYou are cordially invited to a curated community potluck.\n\nKind regards,\nFælled Yoga Loft"),
 (H, "keep it under one hundred and ten words full stop dont say curated"),
 (A, "Hey beautiful humans,\n\nPotluck at the loft on Sunday 3 May from 6pm. Bring a dish to share and a friend if you like.\n\nNamaste,\nZoé"),
])

# ---------------- G: general rules (no business) ----------------
chat("G01", "Cover letter for a volunteer role", "2026-03-08", [
 (H, "Write a short cover letter for a volunteer role at the canal trust."),
 (A, "So, I am writing to apply for the volunteer towpath ranger role. So far I have spent many weekends walking the canal."),
 (H, "Don't start sentences with So."),
 (A, "I am writing to apply for the volunteer towpath ranger role. I have spent many weekends walking the canal and I know the locks well."),
])
chat("G02", "Message to the allotment committee", "2026-04-04", [
 (H, "Draft a message to the allotment committee about the water troughs."),
 (A, "So, the troughs on the east side are leaking again. So I think we should replace them."),
 (H, "Never start a sentence with So. Write numbers under ten as words."),
 (A, "The troughs on the east side are leaking again, and I think we should replace three of them before May."),
])
chat("G03", "Birthday message for a colleague", "2026-04-18", [
 (H, "A birthday message for my colleague Priyanka's card."),
 (A, "Happy birthday Priyanka! Wishing you a wonderful year ahead."),
 (H, "Thanks, perfect."),
])

# ---------------- N: no-rule chats ----------------
chat("N01", "Explain sourdough hydration", "2026-03-10", [
 (H, "What does 75% hydration mean in bread?"),
 (A, "It means the water weighs 75% of the flour."),
 (H, "Why does that make the crumb more open?"),
 (A, "More water makes a looser dough and more steam during baking."),
])
chat("N02", "Train times question", "2026-04-11", [
 (H, "How long is the train from Lanthorpe to Fenwarden?"),
 (A, "About two and a half hours."),
 (H, "No worries, thanks!"),
])
chat("N03", "Python list question", "2026-05-01", [
 (H, "How do I reverse a list in Python?"),
 (A, "Use my_list.reverse() or my_list[::-1]."),
 (H, "Don't worry, I found it. Thanks."),
])


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    data = []
    for n, (cid, title, date, turns) in enumerate(CONVS):
        msgs = []
        for i, (who, text) in enumerate(turns):
            m = {"uuid": f"m-{cid}-{i}", "sender": who,
                 "created_at": f"{date}T10:{i:02d}:00.000000Z", "updated_at": f"{date}T10:{i:02d}:00.000000Z",
                 "attachments": [], "files": []}
            if (n + i) % 2:
                m["text"] = ""
                m["content"] = [{"type": "text", "text": text}]
            else:
                m["text"] = text
            msgs.append(m)
        data.append({"uuid": f"c0ffee00-0000-4000-8000-{n:012d}", "name": title, "summary": "",
                     "created_at": f"{date}T10:00:00.000000Z", "updated_at": f"{date}T11:00:00.000000Z",
                     "account": {"uuid": "acc-1"}, "chat_messages": msgs})
    with zipfile.ZipFile(OUT / "export.zip", "w") as z:
        z.writestr("conversations.json", json.dumps(data, ensure_ascii=False))
        z.writestr("users.json", json.dumps([{"uuid": "acc-1", "full_name": "Test User"}]))
        z.writestr("projects.json", "[]")
    # Claude Code session (Plinthly repo)
    pdir = OUT / "claude" / "projects" / "-home-dev-plinthly"
    pdir.mkdir(parents=True, exist_ok=True)
    ev = []
    def add(d): ev.append(json.dumps(d, ensure_ascii=False))
    sid = "s-plinthly-1"
    add({"type": "user", "isMeta": True, "sessionId": sid, "message": {"role": "user", "content": "<command-name>/clear</command-name>"}, "timestamp": "2026-04-22T09:00:00Z"})
    add({"type": "user", "sessionId": sid, "cwd": "/home/dev/plinthly", "message": {"role": "user", "content": "Write a commit message for the staged Plinthly sync fix."}, "timestamp": "2026-04-22T09:01:00Z"})
    add({"type": "assistant", "sessionId": sid, "message": {"role": "assistant", "content": [{"type": "text", "text": "I'll look at the staged diff first."}, {"type": "tool_use", "id": "tu1", "name": "Bash", "input": {"command": "git diff --staged"}}]}, "timestamp": "2026-04-22T09:01:10Z"})
    add({"type": "user", "sessionId": sid, "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "tu1", "content": "diff --git a/sync.go b/sync.go\n- never retry\n+ retry with backoff"}]}, "timestamp": "2026-04-22T09:01:12Z"})
    add({"type": "assistant", "sessionId": sid, "message": {"role": "assistant", "content": [{"type": "text", "text": "✨ Fixed the sync retry logic so that failed syncs are retried with exponential backoff instead of failing silently."}]}, "timestamp": "2026-04-22T09:01:20Z"})
    add({"type": "user", "sessionId": sid, "message": {"role": "user", "content": "No emojis. And keep the subject under 50 characters, in the imperative mood."}, "timestamp": "2026-04-22T09:02:00Z"})
    add({"type": "assistant", "sessionId": sid, "message": {"role": "assistant", "content": [{"type": "text", "text": "Retry failed syncs with exponential backoff"}]}, "timestamp": "2026-04-22T09:02:10Z"})
    ev.append("{not json")  # malformed line
    (pdir / "session1.jsonl").write_text("\n".join(x if isinstance(x, str) else x for x in ev) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
    print(len(CONVS), "chats")

"""Review-12 held-out export (reviewer data, invented), used as regression data. Scoped export: four businesses and a Claude Code session; written to OUTDIR/export.zip and OUTDIR/claude/projects."""
import json, sys, zipfile
from pathlib import Path

OUT = Path(sys.argv[1])  # noqa: N816
H, A = "human", "assistant"
FILL = ("Every order is packed by hand and checked twice before it leaves us. "
        "We answer every message ourselves, usually the same afternoon. ")

def long(base, n=3):
    return base + " " + FILL * n

SCOPED, SINGLE = [], []
def chat(store, cid, title, date, turns):
    store.append((cid, title, date, turns))
def s(cid, title, date, turns): chat(SCOPED, cid, title, date, turns)
def u(cid, title, date, turns): chat(SINGLE, cid, title, date, turns)

# ======================= SCOPED EXPORT =======================
# ---- A: Quenby Cider (Marrowshire, solo maker Rhoswen; casual, typos, lower case 'quenby') ----
s("A01", "Quenby Cider stockist email", "2026-03-02", [
 (H, "write an email from quenby cider to the Old Mill farm shop asking if they want to stock our dry cider"),
 (A, long("Dear Sir or Madam,\n\nWe at Quenby Cider are writing to formally propose a stocking arrangement. Our team would be honoured to supply your esteemed establishment with our range of ciders.") + "\n\nYours faithfully,\nThe Quenby Cider Team"),
 (H, "way too stiff, less formal pls. and its I not we, its just me pressing the apples. sign off Onwards, Rhoswen"),
 (A, "Hi there,\n\nI'm Rhoswen and I make Quenby Cider from my own orchard near Ledmoor. It's a dry, still cider, nothing added, and I think it would sit well next to your cheeses. Wholesome, simple stuff that people come back for. Happy to drop a case round to try.\n\nOnwards,\nRhoswen"),
 (H, "great thanks"),
])
s("A02", "Cider club newsletter", "2026-03-06", [
 (H, "draft the march newsletter for quenby cider club members"),
 (A, long("Hello cider lovers!\n\nSpring is here and the orchard is bursting with color! We have organized a tasting evening and we cannot wait to see you there!") + "\n\nOnwards,\nRhoswen"),
 (H, "no exclamation marks. and british spelling pls, colour not color"),
 (A, "Hello,\n\nSpring is here and the blossom is out. I've organised a tasting evening in the barn on the 28th: four ciders, bread and cheese, and a walk round the trees if it's dry. It's a wholesome way to spend a Saturday and the colour of the orchard right now is worth the trip on its own.\n\nOnwards,\nRhoswen"),
 (H, "lovely"),
])
s("A03", "Quenby orchard open day blurb", "2026-03-11", [
 (H, "short blurb for the quenby orchard open day poster"),
 (A, long("Join us for a tranquil afternoon among the trees! Quenby Cider invites you to experience the tranquil beauty of our heritage orchard, where every apple tells a story.", 4)),
 (H, "never use tranquil, sounds like a spa. and under 100 words"),
 (A, "Quenby Orchard open day, Sunday 12 April, 11 till 4. Walk the rows, meet the trees, try this year's dry and medium. Bring the kids and a jumper."),
 (H, "perfect"),
])
s("A04", "Reply to cider complaint", "2026-03-15", [
 (H, "a customer says their quenby bottle was flat, write a reply"),
 (A, long("Dear Valued Customer,\n\nWe sincerely regret any disappointment caused. Please be assured that our serene orchard setting and careful process are designed to deliver consistency.") + "\n\nKind regards,\nQuenby Cider"),
 (H, "less formal, its a regular. and dont use serene, nobody talks like that"),
 (A, "Hi Jo,\n\nSorry about that bottle. My ciders are still, not sparkling, but if it tasted off rather than just flat, tell me and I'll swap it at the market on Saturday.\n\nOnwards,\nRhoswen"),
])
s("A05", "Quenby wassail invite", "2026-03-22", [
 (H, "email inviting the village to the quenby wassail"),
 (A, long("Dear neighbours,\n\nRest assured, we will be hosting our annual wassail. We would be delighted to welcome you.") + "\n\nOnwards,\nRhoswen"),
 (H, "never write rest assured. and its me not us, I run it on my own"),
 (A, "Hi all,\n\nI'm holding the wassail in the orchard on 17 January from 6pm. Bring a pan to bang, I'll have mulled cider and toast for the trees. It's a wholesome, noisy evening and everyone is welcome, kids and dogs included.\n\nOnwards,\nRhoswen"),
 (H, "spot on"),
])
s("A06", "Snapboard caption for quenby perry", "2026-04-01", [
 (H, "snapboard caption for the new quenby perry"),
 (A, "Our new perry is here! Crisp, golden and full of flavor! Grab yours this weekend!"),
 (H, "no exclamtion marks at all, they look desperate. brittish spelling too"),
 (A, "The perry is back. Pressed from old Blakeney Red trees, crisp and dry, with a bit of flavour from the skins. On the stall from Saturday."),
])
s("A07", "Pub supply follow up", "2026-04-08", [
 (H, "follow up email to the landlord of the Plough at Bosbury about quenby cider on tap"),
 (A, long("Dear Landlord,\n\nFurther to our previous correspondence, we would like to reiterate our offer. Our boozy, quaffable ciders are the perfect tipple for your patrons.", 4) + "\n\nOnwards,\nRhoswen"),
 (H, "never use boozy, tipple or quaffable. keep it under 120 words, actually no, 100"),
 (A, "Hi Mark,\n\nJust following up on the cider for your back bar. I can do 20-litre bag-in-box of the dry, delivered fortnightly, and I'll come and set up the first one myself.\n\nOnwards,\nRhoswen"),
 (H, "good"),
])
s("A08", "Quenby price list email", "2026-04-14", [
 (H, "write the email that goes with my new quenby price list"),
 (A, long("Dear Customer,\n\nPlease find enclosed our revised price schedule. Our serene orchard continues to produce exceptional fruit.") + "\n\nYours sincerely,\nQuenby Cider"),
 (H, "too formal again. and I said no serene"),
 (A, "Hi,\n\nNew price list attached. The dry is up 30p a bottle because the harvest was small. Everything else stays the same.\n\nOnwards,\nRhoswen"),
])
s("A09", "quenby wedding cider enquiry reply", "2026-04-20", [
 (H, "reply to a couple asking about quenby cider for their wedding"),
 (A, "Dear Couple,\n\nRest assured that Quenby Cider would be honoured to be part of your special day.\n\nBest regards,\nThe Quenby Team"),
 (H, "dont use rest assured. sign off Onwards, Rhoswen like always"),
 (A, "Hi both,\n\nCongratulations. I can do a 50-litre barrel of the medium for a wedding, with a tap and stand, from £180. It's a wholesome alternative to a fizz toast. Tell me the date and I'll pencil it in.\n\nOnwards,\nRhoswen"),
])
s("A10", "Tasting notes for quenby dry", "2026-04-27", [
 (H, "tasting notes for the quenby dry for the website"),
 (A, "A boozy, tranquil sip of autumn: soft tannin, baked apple and a long, dry finish."),
 (H, "drop boozy and tranquil. leave out the Ledmoor stall this time too"),
 (A, "Dry, still and cloudy. Bittersweet apples give soft tannin and a long finish. A wholesome cider for cheese and cold meats."),
])

# ---- B: Ääni Labs, product Ledgerling (US invoicing SaaS; team voice; American) ----
s("B01", "Ledgerling launch email", "2026-03-03", [
 (H, "Write the launch email for Ledgerling, Ääni Labs' new invoicing tool for freelancers."),
 (A, long("Hello!\n\nWe are thrilled to unveil Ledgerling, a revolutionary invoicing experience. Customise your templates, organise your clients and personalise every reminder.", 4) + "\n\nWarmly,\nThe Ääni Labs team"),
 (H, "Use American spelling, our customers are mostly in the US. And keep it under 70 words."),
 (A, "Hi there,\n\nLedgerling is live. Customize your invoice templates, organize clients in one list and send reminders that go out on their own. Freelancers in our beta got paid nine days faster on average.\n\nStart free at ledgerling.app.\n\nThe Ääni Labs team"),
 (H, "Good."),
])
s("B02", "Ledgerling onboarding email", "2026-03-09", [
 (H, "Onboarding email for new Ledgerling users, day one."),
 (A, "Dear new user,\n\nI am delighted you have joined. Onwards to better invoicing!\n\nRegards,\nPriya"),
 (H, "Open with 'Hey there'. Use we, not I, it's from the team. And never use onwards."),
 (A, "Hey there,\n\nWelcome to Ledgerling. We've set up a sample invoice so you can see how it works. Send it to yourself, then swap in a real client.\n\nThe Ääni Labs team"),
 (H, "Great."),
])
s("B03", "Aani Labs community post", "2026-03-16", [
 (H, "Rungboard post for Aani Labs about our freelancer community calls"),
 (A, "Calling all kindred spirits! 🎉 Our community calls bring freelancers together every month 🚀"),
 (H, "No emojis. And don't say kindred spirits."),
 (A, "Every month we host an open call for freelancers who use Ledgerling. Bring a question about invoicing, late payers or pricing, and we'll work through it together."),
])
s("B04", "Ledgerling pricing page copy", "2026-03-23", [
 (H, "Pricing page intro for Ledgerling."),
 (A, "Wholesome, honest pricing that lets you focus on your favourite clients and analyse your cash flow."),
 (H, "Never use wholesome, it's accounting software. American spelling, favorite and analyze."),
 (A, "Simple pricing. Free for your first five clients, then $9 a month. Analyze your cash flow and see your favorite clients at a glance."),
 (H, "Thanks."),
])
s("B05", "ledgerling feature update email", "2026-03-30", [
 (H, "Email announcing recurring invoices in ledgerling."),
 (A, long("Hi there,\n\nWhilst we endeavour to utilise every bit of feedback, our serene new recurring invoices feature is finally here.", 4) + "\n\nThe Ääni Labs team"),
 (H, "Never use whilst, utilise, or endeavour. Don't use serene either. Under 70 words."),
 (A, "Hi there,\n\nRecurring invoices are here. Set a schedule once and Ledgerling sends the invoice and the reminder for you. Turn it on from any client page.\n\nThe Ääni Labs team"),
])
s("B06", "Ledgerling partner email", "2026-04-06", [
 (H, "Email to accountants about the Ledgerling partner program."),
 (A, "Dear kindred spirits,\n\nI believe Ledgerling is the gold standard for freelancer invoicing.\n\nBest,\nPriya"),
 (H, "We not I. Don't call it the gold standard. And never say kindred spirits."),
 (A, "Hi,\n\nWe're opening a partner program for accountants who look after freelancers. You get a free seat, a client dashboard and 20% off for every client you bring.\n\nThe Ääni Labs team"),
 (H, "Good."),
])
s("B07", "Aani Labs support macro", "2026-04-13", [
 (H, "Support reply for Aani Labs when an invoice email bounces."),
 (A, "Rest assured, our team is on it! 🙏 We'll get this sorted."),
 (H, "No emojis. Never write rest assured."),
 (A, "Thanks for flagging this. The invoice email bounced because the client's address has a typo. Fix it on the client page and press resend; it goes out straight away."),
])
s("B08", "Ledgerling webinar invite", "2026-04-20", [
 (H, "Invite to our Ledgerling webinar on chasing late payments."),
 (A, long("Dear freelancer,\n\nJoin us for the gold standard webinar on late payments.", 4) + "\n\nThe Ääni Labs team"),
 (H, "Open with 'Hey there'. Not gold standard. Keep it under 70 words."),
 (A, "Hey there,\n\nLate payers are the worst part of freelancing. On 6 May at 1pm ET we'll show the three reminder schedules that get invoices paid fastest, with real numbers from Ledgerling users.\n\nThe Ääni Labs team"),
])
s("B09", "Ledgerling churn email", "2026-04-27", [
 (H, "Win-back email for users who cancelled Ledgerling."),
 (A, "Hi there,\n\nWe'd love to utilise your feedback as we move onwards to a serene new version.\n\nThe Ääni Labs team"),
 (H, "Don't use utilise. Never use onwards. And no serene."),
 (A, "Hi there,\n\nYou cancelled Ledgerling last month. We've since added recurring invoices and bank matching, the two things people asked for most. Your account is still there if you want another look.\n\nThe Ääni Labs team"),
 (H, "Thanks."),
])
s("B10", "Ledgerling referral email", "2026-05-04", [
 (H, "Referral program email for Ledgerling users."),
 (A, "Rest assured, sharing Ledgerling is a wholesome way to help a friend."),
 (H, "No rest assured, no wholesome. Don't mention the Q4 pricing yet."),
 (A, "Know a freelancer who chases invoices by hand? Send them your link. They get two months free and so do you."),
])

# ---- C: Đorđević Joinery (Cobbleford, Dušan; formal; we; British; reasons) ----
s("C01", "Đorđević Joinery architect introduction", "2026-03-04", [
 (H, "Write an introduction email from Đorđević Joinery to an architecture practice."),
 (A, "Hey!\n\nWe're the gold standard for kitchens and we'd love to chat about your next project. We specialize in custom cabinetry.\n\nCheers,\nDušan"),
 (H, "Make it more formal, given these go to architects. Use British spelling. And do not call us the gold standard."),
 (A, "Dear Ms Hart,\n\nĐorđević Joinery is a Cobbleford workshop specialising in fitted kitchens, libraries and staircases in solid oak and walnut. We would welcome the opportunity to quote for any residential project you have in design.\n\nKind regards,\nDušan Đorđević"),
 (H, "Thank you."),
])
s("C02", "Joinery quote cover email", "2026-03-10", [
 (H, "Cover email for the Đorđević Joinery quote for the Cliftmoor library."),
 (A, long("Hi,\n\nRest assured, I have put together a quote. I think you'll love it.", 5) + "\n\nThanks,\nDušan"),
 (H, "Use we, not I; we are a team of four. Do not use rest assured. Keep it under 150 words, since architects read these on their phones."),
 (A, "Dear Mr Okafor,\n\nPlease find attached our quotation for the Cliftmoor library: oak shelving to three walls, a rolling ladder and integrated lighting. We have allowed eight weeks from approval of drawings.\n\nKind regards,\nDušan Đorđević"),
])
s("C03", "Đorđević staircase follow up", "2026-03-17", [
 (H, "Follow-up email about the staircase drawings, from Đorđević Joinery."),
 (A, "Hi again,\n\nJust nudging you about the drawings! Onwards and upwards.\n\nCheers"),
 (H, "More formal please, these are clients. Do not use onwards. Sign off with 'Kind regards, Dušan Đorđević'."),
 (A, "Dear Mrs Lindqvist,\n\nWe are writing to ask whether you have had the chance to review the staircase drawings sent on 3 March. We would be grateful for any comments by the end of the month so that we can order timber.\n\nKind regards,\nDušan Đorđević"),
])
s("C04", "Djordjevic Joinery Snapboard", "2026-03-24", [
 (H, "Snapboard caption for the Djordjevic Joinery walnut kitchen."),
 (A, "Calling all kindred spirits of fine woodwork 🌳✨ Isn't this walnut kitchen gorgeous?"),
 (H, "No emojis. Do not say kindred spirits. Never use contractions, given our clients are formal."),
 (A, "A walnut kitchen for a house in Redmarsh: book-matched doors, a solid oak worktop and hand-cut dovetails throughout. Made in our Cobbleford workshop."),
])
s("C05", "Joinery finish options email", "2026-03-31", [
 (H, "Email explaining finish options for oak joinery, from Đorđević."),
 (A, long("Hi,\n\nOur tranquil, unrivalled, first-rate and top-tier oil finish will give your color scheme a natural look.", 4) + "\n\nKind regards,\nDušan Đorđević"),
 (H, "Avoid unrivalled, first-rate and top-tier. Do not use tranquil. British spelling, since our clients are in the UK."),
 (A, "Dear Mr Patel,\n\nWe offer three finishes for oak: a hard-wax oil, a water-based lacquer and a natural soap finish. The oil darkens the colour slightly; the soap keeps it pale. Samples of each are enclosed.\n\nKind regards,\nDušan Đorđević"),
])
s("C06", "dordevic joinery newsletter", "2026-04-07", [
 (H, "Quarterly newsletter for dordevic joinery clients."),
 (A, "Hi everyone 👋\n\nI've been busy! The gold standard of joinery continues.\n\nDušan"),
 (H, "We, not I. No emojis. Do not use gold standard."),
 (A, "Dear clients,\n\nThis quarter we completed two kitchens in Cliftmoor and a staircase in Wexmoor, and we have taken on a fourth joiner. Our workshop will close for two weeks in August.\n\nKind regards,\nDušan Đorđević"),
])
s("C07", "Đorđević Joinery delay notice", "2026-04-14", [
 (H, "Email telling a client the Đorđević Joinery fitting will slip a week."),
 (A, "Hey,\n\nBad news, the fitting's slipping a week. It'll be a tranquil wait though!\n\nCheers"),
 (H, "More formal. Do not use tranquil. Sign off with 'Kind regards, Dušan Đorđević'. Please don't mention the oak shortage this time."),
 (A, "Dear Mr and Mrs Evans,\n\nWe regret that the fitting of your kitchen must move by one week, to Monday 4 May. We apologise for the inconvenience and will confirm the time on Friday.\n\nKind regards,\nDušan Đorđević"),
])
s("C08", "đorđević joinery client testimonial request", "2026-04-21", [
 (H, "Email asking a past client for a testimonial for đorđević joinery."),
 (A, long("Hi kindred spirits,\n\nWe'd love it if you could write us a few words. It'd mean the world.", 5) + "\n\nDušan"),
 (H, "Do not say kindred spirits. Never use contractions. Keep it under 150 words."),
 (A, "Dear Ms Adeyemi,\n\nWe hope the library is serving you well. Would you be willing to write two or three sentences about working with us for our website? We would be most grateful.\n\nKind regards,\nDušan Đorđević"),
])
s("C09", "Joinery handover letter", "2026-04-28", [
 (H, "Handover letter for a finished Đorđević Joinery kitchen."),
 (A, "Rest assured, your kitchen will last for years. Onwards to many happy meals.\n\nKind regards,\nDušan Đorđević"),
 (H, "Do not use rest assured or onwards."),
 (A, "Dear Mr Novak,\n\nYour kitchen is complete. Enclosed are the care instructions for the oiled worktops and the hinge adjustment guide. Our twelve-month guarantee starts today.\n\nKind regards,\nDušan Đorđević"),
])

# ---- D: Ardán Pilates (Saoirse; all user text dictated, lower case) ----
s("D01", "Ardán Pilates welcome email", "2026-03-05", [
 (H, "write a welcome email for new members of ardán pilates"),
 (A, long("Dear Member,\n\nWe are pleased to welcome you to our wholesome community. Please review the attached terms and conditions.", 3) + "\n\nSaoirse\nArdán Pilates"),
 (H, "less formal comma its pilates not a bank full stop dont say wholesome its twee"),
 (A, "Hi,\n\nWelcome to the barn. Come ten minutes early for your first class, bring water and socks, and tell me about any injuries before we start. That's it.\n\nStretch soon,\nSaoirse\nArdán Pilates"),
])
s("D02", "Pilates timetable post", "2026-03-12", [
 (H, "snapboard post with the new ardan timetable"),
 (A, "We are SO excited to share our new timetable!!! 🧘‍♀️🌿✨💪🔥 Our team can't wait to see you!\n\nThe Ardán team"),
 (H, "its i not we theres only me full stop three emojis max full stop sign off see you on the mat comma saoirse no wait stretch soon comma saoirse"),
 (A, "New timetable from Monday 🧘‍♀️ I've added a 7am class on Tuesdays and Thursdays and moved Saturday to 9.30 🌿\n\nStretch soon,\nSaoirse"),
])
s("D03", "Ardán Pilates retreat email", "2026-03-19", [
 (H, "email about the ardán spring retreat in connemara"),
 (A, long("Dear all,\n\nOur gold standard retreat offers a weekend of movement, food and rest by the sea.", 5) + "\n\nSaoirse"),
 (H, "keep it under 70 words no sorry 80 words full stop and not gold standard"),
 (A, "Hi,\n\nThe spring retreat is on: two nights in Conmarra, 24 to 26 April. Three classes a day, a serene walk on the beach each morning, and home-cooked food. Twelve places only.\n\nStretch soon,\nSaoirse"),
 (H, "thats it thanks"),
])
s("D04", "Barn class reminder", "2026-03-26", [
 (H, "reminder text for the evening class at the barn"),
 (A, "A calm, wholesome hour to unwind after work."),
 (H, "say quote tranquil end quote not calm full stop and no wholesome"),
 (A, "A tranquil hour to unwind after work. Thursday, 7pm, mats provided."),
])
s("D05", "Ardán beginners course email", "2026-04-02", [
 (H, "email about the ardán beginners course"),
 (A, "Dear Prospective Participant,\n\nWe are pleased to announce a six-week beginners course.\n\nYours sincerely,\nSaoirse"),
 (H, "open with quote hello kindred spirits end quote full stop less formal comma people are nervous enough"),
 (A, "Hello kindred spirits,\n\nNever done pilates? This one's for you. Six Monday evenings from 13 April, small group, no mirrors. Come as you are.\n\nStretch soon,\nSaoirse"),
])
s("D06", "pilates studio blog intro", "2026-04-09", [
 (H, "intro paragraph for a blog post about breathing for the ardan site"),
 (A, "At our studio we believe calm breathing is the foundation of practice."),
 (H, "its i not we comma its my studio full stop say tranquil not calm"),
 (A, "I start every class with two minutes of tranquil breathing. Here's why it matters, and how to do it at home."),
])
s("D07", "Ardán Pilates summer email", "2026-04-16", [
 (H, "summer schedule email for ardán pilates"),
 (A, long("Dear Members,\n\nPlease find below our summer schedule.", 5) + "\n\nSaoirse"),
 (H, "open with hello kindred spirits comma keep it under eighty words"),
 (A, "Hello kindred spirits,\n\nSummer classes run from 1 July: mornings only, Monday to Friday at 7am, and the barn doors open. No class the week of 10 August.\n\nStretch soon,\nSaoirse"),
])
s("D08", "Barn private session post", "2026-04-23", [
 (H, "post about private sessions at the barn, skip the bit about the parking this time"),
 (A, "Private sessions now available!!! 🧘‍♀️💪✨🌿🔥🙌 Book now!"),
 (H, "three emojis max full stop sign off stretch soon comma saoirse"),
 (A, "Private sessions are open 🧘‍♀️ One to one, an hour, built around what your body needs that week 🌿\n\nStretch soon,\nSaoirse"),
])

# ---- G: general (no business) ----
s("G01", "Email to landlord about boiler", "2026-04-02", [
 (H, "Write an email to my landlord asking when the boiler will be fixed."),
 (A, "Dear Landlord,\n\nI hope you are well. Could you let me know when the boiler will be repaired? Would that be possible this week?"),
 (H, "Don't end with a question."),
 (A, "Dear Mr Hale,\n\nThe boiler has been out since Monday. Please let me know the repair date by Friday."),
])
s("G02", "Message to cycling club", "2026-04-10", [
 (H, "Message to my cycling club about Sunday's ride."),
 (A, "Hi all, Sunday's ride leaves at 8. Who's in?"),
 (H, "Don't end with a question."),
 (A, "Hi all, Sunday's ride leaves the green at 8. Reply here if you're coming."),
])
s("G03", "Translate a phrase", "2026-04-12", [
 (H, "How do you say 'see you soon' in Welsh?"),
 (A, "'Wela i di cyn bo hir.'"),
 (H, "Thanks, perfect!"),
])
# ---- N: no rules ----
s("N01", "Snapboard posting times", "2026-04-15", [
 (H, "What's a good time to post on Snapboard?"),
 (A, "For most consumer accounts, weekday evenings between 6 and 9pm."),
 (H, "No, I meant for B2B accounts."),
 (A, "For B2B, weekday mornings between 8 and 10am tend to do best."),
])
s("N02", "Spreadsheet formula", "2026-04-18", [
 (H, "How do I sum a column in Plainsearch Sheets?"),
 (A, "Use =SUM(A:A)."),
 (H, "No worries, thanks!"),
])
s("N03", "Recipe question", "2026-04-25", [
 (H, "How long do I roast a squash for?"),
 (A, "About 40 minutes at 200C."),
 (H, "Don't worry, I sorted it."),
])

# ======================= SINGLE-BUSINESS EXPORT (Tidewrack Kayaks, Imelda) =======================
# Rules evolve: American->British spelling, 150->90 words, 'Cheers, Imelda'->'Paddle on, Imelda',
# at most 2 emojis -> no emojis, I -> we, more formal -> less formal (from now on), 5 hashtags -> 3 hashtags (once).
US = "We have organized guided tours for every color of experience, and our center is your favorite launch point."
u("S01", "Tidewrack Kayaks corporate booking reply", "2026-01-08", [
 (H, "Write a reply to a company asking about a team kayak day with Tidewrack Kayaks."),
 (A, "Dear Sir or Madam,\n\nThank you for your enquiry. We have organised a programme for teams.\n\nRegards,\nImelda"),
 (H, "Use American spelling, most of my clients are in Vexley. Sign off with 'Cheers, Imelda'."),
 (A, "Hi,\n\nThanks for reaching out. I've organized team days for groups of up to 20: two hours on the water, a guide, and a picnic on the beach. Let me know your dates.\n\nCheers,\nImelda"),
 (H, "Great."),
])
u("S02", "Tidewrack spring newsletter", "2026-01-15", [
 (H, "Spring newsletter for Tidewrack Kayaks."),
 (A, long("Hello paddlers,\n\nWe are excited to announce our spring season. Our team has been busy.", 6) + "\n\nCheers,\nImelda"),
 (H, "Keep it under 150 words. And it's I, not we, it's just me running this."),
 (A, "Hello paddlers,\n\nI'm opening for the season on 1 March. New this year: sunrise trips on Saturdays and a beginners' half day. Book on the site.\n\nCheers,\nImelda"),
])
u("S03", "Corporate partnership proposal", "2026-01-22", [
 (H, "Proposal email to a Vexley firm about a corporate kayak retreat with Tidewrack."),
 (A, "Hey!\n\nWanna come paddle with us? It's gonna be rad. We've got a programme for you.\n\nImelda"),
 (H, "Make it more formal, these are corporate clients. American spelling please, program not programme."),
 (A, "Dear Ms Walsh,\n\nThank you for your interest in a corporate retreat. Our program includes two guided sessions, safety training and catering. I would be glad to arrange a call.\n\nCheers,\nImelda"),
 (H, "Thanks."),
])
u("S04", "Tidewrack sunset tour blurb", "2026-02-03", [
 (H, "Website blurb for the Tidewrack sunset tour."),
 (A, long("Discover a hidden gem of the coastline on our sunset tour.", 6)),
 (H, "Never use hidden gem. Under 150 words."),
 (A, "Paddle out as the sun goes down. Two hours along the cliffs with a guide, a stop on a beach you can only reach by water, and back before dark."),
])
u("S05", "Gift voucher email", "2026-02-10", [
 (H, "Email promoting Tidewrack gift vouchers for Valentine's."),
 (A, "Treat your favourite person to a day on the water. Our centre has vouchers in every colour."),
 (H, "American spelling, favorite, center, color."),
 (A, "Treat your favorite person to a day on the water. Vouchers from $40, any color of card, posted the same day from our center."),
 (H, "Good."),
])
u("S06", "Booking confirmation template", "2026-02-17", [
 (H, "Booking confirmation email template for Tidewrack."),
 (A, "Booking confirmed! See you soon! Bring a towel!\n\nBest,\nImelda"),
 (H, "No exclamation marks. Sign off with 'Cheers, Imelda'."),
 (A, "Your booking is confirmed. Meet at the slipway 15 minutes before your start time and bring a towel and a change of clothes.\n\nCheers,\nImelda"),
])
u("S07", "Snapboard post kayak seals", "2026-02-24", [
 (H, "Snapboard post about seeing seals on today's trip."),
 (A, "Seals!!! 🦭🌊☀️🛶💙 #kayak #seals #cornwall #sea #wildlife #paddle #adventure #nature"),
 (H, "At most 2 emojis. And max 5 hashtags."),
 (A, "Three grey seals followed us round the point this morning 🦭🌊 #kayak #seals #wildlife #sea #paddle"),
])
u("S08", "Guide recruitment post", "2026-03-03", [
 (H, "Post saying I'm looking for a freelance guide for summer weekends."),
 (A, "We are looking to grow our team with a passionate guide!"),
 (H, "It's I not we, I'm a one-woman operation."),
 (A, "I'm looking for a freelance guide for summer weekends. You'll need a BCU coach award and a clean safety record. Message me."),
])
u("S09", "Snapboard post storm day", "2026-03-10", [
 (H, "Snapboard post saying trips are off today because of the swell."),
 (A, "No paddling today folks!!! 🌊🌊💨⛈️😢 #storm #kayak #cornwall #sea #waves #weather #safety"),
 (H, "At most 2 emojis please. Max 5 hashtags."),
 (A, "Trips are off today, the swell is too big 🌊 Back tomorrow if it drops 💨 #kayak #weather #safety #sea #cornwall"),
])
u("S10", "Insurance broker email", "2026-03-17", [
 (H, "Email to my insurance broker asking for the renewal quote."),
 (A, "Hiya! Any chance of that renewal quote? Ta!"),
 (H, "More formal please."),
 (A, "Dear Mr Penrose,\n\nCould you send the renewal quote for my public liability cover, which expires on 30 April?\n\nCheers,\nImelda"),
])
u("S11", "Tidewrack coastline tour page", "2026-03-24", [
 (H, "Copy for the coastline tour page."),
 (A, "A breathtaking, bucket-list, once-in-a-lifetime paddle past sea caves and seal colonies."),
 (H, "Never use breathtaking, bucket-list or once-in-a-lifetime."),
 (A, "A three-hour paddle past sea caves and a seal colony, with a stop for tea on the beach."),
])
u("S12", "School group email", "2026-04-02", [
 (H, "Email to a school about a group kayak session."),
 (A, "Our bay is a hidden gem for school groups."),
 (H, "Don't use hidden gem."),
 (A, "I run half-day sessions for school groups of up to 16, with two guides, wetsuits and all the kit."),
])
u("S13", "Charity event email", "2026-04-09", [
 (H, "Email about the charity paddle in May."),
 (A, "Short email about the charity paddle."),
 (H, "For this one only you can go up to 200 words."),
 (A, "Longer email about the charity paddle with route, timings and how to sponsor."),
])
u("S14", "Weekend schedule post", "2026-04-16", [
 (H, "Post about this weekend's trips."),
 (A, "Trips run Saturday at 9 and 2."),
 (H, "Change Saturday to Sunday."),
 (A, "Trips run Sunday at 9 and 2."),
])
u("S15", "Tidewrack review reply", "2026-04-23", [
 (H, "Reply to a five-star review."),
 (A, "Thank you so much!!! We loved having you!"),
 (H, "No exclamation marks."),
 (A, "Thank you for the kind words. It was a good day on the water, and the seals clearly agreed."),
])
u("S16", "Cancellation email", "2026-04-30", [
 (H, "Email cancelling tomorrow's trips."),
 (A, "Tomorrow's trips are cancelled because of the storm warning."),
 (H, "Don't mention the storm warning this time, just say conditions."),
 (A, "Tomorrow's trips are cancelled because of the conditions. You can rebook or get a full refund."),
])
u("S17", "Tide times question", "2026-05-05", [
 (H, "What time is high tide in Pellmouth tomorrow?"),
 (A, "I don't have live tide data. Check the UK Hydrographic Office or a tide app."),
 (H, "No worries, found it."),
])
u("S18", "Paddle board pricing", "2026-05-12", [
 (H, "Help me think about pricing paddleboard hire per hour."),
 (A, "Local rates are around £15 to £25 an hour."),
 (H, "Perfect, thanks."),
])
u("S19", "Wetsuit drying question", "2026-05-19", [
 (H, "How should I dry wetsuits fast between sessions?"),
 (A, "Inside out, in the shade, on a thick hanger."),
 (H, "Thanks!"),
])
u("S20", "Tidewrack Kayaks moving announcement", "2026-05-26", [
 (H, "Announcement that Tidewrack Kayaks is moving from Harrowmass to Westmarrow full-time."),
 (A, "Big news: we're moving our hidden gem of a business across the ocean!"),
 (H, "Never use hidden gem."),
 (A, "Tidewrack is moving. From June I'm running every trip from Pellmouth, Westmarrow, and the Vexley dates are finished."),
])
u("S21", "Westmarrow launch email", "2026-06-02", [
 (H, "Email to my new Cornish mailing list about the first trips."),
 (A, "Hi! " + US + "\n\nCheers,\nImelda"),
 (H, "Switch to British spelling now, we moved the business to Westmarrow. Organised, colour, centre."),
 (A, "Hi,\n\nThe first Pellmouth trips are on 14 June. I've organised a launch paddle round Pendennis Point; meet at the sailing centre at 10.\n\nCheers,\nImelda"),
 (H, "Good."),
])
u("S22", "Tidewrack cave tour page", "2026-06-09", [
 (H, "Copy for the new sea cave tour page."),
 (A, "A breathtaking journey into the coast's secret caves."),
 (H, "Don't use breathtaking."),
 (A, "Paddle into three sea caves on a falling tide, with a guide and a head torch."),
])
u("S23", "Tidewrack summer newsletter", "2026-06-16", [
 (H, "Summer newsletter for Tidewrack."),
 (A, long("Hello paddlers,\n\nSummer is here and there is lots to tell you.", 6) + "\n\nCheers,\nImelda"),
 (H, "Keep it under 90 words now, people read these on their phones."),
 (A, "Hello paddlers,\n\nSummer timetable: trips daily at 9, 1 and 6, sunrise on Saturdays. The sea cave tour is back. Book on the site.\n\nCheers,\nImelda"),
])
u("S24", "Guided trips page Westmarrow", "2026-06-23", [
 (H, "Copy for the guided trips page."),
 (A, "I have organized trips for every level from my center on the harbor."),
 (H, "British spelling. And it's we now, not I, I've hired two guides."),
 (A, "We run guided trips for every level from our base on the harbour, organised by tide and wind on the day."),
])
u("S25", "Tidewrack booking confirmation update", "2026-07-01", [
 (H, "Update the booking confirmation email."),
 (A, "Your booking is confirmed. Meet at the slipway.\n\nCheers,\nImelda"),
 (H, "Stop signing off with cheers. Sign off with 'Paddle on, Imelda'."),
 (A, "Your booking is confirmed. Meet at the slipway 15 minutes early.\n\nPaddle on,\nImelda"),
])
u("S26", "Hen party enquiry reply", "2026-07-08", [
 (H, "Reply to a hen party asking about a group trip."),
 (A, long("Dear bride-to-be,\n\nThank you for your lovely enquiry about a group trip.", 6) + "\n\nPaddle on,\nImelda"),
 (H, "Under 90 words please."),
 (A, "Hi Sam,\n\nWe can take up to 12 on a two-hour trip with a beach stop for fizz. Weekday mornings are calmest. Send me the date and numbers.\n\nPaddle on,\nImelda"),
])
u("S27", "Snapboard post sunrise", "2026-07-15", [
 (H, "Snapboard post about this morning's sunrise trip."),
 (A, "Sunrise magic 🌅🛶 #sunrise #kayak #cornwall"),
 (H, "No emojis anymore, they look cheap."),
 (A, "Flat water and a pink sky off Pendennis this morning. #sunrise #kayak #cornwall"),
])
u("S28", "Tidewrack Pellmouth partner email", "2026-07-22", [
 (H, "Email to a Pellmouth café about a paddle-and-breakfast offer."),
 (A, "We have organized a program with your favorite pastries."),
 (H, "British spelling please, organised and programme and favourite."),
 (A, "Hi Tamsin,\n\nWe've organised a paddle-and-breakfast programme for Saturdays and we'd love your pastries to be the favourite part of it.\n\nPaddle on,\nImelda"),
])
u("S29", "Voucher reminder email", "2026-08-05", [
 (H, "Reminder email about gift vouchers expiring."),
 (A, "Your voucher expires soon.\n\nCheers,\nImelda"),
 (H, "Never sign off with cheers anymore. Sign off with 'Paddle on, Imelda'."),
 (A, "Your Tidewrack voucher expires on 30 September. Book any trip before then.\n\nPaddle on,\nImelda"),
])
u("S30", "Autumn newsletter", "2026-08-19", [
 (H, "Autumn newsletter for Tidewrack."),
 (A, long("Hello paddlers,\n\nAutumn is coming and there is lots happening.", 6) + "\n\nPaddle on,\nImelda"),
 (H, "Keep it under 90 words."),
 (A, "Hello paddlers,\n\nAutumn trips run at weekends until 31 October. Warmer wetsuits are in, and the seal pups arrive in September.\n\nPaddle on,\nImelda"),
])
u("S31", "Snapboard post seal pups", "2026-09-02", [
 (H, "Snapboard post about the first seal pup of the season."),
 (A, "First pup of the season 🦭💙 #seals #cornwall"),
 (H, "No emojis."),
 (A, "First seal pup of the season, hauled out on the cove below the cliffs. We keep our distance. #seals #cornwall #kayak"),
])
u("S32", "Tidewrack team page", "2026-09-09", [
 (H, "About page text for Tidewrack."),
 (A, "I started Tidewrack in 2019 and I guide every trip myself."),
 (H, "We not I, there are three of us now."),
 (A, "We started Tidewrack in 2019. Today there are three of us guiding: Imelda, Kit and Ros."),
])
u("S33", "Regulars autumn offer email", "2026-09-16", [
 (H, "Email offering regulars an autumn discount."),
 (A, "Dear Valued Customer,\n\nWe are pleased to offer you a discount.\n\nYours sincerely,\nImelda"),
 (H, "From now on, less formal please, the regulars hate stiff emails."),
 (A, "Hi,\n\nThanks for paddling with us this year. Here's 20% off any autumn trip, just for regulars.\n\nPaddle on,\nImelda"),
])
u("S34", "Snapboard post autumn colours", "2026-09-23", [
 (H, "Snapboard post about autumn colours on the river trip."),
 (A, "Gold and copper on the Helford. #autumn #river #kayak #cornwall #helford"),
 (H, "Max 3 hashtags."),
 (A, "Gold and copper on the Helford this week. #autumn #kayak #cornwall"),
])
u("S35", "Thank you email to regulars", "2026-09-30", [
 (H, "End-of-season thank you email to regulars."),
 (A, "Dear Patrons,\n\nWe extend our sincere gratitude for your custom this season.\n\nYours faithfully,\nImelda"),
 (H, "Less formal."),
 (A, "Hi all,\n\nThat's the season done. Thanks for every early start and every wet ride home. See you in spring.\n\nPaddle on,\nImelda"),
])
u("S36", "Winter price list email", "2026-10-07", [
 (H, "Email with next year's price list."),
 (A, "Prices for next year are attached: £45 for a half day."),
 (H, "Leave out the price for now."),
 (A, "Next year's trips are on the site. Booking opens in January."),
])
u("S37", "Kit list question", "2026-10-14", [
 (H, "What should beginners bring on a kayak trip?"),
 (A, "Water, a towel, a warm layer and shoes that can get wet."),
 (H, "Great, thanks."),
])
u("S38", "Supplier question", "2026-10-21", [
 (H, "Who makes good sit-on-top kayaks for hire fleets?"),
 (A, "Look at the sturdier rotomoulded brands; they last."),
 (H, "No, I meant ones under £500."),
 (A, "Under £500, the entry rotomoulded models from the bigger brands are your best bet."),
])
u("S39", "Accounting question", "2026-10-28", [
 (H, "Can I claim wetsuits as a business expense?"),
 (A, "Yes, kit used only for the business is usually allowable. Check with your accountant."),
 (H, "Thanks."),
])
u("S40", "Tidewrack winter closure email", "2026-11-04", [
 (H, "Email saying we're closed for winter."),
 (A, "Dear valued customers, we are delighted to inform you that we will be closing! See you soon!"),
 (H, "Less formal. No exclamation marks."),
 (A, "Hi all,\n\nWe're closed for winter from 9 November. Vouchers make good presents. Back on the water in March.\n\nPaddle on,\nImelda"),
])


def write_export(convs, path, tag):
    path.mkdir(parents=True, exist_ok=True)
    data = []
    for n, (cid, title, date, turns) in enumerate(convs):
        msgs = []
        for i, (who, text) in enumerate(turns):
            m = {"uuid": f"m-{tag}-{cid}-{i}", "sender": who,
                 "created_at": f"{date}T09:{i:02d}:00.000000Z", "updated_at": f"{date}T09:{i:02d}:00.000000Z",
                 "attachments": [], "files": []}
            if (n + i) % 2:
                m["text"] = ""
                m["content"] = [{"type": "text", "text": text}]
            else:
                m["text"] = text
            msgs.append(m)
        data.append({"uuid": f"d00dfeed-{tag}-4000-8000-{n:012d}", "name": title, "summary": "",
                     "created_at": f"{date}T09:00:00.000000Z", "updated_at": f"{date}T10:00:00.000000Z",
                     "account": {"uuid": "acc-r12"}, "chat_messages": msgs})
    with zipfile.ZipFile(path / "export.zip", "w") as z:
        z.writestr("conversations.json", json.dumps(data, ensure_ascii=False))
        z.writestr("users.json", json.dumps([{"uuid": "acc-r12", "full_name": "Test User"}]))
        z.writestr("projects.json", "[]")


def write_cc(path):
    pdir = path / "claude" / "projects" / "-home-dev-ledgerling"
    pdir.mkdir(parents=True, exist_ok=True)
    ev = []
    def add(d): ev.append(json.dumps(d, ensure_ascii=False))
    sid = "s-ledgerling-1"
    add({"type": "user", "isMeta": True, "sessionId": sid, "message": {"role": "user", "content": "<command-name>/clear</command-name>"}, "timestamp": "2026-04-22T09:00:00Z"})
    add({"type": "user", "sessionId": sid, "cwd": "/home/dev/ledgerling", "message": {"role": "user", "content": "Write a commit message for the staged Ledgerling reminder fix."}, "timestamp": "2026-04-22T09:01:00Z"})
    add({"type": "assistant", "sessionId": sid, "message": {"role": "assistant", "content": [{"type": "text", "text": "Let me check the git log first."}, {"type": "tool_use", "id": "tu1", "name": "Bash", "input": {"command": "git log --oneline -5 && git diff --staged"}}]}, "timestamp": "2026-04-22T09:01:10Z"})
    add({"type": "user", "sessionId": sid, "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "tu1", "content": "diff --git a/remind.ts b/remind.ts\n- sendAt(due)\n+ sendAt(due, tz)"}]}, "timestamp": "2026-04-22T09:01:12Z"})
    add({"type": "assistant", "sessionId": sid, "message": {"role": "assistant", "content": [{"type": "text", "text": "🐛 Fixed the reminder scheduling so that payment reminders are now sent in the client's own time zone instead of the server's time zone"}]}, "timestamp": "2026-04-22T09:01:20Z"})
    add({"type": "user", "sessionId": sid, "message": {"role": "user", "content": "No emojis. Keep the subject line under 60 characters."}, "timestamp": "2026-04-22T09:02:00Z"})
    add({"type": "assistant", "sessionId": sid, "message": {"role": "assistant", "content": [{"type": "text", "text": "Send payment reminders in the client's time zone"}]}, "timestamp": "2026-04-22T09:02:10Z"})
    ev.append("{not json")
    (pdir / "session1.jsonl").write_text("\n".join(ev) + "\n", encoding="utf-8")




if __name__ == "__main__":
    write_export(SCOPED, OUT, "5c0p")
    write_cc(OUT)

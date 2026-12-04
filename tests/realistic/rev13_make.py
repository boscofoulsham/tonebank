"""Review-13 held-out export (reviewer data, invented), used as regression data.
Scoped export: four businesses, general chats and a Claude Code session; written to OUTDIR/export.zip and OUTDIR/claude/projects.
"""
import json, sys, zipfile
from pathlib import Path

OUT = Path(sys.argv[1])
H, A = "human", "assistant"
FILL = ("Everything is made in small runs and checked by hand before it goes out. "
        "Replies come from a real person, usually within the day. ")


def long(base, n=3):
    return base + " " + FILL * n


SCOPED, SINGLE = [], []


def s(cid, title, date, turns): SCOPED.append((cid, title, date, turns))
def u(cid, title, date, turns): SINGLE.append((cid, title, date, turns))


# ============================ SCOPED ============================
# ---- A: Mossgrove Ferments (kombucha, Odalys). Casual, typos, lower-case 'mossgrove'. British. ----
s("A01", "Mossgrove stockist email", "2026-03-03", [
 (H, "write an email from mossgrove ferments to a deli asking if they want to stock our kombucha"),
 (A, long("Dear Sir or Madam,\n\nWe at Mossgrove Ferments are writing to propose a stocking arrangement. Our unparalleled range is brewed with heartfelt care and we would be honoured to supply your establishment.") + "\n\nYours faithfully,\nThe Mossgrove Ferments Team"),
 (H, "way too stiff, less formal pls. its I not we, its just me and my jars. dont say unparalleled or heartfelt. sign off Stay curious, Odalys"),
 (A, "Hi there,\n\nI'm Odalys and I brew Mossgrove kombucha in small jars in my kitchen unit. It's a nourishing, sharp drink that sells well next to cheese and bread, and I think your regulars would like it. Happy to drop a few bottles round to try.\n\nStay curious,\nOdalys"),
 (H, "ta"),
])
s("A02", "Kombucha newsletter March", "2026-03-09", [
 (H, "draft the march newsletter for mossgrove subscribers"),
 (A, long("Hello fermentation fans! 🍋🍵🌿✨\n\nSpring is here and our new flavors are zingy, funky and totally vibey! We have a new color of label too!") + "\n\nStay curious,\nOdalys"),
 (H, "brit spellign pls, colour not color. never use zingy, funky or vibey. 2 emojis max"),
 (A, "Hello 🍋\n\nSpring is here and there are two new flavours on the shelf: rhubarb and ginger, and a nourishing green tea brew. The labels have a new colour too, a deep moss green. Find me at the Saturday market as usual. 🌿\n\nStay curious,\nOdalys"),
 (H, "lovely"),
])
s("A03", "Market stall sign text", "2026-03-15", [
 (H, "text for the mossgrove market stall sign"),
 (A, long("We are delighted to present an unrivalled selection of booch. Each bottle of our booch is produced under the most rigorous standards and offered to discerning customers.", 4)),
 (H, "too formal. keep it under 120 words scratch that 90. say fermented tea not booch"),
 (A, "Mossgrove fermented tea. Brewed in small jars, bottled by hand, sold here every Saturday. Try a sample before you buy. Ginger, rhubarb and plain green."),
 (H, "good"),
])
s("A04", "Reply to a mossgrove customer", "2026-03-24", [
 (H, "a customer says her mossgrove bottle leaked in the bag, write a reply"),
 (A, long("Dear Valued Customer,\n\nPlease accept our heartfelt apologies for the inconvenience. We take all feedback seriously.") + "\n\nKind regards,\nMossgrove Ferments"),
 (H, "less formal, shes a regular. no heartfelt pls. sign off Stay curious, Odalys"),
 (A, "Hi Jen,\n\nSorry about the leak. The caps on that batch were loose, so I've changed supplier. I'll swap your bottle on Saturday and add a spare.\n\nStay curious,\nOdalys"),
])
s("A05", "mossgrove snapboard ginger brew", "2026-04-02", [
 (H, "snapboard post for the new mossgrove ginger brew"),
 (A, "Our new ginger booch is HERE 🍋🔥🎉🌿✨ Zingy, fiery and ready for summer. Grab a bottle this weekend!"),
 (H, "no more than two emojis. say fermented tea not booch. never use zingy"),
 (A, "New ginger fermented tea on the stall this Saturday 🌿 Sharp, warming and nourishing. 🍋"),
])
s("A06", "Mossgrove wholesale price email", "2026-04-11", [
 (H, "email to the farm shop with my mossgrove wholesale prices"),
 (A, long("Dear Farm Shop Team,\n\nWe are pleased to share our wholesale price list. We believe our range offers excellent value and we look forward to working together.", 4) + "\n\nStay curious,\nOdalys"),
 (H, "leave out the price for this one. its me not us, I run it alone. under 90 words"),
 (A, "Hi both,\n\nI'd love to talk about stocking Mossgrove fermented tea. I brew it myself in small batches and can deliver every fortnight. Could I bring samples on Thursday?\n\nStay curious,\nOdalys"),
 (H, "great"),
])
s("A07", "mossgrove workshop invite", "2026-04-19", [
 (H, "invite for my mossgrove fermentation workshop"),
 (A, long("Join us for an unparalleled fermentation workshop! We have organized a hands-on session where you will learn to brew.")),
 (H, "british spelling, organised not organized. and dont say unparalleled"),
 (A, "Come and learn to brew kombucha at home. I've organised a two-hour session at the unit on 9 May, with jars, starter cultures and tea to take away. Twelve places, and the colour of a good brew is the first thing you'll learn to read.\n\nStay curious,\nOdalys"),
 (H, "perfect"),
])
s("A08", "Mossgrove farmers market email", "2026-04-28", [
 (H, "write a short email to my mailing list saying I'll be at the market"),
 (A, "Hi all,\n\nI'll be at the Sunday market this week with three flavours.\n\nStay curious,\nOdalys"),
 (H, "No, I meant the Saturday market."),
 (A, "Hi all,\n\nI'll be at the Saturday market this week with three flavours and a nourishing new green tea brew.\n\nStay curious,\nOdalys"),
 (H, "great"),
])
s("A09", "Mossgrove tasting notes", "2026-05-06", [
 (H, "tasting notes for the three mossgrove flavours, a line each"),
 (A, "Ginger: sharp and warming. Rhubarb: tart, a little sweet. Green tea: clean, nourishing and dry."),
 (H, "thanks"),
])
s("A10", "Mossgrove sampler box email", "2026-05-15", [
 (H, "email announcing the mossgrove sampler box"),
 (A, long("Hi friends,\n\nOur funky new sampler box has landed. Six bottles, three flavours, one very funky box.")),
 (H, "dont use funky"),
 (A, "Hi all,\n\nThe sampler box is ready: six bottles, two of each flavour, in a box you can recycle. It's a nourishing present and a good way to find your favourite.\n\nStay curious,\nOdalys"),
])

# ---- B: Ødegrin Analytics with product Tallyfin (US B2B SaaS). Typed 'odegrin' too. ----
s("B01", "Tallyfin launch email", "2026-02-02", [
 (H, "Write the launch email for Tallyfin, the new Ødegrin Analytics churn dashboard."),
 (A, long("We're thrilled to unveil Tallyfin: a robust, best-of-breed, plug-and-play platform that will, without a doubt, transform how your team sees churn. Our colour-coded views were designed by our team.", 4)),
 (H, "Use American spelling, our customers are all in the US. Don't use robust, best-of-breed, or plug-and-play. Drop 'without a doubt'."),
 (A, "Tallyfin is live. It shows which accounts are likely to churn next month and why, with color-coded risk scores your customer success team can act on the same day. Connect your billing data in ten minutes and see the first report today."),
 (H, "good"),
])
s("B02", "Ødegrin Analytics partner outreach", "2026-02-09", [
 (H, "Draft partner outreach from Ødegrin Analytics to agencies that resell analytics tools."),
 (A, long("Howdy partners!\n\nØdegrin Analytics offers an unparalleled opportunity to join a vibrant ecosystem of resellers. Our partner program is unlike anything else in the market.", 5)),
 (H, "Don't say howdy. Don't say vibrant or unparalleled. Keep it under 150 words."),
 (A, "Hi Dana,\n\nØdegrin Analytics makes Tallyfin, a churn dashboard for subscription companies. Agencies that resell it keep 20% of the first year's revenue, and we handle onboarding and support. Would a 20-minute call next week work to see if it fits your clients?\n\nBest,\nPriya"),
])
s("B03", "odegrin webinar invite", "2026-02-16", [
 (H, "write an invite for the odegrin webinar on churn signals"),
 (A, long("Curious about churn? Join our robust session on nourishing your pipeline. The webinar will be hosted by our data team and questions will be answered by experts.")),
 (H, "Don't say curious or nourishing, it's fluffy. Never use robust. Use the active voice."),
 (A, "Join our head of data on 4 March for 40 minutes on the three signals that predict churn. She'll show real dashboards and answer your questions live. Register below."),
 (H, "thanks"),
])
s("B04", "Tallyfin release notes email", "2026-02-25", [
 (H, "Release notes email for Tallyfin 2.3."),
 (A, long("Howdy!\n\nTallyfin 2.3 has been released by the team. Exports have been optimised and a new colour scheme has been introduced.")),
 (H, "American spelling please, optimized not optimised. Never use howdy. Use the active voice."),
 (A, "Hi,\n\nWe shipped Tallyfin 2.3 today. We optimized exports so large accounts download in seconds, and we added a high-contrast color scheme. Update notes are in the app."),
])
s("B05", "Tallyfin customer story", "2026-03-04", [
 (H, "Write a short customer story about how a meal-kit company used Tallyfin."),
 (A, long("Without a doubt, this vibrant meal-kit brand has transformed its retention. Their vibrant team now uses Tallyfin daily.")),
 (H, "No vibrant. Never write 'without a doubt'."),
 (A, "A meal-kit company with 40,000 subscribers connected Tallyfin in January. Within six weeks its team cut monthly churn from 7% to 5% by calling at-risk customers before renewal."),
 (H, "great"),
])
s("B06", "Ødegrin pricing page FAQ", "2026-03-12", [
 (H, "FAQ answer for the Ødegrin pricing page: when does the trial end?"),
 (A, "Your Tallyfin trial ends on Thursday at midnight, and you won't be charged until you pick a plan."),
 (H, "Change Thursday to Friday."),
 (A, "Your Tallyfin trial ends on Friday at midnight, and you won't be charged until you pick a plan."),
 (H, "thanks"),
])
s("B07", "Tallyfin onboarding email", "2026-03-20", [
 (H, "Day-one onboarding email for new Tallyfin users."),
 (A, long("Welcome! We hope you're curious to explore Tallyfin. Think of it as nourishing your customer relationships with data.", 6)),
 (H, "Keep it under 150 words. Never say nourishing. Don't use curious."),
 (A, "Welcome to Tallyfin.\n\nStart by connecting your billing system under Settings. Your first churn report appears within the hour. If you get stuck, reply to this email and a real person will help."),
])
s("B08", "odegrin board update", "2026-03-29", [
 (H, "summarize this quarter for the odegrin board in five bullets"),
 (A, "- Revenue up 18%\n- Churn down to 3.1%\n- Two senior hires\n- Tallyfin 2.3 shipped\n- Runway 26 months"),
 (H, "No, I meant the Q1 numbers only."),
 (A, "- Q1 revenue up 12%\n- Q1 churn 3.4%\n- One senior hire\n- Tallyfin 2.2 shipped\n- Runway 27 months"),
 (H, "ok thanks"),
])
s("B09", "Tallyfin churn report summary", "2026-04-07", [
 (H, "Summary paragraph for the Tallyfin monthly churn report."),
 (A, "This month's best-of-breed analysis shows churn concentrated in annual plans."),
 (H, "Don't use best-of-breed."),
 (A, "This month, churn was concentrated in annual plans that came up for renewal without a check-in call."),
])
s("B10", "Tallyfin webinar follow-up", "2026-04-15", [
 (H, "Follow-up email to people who attended the Tallyfin webinar."),
 (A, "Hi,\n\nThanks for joining us on Tuesday. The recording and slides are linked below, and you can book a 15-minute walkthrough with our team any time this month."),
 (H, "perfect"),
])

# ---- C: Łęgowski Upholstery (Bożydar). Formal, reason clauses. Typed 'legowski', 'łęgowski'. British. ----
s("C01", "Łęgowski Upholstery quote email", "2026-02-05", [
 (H, "Please write a reply to a designer who asked Łęgowski Upholstery for a quote on six dining chairs."),
 (A, long("Hey! Thanks so much for reaching out 😊 I'd love to help with your chairs. I can match any color you like and I'm sure you'll love the result!")),
 (H, "Please make it more formal, because our clients are interior designers. Please use 'we', not 'I', because the workshop has four upholsterers. British spelling, please."),
 (A, "Dear Ms Hartley-Vane,\n\nThank you for your enquiry. We would be glad to re-cover the six dining chairs. We can match the colour of your sample and will confirm a price once we have seen the frames.\n\nKind regards,\nBożydar Łęgowski"),
 (H, "Thank you."),
])
s("C02", "Fabric samples email", "2026-02-13", [
 (H, "Please draft an email from Łęgowski Upholstery sending fabric samples to a client."),
 (A, long("Howdy!\n\nEnclosed are some exquisite, sumptuous and opulent fabrics of unparalleled quality.")),
 (H, "Please avoid exquisite, sumptuous and opulent. Please never use 'howdy', because our clients find it flippant. Do not use 'unparalleled', because it is an empty boast."),
 (A, "Dear Mr Oduya-Pell,\n\nPlease find enclosed four fabric samples for the armchair: two wools, a linen and a cotton velvet. Each is suitable for daily use. We would be glad to discuss them by telephone.\n\nKind regards,\nBożydar Łęgowski"),
])
s("C03", "legowski workshop newsletter", "2026-02-22", [
 (H, "Please write the spring newsletter for legowski upholstery clients."),
 (A, long("Spring has brought a vibrant new season to our workshop. Curious about our latest commissions? We send our sincere thanks to every client.")),
 (H, "Do not use 'vibrant' or 'curious', because they are overused. Write 'heartfelt' rather than 'sincere'. Sign off with 'Kind regards, Bożydar Łęgowski'."),
 (A, "Dear clients,\n\nThis spring we have finished a pair of wingback chairs for a library and re-covered a chaise longue in green wool. We send our heartfelt thanks to everyone who has trusted us with their furniture this year.\n\nKind regards,\nBożydar Łęgowski"),
 (H, "Thank you, that is right."),
])
s("C04", "Chair restoration estimate", "2026-03-03", [
 (H, "Please write an estimate letter for restoring a Victorian nursing chair for a museum."),
 (A, long("Hi! I reckon you're curious about the cost. Without a doubt this chair will look great when we're done.")),
 (H, "More formal, please, because this is a museum client. Please do not write 'curious'. Never write 'without a doubt', because it sounds unsure."),
 (A, "Dear Dr Ashcombe-Tull,\n\nWe estimate that the restoration of the nursing chair will take four weeks. The work includes regluing the frame, new webbing and springs, and a horsehair stuffing in keeping with the period.\n\nKind regards,\nBożydar Łęgowski"),
])
s("C05", "łęgowski snapboard sofa post", "2026-03-14", [
 (H, "please write an snapboard post for łęgowski upholstery about a re-covered sofa"),
 (A, "I just finished this sumptuous, vibrant sofa and I'm so proud of it!"),
 (H, "Please avoid 'sumptuous' and 'vibrant', because they are clichés. We not I, please, because it is a team."),
 (A, "We have re-covered this three-seat sofa in a dark green wool. The frame was reglued and the cushions refilled."),
])
s("C06", "Reply to a designer's enquiry", "2026-03-25", [
 (H, "Please reply to a designer asking Łęgowski Upholstery about lead times."),
 (A, long("Dear designer,\n\nWith sincere thanks for your message, we are pleased to share our lead times for the coming months, which vary by project and fabric availability.", 6) + "\n\nBest,\nThe team"),
 (H, "Write 'heartfelt' rather than 'sincere'. Sign off with 'Kind regards, Bożydar Łęgowski'. Please keep it under 200 words, because designers skim."),
 (A, "Dear Mr Fenn-Ardley,\n\nWith heartfelt thanks for your message. Our lead time is currently six weeks for chairs and ten weeks for sofas. We can shorten this if the fabric is supplied.\n\nKind regards,\nBożydar Łęgowski"),
])
s("C07", "Upholstery course email", "2026-04-06", [
 (H, "Please write an email about the Łęgowski Upholstery weekend course."),
 (A, long("Howdy folks!\n\nOur weekend course will help you organize your own projects and pick the right color fabrics.", 6)),
 (H, "Please keep it under 200 words. British spelling, please, because we are in the UK. Do not use the word howdy."),
 (A, "Dear all,\n\nWe run a two-day course on traditional upholstery. You will strip and re-cover a drop-in seat, learn to organise your tools and choose a colour and weave that will last.\n\nKind regards,\nBożydar Łęgowski"),
])
s("C08", "Łęgowski client update", "2026-04-16", [
 (H, "Please write an update to a client that their ottoman is ready."),
 (A, "Dear Mrs Kettering-Bloom,\n\nYour ottoman is ready for collection. As agreed, we have applied the 10% discount to the invoice.\n\nKind regards,\nBożydar Łęgowski"),
 (H, "Don't mention the discount yet."),
 (A, "Dear Mrs Kettering-Bloom,\n\nYour ottoman is ready for collection at your convenience.\n\nKind regards,\nBożydar Łęgowski"),
 (H, "Thank you."),
])
s("C09", "Łęgowski Upholstery open day", "2026-04-27", [
 (H, "Please write a short notice for the Łęgowski Upholstery workshop open day."),
 (A, "The workshop is open to visitors on Saturday 16 May from ten until four. We will demonstrate hand-tied springing and show finished commissions."),
 (H, "Thank you."),
])

# ---- D: Thistlegate Climbing (bouldering gym, Marisol). Dictated, lower case, spoken punctuation. ----
s("D01", "Thistlegate new wall email", "2026-02-03", [
 (H, "write an email to thistlegate members about the new competition wall full stop"),
 (A, long("Hey everyone! 🧗🔥\n\nWe're thrilled to share our heartfelt thanks for your patience while we built our epic new competition wall. It has forty new problems and a new matting system.", 4)),
 (H, "no emojis full stop dont say heartfelt comma its cheesy full stop keep it under 80 words no wait 60 words full stop"),
 (A, "Howdy climbers,\n\nThe new competition wall opens on Monday. Forty fresh problems, new matting and a vibrant set of colours from our setters. Come and try it.\n\nClimb on,\nMarisol"),
 (H, "perfect"),
])
s("D02", "Snapboard caption setters week", "2026-02-10", [
 (H, "snapboard caption for setters week at thistlegate"),
 (A, "SETTERS WEEK 💪🔥🧗 Epic new problems, insane overhangs and sick dynos all week long at the gym, come and test yourselves against the hardest set we've ever done!"),
 (H, "dont say epic comma insane or sick full stop captions under twenty five words full stop no emojis"),
 (A, "Setters week at Thistlegate. New problems every day on the vibrant overhang. Come and try them."),
 (H, "thanks"),
])
s("D03", "Membership price rise email", "2026-02-19", [
 (H, "email about the thistlegate membership price going up"),
 (A, long("Dear members,\n\nWithout a doubt, our nourishing community is what makes Thistlegate special. From April, monthly membership will rise by four pounds.")),
 (H, "start with howdy climbers comma not dear members full stop never say nourishing comma and drop without a doubt full stop sign off with see you on the wall comma marisol scratch that climb on comma marisol"),
 (A, "Howdy climbers,\n\nFrom April, monthly membership goes up by four pounds. It pays for new holds and longer opening hours in a vibrant, busy gym.\n\nClimb on,\nMarisol"),
 (H, "great"),
])
s("D04", "Kids club email", "2026-03-01", [
 (H, "email to parents about the thistlegate kids club"),
 (A, long("Hi parents! 🎉🧗\n\nWe send heartfelt thanks for joining our nourishing kids club, a fun and safe space for young climbers to grow.", 4)),
 (H, "no emojis full stop dont say heartfelt or nourishing full stop under 60 words full stop"),
 (A, "Howdy climbers,\n\nKids club runs every Saturday from nine. Coaches set vibrant easy problems and the kids work up to the top wall. Book a place at the desk.\n\nClimb on,\nMarisol"),
])
s("D05", "Thistlegate comp Snapboard caption", "2026-03-12", [
 (H, "snapboard caption for the thistlegate bouldering comp this weekend"),
 (A, "EPIC comp this weekend at the gym!!! Bring your friends, bring your chalk and bring your best game because this is going to be the biggest climbing party of the year"),
 (H, "never say epic full stop under twenty five words full stop"),
 (A, "Bouldering comp this Saturday at Thistlegate. Forty problems, all grades, prizes at six."),
])
s("D06", "Route setter job ad", "2026-03-20", [
 (H, "job ad for a route setter at thistlegate"),
 (A, long("Dear applicants,\n\nWithout a doubt, this is the most exciting role in climbing. We are seeking a route setter to join our team.") + "\n\nBest,\nThe Team"),
 (H, "drop without a doubt full stop start with howdy climbers full stop sign off climb on comma marisol"),
 (A, "Howdy climbers,\n\nWe are hiring a route setter, three days a week. You will set for all grades on our vibrant walls and help run the comps.\n\nClimb on,\nMarisol"),
])
s("D07", "Holiday hours email", "2026-04-02", [
 (H, "email with the thistlegate easter opening hours"),
 (A, long("Howdy climbers,\n\nOver Easter we will be open on different hours. Here they are, day by day, with notes on the café and the kids club.")),
 (H, "for this one only keep it under 30 words full stop"),
 (A, "Howdy climbers,\n\nEaster hours: Friday and Monday ten till six, weekend nine till eight.\n\nClimb on,\nMarisol"),
 (H, "thanks"),
])
s("D08", "Thistlegate April newsletter", "2026-04-10", [
 (H, "april newsletter for thistlegate members"),
 (A, "Howdy climbers,\n\nApril brings a vibrant new circuit on the slab, a yoga class on Wednesdays and longer hours on Sundays.\n\nClimb on,\nMarisol"),
 (H, "lovely thanks"),
])

# ---- G: general (no business), rules owned by no business ----
s("G01", "Note to neighbour about a parcel", "2026-01-20", [
 (H, "Write a note to my neighbour saying I took in their parcel."),
 (A, "Dear neighbour — I hope you're well — I took in a parcel for you this morning."),
 (H, "No em dashes. Don't start with 'I hope you're well'."),
 (A, "Hello, I took in a parcel for you this morning. Knock whenever suits you."),
])
s("G02", "Birthday message for a friend", "2026-02-15", [
 (H, "Short birthday message for my friend Rowan."),
 (A, "Happy birthday, Rowan — have a wonderful day — you deserve it."),
 (H, "no em dashes please"),
 (A, "Happy birthday, Rowan. Have a wonderful day, you deserve it."),
])
s("G03", "Complaint to a train company", "2026-03-18", [
 (H, "Complaint email about a cancelled train."),
 (A, "I hope you're well. I am writing about the cancelled 08:10 service on 12 March."),
 (H, "Don't open with 'I hope you're well'."),
 (A, "I am writing about the cancelled 08:10 service on 12 March, which made me miss a hospital appointment."),
])
s("N01", "Recipe ideas for leftover rice", "2026-02-20", [
 (H, "What can I make with leftover rice?"),
 (A, "Fried rice, rice pudding, arancini or stuffed peppers."),
 (H, "How long does cooked rice keep in the fridge?"),
 (A, "About a day, if it was cooled quickly."),
])
s("N02", "Explain compound interest", "2026-03-08", [
 (H, "Explain compound interest simply."),
 (A, "You earn interest on your interest as well as on the money you put in."),
 (H, "thanks, perfect"),
])
s("N03", "Packing list for a hiking trip", "2026-04-04", [
 (H, "Packing list for a hiking trip."),
 (A, "Boots, waterproof, map, water, snacks, first aid kit, head torch."),
 (H, "No, I meant for three days."),
 (A, "Boots, waterproof, map, water filter, food for three days, stove, sleeping bag, tent, first aid kit, head torch."),
 (H, "thanks"),
])

# ============================ SINGLE USER ============================
# Ottilie, freelance illustrator ("Inkwhistle Studio"), client "Larkspindle Press". Jan to Nov 2026.
u("U01", "Larkspindle Press cover brief reply", "2026-01-08", [
 (H, "Reply to Larkspindle Press about their cover brief."),
 (A, long("Hey there! Thanks for the brief, it looks super fun and we can't wait to get going on it!")),
 (H, "Too casual, make it more formal. Open with 'Dear', not 'Hey'. Sign off with 'Best, Ottilie'."),
 (A, "Dear Ms Penhallow,\n\nThank you for the brief. I can deliver three rough sketches by 30 January and final artwork three weeks after you choose one.\n\nBest,\nOttilie"),
])
s_ = None
u("U02", "Invoice reminder email", "2026-01-14", [
 (H, "Email reminding a client about an overdue invoice."),
 (A, long("Hi! Just a friendly reminder that invoice 112 is now overdue! The color proofs were approved on 2 December and payment terms were 30 days!", 7)),
 (H, "Keep it under 200 words. No exclamation marks. British spelling please, colour not color."),
 (A, "Dear Mr Quayle,\n\nInvoice 112 for the colour proofs approved on 2 December is now two weeks overdue. Could you let me know when it will be paid?\n\nBest,\nOttilie"),
])
u("U03", "Inkwhistle Studio intro to new client", "2026-01-21", [
 (H, "Intro email from Inkwhistle Studio to a new client."),
 (A, long("Dear Ms Corran,\n\nAt Inkwhistle Studio we create hand-lettered, one-of-a-kind artwork. Our team would love to work with you.")),
 (H, "It's I, not we, I work alone. Don't say hand-lettered, every illustrator says it."),
 (A, "Dear Ms Corran,\n\nI'm Ottilie, the illustrator behind Inkwhistle Studio. I draw book covers and editorial pieces, mostly in ink and watercolour. My portfolio is attached.\n\nBest,\nOttilie"),
])
u("U04", "Ideas for a sketchbook theme", "2026-01-29", [
 (H, "Give me five themes for a month of sketchbook pages."),
 (A, "Kitchen tools, bus stops, hands, weather, things that are blue."),
 (H, "thanks, lovely"),
])
u("U05", "Commission quote email", "2026-02-04", [
 (H, "Quote email for a poster commission."),
 (A, long("Hey Sam,\n\nHere are the deliverables and the fee for the poster. The deliverables include two rounds of changes.")),
 (H, "Never use 'deliverables'. Sign off with 'Best, Ottilie'. Open with Dear not Hey."),
 (A, "Dear Sam,\n\nFor the poster I would supply one A2 illustration, print-ready, with two rounds of changes. The fee is in the attached quote.\n\nBest,\nOttilie"),
])
u("U06", "Snapboard post new print", "2026-02-11", [
 (H, "Snapboard post for my new print."),
 (A, "My whimsical new print is out now 🎨✨🌙 Grab one before they're gone! #illustration #art #print #inkwhistle #artistsoninstagram #prints"),
 (H, "No emojis. Don't use whimsical, it's lazy. british spelling pls"),
 (A, "New print in the shop: a night bus in blue and grey ink, A4, signed. Fifty copies. #illustration #print"),
])
u("U07", "Gallery submission email", "2026-02-19", [
 (H, "Email to a gallery about the spring show."),
 (A, long("Dear curator,\n\nI make hand-lettered, hand-drawn work and would love to be part of the summer show.")),
 (H, "No, I meant the spring show. And don't say hand-lettered."),
 (A, "Dear curator,\n\nI would like to submit three ink drawings for the spring show. Details and sizes are attached.\n\nBest,\nOttilie"),
])
u("U08", "Snapboard caption sketchbook", "2026-03-02", [
 (H, "Snapboard caption for a sketchbook page."),
 (A, "A page from this week's sketchbook 🖊️📒 I spent a long time on this one and I am really happy with how the shadows came out on the kettle and the cups and the old tin #sketchbook #ink #drawing #dailydrawing #illustration"),
 (H, "Captions under 40 words. Max 3 hashtags. No emojis."),
 (A, "This week's sketchbook: the kettle, two cups and the old biscuit tin. #sketchbook #ink #drawing"),
])
u("U09", "Larkspindle Press sketches email", "2026-03-09", [
 (H, "Email sending Larkspindle Press the cover sketches."),
 (A, long("Dear Ms Penhallow,\n\nWe are pleased to enclose the three sketches! We hope they meet with your approval!", 7)),
 (H, "Less formal, they're friendly. I not we. Keep it under 200 words. No exclamation marks."),
 (A, "Dear Ms Penhallow,\n\nHere are the three sketches. I like the second one best, but I'm happy to take any of them forward.\n\nBest,\nOttilie"),
])
u("U10", "Studio newsletter March", "2026-03-17", [
 (H, "March newsletter for Inkwhistle Studio subscribers."),
 (A, long("Hello!\n\nI'm so passionate about this month's work. It has been a busy few weeks.") + "\n\nCheers,\nOttilie"),
 (H, "Never use 'passionate'. Sign off with 'Best, Ottilie'."),
 (A, "Hello,\n\nThis month I finished two covers and started a series of bus stops. Prints of the night bus are back in stock.\n\nBest,\nOttilie"),
])
u("U11", "Price list email", "2026-03-25", [
 (H, "Email sending my price list to a magazine."),
 (A, "Dear editor,\n\nMy day rate is in the attached list, along with prices for spot illustrations.\n\nBest,\nOttilie"),
 (H, "Leave out the price this time."),
 (A, "Dear editor,\n\nI'd love to draw for the magazine. My portfolio is attached.\n\nBest,\nOttilie"),
])
u("U12", "Snapboard post print sale", "2026-04-03", [
 (H, "Snapboard post for my print sale."),
 (A, "Amazing news: an incredible, stunning print sale is on this weekend, with whimsical prints at half price #printsale #illustration #art"),
 (H, "Max 5 hashtags, I want reach. Don't say amazing, incredible or stunning. Whimsical is banned too."),
 (A, "Print sale this weekend: every A4 print half price until Sunday night. #printsale #illustration #art #ink #prints"),
])
u("U13", "Email to an art director", "2026-04-10", [
 (H, "Email to an art director following up on a pitch."),
 (A, "Hey Jo,\n\nI wanted to follow up on the pitch I sent last month because I have not heard anything back yet and I was wondering whether you had a chance to look at it and whether there is anything else you need from me before deciding.\n\nBest,\nOttilie"),
 (H, "Open with Dear. Keep each sentence under 25 words. British spelling."),
 (A, "Dear Jo,\n\nI'm following up on the pitch I sent in March. Is there anything else you need from me?\n\nBest,\nOttilie"),
])
u("U14", "Snapboard post studio corner", "2026-04-22", [
 (H, "Snapboard post showing my studio corner."),
 (A, "My little studio corner ☕🖌️🌿 #studio #illustration"),
 (H, "no emojis please"),
 (A, "The corner where everything gets drawn. #studio #illustration"),
])
u("U15", "Email to a new publisher", "2026-05-05", [
 (H, "Email to a new publisher about a picture book."),
 (A, long("Hi there!\n\nWe would love to show you our deliverables for the picture book! We think the colors will really pop!")),
 (H, "More formal, this is a new publisher. I, not we. Never say deliverables. No exclamation marks. British spelling."),
 (A, "Dear Ms Varga,\n\nI would like to show you the first spreads of a picture book about a lighthouse cat. The colours are ink and watercolour. Could I send a PDF?\n\nBest,\nOttilie"),
])
u("U16", "Snapboard caption ink tests", "2026-05-14", [
 (H, "Snapboard caption for my ink tests."),
 (A, "Testing some new inks today and honestly I could not believe how differently each one behaved on the same paper, the blue bled the most and the black was the cleanest by far #ink #tests"),
 (H, "Under 40 words for captions."),
 (A, "Five new inks on the same paper. The blue bled most, the black stayed clean. #ink #tests"),
])
u("U17", "Workshop reminder email", "2026-05-27", [
 (H, "Reminder email for my drawing workshop."),
 (A, "Dear all,\n\nA reminder that the workshop is on the Tuesday.\n\nBest,\nOttilie"),
 (H, "Change 'the Tuesday' to 'the Thursday'."),
 (A, "Dear all,\n\nA reminder that the workshop is on the Thursday.\n\nBest,\nOttilie"),
 (H, "thanks"),
])
u("U18", "Thank-you email to a client", "2026-06-03", [
 (H, "Thank-you email to a client after a finished job."),
 (A, long("Dear Ms Corran,\n\nI'm so passionate about how this turned out! Thank you!") + "\n\nBest,\nOttilie"),
 (H, "Sign off with 'Warmly, Ottilie' from now on. Don't use passionate. No exclamation marks."),
 (A, "Dear Ms Corran,\n\nThank you for the commission. I enjoyed drawing the garden series and hope it works well in the book.\n\nWarmly,\nOttilie"),
])
u("U19", "Email to a printer", "2026-06-12", [
 (H, "Email to my printer about a reprint."),
 (A, "Dear Ali,\n\nWe would like to reprint the night bus print, 50 copies.\n\nWarmly,\nOttilie"),
 (H, "it's I not we"),
 (A, "Dear Ali,\n\nI'd like to reprint the night bus print, 50 copies, same paper as before.\n\nWarmly,\nOttilie"),
])
u("U20", "Questions about A2 paper", "2026-06-24", [
 (H, "What paper weight is best for A2 ink prints?"),
 (A, "Somewhere between 250 and 310 gsm works well for ink prints."),
 (H, "Is cotton paper worth it?"),
 (A, "For originals yes; for prints it depends on the price you charge."),
])
u("U21", "Larkspindle Press final artwork email", "2026-07-02", [
 (H, "Email delivering the final cover to Larkspindle Press."),
 (A, long("Dear Ms Penhallow,\n\nPlease find attached the final handmade cover artwork, which we finished last night after a long final pass over the color balance and lettering.", 6) + "\n\nWarmly,\nOttilie"),
 (H, "Keep it under 120 words now, 200 is too long. Say hand-lettered, not handmade. British spelling."),
 (A, "Dear Ms Penhallow,\n\nThe final hand-lettered cover is attached as a print-ready PDF, with the colour profile you asked for. Let me know if anything needs changing.\n\nWarmly,\nOttilie"),
])
u("U22", "Snapboard post summer prints", "2026-07-10", [
 (H, "Snapboard post for the summer prints."),
 (A, "Amazing summer prints are here #summer #prints #illustration #art #ink"),
 (H, "Max 3 hashtags. Two emojis max is fine now. Don't say amazing."),
 (A, "Summer prints are in the shop ☀️ Three new scenes from the seaside. 🌊 #summer #prints #illustration"),
])
u("U23", "Short email to a framer", "2026-07-22", [
 (H, "Email to my framer about collecting a piece."),
 (A, long("Dear Kit,\n\nI wanted to arrange a time to collect the framed piece and to ask about the mount colour for the next batch.", 3) + "\n\nWarmly,\nOttilie"),
 (H, "For this one only, keep it under 50 words."),
 (A, "Dear Kit,\n\nCould I collect the framed piece on Friday afternoon?\n\nWarmly,\nOttilie"),
])
u("U24", "Email to a magazine editor", "2026-08-04", [
 (H, "Email to a magazine editor pitching a regular spot."),
 (A, long("Dear Editor,\n\nI am writing formally to propose a series of deliverables for your esteemed publication! I trust this finds you well!", 6) + "\n\nBest,\nOttilie"),
 (H, "Sign off with 'Warmly, Ottilie'. Less formal. No exclamation marks. Never use deliverables. British spelling."),
 (A, "Dear Lena,\n\nI'd love to draw a small monthly piece for the back page, a street scene from somewhere in the city. Some samples are attached.\n\nWarmly,\nOttilie"),
])
u("U25", "Snapboard caption night market", "2026-08-13", [
 (H, "Snapboard caption for my night market drawing."),
 (A, "Night market drawing 🌙🏮✨🎨 I spent three evenings at the stalls with a small sketchbook and a pen and came home with pages and pages of lanterns, cooks and queues #nightmarket #ink"),
 (H, "At most 2 emojis. Captions under 40 words."),
 (A, "Three evenings at the night market with a pen. 🌙 Lanterns, cooks and queues. 🏮 #nightmarket #ink"),
])
u("U26", "Inkwhistle Studio client onboarding email", "2026-09-01", [
 (H, "Onboarding email for a new Inkwhistle Studio client."),
 (A, long("Dear Mr Achebe-Lowe,\n\nWelcome aboard and thank you for choosing me for this commission, which I am very much looking forward to starting as soon as the brief, references and schedule are agreed between us in writing.", 5) + "\n\nWarmly,\nOttilie"),
 (H, "Stop opening with 'Dear', from now on just 'Hi'. Keep it under 120 words. Keep sentences under 25 words."),
 (A, "Hi Tobi,\n\nThanks for choosing me for the commission. I'll send a short questionnaire today. Once the brief is agreed, I'll share a schedule.\n\nWarmly,\nOttilie"),
])
u("U27", "Snapboard post autumn commissions", "2026-09-15", [
 (H, "Snapboard post saying autumn commissions are open."),
 (A, "Autumn commissions are open for handmade portraits #commissions #illustration #portrait"),
 (H, "Max 5 hashtags. Say hand-lettered, not handmade."),
 (A, "Autumn commissions are open: hand-lettered house portraits, A4 or A3. #commissions #illustration #portrait #ink #house"),
])
u("U28", "Email introducing my assistant", "2026-10-02", [
 (H, "Email to clients introducing my new studio assistant, Femi."),
 (A, "Hi all,\n\nI am pleased to introduce Femi, who will help me with scheduling.\n\nWarmly,\nOttilie"),
 (H, "I've taken on an assistant, so it's we from now on, not I."),
 (A, "Hi all,\n\nWe're pleased to introduce Femi, who joins the studio this month and will look after scheduling and print orders.\n\nWarmly,\nOttilie"),
])
u("U29", "Email to a US publisher", "2026-10-09", [
 (H, "Email to a US publisher about a cover."),
 (A, "Hi Morgan,\n\nWe'd love to talk about the cover. The colour palette and the organisation of the lettering are in the attached sketch.\n\nWarmly,\nOttilie"),
 (H, "Use American spelling, this one's for a US publisher."),
 (A, "Hi Morgan,\n\nWe'd love to talk about the cover. The color palette and the organization of the lettering are in the attached sketch.\n\nWarmly,\nOttilie"),
])
u("U30", "Snapboard post autumn sketchbook", "2026-10-20", [
 (H, "Snapboard post for my autumn sketchbook."),
 (A, "My quirky autumn sketchbook 🍂🍁🎃🌰 is full! Every page has something odd on it and I loved making it more than any book this year, so here are my favourite spreads in one long post #sketchbook #autumn"),
 (H, "Use at most 2 emojis. Captions under 40 words. Say whimsical, not quirky."),
 (A, "My whimsical autumn sketchbook is full. 🍂 Here are my favourite spreads. 🍁 #sketchbook #autumn"),
])
u("U31", "Snapboard post book launch", "2026-11-04", [
 (H, "Snapboard post celebrating the launch of the lighthouse cat book."),
 (A, "The lighthouse cat book is out today. #picturebook #illustration"),
 (H, "You can use one exclamation mark."),
 (A, "The lighthouse cat book is out today! #picturebook #illustration"),
 (H, "lovely"),
])
u("U32", "Email to a bookshop", "2026-11-12", [
 (H, "Email to a bookshop about a signing."),
 (A, "Hi Rae,\n\nWe'd love to do a signing at the shop in December. We can bring prints, and the invoice for the posters can follow.\n\nWarmly,\nOttilie"),
 (H, "Don't mention the invoice yet."),
 (A, "Hi Rae,\n\nWe'd love to do a signing at the shop in December, and we can bring prints.\n\nWarmly,\nOttilie"),
 (H, "thanks, perfect"),
])


def write_export(convs, path, tag):
    path.mkdir(parents=True, exist_ok=True)
    data = []
    for n, (cid, title, date, turns) in enumerate(convs):
        msgs = []
        for i, (who, text) in enumerate(turns):
            m = {"uuid": f"m-{tag}-{cid}-{i}", "sender": who,
                 "created_at": f"{date}T10:{i:02d}:00.000000Z", "updated_at": f"{date}T10:{i:02d}:00.000000Z",
                 "attachments": [], "files": []}
            if (n + i) % 2:
                m["text"] = ""
                m["content"] = [{"type": "text", "text": text}]
            else:
                m["text"] = text
            msgs.append(m)
        data.append({"uuid": f"feedc0de-{tag}-4000-8000-{n:012d}", "name": title, "summary": "",
                     "created_at": f"{date}T10:00:00.000000Z", "updated_at": f"{date}T11:00:00.000000Z",
                     "account": {"uuid": "acc-r13"}, "chat_messages": msgs})
    with zipfile.ZipFile(path / "export.zip", "w") as z:
        z.writestr("conversations.json", json.dumps(data, ensure_ascii=False))
        z.writestr("users.json", json.dumps([{"uuid": "acc-r13", "full_name": "Test User"}]))
        z.writestr("projects.json", "[]")


def write_cc(path):
    pdir = path / "claude" / "projects" / "-home-dev-tallyfin"
    pdir.mkdir(parents=True, exist_ok=True)
    ev = []
    def add(d): ev.append(json.dumps(d, ensure_ascii=False))
    sid = "s-tallyfin-1"
    add({"type": "user", "isMeta": True, "sessionId": sid, "message": {"role": "user", "content": "<command-name>/clear</command-name>"}, "timestamp": "2026-04-20T09:00:00Z"})
    add({"type": "user", "sessionId": sid, "cwd": "/home/dev/tallyfin", "message": {"role": "user", "content": "Write a commit message for the staged Tallyfin export fix."}, "timestamp": "2026-04-20T09:01:00Z"})
    add({"type": "assistant", "sessionId": sid, "message": {"role": "assistant", "content": [{"type": "text", "text": "I'll start by looking at the recent commits and the staged diff."}, {"type": "tool_use", "id": "tu1", "name": "Bash", "input": {"command": "git log --oneline -5 && git diff --staged"}}]}, "timestamp": "2026-04-20T09:01:10Z"})
    add({"type": "user", "sessionId": sid, "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "tu1", "content": "diff --git a/export.py b/export.py\n- rows = fetch()\n+ rows = fetch(batch=500)"}]}, "timestamp": "2026-04-20T09:01:12Z"})
    add({"type": "assistant", "sessionId": sid, "message": {"role": "assistant", "content": [{"type": "text", "text": "✨ Improved the CSV export so that very large Tallyfin accounts are now fetched in batches of five hundred rows instead of all at once"}]}, "timestamp": "2026-04-20T09:01:20Z"})
    add({"type": "user", "sessionId": sid, "message": {"role": "user", "content": "No emojis in commit messages. Keep the subject under 50 characters."}, "timestamp": "2026-04-20T09:02:00Z"})
    add({"type": "assistant", "sessionId": sid, "message": {"role": "assistant", "content": [{"type": "text", "text": "Fetch large CSV exports in batches"}]}, "timestamp": "2026-04-20T09:02:10Z"})
    ev.append("{not json")
    (pdir / "session1.jsonl").write_text("\n".join(ev) + "\n", encoding="utf-8")


if __name__ == "__main__":
    write_export(SCOPED, OUT, "5c0p")
    write_cc(OUT)

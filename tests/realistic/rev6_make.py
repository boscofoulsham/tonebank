"""Round-6 reviewer generator: invented claude.ai export + Claude Code session.

Four invented businesses:
  QF  Quillfeather Bindery   (Wexmoor, bookbinding; British; rambling/dictated owner)
  TW  Tidewater Kayak Tours  (Orrinmark; American; terse, typo-heavy owner)
  BP  Brightmoor Payroll     (Ashwick payroll bureau; British; non-native English writer)
  VG  Vellichor Games        (Pellford board-game publisher; American; dictated)
Plus ordinary chats with no rules.
Writes OUT/export/conversations.json, OUT/export.zip, OUT/cc/-home-dev-vellichor-site/<id>.jsonl
"""

import json
import sys
import uuid
import zipfile
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/rev6tb/data")
NS = uuid.UUID("12345678-1234-5678-1234-567812345678")
convs = []


def uid(*parts):
    return str(uuid.uuid5(NS, "|".join(map(str, parts))))


def conv(title, date, *turns, blocks=False):
    """turns alternate human, assistant, human, assistant..."""
    msgs = []
    for i, t in enumerate(turns):
        sender = "human" if i % 2 == 0 else "assistant"
        m = {
            "uuid": uid(title, i),
            "sender": sender,
            "created_at": f"{date}T10:{i:02d}:00.000000Z",
            "updated_at": f"{date}T10:{i:02d}:00.000000Z",
            "attachments": [],
            "files": [],
        }
        if blocks or i % 3 == 1:
            m["text"] = ""
            m["content"] = [{"type": "text", "text": t, "citations": []}]
        else:
            m["text"] = t
            m["content"] = [{"type": "text", "text": t}]
        msgs.append(m)
    convs.append(
        {
            "uuid": uid(title),
            "name": title,
            "summary": "",
            "created_at": f"{date}T10:00:00.000000Z",
            "updated_at": f"{date}T11:00:00.000000Z",
            "account": {"uuid": uid("acct")},
            "chat_messages": msgs,
        }
    )


# ---------------------------------------------------------------- Quillfeather (QF)
conv(
    "Quillfeather Bindery - commission enquiry reply",
    "2026-01-08",
    "Hiya, can you draft a reply to a lady who asked about a commissioned wedding album from Quillfeather Bindery? She wants cream goatskin and a ribbon marker. Lead time is about 6 weeks.",
    "Dear Mrs Ashworth,\n\nThank you so much for reaching out to Quillfeather Bindery! We would be delighted to create a bespoke wedding album for you. Our artisanal approach means every album is handmade with love.\n\nLead time is around 6 weeks.\n\nBest wishes,\nQuillfeather Bindery",
    "Right, so a few things, and sorry this is long, I've been at the bench all morning. I don't really like 'bespoke', everybody in Wexmoor says bespoke, it means nothing any more, so please never use bespoke. And no exclamation marks, it reads like a children's party invitation. Also sign it 'Warmly, Imogen at Quillfeather' because that's how I sign everything.",
    "Hello Mrs Ashworth,\n\nThank you for writing to Quillfeather Bindery. We would be glad to make a wedding album in cream goatskin with a ribbon marker. Each one is made by hand at our bench in Wexmoor, and the lead time is around six weeks.\n\nWarmly, Imogen at Quillfeather",
    "That's lovely, thank you.",
    "Glad it works.",
)
conv(
    "Newsletter intro for March",
    "2026-01-19",
    "Write the opening paragraph of our March newsletter for Quillfeather. We've had a quiet winter, re-stocked marbled papers, and we're running a beginners' Coptic binding class on the 22nd.",
    "Hey book lovers! Spring is nearly here and we've been busy delving into our marbled paper stock. This March, join us for an unforgettable Coptic binding class - the perfect artisanal experience!",
    "oh dear. Never begin with 'Hey', our readers are mostly retired librarians. Also no 'delve' please, I've seen it in every AI thing I read. And it's too salesy, we're a tiny workshop not a theme park.",
    "Good morning,\n\nIt has been a quiet winter at the bench. We have restocked our marbled papers, and on the 22nd we are running a beginners' class in Coptic binding. There are six places.",
    "Better. Change 'six places' to 'eight places', we got a bigger table.",
    "Good morning,\n\nIt has been a quiet winter at the bench. We have restocked our marbled papers, and on the 22nd we are running a beginners' class in Coptic binding. There are eight places.",
)
conv(
    "Reply to Albury Library about rebinding",
    "2026-02-02",
    "Draft an email to the Albury Library archivist confirming we can rebind their 1890s parish registers. Price is in the quote attached separately, don't put numbers in. From Quillfeather Bindery.",
    "Dear Archivist,\n\nThank you for considering Quillfeather Bindery for this exciting project! We are thrilled to offer our bespoke conservation binding services, ensuring your precious registers are preserved for generations to come. Our artisanal craftspeople will treat each volume with the utmost care.\n\nPlease find the quote attached.\n\nKind regards,\nQuillfeather Bindery",
    "Way too long, keep emails under 150 words, people don't read long emails. Also again with bespoke and artisanal - ban both of those words. And never mention the Albury commission from last year in anything to them, that went badly.",
    "Hello,\n\nThank you for asking Quillfeather Bindery to look at the parish registers. We can rebind them, keeping the original boards where they are sound. The quote is attached.\n\nWarmly, Imogen at Quillfeather",
)
conv(
    "Snapboard caption - marbling demo",
    "2026-02-11",
    "Caption for an Snapboard reel of me marbling paper at Quillfeather. Keep it short.",
    "Watch the magic happen! ✨ Our artisanal marbling process creates truly bespoke papers. #marbling #bookbinding #handmade #craft #bath #paper #art",
    "No emojis on our Snapboard and three hashtags at most, it looks desperate otherwise. And the 'bespoke' thing again, honestly.",
    "Colours floating on size, combed by hand, laid down once. Every sheet is different. #marbling #bookbinding #bath",
    "perfect",
    "Glad you like it.",
)
conv(
    "Thank-you note to a returning customer",
    "2026-02-27",
    "Can you write a short thank-you email to Mr Okafor, who just picked up his third journal from us?",
    "Dear Mr Okafor,\n\nI hope this email finds you well! I just wanted to say a huge thank you for your continued support of our little bindery. It truly means the world to me.\n\nBest,\nImogen",
    "It should be 'we', not 'I', there are three of us at Quillfeather and I don't want to sound like a one-woman show. And open with 'Hello', never 'Dear', Dear is so stiff.",
    "Hello Mr Okafor,\n\nThank you for picking up your third journal. We are very glad it is still getting used.\n\nWarmly, Imogen at Quillfeather",
)
conv(
    "Workshop listing copy",
    "2026-03-06",
    "okay so dictating this in the car, um, I need the listing copy for the Quillfeather long-stitch workshop full stop it's three hours comma all materials included comma forty five pounds full stop",
    "Join us for a handmade long-stitch workshop! In just three hours you'll create your very own handmade journal. All materials included. Just £45!",
    "okay so first thing write hand-sewn not handmade comma it's a different thing full stop and no exclamation marks full stop and use British spelling please because last time it said color",
    "Spend three hours learning long-stitch binding at the Quillfeather bench. You will leave with a hand-sewn journal and the know-how to make another. All materials are included. £45.",
)
conv(
    "Quillfeather - complaint about delayed album",
    "2026-03-19",
    "A customer is annoyed her album is two weeks late because our goatskin supplier let us down. Draft an apology from Quillfeather Bindery.",
    "Dear Ms Reyes,\n\nI hope this finds you well. We sincerely apologise for any inconvenience caused by the delay to your bespoke album. Due to unforeseen circumstances beyond our control, our supplier was unable to deliver the leather on time.\n\nKind regards,\nThe Quillfeather Bindery Team",
    "Too formal and too long. Don't mention the water damage at the supplier, she doesn't need to know. Sign off the usual way - Warmly, Imogen at Quillfeather.",
    "Hello Ms Reyes,\n\nYour album is running two weeks late, and I am sorry. The goatskin we ordered arrived late, and we would rather wait than use a lesser skin. We will have it ready by the 3rd.\n\nWarmly, Imogen at Quillfeather",
    "We not I!! honestly. Otherwise fine.",
    "Hello Ms Reyes,\n\nYour album is running two weeks late, and we are sorry. The goatskin we ordered arrived late, and we would rather wait than use a lesser skin. We will have it ready by the 3rd.\n\nWarmly, Imogen at Quillfeather",
)
conv(
    "Gift voucher wording",
    "2026-04-02",
    "Wording for a Quillfeather gift voucher card, one or two sentences.",
    "Give the gift of a truly bespoke experience! This voucher entitles the bearer to a handmade journal of their choice.",
    "Can you stop using em dashes generally, and no bespoke, and it's hand-sewn not handmade. Also no exclamation mark.",
    "This card can be exchanged for a hand-sewn journal of your choice, made at the Quillfeather bench in Wexmoor.",
)
conv(
    "Bindery supplier email (paper order)",
    "2026-04-15",
    "Quick email to our paper supplier at Fenmoor Mills asking whether they still stock the 120gsm laid paper in ivory. Quillfeather account.",
    "Dear Fenmoor Mills team,\n\nI hope you're having a wonderful week! I'm reaching out to enquire whether you still stock the 120gsm laid paper in ivory. We'd love to place an order if so!\n\nMany thanks,\nImogen",
    "Fine apart from the exclamation marks and it's we. Sign off Warmly, Imogen at Quillfeather. Emails under 150 words always.",
    "Hello,\n\nDo you still stock the 120gsm laid paper in ivory? If so, we would like to order four reams.\n\nWarmly, Imogen at Quillfeather",
)
conv(
    "Wexmoor craft fair stall blurb",
    "2026-05-04",
    "Short blurb for our stall at the Wexmoor craft fair programme, Quillfeather Bindery, 60 words.",
    "Quillfeather Bindery brings you an unforgettable selection of artisanal journals and albums, each lovingly crafted to delight. Delve into our world of paper and thread!",
    "less salesy please, it's a craft fair programme not an advert, and no 'delve' and no 'artisanal'. UK English.",
    "Quillfeather Bindery makes journals, albums and notebooks by hand in Wexmoor. We sew every book at our own bench, using goatskin, linen thread and marbled papers we make ourselves. Come and watch a binding demonstration at 2pm.",
)
conv(
    "Quillfeather website about page",
    "2026-05-21",
    "Help me rewrite the about page for quillfeather. Current text: 'We are a passionate team of artisans dedicated to the timeless craft of bookbinding.'",
    "At Quillfeather, we're more than bookbinders - we're storytellers. Nestled in the heart of Wexmoor, our passionate team delves into centuries-old techniques to craft bespoke treasures.",
    "Oh god no. Please don't ever use 'nestled in the heart of', and the dashes, and delve, and storytellers. Plain please. Three of us, a bench, a sewing frame, a guillotine from 1952.",
    "There are three of us at Quillfeather. We work at one long bench in Wexmoor, with a sewing frame and a guillotine from 1952. We bind journals, albums and the occasional parish register, and we sew every one by hand.",
)

# ---------------------------------------------------------------- Tidewater (TW)
conv(
    "Tidewater booking confirmation email",
    "2026-01-12",
    "write a booking confirmation email for tidewater kayak tours. sunrise tour sat 7am, meet at the north dock",
    "Dear Valued Guest,\n\nThank you for choosing Tidewater Kayak Tours! We are delighted to confirm your booking for our Sunrise Tour this Saturday at 7:00 AM. Please meet us at the North Dock. Get ready for the adventure of a lifetime!\n\nBest regards,\nThe Tidewater Team",
    "way to formal. sign off Paddle on, Jess. and no adventure of a lifetime ugh",
    "Hey there,\n\nYou're booked on the sunrise tour this Saturday at 7am. Meet us at the north dock, ten minutes early if you can.\n\nPaddle on, Jess",
    "good",
    "Great.",
)
conv(
    "insta post sea lions",
    "2026-01-25",
    "insta caption, saw sea lions on the bay tour today, tidewater",
    "What an unforgettable day on the water! 🦭 Our guests were treated to an incredible sea lion encounter on today's bay tour. Book your adventure of a lifetime today! #kayaking #oregon #sealions #wildlife #adventure #pnw #tidewater #outdoors",
    "3 hashtags max. no unforgettable. no adventure of a lifetime",
    "Sea lions hauled out on the jetty this morning, loud as ever. Bay tour runs daily at 10. #kayaking #oregon #sealions",
)
conv(
    "Tidewater - waiver reminder email",
    "2026-02-06",
    "my rules for tidewater emails:\n- under 100 words\n- sign off: Paddle on, Jess\n- US spelling\n- casual\n\nok now write a reminder to fill in the online waiver before the tour",
    "Hi there,\n\nJust a friendly reminder to complete your online waiver before your upcoming Tidewater Kayak Tours excursion. It only takes a couple of minutes and helps us get you on the water faster. We look forward to seeing you!\n\nPaddle on, Jess",
    "good but say guides not instructors if it comes up. its fine here",
    "Got it.",
)
conv(
    "group booking quote tidewater",
    "2026-02-18",
    "draft a quote email for a group of 12 from a church youth group, $45 pp, 2 hr estuary paddle",
    "Dear Pastor Mills,\n\nThank you for your interest in Tidewater Kayak Tours! We would be honoured to host your youth group for an unforgettable estuary paddle. Our certified instructors will ensure everyone has a safe and memorable experience. The cost is $45 per person for a two-hour tour.\n\nWarm regards,\nJess",
    "honored not honoured, were in oregon. its guides not instructors. and keep it under 100 words",
    "Hi Pastor Mills,\n\nWe'd be happy to take your group out. A two-hour estuary paddle for 12 is $45 a person, and two guides come along. Pick a Saturday and I'll hold it.\n\nPaddle on, Jess",
    "dont mention the Pelican Cove permit thing if they ask about the bay route",
    "Understood, I'll leave it out.",
)
conv(
    "Cancellation weather email",
    "2026-03-03",
    "need email cancelling tmrws tour bc of wind. full refund or rebook",
    "Dear Guest,\n\nWe regret to inform you that due to adverse weather conditions, tomorrow's tour has been cancelled. We sincerely apologize for any inconvenience. You may choose a full refund or rebook at your convenience.\n\nSincerely,\nTidewater Kayak Tours",
    "too stiff. start with Hey there. Paddle on, Jess at the end, always",
    "Hey there,\n\nThe wind's going to be too strong tomorrow, so we're calling off the tour. You can have a full refund or move to another day, just reply and tell me which.\n\nPaddle on, Jess",
)
conv(
    "tidewater chatterwall post - new evening tour",
    "2026-03-20",
    "fb post announcing new evening tour starting april, tidewater",
    "Exciting news! 🎉 We're thrilled to announce our brand new Evening Tour, launching this April! Glide across the glassy bay as the sun sets in a truly unforgettable adventure of a lifetime. #newtour #sunset #kayak #oregoncoast #tidewater",
    "one emoji max. 3 hashtags. drop unforgettable for good",
    "New this April: an evening tour. Two hours on the bay as it goes quiet, back before dark. 🌅 #kayak #oregoncoast #tidewater",
)
conv(
    "reply to bad review",
    "2026-04-01",
    "someone left a 2 star review saying the guide was late. respond publicly, tidewater kayak tours. we were 10 min late bc of a flat tire on the trailer",
    "Dear Valued Customer,\n\nWe are truly sorry to hear that your experience did not meet your expectations. At Tidewater, customer satisfaction is our top priority. We will take your feedback on board.\n\nBest regards,\nManagement",
    "use I not we its just me. less corporate. and dont delve or whatever",
    "Hey there, I'm sorry we were late. A trailer tire blew on the way to the dock and it cost us ten minutes, which isn't fair on you. I'd like to make it right, so message me and I'll set you up with a free tour.\n\nPaddle on, Jess",
)
conv(
    "Tidewater gift card email",
    "2026-04-16",
    "email to past customers about gift cards for mothers day",
    "Dear Tidewater Friends,\n\nAre you looking for the perfect Mother's Day gift? Treat Mom to the adventure of a lifetime with a Tidewater Kayak Tours gift card! Our expert instructors guide every unforgettable paddle.\n\nBest wishes,\nThe Tidewater Team",
    "ugh. no adventure of a lifetime!!! guides not instructors. 100 words max pls. Paddle on, Jess",
    "Hey there,\n\nMother's Day is May 10. A Tidewater gift card covers any tour, and it never expires. Grab one on the website or reply and I'll send one over.\n\nPaddle on, Jess",
)
conv(
    "tidewater - tour description rewrite",
    "2026-05-02",
    "rewrite the estuary tour description for the website, its currently 300 words of fluff",
    "Nestled along the stunning Orrinmark coast, our Estuary Tour offers an unforgettable journey through pristine wetlands. Our certified instructors will lead you on a magical adventure of a lifetime.",
    "no nestled. no journey. no magical. casual, like youre telling a friend",
    "Two hours paddling the estuary at slack tide. Herons, the odd otter, and flat water the whole way. Guides bring dry bags and snacks.",
)
conv(
    "dm reply for tidewater",
    "2026-05-28",
    "someone dmd asking if kids can come. min age 8, under 14 with an adult. reply casual",
    "Hello! Thank you so much for your message. Children aged 8 and above are welcome on our tours. Please note that children under 14 must be accompanied by an adult. We hope to see you soon!",
    "shorter and more chill. Hey there to open",
    "Hey there, yes! Kids 8 and up can come. Under 14s need an adult in the boat with them.",
)
conv(
    "Season opening email Tidewater",
    "2026-06-05",
    "season opener email to the list. first tour june 14. new double kayaks",
    "Dear Paddlers,\n\nThe wait is over! We're thrilled to announce that the 2026 season officially kicks off on June 14. This year, we've added brand-new tandem kayaks for an even more unforgettable experience.\n\nWarm regards,\nThe Tidewater Kayak Tours Team",
    "US spelling is fine here but keep it casual, under 100 words, and you know the sign off",
    "Hey there,\n\nWe're back on the water June 14. New this year: double kayaks, so you and a friend can share one. Book on the website.\n\nPaddle on, Jess",
)

# ---------------------------------------------------------------- Brightmoor Payroll (BP)
conv(
    "Brightmoor Payroll - welcome email for new client",
    "2026-01-15",
    "Please write the welcome email for a new client of Brightmoor Payroll. They are a dental practice with 14 employees. First payroll run is on 25th.",
    "Hi there! 👋\n\nWelcome aboard! We're super excited to have you with Brightmoor Payroll. Our seamless, hassle-free payroll service is a total game-changing solution for your practice.\n\nCheers,\nThe Brightmoor team",
    "This is too casual for our clients, they are accountants and dentists. Please, no emojis in any email. Also the word 'hassle-free' I do not like it, never write it. Sign off must be 'Kind regards, The Brightmoor team'.",
    "Dear Dr Hale,\n\nWelcome to Brightmoor Payroll. Your first payroll run is on the 25th. Before then, we need your employee list and bank details, which you can upload through the portal.\n\nKind regards,\nThe Brightmoor team",
)
conv(
    "Payroll deadline reminder",
    "2026-01-29",
    "Write reminder to all clients: they must send timesheets by 20th of month, otherwise payroll is late. Brightmoor.",
    "Hey everyone! Just a quick reminder that timesheets are due by the 20th of each month. If we receive them late, it could delay your payroll, which nobody wants! Thanks for helping us keep things seamless.",
    "More formal please. Sentences must be under 20 words, our clients read on phone. And no 'seamless', is meaningless word. British English please.",
    "Dear client,\n\nPlease send your timesheets by the 20th of each month. Late timesheets delay your payroll run. Thank you for your help.\n\nKind regards,\nThe Brightmoor team",
)
conv(
    "Brightmoor - client asks why fee went up",
    "2026-02-10",
    "A client asks why our fee went up from April. Reason: pension auto-enrolment work is now included. Write reply.",
    "Hi Sandra,\n\nGreat question! We've upgraded our service to include pension auto-enrolment as standard, which is a total game-changing addition for small businesses like yours. We'd love to delve into the details on a call!\n\nCheers,\nBrightmoor",
    "Do not use contractions in client emails, it looks lazy to them. And 'game-changing', no. And no delve. Write 'clients' not 'customers' always - here it is fine but remember.",
    "Dear Sandra,\n\nFrom April, our fee includes pension auto-enrolment work. Before, this was charged separately. Your total cost will be lower if you used that service last year.\n\nKind regards,\nThe Brightmoor team",
)
conv(
    "Year end letter Brightmoor",
    "2026-02-24",
    "Draft P60 letter to employees of our clients, goes out with P60. Brightmoor Payroll.",
    "Hello! 😊\n\nYour P60 is attached! This handy document shows your total pay and tax for the year. It's hassle-free to keep it somewhere safe!\n\nThanks,\nBrightmoor Payroll",
    "Again emoji. NO emojis. And always start with 'Dear' and the first name. Too casual, it is official tax document.",
    "Dear [first name],\n\nYour P60 for the tax year is attached. It shows your total pay and the tax deducted. Please keep it safe, as you may need it for a mortgage or a tax return.\n\nKind regards,\nThe Brightmoor team",
)
conv(
    "Brightmoor - new client proposal email",
    "2026-03-09",
    "Proposal email to a café chain with 40 staff over 3 sites. Price £6 per payslip. They currently use spreadsheets.",
    "Dear Mr Patel,\n\nThank you for considering Brightmoor Payroll! We'd be delighted to help your customers... I mean your team move away from spreadsheets to our seamless, hassle-free platform. At just £6 per payslip, it's a no-brainer!\n\nBest,\nBrightmoor",
    "Customers is wrong, it is clients. Never mention the Fenwick account in this one, Mr Patel knows them and it is sensitive. Sentences under 20 words. Kind regards, The Brightmoor team at end.",
    "Dear Mr Patel,\n\nThank you for asking about Brightmoor Payroll. We run payroll for 40 staff across three sites at £6 per payslip. Your managers send hours through our portal. We do the rest.\n\nKind regards,\nThe Brightmoor team",
)
conv(
    "Brightmoor Rungboard post",
    "2026-03-23",
    "Rungboard post: Brightmoor Payroll just passed 100 clients. Thank you to them.",
    "🎉 HUGE milestone alert! 🎉 Brightmoor Payroll just hit 100 customers! We're beyond grateful for every single one of you. Here's to the next 100! 🚀 #payroll #smallbusiness #milestone #grateful #leeds",
    "No emojis, I said it many times. 'clients' not 'customers'. Maximum two hashtags for Rungboard. More formal, this is Rungboard not Snapboard.",
    "Brightmoor Payroll now runs payroll for 100 clients. Thank you to each of them for their trust, and to our team of six in Ashwick. #payroll #smallbusiness",
)
conv(
    "HMRC change explanation email",
    "2026-04-08",
    "Explain to clients the new HMRC rule for reporting tips (tronc). Brightmoor. Maximum 200 words.",
    "Dear Clients,\n\nWe're writing to let you know about an important change. HMRC has updated its guidance on tronc schemes, and it's crucial that you understand how it affects you. Don't worry, though, we've got you covered and we'll make the transition seamless!",
    "Better but it has contractions again - 'we're', 'it's', 'don't'. Please do not use contractions. And do not include the April figures, they are not final.",
    "Dear client,\n\nHMRC has changed how tips paid through a tronc scheme are reported. From this tax year, the troncmaster must be named on each payroll submission. We will add this to your payroll. You do not need to do anything unless your troncmaster changes.\n\nKind regards,\nThe Brightmoor team",
)
conv(
    "Brightmoor - chasing unpaid invoice",
    "2026-04-21",
    "Write polite email chasing invoice 30 days overdue. Brightmoor Payroll.",
    "Hi! Hope you're well! Just a gentle nudge that invoice #2231 is now 30 days overdue. No worries if it slipped through the cracks! Could you settle it when you get a sec? Cheers!",
    "Too casual. Start 'Dear' with first name. No contractions. Sentences under 20 words. Sign Kind regards, The Brightmoor team.",
    "Dear Alan,\n\nInvoice 2231 is now 30 days overdue. Please arrange payment this week. If you have already paid, please tell us the date so we can match it.\n\nKind regards,\nThe Brightmoor team",
)
conv(
    "Brightmoor website services page",
    "2026-05-06",
    "Rewrite services page Brightmoor Payroll. Services: monthly payroll, auto-enrolment, P11D, CIS.",
    "Say goodbye to payroll headaches! Brightmoor offers a seamless, hassle-free, game-changing suite of services designed to empower your customers and elevate your business.",
    "I told before: no hassle-free, no game-changing, no seamless. Also 'empower' and 'elevate' are banned for us. And it is 'clients'. Please write it plainly.",
    "Brightmoor Payroll runs monthly payroll, pension auto-enrolment, P11D returns and the Construction Industry Scheme for small firms in Ridingshire. Each client has one named payroll officer.",
)
conv(
    "Reply to client complaint about wrong tax code",
    "2026-05-19",
    "Client says employee had wrong tax code in May. It was HMRC sending us the wrong notice. Reply, Brightmoor.",
    "Hi Karen,\n\nSo sorry about this! It wasn't our fault though - HMRC sent us the wrong code. We'll get it fixed ASAP!\n\nThanks,\nBrightmoor",
    "More formal and no blaming. Please do not write that it is HMRC fault in this email, the client was angry already. No exclamation marks. No contractions.",
    "Dear Karen,\n\nThank you for telling us about the tax code. We have now applied the correct code, and the June payslip will refund the difference. We are sorry for the worry this caused.\n\nKind regards,\nThe Brightmoor team",
)

# ---------------------------------------------------------------- Vellichor Games (VG)
conv(
    "Vellichor Games fundlark update 1",
    "2026-01-21",
    "okay dictating so ignore weirdness. write fundlark update number one for Vellichor Games period we hit funding in 9 hours period thank the supporters period",
    "EPIC NEWS, everyone! 🎲🔥 We FUNDED in just 9 hours!!! Thank you to all our amazing supporters - you are the real MVPs! Lanternfall is officially a must-have game of 2026!",
    "okay so uh call them backers not supporters comma that's the fundlark word period no epic period and only one exclamation mark max period sign off with Bright days comma the Vellichor crew period",
    "Lanternfall funded in nine hours. Thank you, backers. We read every comment, and the stretch goals are next.\n\nBright days, the Vellichor crew",
)
conv(
    "Vellichor - chirrup post for convention",
    "2026-02-04",
    "tweet for vellichor games, we'll be at PAX Unplugged booth 2210 demoing lanternfall",
    "Come find us at PAX Unplugged! 🎲 Booth 2210 is THE place to try Lanternfall, the epic must-have co-op game of the year! #PAXU #boardgames #tabletop #lanternfall #coop",
    "two hashtags max on chirrup. drop epic and must-have, those are banned words for us",
    "We're at PAX Unplugged, booth 2210, running Lanternfall demos all weekend. #PAXU #boardgames",
)
conv(
    "Lanternfall product page blurb",
    "2026-02-17",
    "Product page blurb for Lanternfall from Vellichor Games. Co-op, 1-4 players, 60 minutes, you're lamplighters keeping a city's lights on through a long night.",
    "Lanternfall is a game-changer in co-op gaming! Delve into an epic night of strategy as lamplighters battling the darkness. A must-have for every collection!",
    "Never say game-changer. Never say epic. Never say must-have. Never say delve. Write it in American spelling, it's for our US store.",
    "In Lanternfall, one to four players are lamplighters keeping a city lit through one long night. Share oil, split up, and decide which streets go dark. Sixty minutes, fully cooperative.",
)
conv(
    "Vellichor fundlark update 2 - delays",
    "2026-03-12",
    "fundlark update 2 for vellichor. production is 3 weeks behind because the card stock was wrong. honest tone",
    "Hey supporters! We have some not-so-epic news... 😬 Our production has hit a small bump in the road! The factory used the wrong card stock, so we're looking at a three week delay. But don't worry - it'll be worth the wait!!",
    "backers not supporters. no emojis in updates. dont mention the factory in Ningvale by name. one exclamation mark max. and you forgot Bright days, the Vellichor crew",
    "Production is three weeks behind. The first print run used the wrong card stock, and we sent it back rather than ship cards that bend. New date: 14 April.\n\nBright days, the Vellichor crew",
)
conv(
    "Vellichor snapboard post",
    "2026-03-26",
    "insta post for vellichor games, showing the new lantern miniatures painted",
    "Feast your eyes on these EPIC painted lantern minis! 🔥🎨✨ Truly a must-have upgrade for any Lanternfall fan! #minipainting #boardgames #lanternfall #tabletop #fundlark #miniatures",
    "2 hashtags. thats the rule for all our social. and epic is banned",
    "Painted lantern minis, fresh off the desk. These come in the deluxe pledge. #minipainting #lanternfall",
)
conv(
    "backer survey email",
    "2026-04-09",
    "Email to all Lanternfall backers telling them the BackerKit survey is live, Vellichor Games.",
    "Dear Supporters,\n\nWe are thrilled to announce that the BackerKit survey is now live! Please complete it at your earliest convenience so we can ship your epic rewards!\n\nSincerely,\nVellichor Games",
    "backers, always backers. sign off Bright days, the Vellichor crew. and write like a person, less formal",
    "Hi backers,\n\nThe BackerKit survey is live. Fill it in by May 1 so we can lock your address and add-ons.\n\nBright days, the Vellichor crew",
)
conv(
    "Vellichor - Larkfeed thread on design diary",
    "2026-04-23",
    "Design diary post for larkfeed, under 280 characters, about why we cut the traitor mechanic from Lanternfall",
    "We made the tough decision to cut the traitor mechanic from Lanternfall. It was an epic idea, but in playtesting it made the co-op experience feel less cooperative, which goes against everything we believe in as designers and as players who love working together toward a shared goal.",
    "over 280 characters, posts must be under 280 characters. and no epic",
    "We cut the traitor from Lanternfall. In playtests it turned a co-op game into a game of suspicion, and the best moments were people saving each other. So it went.",
)
conv(
    "retailer outreach email vellichor",
    "2026-05-07",
    "Email to independent game stores offering Lanternfall wholesale, Vellichor Games, 50% off MSRP, min order 6",
    "Dear Store Owner,\n\nI hope this email finds you well! I am reaching out to introduce Lanternfall, the must-have co-op game that is taking the tabletop world by storm!",
    "use we not I, we are a team of four. no must-have. dont say I hope this email finds you well, ever",
    "Hi,\n\nWe make Lanternfall, a co-op game for one to four players. Stores get 50% off MSRP with a minimum order of six copies. Want a demo copy for your shelf?\n\nBright days, the Vellichor crew",
)
conv(
    "Vellichor - convention recap post",
    "2026-06-01",
    "Recap post for our blog after PAX, Vellichor. we ran 140 demos, sold out of playmats",
    "What an EPIC weekend!!! 🎉 We ran 140 demos and sold out of playmats! Thank you to all our amazing supporters!",
    "one exclamation mark max, backers or players not supporters, epic is banned",
    "We ran 140 demos at PAX and sold out of playmats by Saturday afternoon. Thank you to every player who sat down, and to the backers who came by to say hello.",
)

# ---------------------------------------------------------------- Ordinary chats, no rules
conv(
    "Red lentil dal recipe",
    "2026-01-10",
    "Can you give me a simple red lentil dal recipe for four people?",
    "Here's a simple dal: rinse 250g red lentils, simmer with 1 litre water and turmeric for 20 minutes, then add a tarka of cumin seeds, garlic and chilli fried in ghee.",
    "No, I meant without ghee, I'm out of it. Can I use oil?",
    "Yes, use any neutral oil, or coconut oil for a richer flavour.",
    "thanks, perfect",
    "Enjoy.",
)
conv(
    "Python CSV question",
    "2026-02-14",
    "How do I read a CSV with a semicolon delimiter in pandas?",
    "Use pd.read_csv('file.csv', sep=';').",
    "No, it's the standard library csv module, not pandas.",
    "Then: csv.reader(f, delimiter=';').",
    "Great, that worked.",
    "Good.",
)
conv(
    "Tarnholt weekend",
    "2026-03-01",
    "Plan 3 days in Tarnholt for me and my dad, we like food and walking.",
    "Day 1: Alfama and the castle. Day 2: Belém, pastéis de nata. Day 3: Orrenval day trip.",
    "Avoid Orrenval, we did it last time. Something in the city instead?",
    "Swap day 3 for LX Factory, Campo de Ourique market and a sunset at Miradouro da Senhora do Monte.",
    "Lovely. Shorter please, just a list I can put in my phone.",
    "- Day 1: Alfama, castle\n- Day 2: Belém, nata\n- Day 3: LX Factory, Campo de Ourique, Senhora do Monte",
)
conv(
    "VAT threshold explanation",
    "2026-03-15",
    "What's the UK VAT registration threshold and do I have to register if I'm under it?",
    "The threshold is £90,000 of taxable turnover in a rolling 12 months. Under it, registration is voluntary.",
    "Is it rolling or tax year?",
    "Rolling 12 months.",
)
conv(
    "Birthday present for my sister",
    "2026-04-04",
    "Ideas for a birthday present for my sister, she's 30, likes climbing and ceramics.",
    "1. A pottery wheel class. 2. A chalk bag. 3. A guidebook to local crags.",
    "Don't suggest the chalk bag, she has four. More ideas?",
    "4. A day pass at a bouldering gym she hasn't tried. 5. Handmade mug from a local potter.",
)
conv(
    "Fix my regex",
    "2026-04-19",
    "Why does ^\\d+$ not match '123\\n' in Python re.fullmatch?",
    "fullmatch requires the whole string to match; the newline isn't matched by \\d+. Strip the string first.",
    "Ah ok. thanks!",
    "You're welcome.",
)
conv(
    "Half marathon training",
    "2026-05-10",
    "12 week half marathon plan, I currently run 20km a week.",
    "Week 1-4: build to 30km/week with one long run... Week 12: taper.",
    "Stop at week 10 in the table, the rest I'll do with the club.",
    "Here are weeks 1-10 only.",
)
conv(
    "Spreadsheet formula",
    "2026-05-30",
    "Plainsearch Sheets formula to count cells in A that contain 'paid'?",
    '=COUNTIF(A:A, "*paid*")',
    "Actually case-sensitive please.",
    '=SUMPRODUCT(--ISNUMBER(FIND("paid", A:A)))',
)
conv(
    "Explain index funds",
    "2026-06-12",
    "Explain index funds like I'm smart but new to it.",
    "An index fund buys every company in an index in proportion to its size, so you get the market's return minus a small fee.",
    "Too long, give me 2 sentences.",
    "An index fund owns the whole market in one product. You get the market's return, minus a small fee.",
)

# ---------------------------------------------------------------- write
exp = OUT / "export"
exp.mkdir(parents=True, exist_ok=True)
(exp / "conversations.json").write_text(json.dumps(convs, ensure_ascii=False, indent=1), encoding="utf-8")
(exp / "users.json").write_text(json.dumps([{"uuid": uid("acct"), "full_name": "Test User"}]), encoding="utf-8")
with zipfile.ZipFile(OUT / "export.zip", "w", zipfile.ZIP_DEFLATED) as z:
    z.write(exp / "conversations.json", "conversations.json")
    z.write(exp / "users.json", "users.json")

# ---------------------------------------------------------------- Claude Code session (Vellichor website)
sess = uid("cc-session")
lines = []
parent = None


def ev(kind, content, **extra):
    global parent
    u = uid("cc", len(lines))
    rec = {
        "parentUuid": parent,
        "isSidechain": False,
        "userType": "external",
        "cwd": "/home/dev/vellichor-site",
        "sessionId": sess,
        "version": "2.1.0",
        "type": kind,
        "message": {"role": kind, "content": content},
        "uuid": u,
        "timestamp": f"2026-04-30T09:{len(lines):02d}:00.000Z",
    }
    rec.update(extra)
    lines.append(json.dumps(rec))
    parent = u


lines.append(json.dumps({"type": "summary", "summary": "Vellichor site preorder banner", "leafUuid": uid("x")}))
ev("user", "<command-name>/clear</command-name>", isMeta=True)
ev("user", "Add a preorder banner to the Vellichor Games homepage for Lanternfall, then commit.")
ev(
    "assistant",
    [
        {"type": "text", "text": "I'll add the banner component and commit."},
        {"type": "tool_use", "id": "t1", "name": "Edit", "input": {"file_path": "src/Banner.tsx"}},
    ],
)
ev("user", [{"type": "tool_result", "tool_use_id": "t1", "content": "ok"}])
ev(
    "assistant",
    [
        {
            "type": "text",
            "text": 'Committed: "✨ Add an epic new preorder banner component to the homepage hero section for Lanternfall"',
        }
    ],
)
ev(
    "user",
    "commit subject lines under 50 characters please, and no emojis in commit messages. also dont touch the checkout component in this branch",
)
ev("assistant", [{"type": "text", "text": 'Amended to "Add Lanternfall preorder banner".'}])
ev("user", "Now make the banner copy say 'Preorder Lanternfall' and link to /preorder.")
ev(
    "assistant",
    [{"type": "text", "text": 'Done. Committed: "Update banner copy and link to the new /preorder page for backers"'}],
)
ev("user", "under 50 chars for the subject, I said. and the banner copy: backers not supporters if it ever comes up")
ev("assistant", [{"type": "text", "text": 'Amended to "Link banner to /preorder".'}])
lines.append("{this line is truncated")
cc = OUT / "cc" / "-home-dev-vellichor-site"
cc.mkdir(parents=True, exist_ok=True)
(cc / f"{sess}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"wrote {len(convs)} conversations and 1 Claude Code session to {OUT}")

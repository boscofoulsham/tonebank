# Invented claude.ai export generator written by the round-3 reviewer (36 chats, 3 businesses), copied here
# (reformatted by ruff, otherwise unchanged) so tests/test_realistic.py can run against it. All names, businesses
# and messages are invented. Usage: python review3_make.py OUTDIR  (writes OUTDIR/data-2026-06-10.zip)
import json
import os
import sys
import uuid
import zipfile

out = sys.argv[1]
C = []


def conv(name, date, *turns, variant=None):
    C.append((name, date, turns, variant))


HF = "I hope this email finds you well."
# ---------------- roastery (Harbour Roasters) ----------------
conv(
    "Wholesale intro to Bramble Kitchen",
    "2026-01-08",
    "Draft an email to Priya at Bramble Kitchen introducing Harbour Roasters wholesale coffee. We roast in small batches in Pellmouth.",
    f"Dear Priya,\n\n{HF} I wanted to reach out to introduce Harbour Roasters, a small-batch roastery in Pellmouth. We would love to leverage our expertise to elevate your coffee offering and deliver a seamless wholesale experience!\n\nBest regards,\nSam",
    "Too formal, and never open with 'I hope this email finds you well'. Sign off with 'Cheers, Sam'.",
    "Hi Priya,\n\nI'm Sam from Harbour Roasters, a small-batch roastery in Pellmouth. We supply a few cafés round here and I think our house espresso would suit Bramble Kitchen. Happy to drop off a bag to try.\n\nCheers, Sam",
    "Perfect, thanks.",
)
conv(
    "Green bean supplier delay",
    "2026-01-15",
    "Write an email to our green bean importer asking where the Cordavian shipment is. It was due last week.",
    "Dear Sir or Madam,\n\nI am writing to enquire about the status of our Cordavian green coffee shipment, which was scheduled for delivery last week. We would be grateful if you could provide an update at your earliest convenience, as this delay is impacting our roasting schedule and our ability to fulfil customer orders. We greatly value our partnership and look forward to your prompt response.\n\nKind regards,\nSam",
    "Way too long. Keep it under 120 words and less formal.",
    "Hi Marco,\n\nOur Cordavian shipment was due last week and hasn't turned up. Any news on when it'll land? We're running low.\n\nCheers, Sam",
    "Great, that works. Now write a short note to the team saying the Cordavian is delayed.",
    "Hi all,\n\nHeads up: the Cordavian is delayed. Use the Aurelia for the house blend until it lands.\n\nSam",
    "Love it.",
)
conv(
    "Snapboard caption Ethiopian beans",
    "2026-01-22",
    "Write an Snapboard caption for our new Ethiopian Guji beans. Notes of peach and jasmine.",
    "☕✨ NEW IN! Our Ethiopian Guji is here and it's AMAZING! Peach, jasmine and pure joy in every cup! 🍑🌸 #coffee #specialtycoffee #ethiopia #guji #harbourroasters #falmouth #coffeelover #newbeans",
    "No emojis please. And no more than 2 hashtags.",
    "New in: Ethiopian Guji. Peach, jasmine and a clean, tea-like finish. In the shop from Friday. #specialtycoffee #falmouth",
    "That's great.",
)
conv(
    "Reply to Kettle & Crumb about price rise",
    "2026-02-02",
    "Kettle & Crumb café asked why our espresso price went up. Draft a reply explaining green bean costs rose 30%.",
    f"Dear Kettle & Crumb team,\n\n{HF} Thank you for reaching out! We completely understand your concern. Due to unprecedented market conditions, green coffee costs have risen by 30%, and we have had to adjust our pricing to continue delivering the exceptional quality you expect!\n\nWarm regards,\nSam",
    "Again with 'I hope this email finds you well'. Cut it. Also no exclamation marks, ever.",
    "Hi Jo,\n\nFair question. Green coffee has gone up about 30% since last spring, and we've held off as long as we could. The new price covers that and nothing more. Happy to talk it through.\n\nCheers, Sam",
    "Spot on, thank you.",
)
conv(
    "Roastery open day newsletter",
    "2026-02-12",
    "Write our monthly newsletter announcing a roastery open day on 7 March.",
    "Hello coffee lovers!\n\nWe're thrilled to announce that Harbour Roasters is opening its doors on 7 March! Join us as we delve into the art of roasting, explore our seamless bean-to-cup process and celebrate our amazing community. There will be cupping sessions, tours, pastries and much more. Don't miss this unforgettable opportunity to elevate your coffee knowledge and meet the team behind your favourite brew!\n\nSee you there!\nThe Harbour Roasters Team",
    "Please don't use the word 'delve'. Or 'seamless'. It sounds like AI.",
    "Hi all,\n\nWe're opening the roastery on 7 March, 10am to 2pm. Come and watch a roast, try a cupping and meet the team. There'll be pastries.\n\nCheers, Sam",
    "Good. Can you also write a one-line SMS version?",
    "Harbour Roasters open day, Sat 7 March, 10-2. Come and see a roast.",
    "Thanks.",
)
conv(
    "Subscription cancellation reply",
    "2026-02-20",
    "A subscriber called Tom wants to cancel his coffee subscription because he's moving abroad. Write a reply.",
    "Dear Tom,\n\nWe are sorry to see you go! Your subscription has been cancelled effective immediately. We hope you will consider leveraging our international shipping options in the future!\n\nBest wishes,\nThe Harbour Roasters Team",
    "No exclamation marks. Never use 'leverage'. Sign off with 'Cheers, Sam'.",
    "Hi Tom,\n\nAll cancelled, nothing more will go out. Good luck with the move, and if you ever want beans sent abroad just give us a shout.\n\nCheers, Sam",
    "Perfect.",
)
conv(
    "Rungboard post roastery anniversary",
    "2026-03-03",
    "Write a Rungboard post for Harbour Roasters' 5th anniversary.",
    "🎉 Five years of Harbour Roasters! 🎉\n\nWhen we started roasting in a garage in Pellmouth, we never imagined we'd be supplying 40 cafés across Westmarrow. Today, we want to thank every customer, every barista and every partner who has helped us on this incredible journey. Here's to the next five years of great coffee! ☕️\n\n#coffee #smallbusiness #cornwall #anniversary #roastery #specialtycoffee #thankyou",
    "Lose the emojis. Two hashtags max.",
    "Five years ago we started roasting in a garage in Pellmouth. Today we supply 40 cafés across Westmarrow. Thank you to every barista and customer who stuck with us.\n\n#specialtycoffee #cornwall",
    "Great. What's the best time of day to post it?",
    "Weekday mornings, around 8 to 9am, tend to do well on Rungboard.",
    "Thanks.",
)
conv(
    "Chasing unpaid invoice Driftwood Café",
    "2026-03-18",
    "Write a polite email chasing Driftwood Café for invoice 2231, £480, 30 days overdue.",
    f"Dear Driftwood Café,\n\n{HF} I wanted to reach out regarding invoice 2231 for £480, which is now 30 days overdue. We would greatly appreciate it if you could arrange payment at your earliest convenience. Please do not hesitate to contact us should you have any questions.\n\nKind regards,\nSam",
    "Stop starting emails with 'I wanted to reach out'. And drop the hope-you're-well line. Less formal.",
    "Hi Ellie,\n\nQuick one: invoice 2231 (£480) is 30 days overdue. Could you get it paid this week? Shout if there's a problem.\n\nCheers, Sam",
    "Thanks, that's exactly it.",
)
conv(
    "Website product description decaf",
    "2026-04-02",
    "Write a product description for our Swiss Water decaf for the website.",
    "Elevate your evening ritual with our Swiss Water Process decaf! Crafted to deliver a seamless, full-bodied experience without the caffeine, this exceptional coffee lets you indulge any time of day. Notes of milk chocolate, hazelnut and caramel make every cup a delight!",
    "Too salesy. No 'elevate'. No exclamation marks. British spelling please.",
    "Swiss Water decaf from Cordavia. Milk chocolate, hazelnut and a bit of caramel. Decaffeinated without chemicals, so it still tastes like coffee. Good for an evening flat white.",
    "Nice.",
)
conv(
    "Supplier thank-you note",
    "2026-04-15",
    "Thank-you email to our milk supplier Trewithen for helping out during the snow week.",
    "Hi team,\n\nJust a quick note to say thank you for getting milk to us during the snow. It made a real difference.\n\nCheers, Sam",
    "Perfect, no changes.",
)
# ---------------- lettings (Northfield Lettings) ----------------
conv(
    "Tenant rent reminder Flat 3",
    "2026-01-12",
    "Draft a rent reminder to the tenant at Flat 3, 18 Example Road. Rent of £950 was due on the 1st.",
    f"Dear Tenant,\n\n{HF} This is a friendly reminder that your rent of £950, which was due on the 1st of the month, remains outstanding! We kindly request that you settle this amount at your earliest convenience to avoid any further action.\n\nYours faithfully,\nNorthfield Lettings",
    "No exclamation marks. Don't start with 'I hope this email finds you well'. Sign off with 'Kind regards, Sam Okafor'.",
    "Dear Ms Adeyemi,\n\nYour rent of £950 for Flat 3, 18 Example Road was due on the 1st and we haven't received it yet. Could you pay it by Friday, or let me know if there's a problem?\n\nKind regards, Sam Okafor",
    "Thanks, perfect.",
)
conv(
    "Landlord update boiler repair",
    "2026-01-29",
    "Email the landlord of 4 Sample Lane to say the boiler was repaired today, cost £320.",
    "Dear Mr Hartley,\n\nI am pleased to inform you that we have successfully leveraged our trusted network of contractors to deliver a seamless boiler repair at 4 Sample Lane today. The total cost came to £320, which will be deducted from this month's rental income. Should you have any questions or require further information regarding this matter, please do not hesitate to get in touch with our team, who will be more than happy to assist you.\n\nKind regards,\nNorthfield Lettings",
    "Don't use 'leverage' or 'seamless'. Keep it under 120 words. Sign off as 'Kind regards, Sam Okafor'.",
    "Dear Mr Hartley,\n\nThe boiler at 4 Sample Lane was repaired today. The cost was £320, which we'll take from this month's rent. The tenant is happy and the heating's back on.\n\nKind regards, Sam Okafor",
    "Great.",
)
conv(
    "Property listing 22 Example Street",
    "2026-02-09",
    "Write a Lettingsboard listing for 22 Example Street, a 2-bed terrace, £1,100 pcm.",
    "Welcome to your dream home! This stunning two-bedroom terrace on Example Street offers the perfect blend of modern living and period charm! Boasting a spacious lounge, a sleek modern kitchen and a beautiful south-facing garden, this incredible property is an absolute must-see! Don't miss out!",
    "Far too salesy. No exclamation marks. Just describe the house plainly.",
    "Two-bedroom terrace on Example Street. Through lounge, fitted kitchen, south-facing garden. Unfurnished. Available from 1 March. £1,100 pcm.",
    "That's it, thanks. Now do one for 9 Sample Close, 3-bed semi, £1,350 pcm.",
    "Three-bedroom semi on Sample Close. Two reception rooms, kitchen-diner, driveway, rear garden. Unfurnished. Available now. £1,350 pcm.",
    "Good.",
)
conv(
    "Deposit dispute response",
    "2026-02-25",
    "Tenant at 7 Kings Row is disputing a £200 deduction for carpet cleaning. Draft a response.",
    "Dear Mr Lewis,\n\nThank you for your email regarding the deduction from your deposit. We understand your frustration and want to assure you that we take all disputes very seriously. We would like to delve into the details of the check-out report with you. The carpet in the main bedroom showed significant staining that was not present at check-in, as evidenced by the inventory photographs. We therefore believe the £200 deduction is fair and reasonable. However, should you wish to dispute this further, you are entitled to raise the matter with the deposit protection scheme, who will review the evidence impartially.\n\nKind regards,\nNorthfield Lettings",
    "Too long, cut it in half. And never use 'delve'.",
    "Dear Mr Lewis,\n\nThe check-out report shows staining on the main bedroom carpet that isn't in the check-in photos, so we've kept £200 for cleaning. If you disagree, you can raise it with the deposit scheme and they'll decide.\n\nKind regards, Sam Okafor",
    "Spot on.",
)
conv(
    "Viewing confirmation 15 Example Terrace",
    "2026-03-10",
    "Confirm a viewing at 15 Example Terrace for Thursday at 5pm with Mr and Mrs Patel.",
    "Dear Mr and Mrs Patel,\n\nI hope you're well! I'm delighted to confirm your viewing at 15 Example Terrace on Thursday at 5pm. We're sure you'll love it!\n\nWarm regards,\nNorthfield Lettings",
    "No exclamation marks and no hope-you're-well opener. Sign off with Kind regards, Sam Okafor.",
    "Dear Mr and Mrs Patel,\n\nYour viewing at 15 Example Terrace is confirmed for Thursday at 5pm. I'll meet you outside.\n\nKind regards, Sam Okafor",
    "Change it to Friday at 6pm actually, they emailed again.",
    "Dear Mr and Mrs Patel,\n\nYour viewing at 15 Example Terrace is confirmed for Friday at 6pm. I'll meet you outside.\n\nKind regards, Sam Okafor",
    "Thanks.",
)
conv(
    "Landlord newsletter March",
    "2026-03-24",
    "Write a short newsletter for our landlords about the new rental reform rules.",
    "Dear Valued Landlords,\n\nWe hope this message finds you well! As your trusted lettings partner, we're excited to help you navigate the evolving rental landscape. The new reforms represent a significant shift, and we're here to ensure a seamless transition for your portfolio. Our expert team will leverage years of experience to keep you compliant and help elevate your returns!",
    "This sounds like Chattergen. Never use 'leverage', 'seamless' or 'elevate'. Too salesy. No exclamation marks.",
    "Dear landlords,\n\nThe new rental rules start in May. The main changes: no more fixed-term tenancies, and rent rises once a year only. We'll go through what it means for each of your properties in April.\n\nKind regards, Sam Okafor",
    "Better. Can you also list the three key dates?",
    "1 May: rules start. 1 June: existing tenancies convert. 1 November: new possession grounds apply.",
    "Perfect.",
)
conv(
    "Maintenance request reply",
    "2026-04-07",
    "Tenant at Flat 1, 30 Sample Road reports a leaking tap. Reply saying a plumber will come Wednesday.",
    "Dear Ms Chen,\n\nThanks for letting us know. A plumber will be with you on Wednesday morning to fix the tap.\n\nKind regards, Sam Okafor",
    "Great, thanks. Don't worry about adding a time window.",
)
conv(
    "Letting agent fees explainer",
    "2026-04-20",
    "Write a page for our website explaining our fees to landlords: 10% for let only, 14% for fully managed.",
    "At Northfield Lettings, we believe in complete transparency! Our competitive fee structure is designed to deliver exceptional value and a seamless experience for every landlord. Let Only: 10%. Fully Managed: 14%. Contact our friendly team today to find out how we can help you maximise your rental income!",
    "Less salesy, no exclamation marks. Use British spelling. Just the facts.",
    "Our fees\n\nLet only: 10% of the first year's rent. We find and reference the tenant and set up the tenancy.\n\nFully managed: 14% of the monthly rent. We do all of the above plus rent collection, repairs and inspections.\n\nNo other fees.",
    "Thanks.",
)
# ---------------- studio (Pine & Pixel) ----------------
conv(
    "Proposal email Dana yoga website",
    "2026-01-19",
    "Draft a proposal email to Dana at Still Point Yoga for a new website, £3,200, six weeks.",
    f"Hi Dana,\n\n{HF} I wanted to reach out with our proposal for your new website! At Pine & Pixel, we leverage cutting-edge design to deliver seamless digital experiences that elevate your brand. For £3,200, we'll craft a stunning, responsive site in just six weeks!\n\nBest,\nPine & Pixel",
    "Too salesy and too formal at the same time. Never use 'leverage'. Sign off with 'Thanks, Sam'.",
    "Hi Dana,\n\nHere's what we'd do: a five-page site with class booking, built in six weeks, for £3,200. I've attached the full breakdown. Happy to jump on a call if anything's unclear.\n\nThanks, Sam",
    "Good. The client is called Dana Whitfield by the way, she's the owner.",
    "Noted.",
)
conv(
    "Follow-up after no reply",
    "2026-02-05",
    "Write a follow-up to a client who hasn't replied to our quote for two weeks.",
    "Hi there,\n\nI hope this email finds you well! I just wanted to circle back on the proposal we sent over two weeks ago. We'd love to help you elevate your online presence and are excited about the possibility of working together. Please let me know if you have any questions or would like to schedule a call to discuss further. Looking forward to hearing from you!\n\nBest regards,\nPine & Pixel",
    "Shorter. No exclamation marks. Never open with I hope this email finds you well. Sign off: Thanks, Sam",
    "Hi Alex,\n\nJust checking you got the quote. Happy to change anything in it.\n\nThanks, Sam",
    "Love it.",
)
conv(
    "Rungboard post new client launch",
    "2026-02-16",
    "Write a Rungboard post about launching the Still Point Yoga website.",
    "🚀 Launch day! 🚀\n\nWe're SO proud to unveil the brand-new website for Still Point Yoga! 🧘‍♀️ This project was all about creating a seamless, calming digital experience that truly reflects Dana's vision. From custom illustrations to an intuitive booking flow, every pixel was designed with intention. ✨\n\n#webdesign #launch #yoga #smallbusiness #design #ux #wellness #pineandpixel",
    "No emojis. Max 2 hashtags. Too long, keep it under 80 words.",
    "We've just launched the new Still Point Yoga site. Dana wanted it to feel as calm as her classes, so we kept it simple: big photos, a three-click booking flow and nothing that moves unless you ask it to.\n\n#webdesign #smallbusiness",
    "Great.",
)
conv(
    "Case study write-up",
    "2026-03-05",
    "Write a case study for our portfolio about the Kettle & Crumb café website redesign. Bookings went up 40%.",
    "Case Study: Kettle & Crumb\n\nKettle & Crumb approached Pine & Pixel to elevate their digital presence. Leveraging our user-centred design methodology, we delved deep into their customers' needs and crafted a seamless online experience. The results speak for themselves: a 40% increase in bookings!",
    "Avoid 'delve', 'leverage', 'elevate' and 'seamless'. Use British spelling. No exclamation marks.",
    "Case study: Kettle & Crumb\n\nKettle & Crumb wanted more table bookings from their website. We cut the homepage to one screen, put the booking button at the top and made the menu readable on a phone. Bookings went up 40% in three months.",
    "Thanks, that's great.",
)
conv(
    "Invoice reminder Marlow Bikes",
    "2026-03-19",
    "Remind Marlow Bikes their invoice for the website maintenance is due Friday.",
    "Hi Ben,\n\nI wanted to reach out to remind you that your invoice for website maintenance is due this Friday! Let me know if you have any questions!\n\nBest regards,\nPine & Pixel",
    "Don't start with 'I wanted to reach out'. No exclamation marks. Thanks, Sam as the sign-off.",
    "Hi Ben,\n\nA reminder that the maintenance invoice is due Friday.\n\nThanks, Sam",
    "Perfect.",
)
conv(
    "Scope creep email",
    "2026-04-09",
    "A client keeps asking for extra pages outside the quote. Write an email explaining extra pages cost £250 each.",
    "Hi Chris,\n\nThank you so much for all your wonderful ideas for the site! We absolutely love your enthusiasm. However, we wanted to gently remind you that the additional pages you've requested fall outside the original scope of our agreement. We'd be more than happy to add them for an additional fee of £250 per page. Please let us know how you'd like to proceed, and we'll be sure to accommodate your needs!\n\nWarm regards,\nPine & Pixel",
    "Too long and too formal. Keep it under 120 words. No exclamation marks.",
    "Hi Chris,\n\nThe extra pages aren't in the original quote. We can add them at £250 each. Let me know which ones you want and I'll update the plan.\n\nThanks, Sam",
    "Good.",
)
conv(
    "Website copy About page",
    "2026-04-23",
    "Write the About page for Pine & Pixel. Two of us, based in Cobbleford, we build sites for small businesses.",
    "We are Pine & Pixel, a small studio in Cobbleford. We build websites for small businesses: cafés, studios, shops. There are two of us, so you always talk to the person doing the work.",
    "No, it's fine as it is. Thanks.",
)
# ---------------- general / mixed ----------------
conv(
    "Translate menu to French",
    "2026-01-30",
    "Translate this to French: Flat white, oat milk extra.",
    "Flat white, supplément lait d'avoine.",
    "Thanks.",
)
conv(
    "Weekly planning",
    "2026-02-27",
    "Help me plan my week. I have three businesses and too many emails.",
    "Here's a plan: batch email twice a day, Monday for the roastery, Tuesday for lettings...",
    "What about Fridays?",
    "Keep Friday for admin and invoicing.",
    "Ok sounds good.",
)
conv(
    "Bio for conference",
    "2026-03-28",
    "Write a short speaker bio for me for a small-business conference. I run a roastery, a letting agency and a web studio.",
    "Sam Okafor is a visionary serial entrepreneur who leverages a unique blend of creativity and business acumen to build thriving ventures across hospitality, property and digital design!",
    "Way too much. Never use 'leverage'. No exclamation marks. Write it in the first person.",
    "I run three small businesses in the South West: a coffee roastery, a letting agency and a two-person web studio. I'll talk about doing all three without losing my mind.",
    "Great, thanks.",
)
conv(
    "Spreadsheet formula help",
    "2026-04-12",
    "How do I sum column B only where column A says 'paid' in Plainsearch Sheets?",
    'Use =SUMIF(A:A, "paid", B:B).',
    "Thanks, worked.",
)
conv(
    "Email to accountant",
    "2026-05-02",
    "Email my accountant asking if I can claim the roastery van as a business expense.",
    f"Dear Ms Greene,\n\n{HF} I am writing to enquire whether the van used for Harbour Roasters deliveries would qualify as an allowable business expense for the current tax year. I would be grateful for your guidance on this matter.\n\nYours sincerely,\nSam Okafor",
    "Less formal, she's a friend. And seriously, stop with 'I hope this email finds you well'.",
    "Hi Nadia,\n\nQuick one: can I claim the roastery van as a business expense? It's used for deliveries about four days a week.\n\nCheers, Sam",
    "Thanks.",
)
conv("Empty chat", "2026-05-05")
conv(
    "Attachment check",
    "2026-05-06",
    "Here's my price list, does it look clear?",
    "It's clear. You might group the decafs together.",
    "Good idea, thanks.",
    variant="attach",
)
conv(
    "Tenant welcome pack",
    "2026-05-11",
    "Write a welcome email for new tenants at 22 Example Street explaining bins, meter readings and who to call for repairs.",
    "Hello and welcome to your new home!\n\nWe're thrilled to have you! Please find below everything you need to know to get settled in. Bins are collected on Tuesdays; please make sure the recycling is sorted by color. Take your meter readings on the day you move in. For any repairs, contact our maintenance team on 01632 960 199. We hope you love your new home!\n\nWarmest wishes,\nNorthfield Lettings",
    "Use British spelling, it's 'colour'. No exclamation marks. Sign off with 'Kind regards, Sam Okafor'.",
    "Dear Ms Novak,\n\nWelcome to 22 Example Street. Bins go out on Tuesday night; recycling is sorted by colour. Please take meter readings on the day you move in and send them to me. For repairs, call 01632 960 199.\n\nKind regards, Sam Okafor",
    "Great.",
)
conv(
    "Café partnership pitch",
    "2026-05-19",
    "Write a pitch email to Salt & Smoke café offering them a guest coffee each month.",
    "Hi there!\n\nI hope this email finds you well! I wanted to reach out about an exciting opportunity! At Harbour Roasters, we'd love to leverage our partnership to bring a seamless rotating guest coffee experience to Salt & Smoke!\n\nBest,\nSam",
    "Ugh. Every rule I've given you: no exclamation marks, no 'I hope this email finds you well', no 'I wanted to reach out', never 'leverage' or 'seamless'. Sign off 'Cheers, Sam'.",
    "Hi Kit,\n\nWould you be up for a guest coffee each month? We'd send a different single origin every four weeks, with tasting notes for your staff. No minimum order.\n\nCheers, Sam",
    "Yes. That's the one.",
)
conv(
    "Studio newsletter",
    "2026-05-26",
    "Write a quarterly newsletter for Pine & Pixel clients: we've moved office and we're now offering hosting.",
    "Hello friends!\n\nWe've got some exciting news to share! Pine & Pixel has officially moved into a beautiful new studio space in Stokes Rowan, and we're thrilled to announce we now offer fully-managed hosting, so you can enjoy a seamless, worry-free website experience. We'd love to help you optimize your site's performance and elevate your online presence!\n\nBest wishes,\nThe Pine & Pixel Team",
    "Keep it to three sentences. British spelling (optimise). No exclamation marks. Sign off 'Thanks, Sam'.",
    "We've moved to a new studio in Stokes Rowan. We now host sites too, so updates, backups and security are one less thing for you to think about. Reply if you'd like us to optimise yours.\n\nThanks, Sam",
    "Good.",
)
conv(
    "Code: fix contact form",
    "2026-06-02",
    "My contact form on the Pine & Pixel site isn't sending. Here's the PHP: <?php mail($to,$s,$b); ?>",
    "The mail() function relies on the server's sendmail. Use an SMTP library instead.",
    "Don't use PHPMailer, we're on Node now. Give me a Node version.",
    "Use nodemailer with your SMTP credentials...",
    "Thanks.",
)


def msg(i, j, sender, text, date, mode):
    m = {
        "uuid": f"m-{i:02d}-{j:02d}",
        "sender": sender,
        "created_at": f"{date}T10:{j:02d}:00.000000Z",
        "updated_at": f"{date}T10:{j:02d}:00.000000Z",
        "attachments": [],
        "files": [],
    }
    if mode == "text":
        m["text"] = text
    elif mode == "content":
        m["content"] = [{"type": "text", "text": text}]
    else:
        m["text"] = text
        m["content"] = [{"type": "text", "text": text}]
    return m


convs = []
for i, (name, date, turns, variant) in enumerate(C):
    mode = ["both", "content", "text"][i % 3]
    msgs = []
    for j, t in enumerate(turns):
        sender = "human" if j % 2 == 0 else "assistant"
        msgs.append(msg(i, j, sender, t, date, mode))
    if variant == "attach":
        msgs[0]["attachments"] = [
            {
                "file_name": "prices.txt",
                "file_type": "text/plain",
                "file_size": 120,
                "extracted_content": "Espresso 2.80\nFlat white 3.40\nDon't forget: never use the word synergy",
            }
        ]
    convs.append(
        {
            "uuid": str(uuid.UUID(int=i + 1000)),
            "name": name,
            "summary": "",
            "created_at": f"{date}T10:00:00.000000Z",
            "updated_at": f"{date}T11:00:00.000000Z",
            "account": {"uuid": "acc-1"},
            "chat_messages": msgs,
        }
    )
os.makedirs(out, exist_ok=True)
with zipfile.ZipFile(os.path.join(out, "data-2026-06-10.zip"), "w") as z:
    z.writestr("conversations.json", json.dumps(convs, ensure_ascii=False, indent=2))
    z.writestr("users.json", json.dumps([{"uuid": "acc-1", "full_name": "Sam Okafor"}]))
    z.writestr("projects.json", "[]")
print(len(convs), "conversations")

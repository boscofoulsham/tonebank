"""Round-7 reviewer generator. Invented data only.

Businesses:
  Kettle            - UK catering company (name is a common word), rambling + typo-heavy British owner
  Orrin Labs        - US SaaS; product "Pocketroster" (several chats name only the product); terse American
  Cobaltline Freight- US logistics; owner dictates with spoken punctuation; formal
  Ottersby Yarn Co  - UK yarn shop; non-native English owner
Writes export/conversations.json, export.zip and home/.claude/projects/.../session.jsonl
"""

import json
import os
import sys
import zipfile

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
convs = []
n = 0


def conv(title, date, *turns):
    global n
    n += 1
    msgs = []
    for i, t in enumerate(turns):
        sender = "human" if i % 2 == 0 else "assistant"
        msgs.append(
            {
                "uuid": f"m-{n:03d}-{i:02d}",
                "sender": sender,
                "created_at": f"{date}T10:{i:02d}:00.000000Z",
                "updated_at": f"{date}T10:{i:02d}:00.000000Z",
                "attachments": [],
                "files": [],
                "text": t,
                "content": [{"type": "text", "text": t}],
            }
        )
    convs.append(
        {
            "uuid": f"c0000000-0000-4000-8000-{n:012d}",
            "name": title,
            "summary": "",
            "created_at": f"{date}T10:00:00.000000Z",
            "updated_at": f"{date}T10:00:00.000000Z",
            "account": {"uuid": "a0000000-0000-4000-8000-000000000001"},
            "chat_messages": msgs,
        }
    )


# ---------------------------------------------------------------- KETTLE (UK catering)
conv(
    "Wedding quote for the Pemberton-Hales",
    "2026-01-12",
    "Can you write a quote email for a wedding we're catering in June? 80 guests, canapés on arrival and a hog roast after. It's from Kettle, our catering company.",
    "Dear Mr and Mrs Pemberton-Hale,\n\nI hope this email finds you well. I am delighted to share our bespoke proposal for your wedding celebration in June. For 80 guests we propose a selection of canapés on arrival followed by a traditional hog roast. The cake stand hire is £45.\n\nPlease do not hesitate to contact me should you have any questions.\n\nKind regards,\nKettle",
    "Right so this is all a bit stiff, honestly, we're not a law firm, can you make it way more casual. Oh and we always say Hiya at the top, not Dear, that's just how we do things at Kettle. And please never say delighted, everyone says delighted, it means nothing anymore. Don't mention the price of the cake stand yet, I'm still waiting on the supplier.",
    "Hiya both,\n\nThanks so much for getting in touch about your June wedding. For 80 guests we'd do a round of canapés as everyone arrives, then a proper hog roast once the speeches are done. We'll firm up the extras nearer the time.\n\nShout if anything's unclear.\n\nCheers,\nKettle",
    "better. sign off with 'Cheers, the Kettle crew' though, always.",
    "Hiya both,\n\nThanks so much for getting in touch about your June wedding. For 80 guests we'd do a round of canapés as everyone arrives, then a proper hog roast once the speeches are done.\n\nCheers, the Kettle crew",
)
conv(
    "Corporate lunch follow-up, Brightwater offices",
    "2026-01-20",
    "Write a follow-up email to the office manager at Brightwater after we did their team lunch for Kettle yesterday. Ask if they want a monthly booking.",
    "Hi Priya,\n\nI wanted to follow up on yesterday's lunch — I hope your team enjoyed it. I'd love to offer you a bespoke monthly package tailored to your team's tastes — we could rotate menus each month and I would personally oversee every delivery.\n\nI look forward to hearing from you and hope we can build a lasting relationship together going forward.\n\nBest wishes,\nKettle",
    "Few things before you redo it:\n1. keep it under 100 words, it's an email not an essay\n2. we, not I. it's a team\n3. no em dashes, I can't stand them\n4. 'bespoke' is banned",
    "Hiya Priya,\n\nThanks for having us yesterday. Hope the team enjoyed it. We'd love to do it every month, with a new menu each time. Want us to pencil in a date?\n\nCheers, the Kettle crew",
    "perfect thanks",
    "Glad it works.",
)
conv(
    "Christmas party menu email",
    "2026-02-02",
    "draft an email to send our christmas party menu to past clients, kettle catering, mention mulled wine and the three menu options",
    "Dear valued client,\n\nI hope this email finds you well. As the festive season approaches, we invite you on a culinary journey through our three Christmas menus, each paired with our signature mulled wine.\n\nWe look forward to welcoming you.\n\nYours sincerely,\nThe Kettle Team",
    "ugh no, way too formal agian. and pls stop saying 'culinary journey' its cringe. also get rid of 'I hope this email finds you well', nobody talks like that. hiya at the top like always",
    "Hiya,\n\nChristmas is nearly here! We've got three party menus this year, and mulled wine with all of them. Have a look and let us know which takes your fancy.\n\nCheers, the Kettle crew",
)
conv(
    "Funeral wake catering reply",
    "2026-02-14",
    "A family has asked us to cater a wake next Thursday for about 40 people. Please draft a gentle reply from Kettle.",
    "Hiya,\n\nWe're so sorry for your loss. We can do sandwiches, nibbles and tea and coffee for 40 on Thursday. Let us know what would help.\n\nCheers, the Kettle crew",
    "Hmm, not Hiya for this one, it's a funeral, use 'Dear Mrs Okafor'. Say canapés not nibbles. You don't need to keep it under 100 words this time, it's a sensitive one, take the space you need. Change Thursday to Friday, they've moved it.",
    "Dear Mrs Okafor,\n\nWe were so sorry to hear of your loss. We would be glad to look after the food on Friday so you have one less thing to think about. For around 40 guests we'd suggest sandwiches, canapés, cakes and tea and coffee served throughout.\n\nWith our sympathies, the Kettle crew",
)
conv(
    "Snapboard post for new brunch menu",
    "2026-03-01",
    "Write an Snapboard post for Kettle's new weekend brunch menu: shakshuka, sourdough with whipped feta, and a blood orange spritz.",
    "Brunch just got a whole lot better!!! Our new weekend menu is HERE! Shakshuka bursting with flavor! Sourdough with whipped feta! Blood orange spritz! Come hungry! #brunch #kettle #foodie #weekend #yum",
    "one exclamation mark at most, in anything we write. and British spelling please, flavour not flavor",
    "Weekend brunch is back with a new menu. Shakshuka full of flavour, sourdough with whipped feta, and a blood orange spritz to wash it down. See you Saturday! #brunch #kettle #foodie #weekend #yum",
)
conv(
    "Reply to a complaint about cold soup",
    "2026-03-09",
    "A client says the soup at their event was lukewarm. Write an apology from Kettle offering 20% off their next booking.",
    "Dear Mr Lowther,\n\nThank you for taking the time to share your feedback. I am truly sorry to hear that the soup served at your event did not meet your expectations. I take matters of food quality extremely seriously and I have personally spoken with Gareth, who was responsible for service on the day, to understand what went wrong. As a gesture of goodwill I would like to offer you 20% off your next booking with us. I sincerely hope you will give us another opportunity to show you what we can do, and I look forward to hearing from you.\n\nKind regards,\nKettle",
    "too long. under 100 words. and it's 'we' not 'I'. Don't mention Gareth by name, he's mortified.",
    "Hiya Mr Lowther,\n\nSorry the soup wasn't hot enough. That's not how we like to do things. We've looked at what happened and we've fixed the hot-holding on our van. We'd like to take 20% off your next booking.\n\nCheers, the Kettle crew",
)
conv(
    "Kettle newsletter - March",
    "2026-03-25",
    "Write our March newsletter for Kettle. House rules:\n- British spelling\n- no em dashes\n- sign off Cheers, the Kettle crew\n- max one exclamation mark\n\nNews: spring menu, new van, we're hiring a weekend chef.",
    "Hiya,\n\nSpring is here and so is our new menu, with wild garlic, Marlow Royals and rhubarb in just about everything. We've also got a new van, which means hotter food and fewer wobbly trifles. And we're hiring a weekend chef, so if you know someone good, send them our way!\n\nCheers, the Kettle crew",
    "Lovely, thank you.",
    "You're welcome.",
)
conv(
    "Supplier email to the veg farm",
    "2026-04-04",
    "Write an email to Margaret at Ladywell Farm asking if she can up our weekly veg box to 3 crates from May, for Kettle.",
    "Dear Margaret,\n\nI am delighted to write to you regarding our weekly vegetable order. We would be most grateful if you could consider increasing our standing order to three crates per week, commencing in May.\n\nYours sincerely,\nKettle",
    "Less formal please, it's Margaret, we've known her for years. And don't say delighted.",
    "Hiya Margaret,\n\nHope the farm's not too muddy. Could we go up to 3 crates a week from May? The new menu's very veg-heavy.\n\nCheers, the Kettle crew",
)
conv(
    "Thank-you email after the Hartley christening",
    "2026-04-18",
    "Thank-you email to the Hartleys after the christening we catered on Sunday, from Kettle. Ask for a map review.",
    "Hi Hartley family,\n\nThank you for choosing Kettle to cater your bespoke christening celebration. It was an absolute pleasure to be part of your special day.\n\nWould you consider leaving us a map review?\n\nCheers, the Kettle crew",
    "nope, sounds like a robot. Hiya not Hi. and lose bespoke",
    "Hiya Hartleys,\n\nThanks for having us on Sunday, we loved it. If you've got two minutes, a map review would mean a lot to a small team like ours.\n\nCheers, the Kettle crew",
)
conv(
    "Kettle website about us page",
    "2026-05-02",
    "Write the About Us page for the Kettle website. Founded 2019 in Cobbleford, started as a soup stall, now does weddings and corporate.",
    "About Kettle\n\nI founded Kettle in 2019 with a single soup stall at the harbourside market. Since then I have grown the business into a full-service caterer, and I specialize in weddings and corporate events. My goal is to color every event with flavor.",
    "Use we throughout, never I. There's six of us. British spelling too, specialise, colour, flavour.",
    "About Kettle\n\nWe started Kettle in 2019 with one soup stall at the harbourside market. These days we cater weddings, office lunches and everything in between, and we specialise in food that adds colour and flavour to the day.",
)
conv(
    "Price increase email to regulars",
    "2026-05-20",
    "Write an email to our regular corporate clients telling them Kettle's prices are going up 6% from July because of food costs.",
    "Dear valued client,\n\nI hope this email finds you well. We are writing to inform you that, owing to significant increases in the cost of ingredients, energy and transport over the past twelve months, we have taken the difficult decision to increase our prices by 6% with effect from 1 July. We have absorbed these increases for as long as we reasonably could, and we have worked hard to keep the change as small as possible. We remain fully committed to providing the same quality and service you have come to expect from us, and we are grateful for your continued custom.\n\nKind regards,\nKettle",
    "Shorter. Under 100 words. And never use 'I hope this email finds you well', I've told you before.",
    "Hiya,\n\nA quick heads-up: our prices are going up 6% from 1 July. Food and fuel have both gone up a lot this year and we've held off as long as we could. Same food, same team. Thanks for sticking with us.\n\nCheers, the Kettle crew",
)
conv(
    "Food cost percentage question",
    "2026-06-03",
    "What's a sensible food cost percentage for a small catering company like Kettle?",
    "Most caterers aim for food costs of roughly 25-35% of the menu price, depending on the style of service and how much labour goes into each dish.",
    "thanks, perfect",
    "Glad that helps.",
)

# ---------------------------------------------------------------- ORRIN LABS / POCKETROSTER (US SaaS)
conv(
    "Pocketroster onboarding email #1",
    "2026-01-15",
    "Write the first onboarding email for new Pocketroster trial users. Goal: get them to build their first schedule.",
    "Hey there! 👋\n\nWelcome to Pocketroster — the scheduling tool your managers will actually love. 🎉 We're thrilled to have you on board. In this email we'll walk you through building your very first schedule, step by step, so that by the end of the day your whole team knows exactly where they need to be and when. First, head to the Schedules tab. Next, click New Schedule and pick a week. Then drag your employees onto shifts. Finally, hit Publish and everyone gets a notification on their phone. It really is that simple, and we think you're going to love it. If you have any questions at all, just reply to this email and a real human will get back to you. We can't wait to see what you build.\n\nCheers,\nThe Pocketroster Team",
    "no emojis. no em dashes. 150 words max.",
    "Hi there,\n\nWelcome to Pocketroster. Let's get your first schedule built.\n\n1. Open the Schedules tab.\n2. Click New Schedule and pick a week.\n3. Drag your teammates onto shifts and hit Publish.\n\nQuestions? Just reply.\n\nBest, the Orrin team",
)
conv(
    "Orrin Labs investor update",
    "2026-02-01",
    "Draft the January investor update for Orrin Labs. MRR up 12% to $84k, churn 2.1%, hired a second engineer.",
    "Hi all,\n\nI hope this email finds you well. January was an exciting month as we continued to leverage the synergy between our product and sales teams to drive meaningful growth. MRR grew 12% to $84k, churn held at 2.1%, and we welcomed our second engineer.\n\nBest, the Orrin team",
    "cut 'leverage' and 'synergy'. Be more direct.",
    "Hi all,\n\nJanuary: MRR up 12% to $84k. Churn 2.1%. Second engineer started on the 8th.\n\nBest, the Orrin team",
)
conv(
    "Pocketroster release notes 2.4",
    "2026-02-18",
    "Release notes for Pocketroster 2.4: shift swaps, overtime alerts, CSV export, dark mode, faster sync.",
    "Pocketroster 2.4 is here!\n\n- Employees can now swap shifts with one tap\n- Overtime alerts warn managers before employees go over\n- CSV export for payroll\n- Dark mode\n- Faster sync across devices",
    "teammates not employees. 3 bullets max, fold the rest into a sentence",
    "Pocketroster 2.4\n\n- Teammates can swap shifts with one tap\n- Overtime alerts warn managers before anyone goes over\n- CSV export for payroll\n\nAlso new: dark mode and faster sync.",
)
conv(
    "Churn win-back email",
    "2026-03-03",
    "Win-back email for customers who cancelled Pocketroster in the last 90 days. Orrin Labs is offering 2 months free.",
    "Hey!\n\nWe miss you. Pocketroster has changed a lot since you left, and our new auto-scheduler is a total game-changer for busy managers. Come back today and get 2 months free.\n\nThanks,\nPocketroster",
    "Hi there, not Hey. never use game-changer. Sign off: Best, the Orrin team",
    "Hi there,\n\nPocketroster has changed a lot since you left, including a new auto-scheduler that builds a week of shifts in seconds. Come back and get 2 months free.\n\nBest, the Orrin team",
)
conv(
    "Rungboard post: Orrin Labs hiring",
    "2026-03-19",
    "Rungboard post: Orrin Labs is hiring a senior frontend engineer, remote US, React/TypeScript. Mention our Haldermere office opening next year.",
    "🚀 We're hiring! 🚀\n\nOrrin Labs is looking for a Senior Frontend Engineer to help unlock the next chapter of shift scheduling. Remote (US), React + TypeScript. Bonus: our Haldermere office opens next year! 🏔️",
    "no emojis. ever. 'unlock' is banned too. Don't mention the Haldermere office, not announced yet.",
    "Orrin Labs is hiring a Senior Frontend Engineer.\n\nRemote (US). React and TypeScript. You'll own the scheduling UI that thousands of shift managers use every day.\n\nLink in comments.",
)
conv(
    "Pocketroster pricing page copy",
    "2026-04-02",
    "Pricing page copy for Pocketroster: Starter $4/user, Pro $7/user, Enterprise custom.",
    "Pricing designed to be optimised for teams of every size. Starter is ideal for small cafés, Pro is favoured by multi-site operators, and Enterprise is customised for large organisations. Schedules are built by managers in minutes.",
    "American spelling, we're in Ballanore. optimize not optimise. And use active voice.",
    "Pricing that fits teams of every size. Starter suits small cafes, multi-site operators favor Pro, and we customize Enterprise for large organizations. Managers build schedules in minutes.",
)
conv(
    "Support macro: shift swap bug",
    "2026-04-21",
    "Support reply for Pocketroster users hit by the shift-swap notification bug. It's fixed in 2.4.1.",
    "Hi there,\n\nI hope this email finds you well. Thank you so much for reaching out to us about the issue you have been experiencing with shift swap notifications. We completely understand how frustrating it can be when your teammates do not receive notifications about swaps, especially during busy periods when every shift counts. Our engineering team has investigated this thoroughly and identified the root cause, which was related to how notifications were queued on certain Pocketos devices. We are pleased to let you know that this has now been fully resolved in version 2.4.1, which is available in the app stores today. To get the fix, simply update the app on each device. If the problem continues after updating, please do not hesitate to reply to this email and we will look into it further.\n\nBest, the Orrin team",
    "too long. 150 words max. and 'I hope this email finds you well', never.",
    "Hi there,\n\nSorry about the missing shift-swap notifications. We found the bug and fixed it in 2.4.1, out today. Update the app on each device and swaps will notify again. If not, reply here.\n\nBest, the Orrin team",
)
conv(
    "Orrin Labs partner outreach",
    "2026-05-06",
    "Outreach email from Orrin Labs to a payroll software company proposing an integration.",
    "Hey team,\n\nI think there's real synergy between our products. Your customers run payroll, ours schedule employees. An integration would let them send hours straight to payroll.\n\nCheers,\nOrrin Labs",
    "drop 'synergy'. Hi there at the top. employees -> teammates",
    "Hi there,\n\nYour customers run payroll; ours schedule their teammates. An integration would send approved hours straight into payroll with no CSVs. Worth a 20-minute call?\n\nBest, the Orrin team",
)
conv(
    "Pocketroster webinar invite",
    "2026-05-27",
    "Invite email for a Pocketroster webinar on the 12th about the new auto-scheduler.",
    "Hi there,\n\nJoin us on the 12th to learn how to leverage our auto-scheduler:\n\n- Build a week of shifts in seconds\n- Respect availability automatically\n- Cut overtime\n- Publish to every phone\n- Ask us anything live\n\nBest, the Orrin team",
    "Change the date to the 14th and never use 'leverage'. 3 bullets max again.",
    "Hi there,\n\nJoin us on the 14th to see the auto-scheduler in action:\n\n- Build a week of shifts in seconds\n- Respect availability automatically\n- Cut overtime\n\nBest, the Orrin team",
)
conv(
    "Orrin board memo",
    "2026-06-10",
    "One-page memo for the Orrin Labs board on whether to build a time clock feature.",
    "Memo: Time clock feature\n\nA time clock has been requested by many customers. It is believed by the sales team that deals are being lost without it. The feature could be built in one quarter and would be prioritised over the reporting revamp.",
    "Active voice. American spelling.",
    "Memo: Time clock feature\n\nMany customers ask for a time clock. Sales believes we lose deals without it. We can build it in one quarter, and we would prioritize it over the reporting revamp.",
)
conv(
    "Pocketroster App Store description",
    "2026-06-22",
    "App Store description for Pocketroster.",
    "Pocketroster — shift scheduling made simple ✨\n\nBuild schedules in minutes, swap shifts in a tap, and keep every teammate in the loop 📲",
    "No em dashes. no emojis.",
    "Pocketroster: shift scheduling made simple.\n\nBuild schedules in minutes, swap shifts in a tap, and keep every teammate in the loop.",
)
conv(
    "SMB SaaS churn benchmark",
    "2026-07-01",
    "What's a normal monthly churn rate for SMB SaaS like Pocketroster?",
    "For SMB-focused SaaS, monthly logo churn of 3-5% is common; under 2% is strong.",
    "Great, thanks.",
    "You're welcome.",
)

# ---------------------------------------------------------------- COBALTLINE FREIGHT (US logistics, dictated)
conv(
    "Delay notice to Hargrove Retail",
    "2026-01-22",
    "Draft an email to Hargrove Retail from Cobaltline Freight telling them their shipment from Lorvado is delayed two days because of a border backlog.",
    "Hey Hargrove team!\n\nQuick heads up — your load out of Lorvado is running a couple days behind because of the border backlog. We'll get it to you ASAP, no worries!\n\nThanks,\nCobaltline",
    "no comma this is too casual period we are a freight company not a surf shop period make it more formal period and never write ASAP period",
    "Dear Hargrove Retail team,\n\nWe regret to inform you that your shipment from Lorvado will arrive two days later than scheduled due to a backlog at the border crossing. We will provide an updated delivery time as soon as it is confirmed.\n\nRegards,\nCobaltline Freight",
)
conv(
    "Rate confirmation email",
    "2026-02-05",
    "Write a rate confirmation email from Cobaltline Freight for a Tolbury to Brakenridge dry van lane at $1,850.",
    "Dear Customer,\n\nThis email confirms the agreed rate of $1,850 for the Tolbury to Brakenridge dry van lane.\n\nThanks,\nCobaltline",
    "sign off with quote regards comma Cobaltline Freight Operations end quote period",
    "Dear Customer,\n\nThis email confirms the agreed rate of $1,850 for the Tolbury to Brakenridge dry van lane.\n\nRegards,\nCobaltline Freight Operations",
)
conv(
    "Cobaltline customs hold update",
    "2026-02-24",
    "Email a client that their Cobaltline Freight container is on customs hold at Sorrelport pending paperwork.",
    "Hi Ms. Delgado,\n\nYour container's on a customs hold at Sorrelport. We're waiting on the commercial invoice and we'll let you know when it's released.\n\nRegards,\nCobaltline Freight Operations",
    "please do not use contractions period it reads as sloppy to our clients period also start with Dear not Hi period",
    "Dear Ms. Delgado,\n\nYour container is on a customs hold at Sorrelport. We are waiting on the commercial invoice and will notify you when it is released.\n\nRegards,\nCobaltline Freight Operations",
)
conv(
    "Detention charges explanation",
    "2026-03-12",
    "Explain to a shipper why Cobaltline Freight billed them $300 detention: the driver waited 5 hours at their dock.",
    "Dear Mr. Abernathy,\n\nThank you for your inquiry regarding the detention charge on invoice 44817! Our drivers are allowed two hours of free time at each facility, after which detention is billed at $75 per hour. On March 3, our driver arrived at your Jackson dock at 7:00 a.m. for a 7:00 a.m. appointment and was not loaded until 12:00 p.m., a total wait of five hours. This resulted in three billable hours, or $225, plus a $75 administrative fee, for a total of $300. We understand that delays at the dock are sometimes outside your control, and we value our partnership with your team greatly. We are happy to review the gate logs with you if you believe the times are incorrect. We would also be glad to discuss appointment scheduling options that could help avoid detention in the future, such as drop trailers or earlier check-in windows. Please let us know a convenient time to speak.\n\nRegards,\nCobaltline Freight Operations",
    "keep it under two hundred words period no exclamation marks period",
    "Dear Mr. Abernathy,\n\nThank you for your inquiry regarding the detention charge on invoice 44817. Our drivers receive two hours of free time at each facility, after which detention is billed at $75 per hour. On March 3, our driver waited five hours at your Jackson dock, resulting in three billable hours plus a $75 administrative fee. We are glad to review the gate logs with you if you believe the times are incorrect.\n\nRegards,\nCobaltline Freight Operations",
)
conv(
    "Cobaltline new lane announcement",
    "2026-04-08",
    "Announcement email: Cobaltline Freight now runs a daily Tolbury to Ketterby lane.",
    "Dear valued shipper,\n\nWe are pleased to announce a new daily lane from Tolbury to Ketterby. Loads picked up by 2 p.m. will be delivered the next business day, and our team will prioritise time-critical loads.\n\nRegards,\nCobaltline Freight Operations",
    "call them shipments not loads period and American spelling please period we are based in Tolbury period",
    "Dear valued shipper,\n\nWe are pleased to announce a new daily lane from Tolbury to Ketterby. Shipments picked up by 2 p.m. will be delivered the next business day, and our team will prioritize time-critical shipments.\n\nRegards,\nCobaltline Freight Operations",
)
conv(
    "Carrier onboarding packet intro",
    "2026-04-29",
    "Intro email for the Cobaltline Freight carrier onboarding packet.",
    "Hi there,\n\nWelcome aboard! Attached is everything you need to get set up with us. Fill it out when you get a chance, no worries if it takes a few days.\n\nRegards,\nCobaltline Freight Operations",
    "too casual again period more formal please period remove no worries period never say no worries to a carrier period",
    "Dear Carrier Partner,\n\nWelcome to Cobaltline Freight. Please find attached the documents required to complete your onboarding. Kindly return them within five business days.\n\nRegards,\nCobaltline Freight Operations",
)
conv(
    "Driver safety bulletin",
    "2026-05-15",
    "Write a short safety bulletin for Cobaltline Freight drivers about winter tire chains and the Tuesday incident on I-40.",
    "Dear Drivers,\n\nWinter's here, so make sure you've got chains on board before you head into the mountains. As you'll know, Tuesday's incident on I-40 was a reminder of how fast conditions change.\n\nRegards,\nCobaltline Freight Operations",
    "do not use contractions period don't mention the Tuesday incident on I-40 period legal has not cleared it period",
    "Dear Drivers,\n\nWinter conditions have arrived. Please confirm that you have tire chains on board before entering mountain routes, and check conditions before every departure.\n\nRegards,\nCobaltline Freight Operations",
)
conv(
    "Quarterly shipper newsletter",
    "2026-06-02",
    "Write the Q2 shipper newsletter for Cobaltline Freight here are the rules colon no exclamation marks comma American spelling comma and keep it under 200 words period topics are the new Ketterby lane comma our on-time rate of 97 percent comma and holiday cutoffs",
    "Dear Valued Shipper,\n\nThis quarter we opened a daily Tolbury to Ketterby lane, giving you next-day delivery across the corridor. Our on-time rate reached 97 percent, our best quarter to date. Please note that holiday shipping cutoffs will be published in early November.\n\nRegards,\nCobaltline Freight Operations",
    "good period thank you",
    "You are welcome.",
)
conv(
    "Claims process email",
    "2026-06-24",
    "Email a shipper explaining how to file a damage claim with Cobaltline Freight.",
    "Hi Mr. Osei,\n\nI hope this email finds you well. To file a damage claim, please send photos, the signed delivery receipt, and the invoice value to claims@example.com within nine months of delivery.\n\nRegards,\nCobaltline Freight Operations",
    "never use I hope this email finds you well period Dear at the top period",
    "Dear Mr. Osei,\n\nTo file a damage claim, please send photos, the signed delivery receipt, and the invoice value to our claims department within nine months of delivery.\n\nRegards,\nCobaltline Freight Operations",
)
conv(
    "FTL vs LTL explainer",
    "2026-07-08",
    "Explain the difference between FTL and LTL freight in two paragraphs.",
    "Full truckload (FTL) means one shipper's goods fill a trailer... Less-than-truckload (LTL) combines several shippers' goods in one trailer...",
    "Thank you period that is helpful period",
    "Glad it helps.",
)

# ---------------------------------------------------------------- OTTERSBY YARN CO (UK, non-native English)
conv(
    "Snapboard caption new merino colours",
    "2026-01-28",
    "Hello, I need caption for Snapboard, Ottersby Yarn Co have 4 new merino colours: moss, heather, slate, rust.",
    "Say hello to our four gorgeous new merino shades — moss, heather, slate and rust! 🧶🍂✨🌿 Each one is hand-dyed in small batches in our studio and they are perfect for cosy autumn knits, from chunky jumpers to delicate shawls. Which one will you cast on first? #yarn #knitting #merino #handdyed #knittersofinstagram #yarnlove #ottersbyyarn",
    "too many hashtag, maximum 2 please. and is too long, under 50 words for the caption",
    "Four new merino shades are here: moss, heather, slate and rust. Hand-dyed in small batches, made for autumn knits. Which one will you cast on first? 🧶🍂 #knitting #handdyed",
)
conv(
    "Newsletter Ottersby October",
    "2026-02-10",
    "Please write newsletter for October, Ottersby Yarn Co. News: new sock yarn, workshop in November, shop closed 3-5 Oct.",
    "Hello lovelies,\n\nWe have had such a busy month here at Ottersby! We are thrilled to share our new sock yarn with you, and we are running a workshop in November. Please note we are closed 3-5 October.\n\nWarm wishes,\nThe Ottersby Team",
    "Is only me in the shop, please write 'I' not 'we'. Sign off with Happy knitting, Inês",
    "Hello lovelies,\n\nI have had such a busy month! My new sock yarn is finally here, and I am running a workshop in November. The shop is closed 3-5 October.\n\nHappy knitting, Inês",
)
conv(
    "Caption for sock yarn restock",
    "2026-03-05",
    "caption for snapboard: Ottersby sock yarn is restocked, 12 colourways",
    "Our must-have sock yarn is BACK in all 12 colourways! 🧦🧶💛✨🎉 Grab yours before it sells out again. #sockyarn #knitting",
    "please not 'must-have', I not like this word. maximum two emoji",
    "My sock yarn is back in all 12 colourways. 🧦🧶 Grab yours before it sells out again. #sockyarn #knitting",
)
conv(
    "Email to wholesale supplier in Tamarvia",
    "2026-03-30",
    "Write email to my alpaca supplier in Arevelo, I want to order 40kg undyed for Ottersby, and ask about the color consistency of last batch.",
    "Dear Señor Quispe,\n\nI would like to place an order for 40 kg of undyed alpaca. I also wanted to ask about the color consistency of the last batch — some skeins were noticeably lighter than others.\n\nBest regards,\nInês, Ottersby Yarn Co",
    "british spelling please, colour not color, I am UK shop. and no the long dash",
    "Dear Señor Quispe,\n\nI would like to place an order for 40 kg of undyed alpaca. I also wanted to ask about the colour consistency of the last batch, as some skeins were noticeably lighter than others.\n\nBest regards,\nInês, Ottersby Yarn Co",
)
conv(
    "Ottersby workshop announcement",
    "2026-04-15",
    "announcement for my colourwork workshop at Ottersby, 16 Nov, 10-4, £65 incl. yarn",
    "Join us for a colourwork workshop on 16 November, 10am to 4pm. £65 including three balls of yarn and lunch. Spaces are limited!",
    "Start with Hello lovelies always. And we say skeins, not balls.",
    "Hello lovelies,\n\nJoin me for a colourwork workshop on 16 November, 10am to 4pm. £65 including three skeins of yarn and lunch. Spaces are limited!",
)
conv(
    "Caption: Ottersby shop anniversary",
    "2026-05-08",
    "caption for 3 year anniversery of the Ottersby shop, thank you to customers",
    "Three years of Ottersby! 🎉 We're honestly obsessed with this little community. Thank you for every skein, every stitch, every chat. 💛 #yarnshop #knitting #anniversary #smallbusiness #shoplocal",
    "obssessed is banned word for me plz remove. also hashtags max two!!",
    "Three years of Ottersby! 🎉 Thank you for every skein, every stitch, every chat. 💛 #yarnshop #knitting",
)
conv(
    "Reply to customer about late parcel",
    "2026-06-01",
    "Customer say her parcel from Ottersby is late 6 days. Write reply, sorry, I send new one today.",
    "Hi Fiona,\n\nWe're so sorry your parcel hasn't arrived. We've sent a replacement today by tracked post.\n\nBest,\nOttersby Yarn Co",
    "write I not we, is just me. sign with Happy knitting, Inês",
    "Hi Fiona,\n\nI'm so sorry your parcel hasn't arrived. I've sent a replacement today by tracked post.\n\nHappy knitting, Inês",
)
conv(
    "Ottersby blog post on blocking",
    "2026-06-19",
    "Write a short blog post for Ottersby Yarn Co about wet blocking a shawl.",
    "Wet blocking — the secret to a perfect shawl. Soak your shawl in lukewarm water — no wringing — then roll it in a towel and pin it out to dry. Your lace will open up and the color will even out.",
    "british spelling plz. and no em dashes they look like AI",
    "Wet blocking: the secret to a perfect shawl. Soak your shawl in lukewarm water without wringing, roll it in a towel and pin it out to dry. Your lace will open up and the colour will even out.",
)
conv(
    "Caption for the advent calendar",
    "2026-07-04",
    "Snapboard caption for my advent calendar of 24 mini skeins, Ottersby.",
    "My advent calendar is here: 24 mini skeins, one for every day of December, all dyed by hand in the Ottersby studio from undyed British wool, wrapped in recycled paper, and the price is just £89 for the whole box. 🎄🧶 #advent #knitting",
    "Dont say the price, not decided yet. under 50 words",
    "My advent calendar is here: 24 mini skeins, one for every day of December, all hand-dyed in the studio. 🎄🧶 #advent #knitting",
)
conv(
    "Yardage for a jumper",
    "2026-07-20",
    "how I calculate yardage for a jumper size M in DK?",
    "For an adult medium jumper in DK, plan on roughly 1,100-1,400 metres, depending on length and sleeves.",
    "thank you so much!",
    "You're welcome.",
)

# ---------------------------------------------------------------- UNSCOPED general (rules but no business)
conv(
    "Birthday message for my sister",
    "2026-02-20",
    "Help me write a birthday message for my sister turning 30.",
    "Happy 30th to the most wonderful sister in the world! You light up every room, and I'm endlessly grateful for you. Here's to your best decade yet!",
    "less soppy, she'd hate that",
    "Happy 30th! Officially old. Love you, see you Saturday.",
)
conv(
    "Explain index funds",
    "2026-03-14",
    "Explain index funds to me like I'm new to investing.",
    "An index fund is a pooled investment vehicle that seeks to replicate the performance of a benchmark index by holding its constituent securities in proportion to their market-capitalisation weightings, thereby offering diversified beta exposure with low tracking error and minimal expense ratios.",
    "Use plain English, no jargon. And bullet points, not paragraphs.",
    "- An index fund buys a little of every company in a list, like the top 100 UK companies.\n- You get the average result of all of them.\n- Fees are low because nobody is picking shares.",
)
conv(
    "How do I descale my kettle",
    "2026-04-11",
    "How do I descale my kettle? It's got loads of limescale.",
    "Great question! Limescale builds up in kettles when hard water is boiled repeatedly. It's harmless but can affect taste and efficiency. Here's how to remove it:\n\n1. Fill the kettle halfway with equal parts water and white vinegar.\n2. Boil, then leave for an hour.\n3. Empty, rinse and boil fresh water twice.",
    "just the steps, no intro next time",
    "1. Half-fill with equal parts water and white vinegar.\n2. Boil and leave for an hour.\n3. Empty, rinse, and boil fresh water twice.",
)
conv(
    "Summarise this article on sleep",
    "2026-05-30",
    "Summarise this article for me: [pasted article about sleep and caffeine, roughly 2,000 words].",
    "The article explores the complex relationship between caffeine and sleep. It explains that caffeine blocks adenosine receptors, that its half-life is around five to six hours, that afternoon coffee can reduce deep sleep even when people fall asleep easily, and that tolerance varies widely between individuals. It ends by recommending a cut-off around 2pm for most people.",
    "Shorter. Three sentences max.",
    "Caffeine blocks the chemical that makes you sleepy and lasts five to six hours. Afternoon coffee can cut deep sleep even if you nod off fine. Most people should stop by about 2pm.",
)

# ---------------------------------------------------------------- ORDINARY chats, no rules
conv(
    "Banana bread recipe",
    "2026-01-05",
    "Give me a simple banana bread recipe.",
    "Crush 3 ripe bananas, mix with 75g melted butter, 150g sugar, 1 egg, 1 tsp vanilla, 1 tsp bicarb and 190g flour. Bake at 175C for an hour.",
    "thanks, perfect!",
    "Enjoy!",
)
conv(
    "Weekend in Tarnholt itinerary",
    "2026-02-27",
    "Plan a 2-day weekend in Tarnholt for me and my partner.",
    "Day 1: Alfama, the castle, tram 28, dinner in Bairro Marrow. Day 2: Belém, the tower and pastéis de nata, LX Factory in the afternoon.",
    "Can you add a day trip to Orrenval?",
    "Day 3: Orrenval. Pena Palace in the morning, Quinta da Regaleira after lunch, train back by 6.",
)
conv(
    "Python list comprehension",
    "2026-04-25",
    "How do I flatten a list of lists in Python?",
    "Use a nested comprehension: [x for sub in lists for x in sub].",
    "And if they're nested deeper?",
    "Use a recursive generator, or itertools.chain for one level.",
)
conv(
    "Pub quiz: capital of Southmark",
    "2026-06-13",
    "Settle a pub quiz argument: what's the capital of Southmark?",
    "Canberra.",
    "Ha, knew it. Thanks.",
    "Any time.",
)
conv(
    "Gift ideas for a 60th",
    "2026-07-11",
    "Gift ideas for a 60th birthday?",
    "A personalised photo book, a spa day, a cookery class or a nice bottle of something from their birth year.",
    "No, I meant for a man who likes fishing.",
    "A good fly-tying kit, a day's guided fishing on a chalk stream, or a waterproof tackle bag.",
)

# ---------------------------------------------------------------- write export
exp = os.path.join(OUT, "export")
os.makedirs(exp, exist_ok=True)
with open(os.path.join(exp, "conversations.json"), "w", encoding="utf-8") as f:
    json.dump(convs, f, ensure_ascii=False, indent=1)
with open(os.path.join(exp, "users.json"), "w") as f:
    json.dump([{"uuid": "a0000000-0000-4000-8000-000000000001", "full_name": "Test User"}], f)
with zipfile.ZipFile(os.path.join(OUT, "export.zip"), "w") as z:
    z.write(os.path.join(exp, "conversations.json"), "conversations.json")
    z.write(os.path.join(exp, "users.json"), "users.json")

# ---------------------------------------------------------------- Claude Code session (Pocketroster repo)
proj = os.path.join(OUT, "home", ".claude", "projects", "-home-dev-pocketroster")
os.makedirs(proj, exist_ok=True)
sid = "9f1e-rev7-session"
base = {"sessionId": sid, "cwd": "/home/dev/pocketroster", "version": "2.1.0"}
lines = []


def ev(kind, content, ts, **kw):
    d = dict(base, type=kind, timestamp=ts, message={"role": kind, "content": content})
    d.update(kw)
    lines.append(json.dumps(d))


ev("user", "Write a commit message for the shift-swap notification fix in Pocketroster.", "2026-04-20T09:00:00.000Z")
ev(
    "assistant",
    [{"type": "text", "text": "Checking the diff."}, {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "git diff --stat"}}],
    "2026-04-20T09:00:02.000Z",
)
ev("user", [{"type": "tool_result", "tool_use_id": "t1", "content": "2 files changed"}], "2026-04-20T09:00:03.000Z")
ev(
    "assistant",
    [{"type": "text", "text": "🐛 Fixed the bug where shift swap notifications were not being delivered on Pocketos devices because of queue ordering\n\nNotifications are now flushed in order."}],
    "2026-04-20T09:00:05.000Z",
)
ev(
    "user",
    "No emojis in commit messages. Keep the subject line under 50 characters. And use the imperative mood, 'Fix' not 'Fixed'.",
    "2026-04-20T09:01:00.000Z",
)
ev(
    "assistant",
    [{"type": "text", "text": "Fix swap notifications on Pocketos\n\nFlush the notification queue in order."}],
    "2026-04-20T09:01:05.000Z",
)
ev("user", "good. now the changelog entry for 2.4.1", "2026-04-20T09:02:00.000Z")
ev(
    "assistant",
    [{"type": "text", "text": "## 2.4.1\n\n- Fixed: shift swap notifications now arrive on Pocketos ✅"}],
    "2026-04-20T09:02:05.000Z",
)
ev("user", "no emojis, I said. otherwise fine", "2026-04-20T09:03:00.000Z")
ev("assistant", [{"type": "text", "text": "## 2.4.1\n\n- Fix shift swap notifications on Pocketos"}], "2026-04-20T09:03:05.000Z")
with open(os.path.join(proj, sid + ".jsonl"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

print(f"wrote {len(convs)} conversations and 1 Claude Code session to {OUT}")

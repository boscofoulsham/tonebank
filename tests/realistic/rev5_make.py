"""Round-5 reviewer generator: an invented claude.ai export + one Claude Code session.

Four invented businesses plus general chats. Every human turn that plants a rule is tagged
with rule ids; truth.json lists the planted rules and the conversations they appear in.
Usage: python make.py OUTDIR
"""

import json
import sys
import zipfile
from pathlib import Path

CONVS = []  # (title, date, scope, turns)


def conv(title, date, scope, *turns):
    CONVS.append((title, date, scope, list(turns)))


def H(text, *tags):
    return ("human", text, list(tags))


def A(text):
    return ("assistant", text, [])


# --------------------------------------------------------------------------------------------
# Business 1: Fernhollow Pottery (Isla, British, chatty and rambling, lowercase, kisses)
# --------------------------------------------------------------------------------------------
conv(
    "Workshop booking confirmation email",
    "2026-03-02T09:14:00Z",
    "pottery",
    H(
        "hiya, can you write a confirmation email for people who've booked onto our saturday wheel-throwing taster at "
        "Fernhollow Pottery. 2 hours, £45, bring an apron. thanks x"
    ),
    A(
        "Subject: Your Wheel-Throwing Taster is Confirmed!\n\nDear Guest,\n\nI hope this email finds you well! We are "
        "thrilled to confirm your booking for our Saturday wheel-throwing taster at Fernhollow Pottery. This curated "
        "experience will elevate your creativity as you explore the art of ceramics. Please bring an apron, as things "
        "can get messy! The session lasts two hours and costs £45.\n\nWe look forward to welcoming you!\n\nBest "
        "regards,\nThe Fernhollow Team"
    ),
    H(
        "ok so a few things. it's way too formal for us, we're a tiny studio not a bank. please never write 'I hope "
        "this email finds you well', nobody talks like that. and don't say elevate, it's so cringe. also sign off as "
        "Warm wishes, Isla",
        "P9",
        "E3",
        "P4",
        "P2",
    ),
    A(
        "Subject: You're booked in\n\nHi there,\n\nYou're booked onto Saturday's wheel-throwing taster at Fernhollow "
        "Pottery. It runs for two hours, costs £45, and you'll want an apron because clay gets everywhere.\n\nSee you at "
        "the wheel.\n\nWarm wishes,\nIsla"
    ),
    H("perfect thank you!!"),
)

conv(
    "Insta caption new mugs",
    "2026-03-05T19:40:00Z",
    "pottery",
    H("can u write an insta caption for our new speckled mugs from the pottery, they're £28 and dishwasher safe"),
    A(
        "Elevate your morning ritual with our artisanal speckled mugs! Each one is lovingly curated and thrown by hand "
        "in our studio. Dishwasher safe and just £28.\n\n#pottery #handmade #ceramics #mugs #artisanal #slowliving"
    ),
    H(
        "argh no. please stop calling us artisanal, I really hate that word. and curated is banned too, it means "
        "nothing. otherwise the vibe is ok",
        "P6",
        "P5",
    ),
    A(
        "New speckled mugs, thrown by hand in our studio. Dishwasher safe, £28, and they hold a proper amount of tea.\n\n"
        "#pottery #handmade #ceramics"
    ),
    H("love it"),
)

conv(
    "Email to stockist about late order",
    "2026-03-11T08:02:00Z",
    "pottery",
    H(
        "Right so I need to email the gift shop in Ledmoor (Marlow & Finch) because their order of 40 bowls is going to "
        "be about a fortnight late, the kiln element went and we're waiting on the part, can you draft something "
        "apologetic but not grovelling. they've been with us for years and I don't want to lose them, they're lovely, "
        "Gemma who runs it is a sweetheart"
    ),
    A(
        "Hi Gemma,\n\nI wanted to let you know that I've run into a problem with the kiln, so your order of 40 bowls "
        "will be about two weeks late. I apologize for the delay. I'm doing everything I can, and the glaze color you "
        "chose will be exactly as agreed.\n\nI'll keep you posted.\n\nWarm wishes,\nIsla"
    ),
    H(
        "this is nearly there but its colour not color and apologise with an s, we're british!! use british spelling "
        "always please. Also it should be 'we' not 'I', there's three of us in the studio and it reads like I'm a one "
        "woman show. and don't mention the kiln element actually, makes us look shoddy",
        "P1",
        "P7",
    ),
    A(
        "Hi Gemma,\n\nWe wanted to let you know that your order of 40 bowls will be about two weeks late. We apologise "
        "for the delay. The glaze colour you chose will be exactly as agreed, and we'll keep you posted.\n\nWarm "
        "wishes,\nIsla"
    ),
    H("great, sending"),
)

conv(
    "Newsletter intro october",
    "2026-03-19T21:15:00Z",
    "pottery",
    H(
        "write the intro para for our october newsletter - autumn glazes are in, open studio on the 19th, mention the "
        "10% off for subscribers. fernhollow pottery newsletter goes to about 600 people"
    ),
    A(
        "Autumn has arrived at Fernhollow Pottery, and with it a whole new palette of glazes! We've been busy in the "
        "studio testing rusty ambers, deep forest greens and a smoky blue that we can't stop looking at. Every piece is "
        "made to elevate the everyday, from your first coffee to your last cup of tea at night. We'd love for you to see "
        "them in person, so we're throwing open our doors for an open studio on the 19th! Come and meet the team, watch "
        "a throwing demo, and get your hands muddy if you fancy it. As a thank-you for being part of our little "
        "community, subscribers get 10% off everything in the shop throughout October. Just use the code at checkout! "
        "We can't wait to see you, and we hope this season brings you plenty of cosy evenings, good mugs and even "
        "better company. There's so much more to come this autumn, so keep an eye on your inbox!"
    ),
    H(
        "Too long, keep newsletter intros under 150 words. And no exclamation marks please, they make us sound like a "
        "holiday camp. Change the 19th to the 26th, I got the date wrong",
        "P3",
        "P8",
    ),
    A(
        "Autumn glazes are in at Fernhollow Pottery: rusty ambers, deep forest greens and a smoky blue we keep staring "
        "at. Come and see them at our open studio on the 26th, watch a throwing demo and get your hands muddy if you "
        "fancy it. Subscribers get 10% off everything in the shop throughout October."
    ),
    H("ta"),
)

conv(
    "Reply to wedding list enquiry",
    "2026-04-02T12:30:00Z",
    "pottery",
    H(
        "okay so reply to Hannah who asked about doing a wedding gift list with us full stop we can do it for orders "
        "over 300 pounds full stop she found us through the pottery fair new paragraph be nice"
    ),
    A(
        "Dear Hannah,\n\nThank you for your enquiry regarding a wedding gift list with Fernhollow Pottery. We are "
        "pleased to inform you that we offer this service for orders exceeding £300. Please do not hesitate to contact "
        "us should you require further information.\n\nKind regards,\nFernhollow Pottery"
    ),
    H(
        "this is a bit stiff comma make it warmer and less formal please full stop and the sign off is always Warm "
        "wishes comma Isla full stop I've said this before",
        "P9",
        "P2",
    ),
    A(
        "Hi Hannah,\n\nHow lovely that you found us at the fair. Yes, we can do a wedding gift list for orders over "
        "£300, and we'd be thrilled to.\n\nWarm wishes,\nIsla"
    ),
)

conv(
    "Beginners course blurb for website",
    "2026-04-09T10:05:00Z",
    "pottery",
    H("need a short blurb for the pottery website for the 6 week beginners course. £240, wednesdays 7-9pm"),
    A(
        "Delve into the world of clay with our six-week beginners course. Over six Wednesday evenings (7-9pm) you'll "
        "elevate your skills from first wobbly cylinder to a finished set of bowls. £240 including clay and firing."
    ),
    H(
        "please don't use delve, ever, it's a dead giveaway for AI. and elevate is still banned, I told you in another "
        "chat",
        "E1",
        "P4",
    ),
    A(
        "Six Wednesday evenings (7-9pm) to take you from your first wobbly cylinder to a finished set of bowls. £240 "
        "including clay and firing."
    ),
    H("much better. can you also do one for the 8 week intermediate course, same price per week"),
    A(
        "Eight Wednesday evenings for people who can centre clay and want to go further. £320 including clay and firing."
    ),
    H("lovely x"),
)

conv(
    "Thank you card text christmas market",
    "2026-04-15T16:45:00Z",
    "pottery",
    H("short thank you card text for people who bought from our pottery stall at the christmas market"),
    A(
        "Thank you so much for supporting our artisanal studio this Christmas! Every purchase helps a small maker keep "
        "the kiln firing."
    ),
    H(
        "never call us artisanal!! we make mugs, we're not a cheese shop",
        "P6",
    ),
    A("Thank you for buying from our stall this Christmas. It keeps three potters and one temperamental kiln going."),
    H("ha perfect"),
)

conv(
    "Price increase email wholesale",
    "2026-04-21T09:00:00Z",
    "pottery",
    H(
        "need to tell our wholesale customers that prices go up 8% from january. clay and energy costs, the usual. "
        "fernhollow pottery wholesale list"
    ),
    A(
        "Dear valued stockist,\n\nWe're writing to let you know about a change to our wholesale prices — from 1 January "
        "they'll rise by 8%. This wasn't an easy decision. Over the past year the cost of clay, glaze materials and "
        "especially the energy to run our kilns has risen sharply — far faster than we expected — and we've absorbed as "
        "much of that as we can. We know you have choices, and we're grateful you choose to stock our work. Our "
        "commitment to quality hasn't changed: every piece is still thrown, trimmed and glazed by hand in our studio. "
        "Orders placed before 31 December will be charged at the current prices, so if you'd like to stock up for "
        "spring, now is a good time. If you have any questions at all, please don't hesitate to get in touch — we're "
        "always happy to talk. Thank you for your continued support; it genuinely means the world to a small studio "
        "like ours.\n\nWarm wishes,\nIsla"
    ),
    H(
        "150 words max for emails please, this is way over. and stop using those long dashes (em dashes?), I never use "
        "them and people can tell",
        "P3",
        "E2",
    ),
    A(
        "Hi,\n\nFrom 1 January our wholesale prices will rise by 8%. Clay, glaze and kiln energy costs have all gone up, "
        "and we've absorbed as much as we can. Orders placed before 31 December stay at current prices.\n\nThank you "
        "for stocking our work.\n\nWarm wishes,\nIsla"
    ),
    H("good"),
)

conv(
    "Celadon cone question",
    "2026-05-03T20:10:00Z",
    "pottery",
    H("what cone should I fire a celadon glaze to in an electric kiln"),
    A("Most celadons are formulated for cone 6 in an electric kiln, though some are cone 10 and need reduction."),
    H("never mind, I found it on the bag. thanks anyway"),
)

conv(
    "Reply to collab request candle maker",
    "2026-05-12T11:20:00Z",
    "pottery",
    H(
        "a candle maker called Wick & Ember wants to collab on a gift box with us (fernhollow pottery), write a "
        "friendly yes-but-let's-talk reply. suggest a call next week"
    ),
    A(
        "Hi Jo,\n\nThanks so much for thinking of me! I love your candles and I'd be delighted to explore a gift box "
        "together. I'm free on Monday afternoon if you'd like to jump on a call.\n\nWarm wishes,\nIsla"
    ),
    H(
        "can you do we not I again, always we please, it's the studio talking not me. and don't put the call on monday, "
        "I'm at the wholesaler all day",
        "P7",
    ),
    A(
        "Hi Jo,\n\nThanks so much for thinking of us. We love your candles and would be delighted to explore a gift box "
        "together. Could we find a time for a call later next week?\n\nWarm wishes,\nIsla"
    ),
    H("yes good"),
)

conv(
    "Chatterwall event open studio",
    "2026-05-20T14:00:00Z",
    "pottery",
    H("chatterwall event description for the fernhollow open studio, saturday 14 june 10-4, free, kids welcome"),
    A(
        "Join us for a free open studio day! We've organized throwing demos, a kids' clay table and a seconds sale. "
        "Saturday 14 June, 10am-4pm. Don't forget to tag the town council page!"
    ),
    H(
        "its 'organised' not 'organized' - british english please! and don't tag the council, we had a falling out",
        "P1",
    ),
    A(
        "Join us for a free open studio day. We've organised throwing demos, a kids' clay table and a seconds sale. "
        "Saturday 14 June, 10am-4pm."
    ),
)

conv(
    "Seconds sale caption",
    "2026-06-01T18:30:00Z",
    "pottery",
    H("caption for our seconds sale on sunday at the studio, wonky pots 50% off"),
    A("Seconds sale this Saturday at the studio! Wonky pots, half price. Refunds on seconds are not available."),
    H("I said Sunday not Saturday. Remove the bit about refunds, too negative"),
    A("Seconds sale this Sunday at the studio. Wonky pots, half price."),
    H("great thanks"),
)

# --------------------------------------------------------------------------------------------
# Business 2: Quillmark Translations (Mateus, non-native English, formal clients, US-based)
# --------------------------------------------------------------------------------------------
conv(
    "Quote email patent translation",
    "2026-03-03T07:50:00Z",
    "translations",
    H(
        "Hello. I need email to send quote to client for translation of patent from German to English, 14 pages, "
        "price 1.680 EUR, delivery in 10 working days. Quillmark Translations."
    ),
    A(
        "Hey there!\n\nThanks so much for reaching out to Quillmark Translations. We'd love to help with your patent "
        "translation. For 14 pages German to English, the price is EUR 1,680 and we can deliver in 10 working "
        "days.\n\nCheers,\nQuillmark"
    ),
    H(
        "This is too much casual for my clients, they are patent lawyers. Please more formal. Also never begin with "
        "Hey. The sign off must be 'Best regards, Mateus'.",
        "T1",
        "T6",
        "T3",
    ),
    A(
        "Dear Ms Albrecht,\n\nThank you for your enquiry. For the translation of the 14-page patent from German into "
        "English, our fee is EUR 1,680, with delivery within 10 working days of your confirmation.\n\nBest "
        "regards,\nMateus"
    ),
    H("Is good now, thank you."),
)

conv(
    "Reminder overdue invoice",
    "2026-03-09T08:15:00Z",
    "translations",
    H(
        "write please a reminder for invoice 2291 of Quillmark which is 30 days overdue, client is a law firm in Corrowan"
    ),
    A(
        "Hi!\n\nJust a friendly nudge that invoice 2291 is now 30 days overdue. We'd really appreciate it if you could "
        "take a look when you've got a moment. It's probably slipped through the cracks!\n\nBest regards,\nMateus"
    ),
    H(
        "Please no contractions. Write full words (do not, we have, it is), it look more professional. Also it is "
        "still too casual.",
        "T2",
        "T1",
    ),
    A(
        "Dear Mr Kowalczyk,\n\nThis is a reminder that invoice 2291 is now 30 days overdue. We would be grateful if you "
        "could arrange payment at your earliest convenience.\n\nBest regards,\nMateus"
    ),
    H(
        "ok. and always american spelling in my emails, most of my clients are in US. I see 'organisation' in other "
        "drafts.",
        "T4",
    ),
    A("Understood. I will use American spelling (organization, realize, color) in your emails."),
)

conv(
    "About page Quillmark website",
    "2026-03-16T13:40:00Z",
    "translations",
    H(
        "Can you write about page for Quillmark website. we do legal and patent translation, German Portuguese "
        "Spanish to English, certified translators."
    ),
    A(
        "At Quillmark Translations, we delve into every document with the care it deserves. We specialise in legal and "
        "patent translation from German, Portuguese and Spanish into English, and our certified translators recognise "
        "that precision is everything."
    ),
    H(
        "Use US English please, 'specialize' with z. And do not use the word 'delve', it sound like a robot wrote it.",
        "T4",
        "E1",
    ),
    A(
        "Quillmark Translations specializes in legal and patent translation from German, Portuguese and Spanish into "
        "English. Our certified translators recognize that precision is everything."
    ),
)

conv(
    "Email declining rush job",
    "2026-03-24T09:30:00Z",
    "translations",
    H("client wants 60 pages contract translation in 3 days, I must say no politely but offer 8 days"),
    A(
        "Dear Mr Lindqvist,\n\nThank you so much for thinking of Quillmark for this project. We've had a careful look "
        "at the 60-page contract and the timeline you've proposed. Unfortunately, we don't think we'd be able to "
        "deliver a translation of the quality you'd expect in just three days. Legal translation requires careful "
        "terminology research, a full review by a second certified translator, and a final consistency check, and we "
        "wouldn't want to cut any of those steps. What we can offer is delivery within eight working days, which would "
        "allow us to maintain our usual standards. We'd also be happy to prioritise particular sections if some parts "
        "are more urgent than others, and deliver those first. Please let us know if this would work for you, and we'll "
        "get started as soon as we receive your confirmation. We truly appreciate your trust in our work and we look "
        "forward to the possibility of working together on this.\n\nBest regards,\nMateus"
    ),
    H(
        "Too long. Maximum 200 words for emails. And again: no contractions.",
        "T5",
        "T2",
    ),
    A(
        "Dear Mr Lindqvist,\n\nThank you for considering Quillmark for this project. We are unable to deliver a "
        "60-page legal translation of the required quality within three days. We can offer delivery within eight "
        "working days, and we would be glad to prioritize any urgent sections.\n\nBest regards,\nMateus"
    ),
)

conv(
    "Rungboard post certification",
    "2026-04-01T17:00:00Z",
    "translations",
    H("write rungboard post, I passed the ATA certification exam german>english, for Quillmark page"),
    A(
        "🎉 Thrilled to announce that I've passed the ATA certification exam for German into English! 🚀 Huge thanks "
        "to everyone who supported me. #translation #ATA #certified"
    ),
    H("No emojis please, is Rungboard for lawyers not Snapboard.", "T7"),
    A(
        "I have passed the ATA certification exam for German into English translation. Thank you to the colleagues who "
        "helped me prepare."
    ),
    H("Perfect."),
)

conv(
    "Reply new client enquiry contract PT",
    "2026-04-08T10:10:00Z",
    "translations",
    H(
        "new enquiry for Quillmark from company in Brevanca, they want contract translated PT>EN, ask them for the word "
        "count and deadline"
    ),
    A(
        "Hi there,\n\nI hope this email finds you well. Thank you for your enquiry. Could you let me know the word "
        "count of the contract and your deadline?\n\nThanks,\nMateus"
    ),
    H(
        "Please never write 'I hope this email finds you well', all my clients receive this 100 times per day. Sign "
        "with 'Best regards, Mateus' like always. And the company is in Portelle not Brevanca, sorry",
        "E3",
        "T3",
    ),
    A(
        "Dear Sir or Madam,\n\nThank you for your enquiry. Could you please send the word count of the contract and "
        "your deadline?\n\nBest regards,\nMateus"
    ),
)

conv(
    "Shall vs will in contracts",
    "2026-04-14T15:30:00Z",
    "translations",
    H("what is the difference between 'shall' and 'will' in english contracts? for my translation work"),
    A("In contracts, 'shall' traditionally imposes an obligation, while 'will' often expresses intent or the future."),
    H("thanks, very clear"),
)

conv(
    "Email to colleague about outsourcing",
    "2026-04-22T19:00:00Z",
    "translations",
    H(
        "write email to my colleague translator Ines, I want to send her 20 pages of Spanish patent from Quillmark "
        "because I have too much"
    ),
    A(
        "Dear Ms Duarte,\n\nI am writing to enquire whether you would be available to undertake the translation of "
        "twenty pages of a Spanish patent.\n\nBest regards,\nMateus"
    ),
    H("this one can be more relaxed, she is my friend from university. Hi Ines is fine"),
    A("Hi Ines,\n\nI have twenty pages of a Spanish patent and too little time. Could you take them?\n\nBest,\nMateus"),
    H("good"),
)

conv(
    "Invoice payment terms email",
    "2026-05-04T08:45:00Z",
    "translations",
    H("email to explain new payment terms to Quillmark clients: 30 days net, bank transfer only, new bank account"),
    A(
        "Hi all,\n\nQuick heads-up: we're moving to 30-day payment terms and bank transfer only. Our new account details "
        "are below.\n\nBest regards,\nMateus"
    ),
    H(
        "It must sound more formal, please. My clients are lawyers. Change the IBAN to the new one ending 4471.",
        "T1",
    ),
    A(
        "Dear Client,\n\nWith effect from 1 June, our payment terms will be 30 days net, payable by bank transfer only. "
        "Please note our new account, ending 4471.\n\nBest regards,\nMateus"
    ),
)

conv(
    "Out of office christmas",
    "2026-05-15T12:00:00Z",
    "translations",
    H("short out of office for Quillmark translations, 23 dec to 2 jan"),
    A("Hey! I'm out of the office until 2 January. 🎄 I'll reply when I'm back!"),
    H("no Hey, never. and no emoji.", "T6", "T7"),
    A("Thank you for your email. I am out of the office from 23 December to 2 January and will reply on my return."),
)

conv(
    "Check translation sentence",
    "2026-05-26T09:20:00Z",
    "translations",
    H(
        "is this translation correct: 'Der Auftragnehmer haftet nicht für Folgeschäden' = 'The contractor shall not be liable for consequential damages'"
    ),
    A("Yes, that is an accurate translation."),
    H("ok but why you use 'shall' here and not 'is'?"),
    A("'Shall not be liable' is the conventional drafting formula in English contracts."),
)

# --------------------------------------------------------------------------------------------
# Business 3: Thistledown Walks (Kiera, Pellford TX, terse texter, voice dictation, typos)
# --------------------------------------------------------------------------------------------
conv(
    "IG post rainy day walks",
    "2026-03-04T07:05:00Z",
    "dogwalk",
    H("ig caption for rainy day walks we still go out rain or shine. thistledown walks"),
    A(
        "Rain or shine, your furbaby deserves a pawsome adventure! Our dedicated walkers brave every storm so your pup "
        "never misses a walk.\n\n#doggo #dogwalker #austin #austindogs #rainydays #dogsofinstagram"
    ),
    H("way too many hashtags, 3 max. and never say furbaby omg", "D1", "D3"),
    A("Rain or shine, we walk. Your pup never misses a day.\n\n#austindogs #dogwalker #rainydays"),
    H("ok better"),
)

conv(
    "Welcome text new clients",
    "2026-03-07T22:10:00Z",
    "dogwalk",
    H(
        "write a welcome text for new dog walking clients period include that first walk is free and they need to leave "
        "a key in the lockbox period"
    ),
    A(
        "Welcome to the Thistledown Walks family! We're so excited to meet your pup. Our team will take care of "
        "everything. Your first walk is free, and please leave a key in the lockbox.\n\nThe Thistledown Team"
    ),
    H(
        "its just me there is no team say I not we comma people know its a one woman show period and sign it - Kiera @ "
        "Thistledown",
        "D6",
        "D7",
    ),
    A(
        "Welcome to Thistledown Walks! I can't wait to meet your pup. Your first walk is free, just leave a key in the "
        "lockbox.\n\n- Kiera @ Thistledown"
    ),
)

conv(
    "FB post thanksgiving schedule",
    "2026-03-14T16:00:00Z",
    "dogwalk",
    H("fb post: no dog walks thanksgiving day, normal schedule friday"),
    A(
        "Happy Thanksgiving from all of us at Thistledown Walks! We're taking Thursday off to spend time with our own "
        "families and pups, so there won't be any walks on Thanksgiving Day. Don't worry though, we'll be back on our "
        "normal schedule on Friday, ready for some pawsome post-turkey adventures. Thank you for trusting us with your "
        "best friends all year long. We're so grateful for every one of you and every wagging tail we get to meet!"
    ),
    H("shorter. under 50 words for posts. also pawsome is banned lol", "D2", "D4"),
    A(
        "No walks on Thanksgiving Day. Back to the normal schedule Friday. Thanks for trusting me with your dogs all year."
    ),
)

conv(
    "Reply to 2 star review",
    "2026-03-22T13:25:00Z",
    "dogwalk",
    H(
        "someone left a 2 star review for thistledown saying i was late, i was 10 min late bc of traffic on lamar. "
        "write a calm reply"
    ),
    A(
        "We sincerely apologize for any inconvenience caused. At Thistledown Walks, our team strives to deliver "
        "punctual, high-quality service to every valued customer. We will review our scheduling processes."
    ),
    H("this sounds super corporate, make it chill and human. and again I not we", "D8", "D6"),
    A("Sorry I was late on Tuesday, that's on me. I'll leave more buffer between walks from now on."),
    H("dont mention the traffic btw. ok thats good"),
)

conv(
    "IG caption puppy package",
    "2026-04-03T08:40:00Z",
    "dogwalk",
    H("caption for puppy package 3 short visits a day $45 thistledown"),
    A(
        "Puppies need fur-ever friends! Our puppy package gives your furbaby three short visits a day for $45.\n\n"
        "#puppy #puppylove #dogsofaustin #austin #puppytraining #dogwalker"
    ),
    H("no fur-ever, no furbaby. and seriously three hashtags tops", "D5", "D3", "D1"),
    A("Three short visits a day for your new puppy, $45.\n\n#puppy #dogsofaustin #dogwalker"),
)

conv(
    "Text regulars price change",
    "2026-04-11T20:00:00Z",
    "dogwalk",
    H("text to my dog walk regulars prices going from 22 to 25 per walk starting jan 1 keep it short"),
    A("Hi friends! Starting Jan 1, walks will be $25. Thank you for your support!\n\n- The Thistledown Walks Team"),
    H("sign off is - Kiera @ Thistledown not the team thing", "D7"),
    A("Hi! Starting Jan 1, walks will be $25. Thanks for sticking with me.\n\n- Kiera @ Thistledown"),
)

conv(
    "Flickreel script day in the life",
    "2026-04-18T10:30:00Z",
    "dogwalk",
    H("can u write a 20 sec flickreel script showing a day in the life of a dog walker"),
    A(
        "[0-3s] 6am alarm. 'Let's delve into my day!'\n[3-10s] Pawsome pack walk at Zilker.\n[10-20s] Muddy paws, "
        "happy dogs."
    ),
    H("lol 'delve into my day'?? never use delve. and stop with pawsome", "E1", "D4"),
    A("[0-3s] 6am alarm.\n[3-10s] Pack walk at Zilker.\n[10-20s] Muddy paws, happy dogs."),
)

conv(
    "IG client spotlight biscuit",
    "2026-04-25T15:10:00Z",
    "dogwalk",
    H("client spotlight post for Biscuit the corgi, hes been walking with me 2 years. owner is Mrs Alvarado"),
    A(
        "Meet Biscuit! This sweet corgi has been walking with Thistledown for two whole years. Mrs Alvarado tells us "
        "Biscuit waits by the door every morning, tail going a mile a minute, the moment he hears the lockbox. He loves "
        "the creek trail, hates the mailman and has never once turned down a treat. Here's to many more walks!"
    ),
    H("keep it under 50 words its snapboard nobody reads. dont say the owners name, she asked me not to", "D2"),
    A(
        "Meet Biscuit, two years of walks and counting. Loves the creek trail, hates the mailman, never says no to a treat."
    ),
)

conv(
    "Christmas card message clients",
    "2026-05-02T09:00:00Z",
    "dogwalk",
    H("short christmas card msg for my dog walking clients"),
    A("Thank you for a year of walks. Merry Christmas to you and your pup. - Kiera @ Thistledown"),
    H("aww love it thank you"),
)

conv(
    "Post about hiring a walker",
    "2026-05-09T11:45:00Z",
    "dogwalk",
    H("ig post im hiring a second dog walker for thistledown walks, part time, must love big dogs"),
    A(
        "We're hiring! Join our team as a part-time walker. Must love big dogs.\n\n#hiring #dogwalker #austinjobs "
        "#jobs #dogs #parttime"
    ),
    H("actually 'we' is fine in this one since im growing the team. but no more than three hashtags period", "D1"),
    A("We're hiring a part-time walker. Must love big dogs.\n\n#hiring #dogwalker #austinjobs"),
)

conv(
    "Reply cat sitting question",
    "2026-05-16T19:30:00Z",
    "dogwalk",
    H("someone asked if i do cat sitting, write a reply saying no but recommend Purrfect Stays. dog walks only"),
    A("Thanks for asking! I only do dog walks, but Purrfect Stays are great for cats."),
    H("no thats perfect"),
)

conv(
    "IG caption adoption event",
    "2026-05-23T08:00:00Z",
    "dogwalk",
    H("caption for the adoption event at Pellford Pets Alive saturday, thistledown walks will be there with free treats"),
    A("🐶🎉 Come find me at the adoption event this Saturday! 🐾 Free treats for every pup! ❤️🐕"),
    H("one emoji max please, it looks spammy. Instead of saturday say this weekend", "D9"),
    A("Come find me at the adoption event this weekend. Free treats for every pup 🐾"),
)

conv(
    "Plainsearch business post",
    "2026-06-02T07:30:00Z",
    "dogwalk",
    H("plainsearch business post: thistledown walks now covering east austin, mueller and windsor park"),
    A("🎉 Big news! 🐕 Thistledown Walks now covers East Pellford, Mueller and Windsor Park! 🗺️✨"),
    H("too many emojis, keep it to one emoji per post", "D9"),
    A("Thistledown Walks now covers East Pellford, Mueller and Windsor Park 🐕"),
)

# --------------------------------------------------------------------------------------------
# Business 4: Ostravel Analytics (Anouk, Dutch, precise, docs and code)
# --------------------------------------------------------------------------------------------
conv(
    "SDK quickstart docs rewrite",
    "2026-03-06T10:00:00Z",
    "analytics",
    H(
        "Rewrite the quickstart section of our Ostravel SDK docs. Current text below.\n\n```\nThe SDK can be simply "
        "installed by running pip install ostrava. The client is then initialised by the user with an API key.\n```"
    ),
    A(
        "## Quickstart\n\nTo get started, simply install the SDK with `pip install ostrava`. Once the client has been "
        "initialised by you with an API key, events can be sent with a single call."
    ),
    H(
        "Use active voice throughout - 'the client has been initialised by you' is awful. And don't use 'simply', it's "
        "condescending when someone is stuck.",
        "A1",
        "A3",
    ),
    A(
        "## Quickstart\n\nInstall the SDK with `pip install ostrava`. Initialize the client with your API key, then "
        "send events with a single call."
    ),
    H("Also we use American spelling in the docs: initialize, not initialise.", "A9"),
    A("Noted, American spelling throughout."),
)

conv(
    "Release notes v2.4",
    "2026-03-13T14:20:00Z",
    "analytics",
    H(
        "Draft release notes for Ostravel v2.4: new funnel chart, CSV export for dashboards, fixed timezone bug in the "
        "retention view."
    ),
    A(
        "Version 2.4 introduces a brand-new funnel chart that lets you just drag events onto the canvas to easily see "
        "where users drop off at each step of your product, and it also adds CSV export for every dashboard so that "
        "you can easily take your data into spreadsheets or other tools whenever you need to. We also fixed a timezone "
        "bug in the retention view that caused cohorts to shift by a day for teams outside UTC."
    ),
    H(
        "Sentences are too long, keep each sentence under 25 words. And cut 'just' and 'easily', they're filler.",
        "A2",
        "A4",
        "A5",
    ),
    A(
        "Version 2.4 adds a funnel chart. Drag events onto the canvas to see where users drop off. Every dashboard now "
        "exports to CSV. We fixed a timezone bug that shifted retention cohorts by a day outside UTC."
    ),
)

conv(
    "Docs page API keys",
    "2026-03-20T09:40:00Z",
    "analytics",
    H("Write the docs page on API keys for Ostravel: creating, rotating, scopes. Also a short note on legacy keys."),
    A(
        "## API keys\n\nKeys are created in Settings. A key can be rotated at any time, and scopes are assigned when "
        "the key is generated.\n\n### Legacy keys\n\nLegacy keys are still accepted."
    ),
    H(
        "Again, active voice please. Passive voice makes docs vague. Remove the section on legacy keys, we deprecated "
        "them last week.",
        "A1",
    ),
    A(
        "## API keys\n\nCreate keys in Settings. You can rotate a key at any time, and you choose its scopes when you "
        "create it."
    ),
)

conv(
    "Error message copy for dashboard",
    "2026-03-27T16:05:00Z",
    "analytics",
    H("Write error messages for the Ostravel dashboard: query timeout, missing permission, invalid date range."),
    A(
        "- The query has timed out.\n- The user lacks permission to view this dashboard.\n- The date range entered "
        "by the user is invalid."
    ),
    H("Write these in second person, address the user as 'you'. 'The user lacks permission' is so cold.", "A8"),
    A(
        "- Your query took too long. Try a shorter date range.\n- You don't have access to this dashboard.\n- Check "
        "your dates: the end date is before the start date."
    ),
    H("great"),
)

conv(
    "Blog outline churn dashboards",
    "2026-04-06T11:00:00Z",
    "analytics",
    H("Outline a blog post: 5 churn signals you can spot in an Ostravel dashboard before customers leave."),
    A(
        "1. Login frequency drops — the earliest signal\n2. Seat count shrinks — often a budget cut\n3. Support tickets "
        "spike\n4. Feature breadth narrows\n5. Champion leaves — check Mixpanel-style user paths"
    ),
    H(
        "Please stop using em dashes, use commas or full stops. Don't mention Mixpanel by name either.",
        "E2",
    ),
    A(
        "1. Login frequency drops, the earliest signal\n2. Seat count shrinks, often a budget cut\n3. Support tickets "
        "spike\n4. Feature breadth narrows\n5. Your champion leaves"
    ),
)

conv(
    "Docs troubleshooting section",
    "2026-04-13T13:30:00Z",
    "analytics",
    H("Troubleshooting section for the Ostravel SDK docs: events not showing, wrong timezone, rate limits."),
    A(
        "If your events are not showing up in the dashboard after you have sent them, simply check that the API key "
        "you are using belongs to the same project as the dashboard you are looking at, because keys are scoped per "
        "project and events sent with another project's key will land there instead."
    ),
    H("25 words per sentence max. And no 'simply' - I've said this before.", "A2", "A3"),
    A(
        "Events not showing up? Check that your API key belongs to the same project as the dashboard. Keys are scoped "
        "per project."
    ),
)

conv(
    "Huddlechat announcement v2.4",
    "2026-04-20T08:55:00Z",
    "analytics",
    H("Huddlechat announcement for #general: Ostravel v2.4 ships today, link to release notes."),
    A("🚀 v2.4 is live! 🎉 Funnel charts, CSV export and a timezone fix. Release notes: <link> 🙌"),
    H("No emojis, this goes to the whole company.", "A6"),
    A("v2.4 is live: funnel charts, CSV export and a timezone fix. Release notes: <link>"),
)

conv(
    "pandas groupby NaN question",
    "2026-04-27T17:15:00Z",
    "analytics",
    H("why does pandas groupby drop NaN keys? our dashboard export for Ostravel is missing rows"),
    A("By default `groupby` uses `dropna=True`. Pass `dropna=False` to keep NaN keys."),
    H("got it, thanks"),
)

conv(
    "Webhooks docs intro",
    "2026-05-05T10:00:00Z",
    "analytics",
    H(
        "House style for Ostravel docs, please stick to it:\n1. active voice\n2. never use 'simply'\n3. sentences under "
        "25 words\n\nNow write the intro paragraph for the webhooks page. Webhooks fire on new events and on alerts.",
        "A1",
        "A3",
        "A2",
    ),
    A(
        "Webhooks let Ostravel notify your systems. We send a POST request when a new event arrives or an alert fires. "
        "Add an endpoint in Settings to start."
    ),
    H("good"),
)

conv(
    "Halloween costume walk caption",
    "2026-06-05T17:00:00Z",
    "dogwalk",
    H("caption for the halloween costume dog walk sat oct 31, remember 3 hashtags max and no pawsome", "D1", "D4"),
    A("Costume walk, Oct 31. Bring your dog dressed up and meet at the park at 10.\n\n#halloween #dogs #austin"),
    H("why is it so long? lol ok whatever its fine"),
)

# --------------------------------------------------------------------------------------------
# General chats (no business)
# --------------------------------------------------------------------------------------------
conv(
    "Email to landlord about boiler",
    "2026-03-08T21:00:00Z",
    None,
    H("email to my landlord, the boiler's been broken 5 days and I need a date for the engineer"),
    A(
        "Dear Mr Hale,\n\nI'm writing about the boiler — it has now been broken for five days. Could you confirm when "
        "an engineer will visit?\n\nLet me know if you need anything else from me.\n\nBest,\nSam"
    ),
    H(
        "don't end with 'let me know if you need anything else', I hate that line. and no em dashes",
        "E4",
        "E2",
    ),
    A(
        "Dear Mr Hale,\n\nThe boiler has now been broken for five days. Could you confirm when an engineer will "
        "visit?\n\nBest,\nSam"
    ),
)

conv(
    "Birthday message for my sister",
    "2026-03-28T19:00:00Z",
    None,
    H("birthday message for my sister turning 30, she loves hiking and bad puns"),
    A("Happy 30th! May your year be full of summits and your puns stay terrible."),
    H("haha perfect"),
)

conv(
    "Cover letter feedback for a friend",
    "2026-04-16T20:30:00Z",
    None,
    H("my friend asked me to write a short cover note for her volunteering application at a library"),
    A(
        "Dear Hiring Team,\n\nI'd love to volunteer at the library on Saturdays. I've organised book swaps for three "
        "years.\n\nLet me know if you need anything else.\n\nBest wishes,\nRuth"
    ),
    H("never finish with let me know if you need anything else, it's filler", "E4"),
    A(
        "Dear Hiring Team,\n\nI'd love to volunteer at the library on Saturdays. I've organised book swaps for three years.\n\nBest wishes,\nRuth"
    ),
)

conv(
    "Explain compound interest",
    "2026-05-01T09:00:00Z",
    None,
    H("explain compound interest like I'm 12"),
    A("You earn interest on your money, then interest on that interest, so it snowballs."),
    H("nice one"),
)

conv(
    "Complaint to energy supplier",
    "2026-05-18T18:40:00Z",
    None,
    H("complaint email to my energy supplier, they billed me twice for october"),
    A(
        "Dear Customer Services,\n\nYou billed me twice for October. If this is not resolved within 14 days I will take legal action."
    ),
    H("Don't threaten legal action yet, I want to give them a chance. this is fine otherwise"),
    A("Dear Customer Services,\n\nYou billed me twice for October. Please refund the duplicate payment."),
)

# --------------------------------------------------------------------------------------------
# Claude Code session (analytics): commit message rules
# --------------------------------------------------------------------------------------------
CC_TAGS = {"A6", "A7"}


def claude_code_lines():
    base = {"sessionId": "9f1e-ostrava", "cwd": "/home/anouk/ostrava-sdk", "version": "2.1.0"}

    def ev(t, ts, content, **extra):
        role = "user" if t == "user" else "assistant"
        d = {"type": t, "timestamp": ts, **base, "message": {"role": role, "content": content}}
        d.update(extra)
        return json.dumps(d)

    return [
        json.dumps({"type": "summary", "summary": "Ostravel SDK CSV export commit", "leafUuid": "z"}),
        ev("user", "2026-04-29T10:00:00.000Z", "write a commit message for the staged changes in the Ostravel SDK"),
        ev(
            "assistant",
            "2026-04-29T10:00:02.000Z",
            [
                {"type": "text", "text": "Let me look at the staged diff."},
                {"type": "tool_use", "id": "tu1", "name": "Bash", "input": {"command": "git diff --staged --stat"}},
            ],
        ),
        ev(
            "user",
            "2026-04-29T10:00:03.000Z",
            [{"type": "tool_result", "tool_use_id": "tu1", "content": "src/export.py | 80 +++"}],
        ),
        ev(
            "user",
            "2026-04-29T10:00:03.200Z",
            "<system-reminder>context</system-reminder>",
            isMeta=True,
        ),
        ev(
            "assistant",
            "2026-04-29T10:00:06.000Z",
            [
                {
                    "type": "text",
                    "text": "Suggested commit message:\n\n✨ feat(export): Add CSV export support for every dashboard in the "
                    "web app and SDK 🎉\n\nAdds a new export module.",
                }
            ],
        ),
        ev(
            "user",
            "2026-04-29T10:01:00.000Z",
            "no emojis in commit messages. and keep the subject line under 50 characters",
        ),
        ev(
            "assistant",
            "2026-04-29T10:01:04.000Z",
            [{"type": "text", "text": "feat(export): add CSV export for dashboards\n\nAdds a new export module."}],
        ),
        ev("user", "2026-04-29T10:02:00.000Z", "good, commit it and update the CHANGELOG"),
        ev(
            "assistant",
            "2026-04-29T10:02:03.000Z",
            [{"type": "tool_use", "id": "tu2", "name": "Bash", "input": {"command": "git commit -F msg.txt"}}],
        ),
        ev(
            "user",
            "2026-04-29T10:02:04.000Z",
            [{"type": "tool_result", "tool_use_id": "tu2", "content": "[main 1a2b3c4] feat(export)"}],
        ),
    ]


SCOPES = {
    "pottery": ["Fernhollow", "pottery", "studio", "kiln"],
    "translations": ["Quillmark", "translation", "translations", "translator"],
    "dogwalk": ["Thistledown", "dog", "dogs", "pup", "puppy"],
    "analytics": ["Ostravel", "SDK", "dashboard", "docs"],
}

RULES = {
    "P1": ("pottery", "British spelling"),
    "P2": ("pottery", "Sign off 'Warm wishes, Isla'"),
    "P3": ("pottery", "Emails/newsletter intros under 150 words"),
    "P4": ("pottery", "Ban 'elevate'"),
    "P5": ("pottery", "Ban 'curated'"),
    "P6": ("pottery", "Ban 'artisanal'"),
    "P7": ("pottery", "First person plural (we not I)"),
    "P8": ("pottery", "No exclamation marks"),
    "P9": ("pottery", "Less formal / warmer"),
    "T1": ("translations", "More formal / not casual"),
    "T2": ("translations", "No contractions"),
    "T3": ("translations", "Sign off 'Best regards, Mateus'"),
    "T4": ("translations", "American spelling"),
    "T5": ("translations", "Emails under 200 words"),
    "T6": ("translations", "Never open with 'Hey'"),
    "T7": ("translations", "No emojis"),
    "D1": ("dogwalk", "At most 3 hashtags"),
    "D2": ("dogwalk", "Posts under 50 words"),
    "D3": ("dogwalk", "Ban 'furbaby'"),
    "D4": ("dogwalk", "Ban 'pawsome'"),
    "D5": ("dogwalk", "Ban 'fur-ever'"),
    "D6": ("dogwalk", "First person singular (I not we)"),
    "D7": ("dogwalk", "Sign off '- Kiera @ Thistledown'"),
    "D8": ("dogwalk", "Less corporate / more casual"),
    "D9": ("dogwalk", "At most one emoji"),
    "A1": ("analytics", "Active voice"),
    "A2": ("analytics", "Sentences under 25 words"),
    "A3": ("analytics", "Ban 'simply'"),
    "A4": ("analytics", "Ban 'just'"),
    "A5": ("analytics", "Ban 'easily'"),
    "A6": ("analytics", "No emojis"),
    "A7": ("analytics", "Commit subject under 50 characters"),
    "A8": ("analytics", "Second person (address reader as you)"),
    "A9": ("analytics", "American spelling"),
    "E1": ("everywhere", "Ban 'delve' (pottery, translations, dogwalk)"),
    "E2": ("everywhere", "No em dashes (pottery, analytics, general)"),
    "E3": ("everywhere", "Ban 'I hope this email finds you well' (pottery, translations)"),
    "E4": ("everywhere", "Ban 'let me know if you need anything else' (general x2)"),
}


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    convs = []
    truth = {k: {"scope": v[0], "rule": v[1], "conversations": []} for k, v in RULES.items()}
    for i, (title, date, scope, turns) in enumerate(CONVS):
        # sanity: business chats contain one of their keywords
        if scope:
            blob = (title + " " + " ".join(t[1] for t in turns)).lower()
            assert any(k.lower() in blob for k in SCOPES[scope]), title
        msgs = []
        for j, (sender, text, tags) in enumerate(turns):
            m = {
                "uuid": f"r5-{i:02d}-{j:02d}",
                "sender": sender,
                "created_at": date,
                "updated_at": date,
                "attachments": [],
                "files": [],
            }
            # vary the export shape: some messages text only, some content only, some both
            if i % 3 == 0:
                m["text"] = text
                m["content"] = [{"type": "text", "text": text}]
            elif i % 3 == 1:
                m["content"] = [{"type": "text", "text": text}]
            else:
                m["text"] = text
            msgs.append(m)
            for t in tags:
                truth[t]["conversations"].append(title)
        if i == 4:
            msgs[0]["attachments"] = [{"file_name": "notes.txt", "extracted_content": "Hannah, wedding list, 300"}]
        convs.append(
            {
                "uuid": f"5e000000-0000-4000-8000-{i:012d}",
                "name": title,
                "summary": "",
                "created_at": date,
                "updated_at": date,
                "account": {"uuid": "acc-r5"},
                "chat_messages": msgs,
            }
        )
    truth["A6"]["conversations"].append("CC: Ostravel SDK CSV export commit")
    truth["A7"]["conversations"].append("CC: Ostravel SDK CSV export commit")
    zpath = out / "export.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("conversations.json", json.dumps(convs, ensure_ascii=False, indent=1))
        z.writestr("users.json", json.dumps([{"uuid": "acc-r5", "full_name": "Test User"}]))
    cc = out / "claude-projects" / "-home-anouk-ostrava-sdk"
    cc.mkdir(parents=True, exist_ok=True)
    (cc / "9f1e-ostrava.jsonl").write_text("\n".join(claude_code_lines()) + "\n", encoding="utf-8")
    toml = ["redact_names = []", ""]
    for s, kws in SCOPES.items():
        toml += [f"[scopes.{s}]", "keywords = [" + ", ".join(json.dumps(k) for k in kws) + "]", ""]
    (out / "tonebank.toml").write_text("\n".join(toml), encoding="utf-8")
    (out / "truth.json").write_text(json.dumps(truth, indent=1), encoding="utf-8")
    print(f"{len(convs)} claude.ai conversations + 1 Claude Code session; {len(RULES)} planted rules")
    for k, v in truth.items():
        print(k, v["scope"], len(set(v["conversations"])), v["rule"])


if __name__ == "__main__":
    main(sys.argv[1])

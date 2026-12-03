"""A second, independent invented claude.ai export (three other businesses, different phrasing styles).

Written by the tonebank author after the round-3 review, in a deliberately different voice from the
reviewer's generator: lower-case and hurried, colon lists ("banned words: a, b"), bullet lists of rules,
sign-offs that are not stock phrases, "UK English pls", "hashtags: 3 max", double quotes. Everything here is
invented. Usage: python second_make.py OUTDIR  (writes OUTDIR/data-2026-09-30.zip)
"""

import json
import os
import sys
import uuid
import zipfile

C = []


def conv(name, date, *turns):
    C.append((name, date, turns))


# ---------------------------------------------------------------- Wheelhouse Couriers (bike couriers)
conv(
    "Quote email for Alder Print",
    "2026-07-02",
    "Write an email quoting Alder Print for a weekly courier run across Ashwick, 3 drops a day.",
    "Dear Sir or Madam,\n\nWe are delighted to present our proposal for a bespoke last-mile logistics solution. "
    "Wheelhouse Couriers will utilise our fleet of cargo bikes to deliver a seamless service across the city. "
    "We would welcome the opportunity to discuss how we can support your operational requirements going forward.\n\n"
    "Yours faithfully,\nWheelhouse Couriers",
    "too corporate, sound like a person. under 100 words pls. sign off 'Ride safe, Jo'",
    "Hi,\n\nWe can do your weekly Ashwick run with 3 drops a day on cargo bikes. £42 a day, no contract. "
    "Tell me which days and I'll book the riders.\n\nRide safe, Jo",
    "yep that's the one",
)
conv(
    "Delay apology to Foxglove Florist",
    "2026-07-09",
    "Draft a short apology to Foxglove Florist: their Tuesday delivery was 2 hours late because of a puncture.",
    "Hi team!\n\nWe wanted to touch base about Tuesday's delivery!! We sincerely apologise for the inconvenience and "
    "want to assure you that synergy between our riders and dispatch will be improved going forward!\n\n"
    "Best regards,\nWheelhouse Couriers",
    "pls dont use 'touch base' or 'synergy' anywhere. also no exclamation marks!!",
    "Hi team,\n\nTuesday's delivery was two hours late because a rider got a puncture. That's on us. "
    "We've put a spare-bike rule in for busy days.\n\nRide safe, Jo",
    "ok good",
)
conv(
    "Snapboard post new cargo bike",
    "2026-07-16",
    "Write an Snapboard post about our new electric cargo bike joining the fleet.",
    "\U0001f6b4✨ Meet our brand-new electric cargo bike! \U0001f389 It carries 120kg and zips round the city "
    "while saving the planet! #cargobike #leeds #ebike #courier #sustainable #greenlogistics #cycling #deliveries",
    "- no emojis\n- hashtags: 3 max\n- UK English pls",
    "Meet the newest rider: an electric cargo bike that carries 120kg round Ashwick without breaking a sweat. "
    "#cargobike #leeds #ebike",
    "great",
)
conv(
    "Rider recruitment ad",
    "2026-07-23",
    "Write a short ad for the job board recruiting part-time riders for weekday mornings.",
    "Join our dynamic team! We are looking for passionate riders who can utilise their cycling skills to circle back "
    "to customers and deliver excellence going forward. Apply today for an exciting opportunity!",
    "banned words: utilise, circle back, going forward. two sentences max.",
    "Part-time riders wanted for weekday mornings in Ashwick. Own bike welcome, cargo bike provided; apply by email.",
    "perfect",
)
conv(
    "Invoice chase Moorfield Cafe",
    "2026-08-04",
    "Write an email chasing Moorfield Cafe for an invoice that is 3 weeks overdue.",
    "Dear Moorfield Cafe,\n\nWe are writing to formally remind you that the outstanding invoice remains unpaid and "
    "we would be grateful if you could settle the balance at your earliest convenience, as stipulated in our terms "
    "and conditions of service, which were agreed at the commencement of our working relationship.\n\n"
    "Kind regards,\nWheelhouse Couriers",
    "way too stiff. sign off 'Ride safe, Jo'. under 100 words",
    "Hi,\n\nQuick reminder that the invoice from three weeks ago is still open. Could you pay it this week?\n\n"
    "Ride safe, Jo",
    "thanks",
)
conv(
    "Rider rota question",
    "2026-08-11",
    "can you make a rota template for 6 riders across 5 days",
    "Here's a simple grid: riders down the side, days across the top...",
    "can you also add a column for van cover?",
    "Added a van cover column.",
    "thanks!",
)
# ---------------------------------------------------------------- Larkspur Tutors (tutoring agency)
conv(
    "Parent update email Mr Hale",
    "2026-07-05",
    "Write an email to Mr Hale about his son Theo's progress in GCSE maths tutoring.",
    "Hey Mr Hale!\n\nTheo is absolutely flying in maths!! He's totally getting fractions now and we're so "
    "excited about his progress. Catch you soon!\n\nCheers,\nPriya",
    "too chatty for parents, more professional. open with 'Dear Mr Hale,' style greetings. "
    "End with 'Many thanks, Priya Shah'.",
    "Dear Mr Hale,\n\nTheo has made good progress in maths this half term and now handles fractions confidently. "
    "I would recommend we continue with weekly sessions.\n\nMany thanks, Priya Shah",
    "that's better",
)
conv(
    "Autumn newsletter",
    "2026-07-19",
    "Write our autumn newsletter for families: new timetable, two new tutors, a reading challenge.",
    "Embark on a learning journey with Larkspur! This autumn we help every pupil unlock potential with a vibrant new "
    "timetable, two inspiring new tutors and a colorful reading challenge to organize their studies.",
    "never use the word 'journey'. I never want to see 'unlock potential' either. British English please",
    "This autumn we have a new timetable, two new tutors and a reading challenge to help every pupil organise "
    "their studies. Details are below.\n\nMany thanks, Priya Shah",
    "good",
)
conv(
    "Lesson reminder text",
    "2026-08-01",
    "Write a reminder to parents that lessons restart on 8 September.",
    "Hi all \U0001f44b\U0001f600 Just a heads up that lessons are back on 8 Sept! See you there \U0001f393",
    "More formal please. Sign off with 'Many thanks, Priya Shah'. No emojis.",
    "Dear parents,\n\nLessons restart on Monday 8 September. Please let us know of any timetable changes.\n\n"
    "Many thanks, Priya Shah",
    "ok",
)
conv(
    "Lesson recap for Mrs Okoye",
    "2026-08-15",
    "Write a recap email to Mrs Okoye after her daughter's English tutoring session on essay structure.",
    "Dear Mrs Okoye,\n\nWe utilised today's session to circle back on essay structure, and we will continue to "
    "leverage this approach going forward. Please find a detailed breakdown of the session objectives below, with "
    "reference to the exam board mark scheme and a number of additional resources for independent study.\n\n"
    "Regards,\nPriya",
    "Keep it under 150 words. banned words: utilise, circle back. Close with 'Many thanks, Priya Shah'",
    "Dear Mrs Okoye,\n\nToday we worked on essay structure: a clear point, evidence, then explanation in each "
    "paragraph. She's ready to apply it to the practice essay next week.\n\nMany thanks, Priya Shah",
    "lovely",
)
conv(
    "Website blurb Larkspur",
    "2026-08-29",
    "Write the About blurb for the Larkspur Tutors website.",
    "We are a passionate team of dedicated tutors who love helping every child thrive! Our tailored approach "
    "makes learning fun and exciting!",
    "write in the first person plural. no exclamation marks. avoid 'passionate'",
    "We are a small team of tutors working with pupils from Year 6 to A-level. We match each family with one "
    "tutor and keep lessons to the plan we agree together.",
    "thanks that works",
)
# ---------------------------------------------------------------- Kiln & Co (ceramics shop)
conv(
    "Product description speckled mug",
    "2026-07-08",
    "Write a product description for our speckled stoneware mug, 350ml, dishwasher safe.",
    "Elevate your morning ritual with this exquisite handcrafted artisan mug! Lovingly thrown by our talented "
    "potters, it brings a touch of magic to every sip! Dishwasher safe!",
    "way too salesy and flowery. No exclamation marks. Don't say 'handcrafted' or 'artisan'.",
    "Speckled stoneware mug, 350ml. Thrown in our Cobbleford studio and dishwasher safe. Comes in oat or charcoal.",
    "much better",
)
conv(
    "Snapboard caption glaze test",
    "2026-07-22",
    "Write an Snapboard caption for a new glaze test, tenmoku brown.",
    "\U0001f9ea\U0001f90e New glaze alert!! Tenmoku brown is HERE and it's gorgeous \U0001f60d #pottery #ceramics "
    "#glaze #tenmoku #handmade #potterylove #kilnlife #studio",
    "no emojis please and 3 hashtags max, UK spelling",
    "Tenmoku brown glaze test, fresh out of the kiln. Deep, a bit glossy and very forgiving on the thrown "
    "rims. #pottery #ceramics #glaze",
    "nice",
)
conv(
    "Late order reply to Amy",
    "2026-08-06",
    "Write a reply to Amy: her bowl set is a week late because of a kiln failure.",
    "Dear Amy,\n\nUnfortunately your order has been delayed by approximately one week due to unforeseen technical "
    "difficulties with our kiln. We sincerely apologise for any inconvenience this may have caused you.\n\n"
    "Kind regards,\nKiln & Co",
    "Shorter pls. sign off 'Happy throwing, Kay'. Never say 'unfortunately'",
    "Hi Amy,\n\nYour bowl set is a week late: the kiln failed mid-firing and I had to redo the batch. "
    "It ships on Friday, and I'll email the tracking number.\n\nHappy throwing, Kay",
    "thank you",
)
conv(
    "Studio newsletter September",
    "2026-08-20",
    "Write our September newsletter: new autumn mugs, a workshop on the 14th, studio closed 22nd.",
    "Hello potters!\n\nWe are thrilled to announce our gorgeous new artisan autumn collection!! Join us for an "
    "unforgettable workshop on the 14th and note that the studio will be closed on the 22nd. Don't miss out!\n\n"
    "Warmly,\nKiln & Co",
    "Too long - under 120 words. No exclamation marks. Never use 'artisan'. Sign off 'Happy throwing, Kay'",
    "Hi all,\n\nNew autumn mugs are in the shop. There's a throwing workshop on the 14th, and the studio is closed on "
    "the 22nd.\n\nHappy throwing, Kay",
    "good",
)
conv(
    "Returns policy page",
    "2026-09-03",
    "Write the returns policy for the Kiln & Co online shop: 14 days, unused, buyer pays postage, breakages replaced.",
    "At Kiln & Co we pride ourselves on our customer service. Should you wish to return an item, please be advised "
    "that you must notify us within 14 days of receipt and that items must be unused. Return postage is the "
    "responsibility of the buyer. Breakages will be replaced free of charge.",
    "sounds like a robot, make it warmer. 5 bullets max",
    "Changed your mind? No problem.\n- Tell us within 14 days.\n- Send it back unused; you cover postage.\n"
    "- If it arrives broken, we replace it free.",
    "yes",
)
conv(
    "Which clay for beginners",
    "2026-09-09",
    "Which clay is best for a beginner doing hand-building?",
    "A mid-fire stoneware with some grog is forgiving and holds shape well.",
    "Don't worry about the price, just the clay type. And can you suggest a second option?",
    "A smooth white earthenware is gentler on the hands but less strong.",
    "thanks",
)
# ---------------------------------------------------------------- unscoped
conv(
    "Cover letter for me",
    "2026-09-12",
    "Write a short cover letter for a part-time admin job at a library.",
    "Dear Hiring Manager,\n\nI am a dynamic professional who will utilise my organisational skills to circle back "
    "on every task. The applicant is passionate about libraries.",
    "Write it in the first person. UK English. banned words: utilise, circle back",
    "Dear Hiring Manager,\n\nI have three years of admin experience and I am applying for the part-time post at the "
    "library. I keep tidy records and I answer queries politely.",
    "great",
)
conv(
    "Spreadsheet help",
    "2026-09-14",
    "How do I freeze the top row in Plainsearch Sheets?",
    "View > Freeze > 1 row.",
    "thanks, worked",
)


def build(out):
    convs = []
    for i, (name, date, turns) in enumerate(C):
        msgs = []
        for j, t in enumerate(turns):
            msgs.append(
                {
                    "uuid": f"w-{i:02d}-{j:02d}",
                    "sender": "human" if j % 2 == 0 else "assistant",
                    "text": t,
                    "created_at": f"{date}T09:{j:02d}:00.000000Z",
                }
            )
        convs.append(
            {
                "uuid": str(uuid.UUID(int=i + 5000)),
                "name": name,
                "created_at": f"{date}T09:00:00.000000Z",
                "chat_messages": msgs,
            }
        )
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "data-2026-09-30.zip")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("conversations.json", json.dumps(convs, ensure_ascii=False, indent=2))
    return path


if __name__ == "__main__":
    print(build(sys.argv[1]), len(C), "conversations")

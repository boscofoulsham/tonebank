"""Seventh invented claude.ai export, written in round 5 AFTER the round-5 code was finished and measured once.

Usage: python seventh_make.py OUTDIR   (writes OUTDIR/data-2026-12-03.zip)

Three invented businesses (a garden designer, an accountancy, a nursery), unscoped chats and
content-edit traps: 36 chats. Written to measure the tool on phrasing and businesses it was not built against. Hidden truth and scorer: seventh_truth.json, seventh_score.py. Hashes are in
seventh_frozen.sha256 and a test checks them. Not to be edited to make the tool score better.
"""

import json
import sys
import zipfile
from pathlib import Path

H, A = "human", "assistant"
N = [0]
CONVS = []


def chat(title, day, prompt, d1, corr, d2, more=()):
    N[0] += 1
    n = N[0]
    turns = [(H, prompt), (A, d1), (H, corr), (A, d2), *more, (H, "ok great")]
    msgs = [
        {
            "uuid": f"m7-{n:02d}-{i:02d}",
            "sender": who,
            "text": text,
            "content": [{"type": "text", "text": text}],
            "created_at": f"2026-{day}T12:{i:02d}:00.000000Z",
            "updated_at": f"2026-{day}T12:{i:02d}:00.000000Z",
            "attachments": [],
            "files": [],
        }
        for i, (who, text) in enumerate(turns)
    ]
    CONVS.append(
        {
            "uuid": f"77777777-7777-4777-8777-{n:012d}",
            "name": title,
            "summary": "",
            "created_at": f"2026-{day}T12:00:00.000000Z",
            "updated_at": f"2026-{day}T12:00:00.000000Z",
            "account": {"uuid": "88888888-8888-4888-8888-888888888888"},
            "chat_messages": msgs,
        }
    )


# ------------------------------------------------------------------ Larkspur Garden Design (Owen)
chat("Larkspur planting plan email", "03-02",
     "Write an email to a client about the Larkspur Garden Design planting plan for their borders.",
     "Dear Mrs Lund,\n\nPlease find attached our bespoke planting plan for your borders. We think you will love the colour palette.\n\nYours sincerely,\nLarkspur Garden Design",
     "I'd rather you didn't say 'bespoke'. also sign it 'Cheers, Owen'",
     "Dear Mrs Lund,\n\nPlease find attached the planting plan for your borders.\n\nCheers,\nOwen")
chat("Larkspur quote email", "03-05",
     "Write a quote email for a lawn and border job from Larkspur Garden Design.",
     "Dear Mr Reid,\n\nOur bespoke service covers lawn edging and border planting. The quote is attached.\n\nYours sincerely,\nLarkspur Garden Design",
     "close with Cheers, Owen. and 'bespoke' is a no-go",
     "Dear Mr Reid,\n\nThe quote for lawn edging and border planting is attached.\n\nCheers,\nOwen")
chat("Larkspur Snapboard caption roses", "03-08",
     "Write an Snapboard caption for a rose border Larkspur Garden Design finished.",
     "Stunning rose border just finished! \U0001F339\U0001F33F\U0001F31E\U0001F337 #garden #roses #design",
     "no more than 2 emojis. drop the word 'stunning'",
     "Fresh rose border, just finished. \U0001F339\U0001F33F #garden #roses #design")
chat("Larkspur Snapboard caption pond", "03-11",
     "Write an Snapboard caption for a garden pond from Larkspur Garden Design.",
     "A stunning new pond for a lovely family \U0001F4A7\U0001F986\U0001F338\U0001F33F #garden #pond",
     "max 2 emojis please. 'stunning' again, I hate it",
     "A new pond for a lovely family. \U0001F4A7\U0001F986 #garden #pond")
chat("Larkspur blog post spring borders", "03-14",
     "Write a short blog post about spring borders for the Larkspur Garden Design site.",
     "Spring is the time to colour your borders. Choose perennials that will flourish and neighbours will admire the colorful result.",
     "UK spellings please, I'm in Ashwick",
     "Spring is the time to colour your borders. Choose perennials that will flourish and neighbours will admire the colourful result.")
chat("Larkspur website copy about us", "03-17",
     "Write about-us copy for the Larkspur Garden Design website.",
     "I design gardens that suit how you live. I colour-match every planting scheme to your house.",
     "use British spelling. and talk as 'we', never 'I'",
     "We design gardens that suit how you live. We colour-match every planting scheme to your house.")
chat("Larkspur newsletter", "03-20",
     "Write a newsletter for Larkspur Garden Design clients about lawn care this month.",
     "Spring lawn care matters. Rake out the moss. Feed the grass. Reseed bare patches. Water in dry spells. Mow high for the first cut. Leave the clippings.",
     "keep it to 4 sentences",
     "Spring lawn care matters. Rake out the moss and feed the grass. Reseed bare patches and water in dry spells. Mow high for the first cut.")
chat("Larkspur email warmer", "03-23",
     "Write a follow-up email to a Larkspur Garden Design client after a site visit to their garden.",
     "Dear Mr Shaw,\n\nI am writing to confirm the visit to your garden. I will send measurements on Friday.\n\nYours sincerely,\nLarkspur Garden Design",
     "we not I. warmer too",
     "Hello Mr Shaw,\n\nWe loved seeing your garden. We will send the measurements on Friday.\n\nCheers,\nOwen")
chat("Larkspur greeting email", "03-26",
     "Write an email welcoming a new Larkspur Garden Design client.",
     "Good day Ms Okoye,\n\nWelcome to Larkspur Garden Design. We look forward to working on your garden.\n\nCheers,\nOwen",
     "never open with 'Good day'",
     "Hello Ms Okoye,\n\nWelcome to Larkspur Garden Design. We look forward to working on your garden.\n\nCheers,\nOwen")
chat("Larkspur border edit", "03-29",
     "Write a note to a Larkspur Garden Design client about the border width.",
     "Dear Mrs Lund,\n\nThe new border will be 2 metres deep.\n\nCheers,\nOwen",
     "Make the border 3 metres not 2",
     "Dear Mrs Lund,\n\nThe new border will be 3 metres deep.\n\nCheers,\nOwen")
chat("Larkspur day edit", "04-01",
     "Write a note to a Larkspur Garden Design client about the planting day.",
     "Dear Mr Reid,\n\nWe will plant on Thursday.\n\nCheers,\nOwen",
     "change Thursday to Friday",
     "Dear Mr Reid,\n\nWe will plant on Friday.\n\nCheers,\nOwen")

# ------------------------------------------------------------------ Tamarind Accounting (Wen)
chat("Tamarind Accounting tax deadline email", "04-04",
     "Write an email to a Tamarind Accounting client about the tax deadline.",
     "Hi Dana,\n\nIt's time to file. We can't do it without your records, so please send them.\n\nThanks,\nTamarind",
     "sign off with 'Regards, Wen Zhao'. no contractions",
     "Hi Dana,\n\nIt is time to file. We cannot do it without your records, so please send them.\n\nRegards,\nWen Zhao")
chat("Tamarind Accounting receipts email", "04-07",
     "Write an email asking a Tamarind Accounting client for missing receipts.",
     "Hi Marcus,\n\nLet's circle back on the receipts, we're still missing a few. Can you send them today?\n\nThanks,\nTamarind",
     "close the email with Regards, Wen Zhao please. avoid 'circle back'",
     "Hi Marcus,\n\nWe are still missing a few receipts. Could you send them today?\n\nRegards,\nWen Zhao")
chat("Tamarind Accounting invoice reminder", "04-10",
     "Write a payment reminder from Tamarind Accounting for an unpaid fee.",
     "Hi Sam,\n\nJust wanted to circle back about the unpaid invoice. It was due last week and we would love to get this settled as soon as is convenient for you, so please let us know if there is anything we can do to help, and thank you again for your business.\n\nThanks,\nTamarind",
     "'circle back' is a no-go. keep emails under 120 words",
     "Hi Sam,\n\nThe invoice was due last week. Please pay when you can.\n\nRegards,\nWen Zhao")
chat("Tamarind Accounting guide for sole traders", "04-13",
     "Write a short guide for Tamarind Accounting clients on what a sole trader can claim.",
     "A sole trader can claim travel, and the costs must be recorded by the trader. Receipts should be kept by the client.",
     "write in the second person. use active voice",
     "You can claim travel. You must record the costs. Keep your receipts.")
chat("Tamarind Accounting guide for VAT", "04-16",
     "Write a short guide for Tamarind Accounting clients on VAT registration.",
     "VAT registration is required when turnover passes the threshold, and the forms are submitted by the business owner.",
     "second person please, address the client as you",
     "You must register for VAT when your turnover passes the threshold. You submit the forms.")
chat("Tamarind Accounting US client email", "04-19",
     "Write an email to a Tamarind Accounting client in Vexley about their quarterly figures.",
     "Dear Mr Hart,\n\nYour quarterly figures are attached. We have organised the receipts by category and analysed the colour-coded sheet.\n\nRegards,\nWen Zhao",
     "american spelling for the US clients",
     "Dear Mr Hart,\n\nYour quarterly figures are attached. We have organized the receipts by category and analyzed the color-coded sheet.\n\nRegards,\nWen Zhao")
chat("Tamarind Accounting Rungboard post", "04-22",
     "Write a Rungboard post for Tamarind Accounting about the new tax year.",
     "New tax year, new start! Book a review with Tamarind Accounting. #tax #accounting #newyear #smallbusiness",
     "no hashtags",
     "New tax year, new start. Book a review with Tamarind Accounting.")
chat("Tamarind Accounting Henderson edit", "04-25",
     "Write an email to a Tamarind Accounting client about a late filing.",
     "Hi Priya,\n\nYour filing is late. Like the Henderson account, you may face a penalty.\n\nRegards,\nWen Zhao",
     "don't mention the Henderson account",
     "Hi Priya,\n\nYour filing is late. You may face a penalty.\n\nRegards,\nWen Zhao")
chat("Tamarind Accounting less stiff", "04-28",
     "Write an email to a Tamarind Accounting client about changes to payment dates.",
     "Dear Ms Bell,\n\nWe wish to inform you that the payment dates have been revised pursuant to the new schedule.\n\nRegards,\nWen Zhao",
     "less stiff, more chill",
     "Hi Ms Bell,\n\nHeads up: the payment dates have changed.\n\nRegards,\nWen Zhao")
chat("Tamarind Accounting engagement email", "05-01",
     "Write an engagement email for a new Tamarind Accounting client.",
     "Dear Mr Nash,\n\nWe are delighted to confirm our engagement. We will begin with a review of your books and then agree a schedule for the year, including the dates for quarterly figures and the final return.\n\nRegards,\nWen Zhao",
     "too long. emails under 120 words",
     "Dear Mr Nash,\n\nWe confirm our engagement. We will review your books and agree a schedule for the year.\n\nRegards,\nWen Zhao")
chat("Tamarind Accounting rules up front", "05-04",
     "My rules for Tamarind Accounting emails:\n- never say 'touch base'\n- sign off 'Regards, Wen Zhao'\n- keep it under 120 words\nNow write a short email to a client about a missing bank statement.",
     "Hi Lena,\n\nWe are missing your March bank statement. Please send it when you can.\n\nRegards,\nWen Zhao",
     "thanks, that works",
     "Great.")

# ------------------------------------------------------------------ Little Acorns Nursery (Fatima)
chat("Little Acorns Nursery newsletter autumn", "05-06",
     "Write the Little Acorns Nursery newsletter for parents about the autumn term.",
     "Dear Parents,\n\nWelcome back. The toddlers have settled in well and the children are enjoying the new garden.\n\nWarmly,\nFatima and the team",
     "never begin with 'Dear Parents'. start with 'Hello everyone'",
     "Hello everyone,\n\nWelcome back. The toddlers have settled in well and the children are enjoying the new garden.\n\nWarmly,\nFatima and the team")
chat("Little Acorns Nursery newsletter winter", "05-09",
     "Write the winter newsletter for Little Acorns Nursery parents.",
     "Dear Parents,\n\nThe nativity play is on the 12th. Please send in costumes by Monday.\n\nWarmly,\nFatima and the team",
     "open with 'Hello everyone', never 'Dear Parents'",
     "Hello everyone,\n\nThe nativity play is on the 12th. Please send in costumes by Monday.\n\nWarmly,\nFatima and the team")
chat("Little Acorns Nursery closure email", "05-12",
     "Write an email to Little Acorns Nursery parents about the closure day.",
     "Hello everyone,\n\nThe nursery will be closed on Friday for staff training.\n\nBest wishes,\nLittle Acorns",
     "sign off 'Warmly, Fatima and the team'",
     "Hello everyone,\n\nThe nursery will be closed on Friday for staff training.\n\nWarmly,\nFatima and the team")
chat("Little Acorns Nursery fee email", "05-15",
     "Write an email to Little Acorns Nursery parents about a reminder for the term fees.",
     "Hello everyone,\n\nA reminder that term fees are due on the 1st.\n\nKind regards,\nLittle Acorns",
     "end it with Warmly, Fatima and the team",
     "Hello everyone,\n\nA reminder that term fees are due on the 1st.\n\nWarmly,\nFatima and the team")
chat("Little Acorns Nursery Chatterwall post sports day", "05-18",
     "Write a Chatterwall post for Little Acorns Nursery about sports day.",
     "Sports day was a hit! The children loved it. #nursery #sportsday #toddlers #family #fun #littleacorns",
     "at most 3 hashtags",
     "Sports day was a hit. The children loved it. #nursery #sportsday #toddlers")
chat("Little Acorns Nursery Chatterwall post bake sale", "05-21",
     "Write a Chatterwall post for Little Acorns Nursery about the bake sale for parents.",
     "Bake sale on Friday! Cakes for sale. #nursery #bakesale #cakes #family #fun #littleacorns",
     "three hashtags max",
     "Bake sale on Friday. Cakes for sale. #nursery #bakesale #cakes")
chat("Little Acorns Nursery spelling email", "05-24",
     "Write an email to Little Acorns Nursery parents about the new colour-coded rooms.",
     "Hello everyone,\n\nThe rooms are now color-coded. We hope the children enjoy the new colors.\n\nWarmly,\nFatima and the team",
     "British spelling please",
     "Hello everyone,\n\nThe rooms are now colour-coded. We hope the children enjoy the new colours.\n\nWarmly,\nFatima and the team")
chat("Little Acorns Nursery exclamation email", "05-27",
     "Write an email to Little Acorns Nursery parents about the summer picnic.",
     "Hello everyone,\n\nThe picnic is on Saturday! Bring a blanket! We cannot wait!\n\nWarmly,\nFatima and the team",
     "no exclamation marks. they sound shouty",
     "Hello everyone,\n\nThe picnic is on Saturday. Bring a blanket. We cannot wait.\n\nWarmly,\nFatima and the team")
chat("Little Acorns Nursery kindly email", "05-30",
     "Write an email to Little Acorns Nursery parents about collection times.",
     "Hello everyone,\n\nKindly collect your child by 5pm.\n\nWarmly,\nFatima and the team",
     "don't use 'kindly'",
     "Hello everyone,\n\nPlease collect your child by 5pm.\n\nWarmly,\nFatima and the team")
chat("Little Acorns Nursery kindly reminder", "06-02",
     "Write a reminder to Little Acorns Nursery parents about the inset day.",
     "Hello everyone,\n\nKindly remember the inset day on Monday.\n\nWarmly,\nFatima and the team",
     "'kindly' is banned",
     "Hello everyone,\n\nPlease remember the inset day on Monday.\n\nWarmly,\nFatima and the team")
chat("Little Acorns Nursery fee rise edit", "06-05",
     "Write an email to Little Acorns Nursery parents about the summer term.",
     "Hello everyone,\n\nThe summer term starts on the 15th. Fees will rise by 3 percent in September.\n\nWarmly,\nFatima and the team",
     "Don't tell parents about the fee rise yet",
     "Hello everyone,\n\nThe summer term starts on the 15th.\n\nWarmly,\nFatima and the team")

# ------------------------------------------------------------------ unscoped
chat("Note to a neighbour about a fence", "06-08",
     "Write a note to a neighbour about the fence.",
     "Hi Ed,\n\nThe fence is leaning. Could we repair it together?\n\nBest,\nAlex",
     "never mind, I'll talk to him",
     "No problem.")
chat("Question not a correction two", "06-10",
     "Write a note to a friend about a birthday present.",
     "Hi Kim,\n\nWhat about a book token or maybe something handmade, like a framed photo from the trip?\n\nBest,\nAlex",
     "is it too long?",
     "It is about right.")
chat("Perfect chat two", "06-12",
     "Write a thank-you note to a colleague.",
     "Hi Tess,\n\nThank you for covering my shift.\n\nBest,\nAlex",
     "that's perfect thanks",
     "Glad to hear it.")

assert len(CONVS) == 36, len(CONVS)


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out / "data-2026-12-03.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("conversations.json", json.dumps(CONVS, indent=1))
        z.writestr("users.json", json.dumps([{"uuid": "88888888-8888-4888-8888-888888888888"}]))


if __name__ == "__main__":
    main(sys.argv[1])

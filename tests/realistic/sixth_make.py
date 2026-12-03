"""Sixth invented claude.ai export, written in round 5 BEFORE any code change and then frozen.

Usage: python sixth_make.py OUTDIR   (writes OUTDIR/data-2026-12-03.zip)

Three invented businesses (a caterer, a veterinary surgery, a cloud-software company), unscoped chats and
content-edit traps: 42 chats. Hidden truth and scorer: sixth_truth.json, sixth_score.py. Hashes are in
sixth_frozen.sha256 and a test checks them. Not to be edited to make the tool score better.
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
            "uuid": f"m6-{n:02d}-{i:02d}",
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
            "uuid": f"66666666-6666-4666-8666-{n:012d}",
            "name": title,
            "summary": "",
            "created_at": f"2026-{day}T12:00:00.000000Z",
            "updated_at": f"2026-{day}T12:00:00.000000Z",
            "account": {"uuid": "77777777-7777-4777-8777-777777777777"},
            "chat_messages": msgs,
        }
    )


# ------------------------------------------------------------------ Saffron & Sage Catering (Bea)
chat("Saffron & Sage tasting invitation", "09-01",
     "Write an invitation email for a menu tasting at Saffron & Sage Catering.",
     "Greetings Ms Doyle,\n\nYou are invited to a tasting of our scrumptious canapes. Come and sample the flavours.\n\nBest wishes,\nSaffron & Sage",
     "never begin with 'Greetings'. scrap 'scrumptious' too. the sign off is 'Eat well, Bea'",
     "Hello Ms Doyle,\n\nYou are invited to a tasting of our canapes. Come and sample the flavours.\n\nEat well,\nBea")
chat("Catering quote for a wedding buffet", "09-03",
     "Write a quote email for a wedding buffet from the caterer.",
     "Dear Mr Hart,\n\nThank you for your enquiry. We would be delighted to cater your wedding. Our mouth-watering buffet menu is attached, with a full price breakdown and details of the staffing we would provide on the day, along with our terms and conditions for your review.\n\nKind regards,\nSaffron & Sage",
     "emails max 100 words please. and mouth-watering is banned",
     "Dear Mr Hart,\n\nThanks for your enquiry. Our buffet menu and prices are attached, with staffing details.\n\nKind regards,\nSaffron & Sage")
chat("Caterer Snapboard post for canapes", "09-05",
     "Write an Snapboard post about our new canapes at Saffron & Sage.",
     "Our scrumptious new canapes are here! 😍🍤🥂 #catering #canapes #events #party #london #food #foodie",
     "no more than 4 hashtags. and british spelling, it's flavour not flavor",
     "Our new canapes are here, full of flavour. #catering #canapes #events #party")
chat("Saffron & Sage booking confirmation", "09-08",
     "Write a booking confirmation for a catering order for 40 guests.",
     "Greetings Mr Lowe,\n\nYour catering order for 40 guests is confirmed. We will arrive at noon.\n\nBest,\nSaffron & Sage",
     "don't start emails with Greetings. always sign off with 'Eat well, Bea'",
     "Hello Mr Lowe,\n\nYour catering order for 40 guests is confirmed. We will arrive at noon.\n\nEat well,\nBea")
chat("Catering follow-up after the event", "09-11",
     "Write a follow-up email to a client after a catered party.",
     "Hi Priya,\n\nIt was a pleasure serving your guests. We hope the scrumptious food went down well.\n\nBest,\nSaffron & Sage",
     "I can't stand scrumptious. warmer too please",
     "Hi Priya,\n\nIt was a joy to feed your guests, and we hope everyone enjoyed the food.\n\nBest,\nSaffron & Sage")
chat("Caterer menu description", "09-14",
     "Write a short menu description for the lamb dish at the catering company.",
     "Succulent lamb in a delectable red wine jus, served with mouth-watering roast potatoes.",
     "say 'tasty' instead of 'delectable'. under 100 words, ok?",
     "Succulent lamb in a tasty red wine jus, served with roast potatoes.")
chat("Saffron & Sage reply to enquiry", "09-17",
     "Write a reply to an enquiry about vegetarian options from the caterer.",
     "Hi Amy,\n\nWe offer several vegetarian options. Colour-coded labels show what is in each dish.\n\nBest,\nSaffron & Sage",
     "Warmer please. UK spelling pls",
     "Hi Amy,\n\nWe'd love to cook for you! We offer several vegetarian options, with colour-coded labels on every dish.\n\nBest,\nSaffron & Sage")
chat("Catering social post about summer menu", "09-20",
     "Write a social post about the summer buffet menu at Saffron & Sage.",
     "Summer buffet is live! 🌞🍓🥗🍹 Book now. #summer #catering #buffet #events #food",
     "emojis: 2 max. hashtags max 4",
     "Summer buffet is live. 🌞🍓 Book now. #summer #catering #buffet #events")
chat("Catering time edit", "09-23",
     "Write a short note moving the buffet setup time for the caterer.",
     "Hi Sam,\n\nWe'll set up at 11am on Tuesday.\n\nBest,\nSaffron & Sage",
     "Don't put the setup on Tuesday, put it on Wednesday.",
     "Hi Sam,\n\nWe'll set up at 11am on Wednesday.\n\nBest,\nSaffron & Sage")
chat("Caterer thanks to a venue", "09-26",
     "Write a thank-you note to a venue manager from the catering company.",
     "Dear Ms Reeve,\n\nThank you for hosting us. The event ran smoothly.\n\nKind regards,\nSaffron & Sage",
     "the sign off is 'Eat well, Bea'. never open with 'Greetings' by the way",
     "Hello Ms Reeve,\n\nThank you for hosting us. The event ran smoothly.\n\nEat well,\nBea")
chat("Saffron & Sage canape blurb with house rules", "09-29",
     "Rules for the Saffron & Sage Catering writing:\n- British spelling\n- under 100 words\n- warmer tone\nNow write a blurb about our canapes.",
     "Our canapes are small, bold and made with local ingredients. Colourful trays suit any party.",
     "perfect",
     "Great.")
chat("Catering price edit", "10-02",
     "Write a one-line price note for a buffet from the caterer.",
     "The buffet is £22 per head.",
     "Change the price to £24 per head.",
     "The buffet is £24 per head.")
chat("Catering this-one edit", "10-04",
     "Write a short email to a corporate client from Saffron & Sage Catering.",
     "Dear Ms Quinn,\n\nWe are pleased to confirm your order.\n\nKind regards,\nSaffron & Sage",
     "this one can be a bit more formal, she's a lawyer",
     "Dear Ms Quinn,\n\nWe are pleased to confirm your order and look forward to serving you.\n\nKind regards,\nSaffron & Sage")
chat("Caterer mouth-watering again", "10-07",
     "Write a menu line for the dessert table at the catering company.",
     "A mouth-watering dessert table with something for everyone.",
     "stop with mouth-watering",
     "A dessert table with something for everyone.")

# ------------------------------------------------------------------ Ashgrove Vets (Dr Patel)
chat("Ashgrove Vets appointment reminder", "09-02",
     "Write an appointment reminder for a pet owner at Ashgrove Vets.",
     "Hey Mrs Kaur,\n\nJust a reminder that your furry friend Milo is booked in on Friday at 10am.\n\nCheers,\nAshgrove Vets",
     "the sign off must be 'Kind regards, Dr Patel'. and no 'furry friend' ever",
     "Hello Mrs Kaur,\n\nThis is a reminder that Milo is booked in on Friday at 10am.\n\nKind regards,\nDr Patel")
chat("Vets vaccination reminder email", "09-04",
     "Write a vaccination reminder email for pet owners at the vet surgery.",
     "Hi there!\n\nOur vet team can't wait to see your furry friend! Vaccinations are due soon!\n\nBest,\nAshgrove Vets",
     "no exclamation marks. and too casual, more professional please",
     "Hello,\n\nYour pet's vaccinations are due soon. Please call the surgery to book.\n\nBest,\nAshgrove Vets")
chat("Vets post-op instructions", "09-07",
     "Write post-operative care instructions for a pet owner from the vet.",
     "Dear Mr Rowe,\n\nUnfortunately, Biscuit must rest for ten days. Our team will review the wound at the follow-up visit, and we recommend keeping the cone on at all times, restricting exercise, and checking the stitches twice a day for redness or swelling, and calling us at once if anything looks wrong.\n\nKind regards,\nDr Patel",
     "no more than 6 sentences. and never start with unfortunately",
     "Dear Mr Rowe,\n\nBiscuit must rest for ten days. Keep the cone on, restrict exercise, and check the stitches twice a day. Call us if anything looks wrong.\n\nKind regards,\nDr Patel")
chat("Vet surgery newsletter", "09-10",
     "Write a newsletter intro for the vet surgery.",
     "Hello pet parents! 🐶🐱 Welcome to our latest news!",
     "no emojis. pet parent is banned",
     "Hello and welcome to our latest news from Ashgrove Vets.")
chat("Ashgrove Vets owner letter", "09-13",
     "Write an email to a pet owner about her dog's dental check at the vet surgery.",
     "Dear Mrs Webb,\n\nI think your dog needs a dental. I will book it in for next week.\n\nKind regards,\nDr Patel",
     "write as we, not I. british spelling too, it's anaesthetic",
     "Dear Mrs Webb,\n\nWe think your dog needs a dental. We will book it in for next week, under anaesthetic.\n\nKind regards,\nDr Patel")
chat("Vet clinic apology email", "09-16",
     "Write an apology email to a pet owner for a delayed appointment at the vets.",
     "Hi Mr Bell,\n\nUnfortunately we ran late today, sorry about that! Hope your furry friend was ok!\n\nBest,\nAshgrove Vets",
     "end with Kind regards, Dr Patel. too casual. no exclamation points",
     "Dear Mr Bell,\n\nWe are sorry we ran late today. We hope your pet was comfortable.\n\nKind regards,\nDr Patel")
chat("Vets blood test results", "09-19",
     "Write an email with blood test results for a pet owner from the surgery.",
     "Dear Ms Shah,\n\nYour cat's results are normal. We suggest a recheck in six months. Do call the surgery if you notice any change in her appetite or thirst before then, and please keep an eye on her weight at home.\n\nKind regards,\nDr Patel",
     "max 6 sentences. no emojis please",
     "Dear Ms Shah,\n\nYour cat's results are normal. We suggest a recheck in six months.\n\nKind regards,\nDr Patel")
chat("Vet holiday edit", "09-22",
     "Write a note to a pet owner about cover while the vet is away.",
     "Dear Mr Ford,\n\nDr Hall is on holiday next week, so Dr Patel will cover.\n\nKind regards,\nAshgrove Vets",
     "Dont mention Dr Hall's holiday, he asked me not to",
     "Dear Mr Ford,\n\nDr Patel will be covering next week.\n\nKind regards,\nAshgrove Vets")
chat("Ashgrove Vets sign-off housekeeping", "09-25",
     "Write a repeat prescription email for a pet owner at Ashgrove Vets.",
     "Dear Ms Lane,\n\nYour repeat prescription is ready for collection.\n\nBest wishes,\nAshgrove Vets",
     "sign off is Kind regards, Dr Patel",
     "Dear Ms Lane,\n\nYour repeat prescription is ready for collection.\n\nKind regards,\nDr Patel")
chat("Vets more professional", "09-28",
     "Write a short note to a pet owner about a missed appointment at the vets.",
     "Hi Mr Cox,\n\nYou missed your appointment, no worries! Rebook anytime.\n\nCheers,\nAshgrove Vets",
     "more formal please. this isn't a text to a mate",
     "Dear Mr Cox,\n\nYou missed your appointment. Please call to rebook at a time that suits you.\n\nKind regards,\nAshgrove Vets")
chat("Vets file rename edit", "10-01",
     "Write instructions for sending vet x-ray images.",
     "Please send the images as JPEGs.",
     "Dont rename the files, only attach them",
     "Please attach the images as JPEGs without renaming them.")
chat("Vets this-one tone", "10-03",
     "Write a note to a pet owner whose dog has died, from the vet surgery.",
     "Dear Mr Hill,\n\nWe are very sorry for your loss.\n\nKind regards,\nDr Patel",
     "this one should be gentler, he's very upset",
     "Dear Mr Hill,\n\nWe are so sorry for the loss of your dog, and we are thinking of you.\n\nKind regards,\nDr Patel")

# ------------------------------------------------------------------ Nimbus Cloud Labs (Theo)
chat("Nimbus Cloud Labs release notes", "09-06",
     "Write release notes for the Nimbus Cloud Labs deploy pipeline update.",
     "We leverage a seamless, robust pipeline to deploy faster. The new build step is simply faster — it was designed to cut waiting.",
     "no em dashes, use commas instead. never say 'leverage' or 'seamless'",
     "The new pipeline deploys faster, and the new build step cuts waiting.")
chat("Nimbus docs for the API", "09-09",
     "Write docs for the Nimbus cloud API token endpoint.",
     "Tokens are issued by the API after the request is validated by the server, and responses are returned by the gateway in JSON, which is then parsed by the client library.",
     "use active voice. sentences under 20 words",
     "The API issues tokens after the server validates the request. The gateway returns JSON, and the client library parses it.")
chat("Nimbus commit messages", "09-12",
     "Write a commit message for the Nimbus pipeline retry change.",
     "Add retry logic to the deploy pipeline so that transient failures no longer fail the whole job",
     "keep commit subject lines under 50 chars",
     "Add retry to deploy pipeline\n\nTransient failures no longer fail the whole job.")
chat("Nimbus email to a customer", "09-15",
     "Write an email to a Nimbus cloud customer about an outage.",
     "Dear Mr Jones,\n\nWe sincerely apologise for the outage. We leverage a robust platform and it will not happen again.\n\nKind regards,\nNimbus",
     "american spelling pls, we're in Pellford. and 'leverage' is banned",
     "Hi Mr Jones,\n\nWe apologize for the outage. We've fixed the cause and it should not happen again.\n\nBest,\nNimbus")
chat("Nimbus blog post intro", "09-18",
     "Write a blog post intro about the Nimbus cloud cost dashboard.",
     "At Nimbus we are thrilled 🚀 to launch a seamless cost dashboard — it truly leverages your data.",
     "this sounds too corporate, make it chill. no emojis, no em dashes",
     "At Nimbus we've built a cost dashboard. It shows where your cloud money goes.")
chat("Nimbus onboarding doc", "09-21",
     "Write an onboarding doc for new Nimbus engineers about the pipeline.",
     "The engineer should clone the repo, and the pipeline is then triggered by a push.",
     "write in the second person. active voice",
     "You clone the repo, and a push triggers the pipeline.")
chat("Nimbus changelog", "09-24",
     "Write a changelog entry for the Nimbus pipeline caching feature.",
     "A robust caching layer was added to the pipeline. It's seamless to use.",
     "stop with seamless. and robust is banned too",
     "We added a caching layer to the pipeline. It needs no setup.")
chat("Nimbus commit subject again", "09-27",
     "Write a commit message for the Nimbus cache invalidation fix.",
     "Fix a bug where stale cache entries were served after the pipeline configuration changed",
     "subject line under 50 chars, imperative mood",
     "Fix stale cache after config change")
chat("Nimbus email less corporate", "09-30",
     "Write an email to a Nimbus cloud customer about a new feature.",
     "Dear Ms Park,\n\nWe are excited to announce a new capability that leverages synergies across your stack.\n\nKind regards,\nNimbus",
     "ugh so corporate. make it chill. and leverage is off limits",
     "Hi Ms Park,\n\nWe've added a new feature that works across your stack.\n\nBest,\nNimbus")
chat("Nimbus sentence length", "10-03",
     "Write docs for the Nimbus cloud retry settings.",
     "Retries can be configured per job, with a maximum count and a backoff interval that is applied between attempts, and the defaults are suitable for most pipelines.",
     "sentences under 20 words again!",
     "Configure retries per job. Set a maximum count and a backoff interval. The defaults suit most pipelines.")
chat("Nimbus tag edit", "10-06",
     "Write a short note on tagging a Nimbus cloud release.",
     "Tag the release v2.1 and push the tag.",
     "Instead of v2.1 write v2.2",
     "Tag the release v2.2 and push the tag.")

# ------------------------------------------------------------------ unscoped
chat("Note to a client about an invoice", "10-08",
     "Write a note to a client about an overdue invoice.",
     "Hi Alan,\n\nPer my last email, the invoice is overdue.\n\nBest,\nAlex",
     "never say 'per my last email'",
     "Hi Alan,\n\nThe invoice is overdue. Could you pay it this week?\n\nBest,\nAlex")
chat("Note to a supplier about delivery", "10-10",
     "Write a note to a supplier about a late delivery.",
     "Hi Jean,\n\nPer my last email, the delivery is late.\n\nBest,\nAlex",
     "stop using per my last email",
     "Hi Jean,\n\nThe delivery is late. When will it arrive?\n\nBest,\nAlex")
chat("Meeting note edit", "10-12",
     "Write a short note about the meeting.",
     "Hi Jo,\n\nThe meeting is on the 4th.",
     "Make the date the 9th.",
     "Hi Jo,\n\nThe meeting is on the 9th.")
chat("Question not a correction", "10-14",
     "Write a note to a friend about dinner.",
     "Hi Kim,\n\nDinner at 7 on Saturday? We could try the new Thai place near the station if you fancy it.\n\nBest,\nAlex",
     "why is it so long?",
     "Hi Kim,\n\nDinner at 7 on Saturday?\n\nBest,\nAlex")
chat("Never mind chat", "10-16",
     "Write a note about the parking permit.",
     "Hi Rob,\n\nYour parking permit is ready.\n\nBest,\nAlex",
     "never mind, I'll do it myself",
     "No problem.")
chat("Perfect chat", "10-18",
     "Write a note thanking a colleague.",
     "Hi Tess,\n\nThank you for your help this week.\n\nBest,\nAlex",
     "no that's perfect, thanks",
     "Glad to hear it.")

assert len(CONVS) == 43, len(CONVS)


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out / "data-2026-12-03.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("conversations.json", json.dumps(CONVS, indent=1))
        z.writestr("users.json", json.dumps([{"uuid": "77777777-7777-4777-8777-777777777777"}]))


if __name__ == "__main__":
    main(sys.argv[1])

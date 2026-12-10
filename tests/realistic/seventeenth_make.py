"""Seventeenth invented claude.ai export, scoped: written in round 15 BEFORE any round-15 code change and measured once.

Usage: python seventeenth_make.py OUTDIR   (writes OUTDIR/data-2026-12-19.zip)
       python seventeenths_make.py OUTDIR  (one potter whose rules change and are taken back in many wordings)
       python seventeenthc_make.py OUTDIR  (one freelancer whose clients are named "from <Client> Bakery" and so on)
       python seventeenthd_make.py OUTDIR  (two separate businesses that share two clients)

Scoped set, four invented businesses and chats that match none of them:

- Ottermere Bindery: a UK bookbinder, formal; "hand-bound" is banned here and required by Halloran Printworks.
- Halloran Printworks: a UK printer, relaxed; titles and prompts read "Reply from Halloran Printworks" and "from
  Halloran" (a business named like a person, with a business word that is not in the usual lists).
- Corvane Sauna Co: a US sauna maker, terse; its accepted drafts say "rustic", which two others ban.
- Yarrowdale Wools: a UK yarn shop whose corrections are dictated in lower case ("full stop", "comma", "no wait",
  "scratch that").

Shared bans (said in two businesses): "next level", "secret sauce", "move the needle", "bookish".

Hidden truth and scorers: seventeenth_truth.json, seventeenth_score.py and the same for seventeenths, seventeenthc
and seventeenthd. Hashes are in seventeenth_frozen.sha256 and a test checks them. Not to be edited to make the tool
score better.
"""

import sys

from fourteenth_make import build_convs, write

FILL = "Every piece is checked twice before it leaves the studio and we answer each message within the day. "

SCOPED = [
    # ---- Ottermere Bindery
    (
        "Ottermere Bindery enquiry reply",
        "2026-02-02",
        "Reply to a customer asking about a rebinding from Ottermere Bindery.",
        "Hey there, we'd love to rebind your book!! A bookish job. " + FILL * 3,
        "Make it more formal. British spelling. Never use bookish. Keep it under 110 words. Sign off Yours sincerely, Ines",
        "Dear Mrs Pike,\n\nWe would be glad to rebind your book. The colour of the cloth is your choice.\n\nYours sincerely,\nInes",
    ),
    (
        "Ottermere Bindery invoice email",
        "2026-02-16",
        "Invoice email for Ottermere Bindery.",
        "Hi Tom, your invoice is attached!! A bookish thank you. " + FILL * 3,
        "More formal please. Under 110 words. Yours sincerely, Ines as the sign-off. Never use bookish.",
        "Dear Mr Hart,\n\nYour invoice is attached.\n\nYours sincerely,\nInes",
    ),
    (
        "Ottermere Bindery catalogue copy",
        "2026-03-02",
        "Catalogue copy for Ottermere Bindery.",
        "Our catalogue has next level bindings that move the needle, in hand-bound cloth. " + FILL,
        "Never say next level. Never say move the needle. Never use hand-bound.",
        "Our catalogue shows cloth bindings made to last.",
    ),
    (
        "Ottermere Bindery thank-you note",
        "2026-03-16",
        "Thank-you note from Ottermere Bindery.",
        "Dear customers, thank you for your commission. " + FILL,
        "Say patrons, not customers. More formal.",
        "Dear patrons,\n\nThank you for your commission.",
    ),
    (
        "Ottermere Bindery spine lettering",
        "2026-04-06",
        "Spine lettering note for Ottermere Bindery.",
        "A treasure for your shelf, one-of-a-kind, hand-bound. " + FILL * 3,
        "Never use one-of-a-kind. Never use treasure. British spelling please.",
        "The lettering is gilt on a dark green spine, and the colour will not fade.",
    ),
    (
        "Ottermere Bindery workshop invite",
        "2026-04-20",
        "Workshop invite from Ottermere Bindery.",
        "Hey all, come and join our rustic workshop!! A one-of-a-kind day. " + FILL * 3,
        "Much more formal. Under 110 words. Never use one-of-a-kind. Never use hand-bound. Never say rustic.",
        "Dear patrons,\n\nYou are invited to our workshop on the 14th.",
    ),
    (
        "Ottermere Bindery customer letter",
        "2026-05-04",
        "Letter to a customer of Ottermere Bindery.",
        "Dear customers, your book is ready. " + FILL,
        "Say patrons instead of customers. Sign off Yours sincerely, Ines.",
        "Dear patron,\n\nYour book is ready.\n\nYours sincerely,\nInes",
    ),
    (
        "Ottermere Bindery gift card text",
        "2026-05-18",
        "Gift card text for Ottermere Bindery.",
        "A bookish gift in a rustic box for the reader in your life.",
        "Never use bookish. Never say rustic.",
        "A gift for the reader in your life.",
    ),
    (
        "Ottermere Bindery repair quote",
        "2026-06-01",
        "Repair quote for Ottermere Bindery.",
        "The repair costs a little and takes a week. " + FILL,
        "Leave the price out for now. Change Friday to Monday.",
        "The repair takes a week.",
    ),
    # ---- Halloran Printworks
    (
        "Reply from Halloran Printworks: poster run",
        "2026-02-03",
        "Reply from Halloran Printworks to a customer about a poster run.",
        "Dear Sir, we are delighted to confirm your bespoke poster run. A rustic, game-changing finish. " + FILL * 3,
        "Less formal. British spelling. Never use bespoke. Keep it under 70 words. Sign off Inked up, Rafe",
        "Hi Sam,\n\nYour poster run is booked. The colour is a deep red.\n\nInked up,\nRafe",
    ),
    (
        "Reply from Halloran Printworks: flyer quote",
        "2026-02-17",
        "Reply from Halloran about a flyer quote.",
        "Dear Madam, a bespoke flyer run, rustic finish. " + FILL * 3,
        "Be less formal. Under 70 words. Never use bespoke. Inked up, Rafe as the sign off.",
        "Hi Ana,\n\nThe flyer quote is attached.\n\nInked up,\nRafe",
    ),
    (
        "Halloran Printworks brochure copy",
        "2026-03-03",
        "Brochure copy for Halloran Printworks.",
        "Our brochures are next level, with a secret sauce finish and stitched spines. " + FILL,
        "No next level. Never say secret sauce. Use 'hand-bound' for the spines.",
        "Our brochures have hand-bound spines.",
    ),
    (
        "Halloran Printworks Snapboard post",
        "2026-03-17",
        "Snapboard post for Halloran Printworks.",
        "New zine day! 🖨️🖨️🖨️🖨️ #zine #print #ink #paper #riso #shop",
        "At most 2 emojis. Use at most 3 hashtags.",
        "New zine day! 🖨️🖨️ #zine #print #ink",
    ),
    (
        "Reply from Halloran Printworks: delivery",
        "2026-04-07",
        "Reply from Halloran Printworks about a delivery.",
        "Dear Mr Bell, your rustic order has shipped. " + FILL * 3,
        "Never say rustic. Under 70 words. Less formal.",
        "Hi Mr Bell,\n\nYour order has shipped.",
    ),
    (
        "Halloran Printworks sign",
        "2026-04-21",
        "Sign text for Halloran Printworks.",
        "A snazzy new sign for the shop door. " + FILL,
        "Never use snazzy.",
        "A new sign for the shop door.",
    ),
    (
        "Reply from Halloran Printworks: trade enquiry",
        "2026-05-05",
        "Reply from Halloran to a trade enquiry.",
        "Dear trade buyer, our rustic stitched covers are next level. " + FILL,
        "Use 'hand-bound' for the spines. British spelling please. Never say rustic.",
        "Hi,\n\nOur covers have hand-bound spines.",
    ),
    (
        "Halloran Printworks Snapboard again",
        "2026-05-19",
        "Snapboard post for Halloran Printworks.",
        "Riso day 🖨️🖨️🖨️🖨️ #riso #ink",
        "Max 2 emojis.",
        "Riso day 🖨️🖨️ #riso #ink",
    ),
    (
        "Halloran Printworks council note",
        "2026-06-02",
        "Note for the council noticeboard from Halloran Printworks.",
        "Our shop is open on Saturday 🖨️🖨️ " + FILL,
        "No emojis this time, it's for the council noticeboard.",
        "Our shop is open on Saturday.",
    ),
    # ---- Corvane Sauna Co
    (
        "Corvane Sauna Co newsletter",
        "2026-02-04",
        "Newsletter from Corvane Sauna Co.",
        "Hello valued guests, our cedar sauna is a rustic zen retreat for your wellness journey. " + FILL * 3,
        "American spelling. Never use zen. Never use wellness journey. No exclamation marks. Sign off Stay warm, Dale",
        "Hi all,\n\nOur cedar sauna is a rustic retreat. The color of the wood is warm.\n\nStay warm,\nDale",
    ),
    (
        "Corvane Sauna Co booking reply",
        "2026-02-18",
        "Booking reply from Corvane Sauna Co.",
        "Dear guest, thanks for booking!! A zen vibe. " + FILL * 3,
        "Under 60 words. Never say zen. No exclamation marks. Stay warm, Dale as the sign off.",
        "Hi Lou,\n\nThanks for booking.\n\nStay warm,\nDale",
    ),
    (
        "Corvane Sauna Co product page",
        "2026-03-04",
        "Product page for Corvane Sauna Co.",
        "Our sauna is the secret sauce for your wellness journey, a real move the needle product, in rustic cedar. "
        + FILL,
        "Never say wellness journey. Never use secret sauce. Never say move the needle. We, not I.",
        "Our sauna is built from rustic cedar.",
    ),
    (
        "Corvane Sauna Co caption",
        "2026-03-18",
        "Caption from Corvane Sauna Co.",
        "Heat up 🔥🔥 #sauna #cedar #heat #winter #cozy",
        "Max 2 hashtags.",
        "Heat up 🔥🔥 #sauna #cedar",
    ),
    (
        "Corvane Sauna Co delivery email",
        "2026-04-08",
        "Delivery email from Corvane Sauna Co.",
        "I am pleased to say your sauna ships Monday!! " + FILL * 3,
        "Use we not I. No exclamation marks. Under 60 words please.",
        "Hi Jo,\n\nWe are pleased to say your sauna ships Monday.",
    ),
    (
        "Corvane Sauna Co sign off",
        "2026-04-22",
        "Reply from Corvane Sauna Co.",
        "Thanks for your note. Regards, the team " + FILL,
        "Sign off Stay warm, Dale.",
        "Thanks for your note.\n\nStay warm,\nDale",
    ),
    (
        "Corvane Sauna Co warranty note",
        "2026-05-06",
        "Warranty note from Corvane Sauna Co.",
        "The colour of the rustic cedar may darken and the warranty runs five years. " + FILL,
        "American spelling please.",
        "The color of the rustic cedar may darken, and the warranty runs five years.",
    ),
    (
        "Corvane Sauna Co how-to",
        "2026-05-20",
        "How to heat the sauna from Corvane Sauna Co.",
        "Heat the stove for forty minutes, then add water to the stones.",
        "That's fine, thanks.",
        "Glad it helps.",
    ),
    # ---- Yarrowdale Wools, dictated
    (
        "yarrowdale wools shop update",
        "2026-02-05",
        "write the shop update for yarrowdale wools",
        "Dear customers, our cosy hand-spun yarn is bookish and snug!! " + FILL * 3,
        "never say cosy full stop under forty words no wait fifty words full stop sign off kind regards comma pip scratch that warm wishes comma pip full stop",
        "Dear customers,\n\nThe new yarn is in oatmeal and sea green.\n\nWarm wishes,\nPip",
    ),
    (
        "yarrowdale wools newsletter",
        "2026-02-19",
        "newsletter intro for yarrowdale wools",
        "Welcome, our cosy skeins are in. " + FILL * 3,
        "never say cosy full stop keep it under fifty words full stop warm wishes comma pip as the sign off full stop",
        "Welcome. New skeins are in.\n\nWarm wishes,\nPip",
    ),
    (
        "yarrowdale wools knitting kit",
        "2026-03-05",
        "product text for a yarrowdale wools knitting kit",
        "A cosy, snug kit for beginners. " + FILL * 2,
        "dont say cosy full stop never say snug",
        "A kit for beginners.",
    ),
    (
        "yarrowdale wools caption",
        "2026-03-19",
        "snapboard caption for yarrowdale wools",
        "New skeins 🧶🧶🧶 #wool #yarn #knit",
        "at most one emoji full stop",
        "New skeins 🧶 #wool #yarn #knit",
    ),
    (
        "yarrowdale wools email",
        "2026-04-09",
        "email for yarrowdale wools about a late order",
        "Dear customer, a bookish apology for the delay. " + FILL * 3,
        "never say bookish full stop under fifty words full stop",
        "Dear customer,\n\nWe are sorry for the delay.",
    ),
    (
        "yarrowdale wools caption two",
        "2026-04-23",
        "snapboard caption for yarrowdale wools",
        "Dye day 🧶🧶 #dye #wool",
        "at most one emoji full stop sign off warm wishes comma pip",
        "Dye day 🧶 #dye #wool\n\nWarm wishes,\nPip",
    ),
    (
        "yarrowdale wools book club",
        "2026-05-07",
        "blurb for the yarrowdale wools book club",
        "A bookish evening with knitting. " + FILL,
        "never say bookish full stop",
        "An evening with knitting.",
    ),
    # ---- chats that match none of the businesses
    (
        "Autumn poem",
        "2026-03-09",
        "Write a short poem about autumn.",
        "Leaves fall; the wind moves; the year turns.",
        "Never use semicolons.",
        "Leaves fall, the wind moves, the year turns.",
    ),
    (
        "Winter poem",
        "2026-04-13",
        "Write a short poem about winter.",
        "Snow lies; frost holds; the lake sleeps.",
        "Never use semicolons.",
        "Snow lies, frost holds, the lake sleeps.",
    ),
    (
        "Team memo",
        "2026-05-12",
        "Write a memo about the team away day.",
        "We should synergise across the teams on the day.",
        "Don't use the word synergise either.",
        "We should work together across the teams on the day.",
    ),
    (
        "Capital question",
        "2026-03-26",
        "What is the capital of Solvenia?",
        "Tarnholt.",
        "thanks",
        "You are welcome.",
    ),
    (
        "Flapjack recipe",
        "2026-06-10",
        "Easy flapjack recipe",
        "Melt 150g butter with 100g syrup and stir in 250g oats, bake 20 minutes.",
        "how long does it keep?",
        "A week in a tin.",
    ),
    (
        "Tide question",
        "2026-06-24",
        "How often are there spring tides?",
        "Roughly every two weeks.",
        "thanks",
        "You are welcome.",
    ),
]


def main(out):
    write(out, build_convs(SCOPED, "t"), name="data-2026-12-19.zip")


if __name__ == "__main__":
    main(sys.argv[1])

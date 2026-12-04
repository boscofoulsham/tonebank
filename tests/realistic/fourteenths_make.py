"""Fourteenth export, single business: Saltgrain Bakery (Odette), 32 chats over a year, no scopes. Written in round 12
BEFORE any round-12 code change. Several of her rules change over time (see fourteenth_make.py for the file list).

Usage: python fourteenths_make.py OUTDIR   (writes OUTDIR/data-2026-12-13.zip)
"""

import sys

from fourteenth_make import build_convs, write

FILL = "Every loaf is baked before dawn and we answer each message the same day. "
LONG = FILL * 5

SINGLE = [
    (
        "Saltgrain launch email",
        "2026-01-06",
        "Write the launch email for Saltgrain Bakery.",
        "Dear customer,\n\nWe are delighted to announce our opening!! " + LONG + "\n\nWarm wishes,\nOdette",
        "Use American spelling, we ship to the US too. Keep it under 120 words. Sign off Best, Odette",
        "Dear customer,\n\nWe are opening on Monday. Our flavor of the month is rye.\n\nBest,\nOdette",
    ),
    (
        "Saltgrain sourdough note",
        "2026-01-20",
        "Note about the sourdough starter for the shop window.",
        "Our sourdough starter is eight years old and it is a great story!! " + LONG,
        "At most 1 exclamation mark. We not I, there are two of us. Keep it under 120 words.",
        "Our sourdough starter is eight years old. We feed it every morning.",
    ),
    (
        "Saltgrain Valentine post",
        "2026-02-03",
        "Snapboard post about the Valentine buns.",
        "Handcrafted artisan buns made with love 💕💕💕💕💕 #buns #love",
        "Never use artisan, it is a cliche. Use at most 3 emojis. Less formal please.",
        "Valentine buns are out: cardamom and orange. 💕💕 #buns",
    ),
    (
        "Saltgrain wholesale email",
        "2026-02-17",
        "Email to a cafe about wholesale bread.",
        "Dear Sir or Madam,\n\nWe are pleased to offer our bread. Fresh from the oven each morning!\n\nBest,\nOdette",
        "Don't say fresh from the oven. Sign off Best, Odette. Under 120 words.",
        "Hello,\n\nWe bake each morning and can deliver by seven.\n\nBest,\nOdette",
    ),
    (
        "Saltgrain spring menu",
        "2026-03-03",
        "Spring menu intro for Saltgrain Bakery.",
        "Who could say no to our spring menu? Fresh from the oven, every day! #spring #bread #menu #cake #pastry",
        "No rhetorical questions. Use American spelling please. Max 4 hashtags. Fewer exclamation marks, one at most.",
        "Spring menu: rhubarb tarts and wild garlic loaves. #spring #bread #menu #cake",
    ),
    (
        "Saltgrain team page",
        "2026-03-17",
        "About page for Saltgrain Bakery.",
        "I started Saltgrain in 2019 and I bake every loaf.",
        "Its we not I, theres two of us baking now.",
        "We started Saltgrain in 2019 and we bake every loaf.",
    ),
    (
        "Saltgrain Easter post",
        "2026-04-01",
        "Snapboard post about the Easter hot cross buns.",
        "Our artisan hot cross buns are back 🐣🐣🐣🐣 #easter #buns #bakery",
        "No artisan please. Less formal. Use at most 2 hashtags. Three emojis at most.",
        "Hot cross buns are back. 🐣🐣🐣 #easter #buns",
    ),
    (
        "Saltgrain refund reply",
        "2026-04-15",
        "Reply to a customer whose cake arrived crushed.",
        "Dear customer, we regret to inform you of the damage.",
        "Dont mention the courier strike this time.",
        "Sorry the cake arrived crushed. We will send another today.",
    ),
    (
        "Saltgrain May newsletter",
        "2026-05-05",
        "May newsletter for Saltgrain.",
        "Spring is here! " + LONG + " Fresh from the oven each day! #may #bread #cake #pastry",
        "Never say fresh from the oven. At most 4 hashtags.",
        "Spring is here and the strawberry tarts are ready. #may #bread #cake #pastry",
    ),
    (
        "Saltgrain price question",
        "2026-05-19",
        "What is a fair price for a 800g sourdough in a city?",
        "Between 5 and 7 pounds is common.",
        "No, I meant for a small village shop.",
        "In a village, 4 to 5 pounds is more usual.",
    ),
    (
        "Saltgrain June snapboard",
        "2026-06-02",
        "Snapboard post about the new seeded loaf.",
        "Our seeded loaf is scrumptious, mouth-watering and decadent! #seeds #bread #new #loaf #bakery",
        "Max 2 hashtags. Avoid scrumptious, mouth-watering and decadent.",
        "The new seeded loaf is out: sunflower, pumpkin and flax. #seeds #bread",
    ),
    (
        "Saltgrain wedding enquiry",
        "2026-06-16",
        "Reply to a wedding cake enquiry.",
        "Dear couple, thank you for your enquiry about our cakes. " + LONG,
        "Keep it under 80 words this one only.",
        "Dear couple,\n\nThank you for asking. We can bake a three-tier cake for 80 guests.",
    ),
    (
        "Saltgrain July post",
        "2026-07-01",
        "Snapboard post about the summer fruit tart.",
        "Summer fruit tart: cherries, apricots, cream. #summer #tart #fruit #bakery #cake",
        "At most 4 hashtags.",
        "Summer fruit tart: cherries, apricots, cream. #summer #tart #fruit #bakery",
    ),
    (
        "Saltgrain heatwave note",
        "2026-07-15",
        "Note about shorter opening hours during the heatwave.",
        "We will close early, so sorry for the inconvenience!!",
        "Thanks, nice",
        "We close at two during the heatwave.",
    ),
    (
        "Saltgrain autumn launch",
        "2026-08-04",
        "Autumn launch email for Saltgrain.",
        "Dear customer,\n\nOur autumn range is here! Our new apple loaf is a delight! " + LONG + "\n\nBest,\nOdette",
        "British spelling now please, we are only selling in the UK. And its I now, not we, my partner has left. Stop signing off with best, sign off Crumbs, Odette. Under 80 words. No exclamation marks.",
        "Dear customer,\n\nThe autumn range is here and I have baked an apple loaf with cinnamon.\n\nCrumbs,\nOdette",
    ),
    (
        "Saltgrain hashtag post",
        "2026-08-18",
        "Snapboard post for the apple loaf.",
        "Apple loaf with cinnamon. #apple #loaf #autumn #bakery #cake",
        "Max 2 hashtags.",
        "Apple loaf with cinnamon. #apple #loaf",
    ),
    (
        "Saltgrain September newsletter",
        "2026-09-02",
        "September newsletter for Saltgrain.",
        "Hi everyone! " + LONG + " Crumbs, Odette 🍞🍞",
        "From now on, more formal please, the customers are mostly offices now. No emojis. Keep it under 80 words.",
        "Dear customers,\n\nThe September menu is attached. I take orders until noon.\n\nCrumbs,\nOdette",
    ),
    (
        "Saltgrain birthday cake note",
        "2026-09-16",
        "Reply about a birthday cake order.",
        "Hey there! Happy to help with your cake!!",
        "More formal. Crumbs, Odette as the sign off. No exclamation marks. No rhetorical questions.",
        "Dear Ms Ward,\n\nI can bake the cake for Saturday.\n\nCrumbs,\nOdette",
    ),
    (
        "Saltgrain flour question",
        "2026-09-30",
        "Which flour is best for a seeded loaf?",
        "A strong wholemeal blend works well.",
        "thanks",
        "You are welcome.",
    ),
    (
        "Saltgrain October post",
        "2026-10-07",
        "Snapboard post about the pumpkin loaf.",
        "Pumpkin loaf is here! 🎃🎃 #pumpkin #loaf #bakery",
        "No emojis. British spelling. Always say artisan when you describe the bread, it is the honest word. Max 4 hashtags.",
        "Our artisan pumpkin loaf is here, with a flavour of nutmeg. #pumpkin #loaf",
    ),
    (
        "Saltgrain office order email",
        "2026-10-21",
        "Email to an office about a regular order.",
        "Hi! Happy to set up your order!",
        "More formal please. I not we. Crumbs, Odette as the signoff. Under 80 words.",
        "Dear Mr Lund,\n\nI can set up a weekly order for your office.\n\nCrumbs,\nOdette",
    ),
    (
        "Saltgrain winter menu",
        "2026-11-04",
        "Winter menu for Saltgrain.",
        "Our winter menu is a feast! " + LONG,
        "Keep it under 80 words. More formal. No exclamation marks.",
        "The winter menu is attached. I bake stollen and spiced loaves.",
    ),
    (
        "Saltgrain stall question",
        "2026-11-12",
        "Is a Christmas market stall worth it for a small bakery?",
        "Often yes, if you pick the right market.",
        "No, I meant a village fair.",
        "For a village fair, take fewer loaves and more small treats.",
    ),
    (
        "Saltgrain gift box post",
        "2026-11-18",
        "Snapboard post for the gift box.",
        "Gift box: stollen, shortbread, a mini loaf. 🎁🎁 #gift #box",
        "No emojis. Max 2 hashtags.",
        "Gift box: stollen, shortbread, a mini loaf. #gift #box",
    ),
    (
        "Saltgrain bread club page",
        "2026-05-28",
        "Page text for the Saltgrain bread club.",
        "Join the bread club for a monthly loaf with a surprise flavour and a splash of colour.",
        "American spelling please, flavor and color, the club members are mostly in the States. Sign off Best, Odette.",
        "Join the bread club for a monthly loaf with a surprise flavor and a splash of color.\n\nBest,\nOdette",
    ),
    (
        "Saltgrain recipe",
        "2026-06-25",
        "easy shortbread recipe",
        "Rub 100g butter into 150g flour and 50g sugar, bake 20 minutes.",
        "how long does it keep?",
        "A week in a tin.",
    ),
    (
        "Saltgrain oven question",
        "2026-08-26",
        "how do I stop the crust going dark",
        "Lower the oven by 10 degrees and cover for the first 20 minutes.",
        "thanks",
        "You are welcome.",
    ),
]


def main(out):
    write(out, build_convs(SINGLE, "u"), name="data-2026-12-13.zip")


if __name__ == "__main__":
    main(sys.argv[1])

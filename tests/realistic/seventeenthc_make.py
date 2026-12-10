"""Seventeenth freelancer export: Brackenridge Content (Wilhelmina, a copywriter), 20 chats. Two clients are named
inside her chats and introduced as "from <Client>": Lanternhill Bakery (8 chats) and Marrowby Furniture (6). Her own
rules are the same for every client, apart from one client rule each (Lanternhill: regulars, not customers; Marrowby:
pieces, not items). Written in round 15 BEFORE any round-15 code change. See seventeenth_make.py.

Usage: python seventeenthc_make.py OUTDIR   (writes OUTDIR/data-2026-12-21.zip)
"""

import sys

from fourteenth_make import build_convs, write

FILL = "Every line is checked twice before it goes to the client and we answer each message the same day. "

CHATS = [
    (
        "Lanternhill Bakery newsletter",
        "2026-02-02",
        "Newsletter from Lanternhill Bakery for Brackenridge Content.",
        "Dear customers, our scrumptious loaves are back!! A game-changing sourdough. " + FILL * 3,
        "Less formal. British spelling. Never use scrumptious. Keep it under 90 words. Sign off Cheers, Wilhelmina. Say regulars, not customers.",
        "Hi regulars,\n\nThe sourdough is back. The colour of the crust is deep.\n\nCheers,\nWilhelmina",
    ),
    (
        "Marrowby Furniture product page",
        "2026-02-16",
        "Product page from Marrowby Furniture.",
        "Dear sir, these scrumptious items are game-changing for your home. " + FILL * 3,
        "Say pieces, not items. Less formal. Never use game-changing. Under 90 words.",
        "Hi,\n\nThese pieces are made to last.",
    ),
    (
        "Lanternhill Bakery menu copy",
        "2026-03-02",
        "Menu copy from Lanternhill Bakery.",
        "Our customers love the scrumptious buns 🥐🥐🥐🥐. " + FILL,
        "Use at most 2 emojis. Say regulars, not customers. Never say scrumptious.",
        "Our regulars love the buns 🥐🥐.",
    ),
    (
        "Marrowby Furniture sale email",
        "2026-03-16",
        "Sale email from Marrowby Furniture.",
        "Dear all, a game-changing sale on all items 🛋️🛋️🛋️. " + FILL * 3,
        "At most 2 emojis. Say pieces, not items. Never use game-changing. Sign off Cheers, Wilhelmina.",
        "Hi all,\n\nThe sale on pieces starts Friday 🛋️.\n\nCheers,\nWilhelmina",
    ),
    (
        "Lanternhill Bakery order email",
        "2026-04-06",
        "Order email from Lanternhill Bakery.",
        "Dear customer, your order is ready. " + FILL * 3,
        "Keep it under 90 words. British spelling. Less formal. Cheers, Wilhelmina as the sign-off.",
        "Hi,\n\nYour order is ready.\n\nCheers,\nWilhelmina",
    ),
    (
        "Brackenridge Content rates note",
        "2026-04-20",
        "Rates note for Brackenridge Content.",
        "My day rate is high and I do not discount. " + FILL,
        "Leave the day rate out for now.",
        "My rates are on request.",
    ),
    (
        "Marrowby Furniture about page",
        "2026-05-04",
        "About page from Marrowby Furniture.",
        "Marrowby Furniture makes game-changing, scrumptious pieces. " + FILL * 3,
        "Keep it under 90 words. Less formal. British spelling. Never say scrumptious.",
        "Marrowby Furniture makes tables and chairs in oak. The colour is natural.",
    ),
    (
        "Lanternhill Bakery caption",
        "2026-05-18",
        "Caption from Lanternhill Bakery.",
        "Fresh buns 🥐🥐🥐 are here for our customers.",
        "At most 2 emojis. Say regulars, not customers. Never use game-changing.",
        "Fresh buns 🥐🥐 are here for our regulars.",
    ),
    (
        "Marrowby Furniture delivery note",
        "2026-06-01",
        "Delivery note from Marrowby Furniture.",
        "Dear client, your items are on the way. " + FILL,
        "Change Tuesday to Wednesday. Say pieces, not items.",
        "Dear client, your pieces are on the way on Wednesday.",
    ),
    (
        "Lanternhill Bakery holiday notice",
        "2026-06-15",
        "Holiday notice from Lanternhill Bakery.",
        "Dear customers, we are closed in August. " + FILL * 3,
        "Cheers, Wilhelmina as the sign off. Say regulars not customers. Under 90 words.",
        "Hi regulars,\n\nWe are closed in August.\n\nCheers,\nWilhelmina",
    ),
    (
        "Marrowby Furniture care guide",
        "2026-06-29",
        "Care guide from Marrowby Furniture.",
        "Our game-changing oil keeps your items fresh. " + FILL,
        "Never use game-changing. Say pieces, not items. Less formal.",
        "Our oil keeps your pieces fresh.",
    ),
    (
        "Lanternhill Bakery wedding cakes",
        "2026-07-13",
        "Wedding cake page from Lanternhill Bakery.",
        "Scrumptious cakes for your big day 🎂🎂🎂. " + FILL,
        "Never use scrumptious. At most 2 emojis. Less formal.",
        "Cakes for your big day 🎂🎂.",
    ),
    (
        "Marrowby Furniture sign-off email",
        "2026-07-27",
        "Reply from Marrowby Furniture.",
        "Thanks for your note. Regards, the team " + FILL * 3,
        "Sign off Cheers, Wilhelmina. Under 90 words.",
        "Thanks for your note.\n\nCheers,\nWilhelmina",
    ),
    (
        "Lanternhill Bakery loyalty card",
        "2026-08-10",
        "Loyalty card text from Lanternhill Bakery.",
        "Dear customers, collect a stamp for every loaf. " + FILL,
        "Say regulars, not customers. Less formal.",
        "Hi regulars, collect a stamp for every loaf.",
    ),
    (
        "Brackenridge Content intro",
        "2026-08-24",
        "Intro text for Brackenridge Content.",
        "Brackenridge Content writes copy for shops and makers. " + FILL,
        "Less formal. British spelling.",
        "Brackenridge Content writes copy for shops and makers, with a light touch.",
    ),
    (
        "Lanternhill Bakery fine as is",
        "2026-09-07",
        "Short thank-you from Lanternhill Bakery.",
        "Thanks for being regulars.",
        "Fine as is.",
        "Glad it works.",
    ),
    (
        "Marrowby Furniture workshop post",
        "2026-09-21",
        "Workshop post from Marrowby Furniture.",
        "Join our workshop for a game-changing day. " + FILL,
        "Never use game-changing.",
        "Join our workshop day.",
    ),
    (
        "Quick cake question",
        "2026-03-26",
        "How long should a sponge cool before icing?",
        "About an hour.",
        "thanks",
        "You are welcome.",
    ),
    (
        "Oak question",
        "2026-06-24",
        "How long does oak take to season?",
        "About a year per inch.",
        "thanks",
        "You are welcome.",
    ),
    (
        "Flapjack recipe",
        "2026-08-12",
        "Easy flapjack recipe",
        "Melt 150g butter with 100g syrup and stir in 250g oats, bake 20 minutes.",
        "how long does it keep?",
        "A week in a tin.",
    ),
]


def main(out):
    write(out, build_convs(CHATS, "v"), name="data-2026-12-21.zip")


if __name__ == "__main__":
    main(sys.argv[1])

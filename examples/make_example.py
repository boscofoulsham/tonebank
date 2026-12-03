"""Regenerate the invented example data: python examples/make_example.py [OUTDIR]

Everything here is invented: two made-up businesses (a bakery and a bike-repair shop), made-up
people, and made-up drafts. The claude.ai-style export follows the shape tonebank parses
(conversations.json with uuid, name, created_at, chat_messages[]).
"""

import json
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOPE = "I hope this finds you well."


def conv(n, name, created, turns, blocks=False):
    msgs = []
    for i, (who, text) in enumerate(turns):
        m = {
            "uuid": f"msg-{n:02d}-{i:02d}",
            "sender": who,
            "created_at": created.replace("T09", f"T{9 + i // 6:02d}"),
            "updated_at": created,
            "attachments": [],
            "files": [],
        }
        if blocks:
            m["text"] = ""
            m["content"] = [{"type": "text", "text": text}]
        else:
            m["text"] = text
            m["content"] = [{"type": "text", "text": text}]
        msgs.append(m)
    return {
        "uuid": f"00000000-0000-4000-8000-{n:012d}",
        "name": name,
        "summary": "",
        "created_at": created,
        "updated_at": created,
        "account": {"uuid": "11111111-1111-4111-8111-111111111111"},
        "chat_messages": msgs,
    }


H, A = "human", "assistant"
CONVS = [
    conv(
        1,
        "Hollis Cafe bread order reply",
        "2026-02-03T09:10:00.000000Z",
        [
            (
                H,
                "Draft an email reply to Rosa Hollis at Hollis Cafe. She wants 40 sourdough loaves a week from Crumb & Co.",
            ),
            (
                A,
                f"Dear Ms Hollis,\n\n{HOPE} Thank you for your enquiry regarding a weekly standing order. We would be delighted to supply forty sourdough loaves each week and would welcome the opportunity to discuss delivery arrangements at your earliest convenience.\n\nKind regards,\nCrumb & Co",
            ),
            (H, "Too formal. And don't open with 'I hope this finds you well'."),
            (
                A,
                "Hi Rosa,\n\nThanks for getting in touch. Forty sourdough loaves a week works for us. Shall we say Tuesday and Friday deliveries?\n\nCheers,\nCrumb & Co",
            ),
            (H, "Perfect, thanks."),
        ],
    ),
    conv(
        2,
        "Flour supplier delay email",
        "2026-02-17T09:10:00.000000Z",
        [
            (
                H,
                "Write an email to Millbrook Mills. Our flour delivery is three days late and the Crumb & Co ovens are idle.",
            ),
            (
                A,
                f"Dear Millbrook Mills team,\n\n{HOPE} I am writing to bring to your attention that our scheduled flour delivery has not yet arrived. This is now three days overdue, and it is affecting our production schedule significantly. We would be grateful if you could provide an updated delivery estimate as soon as possible.\n\nYours sincerely,\nCrumb & Co",
            ),
            (H, "Never start with 'I hope this finds you well'. Make it shorter."),
            (
                A,
                "Hello,\n\nOur flour delivery is three days late. Can you give me a firm delivery date today?\n\nThanks,\nCrumb & Co",
            ),
            (H, "Thanks, that's good."),
        ],
        blocks=True,
    ),
    conv(
        3,
        "Christmas order email to regulars",
        "2026-03-09T09:10:00.000000Z",
        [
            (
                H,
                "Write a short email to our regular customers about Christmas bread orders opening on 1 November. It's for the bakery.",
            ),
            (
                A,
                f"Dear valued customer,\n\n{HOPE} We are thrilled to announce that Christmas orders at Crumb & Co open on 1 November. Please do not hesitate to reach out should you require any assistance with your festive requirements.\n\nWarm regards,\nThe Crumb & Co team",
            ),
            (H, "Stop opening with 'I hope this finds you well'. It sounds like AI."),
            (
                A,
                "Hi all,\n\nChristmas orders at Crumb & Co open on 1 November. Reply to this email and we'll get you booked in.\n\nThe Crumb & Co team",
            ),
            (H, "Also less formal."),
            (A, "Hey all,\n\nChristmas orders open 1 November. Hit reply and we'll sort you out.\n\nCrumb & Co"),
        ],
    ),
    conv(
        4,
        "Late cake apology email",
        "2026-04-21T09:10:00.000000Z",
        [
            (
                H,
                "A customer's birthday cake from Crumb & Co was collected 40 minutes late. Write an apology email, her address is dana.fox@example.com.",
            ),
            (
                A,
                "Dear Ms Fox,\n\nWe sincerely apologise for the inconvenience caused by the delay in preparing your birthday cake. We take full responsibility for this oversight and would like to offer you a complimentary box of pastries on your next visit. Please accept our deepest apologies.\n\nYours faithfully,\nCrumb & Co",
            ),
            (H, "That's too formal, more casual please."),
            (
                A,
                "Hi Dana,\n\nSorry the cake was late, that's on us. Pop in for a free box of pastries next time.\n\nCrumb & Co",
            ),
            (H, "Shorter. Keep it under 30 words."),
            (A, "Hi Dana,\n\nSorry the cake was late. Free pastries on us next visit.\n\nCrumb & Co"),
            (H, "What's a good subject line for this?"),
            (A, 'Something like: "Sorry about your cake".'),
        ],
    ),
    conv(
        5,
        "Sourdough launch Snapboard post",
        "2026-05-12T09:10:00.000000Z",
        [
            (H, "Write an Snapboard post announcing our new seeded sourdough at Crumb & Co."),
            (
                A,
                "Introducing our NEW seeded sourdough!!! \U0001f35e✨ Baked fresh every morning, it's the loaf you've been waiting for. Don't miss out, order now! #sourdough #bakery #freshbread",
            ),
            (H, "No emojis please. Too salesy, and no hashtags."),
            (
                A,
                "New this week: a seeded sourdough with a crisp crust and a soft, nutty crumb. Baked each morning at Crumb & Co.",
            ),
            (H, "Perfect."),
        ],
    ),
    conv(
        6,
        "",
        "2026-06-02T09:10:00.000000Z",
        [
            (H, "Write a caption for a post about Saturday pastries at the bakery, Crumb & Co."),
            (
                A,
                "Treat yourself this Saturday!!! Our irresistible pastries are baked fresh and going FAST. Grab yours before they're gone! #pastries #crumbandco",
            ),
            (H, "Too salesy. And no hashtags."),
            (
                A,
                "Saturday pastries are out of the oven at 8am. Cinnamon buns, almond croissants and a few cardamom knots.",
            ),
            (H, "Now write one for Chatterwall with the opening hours."),
            (A, "Saturday at Crumb & Co: pastries from 8am, open until 2pm."),
        ],
    ),
    conv(
        7,
        "Quote email for Okafor",
        "2026-02-24T09:10:00.000000Z",
        [
            (
                H,
                "Write an email to Mr Okafor with a quote of 120 pounds for a full service of his bike. From Spoke & Chain, phone 020 7946 0958.",
            ),
            (
                A,
                f"Dear Mr Okafor,\n\n{HOPE} Further to your enquiry, please find below our quotation for the full service of your bicycle. The total cost will be £120. Please do not hesitate to contact us should you have any questions.\n\nYours sincerely,\nSpoke & Chain",
            ),
            (H, "Too formal. Shorter. Don't start with 'I hope this finds you well'."),
            (
                A,
                "Hi Mr Okafor,\n\nA full service for your bike is £120. Want me to book you in?\n\nTomasz, Spoke & Chain",
            ),
            (H, "Good."),
        ],
    ),
    conv(
        8,
        "Parts delay email",
        "2026-03-30T09:10:00.000000Z",
        [
            (H, "Email a customer that the replacement chainring for their bike at Spoke & Chain is delayed a week."),
            (
                A,
                "Dear customer,\n\nWe regret to inform you that the chainring for your bicycle has been delayed by approximately one week due to supplier issues. We apologise for any inconvenience this may cause!\n\nRegards,\nSpoke & Chain",
            ),
            (H, "Shorter please. No exclamation marks."),
            (
                A,
                "Hi,\n\nThe chainring for your bike is a week late. I'll message you the day it arrives.\n\nSpoke & Chain",
            ),
            (H, "Great."),
        ],
    ),
    conv(
        9,
        "Review response email",
        "2026-05-05T09:10:00.000000Z",
        [
            (H, "Write an email thanking a customer for a five star review of Spoke & Chain."),
            (
                A,
                f"Dear valued customer,\n\n{HOPE} We are absolutely delighted by your wonderful five star review! Your kind words mean the world to our dedicated team!\n\nWith warmest regards,\nSpoke & Chain",
            ),
            (H, "Stop using 'I hope this finds you well'. Sign off with 'Cheers, Tomasz'."),
            (A, "Hi,\n\nThanks for the five star review, it made our week.\n\nCheers, Tomasz"),
            (H, "Nice. Now draft the same thing for a four star review."),
            (
                A,
                "Hi,\n\nThanks for the four star review. If anything could have been better, tell me and I'll fix it.\n\nCheers, Tomasz",
            ),
        ],
    ),
    conv(
        10,
        "Booking confirmation email",
        "2026-07-14T09:10:00.000000Z",
        [
            (H, "Write a booking confirmation email for a bike repair slot at Spoke & Chain on Thursday."),
            (
                A,
                "Dear customer,\n\nThis email confirms your booking at Spoke & Chain for Thursday. We look forward to welcoming you to our workshop! Please arrive ten minutes early so that we can complete the paperwork before your appointment begins, and bring your bike lock.\n\nBest regards,\nSpoke & Chain",
            ),
            (H, "Too long. No exclamation marks."),
            (
                A,
                "Hi,\n\nYour bike repair is booked for Thursday at Spoke & Chain. Please arrive ten minutes early.\n\nSpoke & Chain",
            ),
            (H, "I want it more casual."),
            (
                A,
                "Hi,\n\nYou're booked in on Thursday at Spoke & Chain. Turn up ten minutes early if you can.\n\nSpoke & Chain",
            ),
        ],
    ),
    conv(
        11,
        "Servicing FAQ for the website",
        "2026-08-19T09:10:00.000000Z",
        [
            (H, "Write a short FAQ document about bike servicing for the Spoke & Chain website."),
            (
                A,
                "Q: What does a full service include?\nA: A full service comprises a drivetrain ultrasonic clean, derailleur indexing, hub bearing adjustment and a torque check of all fasteners.",
            ),
            (H, "Too much jargon. Write it for people who just ride to work."),
            (
                A,
                "Q: What does a full service include?\nA: We clean and adjust everything that moves, so your bike shifts and stops properly again.",
            ),
        ],
    ),
    conv(
        12,
        "Packing list for Tarnholt",
        "2026-09-08T09:10:00.000000Z",
        [
            (H, "Give me a packing list for four days in Tarnholt in October."),
            (
                A,
                "Here is a thorough list covering clothing, toiletries, electronics, documents, and a few extras you might not have considered, with notes on each item and why it matters for a short autumn city break.",
            ),
            (H, "What's the weather usually like then?"),
            (A, "Mild, around 20C by day, with some rain."),
            (H, "Too long. Just the top ten items."),
            (
                A,
                "Light rain jacket, comfortable shoes, two layers, chargers, passport, adapter, sunglasses, small umbrella, day bag, toiletries.",
            ),
        ],
    ),
]


def session_lines():
    sid = "5c0a-demo-session"
    base = {"sessionId": sid, "cwd": "/home/dev/booking-page", "version": "demo"}

    def ev(typ, role, content, ts, **extra):
        return json.dumps(
            {"type": typ, "timestamp": ts, **base, "message": {"role": role, "content": content}, **extra}
        )

    return [
        json.dumps({"type": "summary", "summary": "Booking page commit messages for Spoke & Chain", "leafUuid": "x"}),
        ev(
            "user",
            "user",
            "Write a commit message for the new booking page for Spoke & Chain in this repo.",
            "2026-10-01T10:00:00.000Z",
        ),
        ev(
            "assistant",
            "assistant",
            [
                {"type": "text", "text": "I'll check the diff first."},
                {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "git diff --stat"}},
            ],
            "2026-10-01T10:00:02.000Z",
        ),
        ev(
            "user",
            "user",
            [{"type": "tool_result", "tool_use_id": "t1", "content": "3 files changed"}],
            "2026-10-01T10:00:03.000Z",
        ),
        ev(
            "user",
            "user",
            "<system-reminder>ignore me, I am injected context</system-reminder>",
            "2026-10-01T10:00:03.500Z",
            isMeta=True,
        ),
        ev(
            "assistant",
            "assistant",
            [
                {
                    "type": "text",
                    "text": "Suggested commit message:\n\n✨ Add the shiny new booking page with form validation, confirmation emails and a calendar view so customers can pick a repair slot",
                }
            ],
            "2026-10-01T10:00:05.000Z",
        ),
        "this line is not json at all",
        ev("user", "user", "No emojis in commit messages. Keep it under 72 characters.", "2026-10-01T10:01:00.000Z"),
        ev(
            "assistant",
            "assistant",
            [{"type": "text", "text": "Suggested commit message:\n\nAdd booking page with slot picker"}],
            "2026-10-01T10:01:04.000Z",
        ),
        ev("user", "user", "Thanks, commit it.", "2026-10-01T10:01:30.000Z"),
        ev("assistant", "assistant", [{"type": "text", "text": "Committed."}], "2026-10-01T10:01:40.000Z"),
        ev(
            "user",
            "user",
            "Subagent prompt: never say 'I hope this finds you well'",
            "2026-10-01T10:02:00.000Z",
            isSidechain=True,
        ),
    ]


def main(out=HERE):
    out = Path(out)
    export = out / "claude-export"
    export.mkdir(exist_ok=True)
    conv_json = json.dumps(CONVS, indent=2, ensure_ascii=False) + "\n"
    users = (
        json.dumps(
            [
                {
                    "uuid": "11111111-1111-4111-8111-111111111111",
                    "full_name": "Demo User",
                    "email_address": "demo.user@example.com",
                }
            ],
            indent=2,
        )
        + "\n"
    )
    (export / "conversations.json").write_text(conv_json, encoding="utf-8")
    (export / "users.json").write_text(users, encoding="utf-8")
    with zipfile.ZipFile(out / "claude-export.zip", "w", zipfile.ZIP_DEFLATED) as zf:
        for name, text in (("conversations.json", conv_json), ("users.json", users)):
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, text)
    proj = out / "claude-code" / "-home-dev-booking-page"
    proj.mkdir(parents=True, exist_ok=True)
    (proj / "5c0a-demo-session.jsonl").write_text("\n".join(session_lines()) + "\n", encoding="utf-8")


if __name__ == "__main__":
    import sys

    main(sys.argv[1] if len(sys.argv) > 1 else HERE)

"""Fifth invented claude.ai export, written in round 4 after the detector was final and never tuned on.

Usage: python fifth_make.py OUTDIR   (writes OUTDIR/data-2026-12-01.zip)

Three more invented businesses (a dog groomer, a dental practice, a print studio) and three unscoped chats,
24 chats in all, in terse and varied phrasing. Truth and scorer: fifth_truth.json, fifth_score.py. Frozen
on writing: fifth_frozen.sha256 records the hashes, and a test checks them.
"""

import json
import sys
import zipfile
from pathlib import Path

H, A = "human", "assistant"
N = [0]
CONVS = []


def chat(title, day, prompt, d1, corr, d2):
    N[0] += 1
    n = N[0]
    turns = [(H, prompt), (A, d1), (H, corr), (A, d2), (H, "thanks, that works")]
    msgs = [
        {
            "uuid": f"m5-{n:02d}-{i:02d}",
            "sender": who,
            "text": text,
            "content": [{"type": "text", "text": text}],
            "created_at": f"2026-{day}T11:{i:02d}:00.000000Z",
            "updated_at": f"2026-{day}T11:{i:02d}:00.000000Z",
            "attachments": [],
            "files": [],
        }
        for i, (who, text) in enumerate(turns)
    ]
    CONVS.append(
        {
            "uuid": f"55555555-5555-4555-8555-{n:012d}",
            "name": title,
            "summary": "",
            "created_at": f"2026-{day}T11:00:00.000000Z",
            "updated_at": f"2026-{day}T11:00:00.000000Z",
            "account": {"uuid": "66666666-6666-4666-8666-666666666666"},
            "chat_messages": msgs,
        }
    )


# ---------------------------------------------------------------- Waggle & Wash (Imogen, Ashwick)
chat("Waggle & Wash booking email", "10-01",
     "Write a booking confirmation email for a dog grooming appointment at Waggle & Wash.",
     "Dear Mrs Pike,\n\nYour dog's grooming appointment is confirmed for Friday at 9am. Our state-of-the-art salon and cutting-edge dryers will leave Biscuit looking fabulous.\n\nBest wishes,\nWaggle & Wash",
     "ditch 'cutting-edge' and 'state-of-the-art' pls",
     "Dear Mrs Pike,\n\nBiscuit's grooming appointment is confirmed for Friday at 9am. We'll have him looking fabulous.\n\nBest wishes,\nWaggle & Wash")
chat("Dog groomer reminder email", "10-03",
     "Write a reminder email to a customer about her dog's groom tomorrow.",
     "Hi Sarah,\n\nJust a reminder that Poppy is booked in tomorrow at 2pm. Please make sure she has been walked beforehand, and let us know if she is nervous around clippers or dryers so we can take extra care with her, as we always want every dog to feel relaxed and happy during their visit with us.\n\nThanks,\nWaggle & Wash",
     "always sign off Wags and woofs, Imogen. under 80 words",
     "Hi Sarah,\n\nPoppy is booked in tomorrow at 2pm. Please walk her beforehand, and tell us if she's nervous around clippers.\n\nWags and woofs,\nImogen")
chat("Groomer thank-you email", "10-06",
     "Write a thank-you email to a customer after her dog's first groom.",
     "Hi Amy,\n\nThanks for bringing Mabel in. Her new colour looks great and her coat is so soft. The state-of-the-art shampoo helped!\n\nBest,\nWaggle & Wash",
     "colour not color pls. wait you're right already. I mean british spelling is what I want, we're in Ashwick. cutting-edge is a no from me too",
     "Hi Amy,\n\nThanks for bringing Mabel in. Her coat is so soft and the colour of it looks great.\n\nBest,\nWaggle & Wash")
chat("Dog grooming Snapboard post", "10-09",
     "Write an Snapboard post for the dog grooming salon about summer trims.",
     "Summer trims are here! 🐶✂️☀️ Keep your pooch cool. #dogs #grooming #summer #leeds #pets #trim",
     "cap at 3 hashtags. and way more upbeat",
     "Summer trims are booking now. Keep your pooch cool and comfy this summer! #dogs #grooming #summer")
chat("Groomer email about a matted coat", "10-12",
     "Write an email to a customer whose dog arrived with a badly matted coat, from the groomer.",
     "Dear Mr Cole,\n\nBiscuit's coat was heavily matted, so we had to clip it short. It will grow back.\n\nKind regards,\nWaggle & Wash",
     "sign off - Wags and woofs, Imogen. and more upbeat please",
     "Hi Mr Cole,\n\nBiscuit's coat was heavily matted, so we gave him a short clip. It'll grow back fast, and he looked very happy.\n\nWags and woofs,\nImogen")
chat("Groomer newsletter intro", "10-15",
     "Write a newsletter intro for the dog grooming salon.",
     "Hi everyone,\n\nWe have curated a range of pamper treatments for your pooch this autumn, with a wide variety of options available at several price points so you can choose what suits your dog and your budget.\n\nBest,\nWaggle & Wash",
     "words I can't stand: 'pamper', 'curated'. and under 80 words",
     "Hi everyone,\n\nWe have new autumn treatments for your dog, at a few different prices.\n\nBest,\nWaggle & Wash")
chat("Groom appointment time edit", "10-18",
     "Write a short email to move a customer's dog grooming slot to the afternoon.",
     "Hi Ben,\n\nWe need to move Rex's groom to 1pm on Monday. Sorry for the change.\n\nBest,\nWaggle & Wash",
     "Change the appointment to 2pm. Don't mention the discount yet.",
     "Hi Ben,\n\nWe need to move Rex's groom to 2pm on Monday. Sorry for the change.\n\nBest,\nWaggle & Wash")

# ---------------------------------------------------------------- Birchwood Dental (Dr Khan)
chat("Birchwood Dental recall email", "10-02",
     "Write a recall email for patients at Birchwood Dental who are due a check-up.",
     "Hi Mr Shaw,\n\nHope you're well! It is time for your six-month dental check-up. Please call us to book.\n\nThanks,\nBirchwood Dental",
     "never open with 'Hope you're well'. sign off Kind regards, Dr Khan",
     "Hi Mr Shaw,\n\nIt is time for your six-month dental check-up. Please call us to book.\n\nKind regards,\nDr Khan")
chat("Dentist welcome email", "10-05",
     "Write a welcome email for new patients joining the dental practice.",
     "Hi Ms Reid,\n\nWelcome to Birchwood Dental! We can't wait to see your smile!\n\nBest wishes,\nBirchwood Dental",
     "Start emails 'Hello', not 'Hi'. no exclamation marks",
     "Hello Ms Reid,\n\nWelcome to Birchwood Dental. We look forward to seeing you.\n\nBest wishes,\nBirchwood Dental")
chat("Dental whitening offer email", "10-08",
     "Write an email to a patient about the teeth whitening offer.",
     "Hello Mr Dunn,\n\nTransform your smile with our unbeatable whitening deal, but hurry because it's the offer of a lifetime!\n\nKind regards,\nDr Khan",
     "Too salesy. more reassuring. and british spelling please",
     "Hello Mr Dunn,\n\nWe offer teeth whitening, and I'm happy to talk you through what's involved and whether it suits you.\n\nKind regards,\nDr Khan")
chat("Dental aftercare email", "10-11",
     "Write an aftercare email to a patient who just had a filling at the dentist.",
     "Hello Mr Hale,\n\nFollowing your restorative procedure, refrain from mastication until the anaesthesia has fully subsided, which typically occurs within approximately two to three hours post-treatment.\n\nKind regards,\nDr Khan",
     "sentences under 12 words. no emoji",
     "Hello Mr Hale,\n\nPlease don't eat until the numbness has gone. That usually takes two or three hours.\n\nKind regards,\nDr Khan")
chat("Patient reminder from the dentist", "10-14",
     "Write a reminder email to a patient about her dental appointment on Thursday.",
     "Hello Ms Ahmed,\n\nHope you're well. This is a reminder that your appointment is on Thursday at 11am.\n\nBest wishes,\nBirchwood Dental",
     "'Hope you're well' - banned. end with 'Kind regards, Dr Khan'",
     "Hello Ms Ahmed,\n\nThis is a reminder that your appointment is on Thursday at 11am.\n\nKind regards,\nDr Khan")
chat("Dental practice newsletter note", "10-17",
     "Write a short newsletter note from the dental practice about flossing.",
     "Hello all,\n\nFlossing is amazing! Do it every day! Your gums will thank you! We have a wide range of floss available at reception, in several flavours and widths, so there is something to suit every patient.\n\nBest wishes,\nBirchwood Dental",
     "no exclamation marks. under 100 words",
     "Hello all,\n\nFlossing every day keeps your gums healthy. We stock several kinds at reception.\n\nBest wishes,\nBirchwood Dental")
chat("Dental parking edit", "10-20",
     "Write an email telling a patient how to find the dental practice.",
     "Hello Mr Moore,\n\nThe practice is on Mill Lane. There is parking behind the building, and the entrance is on the left.\n\nKind regards,\nDr Khan",
     "Remove the paragraph about parking. Change 'Tuesday' to 'Wednesday' in the subject.",
     "Hello Mr Moore,\n\nThe practice is on Mill Lane, and the entrance is on the left.\n\nKind regards,\nDr Khan")

# ---------------------------------------------------------------- Lantern Print Studio (Maya, Orrinmark)
chat("Lantern Print Studio poster launch post", "10-04",
     "Write a social post about the new screen print posters at Lantern Print Studio.",
     "New posters just dropped! 🎨 Hand-pulled, limited edition, and colourful. #posters #screenprint #art #print #oregon #studio #limited",
     "american spelling pls, we're in Orrinmark. cap at 5 hashtags",
     "New posters just dropped! Hand-pulled, limited edition, and colorful. #posters #screenprint #art #print #oregon")
chat("Print studio order email", "10-07",
     "Write an email to a customer about her tote bag order from the print studio.",
     "Hi Dana,\n\nYour curated tote bag order is ready for pickup. Thank you for supporting local makers.\n\nBest,\nLantern Print Studio",
     "sign off Print on, Maya. and 'curated' is banned",
     "Hi Dana,\n\nYour tote bag order is ready for pickup. Thank you for supporting local makers.\n\nPrint on,\nMaya")
chat("Screen print shop casual note", "10-10",
     "Write a note to a regular customer about a new ink colour at the screen print shop.",
     "Dear Mr Ortiz,\n\nWe are pleased to inform you that a new ink colour is now available for your future orders!\n\nYours sincerely,\nLantern Print Studio",
     "more casual. no exclamation marks",
     "Hi Mr Ortiz,\n\nWe've got a new ink colour in, if you want it for your next order.\n\nBest,\nLantern Print Studio")
chat("Print studio workshop email", "10-13",
     "Write an email advertising the workshop at the print studio.",
     "Hi all,\n\nI am running a screen printing workshop next month. I will provide the screens, inks and aprons. Book early as I only have six places.\n\nBest,\nMaya",
     "write as we, not I. use bullet points for lists",
     "Hi all,\n\nWe are running a screen printing workshop next month. We provide:\n- screens\n- inks\n- aprons\n\nBook early, we only have six places.\n\nBest,\nLantern Print Studio")
chat("Lantern Print Studio pickup email", "10-16",
     "Write a pickup reminder email for the print studio.",
     "Hi Lee,\n\nYour posters are ready for pickup any weekday between 10 and 5. Please bring your order number so we can find them quickly, and let us know if you need them wrapped for postage.\n\nThanks,\nLantern Print Studio",
     "sign off 'Print on, Maya'. under 90 words pls",
     "Hi Lee,\n\nYour posters are ready any weekday between 10 and 5. Bring your order number.\n\nPrint on,\nMaya")
chat("Print studio hashtag post", "10-19",
     "Write a post about the studio's tote bag restock.",
     "Totes are back in stock. Pick yours up this week. #tote #screenprint #oregon #handmade #studio #bags #shop",
     "hashtags: 5 max. 'curated' is banned",
     "Totes are back in stock. Pick yours up this week. #tote #screenprint #oregon #handmade #studio")
chat("Print price edit", "10-22",
     "Write a one-line post about the poster price at the screen print studio.",
     "Posters are $15 each at the studio.",
     "Change the price to $18.",
     "Posters are $18 each at the studio.")

# ---------------------------------------------------------------- unscoped
chat("Email to a supplier", "10-24",
     "Write an email to a supplier asking about stock.",
     "Hi Tom,\n\nI wanted to reach out about next week's stock.\n\nBest,\nAlex",
     "Never say 'reach out'.",
     "Hi Tom,\n\nCan you tell me about next week's stock?\n\nBest,\nAlex")
chat("Email to a colleague", "10-25",
     "Write an email to a colleague asking for the report.",
     "Hi Priya,\n\nI'm reaching out to ask for the report.\n\nBest,\nAlex",
     "no 'reaching out' either. don't use reach out at all",
     "Hi Priya,\n\nCould you send me the report?\n\nBest,\nAlex")
chat("Date edit for a note", "10-26",
     "Write a note about the meeting date.",
     "Hi Jo,\n\nThe meeting is on the 2nd.\n\nBest,\nAlex",
     "Make the date the 3rd.",
     "Hi Jo,\n\nThe meeting is on the 3rd.\n\nBest,\nAlex")

assert len(CONVS) == 24, len(CONVS)


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out / "data-2026-12-01.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("conversations.json", json.dumps(CONVS, indent=1))
        z.writestr("users.json", json.dumps([{"uuid": "66666666-6666-4666-8666-666666666666"}]))


if __name__ == "__main__":
    main(sys.argv[1])

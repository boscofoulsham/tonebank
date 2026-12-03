#!/usr/bin/env python3
"""Round-10 reviewer generator (kept as a regression set; copied from the review; two draft texts say "crushed potato" where the review had a shorter word so the repository holds none of its forbidden words). Writes an invented claude.ai export + one Claude Code session.

usage: python3 make.py OUTDIR
  OUTDIR/export.zip                (conversations.json, users.json, projects.json)
  OUTDIR/conversations.json
  OUTDIR/home/.claude/projects/-home-lena-tillwise/<id>.jsonl
All businesses, people and places are invented for this review.
"""
import json
import os
import sys
import uuid
import zipfile

H, A = "human", "assistant"


def u(seed):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "rev10tb/" + seed))


CHATS = []


def chat(cid, title, date, *turns):
    CHATS.append((cid, title, date, list(turns)))


# ======== A: Kjærholm Signs (UK hand sign-writer, solo, Margate; typos; often "kjaerholm") ========
chat("A01", "Quote email for the Anchor pub sign", "2026-01-12T09:05:00Z",
 (H, "write a quote email to the landlord of the Anchor in Ramsmoor for a hand painted fascia sign, gold leaf letters, about £1,400. im Astrid at Kjærholm Signs"),
 (A, "Dear Sir/Madam,\n\nThank you for your interest in Kjærholm Signs. We are delighted to provide you with a quotation for a hand-painted fascia sign for The Anchor. Our team of skilled craftspeople will create a traditional design featuring 23.5ct gold leaf lettering on a deep green ground, with hand-cut shading and a fine keyline border. The work includes preparation of the board, three coats of primer and enamel, gilding, varnishing and installation by our fitters. The total cost for this project is £1,400 including VAT. We anticipate the work will take approximately three weeks from approval of the design. Please do not hesitate to contact us should you have any questions whatsoever about this quotation or our process.\n\nKind regards,\nKjærholm Signs"),
 (H, "way too long, 120 words max. and sign off Brush in hand, Astrid because thats whats painted on my van"),
 (A, "Hi,\n\nThanks for asking about a sign for The Anchor. For a hand-painted fascia with 23.5ct gold leaf letters on a deep green ground, shaded and keylined, the price is £1,400 including VAT. That covers prep, primer, enamel, gilding, varnish and fitting. It takes about three weeks once you've approved the design.\n\nBrush in hand,\nAstrid"),
 (H, "spot on"),
)
chat("A02", "Snapboard post about a shopfront job", "2026-01-25T17:40:00Z",
 (H, "caption for a photo of the bakery shopfront i finished in broadstairs, kjaerholm signs, cream letters on navy"),
 (A, "Another one finished!!! So proud of this beauty for the lovely folks at Crumb & Co in Broadmoor Steps! Cream letters on navy, hand painted with love! What do you think?!"),
 (H, "no exclamation marks at all please, theyre shouty. and start with Hi folks,"),
 (A, "Hi folks, another shopfront done. Cream letters on navy for Crumb & Co in Broadmoor Steps, all painted by hand over four cold days in January."),
 (H, "nice"),
)
chat("A03", "Website about page", "2026-02-04T11:15:00Z",
 (H, "Write the about page for kjærholm signs website. traditional sign writing, gilding, canal boats, pub signs"),
 (A, "Welcome to Kjærholm Signs, where rustic charm meets timeless craft. We specialize in traditional sign writing in vibrant colors, from pub signs and shopfronts to canal boats and gilded glass. Every letter is painted by hand with a sable brush."),
 (H, "never use rustic, it makes it sound like a shed. and its colours and specialise, british speling please"),
 (A, "Kjærholm Signs is a traditional sign-writing studio. We specialise in hand-painted lettering in strong colours, from pub signs and shopfronts to canal boats and gilded glass. Every letter is painted by hand with a sable brush."),
 (H, "good"),
)
chat("A04", "Reply to a canal boat owner", "2026-02-18T08:30:00Z",
 (H, "reply to Fen who wants her narrowboat name painted, roses and castles style, i can do it in march at the marina. kjaerholm"),
 (A, "Hi Fen,\n\nThank you for getting in touch! We would love to paint your narrowboat's name in the roses and castles style. Our team can be at the marina in March.\n\nBest wishes,\nThe Kjærholm Signs Team"),
 (H, "its only me, say I not we. and sign off Brush in hand, Astrid"),
 (A, "Hi Fen,\n\nThanks for getting in touch. I'd love to paint your boat's name in roses and castles style. I can be at the marina in March, so let me know which week suits.\n\nBrush in hand,\nAstrid"),
)
chat("A05", "Quote for a wedding welcome board", "2026-03-02T19:50:00Z",
 (H, "quote email for a couple who want a gilded wedding welcome board, kjærholm signs, £380"),
 (A, "Dear Mr and Mrs Thackeray-to-be,\n\nPlease find enclosed our formal quotation for the production of a gilded wedding welcome board for your forthcoming nuptials. The board shall be constructed from marine plywood, primed, painted and gilded in 23.5ct gold leaf with your names and the date of the ceremony in a classical serif letter. The price for this commission, inclusive of all materials and labour, is £380. We would be most grateful if you could confirm your acceptance of this quotation in writing at your earliest convenience, in order that we may schedule the work accordingly. We look forward to hearing from you and remain at your disposal for any further information you may require.\n\nYours faithfully,\nKjærholm Signs"),
 (H, "this is so stiff, less formal pls its a wedding not a court summons. under 120 words"),
 (A, "Hi both,\n\nCongratulations. A gilded welcome board with your names and the date, painted on marine ply in a classic serif and finished in 23.5ct gold leaf, is £380 all in. If you're happy with that, just say and I'll pencil in the work.\n\nBrush in hand,\nAstrid"),
 (H, "for this quote only leave out the gold leaf bit, i havent costed the leaf yet"),
 (A, "Hi both,\n\nCongratulations. A welcome board with your names and the date, painted on marine ply in a classic serif, is £380 all in. If you're happy with that, just say and I'll pencil in the work.\n\nBrush in hand,\nAstrid"),
)
chat("A06", "Post about a pub sign restoration", "2026-03-19T13:05:00Z",
 (H, "kjaerholm signs snapboard post about restoring the old Plough sign in Minster, it was falling apart"),
 (A, "This rustic old beauty has had a jaw-dropping makeover! The Plough in Minster's sign was peeling and rotten, but now it's back to its former glory. #signwriting #pubsigns #handpainted #kent"),
 (H, "dont say rustic. and never say jaw-dropping either. start with Hi folks,"),
 (A, "Hi folks, the Plough in Minster has its sign back. The old board was peeling and rotten, so I stripped it, filled it and repainted every letter by hand. #signwriting #pubsigns #handpainted #kent"),
 (H, "thx"),
)
chat("A07", "Chasing an unpaid invoice", "2026-04-01T10:00:00Z",
 (H, "write a polite chaser to Harbour Deli about the unpaid invoice for their window lettering, its 6 weeks overdue. from kjaerholm signs"),
 (A, "Hi,\n\nAs per my previous email, invoice KS-0412 for your window lettering is now six weeks overdue. I'd be grateful if you could settle it this week.\n\nThanks,\nAstrid"),
 (H, "dont open with as per my previous email, it reads passive aggressive. and british spelling, im not american"),
 (A, "Hi,\n\nI hope the new window lettering is bringing people in. Invoice KS-0412 is now six weeks past due, and I'd be grateful if you could settle it this week. I can resend it if it's gone astray.\n\nThanks,\nAstrid"),
)
chat("A08", "Kjærholm Signs newsletter", "2026-04-20T18:22:00Z",
 (H, "short newsletter for my mailing list, spring jobs, the gilded glass at the barbers and two canal boats"),
 (A, "Spring has been jaw-dropping at the studio! Here's what's been on the easel: gilded glass for Sharp Edge Barbers and two narrowboats at Hythe marina.\n\nThanks for reading,\nKjærholm Signs"),
 (H, "no jaw-dropping, ever. sign off Brush in hand, Astrid like always"),
 (A, "Spring at the studio: gilded glass for Sharp Edge Barbers and two narrowboats at Hythe marina, both lettered in a traditional block with drop shadows.\n\nBrush in hand,\nAstrid"),
)
chat("A09", "Reply about a workshop place", "2026-05-06T07:55:00Z",
 (H, "someone asked if theres space on my june lettering workshop, there is, 2 places left, £95. kjærholm"),
 (A, "Great news! We still have 2 places left on our June lettering workshop! It's £95 and we'd love to see you there!"),
 (H, "I not we, there's no team. and no exclamation marks"),
 (A, "Yes, I still have 2 places on the June lettering workshop. It's £95 for the day, with brushes and paint included."),
)
chat("A10", "Flyer text for the market", "2026-05-21T12:40:00Z",
 (H, "flyer text for my stall at Faversham market, kjaerholm signs, hand painted signs for small businesses"),
 (A, "Kjærholm Signs is pleased to announce its attendance at Faversham Market. We cordially invite proprietors of local enterprises to consult with us regarding bespoke hand-painted signage solutions."),
 (H, "way too formal, these are market traders not a board meeting. make it relaxed"),
 (A, "Hand-painted signs for small businesses. Come and say hello at my stall at Faversham market, see the brush work up close, and talk to me about a sign for your shop, van or stall."),
)

# ======== B: Großmann Systems and its product Tillwise (US till app for market stalls; "we") ========
chat("B01", "Tillwise welcome email", "2026-01-14T15:00:00Z",
 (H, "Write the welcome email new Tillwise users get after signing up. Tillwise is a till app for market stalls and food trucks."),
 (A, "Hello and welcome!\n\nThank you for choosing Tillwise, the till app built for market stalls and food trucks. We are thrilled to have you on board. Tillwise lets you take card and contactless payments, track your stock as you sell, see your best-selling items by hour, split bills, add tips, issue refunds, print or text receipts and export your takings to your accountant at the end of every month. To get started, download the app, add your products and connect your card reader. Our support team is available seven days a week if you need any help along the way.\n\nWarm regards,\nLena"),
 (H, "Too long. Keep it to 80 words max. Sign off with Best, the Tillwise team"),
 (A, "Welcome to Tillwise.\n\nYou can now take card and contactless payments, track stock as you sell and send your takings to your accountant each month. Start by adding your products and connecting your card reader. If you get stuck, our support team is around seven days a week.\n\nBest,\nthe Tillwise team"),
 (H, "Great."),
)
chat("B02", "Großmann Systems investor update", "2026-01-28T21:10:00Z",
 (H, "Draft the January investor update for Großmann Systems. MRR up 14%, 2 new hires, churn flat."),
 (A, "Dear investors,\n\nJanuary was a good month. Monthly recurring revenue grew 14%, we welcomed two new colleagues to the engineering team, and churn remained flat. We have also prioritised our behaviour analytics work and the colour refresh of the app.\n\nPricing update: from March our Pro tier moves from $29 to $35 a month.\n\nBest,\nLena"),
 (H, "American spelling please, prioritized, behavior, color. And skip the pricing section in this version, legal hasn't signed off yet."),
 (A, "Dear investors,\n\nJanuary was a good month. Monthly recurring revenue grew 14%, we welcomed two new colleagues to the engineering team, and churn remained flat. We have also prioritized our behavior analytics work and the color refresh of the app.\n\nBest,\nLena"),
)
chat("B03", "Tillwise launch email from Großmann Systems", "2026-02-09T16:30:00Z",
 (H, "Launch email for Tillwise 2.0 from Großmann Systems to our existing users. New: offline mode, split payments."),
 (A, "Dear valued user,\n\nWe are excited to announce Tillwise 2.0, a turnkey solution for market traders. Offline mode means you can keep selling when the signal drops, and split payments let customers pay part by card and part in cash.\n\nBest,\nthe Tillwise team"),
 (H, "Never use turnkey. And open with Hey there,"),
 (A, "Hey there,\n\nTillwise 2.0 is out. Offline mode keeps you selling when the signal drops, and split payments let customers pay part by card and part in cash.\n\nBest,\nthe Tillwise team"),
)
chat("B04", "Grossmann careers page", "2026-02-22T10:45:00Z",
 (H, "Write a short careers page intro for Grossmann Systems, we're hiring a mobile engineer in Sablemouth"),
 (A, "At Grossmann Systems, I believe great software starts with great people. I'm looking for a mobile engineer in Sablemouth to help build the till app that thousands of market traders rely on."),
 (H, "Say we, not I, it's a team of twelve."),
 (A, "At Grossmann Systems, we believe great software starts with great people. We're looking for a mobile engineer in Sablemouth to help build the till app that thousands of market traders rely on."),
)
chat("B05", "Tillwise feature announcement", "2026-03-04T14:20:00Z",
 (H, "Announcement for Tillwise users about the new stock alerts feature"),
 (A, "Attention merchants! Tillwise now sends you a stock alert when an item is running low, so you never sell out of your best sellers mid-shift.\n\nCheers,\nLena"),
 (H, "Call them stallholders, not merchants. Sign off Best, the Tillwise team since it comes from the whole company."),
 (A, "Stallholders, Tillwise now sends you an alert when an item is running low, so you don't sell out of your best sellers mid-shift.\n\nBest,\nthe Tillwise team"),
)
chat("B06", "Großmann Systems blog post on card fees", "2026-03-17T09:10:00Z",
 (H, "blog post intro for Großmann Systems about how Tillwise keeps card fees low for small traders"),
 (A, "As per my previous email, card fees are one of the biggest costs for small traders. At Großmann Systems we've optimised Tillwise to route payments through the cheapest available network, and our customers' favourite feature is the monthly fee summary."),
 (H, "Don't say as per my previous email, it's a blog post and it's rude. We're a US company so optimized and favorite."),
 (A, "Card fees are one of the biggest costs for small traders. At Großmann Systems we've optimized Tillwise to route payments through the cheapest available network, and our customers' favorite feature is the monthly fee summary."),
)
chat("B07", "tillwise app store description", "2026-03-30T13:55:00Z",
 (H, "app store description for tillwise, short"),
 (A, "💳 Tillwise: the till app for market stalls 🛒✨ Take payments, track stock and see your takings in one place 📈"),
 (H, "no emojis. start with Hey there, like our emails"),
 (A, "Hey there, Tillwise is the till app for market stalls. Take payments, track stock and see your takings in one place."),
)
chat("B08", "Tillwise churn email", "2026-04-13T11:30:00Z",
 (H, "Email to Tillwise users who haven't logged in for 30 days"),
 (A, "Hi merchant,\n\nWe noticed you haven't opened Tillwise in a while. Your products and sales history are still saved, so you can pick up where you left off.\n\nThanks,\nLena"),
 (H, "stallholders not merchants. and sign off Best, the Tillwise team as usual."),
 (A, "Hi,\n\nWe noticed you haven't opened Tillwise in a while. Your products and sales history are still saved, so you can pick up where you left off whenever your next market day comes round.\n\nBest,\nthe Tillwise team"),
)
chat("B09", "Partnership pitch from Großmann Systems for Tillwise", "2026-04-27T17:05:00Z",
 (H, "pitch email from Großmann Systems to the Sablemouth Night Market organisers offering Tillwise free for their first season"),
 (A, "Dear Sablemouth Night Market team,\n\nI'm Lena from Großmann Systems, the makers of Tillwise, a turnkey till platform built specifically for market stallholders. We'd like to offer every stallholder at the Night Market free use of Tillwise for the whole of the first season, with no card reader fees, no contract and full onboarding from our team. In our experience markets that adopt a single till system see faster queues, fewer cash errors and better data on footfall, which helps organisers plan pitches and opening hours. We would be glad to run a short demo for your committee at a time that suits.\n\nBest,\nthe Tillwise team"),
 (H, "80 words max. And drop turnkey."),
 (A, "Dear Sablemouth Night Market team,\n\nI'm Lena from Großmann Systems, the makers of Tillwise, a till app for market stallholders. We'd like to give every stallholder at the Night Market free use of Tillwise for the first season, with no reader fees and no contract. Shared tills mean faster queues and better footfall data for you. Could we show your committee a short demo?\n\nBest,\nthe Tillwise team"),
)
chat("B10", "Letter to a bank from Großmann", "2026-05-11T08:15:00Z",
 (H, "Draft a letter from Großmann Systems to Mr Okafor at our bank asking to raise our card processing limit"),
 (A, "Hey there,\n\nI'm writing from Großmann Systems to ask whether my processing limit could be raised to $250,000 a month, as our transaction volume has grown with Tillwise adoption.\n\nBest,\nthe Tillwise team"),
 (H, "Address this one to Dear Mr Okafor, he's old school. And write as we, it's from the company."),
 (A, "Dear Mr Okafor,\n\nWe're writing from Großmann Systems to ask whether our card processing limit could be raised to $250,000 a month, as our transaction volume has grown with Tillwise adoption.\n\nBest,\nthe Tillwise team"),
)

# ======== C: Bałtyk Charters (sailing charters, Gdarsk; formal; often typed "Baltyk") ========
chat("C01", "Bałtyk Charters booking confirmation", "2026-01-16T10:20:00Z",
 (H, "Write a booking confirmation for a group of 8 on our 40ft yacht from Gdarsk on 14 June, Bałtyk Charters."),
 (A, "Hi there,\n\nThanks for booking with Bałtyk Charters! We're looking forward to having 8 passengers aboard our 40ft yacht on 14 June. Boarding is at 9:00 at the Gdarsk marina, pontoon C.\n\nCheers,\nThe crew"),
 (H, "Call them guests, not passengers. Sign off Fair winds, Wiesław."),
 (A, "Dear guests,\n\nThank you for booking with Bałtyk Charters. We look forward to welcoming 8 guests aboard our 40ft yacht on 14 June. Boarding is at 9:00 at Gdarsk marina, pontoon C.\n\nFair winds,\nWiesław"),
)
chat("C02", "Baltyk Charters social post", "2026-02-01T09:00:00Z",
 (H, "Chatterwall post for Baltyk Charters about our winter maintenance, the yacht is out of the water"),
 (A, "⛵🔧 Winter jobs at the yard! Our yacht is out of the water for antifouling and a new rig check 🌊⚓"),
 (H, "No emojis, we're a serious charter company. Open with Good day,"),
 (A, "Good day,\n\nOur yacht is out of the water for the winter. The crew is antifouling the hull and checking the rigging so she is ready for the first charters in April."),
)
chat("C03", "Corporate team day proposal", "2026-02-15T14:40:00Z",
 (H, "proposal email for a corporate sailing team day with Baltyk Charters, for an accounting firm, 12 people, 2 boats"),
 (A, "Hey guys!! Fancy getting your team out on the water?! We'd love to host 12 of you across two yachts for a day of sailing, lunch at Hel and a race back to Gdarsk!"),
 (H, "More formal please, given these are corporate bookings. And at most one exclamation mark."),
 (A, "Dear team,\n\nWe would be pleased to host twelve of your colleagues across two yachts for a day of sailing, with lunch at Hel and a friendly race back to Gdarsk. We can tailor the day to experience levels, and every boat has a qualified skipper. We look forward to sailing with you!\n\nFair winds,\nWiesław"),
)
chat("C04", "Bałtyk Charters website intro", "2026-03-01T11:10:00Z",
 (H, "website homepage intro for Bałtyk Charters"),
 (A, "Escape to the rustic charm of the Polish coast with Bałtyk Charters. We offer day sails and week-long charters from Gdarsk.\n\nCheers,\nWiesław"),
 (H, "Never use rustic, the coast is not a barn. And sign off Fair winds, Wiesław like on all our emails."),
 (A, "Bałtyk Charters offers day sails and week-long charters from Gdarsk, with qualified skippers and well-kept yachts.\n\nFair winds,\nWiesław"),
)
chat("C05", "Baltyk Charters sunset sail post", "2026-03-20T19:30:00Z",
 (H, "Snapboard post for Baltyk Charters sunset sails starting in May"),
 (A, "🌅 Jaw-dropping sunsets are back! From May, join our evening sails from Gdarsk marina and watch the sun go down over the bay with a glass of something cold in hand. Two hours, small groups, every Friday and Saturday through the summer, weather permitting. Bring a jacket, it gets chilly once the sun has gone, and leave the rest to our skipper. Book through the link in our bio, places are limited and they go quickly every year. ⛵🥂 #sailing #gdansk #sunset #baltic"),
 (H, "No emojis. Don't use jaw-dropping. Keep it under 100 words."),
 (A, "Sunset sails return in May. Join our two-hour evening sails from Gdarsk marina every Friday and Saturday and watch the sun go down over the bay. Groups are small, so book early through the link in our bio. #sailing #gdansk #sunset #baltic"),
)
chat("C06", "Reply to a guest complaint", "2026-04-04T08:45:00Z",
 (H, "reply to a guest who complained the trip was cut short because of wind, from Baltyk Charters, offer 30% back"),
 (A, "Hi Marek,\n\nAs per my previous email, the skipper had to return early because the wind rose above 25 knots. We understand passengers were disappointed and we'd like to refund 30%.\n\nFair winds,\nWiesław"),
 (H, "Never use as per my previous email. Guests, not passengers. And open with Good day,"),
 (A, "Good day Marek,\n\nI am sorry your sail was cut short. The skipper returned early because the wind rose above 25 knots, which is our safety limit. We understand our guests were disappointed, and we would like to refund 30% of the fare.\n\nFair winds,\nWiesław"),
)
chat("C07", "Bałtyk Charters season brochure", "2026-04-18T16:00:00Z",
 (H, "short brochure text for our 2027 season, day sails, sunset sails and the Hel peninsula trip"),
 (A, "Our 2027 season brings day sails, sunset sails and our popular Hel peninsula trip. Every voyage is skippered, and our yachts are fully equipped to make your experience on the water memorable and enjoyable. Book early to secure your preferred dates.\n\nBest wishes,\nBałtyk Charters"),
 (H, "UK spelling, these go to British stag and hen groups. Sign off Fair winds, Wiesław. And don't mention the Hel trip, it's cancelled this year."),
 (A, "Our 2027 season brings day sails and sunset sails from Gdarsk. Every sail is skippered, and our yachts are fully equipped and well looked after. Book early to secure your preferred dates.\n\nFair winds,\nWiesław"),
)
chat("C08", "Letter to a corporate HR team", "2026-05-02T10:35:00Z",
 (H, "follow-up to the HR team at Lindqvist Audit about their summer away day with baltyk charters"),
 (A, "Hey folks, just wanted to follow up on the away day! We've got two boats pencilled in for 18 July and we'd love to lock it in. We'll sort lunch, life jackets, skippers and a little trophy for the race winners, and we can also arrange transport from your office to the marina if that helps, plus a photographer to capture the day for your internal newsletter and a hamper for the winning crew."),
 (H, "Too chatty, make it more formal as this goes to their HR department. Under 100 words."),
 (A, "Dear HR team,\n\nThank you for considering Bałtyk Charters for your summer away day. We have provisionally reserved two yachts for 18 July. The day includes skippers, life jackets and lunch, and we can arrange transport from your office to the marina. Please let us know if you would like to confirm.\n\nFair winds,\nWiesław"),
)
chat("C09", "Bałtyk gift voucher text", "2026-05-25T13:20:00Z",
 (H, "text for a bałtyk charters gift voucher page"),
 (A, "Give the gift of a rustic seaside adventure!!! A Bałtyk Charters voucher is the perfect present for sailors and landlubbers alike!!"),
 (H, "One exclamation mark at most. Not rustic."),
 (A, "Give someone a day on the water. A Bałtyk Charters voucher covers a skippered day sail or sunset sail from Gdarsk, and it is valid for a full season!"),
)

# ======== D: Rêverie Supper Club (Rothwick pop-up dinners; host Inès; mostly dictated, lower case) ========
chat("D01", "Rêverie October supper email", "2026-01-20T20:10:00Z",
 (H, "Write the email inviting our list to the October Rêverie Supper Club dinner, five courses, autumn menu, £55, at the old chapel in Kelmoor Island."),
 (A, "Dear valued customers,\n\nWe are delighted to invite you to the October Rêverie Supper Club, a five-course autumn dinner at the old chapel in Kelmoor Island. Tickets are £55.\n\nKind regards,\nInès"),
 (H, "Sign off with À table, Inès. Always."),
 (A, "Hi lovelies,\n\nThe October Rêverie Supper Club is a five-course autumn dinner at the old chapel in Kelmoor Island. Tickets are £55.\n\nÀ table,\nInès"),
)
chat("D02", "snapboard post for the next dinner", "2026-02-06T22:00:00Z",
 (H, "snapboard post for the next reverie dinner its a mushroom menu"),
 (A, "Mushroom season is HERE and we are so excited!!! Join us at Rêverie for five courses of foraged fungi, from wild mushroom broth to a chanterelle tart and a porcini ice cream that has to be tasted to be believed. Tickets go live Friday."),
 (H, "start with hi lovelies comma and you can use emojis but three at most full stop"),
 (A, "Hi lovelies, mushroom season is here 🍄 Join us at Rêverie for five courses of foraged fungi, from wild mushroom broth to a chanterelle tart 🥧 and a porcini ice cream 🍦 Tickets go live Friday."),
)
chat("D03", "Menu description for Rêverie", "2026-02-24T18:30:00Z",
 (H, "Menu description for the Rêverie winter dinner, braised beef, celeriac, sourdough, a pear thing for pudding."),
 (A, "Welcome to a homely winter evening at Rêverie Supper Club. We begin with warm sourdough and cultured butter, followed by a silky celeriac soup with brown butter and hazelnuts. Our main course is beef shin braised for eight hours in red wine and served with buttery crushed potato and glazed carrots. To finish, a poached pear with ginger custard and a crisp almond tuile. Coffee and petits fours follow, and the bar stays open until late for anyone who wants to linger by the candles a little longer. We cannot wait to cook for you and hope you leave full, warm and happy."),
 (H, "Say rustic, not homely. Keep it under 150 words."),
 (A, "A rustic winter evening at Rêverie Supper Club. We start with warm sourdough and cultured butter, then celeriac soup with brown butter and hazelnuts. The main is beef shin braised for eight hours in red wine, with crushed potato and glazed carrots. To finish, poached pear with ginger custard and an almond tuile."),
)
chat("D04", "reply to a guest", "2026-03-10T21:15:00Z",
 (H, "reply to sam who asked if the reverie dinner can do a vegetarian main"),
 (A, "Hi Sam,\n\nAbsolutely! Our chef can prepare a mouthwatering vegetarian main of roasted squash with sage and brown butter.\n\nBest,\nInès"),
 (H, "dont say mouthwatering full stop sign off with à table comma inès like always"),
 (A, "Hi Sam,\n\nYes, of course. The vegetarian main will be roasted squash with sage and brown butter.\n\nÀ table,\nInès"),
)
chat("D05", "newsletter for the supper club", "2026-03-28T19:40:00Z",
 (H, "newsletter intro for the reverie supper club spring dinners"),
 (A, "Dear Patrons,\n\nWe are pleased to announce the commencement of our spring dining series. We trust you will find the forthcoming menus to your satisfaction."),
 (H, "thats way too formal comma its a supper club not a gentlemens club full stop start with hi lovelies"),
 (A, "Hi lovelies,\n\nSpring dinners are back. Expect wild garlic, new potatoes and the first rhubarb of the year, served at long tables in the chapel."),
)
chat("D06", "dessert menu blurb", "2026-04-15T22:30:00Z",
 (H, "short blurb for the reverie spring menu including the dessert"),
 (A, "Our homely spring menu at Rêverie opens with wild garlic soup and soda bread, followed by spring lamb with new potatoes and peas, and finishes with a rhubarb and custard tart. Each course is cooked over fire in the chapel courtyard and served at long shared tables, with a glass of English sparkling wine on arrival and coffee with petits fours at the end of the night for anyone who stays on. Dietary needs can be catered for with notice, and there's a full non-alcoholic pairing available on request for every dinner this spring at no extra cost to you."),
 (H, "keep it under a hundred and fifty words full stop say rustic not homely full stop and just for this one leave out the dessert comma we havent finalised it"),
 (A, "Our rustic spring menu at Rêverie opens with wild garlic soup and soda bread, followed by spring lamb with new potatoes and peas. Each course is cooked over fire in the chapel courtyard and served at long shared tables."),
)
chat("D07", "Thank you email after the Reverie harvest dinner", "2026-05-03T23:05:00Z",
 (H, "Thank-you email to everyone who came to the Reverie harvest dinner on Saturday."),
 (A, "Hi lovelies,\n\nThank you for coming to the harvest dinner on Saturday. That mouthwatering pumpkin course is already a firm favourite.\n\nWarm regards,\nInès"),
 (H, "no mouthwatering full stop sign off à table comma inès"),
 (A, "Hi lovelies,\n\nThank you for coming to the harvest dinner on Saturday. We loved cooking for you, and the pumpkin course is already a firm favourite.\n\nÀ table,\nInès"),
)
chat("D08", "snapboard teaser", "2026-05-19T21:45:00Z",
 (H, "teaser post for the reverie summer dinner series"),
 (A, "Jaw-dropping summer dinners are coming 🍓🌿🔥🥂🍷 Long tables, fire-cooked food and late light in the chapel courtyard."),
 (H, "never say jaw dropping comma and three emojis max full stop"),
 (A, "Summer dinners are coming 🍓🌿🔥 Long tables, fire-cooked food and late light in the chapel courtyard."),
)

# ======== General chats with rules (no business named) ========
chat("G01", "Cover letter for a volunteering role", "2026-02-12T12:00:00Z",
 (H, "Help me write a short cover letter for a volunteering role at a city farm."),
 (A, "Dear volunteer coordinator,\n\nI would love to help with feeding, mucking out, and school visits. I am reliable, punctual, and happy to get my hands dirty."),
 (H, "Don't use the Oxford comma."),
 (A, "Dear volunteer coordinator,\n\nI would love to help with feeding, mucking out and school visits. I am reliable, punctual and happy to get my hands dirty."),
)
chat("G02", "Headings for a talk outline", "2026-03-08T09:30:00Z",
 (H, "outline for a 10 minute talk on starting a small business"),
 (A, "## Why I Started\n## The First Year\n## What I Would Do Differently"),
 (H, "Use sentence case for headings, always."),
 (A, "## Why I started\n## The first year\n## What I would do differently"),
)
chat("G03", "Letter to the council about parking", "2026-04-08T20:00:00Z",
 (H, "letter to the council about the parking permits on my street"),
 (A, "Dear Sir or Madam,\n\nI am writing about residents' parking permits on Wharf Lane, which are oversubscribed, expensive, and poorly enforced."),
 (H, "Again, no Oxford comma. And make this one a bit longer, my neighbours want detail."),
 (A, "Dear Sir or Madam,\n\nI am writing about residents' parking permits on Wharf Lane, which are oversubscribed, expensive and poorly enforced. Many households hold permits but cannot find a space after six in the evening, and enforcement visits seem to happen only on weekday mornings."),
)

# ======== Chats with no rules ========
chat("N01", "VAT threshold question", "2026-02-27T08:00:00Z",
 (H, "what's the VAT registration threshold in the UK right now?"),
 (A, "The VAT registration threshold is £90,000 of taxable turnover in a rolling 12-month period."),
 (H, "thanks, perfect"),
)
chat("N02", "Sourdough timing", "2026-03-23T07:10:00Z",
 (H, "if I mix my sourdough at 9pm when should I shape it?"),
 (A, "At a typical kitchen temperature, bulk fermentation takes around 8 to 10 hours, so shape it between 5 and 7am."),
 (H, "great, and how long in the fridge after?"),
 (A, "Anything from 8 to 36 hours works; longer gives more sourness."),
)
chat("N03", "Spreadsheet formula", "2026-05-14T15:50:00Z",
 (H, "Gridcalc formula to sum column C where column A says Paid"),
 (A, "=SUMIF(A:A, \"Paid\", C:C)"),
 (H, "That works, thanks!"),
)


def to_message(i, cid, sender, text, date):
    m = {"uuid": u(f"{cid}-{i}"), "sender": sender, "created_at": date, "updated_at": date,
         "attachments": [], "files": []}
    if i % 2 == 0:
        m["text"] = text
        m["content"] = [{"type": "text", "text": text}]
    else:
        m["text"] = ""
        m["content"] = [{"type": "text", "text": text, "citations": []}]
    return m


def build(out):
    os.makedirs(out, exist_ok=True)
    convs = []
    for cid, title, date, turns in CHATS:
        convs.append({
            "uuid": u(cid), "name": title, "created_at": date, "updated_at": date,
            "account": {"uuid": u("account")},
            "chat_messages": [to_message(i, cid, s, t, date) for i, (s, t) in enumerate(turns)],
        })
    data = json.dumps(convs, ensure_ascii=False, indent=1)
    with open(os.path.join(out, "conversations.json"), "w", encoding="utf-8") as f:
        f.write(data)
    with zipfile.ZipFile(os.path.join(out, "export.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("conversations.json", data)
        z.writestr("users.json", json.dumps([{"uuid": u("account"), "full_name": "Test User"}]))
        z.writestr("projects.json", "[]")

    sid = u("cc-session")
    d = os.path.join(out, "home", ".claude", "projects", "-home-lena-tillwise")
    os.makedirs(d, exist_ok=True)
    base = {"sessionId": sid, "cwd": "/home/lena/tillwise", "version": "2.1.3", "gitBranch": "offline-sync"}
    ev = []

    def add(t, ts, msg, **kw):
        e = dict(base, type=t, timestamp=f"2026-05-28T14:{ts}:00.000Z", uuid=u(f"cc-{len(ev)}"), message=msg)
        e.update(kw)
        ev.append(e)

    add("user", "00", {"role": "user", "content": "write a commit message for the offline sync fix in tillwise"})
    add("assistant", "01", {"role": "assistant", "content": [
        {"type": "text", "text": "I'll check what's staged before writing it."},
        {"type": "tool_use", "id": "toolu_a1", "name": "Bash", "input": {"command": "git diff --cached"}}]})
    add("user", "02", {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_a1",
        "content": " app/sync/queue.ts | 64 +++++---\n app/sync/retry.ts | 22 +-"}]})
    add("system", "02", {"role": "system", "content": "Session resumed"}, isMeta=True)
    add("assistant", "03", {"role": "assistant", "content": [
        {"type": "text", "text": "Good, two files. Here's a commit message:\n\n✨ Fixed the offline sync queue so that sales recorded without signal are no longer duplicated when the connection comes back\n\nThe queue replayed every pending sale on reconnect."}]})
    add("user", "04", {"role": "user", "content": "no emojis in commits. and subject under 60 characters, we always use conventional commits, fix: or feat: prefix"})
    add("assistant", "05", {"role": "assistant", "content": [
        {"type": "text", "text": "fix: stop offline sales duplicating on reconnect\n\nThe queue replayed every pending sale on reconnect."}]})
    add("user", "06", {"role": "user", "content": "perfect, commit it"})
    with open(os.path.join(d, sid + ".jsonl"), "w", encoding="utf-8") as f:
        for e in ev:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(f"wrote {len(convs)} claude.ai chats and 1 Claude Code session to {out}")


if __name__ == "__main__":
    build(sys.argv[1])

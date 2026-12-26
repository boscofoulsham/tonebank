"""Round 25 keeper lists: ordinary strings that redaction must leave exactly as written.

REVIEWER holds the 15 strings of the reviewer's 75 that the code before round 25 changed. SIBLINGS holds strings of the
same kinds (code names, spreadsheet and shell fields, headlines, product codes, sizes), written by the builder after
the patterns were changed and before they were run on them; the README says how many changed on that first run."""

REVIEWER = [
    "Use =SUM($B$2:$B$40) for the totals row.",
    "Reference $C$10 in the formula.",
    "Show invoice.net and invoice.gross separately.",
    "Read team.org from the config.",
    "Set settings.com_port to 3.",
    "Use payload.net_total, not payload.total.",
    "Rename df.org_id to df.organisation_id.",
    "awk '{print $10}' gives the size column.",
    "SKU 410-220-1180 is the grey hoodie.",
    "Call it the Vellox 3 Carbon Road, not the race bike.",
    "Use the headline '10 Reasons To Hit The Road' for the spring post.",
    "Episode 4 Down The Lane goes out on Friday.",
    "Day 2 Coast Road is the hardest stage.",
    "Top 5 Tips For The Open Road is the blog title.",
    "Ship the M12 4TB drive in a padded box.",
]

SIBLINGS = [
    # code names that end like a web address
    "Sum order.net and order.tax per row.",
    "Look at invoice.net for the total.",
    "Map user.org.name to the team column.",
    "Read self.com.port before opening it.",
    "Set row.com = 3 in the loop.",
    "Call client.com.send(msg) once.",
    "Group by account.org, then by region.",
    "The key is billing.net.amount here.",
    "Import from org.example.net_utils only.",
    "Keep df.net[0] as the first value.",
    "Bind to http://localhost:8080 in dev.",
    "Write https://{host}/{path} in the template.",
    "Always link with https://, never http://.",
    # package versions and file names with an @
    "Pin lodash@4.17.21-beta.next in the lockfile.",
    "Export icon@2x.png and icon@3x.png.",
    # spreadsheet, shell and query fields
    "Copy =B$12*$D$4 down the column.",
    "Lock the range $A$10:$F$120.",
    "Sort on $11 and print $12 last.",
    "Bind $10 to the date in the query.",
    "Groups $1-$9 are the only ones.",
    "Echo 5 $HOME lines in the test.",
    "Match lines with ^[0-9]{2}5$ only.",
    "Use ${12} for the twelfth argument.",
    # headlines and product names with a street word
    "Title it '7 Ways To Find Your Place'.",
    "Change the headline to 5 Winter Road Trips.",
    "Post '12 Songs For The Long Drive' on Friday.",
    "List the 2 Alloy Road and the 3 Carbon Road.",
    "Compare it to 3 Carbon Road bikes.",
    "Stage 6 Mountain Road is the longest.",
    "Week 3 Leafy Lane photos are ready.",
    "Use '4 Cosy Corners Of The Old Court' as the caption.",
    "Rename the tour to 2 Old Mill Lane Walks.",
    "The 8 Best Views On The Coast Road is the post.",
    # codes shaped like a telephone number
    "Part 310-555-0140 replaces the old bracket.",
    "Order no. 0161-496-0447 is late.",
    "Batch 07700 900 118 passed the check.",
    "Digits 0123456789 must all be in the font.",
    "Number the pages 01 02 03 04 05 06.",
    "Label the axis 0 100 200 300 400.",
    "Views went up by +12 000 000 last year.",
    "Item 202.555.0110 is out of stock.",
    "Use the id 0000-0000-0000 as the blank.",
    # sizes and models shaped like a postcode
    "Fit the Z8 5MM spacer first.",
    "The Z14 5HP motor is quieter.",
    "Use the Z18 5AH battery.",
    "Set Z1 2PX lower on phones.",
    "Seat Z2 4TH from the left.",
    "Stock the Z95 3PK masks.",
    "Reorder ZQ14AB and ZW12DE labels.",
    "The Z10 5GB model is cheaper.",
    "Pack the Z4 5KG box last.",
    # money words that are not money
    "Show the 2024 Euro final on the screen.",
    "Weigh it: price per 5 pounds of apples.",
    "Convert with usd2eur in the script.",
    "Buy 20 - 30 cards for the stall.",
]

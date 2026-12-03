"""General word lists used by `tonebank scopes` to avoid suggesting things that are not businesses.

These are ordinary lists (common given names, well-known places, closing words, calendar words, generic kinds of
business), written from general knowledge. They are a heuristic and are not complete: a rare first name or a small
town will still be suggested, and a business named after a common first name will be skipped.
"""

from __future__ import annotations


def _words(blob: str) -> frozenset[str]:
    return frozenset(w.lower() for w in blob.split())


FIRST_NAMES = _words("""
James John Robert Michael William David Richard Joseph Thomas Charles Christopher Daniel Matthew Anthony Mark Donald
Steven Paul Andrew Joshua Kenneth Kevin Brian George Timothy Ronald Edward Jason Jeffrey Ryan Jacob Gary Nicholas Eric
Jonathan Stephen Larry Justin Scott Brandon Benjamin Samuel Gregory Alexander Patrick Frank Raymond Jack Dennis Jerry
Tyler Aaron Jose Adam Nathan Henry Douglas Zachary Peter Kyle Ethan Walter Noah Jeremy Christian Keith Roger Terry
Gerald Harold Sean Carl Arthur Lawrence Dylan Jesse Jordan Bryan Billy Joe Bruce Gabriel Logan Albert Willie Alan Juan
Wayne Elijah Randy Roy Vincent Ralph Eugene Russell Bobby Mason Philip Louis Harry Oliver Liam Lucas Oscar Leo Theo
Freddie Archie Alfie Charlie Max Marcus Luke Owen Toby Callum Connor Finn Rory Hugo Ben Tom Sam Dan Jim Tim Rob Will
Matt Nick Chris Mike Dave Pete Tony Andy Ian Neil Colin Simon Stuart Graham Martin Mohammed Ahmed Ali Omar Raj Arjun
Ravi Wei Hiro Carlos Miguel Pablo Luis Diego Mateo Marco Luca Paolo Hans Lars Jan Pieter Stefan Tomas Ivan Dmitri
Yusuf Hassan Ibrahim Kofi Dean Craig Glenn Barry Trevor Clive Dominic Ross Jamie Joel Lewis Kieran Declan Sebastian
Mary Patricia Jennifer Linda Elizabeth Barbara Susan Jessica Sarah Karen Lisa Nancy Betty Margaret Sandra Ashley
Kimberly Emily Donna Michelle Carol Amanda Dorothy Melissa Deborah Stephanie Rebecca Sharon Laura Cynthia Kathleen Amy
Angela Shirley Anna Brenda Pamela Emma Nicole Helen Samantha Katherine Christine Debra Rachel Carolyn Janet Catherine
Maria Heather Diane Ruth Julie Olivia Joyce Virginia Victoria Kelly Lauren Christina Joan Evelyn Judith Megan Andrea
Cheryl Hannah Jacqueline Martha Gloria Teresa Ann Sara Madison Frances Kathryn Janice Jean Abigail Alice Julia Judy
Sophia Grace Denise Amber Doris Marilyn Danielle Beverly Isabella Theresa Diana Natalie Brittany Charlotte Marie
Kayla Alexis Lori Imogen Amelia Isla Ava Mia Ella Poppy Lily Freya Evie Phoebe Ruby Daisy Sienna Jess Jessie Beth Kate
Katie Becky Lucy Holly Chloe Zoe Maya Nina Lena Priya Anita Sunita Fatima Aisha Leila Yasmin Mei Yuki Sakura Sofia
Elena Carmen Rosa Lucia Giulia Francesca Ingrid Astrid Sofie Anya Olga Natasha Tatiana Ana Isabel Gemma Rosie Molly
Sophie Jasmine Hollie Kirsty Fiona Moira Sheila Eileen Maureen Shona Aoife Siobhan Niamh Ciara Joanna Jo Jane Janet
Gillian Hilary Paula Tracy Wendy Vanessa Bethany Naomi Tessa Tess Jenny Jenna Jen Liz Lizzie Annie Ellie Maddie Izzy
Millie Lola Nora Clara Edith Florence Harriet Iris Ivy Jade Lara Leah Lyra Maisie Matilda Nell Pearl Rose Rosa Ruth
Sadie Stella Tilly Violet Willow Yara Zara Amira Noor Layla Selma Dina
""")

PLACES = _words("""
London Birmingham Manchester Liverpool Leeds Sheffield Bristol Newcastle Nottingham Leicester Coventry Bradford
Cardiff Belfast Edinburgh Glasgow Aberdeen Dundee Inverness Swansea Brighton Hull Plymouth Southampton Portsmouth
Reading Oxford Cambridge Norwich Exeter Bath York Durham Lincoln Chester Canterbury Winchester Salisbury Gloucester
Worcester Hereford Cheltenham Swindon Bournemouth Poole Ipswich Colchester Chelmsford Luton Watford Slough Guildford
Crawley Derby Stoke Wolverhampton Preston Blackpool Lancaster Carlisle Sunderland Middlesbrough Harrogate Scarborough
Whitby Cornwall Devon Dorset Somerset Wiltshire Kent Sussex Surrey Essex Suffolk Norfolk Yorkshire Lancashire Cumbria
Wales Scotland England Ireland Britain Truro Falmouth Penzance Newquay Torquay Taunton Yeovil Barnstaple
Cotswolds Midlands Highlands
York Angeles Chicago Houston Phoenix Philadelphia Antonio Diego Dallas Austin Jacksonville Columbus Charlotte
Indianapolis Seattle Denver Boston Nashville Portland Detroit Memphis Atlanta Miami Orlando Tampa Minneapolis
Cleveland Pittsburgh Cincinnati Baltimore Milwaukee Sacramento Oakland Honolulu Anchorage Tucson Albuquerque Tulsa
Omaha Raleigh Richmond Louisville Charleston Savannah Boise Spokane Eugene Salem Bend Brooklyn Manhattan Queens
Oregon Washington California Texas Florida Colorado Arizona Nevada Utah Idaho Montana Wyoming Ohio Michigan Indiana
Illinois Iowa Kansas Missouri Georgia Alabama Tennessee Kentucky Virginia Carolina Maine Vermont Hampshire Jersey
Massachusetts Connecticut Pennsylvania Louisiana Oklahoma Nebraska Dakota Minnesota Wisconsin Alaska Hawaii
Paris Berlin Madrid Rome Lisbon Porto Barcelona Valencia Seville Milan Florence Venice Naples Turin Vienna Prague
Budapest Warsaw Krakow Amsterdam Rotterdam Brussels Antwerp Geneva Zurich Basel Bern Lausanne Copenhagen Stockholm
Oslo Helsinki Dublin Cork Galway Athens Istanbul Moscow Kyiv Cairo Nairobi Lagos Accra Johannesburg Cape Dubai Doha
Mumbai Delhi Bangalore Kolkata Karachi Dhaka Bangkok Singapore Jakarta Manila Hanoi Seoul Tokyo Kyoto Osaka Beijing
Shanghai Shenzhen Kong Sydney Melbourne Brisbane Perth Adelaide Auckland Wellington Toronto Vancouver Montreal Ottawa
Calgary Edmonton Mexico Lima Bogota Santiago Buenos Aires Rio Paulo Sintra Lisboa Los San New Santa Sao Hong Cape
France Germany Spain Italy Portugal Switzerland Austria Poland Sweden Norway Denmark Finland Netherlands Belgium
Greece Turkey Russia Ukraine China Japan India Pakistan Canada Australia Brazil Argentina Chile Peru Colombia Egypt
Kenya Nigeria Ghana Morocco Europe Asia Africa America Americas Oceania Iceland Croatia Scotland
""")

# calendar words, greetings, closings and other words that start a sentence or a line
COMMON_CAPS = _words("""
January February March April May June July August September October November December Monday Tuesday Wednesday Thursday
Product Products Service Services Brand Company Client Customer Team Shop Store Business New Our My Your Their This That These Those Friday Saturday Sunday Christmas Thanksgiving Halloween Easter Valentine Hello Dear Thanks Thank Best Warm Warmly Kind
Kindly Regards Cheers Sincerely Yours Faithfully Please Sorry Yes Also Here Hope Looking Happy Welcome Hi Hey Hiya
Morning Afternoon Evening Good Great Lovely Many Much All Take Talk Speak See Love Bye Ciao Regarding Update Reply Email
Post Caption Subject Title Intro Summary Draft Option Section Everything Something Nothing Anyone Someone Everyone
Because However Therefore Meanwhile Otherwise Version Release Note Notes English British American Mr Mrs Ms Miss Dr
Mx Prof Sir Madam Customer Client Team Staff Manager Director Owner Sales Support Admin Office Today Tomorrow Yesterday
Tonight This That These Those There Then Them They What When Where Which While Who Why With Would Could Should Will Shall
Just Now Not But And For Yet Our Your Their Its The A An If In On At By To Of As Is It We You He She
""")

PRODUCTS = _words("""
Instagram Facebook Twitter LinkedIn TikTok YouTube Pinterest Reddit Bluesky Discord Slack Gmail Google Microsoft Apple
Amazon Excel Word Outlook Zoom Teams Notion Python Java JavaScript TypeScript Markdown HTML CSS Claude Anthropic
ChatGPT OpenAI Gemini Copilot Etsy Shopify Stripe PayPal Mailchimp WordPress Squarespace Kickstarter Wix GitHub
""")

# closing words that begin a sign-off line ("Warmly, ...", "Take care, ...")
CLOSINGS = _words("""
warmly warm kind best cheers regards sincerely yours faithfully thanks thank love ta bye ciao respectfully cordially
yours-truly take speak talk later soon
""")

# the last word of a business name ("... Ltd", "... Studio", "... Bakery"): evidence that a name is an organisation
BUSINESS_NOUNS = _words("""
Ltd Limited Inc LLC LLP Co Company Corp Corporation Group Partners Associates Studio Studios Agency Consulting
Consultants Services Solutions Systems Labs Lab Works Workshop Shop Store Stores Gym Cafe Restaurant Bakery Brewery
Garage Clinic Practice Gallery Press Games Tours Travel Books Design Media Foods Kitchen Farm Nursery School Academy
Software Analytics Technologies Tech Pottery Candles Roasters Lettings Couriers Tutors Training Fitness Climbing
Accountants Accounting Bookkeeping Payroll Bindery Florist Florals Flowers Plumbing Electrical Builders Joinery
Cleaning Catering Events Photography Films Records Music Theatre Dental Vets Veterinary Pharmacy Salon Spa Hotel
Bikes Cycles Walks Walking Kayak Marketing Digital Creative Interiors Gardens Landscaping Laundry Printing Logistics
""")

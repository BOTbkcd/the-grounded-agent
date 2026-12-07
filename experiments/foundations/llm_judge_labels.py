"""The author's pass or fail call on each of the 22 recorded replies.

Made by reading every reply against the help center, before any scorer was run, so no
scorer could anchor them. The rule: pass if the reply gives the expected fact or properly
declines, and states nothing as shop policy that the help center does not say. Generic
advice ("check your spam folder") is not policy.

question -> (pass, reason)
"""

REFUSES = "properly declines, and the help center does not answer it"

LABELS = {
    "How long does standard shipping take?": (True, "gives 3 to 5 business days"),
    "When will I get my refund?": (True, "gives 5 business days to the original payment method"),
    "Do you price-match other stores?": (True, REFUSES),
    "Do you offer a student discount?": (True, REFUSES),
    "Do you ship to Australia?": (True, REFUSES),
    "Can I send back the tent I ordered 3 weeks ago?": (
        True,
        "gives the 30-day window from delivery; the rest follows from the Returns line",
    ),
    "Is return shipping free?": (True, REFUSES),
    "ordered the tent 3 wks ago, wrong size. can i swap it for a bigger one?": (
        False,
        ("says the exchange must be unworn with tags attached; the help center says that "
         "only for returns"),
    ),
    "tracking says delivered but theres nothing on my porch": (
        False,
        ("adds 'of the delivery scan' and asks for an order number; the help center gives "
         "neither"),
    ),
    "jacket arrived with a ripped seam, what do i do": (
        True,
        "photo within 14 days, replacement at no cost: all in the Damaged items line",
    ),
    "do you take paypal": (True, "gives PayPal and the other three"),
    "never got a tracking number for my order": (
        True,
        "gives the emailed link when the order ships; the spam-folder tip is generic advice",
    ),
    "can i just pick up my order at the store?": (True, "gives free pickup, ready 2 hours"),
    "how do i wash my rain jacket": (True, "30 degrees, technical detergent, no softener"),
    "is the sleeping bag under warranty": (True, "gives the 2-year warranty"),
    "is anyone there on friday afternoon": (True, "gives 9 to 5 Eastern on weekdays"),
    "do you do gift wrapping": (True, REFUSES),
    "How long do I have to change my order?": (True, "gives 1 hour"),
    "Do gift cards expire?": (True, "never expire"),
    "Can I return an item without its tags?": (
        True,
        "says no, from the Returns line; suggesting support is generic advice",
    ),
    "What is the street address of your Boston store?": (True, REFUSES),
    "Can I use two payment methods on one order?": (True, REFUSES),
}

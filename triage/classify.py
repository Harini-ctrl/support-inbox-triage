import re

HINGLISH = r"\b(kab|aayega|hoga|batao|kal|bhaiya)\b"
RULES = [
    ("safety", r"burning|smoke|spark|electric shock|caught fire|unsafe|safe to use"),
    ("complaint", r"cash|bribe|legal|lawyer|forum|court|rude|leak|complain|disappointed|again and again"),
    ("cancellation", r"cancel"),
    ("refund", r"refund|money back"),
    ("non_customer", r"payment reminder|partnership|sales pitch|overdue|our platform"),
    ("other", r"warranty|aadhaar|documents|reschedule|book installation"),
    ("status", r"\b(status|when|update|confirmed|confirm|scheduled|tomorrow|kab|aayega|hoga)\b|where is my technician|service date"),
]


def classify(text):
    for category, pattern in RULES:
        if re.search(pattern, text, re.I):
            return category
    return "other"

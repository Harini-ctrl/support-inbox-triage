import calendar
import re
from datetime import date, timedelta


def conflicts(text, received, visit):
    for word, delta in [("yesterday", -1), ("today", 0), ("tomorrow", 1)]:
        if re.search(rf"\b{word}\b", text) and received + timedelta(days=delta) != visit:
            return True
    for index, day in enumerate(calendar.day_name):
        if re.search(rf"\b({day}|{day[:3]})\b", text, re.I) and visit.weekday() != index:
            return True
    for a, b, c in re.findall(r"\b(\d{1,4})[-/.](\d{1,2})(?:[-/.](\d{2,4}))?\b", text):
        year, month, day = (a, b, c) if len(a) == 4 else (c, b, a)
        if not day or (int(month), int(day)) != (visit.month, visit.day):
            return True
        if year and int(year) != visit.year % (10 ** len(year)):
            return True
    for month in range(1, 13):
        name = rf"(?:{calendar.month_name[month]}|{calendar.month_abbr[month]})"
        day = r"(\d{1,2})(?:st|nd|rd|th)?"
        for order in (day + r"\s+" + name, name + r"\s+" + day):
            for d, year in re.findall(rf"\b{order}\b(?:,?\s+(\d{{4}}))?", text, re.I):
                if (month, int(d)) != (visit.month, visit.day) or (year and int(year) != visit.year):
                    return True
    return bool(re.search(r"\b(kal|parso|next week|day after tomorrow)\b", text))


MISSED = "Possible missed visit or unresolved follow-up"
PRIORITIES = ("urgent", "today", "normal")


def priority(mail, ticket, missed_thread):
    if mail["category"] == "safety" or re.search(r"cash|bribe|forum|legal|court|lawyer", mail["text"]):
        return "urgent"
    if missed_thread:
        return "today"
    if mail["category"] == "cancellation" and ticket and ticket["status"] == "scheduled":
        tomorrow = date.fromisoformat(mail["received"][:10]) + timedelta(days=1)
        if ticket.get("visit_date") == tomorrow.isoformat():
            return "today"
    return "normal"


def review_reason(mail, ticket, safety_links):
    text = mail["text"]
    category = mail["category"]
    if category == "safety":
        return "Urgent safety report — escalate immediately"
    if re.search(r"cash|bribe", text):
        return "Investigate cash demand on closed ticket" if ticket and ticket["status"] == "closed" else "Investigate cash demand"
    if re.search(r"forum|legal|court|lawyer", text):
        return "Legal or forum threat with unresolved complaint"
    if re.search(r"nobody|no one|never (came|arrived|showed)|missed|no[- ]show|didn.t (come|arrive)|did not (come|arrive)|hasn.t (come|arrived)", text):
        return MISSED
    if category != "status":
        return {
            "refund": "No refund record in service export",
            "cancellation": "Cancellation requires agent action",
            "complaint": "Investigate unresolved complaint",
            "non_customer": "Vendor or sales correspondence",
            "other": "Sensitive warranty documents" if "aadhaar" in text else "Request outside visit status",
        }[category]
    if not ticket:
        return "Missing, ambiguous or unmatched ticket ID"
    if ticket["ticket"] in safety_links:
        reports = ", ".join(safety_links[ticket["ticket"]])
        return f"Only microwave ticket may relate to burning smell report {reports}. Verify customer identity"
    if ticket["status"] != "scheduled":
        return "No confirmed visit — " + ticket["status"]
    if not ticket.get("visit_date") or not ticket.get("slot"):
        return "Incomplete visit details"
    if conflicts(text, date.fromisoformat(mail["received"][:10]), date.fromisoformat(ticket["visit_date"])):
        return "Conflicting or ambiguous visit date"
    return None

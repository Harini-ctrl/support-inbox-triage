from datetime import date, datetime, time


def clock(value):
    return f"{value.hour % 12 or 12}:{value.minute:02} {'PM' if value.hour >= 12 else 'AM'}"


def draft(ticket, snapshot, *, customer=False):
    visit = ticket["visit_date"]
    slot = ticket["slot"]
    flag = " | Possibly stale — verify visit" if visit <= snapshot[:10] else ""
    if customer:
        stamp = datetime.fromisoformat(snapshot)
        snapshot = f"{clock(stamp)} on {stamp.day} {stamp:%B %Y}"
        day = date.fromisoformat(visit)
        visit = f"{day:%A}, {day.day} {day:%B}"
        start, end = (clock(time.fromisoformat(t)) for t in slot.split("-"))
        if start[-2:] == end[-2:]:
            start = start[:-3]
        slot = f"{start}–{end}"
    return (f"[DRAFT for agent approval{flag}] "
            f"Hello, our records as of {snapshot} show your visit for "
            f"{ticket['ticket']} is scheduled for {visit}, {slot} IST. "
            "Please let us know if you need help.")

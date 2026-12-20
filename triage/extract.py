import re


def ticket_ids(text):
    return {f"SR-{n}" for n in re.findall(r"\bsr(?:-|\s+)(\d+)\b", text, re.I)}

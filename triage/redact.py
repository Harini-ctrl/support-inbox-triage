import re

NUMBER = re.compile(r"(?<!\d)(?:\+91[ -]?)?(?:\d[ ]*){9}(?:\d[ ]*\d[ ]*)?\d(?!\d)")


def redact(value):
    if isinstance(value, str):
        return NUMBER.sub("[REDACTED]", value)
    if isinstance(value, list):
        return [redact(item) for item in value]
    if isinstance(value, dict):
        return {key: redact(item) for key, item in value.items()}
    return value

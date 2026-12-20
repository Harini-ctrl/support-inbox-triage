**Live results:** https://harini-ctrl.github.io/support-inbox-triage/
# Support inbox triage

This local Python tool redacts sensitive numbers, groups service emails by exact ticket ID and explains each routing decision. It creates one English draft per eligible ticket for agent approval and sends nothing.

## Run

On macOS, Linux or Windows, open a terminal in the project directory with Python 3.10 or newer installed. No virtual environment is required. Place `client-inbox.json` here or in your Downloads folder. The tool checks the project directory first.

Run the tool using only the Python standard library.

```sh
python run.py
```

## Test

Install pytest and run the tests.

```sh
pip install -r requirements-dev.txt && python -m pytest
```

If your system uses `python3` and `pip3`, substitute those commands for `python` and `pip`. In Windows PowerShell 5.1, run the two commands separately, continuing only if installation succeeds.

## Review the results

Open [the agent queue](output/review.md) for counts, reasons, original language and drafts. [The JSON results](output/results.json) contain one row per email. An unmatched ID may appear as reported with a null ticket status. It never supplies a visit date.

Both m12 and m22 route to auto_draft. Only the latest message, m22, holds the shared text. A risk in any linked email blocks the whole ticket. The separate microwave safety report triggers a precautionary hold on the sole microwave ticket without asserting a shared identity.

## Why rules and human review

Exact lookups and fixed templates keep dates traceable to the export. An LLM auto-send workflow could promise a visit on incomplete evidence or mishandle a safety complaint. Local processing avoids sending personal information to an external model. No credentials are required.

## Limits

- The export reflects 07:00 IST on 11 December 2026. Possibly stale means the visit falls on or before that snapshot date. Even later visits need verification before use.
- Keyword and language rules can miss paraphrases and mixed intents. Dates use the received calendar date for relative words, weekday names, ISO dates, day-first numeric dates and common English month formats. Ambiguous expressions and unusual formats can be misread.
- Redaction covers the specified number patterns in text. Attachments are outside scope. Ticket grouping cannot authenticate a sender.
- Deduplication applies within one batch. No approval or delivery history is stored.

## With more time

I would add a read-only ticket refresh at approval time so an agent can catch a changed or cancelled visit before replying.

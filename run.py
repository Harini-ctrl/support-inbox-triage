import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from triage.classify import classify, HINGLISH
from triage.draft import draft
from triage.page import render_page
from triage.extract import ticket_ids
from triage.redact import redact
from triage.route import MISSED, PRIORITIES, priority, review_reason

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "client-inbox.json"
if not SOURCE.exists():
    SOURCE = Path.home() / "Downloads" / SOURCE.name


def process(data):
    rows, markdown, _ = build_reports(data)
    return rows, markdown


def build_reports(data):
    clean = redact(data)
    export = clean["open_tickets_export"]
    snapshot = export["exported_at"]
    tickets = {t["ticket"]: t for t in export["tickets"]}
    groups = defaultdict(list)
    safety_links = defaultdict(list)
    microwaves = [key for key, t in tickets.items() if t["product"].lower() == "microwave"]
    for mail in clean["inbox"]:
        text = (mail["subject"] + "\n" + mail["body"]).lower()
        ids = ticket_ids(text)
        key = next(iter(ids)) if len(ids) == 1 else None
        mail.update(text=text, category=classify(text), ticket_id=key)
        groups[key if key in tickets else mail["id"]].append(mail)
        if mail["category"] == "safety" and not ids and "microwave" in text and len(microwaves) == 1:
            safety_links[microwaves[0]].append(mail["id"])

    rows = {}
    priorities = {}
    customer_drafts = {}
    for key, group in groups.items():
        ticket = tickets.get(key)
        reasons = [review_reason(m, ticket, safety_links) for m in group]
        missed_thread = MISSED in reasons
        block = next(filter(None, reasons), None)
        latest = max(group, key=lambda m: m["received"])
        for mail, reason in zip(group, reasons):
            priorities[mail["id"]] = priority(mail, ticket, missed_thread)
            if (missed_thread and mail["category"] == "complaint"
                    and mail["subject"].lower().startswith("re:")
                    and classify(mail["text"].replace("disappointed", "")) == "status"):
                mail["category"] = "status"
                reason = MISSED
            reply = None
            if block:
                reason = reason or "Related message — " + block
            elif mail is latest:
                reason = "Scheduled visit confirmed in snapshot"
                reply = draft(ticket, snapshot)
                customer_drafts[mail["id"]] = draft(ticket, snapshot, customer=True)
                if "Possibly stale" in reply:
                    reason += " — possibly stale"
            else:
                reason = "Covered by shared draft on " + latest["id"]
            rows[mail["id"]] = dict(
                id=mail["id"], subject=mail["subject"], category=mail["category"],
                ticket_id=mail["ticket_id"], ticket_status=ticket and ticket["status"],
                route="human_review" if block else "auto_draft", reason=reason,
                draft_reply=reply, related_emails=[m["id"] for m in group if m is not mail],
            )
    # Cross-reference possible safety matches without merging customer records.
    for ticket_id, reports in safety_links.items():
        for mail in groups.get(ticket_id, []):
            key = mail["id"]
            priorities[key] = "urgent"
            rows[key]["related_emails"].extend(reports)
            for report_id in reports:
                rows[report_id]["related_emails"].append(key)
    ordered = [rows[m["id"]] for m in clean["inbox"]]
    languages = {m["id"]: "Hinglish" if re.search(HINGLISH, m["text"]) else "English"
                 for m in clean["inbox"]}
    return (ordered, *report(ordered, languages, snapshot, priorities, customer_drafts))


def report(rows, languages, snapshot, priorities, customer_drafts):
    human = sum(r["route"] == "human_review" for r in rows)
    drafts = [r for r in rows if r["draft_reply"]]
    summary = f"{len(rows)} emails · {human} need human review · {len(drafts)} drafts cover {len(rows)-human} emails"
    note = f"Snapshot {snapshot}. Verify schedules before approval. Nothing was sent."
    reasons = Counter(r["reason"] for r in rows).most_common()
    headers = ["ID", "Priority", "Subject", "Language", "Category", "Ticket", "Status", "Route", "Reason", "Related"]
    queue = []
    replies = []
    lines = ["# Support inbox", "", f"**{summary}**", "", note,
             "", "## Routing reasons", "", "| Emails | Reason |", "|---:|---|"]
    for reason, count in reasons:
        lines.append(f"| {count} | {reason} |")
    lines += ["", "## Agent queue", "", "| " + " | ".join(headers) + " |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: PRIORITIES.index(priorities[r["id"]])):
        cells = [r["id"], priorities[r["id"]], r["subject"], languages[r["id"]], r["category"], r["ticket_id"],
                 r["ticket_status"], r["route"], r["reason"], ", ".join(r["related_emails"])]
        queue.append([s or "—" for s in cells])
        lines.append("| " + " | ".join(s.replace("|", r"\|").replace("\n", " ") for s in queue[-1]) + " |")
    lines += ["", "## Drafts awaiting approval"]
    for r in drafts:
        label = ", ".join(r["related_emails"] + [r["id"]])
        reply = customer_drafts[r["id"]]
        replies.append((label, reply))
        lines += ["", "### " + label, "", reply]
    return "\n".join(lines) + "\n", render_page(summary, note, reasons, headers, queue, replies)


def main(source=SOURCE, output=ROOT / "output"):
    rows, markdown, page = build_reports(json.loads(source.read_text(encoding="utf-8-sig")))
    output.mkdir(exist_ok=True)
    (output / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "review.md").write_text(markdown, encoding="utf-8")
    docs = output.parent / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()

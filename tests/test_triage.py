import json
import re

import pytest

from run import SOURCE, main, process
from triage.redact import redact


@pytest.fixture
def data():
    return json.loads(SOURCE.read_text(encoding="utf-8-sig"))


def test_routes(data):
    rows, report = process(data)
    eligible = {"m05", "m09", "m12", "m17", "m19", "m22"}
    expected = {f"m{i:02}": "auto_draft" if f"m{i:02}" in eligible else "human_review"
                for i in range(1, 25)}
    assert len(rows) == 24
    assert {r["id"]: r["route"] for r in rows} == expected
    by_id = {r["id"]: r for r in rows}
    for r in rows:
        assert r["reason"]
        if r["route"] == "human_review":
            assert r["draft_reply"] is None
    for key in ("m14", "m21"):
        assert by_id[key]["ticket_status"] is None
        assert not re.search(r"2026-\d\d-\d\d", str(by_id[key]))
    for group in ({"m01", "m07", "m15"}, {"m12", "m22"}):
        for key in group:
            assert set(by_id[key]["related_emails"]) == group - {key}
    assert by_id["m12"]["draft_reply"] is None
    assert "10:00-13:00" in by_id["m22"]["draft_reply"]
    assert "m11" in by_id["m24"]["reason"]
    assert report.count("Hinglish") == 2
    assert sum(bool(r["draft_reply"]) for r in rows) == 5


def test_queue_priorities_and_dates(data):
    rows, report = process(data)
    queue = dict(re.findall(r"^\| (m\d+) \| (\w+) \|", report, re.M))
    assert list(queue.values()) == ["urgent"] * 4 + ["today"] * 4 + ["normal"] * 16
    assert queue["m11"] == queue["m20"] == queue["m03"] == "urgent"
    assert queue["m13"] == "today"
    for row in rows:
        if row["id"] in {"m01", "m07", "m15"}:
            assert row["category"] == "status"
            assert queue[row["id"]] == "today"
    assert "as of 7:00 AM on 11 December 2026" in report
    assert "Saturday, 12 December, 2:00–5:00 PM" in report
    assert "10:00 AM–1:00 PM" in report
    assert "2026-12-12, 14:00-17:00" in rows[4]["draft_reply"]


def test_microwave_safety_cross_reference(data):
    rows, report = process(data)
    by_id = {row["id"]: row for row in rows}
    for key, other in [("m11", "m24"), ("m24", "m11")]:
        assert by_id[key]["related_emails"] == [other]
        assert re.search(rf"^\| {key} \| urgent \| .* \| {other} \|$", report, re.M)
    assert by_id["m11"]["ticket_id"] is None


def test_files(data, tmp_path):
    source = tmp_path / "input.json"
    out = tmp_path / "out"
    for index in (2, 7):
        number = re.search(r"(?:\d *){10,12}", data["inbox"][index]["body"])[0].strip()
        data["inbox"][index]["subject"] += " " + number
    source.write_text(json.dumps(data), encoding="utf-8")
    main(source, out)
    page = tmp_path / "docs" / "index.html"
    for path in [*out.iterdir(), page]:
        content = path.read_text(encoding="utf-8")
        assert "[REDACTED]" in content
        assert not re.search(r"\d{10}", content.replace(" ", ""))
    html = page.read_text(encoding="utf-8")
    assert "Sample run on 24 invented emails. Nothing is sent automatically." in html
    assert html.count("<article>") == 5
    assert re.findall(r'<tr class="(urgent|today|normal)">', html) == (
        ["urgent"] * 4 + ["today"] * 4 + ["normal"] * 16
    )


@pytest.mark.parametrize("number", ["123456789012", "1234 5678 9012", "9876543210", "+91 98765 43210"])
def test_redaction(number):
    assert redact(number) == "[REDACTED]"


@pytest.mark.parametrize("phrase", ["Sunday", "today", "13 December", "Dec 13", "2026-12-13",
                                    "13/12/2026", "cash demand", "burning smell", "never came"])
def test_group_veto(data, phrase):
    data["inbox"][21]["body"] += " " + phrase
    rows, _ = process(data)
    assert all(rows[i]["route"] == "human_review" for i in (11, 21))


@pytest.mark.parametrize("visit", ["2026-12-10", "2026-12-11"])
def test_stale_hinglish(data, visit):
    data["inbox"] = [data["inbox"][23]]
    ticket = next(t for t in data["open_tickets_export"]["tickets"] if t["ticket"] == "SR-40133")
    ticket["visit_date"] = visit
    rows, report = process(data)
    reply = rows[0]["draft_reply"]
    assert "Possibly stale" in reply and "agent approval" in reply
    assert "Hinglish" in report and "your visit" in reply and visit in reply

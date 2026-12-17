"""RFC 5545 .ics calendar file exporter with 24-hour VALARM reminders."""

import uuid
from datetime import datetime, timedelta
from typing import Dict, List


def _escape_ics(value: str) -> str:
    return value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def export_to_ics(events: List[Dict], output_path: str = "all_classes.ics") -> str:
    """Write extracted academic deadlines to a standards-compliant .ics file."""
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//AI Syllabus Assistant//Academic Calendar//EN",
        "CALSCALE:GREGORIAN",
    ]
    now_stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")

    for ev in events:
        try:
            start_dt = datetime.strptime(ev["date"], "%Y-%m-%d")
        except Exception:
            continue
        end_dt = start_dt + timedelta(days=1)
        summary = f"[{ev.get('course', 'Course')}] {ev.get('title', 'Deadline')}"
        desc = f"Category: {ev.get('category', 'Other')}\n{ev.get('description', '')}"

        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{uuid.uuid4()}@syllabus-assistant",
            f"DTSTAMP:{now_stamp}",
            f"DTSTART;VALUE=DATE:{start_dt.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{end_dt.strftime('%Y%m%d')}",
            f"SUMMARY:{_escape_ics(summary)}",
            f"DESCRIPTION:{_escape_ics(desc)}",
            "BEGIN:VALARM",
            "TRIGGER:-P1D",
            "ACTION:DISPLAY",
            f"DESCRIPTION:Reminder: {_escape_ics(summary)}",
            "END:VALARM",
            "END:VEVENT",
        ])

    lines.append("END:VCALENDAR")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\r\n".join(lines) + "\r\n")
    return output_path

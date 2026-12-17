"""Google Calendar API OAuth2 sync with duplicate prevention."""

import os
from datetime import datetime, timedelta
from typing import Dict, List

SCOPES = ["https://www.googleapis.com/auth/calendar.events"]


def sync_events_to_google_calendar(
    events: List[Dict],
    credentials_path: str = "credentials.json",
    token_path: str = "token.json",
    calendar_id: str = "primary",
) -> int:
    """Authenticate via OAuth2 and insert non-duplicate all-day deadline events."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(credentials_path):
                raise FileNotFoundError(
                    f"Missing {credentials_path}. Download OAuth client credentials from Google Cloud Console."
                )
            flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, "w", encoding="utf-8") as token_file:
            token_file.write(creds.to_json())

    service = build("calendar", "v3", credentials=creds)
    created = 0

    for ev in events:
        try:
            start_dt = datetime.strptime(ev["date"], "%Y-%m-%d")
        except Exception:
            continue
        end_dt = start_dt + timedelta(days=1)
        summary = f"[{ev.get('course', 'Course')}] {ev.get('title', 'Deadline')}"

        # Check for existing event with identical summary on that date
        existing = service.events().list(
            calendarId=calendar_id,
            q=summary,
            timeMin=f"{ev['date']}T00:00:00Z",
            timeMax=f"{end_dt.strftime('%Y-%m-%d')}T00:00:00Z",
            singleEvents=True,
        ).execute().get("items", [])

        if any(item.get("summary") == summary for item in existing):
            continue

        body = {
            "summary": summary,
            "description": f"Category: {ev.get('category', 'Other')}\n{ev.get('description', '')}",
            "start": {"date": ev["date"]},
            "end": {"date": end_dt.strftime("%Y-%m-%d")},
            "reminders": {"useDefault": False, "overrides": [{"method": "popup", "minutes": 1440}]},
        }
        service.events().insert(calendarId=calendar_id, body=body).execute()
        created += 1

    return created

"""CLI runner for AI Syllabus Assistant & Calendar Automator."""

import argparse
import os
from pathlib import Path
from dotenv import load_dotenv

from src.pdf_loader import extract_text, chunk_text
from src.rag_retriever import retrieve_relevant_chunks
from src.extractor import extract_deadlines
from src.ics_exporter import export_to_ics
from src.gcal_sync import sync_events_to_google_calendar

load_dotenv()


def process_path(input_path: str, default_year: int):
    target = Path(input_path)
    syllabus_files = [target] if target.is_file() else sorted(
        p for p in target.iterdir() if p.suffix.lower() in (".pdf", ".docx", ".txt")
    )
    if not syllabus_files:
        raise FileNotFoundError(f"No .pdf, .docx, or .txt syllabi found in {input_path}")

    all_events = []
    for file_path in syllabus_files:
        print(f"Processing {file_path.name}...")
        raw_text = extract_text(str(file_path))
        chunks = chunk_text(raw_text)
        relevant = retrieve_relevant_chunks(chunks, top_k=6)
        events = extract_deadlines(relevant, filename=file_path.name, default_year=default_year)
        print(f"  -> Found {len(events)} deadlines")
        all_events.extend(events)

    return all_events


def main():
    parser = argparse.ArgumentParser(description="Extract syllabus deadlines to .ics and Google Calendar.")
    parser.add_argument("--input", required=True, help="Path to a syllabus file or directory of syllabi.")
    parser.add_argument("--output", default="all_classes.ics", help="Output .ics filename.")
    parser.add_argument("--year", type=int, default=int(os.getenv("DEFAULT_YEAR", "2026")))
    parser.add_argument("--sync-gcal", action="store_true", help="Also push events to Google Calendar API.")
    args = parser.parse_args()

    events = process_path(args.input, default_year=args.year)
    ics_path = export_to_ics(events, output_path=args.output)
    print(f"Exported {len(events)} total deadlines to {ics_path}")

    if args.sync_gcal:
        creds = os.getenv("GOOGLE_CREDENTIALS_PATH", "credentials.json")
        added = sync_events_to_google_calendar(events, credentials_path=creds)
        print(f"Synced {added} new events to Google Calendar.")


if __name__ == "__main__":
    main()

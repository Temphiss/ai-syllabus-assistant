"""LLM-powered (Gemini) + NLP regex fallback deadline extractor."""

import json
import os
import re
from typing import Dict, List
from dateutil import parser as date_parser
from dotenv import load_dotenv

load_dotenv()

try:
    from google import genai
except ImportError:
    genai = None


EXTRACTION_PROMPT = """You are an academic calendar assistant.
Extract EVERY exam, midterm, final, quiz, assignment, lab, and project deadline from the syllabus excerpts below.
Return ONLY a valid JSON array of objects with these exact keys:
- "course": string (e.g., "CS 141")
- "title": string (concise event name, e.g., "Midterm Exam 1")
- "category": one of ["Exam", "Quiz", "Assignment", "Project", "Lab", "Other"]
- "date": ISO date string "YYYY-MM-DD" (assume year {default_year} if omitted)
- "description": short notes or grade weight if mentioned

Syllabus excerpts (filename: {filename}):
"""


def extract_deadlines(context_chunks: List[str], filename: str, default_year: int = 2026) -> List[Dict]:
    """Extract structured deadline events via Gemini LLM, falling back to NLP regex if no API key."""
    combined_text = "\n---\n".join(context_chunks)
    api_key = os.getenv("GEMINI_API_KEY")

    if api_key and genai is not None:
        try:
            client = genai.Client(api_key=api_key)
            prompt = EXTRACTION_PROMPT.format(default_year=default_year, filename=filename) + combined_text
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config={"response_mime_type": "application/json"},
            )
            events = json.loads(response.text)
            if isinstance(events, list):
                return events
        except Exception as exc:
            print(f"[WARN] LLM extraction failed ({exc}); using NLP regex fallback.")

    return _nlp_regex_fallback(combined_text, filename, default_year)


def _nlp_regex_fallback(text: str, filename: str, default_year: int) -> List[Dict]:
    """Deterministic NLP fallback scanning lines containing dates + academic keywords."""
    keywords = ("exam", "midterm", "final", "quiz", "homework", "hw", "assignment", "project", "lab", "due", "paper")
    date_pattern = re.compile(
        r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}(?:,?\s+\d{4})?"
        r"|\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b",
        re.IGNORECASE,
    )
    course = os.path.splitext(os.path.basename(filename))[0]
    events = []

    for line in text.splitlines():
        lower = line.lower()
        if not any(k in lower for k in keywords):
            continue
        match = date_pattern.search(line)
        if not match:
            continue
        try:
            dt = date_parser.parse(match.group(0), default=date_parser.parse(f"{default_year}-01-01"))
            category = "Exam" if any(k in lower for k in ("exam", "midterm", "final")) else "Assignment"
            events.append({
                "course": course,
                "title": line.strip()[:90],
                "category": category,
                "date": dt.strftime("%Y-%m-%d"),
                "description": f"Extracted from {filename}",
            })
        except Exception:
            continue

    return events

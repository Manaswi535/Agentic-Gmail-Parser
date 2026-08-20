import requests
import re
from datetime import datetime


class ThreadSummariser:
    def __init__(self, model="qwen3:1.7b"):
        self.model = model
        self.api_url = "http://localhost:11434/api/generate"

    def summarise_thread(self, thread_data: dict) -> dict:
        subject = thread_data["subject"]
        body = thread_data["full_body"]

        prompt = f"""
Summarise the following Gmail thread in under 120 words for a C-suite reader.

STRICT STRUCTURE (use exactly these headings):
Reason for thread:
Key decisions:
Next actions:
Senders:
Date range:

Thread subject: {subject}
Thread content:
{body[:3000]}
"""

        response = requests.post(
            self.api_url,
            json={
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.7, "top_p": 0.9, "num_predict": 256},
            },
            timeout=45,
        )

        summary = response.json().get("response", "").strip()

        # Enforce ≤120 words
        words = summary.split()
        if len(words) > 120:
            summary = " ".join(words[:120])

        return {
            "thread_id": thread_data["thread_id"],
            "subject": subject,
            "summary": summary,
        }

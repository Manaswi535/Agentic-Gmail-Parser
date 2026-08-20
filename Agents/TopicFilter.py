import json
import re
import requests


class TopicFilter:
    def __init__(self, model="qwen3:1.7b"):
        self.model = model
        self.api_url = "http://localhost:11434/api/generate"

    def classify_thread(self, subject: str, body: str, topic: str) -> dict:
        prompt = f"""
You are an e-mail triage classifier.
Return STRICT JSON only: {{"relevant": true/false}}

A thread is relevant if the subject or body clearly relates to "{topic}".

Subject: {subject}
Body: {body[:600]}
"""

        response = requests.post(
            self.api_url,
            json={
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.3, "top_p": 0.9, "num_predict": 128},
            },
            timeout=120,
        )

        text = response.json().get("response", "").strip()

        match = re.search(r'\{[^}]*"relevant"[^}]*\}', text)
        if match:
            return json.loads(match.group())

        return {"relevant": False}

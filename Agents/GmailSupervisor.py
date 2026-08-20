import os
import sqlite3
import json
import time
import re
import base64
from datetime import datetime
from typing import Dict, Optional

# ✅ FIXED: package-safe imports
# ONLY CHANGE IS IMPORTS – logic stays the same
from .MailFetcher import MailFetcher
from .TopicFilter import TopicFilter
from .ThreadSummariser import ThreadSummariser


DB_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../Persistence/database.db")
)

TOKEN_PATH = "../Secrets/token.json"
CLIENT_SECRET_PATH = "../Secrets/client_secret.json"


class GmailSupervisor:
    def __init__(self, topic: str, output_mode: str = "json"):
        self.topic = topic
        self.output_mode = output_mode

        self._check_authentication_files()

        # Initialize MailFetcher
        self.fetcher = MailFetcher()

        # Database
        self.conn = sqlite3.connect(DB_PATH)
        self.cursor = self.conn.cursor()

        self.metrics = {
            "threads_scanned": 0,
            "threads_matched": 0,
            "summaries_created": 0,
            "model_tokens": 0,
            "processing_time": 0,
        }

        self.topic_filter_class = TopicFilter
        self.summariser_class = ThreadSummariser

        self._create_table()

    # ---------------- AUTH CHECK ----------------

    def _check_authentication_files(self):
        script_dir = os.path.dirname(os.path.abspath(__file__))
        token_path = os.path.join(script_dir, TOKEN_PATH)
        client_secret_path = os.path.join(script_dir, CLIENT_SECRET_PATH)

        os.makedirs(os.path.dirname(token_path), exist_ok=True)

        if not os.path.exists(client_secret_path):
            raise FileNotFoundError(
                f"client_secret.json not found at {client_secret_path}"
            )

        if not os.path.exists(token_path):
            print("⚠️ token.json not found. Run authenticate.py first.")

    # ---------------- DB ----------------

    def _create_table(self):
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS summaries (
                thread_id TEXT PRIMARY KEY,
                subject TEXT,
                snippet TEXT,
                summary TEXT,
                timestamp TEXT
            )
            """
        )
        self.conn.commit()

    # ---------------- EXTRACTION ----------------

    def _extract_subject(self, thread: Dict) -> str:
        for msg in thread.get("messages", []):
            for h in msg.get("payload", {}).get("headers", []):
                if h.get("name", "").lower() == "subject":
                    return h.get("value", "No Subject")
        return "No Subject"

    def _extract_message_body(self, message: Dict) -> str:
        def walk(part):
            text = ""
            mime = part.get("mimeType", "")
            body = part.get("body", {}).get("data")

            if body and mime in ("text/plain", "text/html"):
                decoded = base64.urlsafe_b64decode(body).decode(
                    "utf-8", errors="ignore"
                )
                if mime == "text/html":
                    decoded = re.sub(r"<[^>]+>", " ", decoded)
                return decoded

            for p in part.get("parts", []):
                text += walk(p)
            return text

        return walk(message.get("payload", {})).strip()

    def _extract_full_content_from_thread(self, thread: Dict) -> str:
        return "\n\n".join(
            filter(
                None,
                [
                    self._extract_message_body(m)
                    for m in thread.get("messages", [])
                ],
            )
        )

    # ---------------- CLASSIFICATION ----------------

    def _quick_keyword_check(self, subject: str, content: str) -> bool:
        text = f"{subject} {content}".lower()
        return any(word in text for word in self.topic.lower().split())

    def _classify_thread(self, thread_data: Dict) -> bool:
        if self._quick_keyword_check(
            thread_data["subject"], thread_data["full_body"]
        ):
            return True

        classifier = self.topic_filter_class()
        result = classifier.classify_thread(
            thread_data["subject"], thread_data["full_body"], self.topic
        )
        return bool(result.get("relevant", False))

    # ---------------- SUMMARY ----------------

    def _summarize_thread(self, thread_data: Dict) -> str:
        summariser = self.summariser_class()
        result = summariser.summarise_thread(thread_data)

        summary = result.get("summary", "")
        self.metrics["model_tokens"] += len(summary.split())
        return summary[:1200]  # safety guard

    # ---------------- PIPELINE ----------------

    def process_threads(self, max_results=10, force_reprocess=False):
        start = time.time()
        threads = self.fetcher.fetch_threads(max_results=max_results)

        self.metrics["threads_scanned"] = len(threads)
        results = []

        for t in threads:
            thread_id = t["id"]

            if not force_reprocess and self._already_processed(thread_id):
                continue

            full_thread = self.fetcher.fetch_full_thread(thread_id)
            thread_data = {
                "thread_id": thread_id,
                "subject": self._extract_subject(full_thread),
                "snippet": full_thread.get("snippet", ""),
                "full_body": self._extract_full_content_from_thread(full_thread),
            }

            if self._classify_thread(thread_data):
                self.metrics["threads_matched"] += 1
                summary = self._summarize_thread(thread_data)
                self._save_summary(thread_data, summary)
                self.metrics["summaries_created"] += 1
                results.append(thread_data | {"summary": summary})

        self.metrics["processing_time"] = round(time.time() - start, 2)
        return {"metrics": self.metrics, "results": results}

    # ---------------- DB HELPERS ----------------

    def _already_processed(self, thread_id):
        self.cursor.execute(
            "SELECT 1 FROM summaries WHERE thread_id=?", (thread_id,)
        )
        return self.cursor.fetchone() is not None

    def _save_summary(self, data: Dict, summary: str):
        self.cursor.execute(
            """
            INSERT OR REPLACE INTO summaries
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                data["thread_id"],
                data["subject"],
                data["snippet"],
                summary,
                datetime.utcnow().isoformat(),
            ),
        )
        self.conn.commit()

    def close(self):
        self.conn.close()


def main():
    print("📧 Gmail Supervisor")
    topic = input("Topic: ").strip()

    supervisor = GmailSupervisor(topic)
    output = supervisor.process_threads(max_results=10)
    print(json.dumps(output, indent=2))
    supervisor.close()


if __name__ == "__main__":
    main()

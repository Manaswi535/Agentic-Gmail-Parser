import os
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials


class MailFetcher:
    def __init__(self):
        token_path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "../Secrets/token.json")
        )

        if not os.path.exists(token_path):
            raise FileNotFoundError(
                f"token.json not found at {token_path}. Run authenticate.py first."
            )

        self.creds = Credentials.from_authorized_user_file(
            token_path,
            ["https://www.googleapis.com/auth/gmail.readonly"],
        )

        self.service = build("gmail", "v1", credentials=self.creds)

    def fetch_threads(self, label_ids=None, max_results=10):
        response = (
            self.service.users()
            .threads()
            .list(
                userId="me",
                labelIds=label_ids,
                maxResults=max_results,
            )
            .execute()
        )
        return response.get("threads", [])

    def fetch_full_thread(self, thread_id: str):
        return (
            self.service.users()
            .threads()
            .get(userId="me", id=thread_id, format="full")
            .execute()
        )

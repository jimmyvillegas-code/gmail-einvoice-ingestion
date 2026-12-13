"""MailSource backed by the Gmail API (OAuth 2.0, read-only)."""

import base64
from collections.abc import Iterator
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from invoice_ingestion.adapters import GmailOAuthCredentials


class GmailMailSource:
    _SCOPES = ("https://www.googleapis.com/auth/gmail.readonly",)
    _TOKEN_URI = "https://oauth2.googleapis.com/token"
    _PAGE_SIZE = 100

    def __init__(self, credentials: GmailOAuthCredentials, service: Any = None) -> None:
        self._service = service or self._build_service(credentials)

    @classmethod
    def _build_service(cls, credentials: GmailOAuthCredentials) -> Any:
        oauth = Credentials(
            None,
            refresh_token=credentials.refresh_token,
            client_id=credentials.client_id,
            client_secret=credentials.client_secret,
            token_uri=cls._TOKEN_URI,
            scopes=list(cls._SCOPES),
        )
        oauth.refresh(Request())
        return build("gmail", "v1", credentials=oauth, cache_discovery=False)

    def list_message_ids(self, query: str) -> Iterator[str]:
        page_token: str | None = None
        while True:
            request = (
                self._service.users()
                .messages()
                .list(
                    userId="me",
                    q=query,
                    pageToken=page_token,
                    maxResults=self._PAGE_SIZE,
                )
            )
            response = request.execute()
            for reference in response.get("messages", []):
                yield str(reference["id"])
            page_token = response.get("nextPageToken")
            if not page_token:
                return

    def fetch_raw(self, message_id: str) -> bytes:
        request = self._service.users().messages().get(userId="me", id=message_id, format="raw")
        raw = str(request.execute()["raw"])
        return base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))

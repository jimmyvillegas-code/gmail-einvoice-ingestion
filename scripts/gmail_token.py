"""Authorizes read-only access to a Gmail mailbox and writes the credentials the collector needs."""

import argparse
import json
import pathlib
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


class GmailTokenGenerator:
    def __init__(self, client_secrets: pathlib.Path, output: pathlib.Path) -> None:
        self._client_secrets = client_secrets
        self._output = output

    def run(self) -> int:
        if not self._client_secrets.is_file():
            print(f"Missing {self._client_secrets}: download the OAuth client (Desktop app) JSON from Google Cloud.")
            return 1
        flow = InstalledAppFlow.from_client_secrets_file(str(self._client_secrets), SCOPES)
        credentials = flow.run_local_server(port=0, access_type="offline", prompt="consent")
        if not credentials.refresh_token:
            print("Google did not return a refresh token; remove the app access in your Google account and retry.")
            return 1
        payload = {
            "client_id": credentials.client_id,
            "client_secret": credentials.client_secret,
            "refresh_token": credentials.refresh_token,
        }
        self._output.write_text(json.dumps(payload, indent=2))
        self._output.chmod(0o600)
        print(f"Credentials written to {self._output} (git-ignored). Next: make gmail-secret")
        return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-secrets", type=pathlib.Path, default=pathlib.Path("client_secret.json"))
    parser.add_argument("--output", type=pathlib.Path, default=pathlib.Path("gmail-credentials.json"))
    arguments = parser.parse_args()
    generator = GmailTokenGenerator(client_secrets=arguments.client_secrets, output=arguments.output)
    sys.exit(generator.run())

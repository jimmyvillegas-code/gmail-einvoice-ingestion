"""Loads the Gmail OAuth credentials from AWS Secrets Manager."""

import dataclasses
import json
from typing import Any


@dataclasses.dataclass(frozen=True, slots=True)
class GmailOAuthCredentials:
    client_id: str
    client_secret: str
    refresh_token: str


class SecretsManagerGmailCredentials:
    def __init__(self, client: Any, secret_id: str) -> None:
        self._client = client
        self._secret_id = secret_id

    def load(self) -> GmailOAuthCredentials:
        secret = json.loads(self._client.get_secret_value(SecretId=self._secret_id)["SecretString"])
        return GmailOAuthCredentials(secret["client_id"], secret["client_secret"], secret["refresh_token"])

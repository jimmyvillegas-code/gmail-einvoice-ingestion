"""Lifecycle of an e-mail inside the system."""

import enum


class MailStatus(enum.StrEnum):
    DOWNLOADED = "DOWNLOADED"
    PROCESSED = "PROCESSED"

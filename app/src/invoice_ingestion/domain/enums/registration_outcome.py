"""Result of registering a document."""

import enum


class RegistrationOutcome(enum.StrEnum):
    CREATED = "CREATED"
    DUPLICATE = "DUPLICATE"

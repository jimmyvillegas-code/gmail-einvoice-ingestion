"""Business rule violations."""


class DomainError(Exception):
    """Base class for business errors."""


class InvalidValueError(DomainError):
    """A value object received invalid data."""


class InvalidDocumentError(DomainError):
    """The XML is not a supported UBL electronic document."""


class MissingCufeError(DomainError):
    """The document declares no UUID (CUFE/CUDE), so it cannot be identified or deduplicated."""


class InvalidStorageKeyError(DomainError):
    """The object key does not belong to an e-mail stored by the system."""

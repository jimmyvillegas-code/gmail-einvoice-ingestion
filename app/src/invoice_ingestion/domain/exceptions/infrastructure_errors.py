"""Failures of external systems, translated so the domain never sees an SDK exception."""


class InfrastructureError(Exception):
    """Transient failure of an external service (S3, DynamoDB, Gmail): the message must be retried."""

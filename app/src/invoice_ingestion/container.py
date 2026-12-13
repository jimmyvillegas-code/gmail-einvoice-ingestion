"""Composition root: wires the services to the real AWS and Gmail implementations."""

import functools
from typing import Any

import boto3

from invoice_ingestion.adapters import (
    EmailAttachmentReader,
    GmailMailSource,
    LibarchiveExtractor,
    S3ObjectStore,
    SecretsManagerGmailCredentials,
    SystemClock,
    UblDocumentParser,
)
from invoice_ingestion.config import Settings
from invoice_ingestion.domain.services import CollectEmailsService, DocumentRegistrationService, ProcessEmailService
from invoice_ingestion.repositories import (
    DynamoDbDocumentRepository,
    DynamoDbMailRepository,
    DynamoDbOccurrenceRepository,
    DynamoDbSyncCursorRepository,
    DynamoDbTable,
)


class Container:
    @staticmethod
    @functools.cache
    def settings() -> Settings:
        return Settings.from_env()

    @staticmethod
    @functools.cache
    def clock() -> SystemClock:
        return SystemClock()

    @staticmethod
    @functools.cache
    def table() -> DynamoDbTable:
        resource: Any = boto3.resource("dynamodb")
        return DynamoDbTable(resource.Table(Container.settings().table_name))

    @staticmethod
    @functools.cache
    def object_store() -> S3ObjectStore:
        return S3ObjectStore(boto3.client("s3"), Container.settings().bucket_name)

    @staticmethod
    def collect_emails_service() -> CollectEmailsService:
        settings = Container.settings()
        credentials = SecretsManagerGmailCredentials(
            client=boto3.client("secretsmanager"),
            secret_id=settings.gmail_secret_id,
        )
        return CollectEmailsService(
            mailbox=settings.mailbox_id,
            base_query=settings.gmail_query,
            lookback_days=settings.lookback_days,
            source=GmailMailSource(credentials.load()),
            store=Container.object_store(),
            mails=DynamoDbMailRepository(Container.table(), Container.clock()),
            cursors=DynamoDbSyncCursorRepository(Container.table(), Container.clock()),
            clock=Container.clock(),
        )

    @staticmethod
    @functools.cache
    def process_email_service() -> ProcessEmailService:
        registration = DocumentRegistrationService(
            documents=DynamoDbDocumentRepository(Container.table(), Container.clock()),
            occurrences=DynamoDbOccurrenceRepository(Container.table(), Container.clock()),
        )
        return ProcessEmailService(
            store=Container.object_store(),
            reader=EmailAttachmentReader(),
            extractor=LibarchiveExtractor(),
            parser=UblDocumentParser(),
            registration=registration,
            mails=DynamoDbMailRepository(Container.table(), Container.clock()),
        )

"""Docker image entry point: CMD ["collector.handler"]."""

from invoice_ingestion.entrypoints import collector_handler as handler

__all__ = ["handler"]

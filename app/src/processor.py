"""Docker image entry point: image_config.command = ["processor.handler"]."""

from invoice_ingestion.entrypoints import processor_handler as handler

__all__ = ["handler"]

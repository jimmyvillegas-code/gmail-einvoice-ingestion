"""Shared access to the DynamoDB single table (partition key: pk)."""

from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

from invoice_ingestion.domain.exceptions import InfrastructureError

Item = dict[str, Any]


class DynamoDbTable:
    def __init__(self, table: Any) -> None:
        self._table = table

    def get(self, pk: str) -> Item | None:
        try:
            item: Item | None = self._table.get_item(Key={"pk": pk}).get("Item")
        except (ClientError, BotoCoreError) as error:
            raise InfrastructureError(f"DynamoDB get_item {pk}") from error
        return item

    def put(self, item: Item) -> None:
        try:
            self._table.put_item(Item=item)
        except (ClientError, BotoCoreError) as error:
            raise InfrastructureError(f"DynamoDB put_item {item.get('pk')}") from error

    def put_if_absent(self, item: Item) -> bool:
        try:
            self._table.put_item(Item=item, ConditionExpression="attribute_not_exists(pk)")
        except ClientError as error:
            if error.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                return False
            raise InfrastructureError(f"DynamoDB put_item {item.get('pk')}") from error
        except BotoCoreError as error:
            raise InfrastructureError(f"DynamoDB put_item {item.get('pk')}") from error
        return True

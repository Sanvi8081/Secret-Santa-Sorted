"""DynamoDB access is intentionally not configured yet.

The table schema is still being designed, so this module does not reference any
table, key, index, or table name.
"""

from app.config import get_settings


def get_dynamodb_resource():
    """Create a DynamoDB resource using the default AWS credential chain."""
    import boto3

    settings = get_settings()
    return boto3.resource("dynamodb", region_name=settings.aws_region)


# TODO: Add table-specific helpers only after the DynamoDB schema is shared.
# TODO: Add table name, key schema, indexes, and access patterns later.

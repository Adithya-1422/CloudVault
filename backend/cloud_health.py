
from cloud_storage import s3, BUCKET_NAME
from cloud_database import dynamodb, TABLE_NAME
from lambda_handler import lambda_handler
from database import get_connection


def check_cloud_services():
    services = {}

    # S3 health check
    try:
        s3.head_bucket(Bucket=BUCKET_NAME)
        services["Amazon S3"] = "Connected"
    except Exception:
        services["Amazon S3"] = "Offline"

    # DynamoDB health check
    try:
        table = dynamodb.Table(TABLE_NAME)
        table.load()

        services["DynamoDB"] = (
            "Connected"
            if table.table_status == "ACTIVE"
            else "Offline"
        )
    except Exception:
        services["DynamoDB"] = "Offline"

    # Lambda handler availability
    services["AWS Lambda"] = (
        "Local Handler Ready"
        if callable(lambda_handler)
        else "Offline"
    )

    # FastAPI availability
    services["API Gateway"] = "Local API Active"

    # SQLite health check
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")

        services["SQLite"] = "Connected"
    except Exception:
        services["SQLite"] = "Offline"

    return {
        "environment": "Local AWS Simulation",
        "services": services
    }

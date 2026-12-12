
import boto3
from botocore.exceptions import ClientError

AWS_ENDPOINT = "http://127.0.0.1:5000"
TABLE_NAME = "cloudvault-documents"

dynamodb = boto3.resource(
    "dynamodb",
    endpoint_url=AWS_ENDPOINT,
    aws_access_key_id="testing",
    aws_secret_access_key="testing",
    region_name="us-east-1"
)


def initialize_database():
    table = dynamodb.Table(TABLE_NAME)

    try:
        table.load()

    except ClientError as error:
        if error.response["Error"]["Code"] != "ResourceNotFoundException":
            raise

        table = dynamodb.create_table(
            TableName=TABLE_NAME,
            KeySchema=[
                {
                    "AttributeName": "id",
                    "KeyType": "HASH"
                }
            ],
            AttributeDefinitions=[
                {
                    "AttributeName": "id",
                    "AttributeType": "S"
                }
            ],
            BillingMode="PAY_PER_REQUEST"
        )

        table.wait_until_exists()

    print("CloudVault DynamoDB initialized successfully")

    return table


def save_cloud_document(document):
    table = initialize_database()
    table.put_item(Item=document)


def get_cloud_document(document_id):
    table = initialize_database()

    response = table.get_item(
        Key={"id": document_id}
    )

    return response.get("Item")


def list_cloud_documents():
    table = initialize_database()
    response = table.scan()
    documents = response.get("Items", [])

    while "LastEvaluatedKey" in response:
        response = table.scan(
            ExclusiveStartKey=response["LastEvaluatedKey"]
        )
        documents.extend(response.get("Items", []))

    return documents


if __name__ == "__main__":
    table = initialize_database()

    print("Table Name:", TABLE_NAME)
    print("Table Status:", table.table_status)
    print("Total Documents:", len(list_cloud_documents()))
def delete_cloud_document(document_id):
    table = initialize_database()

    table.delete_item(
        Key={"id": document_id}
    )
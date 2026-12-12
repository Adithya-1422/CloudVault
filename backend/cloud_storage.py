
import boto3
from botocore.config import Config

AWS_ENDPOINT = "http://127.0.0.1:5000"
BUCKET_NAME = "cloudvault-documents"

s3 = boto3.client(
    "s3",
    endpoint_url=AWS_ENDPOINT,
    aws_access_key_id="testing",
    aws_secret_access_key="testing",
    region_name="us-east-1",
    config=Config(
        s3={"addressing_style": "path"},
        connect_timeout=5,
        read_timeout=10,
        retries={"max_attempts": 1}
    )
)


# Initialize S3 bucket
def initialize_storage():
    buckets = s3.list_buckets()["Buckets"]

    if not any(
        bucket["Name"] == BUCKET_NAME
        for bucket in buckets
    ):
        s3.create_bucket(Bucket=BUCKET_NAME)

    print("CloudVault S3 storage initialized successfully")


# Upload document
def upload_to_s3(file_path, object_key):
    s3.upload_file(
        str(file_path),
        BUCKET_NAME,
        object_key
    )

    return object_key


# Download document
def download_from_s3(object_key, destination):
    s3.download_file(
        BUCKET_NAME,
        object_key,
        str(destination)
    )


# List stored documents
def list_s3_documents():
    paginator = s3.get_paginator("list_objects_v2")

    documents = []

    for page in paginator.paginate(Bucket=BUCKET_NAME):
        documents.extend(page.get("Contents", []))

    return documents


# Delete document
def delete_from_s3(object_key):
    s3.delete_object(
        Bucket=BUCKET_NAME,
        Key=object_key
    )


# Test storage
if __name__ == "__main__":
    initialize_storage()

    print("Available S3 buckets:")

    for bucket in s3.list_buckets()["Buckets"]:
        print(bucket["Name"])

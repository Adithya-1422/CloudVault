
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote_plus
from uuid import UUID

from activity_logger import log_activity
from cloud_storage import download_from_s3, BUCKET_NAME
from cloud_database import save_cloud_document
from processor import process_document
from database import update_document, get_documents
from ownership import get_document_owner


def safe_log(
    action,
    message,
    level="INFO",
    owner_id=None
):
    try:
        log_activity(
            action,
            message,
            level,
            owner_id=owner_id
        )

    except Exception as error:
        print(f"Activity logging failed: {error}")


def lambda_handler(event, context=None):

    results = []

    for record in event.get("Records", []):

        bucket = record["s3"]["bucket"]["name"]

        object_key = unquote_plus(
            record["s3"]["object"]["key"]
        )

        if bucket != BUCKET_NAME:
            raise ValueError("Unexpected S3 bucket")

        document_id = str(
            UUID(Path(object_key).stem)
        )

        # Retrieve document owner
        owner_id = get_document_owner(document_id)

        # Download and process document
        try:
            with TemporaryDirectory() as temp_dir:

                destination = (
                    Path(temp_dir) /
                    Path(object_key).name
                )

                download_from_s3(
                    object_key,
                    destination
                )

                result = process_document(destination)

                update_document(
                    document_id,
                    result
                )

            safe_log(
                "PROCESSING",
                f"Document processed: {object_key}",
                "SUCCESS",
                owner_id=owner_id
            )

            print(f"Lambda processed: {document_id}")

        except Exception as error:

            update_document(document_id, {
                "status": "failed",
                "category": "Unknown"
            })

            safe_log(
                "PROCESSING",
                f"Document processing failed: {document_id}",
                "ERROR",
                owner_id=owner_id
            )

            print(f"Lambda processing failed: {error}")

        # Retrieve updated document metadata
        document = next(
            (
                doc for doc in get_documents()
                if doc["id"] == document_id
            ),
            None
        )

        # Synchronize metadata with DynamoDB
        if document:

            metadata = {
                key: value
                for key, value in document.items()
                if key != "extracted_text"
            }

            metadata["object_key"] = object_key
            metadata["owner_id"] = owner_id

            try:

                save_cloud_document(metadata)

                safe_log(
                    "DYNAMODB",
                    f"Metadata synchronized: {document_id}",
                    "SUCCESS",
                    owner_id=owner_id
                )

                print(
                    f"DynamoDB synchronized: {document_id}"
                )

            except Exception as error:

                safe_log(
                    "DYNAMODB",
                    f"Metadata synchronization failed: {document_id}",
                    "ERROR",
                    owner_id=owner_id
                )

                print(f"DynamoDB sync failed: {error}")

            results.append({
                "document_id": document_id,
                "status": document["status"]
            })

    return {
        "processed_records": len(results),
        "results": results
    }

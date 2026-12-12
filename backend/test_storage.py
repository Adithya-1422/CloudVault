from cloud_storage import (
    initialize_storage,
    list_s3_documents,
    BUCKET_NAME
)

initialize_storage()

documents = list_s3_documents()

print("\nBucket:", BUCKET_NAME)
print("Total stored documents:", len(documents))
print("-" * 60)

for doc in documents:
    print("Object Key:", doc["Key"])
    print("Size:", round(doc["Size"] / 1024, 2), "KB")
    print("Last Modified:", doc["LastModified"])
    print("-" * 60)

if not documents:
    print("No documents found in S3.")
from security import OriginProtectionMiddleware
from ownership import (
    initialize_ownership,
    assign_document_owner,
    owns_document,
    get_owned_document_ids
)
import os
from pathlib import Path
from uuid import uuid4
from urllib.parse import quote_plus

from dotenv import load_dotenv
from starlette.middleware.sessions import SessionMiddleware

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    HTTPException,
    BackgroundTasks,
    Depends
)

from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

from auth_routes import router as auth_router
from auth_routes import require_auth

from cloud_health import check_cloud_services
from activity_logger import log_activity, get_activity_logs

from database import (
    init_db,
    add_document,
    get_documents,
    update_document,
    delete_document
)

from cloud_storage import (
    BUCKET_NAME,
    initialize_storage,
    upload_to_s3,
    delete_from_s3
)

from cloud_database import (
    save_cloud_document,
    delete_cloud_document
)

from lambda_handler import lambda_handler


app = FastAPI(
    title="CloudVault API",
    description="Serverless Document Processing Platform",
    version="1.0.0"
)


# Initialize database and environment

init_db()
initialize_ownership()

load_dotenv(
    Path(__file__).resolve().parent / ".env"
)

SESSION_SECRET = os.environ["SESSION_SECRET"]


# Session authentication

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    session_cookie="cloudvault_session",
    max_age=86400,
    same_site="lax",
    https_only=False
)


# Authentication routes

app.include_router(auth_router)
app.add_middleware(OriginProtectionMiddleware)


# CORS configuration

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Upload configuration

UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

ALLOWED_TYPES = {
    ".pdf",
    ".docx",
    ".png",
    ".jpg",
    ".jpeg"
}

MAX_SIZE = 10 * 1024 * 1024


# Public endpoints

@app.get("/")
def home():
    return {
        "message": "Welcome to CloudVault API",
        "status": "online",
        "version": "1.0.0"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "CloudVault Backend"
    }


# Protected statistics and document listing APIs

@app.get("/api/stats")
def get_stats(user: dict = Depends(require_auth)):

    owned_ids = get_owned_document_ids(user["id"])

    documents = [
        doc for doc in get_documents()
        if doc["id"] in owned_ids
    ]

    return {
        "total_documents": len(documents),
        "processed_documents": sum(
            doc["status"] == "processed"
            for doc in documents
        ),
        "pending_documents": sum(
            doc["status"] == "pending"
            for doc in documents
        ),
        "failed_documents": sum(
            doc["status"] == "failed"
            for doc in documents
        ),
        "total_storage_mb": round(
            sum(doc["size"] for doc in documents)
            / (1024 * 1024), 2
        )
    }


@app.get("/api/documents")
def list_documents(user: dict = Depends(require_auth)):

    owned_ids = get_owned_document_ids(user["id"])

    return [
        doc for doc in get_documents()
        if doc["id"] in owned_ids
    ]



# Background document processing


def run_document_processing(document_id, file_path):

    event = {
        "Records": [
            {
                "eventSource": "aws:s3",
                "eventName": "ObjectCreated:Put",
                "s3": {
                    "bucket": {
                        "name": BUCKET_NAME
                    },
                    "object": {
                        "key": quote_plus(file_path.name)
                    }
                }
            }
        ]
    }

    try:
        result = lambda_handler(event)

        print(f"Lambda execution result: {result}")

    except Exception as error:

        update_document(document_id, {
            "status": "failed",
            "category": "Unknown"
        })

        print(f"Lambda execution failed: {error}")


# Protected document upload API

@app.post("/api/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    user: dict = Depends(require_auth)
):
    filename = file.filename or "unknown"
    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type"
        )

    content = await file.read(MAX_SIZE + 1)

    if len(content) > MAX_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File exceeds 10 MB limit"
        )

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Empty file"
        )

    document_id = str(uuid4())
    file_path = UPLOAD_DIR / f"{document_id}{extension}"

    file_path.write_bytes(content)

    try:
        initialize_storage()

        upload_to_s3(
            file_path,
            file_path.name
        )

    except Exception as error:
        file_path.unlink(missing_ok=True)

        print(f"S3 upload failed: {error}")

        raise HTTPException(
            status_code=503,
            detail="Local cloud storage is unavailable"
        )

        add_document(
        document_id=document_id,
        filename=filename,
        size=len(content),
        status="pending",
        owner_id=user["id"]
    )

    try:
        save_cloud_document({
            "id": document_id,
            "owner_id": user["id"],
            "filename": filename,
            "size": len(content),
            "status": "pending",
            "category": "Unknown",
            "word_count": 0,
            "character_count": 0,
            "object_key": file_path.name
        })

    except Exception as error:
        print(f"DynamoDB sync failed: {error}")

    log_activity(
        "UPLOAD",
        f"Document uploaded: {filename}",
        "SUCCESS",
        owner_id=user["id"]
    )

    background_tasks.add_task(
        run_document_processing,
        document_id,
        file_path
    )

    return {
        "message": "Document uploaded successfully",
        "document_id": document_id,
        "filename": filename,
        "size": len(content),
        "status": "pending"
    }


# Protected document download API

@app.get("/api/documents/{document_id}/download")
def download_document(
    document_id: str,
    user: dict = Depends(require_auth)
):

    if not owns_document(document_id, user["id"]):
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    document = next(
        (
            doc for doc in get_documents()
            if doc["id"] == document_id
        ),
        None
    )

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    extension = Path(document["filename"]).suffix.lower()

    file_path = UPLOAD_DIR / f"{document['id']}{extension}"

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Original file not found"
        )

    return FileResponse(
        path=file_path,
        filename=document["filename"],
        media_type="application/octet-stream"
    )


# Protected document deletion API

@app.delete("/api/documents/{document_id}")
def remove_document(
    document_id: str,
    user: dict = Depends(require_auth)
):

    if not owns_document(document_id, user["id"]):
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    document = next(
        (
            doc for doc in get_documents()
            if doc["id"] == document_id
        ),
        None
    )

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    if document["status"] == "pending":
        raise HTTPException(
            status_code=409,
            detail="Cannot delete a pending document"
        )

    extension = Path(document["filename"]).suffix.lower()

    object_key = f"{document_id}{extension}"
    file_path = UPLOAD_DIR / object_key

    try:
        initialize_storage()

        delete_from_s3(object_key)
        delete_cloud_document(document_id)

        file_path.unlink(missing_ok=True)

        delete_document(document_id)

    except Exception as error:
        print(f"Deletion failed: {error}")

        raise HTTPException(
            status_code=503,
            detail="Unable to complete document deletion"
        )

    return {
        "message": "Document deleted successfully",
        "document_id": document_id
    }


# Protected activity logs API

@app.get("/api/logs")
def activity_logs(user: dict = Depends(require_auth)):
    return get_activity_logs(user["id"])


# Protected cloud monitoring API

@app.get(
    "/api/cloud-health",
    dependencies=[Depends(require_auth)]
)
def cloud_health():
    return check_cloud_services()

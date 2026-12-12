# CloudVault

**Local serverless document processing workspace**

CloudVault is a full-stack cloud computing portfolio project that demonstrates event-driven document processing, cloud-style object storage, metadata synchronization and account-based access control. It runs entirely on a local Windows computer using simulated AWS services, without an AWS account, payment details or cloud service charges.

## Features

- Upload PDF, DOCX, PNG, JPG and JPEG documents (up to 10 MiB per file).
- Extract embedded PDF text, read DOCX paragraphs and perform English OCR on images and scanned PDF pages.
- Classify documents using keyword rules; display word count, character count and extracted text.
- Track processing status, storage usage, document categories and service health.
- Register, sign in and sign out using signed HTTP-only session cookies and Argon2 password hashing.
- Restrict document listing, statistics, downloads, deletion and activity logs by account ownership.
- Search and filter documents; switch between light and dark wine-red themes.
- Start the local development stack using a Windows batch launcher.

## Architecture

```mermaid
flowchart TD
    U[Browser] -->|HTTP and session cookie| FE[Next.js UI :3000]
    FE -->|REST API| API[FastAPI :8000]
    API -->|Authentication and ownership| DB[(SQLite)]
    API -->|Original file| FS[Local uploads folder]
    API -->|Boto3 put object| S3[(Simulated Amazon S3)]
    API -->|Initial metadata| DDB[(Simulated DynamoDB)]
    API -->|BackgroundTasks and synthetic S3 event| LH[Local Lambda-style handler]
    LH -->|Boto3 get object| S3
    LH --> P[Text extraction, OCR and classification]
    P -->|Results and status| DB
    LH -->|Updated metadata| DDB
    LH -->|Owner-scoped activity logs| DB
    API -->|Health checks| S3
    API -->|Health checks| DDB
    subgraph M[Moto server :5000]
        S3
        DDB
    end
    classDef wine fill:#79233e,color:#ffffff,stroke:#49152a;
    classDef blush fill:#f9e7ec,color:#49152a,stroke:#a83c5d;
    class FE,API,LH wine;
    class S3,DDB,DB,FS,P blush;
```

The API stores the original document locally and in Moto's S3 emulator, records its owner and pending status in SQLite, and writes initial metadata to simulated DynamoDB. A FastAPI background task constructs an S3 event and invokes the Python handler directly. The handler retrieves the object, extracts and classifies its text, updates SQLite, synchronizes metadata and records activity logs. The UI polls for updated results and service health.

### AWS concepts demonstrated

| Cloud concept | Local implementation |
| --- | --- |
| Amazon S3 | Moto S3 endpoint via Boto3 |
| Amazon DynamoDB | Moto DynamoDB endpoint via Boto3 |
| AWS Lambda | Python handler called by FastAPI background tasks |
| Amazon API Gateway | FastAPI REST interface as a local analogue |
| Identity and access control | SQLite users, Argon2, signed sessions and ownership checks |
| Monitoring | Application activity logs and health checks |

No real AWS resources, Lambda deployments, API Gateway instances or managed cloud monitoring services are provisioned.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | Next.js, React, TypeScript, CSS, Lucide icons |
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| Cloud simulation | Moto, Boto3 |
| Persistence | SQLite, local filesystem |
| Document processing | pypdf, python-docx, Pillow, pypdfium2, pytesseract, Tesseract OCR |
| Authentication | pwdlib / Argon2, Starlette sessions, itsdangerous |

## Getting started (Windows)

Prerequisites: Git (for cloning), Node.js and npm compatible with the project's Next.js version, Python (developed with Python 3.13), and Tesseract OCR with English language data. Install Tesseract separately; check the executable path in `backend/processor.py` if your installation differs from the default project path `C:\Program Files\Tesseract-OCR\tesseract.exe`.

Open PowerShell in the project root after obtaining the repository.

### 1. Install frontend dependencies

```powershell
npm.cmd ci
```

### 2. Set up the Python environment

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If `python` is not on PATH, use the installed Python executable or `py -3.13` to create the virtual environment.

### 3. Create a private session secret

For a fresh installation only, run the following inside `backend`:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; from dotenv import set_key; set_key('.env', 'SESSION_SECRET', secrets.token_hex(32))"
```

Do not commit `backend/.env` or use a shared secret. Regenerating it invalidates existing signed sessions. The Boto3 clients must point to the local Moto endpoint, using dummy credentials rather than real AWS credentials.

### 4. Start the application

Return to the project root and double-click `start_cloudvault.bat`. The launcher checks the ports, starts missing servers and opens the dashboard. Keep the server windows open. An occupied port may belong to another process; check its identity before stopping anything.

Alternatively, use three separate terminals from the project root:

**Terminal 1 — Moto**

```powershell
cd backend
.\.venv\Scripts\moto_server.exe -H 127.0.0.1 -p 5000
```

**Terminal 2 — FastAPI**

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

**Terminal 3 — Next.js**

```powershell
npm.cmd run dev
```

Open <http://localhost:3000>, register a local test account and upload a non-sensitive sample document. Use `localhost` consistently in the browser for cookie-based authentication.

| Service | Address |
| --- | --- |
| Dashboard | http://localhost:3000 |
| API health | http://localhost:8000/health |
| Swagger UI | http://localhost:8000/docs |
| Moto | http://127.0.0.1:5000 |

### 5. Production frontend build

Stop only the Next.js development server and run from the project root:

```powershell
npm.cmd run build
npm.cmd run start
```

Keep FastAPI and Moto running. This builds the frontend for production mode locally; it does not deploy or harden the entire system for public access.

## REST API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | Basic backend health |
| POST | `/api/auth/register` | Create account |
| POST | `/api/auth/login` | Start session |
| GET | `/api/auth/me` | Current user |
| POST | `/api/auth/logout` | Clear browser session |
| GET | `/api/stats` | Owner-specific statistics |
| GET | `/api/documents` | List owned documents |
| POST | `/api/upload` | Upload a document |
| GET | `/api/documents/{document_id}/download` | Download owned document |
| DELETE | `/api/documents/{document_id}` | Delete owned, non-pending document |
| GET | `/api/logs` | Owner-specific activity |
| GET | `/api/cloud-health` | Service monitoring |

Protected endpoints require a valid session. Requests for another user's document return 404. Write requests require a trusted Origin (`http://localhost:3000` or `http://localhost:8000`); command-line tests must set this header explicitly.

## Project structure

```text
cloudvault/
├── app/
│   ├── page.tsx
│   ├── login/page.tsx
│   ├── activity/page.tsx
│   ├── settings/page.tsx
│   ├── cloudvault.tsx
│   ├── cloudvault.css
│   ├── globals.css
│   ├── layout.tsx
│   └── icon.svg
├── backend/
│   ├── main.py
│   ├── auth.py
│   ├── auth_routes.py
│   ├── security.py
│   ├── database.py
│   ├── ownership.py
│   ├── cloud_storage.py
│   ├── cloud_database.py
│   ├── lambda_handler.py
│   ├── processor.py
│   ├── activity_logger.py
│   ├── cloud_health.py
│   └── requirements.txt
├── public/
├── package.json
├── package-lock.json
├── start_cloudvault.bat
└── README.md
```

## Verification and troubleshooting

The Next.js production build compiled successfully during development, including the dashboard, login, activity, settings and SVG icon routes. Repeat integration checks on the current local version before sharing:

- Sign in, upload a sample file, verify processed status and extracted text, then download and delete it.
- Use two accounts to verify that each sees only its own documents, statistics and activity logs. Test cross-account download and deletion with disposable files; expect 404.
- Log out and verify protected endpoints return 401.
- Verify a write request from an untrusted origin returns 403:

```powershell
curl.exe -i -X POST http://localhost:8000/api/auth/logout -H "Origin: http://untrusted.example"
```

If uploading reports unavailable cloud storage, check that Moto is running on port 5000. If port 8000 is occupied, identify its process using `Get-NetTCPConnection -LocalPort 8000 -State Listen` and stop only a confirmed old backend instance before restarting. If a document remains pending, inspect the FastAPI logs; do not repeatedly upload the same document.

## Scope and limitations

- Moto is a local simulation; its cloud state may be lost when the server stops. SQLite and local uploads persist separately. Earlier documents without an assigned owner remain hidden until explicitly migrated.
- FastAPI background tasks are not a durable queue. Interrupted jobs can remain pending. Retry/recovery and reconciliation across storage systems are future improvements.
- Atomic SQLite ownership creation does not make operations across SQLite, S3 and DynamoDB a distributed transaction.
- Signed cookies and origin validation are intended for local HTTP development. Public deployment would require HTTPS, stronger session management, rate limiting, operational controls and further security review. Use test documents and unique test passwords only.
- Classification is keyword-based, not a trained AI model. OCR accuracy depends on the document and language.

## Future improvements

Durable event queue and retries, storage reconciliation, automated integration tests, infrastructure as code, managed identity and a separately configured real AWS deployment.

## Publication hygiene

Keep `.env` files, private keys, SQLite databases (including sidecar files), uploads, logs, `.venv`, `node_modules`, and `.next` out of Git. Check staged files before pushing. Share screenshots only after removing account identifiers and private document contents.

---

CloudVault is a local cloud architecture demonstration for learning and portfolio use. AWS cloud service cost for this configuration: ₹0 (excluding existing computer and internet costs).

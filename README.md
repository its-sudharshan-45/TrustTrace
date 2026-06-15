# TrustTrace

AI-powered Document Forgery Detection System — Phase 1: Document Upload & Management.

## Architecture

- **Frontend:** Next.js 15, TypeScript, Tailwind CSS, ShadCN UI
- **Backend:** FastAPI (Python)
- **Database:** PostgreSQL (Supabase)
- **Storage:** Supabase Storage
- **Auth:** Supabase Auth with SSR (`@supabase/ssr`)

```
TrustTrace/
├── frontend/          # Next.js app
├── backend/           # FastAPI API
└── supabase/          # Database migrations
```

## Prerequisites

- Node.js 18+
- Python 3.11+
- A [Supabase](https://supabase.com) project

## Supabase Setup

1. Create a new Supabase project.
2. Run the migrations in the SQL Editor (in order):
   - [`supabase/migrations/001_initial_schema.sql`](supabase/migrations/001_initial_schema.sql)
   - [`supabase/migrations/002_upload_bucket_policies.sql`](supabase/migrations/002_upload_bucket_policies.sql) (if your bucket is not named `uploads`)
   - [`supabase/migrations/003_google_auth_profile.sql`](supabase/migrations/003_google_auth_profile.sql)
   - [`supabase/migrations/004_ocr_schema.sql`](supabase/migrations/004_ocr_schema.sql)
   - [`supabase/migrations/005_document_metadata.sql`](supabase/migrations/005_document_metadata.sql)
   - [`supabase/migrations/006_forensics_schema.sql`](supabase/migrations/006_forensics_schema.sql)
   - [`supabase/migrations/007_anomaly_schema.sql`](supabase/migrations/007_anomaly_schema.sql)
   - [`supabase/migrations/008_authenticity_schema.sql`](supabase/migrations/008_authenticity_schema.sql)
3. Create the storage bucket:
   - Go to Storage → New bucket
   - Name: `uploads`
   - Public: **No** (private bucket)
4. Copy credentials from Project Settings → API:
   - Project URL
   - `anon` public key (frontend)
   - `service_role` secret key (backend only)
   - JWT Secret (backend)

### Google OAuth Setup

1. In Supabase Dashboard → **Authentication → Providers**, enable **Google**.
2. Create OAuth credentials in [Google Cloud Console](https://console.cloud.google.com/):
   - Create an OAuth 2.0 Client ID (Web application)
   - Authorized redirect URI: `https://<your-project-ref>.supabase.co/auth/v1/callback`
3. Paste the Google **Client ID** and **Client Secret** into Supabase Google provider settings.
4. In Supabase → **Authentication → URL Configuration**, set:
   - Site URL: `http://localhost:3000` (development)
   - Redirect URLs: `http://localhost:3000/auth/callback`
5. For production, add your deployed frontend URL to both Site URL and Redirect URLs.

## Environment Variables

### Backend (`backend/.env`)

```env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
SUPABASE_JWT_SECRET=your-jwt-secret
CORS_ORIGINS=http://localhost:3000
STORAGE_BUCKET=uploads
MAX_UPLOAD_SIZE_MB=25
```

### Frontend (`frontend/.env.local`)

```env
NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=your-anon-or-publishable-key
NEXT_PUBLIC_API_URL=http://localhost:8000
```

`NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` is the Supabase anon/publishable key. The legacy `NEXT_PUBLIC_SUPABASE_ANON_KEY` is also supported as a fallback.

## Local Development

### Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
npm run dev
```

App: http://localhost:3000

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| POST | `/documents/upload` | Upload document (multipart) |
| GET | `/documents` | List documents + stats |
| GET | `/documents/{id}` | Get single document |
| DELETE | `/documents/{id}` | Delete document |
| POST | `/documents/{id}/process-ocr` | Start OCR processing |
| GET | `/documents/{id}/ocr` | Get OCR results |
| GET | `/documents/{id}/ocr-status` | Get OCR job status |
| POST | `/documents/{id}/extract-metadata` | Start metadata extraction |
| GET | `/documents/{id}/metadata` | Get extracted metadata |
| GET | `/documents/{id}/metadata-status` | Get metadata extraction status |
| POST | `/documents/{id}/run-forensics` | Start forensic analysis |
| GET | `/documents/{id}/forensics` | Get forensic results |
| GET | `/documents/{id}/forensics-status` | Get forensic job status |
| POST | `/documents/{id}/run-anomaly-analysis` | Start anomaly detection |
| GET | `/documents/{id}/anomalies` | Get anomaly results |
| GET | `/documents/{id}/anomaly-status` | Get anomaly job status |
| POST | `/documents/{id}/calculate-authenticity` | Calculate authenticity score |
| GET | `/documents/{id}/authenticity` | Get authenticity assessment |
| GET | `/documents/{id}/authenticity-status` | Get authenticity calculation status |

All document endpoints require `Authorization: Bearer <supabase_jwt>`.

Auth (register/login/logout) is handled client-side via Supabase SSR.

## Supported File Types

- PDF (`.pdf`)
- PNG (`.png`)
- JPG / JPEG (`.jpg`, `.jpeg`)
- Maximum size: **25 MB**

## Deployment

### Frontend — Vercel

1. Push repo to GitHub.
2. Import project in Vercel, set root directory to `frontend`.
3. Add environment variables from `frontend/.env.example`.
4. Deploy.

### Backend — Railway or Render

1. Create a new service pointing to `backend/`.
2. Set start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
3. Add environment variables from `backend/.env.example`.
4. Deploy and copy the public URL.

### Post-Deploy Checklist

- [ ] Set Supabase Auth redirect URLs to your production frontend URL
- [ ] Update `CORS_ORIGINS` on backend to production frontend URL
- [ ] Set `NEXT_PUBLIC_API_URL` to production backend URL
- [ ] Verify Storage bucket `uploads` exists with RLS policies applied

## OCR Processing Setup (Phase 2 Prep)

### System dependencies

| Tool | Purpose | Windows install |
|------|---------|-----------------|
| **Tesseract** | OCR engine | [UB-Mannheim builds](https://github.com/UB-Mannheim/tesseract/wiki) |
| **Poppler** | PDF → image (`pdf2image`) | [poppler-windows](https://github.com/oschwartz10612/poppler-windows/releases) |

Set paths in `backend/.env`:

```env
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
POPPLER_PATH=C:\Program Files\poppler\Library\bin
EASYOCR_LANGUAGES=en
OCR_DPI=200
OCR_GPU=false
```

### Python OCR packages

```bash
cd backend
.venv\Scripts\activate
pip install -r requirements.txt
```

### Database

Run [`supabase/migrations/004_ocr_schema.sql`](supabase/migrations/004_ocr_schema.sql) in the Supabase SQL Editor.

Creates: `ocr_jobs`, `ocr_pages`, `ocr_text_blocks`

### Verify OCR locally

```bash
cd backend
python scripts/generate_samples.py
python scripts/verify_ocr.py
```

This tests EasyOCR on a sample PNG/PDF and Tesseract on PNG. PDF OCR requires Poppler.

### Backend services

- `app/services/download_service.py` — download documents from Supabase Storage
- `app/services/ocr/preprocessor.py` — PDF/image preprocessing (OpenCV, Pillow, pdf2image)
- `app/services/ocr/easyocr_engine.py` — EasyOCR extraction
- `app/services/ocr/tesseract_engine.py` — Tesseract extraction
- `app/services/ocr/pipeline.py` — unified OCR pipeline
- `app/services/ocr_job_service.py` — OCR job orchestration and status tracking
- `app/services/metadata/extractor.py` — PDF/image metadata extraction (pypdf, Pillow, ExifRead)
- `app/services/metadata_job_service.py` — metadata job orchestration and storage

## Metadata Intelligence (Phase 2B)

### Database

Run [`supabase/migrations/005_document_metadata.sql`](supabase/migrations/005_document_metadata.sql) in the Supabase SQL Editor.

Creates: `document_metadata` (JSON storage, status tracking, RLS via document ownership)

### Workflow

When OCR completes successfully, metadata extraction runs automatically. It can also be triggered independently via `POST /documents/{id}/extract-metadata`.

### Extracted fields

**PDF:** author, creator, producer, subject, title, creation/modification dates, page count, PDF version

**Images:** EXIF data, date taken, camera make/model, resolution, software, GPS (if present)

### Error handling

Encrypted/password-protected PDFs, corrupted files, missing EXIF, and unsupported types are stored as failed extractions with user-friendly error messages.

## Visual Document Forensics (Phase 3A)

### Database

Run [`supabase/migrations/006_forensics_schema.sql`](supabase/migrations/006_forensics_schema.sql) in the Supabase SQL Editor.

Creates: `forensic_jobs`, `forensic_results`

### Techniques

- **Error Level Analysis (ELA)** — detects JPEG compression inconsistencies; stores ELA preview image
- **Noise Inconsistency** — flags regions with abnormal local noise variance
- **Compression Artifact Analysis** — identifies inconsistent DCT block signatures
- **Image Quality Consistency** — measures sharpness, blur, and contrast variation

### Workflow

Forensic analysis is triggered manually via **Run Forensic Analysis** on the document details page or `POST /documents/{id}/run-forensics`. Results include scores, suspicious regions, ELA preview, and raw forensic JSON.

This phase generates forensic evidence only — no authenticity scoring, AI verdicts, or reports.

## Metadata & Content Anomaly Detection (Phase 3B)

### Database

Run [`supabase/migrations/007_anomaly_schema.sql`](supabase/migrations/007_anomaly_schema.sql) in the Supabase SQL Editor.

Creates: `anomaly_jobs`, `anomaly_results`

### Detection categories

- **Timestamp anomalies** — impossible dates, future timestamps, missing fields
- **PDF producer analysis** — configurable rule engine (`producer_rules.json`)
- **Metadata completeness** — missing author, creator, producer, EXIF fields
- **OCR vs metadata consistency** — page count, file type, resolution mismatches
- **Content patterns** — confidence distribution, spacing, repeated blocks
- **Duplicate content** — cross-page paragraph and section similarity

### Workflow

Anomaly analysis runs automatically after forensic analysis completes, or manually via **Run Anomaly Analysis**. Requires OCR, metadata, and forensics to be completed first.

This phase generates anomaly evidence only — no authenticity score, trust score, or AI verdict.

## Authenticity Scoring Engine (Phase 4)

### Database

Run [`supabase/migrations/008_authenticity_schema.sql`](supabase/migrations/008_authenticity_schema.sql) in the Supabase SQL Editor.

Creates: `authenticity_jobs`, `authenticity_results`

### Configurable rules

- [`backend/config/scoring_rules.json`](backend/config/scoring_rules.json) — evidence weights (OCR 20%, Metadata 25%, Forensics 35%, Anomaly 20%)
- [`backend/config/verdict_rules.json`](backend/config/verdict_rules.json) — risk levels and verdict mapping

### Workflow

Authenticity calculation runs automatically after anomaly analysis completes, or manually via **Calculate Authenticity**. Requires OCR, metadata, forensics, and anomaly results.

Produces a transparent 0–100 score, risk level, verdict, evidence breakdown, and explainable score deductions.

## Phase Scope

**Included (Phase 1–4):**
- User registration, login, logout (Supabase SSR)
- Google OAuth sign-in (Supabase Auth)
- Protected dashboard routes
- Document upload with validation
- Supabase Storage integration
- Document management dashboard (stats + table)
- View and delete documents
- OCR processing pipeline with status tracking and results viewer
- Metadata extraction with dashboard status badges and JSON viewer
- Visual forensic analysis (ELA, noise, compression, quality) with suspicious region detection
- Metadata and content anomaly detection with configurable producer rules
- Authenticity scoring with explainable evidence breakdown and configurable weights

**Not included (future phases):**
- AI-generated forensic reports
- PDF report exports
- Signature verification
- Forensic PDF report generation

## License

MIT

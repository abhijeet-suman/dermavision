# DermaVision — Skin & Wound Health Management Platform

**Tagline:** *Your Skin. Your Care. Your Progress.*

DermaVision is a full-stack healthcare web platform built with a React + TypeScript + Tailwind CSS frontend, a modular FastAPI backend, and a 16-table relational database supporting authenticated skin assessments, wound progression tracking, evidence-based care guides, natural remedy safety checks, live clinic lookup, and backend PDF report generation.

---

## 1. Project Architecture

```text
D:\dermavision\
├── backend\
│   ├── app\
│   │   ├── core\          # Config (.env), SQLAlchemy DB setup, bcrypt + JWT security
│   │   ├── models\        # 16 relational SQLAlchemy ORM tables
│   │   ├── routers\       # Modular API routers (auth, assessments, wounds, knowledge, doctors, reports)
│   │   ├── schemas\       # Pydantic validation schemas
│   │   ├── services\      # DenseNet121 inference, wound segmentation, doctors lookup, ReportLab PDF, knowledge seed
│   │   └── main.py        # FastAPI entrypoint, CORS, DB init & knowledge seeding, /health
│   ├── migrations\
│   │   └── schema.sql     # Explicit SQL DDL for all 16 relational tables
│   ├── storage\           # Private per-user uploads, wound overlays, generated PDFs (gitignored in prod)
│   ├── tests\
│   │   └── test_api.py    # Pytest end-to-end API & cross-user access control suite
│   ├── .env.example
│   └── requirements.txt
│
└── frontend\
    ├── src\
    │   ├── components\    # Layout (sidebar + mobile bottom nav), BodyDiagram, AuthImage, MedicalDisclaimer
    │   ├── context\       # Authentication & user-journey route guard context
    │   ├── data\          # Curated clinical database, symptom questionnaire, cache.json
    │   ├── pages\         # Welcome, Auth, Onboarding, First/Skin Assessment, Results, Dashboard, Wounds, Care, Remedies, Doctors, Reports, Profile
    │   ├── services\      # Authenticated API client (backendApi.ts)
    │   └── types\         # Strict TypeScript interfaces
    ├── .env.example
    └── package.json
```

### Complete User Journey
1. **Welcome / Landing Page**: Branding, *"Your Skin. Your Care. Your Progress."*, How It Works, Features Overview, Privacy & Medical Disclaimer, Sign Up & Login.
2. **Registration / Login / Recovery**: Email & phone validation, duplicate prevention, bcrypt password hashing, informed consent required before storing skin images/health records, JWT session management, and password recovery.
3. **Personal Details Onboarding**: Age / Date of Birth, Area / Locality, City, State, PIN code, and allergy notes.
4. **Guided First-Time Skin Assessment**: Primary concern selection, skippable general & conditional symptom questions, and optional image upload / camera capture.
5. **Skin Analysis Results**: Real DenseNet121 endpoint integration (or honest `model_unavailable` / `inconclusive` status when weights are absent or confidence is low — never fabricated predictions), limitations, reported symptoms, educational care, dermatologist red flags, PDF download, and condition tracking.
6. **Personalised Dashboard & Full Modules**: Real database counts, recent assessments, active wounds, care & natural remedies, nearby doctors/hospitals, and PDF report history.

---

## 2. Technologies Used

- **Frontend**: React 18, TypeScript, Vite 6, Tailwind CSS 3.4, Lucide Icons
- **Backend**: FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.0, ReportLab (PDFs), PyTorch & TorchVision (DenseNet121 & Segmentation hooks), Pillow, HTTPX
- **Security**: `bcrypt` password hashing, HS256 JWT bearer authentication, owner-checked file/image/PDF endpoints, private user storage directories
- **Database**: SQLite (zero-config local default) or PostgreSQL / Supabase via `DATABASE_URL`

---

## 3. Relational Database Setup (16 Tables)

Schema DDL is provided in `backend/migrations/schema.sql` and automatically initialized by SQLAlchemy on backend startup (`init_db_and_seed()`):

1. `users`
2. `user_profiles`
3. `skin_assessments`
4. `uploaded_images`
5. `symptoms`
6. `analysis_results`
7. `disease_information`
8. `treatment_information`
9. `natural_remedies`
10. `wound_records`
11. `wound_images`
12. `wound_measurements`
13. `doctors`
14. `hospitals`
15. `pdf_reports`
16. `user_feedback`

For PostgreSQL / Supabase:
- Set `DATABASE_URL=postgresql+psycopg2://USER:PASSWORD@HOST:5432/dermavision` in `backend/.env`.
- Enable Row Level Security (RLS) if querying directly from Supabase client SDKs; when using the FastAPI backend, all endpoints enforce `user_id == current_user.id`. Never expose service-role keys or DB passwords in `frontend/.env`.

---

## 4. Environment Variables

### `backend/.env` (see `backend/.env.example`)
| Variable | Purpose | Default / Notes |
|---|---|---|
| `SECRET_KEY` | JWT signing key | Replace with a strong random secret in production |
| `DATABASE_URL` | SQLAlchemy connection string | `sqlite:///./dermavision.db` |
| `CORS_ORIGINS` | Allowed frontend origins | `http://localhost:5173,http://127.0.0.1:5173` |
| `DENSENET_WEIGHTS_PATH` | Path to trained DenseNet121 `.pth`/`.pt` checkpoint | Empty = returns honest `model_unavailable` |
| `DENSENET_CLASS_MAP_PATH` | Path to JSON list/dict mapping output indices to disease names | Optional if embedded in checkpoint |
| `DENSENET_CONFIDENCE_THRESHOLD` | Minimum softmax score before marking `inconclusive` | `0.45` |
| `WOUND_SEG_WEIGHTS_PATH` | Path to trained wound segmentation TorchScript / `nn.Module` checkpoint | Empty = saves photos honestly without fake overlays |
| `GOOGLE_MAPS_API_KEY` | Google Geocoding & Places API key | Optional; falls back to free OpenStreetMap Nominatim + Overpass API |

### `frontend/.env` (see `frontend/.env.example`)
- `VITE_API_BASE_URL=http://localhost:8000`

---

## 5. How to Run Backend and Frontend

### Start Backend (FastAPI)
```powershell
cd D:\dermavision\backend
python -m pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Interactive API documentation is available at `http://localhost:8000/docs`.

### Start Frontend (Vite + React)
```powershell
cd D:\dermavision\frontend
npm install
npm run dev
```
Open **`http://localhost:5173/`** in your browser.

---

## 6. Connecting Your AI Models

### Connecting DenseNet121 Classification Model
1. Place your trained PyTorch DenseNet121 checkpoint (e.g., `densenet121_skin.pth`) and class labels JSON (e.g., `classes.json`: `["Acne", "Actinic Keratosis", "Basal Cell Carcinoma", ...]`) on disk.
2. Update `backend/.env`:
   ```env
   DENSENET_WEIGHTS_PATH=D:\path\to\densenet121_skin.pth
   DENSENET_CLASS_MAP_PATH=D:\path\to\classes.json
   DENSENET_CONFIDENCE_THRESHOLD=0.45
   ```
3. Restart Uvicorn and verify `/health` shows `"densenet121": { "loaded": true }`.

### Connecting Your Wound Segmentation Model
1. Export your wound segmentation model as a TorchScript archive (`torch.jit.script` / `trace`, accepting `[1, 3, 256, 256]` RGB tensor in `[0, 1]` and outputting `[1, 1, 256, 256]` logits) or pickled `nn.Module`.
2. Set `WOUND_SEG_WEIGHTS_PATH=D:\path\to\wound_seg_ts.pt` in `backend/.env`.
3. Restart Uvicorn. Uploaded wound images will generate real teal contour overlays and pixel/calibrated area records.

---

## 7. Running Automated Tests

```powershell
cd D:\dermavision
python -m pytest backend\tests\test_api.py -v
```

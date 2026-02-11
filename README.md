# AI Clinical Trial Eligibility & Exclusion Contradiction Engine

An AI-powered system that automatically evaluates patient eligibility for clinical trials, identifies exclusion conflicts, and explains "silent exclusion triggers" — rules buried in protocol text that can disqualify patients even when inclusion criteria appear satisfied.

## Problem Solved

Clinical trial enrollment is manual, error-prone, and leads to:
- **High screen-failure rates**
- **Wasted clinical effort**
- **Delayed trial enrollment**
- **Poor patient experience**

This engine:
- Matches inclusion criteria automatically
- Evaluates exclusion criteria automatically
- Detects and explains hidden contradictions (e.g., eGFR < 30 when patient has eGFR 28)

## System Flow

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────────────┐
│ Patient Profile │     │ Trial Protocol  │     │   Eligibility Engine    │
│ (structured)    │────▶│ (PDF uploaded)  │────▶│   - Inclusion matching   │
│                 │     │                 │     │   - Exclusion evaluation │
└─────────────────┘     └─────────────────┘     │   - Silent exclusion AI  │
                                                └───────────┬─────────────┘
                                                            │
                                                            ▼
                                                ┌─────────────────────────┐
                                                │ Eligibility Summary     │
                                                │ + Highlighted triggers  │
                                                └─────────────────────────┘
```

## Architecture

| Layer       | Technology                                |
|------------|-------------------------------------------|
| Frontend   | React.js, Tailwind CSS                    |
| Backend    | Python, FastAPI                           |
| Database   | PostgreSQL (SQLite for local dev)         |
| Cache      | Redis                                     |
| PDF Parse  | pdfplumber, PyPDF2                        |
| Model      | BERT (BioBERT via Sentence Transformers)  |
| RAG        | Retrieval-Augmented Generation            |
| Vector DB  | FAISS (Pinecone optional)                 |
| Embeddings | Sentence Transformers                     |
| Memory     | Mem0                                      |
| Auth       | JWT                                       |

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- PostgreSQL
- Redis (optional, for caching)

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate   # Windows
# source venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
```

Set environment variables (copy `.env.example` to `.env`):

```
DATABASE_URL=postgresql://user:pass@localhost:5432/clinical_trials
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=your-secret-key
```

Initialize DB and run:

```bash
# Create DB first: createdb clinical_trials
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000

## Usage

1. **Create a patient profile** — Enter name, age, diagnosis, and clinical values (eGFR, creatinine, HbA1c, BMI).
2. **Upload a trial protocol** — Upload a clinical trial protocol PDF.
3. **Run analysis** — Select patient and trial, then click "Run Eligibility Analysis".
4. **View results** — See eligibility status, inclusion/exclusion results, **silent exclusion triggers** (highlighted), and AI-generated explanation.

### Example

- Trial age range: 18–70 → Patient age: 69 ✅  
- Trial exclusion: eGFR < 30 → Patient eGFR: 28 ❌  
- **AI flags a silent exclusion trigger** with clear explanation.

## API Endpoints

| Method | Endpoint                          | Description                     |
|--------|-----------------------------------|---------------------------------|
| POST   | `/api/patient-profiles`           | Create patient profile          |
| POST   | `/api/trial-protocols/upload`     | Upload protocol PDF             |
| POST   | `/api/analyze`                    | Run eligibility analysis        |
| GET    | `/api/patient-profiles`           | List patient profiles           |
| GET    | `/api/trial-protocols`            | List trial protocols            |
| POST   | `/auth/register`                  | Register user                   |
| POST   | `/auth/login`                    | Login (JWT)                     |

## Deployment

### Backend (Render)

1. Push to GitHub.
2. Connect repo to Render.
3. Create a Web Service; use `backend/` as root.
4. Set `Build Command`: `pip install -r requirements.txt`
5. Set `Start Command`: `uvicorn main:app --host 0.0.0.0 --port $PORT`
6. Add env vars: `DATABASE_URL`, `REDIS_URL`, `SECRET_KEY`, `CORS_ORIGINS`.

### Frontend (Vercel)

1. Connect repo to Vercel.
2. Set root directory to `frontend`.
3. Add env: `VITE_API_URL=https://your-backend.onrender.com`
4. Deploy.

## Project Structure

```
yanthraa/
├── backend/
│   ├── app/
│   │   ├── routers/       # API routes
│   │   ├── services/      # PDF parser, eligibility engine, RAG
│   │   ├── models.py
│   │   ├── auth.py
│   │   └── ...
|   |    
│   ├── main.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── api.ts
│   │   └── App.tsx
│   └── ...
└── README.md
```

## License

MIT

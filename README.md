# BriefReady

### From Unclear Client Requests to Structured Project Briefs

BriefReady is an AI-powered requirements analysis platform that transforms unstructured client requests into structured, evidence-backed and editable project briefs.

![React and Vite](https://img.shields.io/badge/Frontend-React%20%2B%20Vite-blue)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-green)
![Python](https://img.shields.io/badge/Language-Python-yellow)
![Google Gemini](https://img.shields.io/badge/AI-Google%20Gemini-blue)

---

## 1. Overview

Client requirements are often incomplete, vague or scattered across informal conversations. Missing information and contradictory instructions can lead to misunderstandings during project development.

**BriefReady helps convert these requests into clear, actionable project briefs.**

The platform focuses on:

- Identifying confirmed and unclear requirements.
- Detecting missing information and ambiguities.
- Finding contradictions and potential project risks.
- Generating client clarification questions.
- Organizing deliverables and acceptance criteria.
- Producing an editable project brief.

> **Core principle:** AI should clarify client requirements, not silently invent them.

## 2. System Architecture

BriefReady consists of three main layers:

- **Frontend:** React application for submitting requests and reviewing generated briefs.
- **Backend:** FastAPI service for request validation, API handling and orchestration.
- **AI Engine:** Python-based processing pipeline combining Gemini extraction with deterministic analysis.

```mermaid
flowchart TD
    A["User"] --> B["React + Vite Frontend"]
    B -->|"POST /api/v1/briefs/analyze"| C["FastAPI Backend"]
    C --> D["BriefReady AI Engine"]
    D <--> E["Google Gemini API"]
    D --> F["Evidence Verification"]
    F --> G["Deterministic Analysis"]
    G --> H["Risk & Contradiction Analysis"]
    H --> I["Brief Generation"]
    I --> J["Structured JSON Response"]
    J --> B
```

## 3. AI Processing Pipeline

The AI engine combines LLM-based extraction with deterministic Python processing.

| Stage | Responsibility |
|---|---|
| Requirement Extraction | Extract structured information from client requests using Gemini |
| Evidence Verification | Check extracted evidence against the original request |
| Deterministic Analysis | Detect vague wording and missing clarification questions |
| Risk Analysis | Identify contradictions, merge related questions and prioritize findings |
| Brief Generation | Generate the structured brief using verified information |

### Evidence Verification

A key part of BriefReady is its evidence-validation mechanism.

The engine supports:

- Exact and normalized evidence matching.
- Detection of unsupported evidence.
- Evidence position tracking.
- Separation of unverified requirements from confirmed requirements.

Unsupported requirements are not silently treated as confirmed facts.

**Note:** Evidence verification checks whether quoted text exists in the original request. It does not guarantee that the interpretation of that text is correct. Human review remains important.

### Deterministic Analysis

Python-based processing additionally handles:

- Vague wording detection.
- Missing clarification questions.
- Question deduplication.
- Reference and identifier integrity.
- Acceptance-criteria coverage warnings.
- Contradiction and risk prioritization.

## 4. Implemented Features

The current implementation includes:

| Component | Implemented Functionality |
|---|---|
| Request Input | Submit project requests through the frontend |
| File Input | Upload supported `.txt` and `.md` files |
| AI Integration | Gemini-based requirement extraction |
| Validation | Schema and evidence verification |
| Requirement Analysis | Identify vague and incomplete requirements |
| Risk Analysis | Handle contradictions and potential conflicts |
| Clarification Questions | Generate and prioritize missing-information questions |
| Brief Generation | Assemble structured briefs from verified content |
| Backend API | FastAPI analysis endpoint |
| Testing | AI engine test suite |

The frontend also provides example requests and an analysis review workspace.

## 5. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite |
| Styling | Tailwind CSS |
| Backend | Python, FastAPI |
| AI Engine | Python |
| AI Provider | Google Gemini API |
| Validation | Pydantic |
| API Server | Uvicorn |
| Testing | Pytest |
| Version Control | Git, GitHub |

## 6. Project Structure

```text
O-n-/
│
├── frontend/              # React frontend
│
├── backend/               # FastAPI application
│   ├── app/
│   │   ├── __init__.py
│   │   └── main.py
│   └── requirements.txt
│
├── ai_engine/             # AI processing engine
│   ├── backend/
│   │   ├── ai_engine.py
│   │   ├── analyzer.py
│   │   ├── brief_generator.py
│   │   ├── config.py
│   │   ├── errors.py
│   │   ├── llm_client.py
│   │   ├── prompts.py
│   │   ├── risk_analyzer.py
│   │   ├── schemas.py
│   │   └── validator.py
│   │
│   ├── tests/
│   ├── evaluation/
│   └── requirements.txt
│
└── README.md
```

## 7. API Reference

### Analyze Project Request

**Endpoint:** `POST /api/v1/briefs/analyze`

**Request:**

```json
{
  "project_request": "Build an online bookstore with user authentication, payments and order tracking."
}
```

The FastAPI backend validates the request and passes it to the AI engine for processing.

**Available endpoints:**

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Backend welcome response |
| GET | `/health` | Health check |
| POST | `/api/v1/briefs/analyze` | Analyze a project request |

## 8. Getting Started

### Prerequisites

- Python 3.11 or compatible version.
- Node.js and npm.
- Google Gemini API key.
- Git.

### Step 1: Clone the repository

```bash
git clone https://github.com/pankajsoni1661-stack/O-n-.git
cd O-n-
```

### Step 2: Configure the AI engine

Create `ai_engine/.env`:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_api_key
GEMINI_MODEL=your_model_name
```

Keep your API key private and never commit the `.env` file.

### Step 3: Install backend dependencies

```bash
python -m venv backend/venv
```

Activate on Windows PowerShell:

```powershell
.\backend\venv\Scripts\Activate.ps1
```

Install both dependency sets:

```bash
pip install -r backend/requirements.txt
pip install -r ai_engine/requirements.txt
```

### Step 4: Run the backend

```powershell
cd backend
python -m uvicorn app.main:app --reload
```

Backend:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### Step 5: Run the frontend

Open another terminal:

```bash
cd frontend
npm install
```

Create `frontend/.env`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1/briefs
```

Start the development server:

```bash
npm run dev
```

Open:

`http://localhost:5173`

## 9. Testing

Run the AI engine test suite:

```bash
cd ai_engine
python -m pytest tests -v
```

**Previously verified result: 99 tests passed.**

The test suite covers the AI engine's processing and validation functionality.

## 10. Roadmap

The planned development focuses on completing and improving the core BriefReady workflow.

- **Frontend Completion:** Landing page, request input section and analysis dashboard.
- **AI Integration:** LLM integration and structured requirement extraction.
- **Requirement Classification:** Classify requirements as Confirmed, Unclear or Missing, with supporting evidence.
- **Brief Generation:** Generate editable project briefs and deliverables checklists.
- **Client Clarification:** Generate prioritized clarification questions with copy functionality.
- **Reliability & Validation:** Test vague, incomplete, contradictory and well-defined requests while preventing unsupported assumptions.
- **Deployment & Documentation:** Deploy the application, publish the repository and complete project documentation.

These are roadmap goals; they should not be interpreted as all being completed.

## 11. Current Limitations

- Project analysis is currently held in browser memory and is not persisted across refreshes or sessions.
- User authentication and persistent project history are not implemented.
- The backend currently has local-development CORS origins configured.
- Public deployment and production configuration remain to be completed.
- Evidence matching does not guarantee semantic correctness, so human review is necessary.

---

### BriefReady

**From unclear requirements to clear, structured and actionable project briefs.**

Built with React, FastAPI, Python and Google Gemini.


## 12. Persistent Projects and Client Reply Review (Round 3)

The backend now exposes a SQLite-backed workflow for saving project requests and briefs,
recording immutable brief snapshots, interpreting client replies, and requiring an explicit
human decision before a proposed change is applied.

### Project endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/projects` | Create a saved project and initial brief version |
| GET | `/api/v1/projects` | List saved projects |
| GET | `/api/v1/projects/{id}` | Retrieve a saved project |
| PUT | `/api/v1/projects/{id}/brief` | Save a manual brief edit as a new version |
| GET | `/api/v1/projects/{id}/versions` | List brief snapshots |

### Client reply approval

1. Submit a client reply to `POST /api/v1/projects/{id}/replies`.
2. The configured LLM interprets the reply and returns a proposed brief plus a change list.
3. The proposal is stored with status `pending`; the current brief is not changed.
4. A reviewer calls `POST /api/v1/projects/{id}/proposals/{proposal_id}/decision` with
   `accept`, `edit` (and an edited brief), or `reject`.
5. Accept/edit creates a new brief version. Reject leaves the active brief unchanged.
   A proposal can be decided only once.

Example decision body:

```json
{
  "decision": "edit",
  "edited_brief": {"overview": "Reviewed project scope"},
  "note": "Adjusted the proposed deadline wording"
}
```

### Configuration

- `BRIEFREADY_DB_PATH`: optional path to the SQLite database (default: `backend/briefready.db`).
- `CORS_ORIGINS`: comma-separated allowed frontend origins (default: local Vite and React development origins).
- Run the backend with the same AI engine environment configuration described above.

### Important deployment limitation

These workflow endpoints currently have **no authentication or per-user project ownership checks**.
They are suitable for local development and controlled evaluation only. Do not expose them to
the public internet or store real client data until authentication, authorization/tenant isolation,
database backups, secret management, rate limits, and deployment-specific CORS have been added.
SQLite is a development default; use a managed PostgreSQL deployment and a reviewed migration
strategy for multi-instance production. AI-generated changes are proposals, not trusted commands;
a human must review them before application.

### Evidence classification

`POST /api/v1/evidence/assess` accepts the original request and a list of claims.
It returns one of four labels: `directly_stated`, `reasonably_inferred`,
`unsupported_assumption`, or `needs_clarification`. Any quote returned as direct
evidence is independently checked against the source text; a direct-statement label
without a verifiable quote is downgraded to unsupported. The result still requires
human review and is not a guarantee of semantic correctness.


## Round 3 workspace integration

The React workspace now saves non-example analyses through the backend project API, reloads saved projects when the workspace opens, and autosaves edits to the brief, checklist and client-question list. The **Client replies** tab submits a reply, displays stored proposals, and offers explicit Accept, Edit or Reject actions. Accepted or edited proposals are saved as a new brief version. The **Analysis** tab also offers an advisory evidence-classification pass.

### API routes

- `POST /api/v1/projects` — save an analysis and initial brief.
- `GET /api/v1/projects` and `GET /api/v1/projects/{project_id}` — retrieve saved projects.
- `PUT /api/v1/projects/{project_id}/brief` — save a brief snapshot.
- `GET /api/v1/projects/{project_id}/versions` — retrieve brief history.
- `POST /api/v1/projects/{project_id}/replies` — interpret a client reply and create a pending proposal.
- `GET /api/v1/projects/{project_id}/proposals` — retrieve proposals and decisions.
- `POST /api/v1/projects/{project_id}/proposals/{proposal_id}/decision` — accept, edit or reject a proposal.
- `POST /api/v1/evidence/assess` — classify claims against source text.

### Frontend environment

Set `VITE_API_BASE_URL` to the backend origin when the frontend and backend are deployed separately, for example `https://your-api-host.example` (do not append `/api/v1`). During local Vite development, `vite.config.js` proxies `/analyze` and `/api` to `http://127.0.0.1:8000`.

### Automated checks

GitHub Actions runs the backend pytest suite and the frontend production build on pull requests and pushes to `main` or `feature/**` branches.


## Account authentication and project isolation

The Round 3 branch now includes account registration and sign-in:

- `POST /api/v1/auth/register` — create an account (minimum 12-character password).
- `POST /api/v1/auth/login` — sign in and receive a 12-hour bearer access token.
- `GET /api/v1/auth/me` — retrieve the authenticated account.
- All project, version, proposal and evidence endpoints require the bearer token.
- Project reads and mutations are scoped to the authenticated owner. Projects belonging to another account return 404.

Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes. Access tokens are HMAC-SHA256 signed and expire after 12 hours. The frontend stores the access token in session storage and clears it on sign-out or an unauthorized response.

### Required deployment configuration

Copy `backend/.env.example` to `backend/.env` for local development. In production, set `ENVIRONMENT=production`, generate a unique `BRIEFREADY_SECRET_KEY` with at least 32 characters, set a persistent `BRIEFREADY_DB_PATH`, restrict `CORS_ORIGINS` to the deployed frontend origin, and terminate traffic with HTTPS. Never commit `.env` files or real secrets.

### Remaining production infrastructure work

This iteration adds authentication and ownership enforcement, but the current workflow data layer still uses SQLite. Before a multi-instance production launch, migrate workflow storage to managed PostgreSQL, add automated backups/restore testing, rate limiting, email verification/password reset, token revocation/refresh, security monitoring and deployment health checks. Legacy projects created before account ownership was enabled are not automatically assigned to a new user; back them up and perform an explicit administrator-reviewed ownership migration if needed.

::: {align="center"}
# BriefReady

### From client requests to clear, reviewable project briefs.

**Turn informal client messages into evidence-backed requirements,
actionable questions, and editable project briefs --- while keeping
people in control.**

[![Live
App](https://img.shields.io/badge/Live%20App-Open%20BriefReady-5B6EE1?style=for-the-badge)](https://o-n-lime.vercel.app)
[![React](https://img.shields.io/badge/React-19-149ECA?logo=react&logoColor=white)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/Tests-Pytest-success)](#testing)
[![License](https://img.shields.io/badge/License-Add%20project%20license-lightgrey)](#license)

[**Try the live application**](https://o-n-lime.vercel.app) · [**Explore
the source code**](https://github.com/pankajsoni1661-stack/O-n-) ·
[**Report an
issue**](https://github.com/pankajsoni1661-stack/O-n-/issues)
:::

------------------------------------------------------------------------

## Contents

-   [Why BriefReady?](#why-briefready)
-   [How it works](#how-it-works)
-   [Key capabilities](#key-capabilities)
-   [What makes it different](#what-makes-it-different)
-   [System architecture](#system-architecture)
-   [Technology stack](#technology-stack)
-   [Project structure](#project-structure)
-   [Run locally](#run-locally)
-   [Environment configuration](#environment-configuration)
-   [API overview](#api-overview)
-   [Testing](#testing)
-   [Responsible AI, privacy and
    security](#responsible-ai-privacy-and-security)
-   [Known limitations and deployment
    notes](#known-limitations-and-deployment-notes)
-   [Team](#team)
-   [Acknowledgements](#acknowledgements)

------------------------------------------------------------------------

## Why BriefReady?

A client says:

> "We need a landing page for our new product launch built quickly. It
> needs a contact form and an email signup box."

The direction is clear, but important decisions are still open:

-   What is the exact delivery date?
-   Where should contact-form submissions go?
-   Which email-signup service should be used?
-   What does "built quickly" mean?

Starting development without clarifying these details can create scope
misunderstandings, unexpected work, delays, and avoidable revisions.

**BriefReady helps close the gap between what a client says and what a
developer needs to know before committing to a project.**

It is designed for freelancers, independent developers, student teams,
small agencies, and early-stage product teams.

## How it works

``` mermaid
flowchart TD
    A["Client message"] --> B["React request workspace"]
    B --> C["FastAPI backend"]
    C --> D["LLM provider<br/>Groq / Gemini"]
    D --> E["Structured extraction"]
    E --> F["Python schema + evidence checks"]
    F --> G["Ambiguity, missing-detail<br/>and risk analysis"]
    G --> H["Editable project brief"]
    G --> I["Prioritised client questions"]
    G --> J["Deliverables checklist"]
    H --> K["Human review"]
    I --> K
    J --> K
    K --> L["Save project and version history"]
    K --> M["Review client replies"]
    M --> N["Accept / Edit / Reject proposal"]
```

1.  **Submit** --- paste a client request or upload a supported `.txt`
    or `.md` file.
2.  **Analyse** --- the configured language model extracts requirements
    into a structured response.
3.  **Verify** --- Python validates the response and checks evidence
    against the original request.
4.  **Review** --- inspect confirmed, unclear, unverified, missing,
    conflicting, and risk-related findings.
5.  **Clarify** --- edit and prioritise questions before sending them to
    the client.
6.  **Prepare** --- edit, copy, and download the generated project
    brief.
7.  **Track** --- manage the deliverables checklist and save the
    project.
8.  **Update responsibly** --- interpret client replies as proposals;
    explicitly accept, edit, or reject changes.

## Key capabilities

  -----------------------------------------------------------------------
  Capability                          What it does
  ----------------------------------- -----------------------------------
  Requirement extraction              Structures project objectives,
                                      features, deliverables,
                                      constraints, deadlines, and
                                      responsibilities found in the
                                      request.

  Three-way requirement review        Separates confirmed, unclear, and
                                      missing information.

  Evidence matching                   Checks whether supporting quotes
                                      can be located in the original
                                      request and records source
                                      positions.

  Ambiguity detection                 Flags vague expressions such as
                                      "modern", "simple",
                                      "user-friendly", and "ASAP".

  Missing-information analysis        Highlights decisions that should be
                                      clarified before development.

  Conflict and risk analysis          Identifies competing instructions
                                      and potential project risks for
                                      human review.

  Clarification questions             Generates prioritised questions and
                                      lets users edit or remove them.

  Editable brief                      Organises findings into a
                                      structured brief with unresolved
                                      items marked for confirmation.

  Deliverables checklist              Tracks confirmed deliverables and
                                      checklist progress.

  Export                              Copies the brief or downloads it as
                                      a text file.

  Accounts and saved projects         Supports registration, login,
                                      project ownership, and reopening
                                      saved work.

  Brief version history               Stores snapshots when a brief is
                                      updated.

  Client reply workflow               Stores replies and proposed changes
                                      separately from the active brief.

  Human decision controls             Allows a reviewer to accept, edit,
                                      or reject a proposed change.

  Evidence assessment                 Provides advisory labels: directly
                                      stated, reasonably inferred,
                                      unsupported assumption, and needs
                                      clarification.
  -----------------------------------------------------------------------

### The four evidence-assessment labels

  -----------------------------------------------------------------------
  Label                               Meaning
  ----------------------------------- -----------------------------------
  **Directly stated**                 The request explicitly supports the
                                      claim.

  **Reasonably inferred**             The claim is a plausible
                                      implication, but should not
                                      silently become a confirmed
                                      requirement.

  **Unsupported assumption**          The request does not provide
                                      sufficient support for the claim.

  **Needs clarification**             The wording or context leaves an
                                      important decision unresolved.
  -----------------------------------------------------------------------

> **Important:** Evidence matching proves that words can be found in the
> source; it does not, by itself, prove that an interpretation is
> correct. Evidence assessment is advisory. A human reviewer remains
> responsible for approving the final scope.

## What makes it different?

BriefReady is not intended to be another general-purpose summariser. Its
workflow is built around requirements clarification:

-   **Traceability:** findings can be checked against the client's
    original wording.
-   **Separation of fact and uncertainty:** missing or inferred details
    are not silently promoted to confirmed scope.
-   **Actionable next steps:** the output includes questions, a
    checklist, and a brief that can be reviewed.
-   **Human approval:** client replies create proposed changes; the
    application does not automatically apply them.
-   **Continuity:** saved projects and brief versions help carry work
    across sessions.

## System architecture

The application is organised into three main layers:

  -----------------------------------------------------------------------
  Layer                               Responsibility
  ----------------------------------- -----------------------------------
  React + Vite frontend               Request entry, review workspace,
                                      editing, authentication, saved
                                      projects, and client-reply
                                      controls.

  FastAPI backend                     HTTP API, input validation,
                                      authentication, project
                                      persistence, and workflow
                                      orchestration.

  Python AI engine                    LLM integration, structured
                                      parsing, evidence verification,
                                      deterministic enrichment, risk
                                      analysis, and brief generation.
  -----------------------------------------------------------------------

### Analysis pipeline

The LLM is used for language understanding and structured extraction.
Python performs additional checks and deterministic processing,
including schema validation, quote verification, duplicate/question
handling, ambiguity enrichment, risk analysis, and brief generation.

### Persistence

The current project workflow uses SQLite. Project records are associated
with an authenticated account. Brief snapshots, client replies, and
change proposals are stored separately so that a proposal can be
reviewed without overwriting the active brief.

## Technology stack

  -----------------------------------------------------------------------
  Area                                Technology
  ----------------------------------- -----------------------------------
  Frontend                            React 19, Vite

  Styling                             Tailwind CSS

  Icons                               Lucide React

  Backend API                         Python, FastAPI, Uvicorn

  Data validation                     Pydantic

  AI providers                        Groq API and Google Gemini API

  Local persistence                   SQLite

  Authentication                      Signed bearer tokens;
                                      PBKDF2-HMAC-SHA256 password hashing

  Testing                             Pytest

  Version control                     Git and GitHub

  Frontend hosting                    Vercel (live app link above)
  -----------------------------------------------------------------------

The AI provider is configurable. The current development setup was
verified with Groq and `openai/gpt-oss-20b`; Gemini is also supported by
the codebase. The mock provider is intended for controlled testing, not
real client analysis.

## Project structure

``` text
O-n-/
├── ai_engine/
│   ├── backend/
│   │   ├── ai_engine.py
│   │   ├── analyzer.py
│   │   ├── brief_generator.py
│   │   ├── config.py
│   │   ├── llm_client.py
│   │   ├── prompts.py
│   │   ├── risk_analyzer.py
│   │   ├── schemas.py
│   │   └── validator.py
│   ├── evaluation/
│   ├── tests/
│   └── requirements.txt
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   └── workflows.py
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── engine.js
│   │   ├── main.jsx
│   │   └── style.css
│   ├── vite.config.js
│   └── package.json
└── README.md
```

## Run locally

### Prerequisites

-   Python 3.11 or later
-   Node.js and npm
-   A Groq API key or Google Gemini API key
-   Git

### 1. Clone the repository

``` bash
git clone https://github.com/pankajsoni1661-stack/O-n-.git
cd O-n-
```

### 2. Create and activate a Python environment

**Windows PowerShell**

``` powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

``` bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install backend and AI-engine dependencies

From the repository root:

``` bash
python -m pip install --upgrade pip
pip install -r backend/requirements.txt
pip install -r ai_engine/requirements.txt
```

### 4. Configure the AI provider

Create `ai_engine/.env`.

For Groq:

``` env
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
LLM_TIMEOUT_SECONDS=60
LLM_MAX_RETRIES=2
```

Alternatively, for Gemini:

``` env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=your_supported_gemini_model
LLM_TIMEOUT_SECONDS=60
LLM_MAX_RETRIES=2
```

Do not commit `.env` files or expose API keys in frontend code.
The hosted backend must set `LLM_PROVIDER=groq`, `GROQ_API_KEY` and `GROQ_MODEL` for live Groq requests.
The bundled previews and evaluation reports retain their original Gemini attribution. Those figures do not measure Groq.
Use a persistent volume for the active SQLite database and set `BRIEFREADY_DB_PATH` to a file on that volume.
Set the frontend origin in `CORS_ORIGINS` and set the frontend's `VITE_API_BASE_URL` to the backend origin before building.

### 5. Start the backend

Open a terminal at the repository root.

**Windows PowerShell**

``` powershell
$env:PYTHONPATH = "backend;ai_engine"
$env:BRIEFREADY_SECRET_KEY = "replace-with-a-random-secret-at-least-32-characters"
cd backend
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

**macOS / Linux**

``` bash
export PYTHONPATH="backend:ai_engine"
export BRIEFREADY_SECRET_KEY="replace-with-a-random-secret-at-least-32-characters"
cd backend
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

The backend is available at `http://127.0.0.1:8001`.

-   Health check: `http://127.0.0.1:8001/health`
-   Interactive API docs: `http://127.0.0.1:8001/docs`

The frontend's Vite development proxy forwards `/analyze` and `/api` to
this backend port.

### 6. Start the frontend

Open a second terminal:

``` bash
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite (normally `http://localhost:5173`).

### 7. Try the workflow

1.  Register an account or sign in.
2.  Open a saved example or enter a new client request.
3.  Run the analysis and inspect the evidence and unresolved details.
4.  Edit the client questions and project brief.
5.  Choose **Save project**, then reopen it from **My Projects**. Use **Save changes** after editing. The app warns if you close the page with unsaved work.
6.  Under **Client replies**, choose the question the client answered, paste the reply and compare the proposed brief with the current one. Approve, edit or reject the proposal. If your project changed in the meantime, create a fresh proposal.
7.  Under **Analysis**, choose **Classify evidence**, examine the quote and explanation, record a decision, and save the project to retain it.
6.  Submit a client reply and inspect the proposed change.
7.  Accept, edit, or reject the proposal.
8.  Revisit the brief and its version history.

## Environment configuration

  -----------------------------------------------------------------------
  Variable                            Purpose
  ----------------------------------- -----------------------------------
  `LLM_PROVIDER`                      AI provider: `groq`, `gemini`, or
                                      `mock`.

  `GROQ_API_KEY`                      Secret key for Groq when
                                      `LLM_PROVIDER=groq`.

  `GROQ_MODEL`                        Groq model identifier; development
                                      was verified with
                                      `openai/gpt-oss-20b`.

  `GEMINI_API_KEY`                    Secret key for Gemini when
                                      `LLM_PROVIDER=gemini`.

  `GEMINI_MODEL`                      Gemini model identifier.

  `LLM_TIMEOUT_SECONDS`               Provider request timeout.

  `LLM_MAX_RETRIES`                   Maximum retry count for retryable
                                      provider failures.

  `MIN_INPUT_CHARS`                   Minimum accepted request length
                                      (default: 10).

  `MAX_INPUT_CHARS`                   Maximum accepted request length
                                      (default: 20,000).

  `BRIEFREADY_SECRET_KEY`             Production signing secret; use a
                                      random value of at least 32
                                      characters.

  `BRIEFREADY_DB_PATH`                Optional SQLite database path.

  `CORS_ORIGINS`                      Comma-separated allowed frontend
                                      origins.

  `FRONTEND_ORIGIN`                   Optional additional frontend
                                      origin.

  `ENVIRONMENT`                       Set to `production` in production
                                      deployments.
  -----------------------------------------------------------------------

Set secrets in your hosting provider's environment-variable dashboard.
Never place secrets in a `VITE_` variable, because frontend variables
are bundled for browser access.

## API overview

The API documentation is available at `/docs` while the backend is
running.

### Analysis

  Method   Endpoint                   Purpose
  -------- -------------------------- ------------------------------
  `GET`    `/`                        Backend welcome response.
  `GET`    `/health`                  Health check.
  `POST`   `/analyze`                 Analyse a project request.
  `POST`   `/api/v1/briefs/analyze`   Versioned analysis endpoint.

Example request:

``` json
{
  "project_request": "Build a landing page with a contact form and email signup."
}
```

### Authentication and project workflow

  ------------------------------------------------------------------------------------------------------------------
  Method                  Endpoint                                                           Purpose
  ----------------------- ------------------------------------------------------------------ -----------------------
  `POST`                  `/api/v1/auth/register`                                            Create an account.

  `POST`                  `/api/v1/auth/login`                                               Sign in and receive a
                                                                                             bearer token.

  `GET`                   `/api/v1/auth/me`                                                  Get the authenticated
                                                                                             account.

  `POST`                  `/api/v1/projects`                                                 Save a project.

  `GET`                   `/api/v1/projects`                                                 List the signed-in
                                                                                             user's projects.

  `GET`                   `/api/v1/projects/{project_id}`                                    Retrieve an owned
                                                                                             project.

  `PUT`                   `/api/v1/projects/{project_id}/brief`                              Save a brief update and
                                                                                             version snapshot.

  `GET`                   `/api/v1/projects/{project_id}/versions`                           Retrieve brief history.

  `POST`                  `/api/v1/projects/{project_id}/replies`                            Interpret a client
                                                                                             reply and create a
                                                                                             pending proposal.

  `GET`                   `/api/v1/projects/{project_id}/proposals`                          List proposals and
                                                                                             decisions.

  `POST`                  `/api/v1/projects/{project_id}/proposals/{proposal_id}/decision`   Accept, edit, or reject
                                                                                             a proposal.

  `POST`                  `/api/v1/evidence/assess`                                          Assess claims against
                                                                                             the original request.
  ------------------------------------------------------------------------------------------------------------------

Project, version, proposal, and evidence workflow routes require
authentication. Project access is scoped to the authenticated owner.

## Testing

Run the full Python test suite from the repository root.

**Windows PowerShell**

``` powershell
$env:PYTHONPATH = "backend;ai_engine"
python -m pytest
```

**macOS / Linux**

``` bash
PYTHONPATH="backend:ai_engine" python -m pytest
```

The suite includes AI-engine validation, evidence handling, schema
checks, analysis behaviour, question merging, and backend workflow
tests.

Build the frontend production bundle:

``` bash
cd frontend
npm install
npm run build
```

## Responsible AI, privacy and security

BriefReady is an assistant for requirements review, not an autonomous
project manager.

-   The original client request should remain the reference source.
-   Model output is validated before it is used by the application.
-   Evidence quotes are checked against the submitted request.
-   Missing, unclear, inferred, or unsupported details should remain
    visible for review.
-   Client replies create proposals; they do not silently overwrite the
    active brief.
-   A person must review the proposed change and explicitly accept,
    edit, or reject it.
-   Users should remove confidential or personal information that is not
    needed before sending a request to an external AI provider.
-   API keys and signing secrets belong in backend environment
    variables, never in frontend bundles or source control.

## Known limitations and deployment notes

-   LLMs can miss requirements, misunderstand context, or generate an
    incorrect interpretation. Evidence matching is not a guarantee of
    semantic correctness.
-   Missing-information and conflict detection are not exhaustive.
    Important scope decisions still require discussion with the client.
-   The current persistence implementation uses SQLite. A managed
    database, backup plan, and migration strategy should be evaluated
    before scaling to a multi-instance production deployment.
-   Production deployment must use HTTPS, a strong
    `BRIEFREADY_SECRET_KEY`, restrictive `CORS_ORIGINS`, secure secret
    storage, monitoring, backups, and appropriate rate limits.
-   Confirm that the deployed frontend points to the intended backend
    and that both services use compatible environment settings.
-   The live frontend link is provided at the top. Deployment status and
    backend availability depend on the hosting configuration.

## Team

**Team O(n!) --- IIT Indore**

  -----------------------------------------------------------------------
  Member                              Contribution
  ----------------------------------- -----------------------------------
  **Pankaj Soni**                     Team lead; React request editor,
                                      review interface, and user-facing
                                      controls.

  **Shorya Khandelwal**               FastAPI backend, API integration,
                                      request/response validation, and
                                      frontend-backend communication.

  **Shivendram Dhangar**              AI/LLM integration, prompt design,
                                      requirement extraction, evidence
                                      matching, and output validation.
  -----------------------------------------------------------------------

The team collaboratively contributed to integration, testing,
documentation, and product validation.

## Acknowledgements

BriefReady is grounded in requirements-engineering principles:
elicitation, analysis, validation, and traceability. The project draws
on established software engineering practice and the principle that
client intent must be clarified before assumptions become commitments.

## License

No license has been specified in this repository documentation. Add a
`LICENSE` file and update this section before presenting the project as
open source.

------------------------------------------------------------------------

::: {align="center"}
### BriefReady

**Make the request clear before making the commitment.**

[Live application](https://o-n-lime.vercel.app) · [GitHub
repository](https://github.com/pankajsoni1661-stack/O-n-)
:::

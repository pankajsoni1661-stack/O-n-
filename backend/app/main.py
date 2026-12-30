import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Resolve project directories.
APP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = APP_DIR.parent
PROJECT_ROOT = BACKEND_DIR.parent

# Load backend/.env BEFORE importing modules that read environment variables.
load_dotenv(BACKEND_DIR / ".env")

# Locate the existing AI engine.
AI_ENGINE_PATH = PROJECT_ROOT / "ai_engine"
if str(AI_ENGINE_PATH) not in sys.path:
    sys.path.insert(0, str(AI_ENGINE_PATH))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Import only after environment configuration.
from app.workflows import router as workflows_router

from backend import (
    analyze_request,
    InvalidRequestError,
    LLMProviderError,
    LLMOutputError,
    ConfigError,
)

app = FastAPI(
    title="BriefReady API",
    description="AI-powered project requirement analysis",
    version="1.0.0",
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://localhost:3000",
    ).split(",")
    if origin.strip()
]

frontend_origin = os.getenv("FRONTEND_ORIGIN", "").strip().rstrip("/")
if frontend_origin and frontend_origin not in allowed_origins:
    allowed_origins.append(frontend_origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(workflows_router)


class AnalyzeRequest(BaseModel):
    project_request: str


@app.get("/")
def home():
    return {"message": "BriefReady Backend is running"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/analyze")
@app.post("/api/v1/briefs/analyze")
def analyze_brief(body: AnalyzeRequest):
    try:
        return analyze_request(body.project_request)
    except InvalidRequestError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except LLMProviderError as exc:
        raise HTTPException(status_code=502, detail=f"AI provider error: {exc}")
    except LLMOutputError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"AI returned unusable output: {exc}",
        )
    except ConfigError:
        raise HTTPException(
            status_code=500,
            detail="AI engine is not configured correctly",
        )
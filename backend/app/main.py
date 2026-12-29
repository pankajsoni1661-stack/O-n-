
import os
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.workflows import router as workflows_router

# Locate the existing AI engine.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
AI_ENGINE_PATH = PROJECT_ROOT / "ai_engine"

# Ensure Python imports the AI engine's backend package.
sys.path.insert(0, str(AI_ENGINE_PATH))

# Import the existing AI engine.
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

# Configurable CORS origins.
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

# Register the authenticated workflow API once; it owns all /api/v1/projects routes.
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

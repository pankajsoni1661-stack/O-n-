"""Minimal FastAPI wrapper around the AI engine. Teammates: copy the idea, not necessarily the file.

  pip install fastapi uvicorn
  python -m uvicorn --app-dir examples fastapi_example:app --reload
  then open http://127.0.0.1:8000/docs

analyze_request() is blocking (several seconds), so the endpoint is a plain `def`:
FastAPI runs it in a worker thread and the server stays responsive.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from backend import (  # noqa: E402
    ConfigError,
    InvalidRequestError,
    LLMOutputError,
    LLMProviderError,
    analyze_request,
)

app = FastAPI(title="BriefReady AI engine (demo wrapper)")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  # React dev servers; adjust as needed
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeIn(BaseModel):
    project_request: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze")
def analyze(body: AnalyzeIn) -> dict:
    try:
        return analyze_request(body.project_request)
    except InvalidRequestError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except LLMProviderError as exc:
        raise HTTPException(status_code=502, detail=f"AI provider error: {exc}")
    except LLMOutputError as exc:
        raise HTTPException(status_code=502, detail=f"AI returned unusable output: {exc}")
    except ConfigError:
        raise HTTPException(status_code=500, detail="AI engine is not configured correctly")
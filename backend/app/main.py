"""
FastAPI application entrypoint.

Run locally with:  uvicorn app.main:app --reload --port 8000
Docs then available at http://localhost:8000/docs
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routes import router

app = FastAPI(
    title="Student Marks Analytics API",
    description="Ingests student marks data and returns comprehensive statistical, "
                "predictive, and equity analysis.",
    version="1.0.0",
)

# CORS: wide open for local dev (the Vite dev server on :5173 talking to
# the API on :8000 are different origins). TIGHTEN THIS before any
# non-local deployment — replace allow_origins with your frontend's real
# domain. See README "Security considerations".
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}

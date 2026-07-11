"""
AI-Powered Code Reviewer - FastAPI backend.

Endpoints:
  POST /api/review  -> run an LLM-powered review of submitted code
  POST /api/report   -> generate a downloadable PDF report for a prior review
  GET  /             -> serve the simple frontend
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

from .llm_service import review_code
from .models import ReportRequest, ReviewRequest, ReviewResponse
from .report_generator import generate_pdf_report

app = FastAPI(
    title="AI Code Reviewer",
    description="LLM-powered multi-language automated code review API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SUPPORTED_LANGUAGES = {
    "python", "java", "javascript", "typescript", "cpp", "c", "csharp",
    "go", "rust", "ruby", "php", "kotlin", "swift",
}


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/languages")
def languages():
    return {"languages": sorted(SUPPORTED_LANGUAGES)}


@app.post("/api/review", response_model=ReviewResponse)
def api_review(request: ReviewRequest):
    if not request.code.strip():
        raise HTTPException(status_code=400, detail="code must not be empty")
    try:
        return review_code(request.code, request.language, request.focus_areas)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"LLM review failed: {e}")


@app.post("/api/report")
def api_report(request: ReportRequest):
    pdf_bytes = generate_pdf_report(request.code, request.language, request.review)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=code_review_report.pdf"},
    )


# Serve the frontend last so /api/* routes above take priority
app.mount("/", StaticFiles(directory="static", html=True), name="static")

"""
AI-Powered Code Reviewer - FastAPI backend.

Endpoints:
  POST /api/review  -> run an LLM-powered review of submitted code
  POST /api/report   -> generate a downloadable PDF report for a prior review
  GET  /             -> serve the simple frontend
"""
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .db_models import ReviewHistory
from .llm_service import review_code
from .models import ReportRequest, ReviewRequest, ReviewResponse
from .report_generator import generate_pdf_report

# Creates the review_history table if it doesn't exist yet. Safe to call every
# startup - it's a no-op if the table is already there.
Base.metadata.create_all(bind=engine)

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
def api_review(request: ReviewRequest, db: Session = Depends(get_db)):
    if not request.code.strip():
        raise HTTPException(status_code=400, detail="code must not be empty")
    try:
        review = review_code(request.code, request.language, request.focus_areas)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"LLM review failed: {e}")

    # Persist the review so it survives a page refresh and shows up in history.
    record = ReviewHistory(
        language=review.language,
        code=request.code,
        summary=review.summary,
        overall_quality_score=review.overall_quality_score,
        review_json=review.model_dump(),
    )
    db.add(record)
    db.commit()

    return review


@app.get("/api/history")
def api_history(limit: int = 20, db: Session = Depends(get_db)):
    """Return the most recent reviews, newest first."""
    records = (
        db.query(ReviewHistory)
        .order_by(ReviewHistory.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": r.id,
            "language": r.language,
            "summary": r.summary,
            "overall_quality_score": r.overall_quality_score,
            "created_at": r.created_at.isoformat(),
        }
        for r in records
    ]


@app.get("/api/history/{review_id}")
def api_history_detail(review_id: str, db: Session = Depends(get_db)):
    record = db.query(ReviewHistory).filter(ReviewHistory.id == review_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Review not found")
    return {
        "id": record.id,
        "language": record.language,
        "code": record.code,
        "created_at": record.created_at.isoformat(),
        "review": record.review_json,
    }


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

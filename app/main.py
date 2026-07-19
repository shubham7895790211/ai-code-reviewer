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
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .auth import create_access_token, get_current_user, hash_password, verify_password
from .auth_models import Token, UserCreate, UserOut
from .database import Base, engine, get_db
from .db_models import ReviewHistory, User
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


@app.post("/api/auth/register", response_model=UserOut, status_code=201)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == user_in.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(email=user_in.email, hashed_password=hash_password(user_in.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.post("/api/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    # form_data.username holds the email (OAuth2's standard form field is
    # called "username" even when you're authenticating by email).
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    token = create_access_token({"sub": user.id})
    return Token(access_token=token)


@app.get("/api/auth/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user


@app.post("/api/review", response_model=ReviewResponse)
def api_review(
    request: ReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not request.code.strip():
        raise HTTPException(status_code=400, detail="code must not be empty")
    try:
        review = review_code(request.code, request.language, request.focus_areas)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"LLM review failed: {e}")

    # Persist the review, tied to whoever is logged in.
    record = ReviewHistory(
        language=review.language,
        code=request.code,
        summary=review.summary,
        overall_quality_score=review.overall_quality_score,
        review_json=review.model_dump(),
        user_id=current_user.id,
    )
    db.add(record)
    db.commit()

    return review


@app.get("/api/history")
def api_history(
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return the current user's most recent reviews, newest first."""
    records = (
        db.query(ReviewHistory)
        .filter(ReviewHistory.user_id == current_user.id)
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
def api_history_detail(
    review_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    record = (
        db.query(ReviewHistory)
        .filter(ReviewHistory.id == review_id, ReviewHistory.user_id == current_user.id)
        .first()
    )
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
"""
Pydantic models used across the AI Code Reviewer API.
"""
from typing import List, Optional
from pydantic import BaseModel, Field


class ReviewRequest(BaseModel):
    code: str = Field(..., min_length=1, description="Source code to review")
    language: str = Field(..., description="Programming language, e.g. python, java, javascript, cpp")
    filename: Optional[str] = Field(None, description="Optional original filename")
    focus_areas: Optional[List[str]] = Field(
        default=None,
        description="Optional subset of areas to focus on: bugs, security, performance, style, complexity",
    )


class Issue(BaseModel):
    category: str  # bug | security | performance | style | code_smell
    severity: str  # critical | high | medium | low | info
    line: Optional[int] = None
    title: str
    explanation: str
    suggestion: str


class ComplexityEstimate(BaseModel):
    time_complexity: str
    space_complexity: str
    reasoning: str


class RefactorSuggestion(BaseModel):
    description: str
    refactored_code: str


class ReviewResponse(BaseModel):
    language: str
    summary: str
    overall_quality_score: int = Field(..., ge=0, le=100)
    issues: List[Issue] = []
    complexity: Optional[ComplexityEstimate] = None
    refactor_suggestions: List[RefactorSuggestion] = []
    best_practices_notes: List[str] = []


class ReportRequest(BaseModel):
    code: str
    language: str
    review: ReviewResponse

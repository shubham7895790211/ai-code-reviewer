"""
Generates a downloadable PDF report from a ReviewResponse.
"""
import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .models import ReviewResponse

SEVERITY_COLORS = {
    "critical": colors.HexColor("#b91c1c"),
    "high": colors.HexColor("#c2410c"),
    "medium": colors.HexColor("#b45309"),
    "low": colors.HexColor("#0f766e"),
    "info": colors.HexColor("#1d4ed8"),
}


def _styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="H1Custom", fontSize=20, spaceAfter=12, textColor=colors.HexColor("#111827")))
    styles.add(ParagraphStyle(name="H2Custom", fontSize=14, spaceAfter=8, spaceBefore=16, textColor=colors.HexColor("#1f2937")))
    styles.add(ParagraphStyle(name="Body", fontSize=10, leading=14))
    styles.add(ParagraphStyle(name="Code", fontName="Courier", fontSize=8, leading=11, backColor=colors.HexColor("#f3f4f6")))
    return styles


def generate_pdf_report(code: str, language: str, review: ReviewResponse) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)
    styles = _styles()
    story = []

    story.append(Paragraph("AI Code Review Report", styles["H1Custom"]))
    story.append(Paragraph(f"Language: {language} &nbsp;|&nbsp; Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", styles["Body"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph(f"Overall Quality Score: {review.overall_quality_score}/100", styles["H2Custom"]))
    story.append(Paragraph(review.summary, styles["Body"]))

    if review.complexity:
        story.append(Paragraph("Complexity Estimate", styles["H2Custom"]))
        c = review.complexity
        story.append(Paragraph(f"Time Complexity: {c.time_complexity}", styles["Body"]))
        story.append(Paragraph(f"Space Complexity: {c.space_complexity}", styles["Body"]))
        story.append(Paragraph(c.reasoning, styles["Body"]))

    if review.issues:
        story.append(Paragraph(f"Issues Found ({len(review.issues)})", styles["H2Custom"]))
        table_data = [["Severity", "Category", "Title", "Line"]]
        for issue in review.issues:
            table_data.append([issue.severity, issue.category, issue.title, str(issue.line or "-")])
        table = Table(table_data, colWidths=[2.5 * cm, 3 * cm, 8 * cm, 1.5 * cm])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111827")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
                ]
            )
        )
        story.append(table)
        story.append(Spacer(1, 10))

        for issue in review.issues:
            story.append(Paragraph(f"[{issue.severity.upper()}] {issue.title}", styles["Body"]))
            story.append(Paragraph(f"<i>{issue.explanation}</i>", styles["Body"]))
            story.append(Paragraph(f"Suggestion: {issue.suggestion}", styles["Body"]))
            story.append(Spacer(1, 6))

    if review.refactor_suggestions:
        story.append(Paragraph("Refactor Suggestions", styles["H2Custom"]))
        for r in review.refactor_suggestions:
            story.append(Paragraph(r.description, styles["Body"]))
            story.append(Paragraph(r.refactored_code.replace("\n", "<br/>"), styles["Code"]))
            story.append(Spacer(1, 8))

    if review.best_practices_notes:
        story.append(Paragraph("Best Practice Notes", styles["H2Custom"]))
        for note in review.best_practices_notes:
            story.append(Paragraph(f"• {note}", styles["Body"]))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()

import json
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from app.utils.config import REPORTS_DIR
from app.models.schemas import AnalysisResponse, ScoreBreakdown, MentorReviewReport, LintIssue
from app.services.pdf_generator import build_pdf_report

router = APIRouter()

@router.get("/report/{project_id}", response_model=AnalysisResponse)
async def get_report_json(project_id: str):
    report_json_path = REPORTS_DIR / f"{project_id}.json"
    
    if not report_json_path.exists():
        raise HTTPException(status_code=404, detail="Report not found. Please run the analysis first.")
        
    try:
        with open(report_json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return AnalysisResponse(**data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read report: {str(e)}")

@router.get("/download/{project_id}")
async def download_report_pdf(project_id: str):
    report_json_path = REPORTS_DIR / f"{project_id}.json"
    pdf_path = REPORTS_DIR / f"{project_id}.pdf"
    
    if not report_json_path.exists():
        raise HTTPException(status_code=404, detail="JSON report not found. Run analysis before downloading PDF.")
        
    # Generate PDF if it doesn't exist
    if not pdf_path.exists():
        try:
            with open(report_json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                
            # Reconstruct schemas
            score = ScoreBreakdown(**data["score"])
            review = MentorReviewReport(**data["review"])
            lint_issues = [LintIssue(**item) for item in data["lint_issues"]]
            metrics = data["metrics"]
            
            build_pdf_report(
                output_path=pdf_path,
                project_id=project_id,
                score=score,
                review=review,
                lint_issues=lint_issues,
                metrics=metrics
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to generate PDF: {str(e)}")
            
    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=f"AI_Mentor_Report_{project_id}.pdf"
    )

import json
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.models.schemas import AnalysisResponse
from app.utils.config import REPORTS_DIR
from app.services.upload_service import get_project_dir
from app.parsers.project_parser import parse_project
from app.analyzers.static_analyzer import analyze_project_static
from app.services.ai_engine import get_mentor_review
from app.services.scoring_engine import calculate_project_score

router = APIRouter()

class AnalysisRequest(BaseModel):
    project_id: str
    provider: str = "ollama" # ollama, groq, huggingface
    api_key: Optional[str] = None
    model_name: Optional[str] = None

@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_project(request: AnalysisRequest):
    project_dir = get_project_dir(request.project_id)
    
    if not project_dir.exists():
        raise HTTPException(status_code=404, detail="Project directory not found. Please upload again.")
        
    try:
        # 1. AST parser
        files, complexity_items, metrics = parse_project(project_dir)
        
        # 2. Static lint checks
        lint_issues = analyze_project_static(project_dir)
        
        # Add metadata language info to metrics
        from app.services.upload_service import detect_languages
        metrics["languages"] = detect_languages(project_dir)
        
        # 3. AI mentorship review
        review = get_mentor_review(
            project_dir=project_dir,
            files=files,
            lint_issues=lint_issues,
            metrics=metrics,
            provider=request.provider,
            api_key=request.api_key,
            model_name=request.model_name
        )
        
        # 4. Senior Developer score grading
        score = calculate_project_score(
            project_dir=project_dir,
            files=files,
            lint_issues=lint_issues,
            complexity_items=complexity_items,
            metrics=metrics
        )
        
        # Construct and validate complete response
        response_data = AnalysisResponse(
            project_id=request.project_id,
            score=score,
            review=review,
            metrics=metrics,
            lint_issues=lint_issues
        )
        
        # Save structured JSON report to storage
        report_path = REPORTS_DIR / f"{request.project_id}.json"
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(response_data.model_dump_json(indent=2))
            
        return response_data
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to analyze project: {str(e)}")

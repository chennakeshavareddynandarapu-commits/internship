from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
from app.models.schemas import UploadResponse
from app.services.upload_service import save_and_extract_upload
from app.services.git_service import clone_git_repo

router = APIRouter()

class GitUploadRequest(BaseModel):
    repo_url: str

@router.post("/upload", response_model=UploadResponse)
async def upload_project_zip(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file selected.")
    
    project_id, file_count, languages, tree = save_and_extract_upload(file)
    
    return UploadResponse(
        project_id=project_id,
        message="ZIP file uploaded and extracted successfully.",
        file_count=file_count,
        languages=languages,
        tree=tree
    )

@router.post("/upload/git", response_model=UploadResponse)
async def upload_github_url(request: GitUploadRequest):
    url = request.repo_url.strip()
    if not url.startswith("http://") and not url.startswith("https://"):
        raise HTTPException(status_code=400, detail="Invalid URL scheme. Must be HTTP or HTTPS.")
        
    project_id, file_count, languages, tree = clone_git_repo(url)
    
    return UploadResponse(
        project_id=project_id,
        message="GitHub repository cloned successfully.",
        file_count=file_count,
        languages=languages,
        tree=tree
    )

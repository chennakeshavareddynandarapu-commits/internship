import os
import httpx
import shutil
import zipfile
from pathlib import Path
from typing import Tuple, List
from fastapi import HTTPException
from app.services.upload_service import generate_project_id, get_project_dir, build_tree, detect_languages
from app.models.schemas import ProjectTree

# Check if git is available via GitPython
try:
    import git
    GIT_AVAILABLE = True
except ImportError:
    GIT_AVAILABLE = False

def download_github_zip(repo_url: str, dest_dir: Path) -> Path:
    """
    Downloads repository ZIP for public repositories as a fallback when git is not installed.
    Transforms: https://github.com/username/repo -> https://github.com/username/repo/archive/refs/heads/main.zip
    """
    # Clean repo url
    repo_url = repo_url.strip().rstrip("/")
    if not repo_url.startswith("https://github.com/"):
        raise HTTPException(status_code=400, detail="Only GitHub URLs are supported in zip download fallback.")
        
    parts = repo_url.split("/")
    if len(parts) < 5:
        raise HTTPException(status_code=400, detail="Invalid GitHub URL structure.")
        
    username = parts[3]
    repo_name = parts[4]
    
    # Try default branches: main, then master
    branches = ["main", "master"]
    zip_downloaded = False
    temp_zip = dest_dir / f"{repo_name}.zip"
    
    for branch in branches:
        download_url = f"https://github.com/{username}/{repo_name}/archive/refs/heads/{branch}.zip"
        try:
            with httpx.Client(follow_redirects=True, timeout=30.0) as client:
                response = client.get(download_url)
                if response.status_code == 200:
                    with open(temp_zip, "wb") as f:
                        f.write(response.content)
                    zip_downloaded = True
                    break
        except Exception:
            continue
            
    if not zip_downloaded:
        raise HTTPException(
            status_code=400, 
            detail="Failed to download GitHub repository ZIP. Verify repository visibility, existence, or branch name (defaulting to main/master)."
        )
        
    return temp_zip

def clone_git_repo(repo_url: str) -> Tuple[str, int, List[str], ProjectTree]:
    project_id = generate_project_id()
    project_dir = get_project_dir(project_id)
    project_dir.mkdir(parents=True, exist_ok=True)
    
    cloned_successfully = False
    
    if GIT_AVAILABLE:
        try:
            git.Repo.clone_from(repo_url, project_dir, depth=1)
            cloned_successfully = True
        except Exception as e:
            # Fallback to ZIP download if cloning fails
            pass
            
    if not cloned_successfully:
        # Fallback ZIP download
        try:
            zip_path = download_github_zip(repo_url, project_dir)
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(project_dir)
            zip_path.unlink()
            
            # Since github zip extracts to a subdirectory (e.g. repo-main), move files up to root project_dir
            subdirs = [d for d in project_dir.iterdir() if d.is_dir()]
            if len(subdirs) == 1:
                inner_dir = subdirs[0]
                for file_entry in inner_dir.iterdir():
                    shutil.move(str(file_entry), str(project_dir / file_entry.name))
                inner_dir.rmdir()
        except HTTPException:
            if project_dir.exists():
                shutil.rmtree(project_dir)
            raise
        except Exception as e:
            if project_dir.exists():
                shutil.rmtree(project_dir)
            raise HTTPException(status_code=500, detail=f"Git import failed: {str(e)}")
            
    # Count files
    file_count = 0
    skip_dirs = {".git", "node_modules", "venv", ".venv", "__pycache__"}
    for root, dirs, files in os.walk(project_dir):
        dirs[:] = [d for d in dirs if d not in skip_dirs and not d.startswith(".")]
        file_count += len(files)
        
    languages = detect_languages(project_dir)
    tree = build_tree(project_dir, project_dir)
    
    return project_id, file_count, languages, tree

import os
import shutil
import zipfile
import uuid
from pathlib import Path
from typing import List, Tuple, Dict, Any
from fastapi import UploadFile, HTTPException
from app.utils.config import UPLOAD_DIR
from app.models.schemas import ProjectTree

def generate_project_id() -> str:
    return str(uuid.uuid4())

def get_project_dir(project_id: str) -> Path:
    return UPLOAD_DIR / project_id

def safe_extract_zip(zip_file_path: Path, extract_to: Path):
    """
    Extracts a zip file while preventing zip slip vulnerability
    """
    extract_to = extract_to.resolve()
    with zipfile.ZipFile(zip_file_path, 'r') as zip_ref:
        for member in zip_ref.infolist():
            # Resolve absolute path of member file
            target_path = Path(os.path.abspath(extract_to / member.filename))
            # Check if path starts with extract_to path to prevent path traversal
            if not str(target_path).startswith(str(extract_to)):
                raise HTTPException(status_code=400, detail="Malformed ZIP file: outside target path traversal detected.")
        zip_ref.extractall(extract_to)

def build_tree(path: Path, base_path: Path) -> ProjectTree:
    path = Path(path)
    relative_path = str(path.relative_to(base_path)).replace("\\", "/")
    
    # Avoid scanning heavy folders like venv, node_modules, .git
    skip_dirs = {".git", "node_modules", "venv", ".venv", "__pycache__", "build", "dist", ".gemini"}
    
    if path.is_file():
        return ProjectTree(name=path.name, is_dir=False, path=relative_path, children=None)
    
    children = []
    try:
        for entry in sorted(path.iterdir(), key=lambda e: (not e.is_dir(), e.name.lower())):
            if entry.name in skip_dirs or entry.name.startswith("."):
                continue
            children.append(build_tree(entry, base_path))
    except PermissionError:
        pass
        
    return ProjectTree(name=path.name, is_dir=True, path=relative_path, children=children)

def detect_languages(project_dir: Path) -> List[str]:
    exts = set()
    lang_map = {
        ".py": "Python",
        ".js": "JavaScript",
        ".ts": "TypeScript",
        ".jsx": "React (JS)",
        ".tsx": "React (TS)",
        ".html": "HTML",
        ".css": "CSS",
        ".java": "Java",
        ".cpp": "C++",
        ".c": "C",
        ".go": "Go",
        ".rs": "Rust",
        ".rb": "Ruby",
        ".php": "PHP",
        ".cs": "C#",
        ".md": "Markdown",
        ".json": "JSON"
    }
    
    skip_dirs = {".git", "node_modules", "venv", ".venv", "__pycache__", "build", "dist"}
    
    for root, dirs, files in os.walk(project_dir):
        # Prune search dirs
        dirs[:] = [d for d in dirs if d not in skip_dirs and not d.startswith(".")]
        for file in files:
            ext = Path(file).suffix.lower()
            if ext in lang_map:
                exts.add(lang_map[ext])
                
    return list(exts) if exts else ["Unknown"]

def save_and_extract_upload(file: UploadFile) -> Tuple[str, int, List[str], ProjectTree]:
    project_id = generate_project_id()
    project_dir = get_project_dir(project_id)
    project_dir.mkdir(parents=True, exist_ok=True)
    
    file_ext = Path(file.filename).suffix.lower()
    temp_zip_path = project_dir / f"temp_{project_id}{file_ext}"
    
    # Save uploaded file
    try:
        with open(temp_zip_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        if file_ext == ".zip":
            # Extract zip
            safe_extract_zip(temp_zip_path, project_dir)
            temp_zip_path.unlink() # delete the zip itself after extraction
        else:
            # Single file upload
            dest_file = project_dir / file.filename
            dest_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(temp_zip_path, dest_file)
            
    except Exception as e:
        if project_dir.exists():
            shutil.rmtree(project_dir)
        raise HTTPException(status_code=500, detail=f"Failed to save upload: {str(e)}")
        
    # Count files
    file_count = 0
    skip_dirs = {".git", "node_modules", "venv", ".venv", "__pycache__"}
    for root, dirs, files in os.walk(project_dir):
        dirs[:] = [d for d in dirs if d not in skip_dirs and not d.startswith(".")]
        file_count += len(files)
        
    languages = detect_languages(project_dir)
    tree = build_tree(project_dir, project_dir)
    
    return project_id, file_count, languages, tree

import os
import re
import json
import subprocess
from pathlib import Path
from typing import List
from app.models.schemas import LintIssue

def run_ruff_linter(project_dir: Path) -> List[LintIssue]:
    issues = []
    try:
        # Check if ruff is in PATH
        result = subprocess.run(
            ["ruff", "check", "--format=json", "."],
            cwd=project_dir,
            capture_output=True,
            text=True,
            shell=True
        )
        
        # Ruff returns non-zero code if it finds issues, which is normal.
        if result.stdout:
            raw_issues = json.loads(result.stdout)
            for item in raw_issues:
                filename = item.get("filename", "")
                # Make relative to project_dir
                rel_path = os.path.relpath(filename, project_dir).replace("\\", "/")
                
                issues.append(LintIssue(
                    file=rel_path,
                    line=item.get("location", {}).get("row", 1),
                    column=item.get("location", {}).get("column", 1),
                    code=item.get("code", "RUFF"),
                    message=item.get("message", ""),
                    severity="Error" if item.get("code", "").startswith("E") or item.get("code", "").startswith("F") else "Warning"
                ))
    except Exception:
        # Ruff executable failed or not installed, fallback to pattern-based analysis
        pass
        
    return issues

def run_fallback_linter(project_dir: Path) -> List[LintIssue]:
    issues = []
    
    # Common regex patterns for issues
    patterns = {
        r"except\s*:": ("W101", "Bare 'except:' clause is dangerous as it catches SystemExit and KeyboardInterrupt. Use 'except Exception:' instead.", "Warning"),
        r"eval\s*\(": ("S101", "Use of eval() detected. This is a severe security risk.", "Error"),
        r"exec\s*\(": ("S102", "Use of exec() detected. This is a severe security risk.", "Error"),
        r"(api_key|password|secret|token)\s*=\s*['\"][a-zA-Z0-9_\-]{8,}['\"]": ("S103", "Possible hardcoded credential or api key found.", "Error"),
        r"def\s+[a-zA-Z0-9_]+\s*\(.*=\s*\[\]": ("W102", "Mutable default argument ([]) detected. Can cause unexpected shared-state bugs.", "Warning"),
        r"def\s+[a-zA-Z0-9_]+\s*\(.*=\s*\{\}": ("W103", "Mutable default argument ({}) detected. Can cause unexpected shared-state bugs.", "Warning"),
        r"import\s+pdb|pdb\.set_trace\(\)": ("W104", "Active debugger breakpoint (pdb) in production code.", "Error"),
        r"print\s*\(": ("W105", "Avoid using raw 'print()' statements. Consider configuring a standard 'logging' handler instead.", "Style"),
    }
    
    skip_dirs = {".git", "node_modules", "venv", ".venv", "__pycache__"}
    
    for root, dirs, files in os.walk(project_dir):
        dirs[:] = [d for d in dirs if d not in skip_dirs and not d.startswith(".")]
        for file in files:
            if not file.endswith(".py"):
                continue
            
            file_path = Path(root) / file
            rel_path = str(file_path.relative_to(project_dir)).replace("\\", "/")
            
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    lines = f.readlines()
                    
                for idx, line in enumerate(lines):
                    line_num = idx + 1
                    
                    # 1. Line length checks
                    if len(line) > 120:
                        issues.append(LintIssue(
                            file=rel_path,
                            line=line_num,
                            column=120,
                            code="W001",
                            message="Line too long (exceeds 120 characters). Consider wrapping.",
                            severity="Style"
                        ))
                    
                    # 2. Pattern checks
                    for regex, (code, message, severity) in patterns.items():
                        if re.search(regex, line):
                            issues.append(LintIssue(
                                file=rel_path,
                                line=line_num,
                                column=1,
                                code=code,
                                message=message,
                                severity=severity
                            ))
            except Exception:
                pass
                
    return issues

def analyze_project_static(project_dir: Path) -> List[LintIssue]:
    # Run both and deduplicate / merge
    ruff_issues = run_ruff_linter(project_dir)
    fallback_issues = run_fallback_linter(project_dir)
    
    # Merge and prioritize ruff issues if found, else return fallback
    if ruff_issues:
        # Deduplicate and merge styles
        seen = set((item.file, item.line, item.code) for item in ruff_issues)
        for fb in fallback_issues:
            if (fb.file, fb.line, fb.code) not in seen:
                ruff_issues.append(fb)
        return ruff_issues
    return fallback_issues

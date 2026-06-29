import os
from pathlib import Path
from typing import List, Dict, Any
from app.models.schemas import ScoreBreakdown, FileMeta, LintIssue, ComplexityItem

def calculate_project_score(
    project_dir: Path,
    files: List[FileMeta],
    lint_issues: List[LintIssue],
    complexity_items: List[ComplexityItem],
    metrics: Dict[str, Any]
) -> ScoreBreakdown:
    # 1. Readability (Max 15)
    readability = 15
    # Deduct for lint issues with code style (e.g., lines too long)
    style_warnings = sum(1 for item in lint_issues if item.severity.lower() == "style" or "W" in item.code)
    readability -= min(6, style_warnings // 3)
    
    # Check comment ratio (recommended 15%-30% comment lines)
    comment_ratio = metrics.get("comment_ratio", 0.0)
    if comment_ratio < 0.10:
        readability -= 3
    elif comment_ratio < 0.18:
        readability -= 1
    elif comment_ratio > 0.40:
        # Too many comments, could be code clutter
        readability -= 1
    readability = max(3, readability)

    # 2. Maintainability (Max 15)
    maintainability = 15
    # Deduct for highly complex functions
    high_complexity_funcs = sum(1 for item in complexity_items if item.complexity > 10)
    maintainability -= min(6, high_complexity_funcs * 2)
    
    # Deduct for general warnings
    general_warnings = sum(1 for item in lint_issues if item.severity.lower() == "warning")
    maintainability -= min(4, general_warnings // 4)
    
    # Deduct if average complexity per file is high
    avg_complexity = sum(f.complexity for f in files) / (len(files) if files else 1)
    if avg_complexity > 8:
        maintainability -= 2
    maintainability = max(3, maintainability)

    # 3. Testing (Max 15)
    testing = 15
    # Check for test files
    has_test_files = False
    skip_dirs = {".git", "node_modules", "venv", ".venv", "__pycache__"}
    for root, dirs, files_in_dir in os.walk(project_dir):
        dirs[:] = [d for d in dirs if d not in skip_dirs and not d.startswith(".")]
        for file in files_in_dir:
            file_lower = file.lower()
            if "test" in file_lower or "_spec" in file_lower:
                has_test_files = True
                break
        if has_test_files:
            break
            
    if not has_test_files:
        testing = 4 # default minimal score if no tests exist
    else:
        # Check ratio of tests to source code (simple heuristic)
        test_file_count = 0
        src_file_count = 0
        for f in files:
            if "test" in f.name.lower():
                test_file_count += 1
            else:
                src_file_count += 1
        if test_file_count > 0 and src_file_count > 0:
            ratio = test_file_count / src_file_count
            if ratio < 0.1:
                testing = 10 # low test coverage ratio
            else:
                testing = 15
    testing = max(0, testing)

    # 4. Architecture (Max 15)
    architecture = 15
    total_files = metrics.get("total_files", 1)
    
    # A single huge file has poor separation of concerns
    if total_files == 1 and metrics.get("total_lines_of_code", 0) > 150:
        architecture -= 4
        
    # Check directories structure. If project is completely flat, deduct points
    subdirs = [d for d in project_dir.iterdir() if d.is_dir() and not d.name.startswith(".") and d.name not in skip_dirs]
    if not subdirs and total_files > 4:
        architecture -= 3
        
    # Deduct for global variable usages or modular violations (represented in lint rules)
    architecture = max(4, architecture)

    # 5. Security (Max 15)
    security = 15
    critical_security = sum(1 for item in lint_issues if item.severity.lower() == "error" and item.code.startswith("S"))
    security -= min(10, critical_security * 5)
    
    # Deduct for other security issues
    sec_warnings = sum(1 for item in lint_issues if "security" in item.message.lower() or item.code.startswith("S"))
    security -= min(5, sec_warnings * 2)
    security = max(0, security)

    # 6. Performance (Max 10)
    performance = 10
    # Average cyclomatic complexity indicates branching density
    avg_complexity = sum(f.complexity for f in files) / (len(files) if files else 1)
    if avg_complexity > 15:
        performance -= 3
    elif avg_complexity > 8:
        performance -= 1
        
    # Performance warnings
    perf_lints = sum(1 for item in lint_issues if "performance" in item.message.lower())
    performance -= min(4, perf_lints * 2)
    performance = max(2, performance)

    # 7. Documentation (Max 10)
    documentation = 10
    # Check for README.md
    has_readme = any((project_dir / "README.md").exists() or (project_dir / "readme.md").exists() or (project_dir / "README.txt").exists() for _ in [1])
    if not has_readme:
        documentation -= 4
        
    # Check for docstrings count in python files
    total_python_files = sum(1 for f in files if f.name.endswith(".py"))
    if total_python_files > 0:
        docstring_count = 0
        for root, dirs, files_in_dir in os.walk(project_dir):
            dirs[:] = [d for d in dirs if d not in skip_dirs and not d.startswith(".")]
            for file in files_in_dir:
                if file.endswith(".py"):
                    try:
                        with open(Path(root) / file, "r", encoding="utf-8", errors="ignore") as f:
                            parsed_tree = ast.parse(f.read())
                            for node in ast.walk(parsed_tree):
                                if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Module)):
                                    if ast.get_docstring(node):
                                        docstring_count += 1
                    except Exception:
                        pass
        # Average docstrings per python file
        avg_docstrings = docstring_count / total_python_files
        if avg_docstrings < 0.2:
            documentation -= 3
        elif avg_docstrings < 0.5:
            documentation -= 1
            
    documentation = max(2, documentation)

    # 8. Error Handling (Max 5)
    error_handling = 5
    # Count bare excepts or empty exception catches
    bare_excepts = sum(1 for item in lint_issues if item.code == "W101" or "bare except" in item.message.lower())
    error_handling -= min(4, bare_excepts * 2)
    error_handling = max(1, error_handling)

    # Calculate Total
    total = readability + maintainability + testing + architecture + security + performance + documentation + error_handling
    
    return ScoreBreakdown(
        readability=readability,
        maintainability=maintainability,
        testing=testing,
        architecture=architecture,
        security=security,
        performance=performance,
        documentation=documentation,
        error_handling=error_handling,
        total=total
    )

import os
import ast
from pathlib import Path
from typing import List, Dict, Any, Tuple
from app.models.schemas import FileMeta, ComplexityItem

# Attempt to import radon
try:
    from radon.visitors import ComplexityVisitor
    RADON_AVAILABLE = True
except ImportError:
    RADON_AVAILABLE = False

class FallbackComplexityVisitor(ast.NodeVisitor):
    """
    Fallback cyclomatic complexity calculator in case radon is not available.
    Increments complexity score for decision points (branch nodes).
    """
    def __init__(self):
        self.complexity = 1
        self.functions = []

    def visit_FunctionDef(self, node):
        func_visitor = FallbackComplexityVisitor()
        for child in node.body:
            func_visitor.visit(child)
        # Store sub-functions and complexity
        self.functions.append((node.name, func_visitor.complexity, node.lineno))
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node):
        self.visit_FunctionDef(node)

    def visit_If(self, node):
        self.complexity += 1
        self.generic_visit(node)

    def visit_For(self, node):
        self.complexity += 1
        self.generic_visit(node)

    def visit_AsyncFor(self, node):
        self.complexity += 1
        self.generic_visit(node)

    def visit_While(self, node):
        self.complexity += 1
        self.generic_visit(node)

    def visit_ExceptHandler(self, node):
        self.complexity += 1
        self.generic_visit(node)

    def visit_BoolOp(self, node):
        # e.g., and/or compound conditions
        self.complexity += len(node.values) - 1
        self.generic_visit(node)

def get_complexity_rank(score: int) -> str:
    if score <= 5:
        return "A" # Low complexity, clean
    elif score <= 10:
        return "B" # Moderate
    elif score <= 20:
        return "C" # High complexity
    elif score <= 30:
        return "D" # Very high
    elif score <= 40:
        return "E" # Dangerous
    else:
        return "F" # Unmaintainable code

def parse_python_file(file_path: Path) -> Tuple[List[str], List[str], List[str], int, int, List[Dict[str, Any]]]:
    """
    Parses a single python file using standard AST to extract:
    - Classes
    - Functions
    - Imports
    - Lines of code and comments count
    - Function complexity metrics
    """
    classes = []
    functions = []
    imports = []
    lines_of_code = 0
    comment_lines = 0
    complexities = []

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        lines = content.splitlines()
        lines_of_code = len(lines)
        for line in lines:
            trimmed = line.strip()
            if trimmed.startswith("#"):
                comment_lines += 1

        tree = ast.parse(content)

        # Basic AST walker for structure
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                classes.append(node.name)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # If nested under a class, we list it but tag it
                functions.append(node.name)
            elif isinstance(node, ast.Import):
                for name in node.names:
                    imports.append(name.name)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                for name in node.names:
                    imports.append(f"{module}.{name.name}")

        # Compute complexity
        if RADON_AVAILABLE:
            try:
                v = ComplexityVisitor.from_code(content)
                for func in v.functions:
                    complexities.append({
                        "name": func.name,
                        "complexity": func.complexity,
                        "lineno": func.lineno
                    })
            except Exception:
                # Radon failed parser, fallback
                complexities = calculate_fallback_complexity(tree)
        else:
            complexities = calculate_fallback_complexity(tree)

    except Exception:
        # Unparseable syntax or empty file
        pass

    return classes, functions, imports, lines_of_code, comment_lines, complexities

def calculate_fallback_complexity(tree: ast.AST) -> List[Dict[str, Any]]:
    visitor = FallbackComplexityVisitor()
    visitor.visit(tree)
    complexities = []
    for name, score, lineno in visitor.functions:
        complexities.append({
            "name": name,
            "complexity": score,
            "lineno": lineno
        })
    return complexities

def parse_project(project_dir: Path) -> Tuple[List[FileMeta], List[ComplexityItem], Dict[str, Any]]:
    file_metas = []
    all_complexity_items = []
    
    total_loc = 0
    total_comments = 0
    total_classes = 0
    total_functions = 0
    
    skip_dirs = {".git", "node_modules", "venv", ".venv", "__pycache__", "build", "dist"}
    
    for root, dirs, files in os.walk(project_dir):
        dirs[:] = [d for d in dirs if d not in skip_dirs and not d.startswith(".")]
        for file in files:
            file_path = Path(root) / file
            rel_path = str(file_path.relative_to(project_dir)).replace("\\", "/")
            
            # Metadata defaults
            classes = []
            functions = []
            imports = []
            loc = 0
            comments = 0
            file_complexity = 1.0
            
            if file.endswith(".py"):
                classes, functions, imports, loc, comments, complexities = parse_python_file(file_path)
                
                # Convert file complexities to ComplexityItems
                for item in complexities:
                    all_complexity_items.append(ComplexityItem(
                        function=item["name"],
                        complexity=item["complexity"],
                        complexity_rank=get_complexity_rank(item["complexity"]),
                        file=rel_path
                    ))
                
                if complexities:
                    file_complexity = sum(c["complexity"] for c in complexities) / len(complexities)
                
                total_classes += len(classes)
                total_functions += len(functions)
            else:
                # Basic parsing for non-python files
                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        lines = f.readlines()
                    loc = len(lines)
                    for line in lines:
                        if line.strip().startswith(("//", "/*", "*", "<!--", "-->")):
                            comments += 1
                except Exception:
                    pass

            total_loc += loc
            total_comments += comments
            
            file_metas.append(FileMeta(
                name=file,
                path=rel_path,
                size=file_path.stat().st_size if file_path.exists() else 0,
                lines_of_code=loc,
                comment_lines=comments,
                classes=classes,
                functions=functions,
                complexity=file_complexity
            ))

    project_summary = {
        "total_lines_of_code": total_loc,
        "total_comment_lines": total_comments,
        "total_files": len(file_metas),
        "total_classes": total_classes,
        "total_functions": total_functions,
        "comment_ratio": round(total_comments / (total_loc if total_loc > 0 else 1), 3)
    }

    # Sort complexities to find the worst ones
    all_complexity_items.sort(key=lambda x: x.complexity, reverse=True)

    return file_metas, all_complexity_items, project_summary

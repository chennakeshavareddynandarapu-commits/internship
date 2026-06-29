import json
import re
import httpx
from pathlib import Path
from typing import List, Dict, Any, Optional
from app.utils.config import OLLAMA_BASE_URL, OLLAMA_MODEL, GROQ_API_KEY, HF_API_TOKEN
from app.models.schemas import MentorReviewReport, FileMeta, LintIssue, ComplexityItem

SYSTEM_PROMPT = """
You are a Staff Software Engineer and an expert Code Mentor.
Your goal is to perform a detailed, educational review of the provided project files and metrics.
Instead of just pointing out bugs, explain the rationale behind changes, teach best practices, and suggest architectural patterns.

You must return a valid JSON object matching the schema below. Do not output any markdown formatting wrapper around the JSON. Do not include markdown code block syntax (like ```json ... ```) in your raw response. Just return the JSON object directly.

JSON Schema format:
{
  "summary": "High level summary of the codebase quality, language usage, and engineering health.",
  "strengths": ["list of structural strengths of the codebase"],
  "bugs": [
    {
      "issue": "Brief name of the bug",
      "severity": "Critical | Warning | Info",
      "file": "relative/file/path.py",
      "line": 10,
      "explanation": "Why this is a bug, how it affects behavior, and how to fix it."
    }
  ],
  "security_issues": [
    {
      "issue": "Brief name of the security issue",
      "severity": "Critical | Warning | Info",
      "file": "relative/file/path.py",
      "line": 15,
      "explanation": "Explanation of the vulnerability (e.g., OWASP top 10) and how to patch it."
    }
  ],
  "performance_issues": [
    {
      "issue": "Brief name of the performance issue",
      "severity": "Critical | Warning | Info",
      "file": "relative/file/path.py",
      "line": 20,
      "explanation": "Explanation of the bottleneck (e.g., unnecessary loops, database queries) and how to optimize it."
    }
  ],
  "design_patterns_detected": ["Singleton", "Factory", "etc."],
  "recommended_design_patterns": [
    {
      "pattern": "Strategy Pattern",
      "where": "Where to apply it (e.g., in checkout service)",
      "why": "How it decouples code, improves maintainability, and follows SOLID principles."
    }
  ],
  "architecture_improvements": "Detailed analysis of current project architecture and how to refactor into a cleaner design (e.g., layered, clean, or hexagonal).",
  "refactoring_suggestions": [
    {
      "file": "relative/file/path.py",
      "details": "Specific suggestions on how to split methods, reduce nested blocks, or rename variables."
    }
  ],
  "time_complexity_analysis": [
    {
      "function": "bubble_sort",
      "complexity": "O(n^2)",
      "reason": "Nested loops checking adjacent elements.",
      "suggestion": "Replace with merge sort O(n log n) or use built-in .sort()."
    }
  ],
  "unit_tests_needed": [
    {
      "file": "relative/file/path.py",
      "test_code": "def test_function_name():\\n    # unit test using pytest",
      "explanation": "Explain what edge cases this test covers and why it is important to prevent regressions."
    }
  ],
  "best_practices": ["Use logging instead of print", "Follow PEP-8", "etc."],
  "learning_resources": [
    {
      "topic": "Clean Code & SOLID Principles",
      "url": "https://refactoring.guru/"
    }
  ]
}
"""

def extract_primary_code(project_dir: Path, files: List[FileMeta]) -> str:
    """
    Selects important/complex files and extracts their contents for context.
    We limit the total payload to ~20,000 characters to keep requests light and fast.
    """
    sorted_files = sorted(files, key=lambda f: (f.complexity, f.lines_of_code), reverse=True)
    context_str = ""
    char_limit = 25000
    current_chars = 0
    
    for file_meta in sorted_files:
        if not file_meta.name.endswith(".py") and not file_meta.name.endswith((".js", ".ts", ".java", ".go")):
            continue
            
        file_path = project_dir / file_meta.path
        if not file_path.exists():
            continue
            
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
                
            header = f"\n\n--- FILE: {file_meta.path} ---\n"
            snippet = content[:5000] # max 5000 chars per file
            if len(content) > 5000:
                snippet += "\n... [Code Truncated to fit Context] ..."
                
            addition = header + snippet
            if current_chars + len(addition) > char_limit:
                break
                
            context_str += addition
            current_chars += len(addition)
        except Exception:
            pass
            
    return context_str

def clean_json_response(raw_text: str) -> str:
    """
    Cleans markdown code blocks or extra whitespace that the LLM might output.
    """
    text = raw_text.strip()
    match = re.search(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL | re.IGNORECASE)
    if match:
        text = match.group(1).strip()
        
    if text.startswith("```"):
        lines = text.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
        
    return text

def analyze_with_groq(prompt: str, api_key: str, model: str) -> str:
    """
    Calls Groq using OpenAI-compatible API
    """
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": model or "llama-3.3-70b-versatile",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.2
    }
    
    with httpx.Client(timeout=60.0) as client:
        response = client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        
        result_json = response.json()
        try:
            choices = result_json.get("choices", [])
            if choices:
                return choices[0].get("message", {}).get("content", "")
        except (KeyError, IndexError) as e:
            raise ValueError(f"Unexpected response structure from Groq API: {str(e)}")
            
    raise ValueError("Empty response from Groq API.")

def analyze_with_huggingface(prompt: str, api_token: str, model: str) -> str:
    """
    Calls Hugging Face serverless Inference API
    """
    model_id = model or "meta-llama/Llama-3.2-3B-Instruct"
    url = f"https://api-inference.huggingface.co/models/{model_id}"
    
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json"
    }
    
    # HF prompt format helper: We embed System Prompt inside the user instructions
    full_prompt = f"<|system|>\n{SYSTEM_PROMPT}\n<|user|>\n{prompt}\n<|assistant|>\n"
    
    payload = {
        "inputs": full_prompt,
        "parameters": {
            "max_new_tokens": 2048,
            "temperature": 0.2,
            "return_full_text": False
        }
    }
    
    with httpx.Client(timeout=90.0) as client:
        response = client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        
        result = response.json()
        
        # Hugging Face usually returns [{"generated_text": "..."}]
        if isinstance(result, list) and len(result) > 0:
            return result[0].get("generated_text", "")
        elif isinstance(result, dict):
            # Sometimes returns directly if the model output is structured differently
            if "generated_text" in result:
                return result["generated_text"]
            raise ValueError(f"Hugging Face API returned error details: {result.get('error', 'Unknown Error')}")
            
    raise ValueError("Empty response from Hugging Face Inference API.")

def analyze_with_ollama(prompt: str, base_url: str, model: str) -> str:
    url = f"{base_url.rstrip('/')}/api/generate"
    
    payload = {
        "model": model or OLLAMA_MODEL,
        "system": SYSTEM_PROMPT,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0.2
        }
    }
    
    with httpx.Client(timeout=90.0) as client:
        response = client.post(url, json=payload)
        response.raise_for_status()
        
        result_json = response.json()
        return result_json.get("response", "")

def get_mentor_review(
    project_dir: Path, 
    files: List[FileMeta], 
    lint_issues: List[LintIssue], 
    metrics: Dict[str, Any],
    provider: str = "ollama",
    api_key: Optional[str] = None,
    model_name: Optional[str] = None
) -> MentorReviewReport:
    """
    Compiles code summaries and metrics and runs it through the chosen AI engine.
    """
    code_context = extract_primary_code(project_dir, files)
    
    lint_summary = []
    for issue in lint_issues[:30]:
        lint_summary.append(f"- {issue.file}:{issue.line}: [{issue.code}] {issue.message} ({issue.severity})")
        
    project_metrics_summary = f"""
    Files: {metrics.get('total_files')}
    Lines of Code: {metrics.get('total_lines_of_code')}
    Comment Lines: {metrics.get('total_comment_lines')}
    Comment Ratio: {metrics.get('comment_ratio')}
    Classes Count: {metrics.get('total_classes')}
    Functions Count: {metrics.get('total_functions')}
    """
    
    prompt = f"""
    Please review this project. Here are the core metrics:
    {project_metrics_summary}
    
    Static Code Analysis Warnings:
    {"None" if not lint_summary else "\n".join(lint_summary)}
    
    Codebase Source Files Context:
    {code_context}
    
    Generate your review report in the specified JSON structure.
    """
    
    raw_response = ""
    try:
        if provider == "groq":
            active_key = api_key or GROQ_API_KEY
            if not active_key:
                raise ValueError("Groq API Key is not configured.")
            raw_response = analyze_with_groq(prompt, active_key, model_name)
            
        elif provider == "huggingface":
            active_token = api_key or HF_API_TOKEN
            if not active_token:
                raise ValueError("Hugging Face API Token is not configured.")
            raw_response = analyze_with_huggingface(prompt, active_token, model_name)
            
        else: # Default: ollama
            active_model = model_name or OLLAMA_MODEL
            raw_response = analyze_with_ollama(prompt, OLLAMA_BASE_URL, active_model)
            
    except Exception as e:
        # Fallback to local mock data if the API encounters errors
        raw_response = get_mock_review_data(files, str(e))
            
    try:
        cleaned = clean_json_response(raw_response)
        parsed = json.loads(cleaned)
        return MentorReviewReport(**parsed)
    except Exception as e:
        return parse_default_report_from_mock(files, str(e))

def get_mock_review_data(files: List[FileMeta], error_info: str = "") -> str:
    """
    Fallback mock generator in case both Ollama and cloud APIs are unreachable.
    """
    err_msg = f" (API issue: {error_info})" if error_info else ""
    report = {
        "summary": f"This is a offline review report generated by the Mentor engine fallback{err_msg}.",
        "strengths": ["Modular file layout", "Readable functions"],
        "bugs": [
            {
                "issue": "Mock bug check",
                "severity": "Warning",
                "file": files[0].path if files else "app.py",
                "line": 1,
                "explanation": "This is a mock warning because the AI reviewer is offline or key is missing. Make sure your Ollama, Groq, or Hugging Face settings are correct."
            }
        ],
        "security_issues": [],
        "performance_issues": [],
        "design_patterns_detected": ["N/A"],
        "recommended_design_patterns": [
            {
                "pattern": "Factory Pattern",
                "where": "Object generation points",
                "why": "Simplifies testing and isolates initialization routines."
            }
        ],
        "architecture_improvements": "Consider dividing API paths and database handlers into separated models to align with clean design concepts.",
        "refactoring_suggestions": [
            {
                "file": files[0].path if files else "app.py",
                "details": "Split heavy methods into smaller blocks."
            }
        ],
        "time_complexity_analysis": [
            {
                "function": "main",
                "complexity": "O(1)",
                "reason": "Constant time execution.",
                "suggestion": "No optimization needed."
            }
        ],
        "unit_tests_needed": [
            {
                "file": files[0].path if files else "app.py",
                "test_code": "def test_mock_fallback():\n    assert True",
                "explanation": "Validates base logic execution."
            }
        ],
        "best_practices": ["Configure logging", "Write unit tests for core API features"],
        "learning_resources": [
            {
                "topic": "Getting Started with Ollama",
                "url": "https://ollama.com/"
            }
        ]
    }
    return json.dumps(report)

def parse_default_report_from_mock(files: List[FileMeta], error_msg: str) -> MentorReviewReport:
    raw = get_mock_review_data(files, error_msg)
    data = json.loads(raw)
    data["summary"] = f"Review engine encountered parsing error ({error_msg}). Returned fallback data. Please ensure model output is in strict JSON."
    return MentorReviewReport(**data)

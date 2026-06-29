from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class FileMeta(BaseModel):
    name: str
    path: str
    size: int
    lines_of_code: int
    comment_lines: int
    classes: List[str]
    functions: List[str]
    complexity: float

class ProjectTree(BaseModel):
    name: str
    is_dir: bool
    path: str
    children: Optional[List['ProjectTree']] = None

class UploadResponse(BaseModel):
    project_id: str
    message: str
    file_count: int
    languages: List[str]
    tree: ProjectTree

class LintIssue(BaseModel):
    file: str
    line: int
    column: int
    code: str
    message: str
    severity: str # Warning, Error, Style

class ComplexityItem(BaseModel):
    function: str
    complexity: int
    complexity_rank: str # A, B, C, D, E, F
    file: str

class ScoreBreakdown(BaseModel):
    readability: int
    maintainability: int
    testing: int
    architecture: int
    security: int
    performance: int
    documentation: int
    error_handling: int
    total: int

class BugIssue(BaseModel):
    issue: str
    severity: str # Critical, Warning, Info
    file: str
    line: int
    explanation: str

class PatternRecommendation(BaseModel):
    pattern: str
    where: str
    why: str

class ComplexityAnalysis(BaseModel):
    function: str
    complexity: str # e.g. O(n^2), O(n log n)
    reason: str
    suggestion: str

class UnitTestSuite(BaseModel):
    file: str
    test_code: str
    explanation: str

class LearningResource(BaseModel):
    topic: str
    url: str

class MentorReviewReport(BaseModel):
    summary: str
    strengths: List[str]
    bugs: List[BugIssue]
    security_issues: List[BugIssue]
    performance_issues: List[BugIssue]
    design_patterns_detected: List[str]
    recommended_design_patterns: List[PatternRecommendation]
    architecture_improvements: str
    refactoring_suggestions: List[Dict[str, str]]
    time_complexity_analysis: List[ComplexityAnalysis]
    unit_tests_needed: List[UnitTestSuite]
    best_practices: List[str]
    learning_resources: List[LearningResource]

class AnalysisResponse(BaseModel):
    project_id: str
    score: ScoreBreakdown
    review: MentorReviewReport
    metrics: Dict[str, Any]
    lint_issues: List[LintIssue]

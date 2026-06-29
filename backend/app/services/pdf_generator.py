import datetime
from pathlib import Path
from typing import Dict, Any, List
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, Preformatted
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from app.models.schemas import ScoreBreakdown, MentorReviewReport, LintIssue, ComplexityItem

# Define custom HSL/Hex colors matching modern palette
PRIMARY_COLOR = colors.HexColor("#1A365D")   # Dark Navy
SECONDARY_COLOR = colors.HexColor("#2B6CB0") # Medium Blue
ACCENT_COLOR = colors.HexColor("#319795")    # Teal
NEUTRAL_DARK = colors.HexColor("#2D3748")    # Charcoal
NEUTRAL_LIGHT = colors.HexColor("#EDF2F7")   # Light Grey
WHITE = colors.HexColor("#FFFFFF")

# Severity colors
COLOR_CRITICAL = colors.HexColor("#C53030")  # Dark Red
COLOR_WARNING = colors.HexColor("#DD6B20")   # Orange
COLOR_INFO = colors.HexColor("#3182CE")      # Blue

def build_pdf_report(
    output_path: Path,
    project_id: str,
    score: ScoreBreakdown,
    review: MentorReviewReport,
    lint_issues: List[LintIssue],
    metrics: Dict[str, Any]
):
    # Setup document geometry (0.75-inch margins)
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        rightMargin=54,
        leftMargin=54,
        topMargin=54,
        bottomMargin=54
    )
    
    styles = getSampleStyleSheet()
    
    # Custom typography style templates
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontSize=24,
        leading=28,
        textColor=PRIMARY_COLOR,
        spaceAfter=15
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontSize=12,
        leading=16,
        textColor=SECONDARY_COLOR,
        spaceAfter=25
    )
    
    h1_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontSize=16,
        leading=20,
        textColor=PRIMARY_COLOR,
        spaceBefore=20,
        spaceAfter=10,
        keepWithNext=True
    )
    
    h2_style = ParagraphStyle(
        'SubSectionHeader',
        parent=styles['Heading3'],
        fontSize=12,
        leading=16,
        textColor=SECONDARY_COLOR,
        spaceBefore=12,
        spaceAfter=6,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'BodyTextCustom',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        textColor=NEUTRAL_DARK,
        spaceAfter=10
    )
    
    code_style = ParagraphStyle(
        'CodeSnippet',
        parent=styles['Code'],
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#2C3E50"),
        backgroundColor=colors.HexColor("#F8F9FA"),
        borderColor=colors.HexColor("#BDC3C7"),
        borderWidth=0.5,
        borderPadding=6,
        spaceAfter=12
    )
    
    bold_body_style = ParagraphStyle(
        'BoldBody',
        parent=body_style,
        fontName='Helvetica-Bold'
    )
    
    table_header_style = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontSize=10,
        leading=12,
        textColor=WHITE,
        fontName='Helvetica-Bold'
    )

    table_cell_style = ParagraphStyle(
        'TableCell',
        parent=body_style,
        fontSize=9,
        leading=12,
        spaceAfter=0
    )

    story = []
    
    # 1. Header block
    story.append(Paragraph("AI Software Engineering Mentor", title_style))
    story.append(Paragraph(f"Comprehensive Project Quality Review Report &middot; {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}", subtitle_style))
    
    # 2. Metadata / Project Info
    metadata_data = [
        [Paragraph("<b>Project ID:</b>", body_style), Paragraph(project_id, body_style), 
         Paragraph("<b>Languages:</b>", body_style), Paragraph(", ".join(metrics.get("languages", ["Python"])), body_style)],
        [Paragraph("<b>Total Files:</b>", body_style), Paragraph(str(metrics.get("total_files", 0)), body_style), 
         Paragraph("<b>Lines of Code:</b>", body_style), Paragraph(str(metrics.get("total_lines_of_code", 0)), body_style)],
        [Paragraph("<b>Comment Ratio:</b>", body_style), Paragraph(f"{float(metrics.get('comment_ratio', 0.0)) * 100:.1f}%", body_style), 
         Paragraph("<b>Total Classes/Funcs:</b>", body_style), Paragraph(f"{metrics.get('total_classes', 0)} / {metrics.get('total_functions', 0)}", body_style)]
    ]
    meta_table = Table(metadata_data, colWidths=[1.2*inch, 2.3*inch, 1.3*inch, 2.2*inch])
    meta_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('LINEBELOW', (0,-1), (-1,-1), 1, SECONDARY_COLOR),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 15))
    
    # 3. Score summary dashboard
    story.append(Paragraph("Senior Developer Rating Scorecard", h1_style))
    score_data = [
        [Paragraph("Category", table_header_style), Paragraph("Score", table_header_style), Paragraph("Weight", table_header_style), Paragraph("Evaluation Rating", table_header_style)],
        [Paragraph("Readability", table_cell_style), Paragraph(f"{score.readability} / 15", table_cell_style), Paragraph("15%", table_cell_style), Paragraph("Comments, naming, style violations", table_cell_style)],
        [Paragraph("Maintainability", table_cell_style), Paragraph(f"{score.maintainability} / 15", table_cell_style), Paragraph("15%", table_cell_style), Paragraph("Complexity, refactoring triggers", table_cell_style)],
        [Paragraph("Testing", table_cell_style), Paragraph(f"{score.testing} / 15", table_cell_style), Paragraph("15%", table_cell_style), Paragraph("Test suites coverage, structures", table_cell_style)],
        [Paragraph("Architecture", table_cell_style), Paragraph(f"{score.architecture} / 15", table_cell_style), Paragraph("15%", table_cell_style), Paragraph("Separation of concerns, design", table_cell_style)],
        [Paragraph("Security", table_cell_style), Paragraph(f"{score.security} / 15", table_cell_style), Paragraph("15%", table_cell_style), Paragraph("Vulnerabilities, data leaks", table_cell_style)],
        [Paragraph("Performance", table_cell_style), Paragraph(f"{score.performance} / 10", table_cell_style), Paragraph("10%", table_cell_style), Paragraph("Nesting loops, bottleneck blocks", table_cell_style)],
        [Paragraph("Documentation", table_cell_style), Paragraph(f"{score.documentation} / 10", table_cell_style), Paragraph("10%", table_cell_style), Paragraph("Readme details, docstrings coverage", table_cell_style)],
        [Paragraph("Error Handling", table_cell_style), Paragraph(f"{score.error_handling} / 5", table_cell_style), Paragraph("5%", table_cell_style), Paragraph("Robust try-catches, exceptions", table_cell_style)],
        [Paragraph("<b>OVERALL SCORE</b>", bold_body_style), Paragraph(f"<b>{score.total} / 100</b>", bold_body_style), Paragraph("<b>100%</b>", bold_body_style), Paragraph("<b>Senior Developer Competency Rating</b>", bold_body_style)]
    ]
    
    score_table = Table(score_data, colWidths=[2.0*inch, 1.2*inch, 1.0*inch, 2.8*inch])
    score_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY_COLOR),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0,1), (-1,-2), [WHITE, NEUTRAL_LIGHT]),
        ('BACKGROUND', (0,-1), (-1,-1), NEUTRAL_LIGHT),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('TOPPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(score_table)
    story.append(Spacer(1, 20))
    
    # 4. Executive Summary
    story.append(Paragraph("Executive Quality Summary", h1_style))
    story.append(Paragraph(review.summary, body_style))
    
    # Strengths
    story.append(Paragraph("Key Code Strengths", h2_style))
    for strg in review.strengths:
        story.append(Paragraph(f"&bull; {strg}", body_style))
        
    story.append(Spacer(1, 15))
    story.append(PageBreak()) # Move to next page for Issues list
    
    # 5. Bugs and Issues
    story.append(Paragraph("Identified Code Defects & Warnings", h1_style))
    
    # Compile critical bugs, performance and security issues from LLM and Static analysis
    all_issues = []
    # Convert LLM bugs to standard formatting
    for bug in review.bugs:
        all_issues.append(("Bug", bug.severity, f"{bug.file}:{bug.line}", bug.issue, bug.explanation))
    for sec in review.security_issues:
        all_issues.append(("Security", sec.severity, f"{sec.file}:{sec.line}", sec.issue, sec.explanation))
    for perf in review.performance_issues:
        all_issues.append(("Performance", perf.severity, f"{perf.file}:{perf.line}", perf.issue, perf.explanation))
        
    # Standard static lints
    for issue in lint_issues[:15]: # Limit to 15 to prevent huge PDF sizes
        all_issues.append(("Static Lint", issue.severity, f"{issue.file}:{issue.line}", f"{issue.code}: {issue.message}", "Static pattern check flags syntax, imports, style or standard smells."))
        
    if not all_issues:
        story.append(Paragraph("No critical bugs or code warnings were identified. Code is clean!", body_style))
    else:
        issue_rows = [
            [Paragraph("Type", table_header_style), Paragraph("Severity", table_header_style), Paragraph("File Location", table_header_style), Paragraph("Issue / Detail", table_header_style)]
        ]
        for itype, isev, iloc, iname, iexpl in all_issues[:25]: # limit output
            severity_style = ParagraphStyle(
                'SeverityStyle',
                parent=table_cell_style,
                textColor=COLOR_CRITICAL if isev.lower() in ("critical", "error") else (COLOR_WARNING if isev.lower() == "warning" else COLOR_INFO),
                fontName='Helvetica-Bold'
            )
            issue_rows.append([
                Paragraph(itype, table_cell_style),
                Paragraph(isev, severity_style),
                Paragraph(iloc, table_cell_style),
                Paragraph(f"<b>{iname}</b><br/>{iexpl}", table_cell_style)
            ])
            
        issue_table = Table(issue_rows, colWidths=[1.0*inch, 1.0*inch, 1.8*inch, 3.2*inch])
        issue_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), SECONDARY_COLOR),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [WHITE, NEUTRAL_LIGHT]),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
            ('TOPPADDING', (0,0), (-1,-1), 6),
        ]))
        story.append(issue_table)
        
    story.append(Spacer(1, 15))
    story.append(PageBreak())
    
    # 6. Complexity Analysis
    story.append(Paragraph("Algorithmic & Time Complexity Analysis", h1_style))
    story.append(Paragraph("Below are estimated time/space complexities for critical code functions alongside recommended alternatives:", body_style))
    
    if not review.time_complexity_analysis:
        story.append(Paragraph("No complex functions or algorithms were evaluated.", body_style))
    else:
        comp_rows = [
            [Paragraph("Function Name", table_header_style), Paragraph("Complexity", table_header_style), Paragraph("Rationale", table_header_style), Paragraph("Mentor Recommendation", table_header_style)]
        ]
        for c_item in review.time_complexity_analysis:
            comp_rows.append([
                Paragraph(f"<b>{c_item.function}()</b>", table_cell_style),
                Paragraph(c_item.complexity, table_cell_style),
                Paragraph(c_item.reason, table_cell_style),
                Paragraph(c_item.suggestion, table_cell_style)
            ])
            
        comp_table = Table(comp_rows, colWidths=[1.5*inch, 1.1*inch, 2.2*inch, 2.2*inch])
        comp_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), PRIMARY_COLOR),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [WHITE, NEUTRAL_LIGHT]),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
            ('TOPPADDING', (0,0), (-1,-1), 6),
        ]))
        story.append(comp_table)
        
    story.append(Spacer(1, 20))

    # 7. Design Patterns
    story.append(Paragraph("Design Patterns & Architecture Recommendations", h1_style))
    story.append(Paragraph(f"<b>Detected Patterns:</b> {', '.join(review.design_patterns_detected) if review.design_patterns_detected else 'None detected'}", body_style))
    
    story.append(Paragraph("Architectural Recommendations", h2_style))
    story.append(Paragraph(review.architecture_improvements, body_style))
    
    if review.recommended_design_patterns:
        pat_rows = [
            [Paragraph("Recommended Pattern", table_header_style), Paragraph("Application Site", table_header_style), Paragraph("Rationale & SOLID Value", table_header_style)]
        ]
        for pat in review.recommended_design_patterns:
            pat_rows.append([
                Paragraph(f"<b>{pat.pattern}</b>", table_cell_style),
                Paragraph(pat.where, table_cell_style),
                Paragraph(pat.why, table_cell_style)
            ])
        pat_table = Table(pat_rows, colWidths=[1.8*inch, 2.0*inch, 3.2*inch])
        pat_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), ACCENT_COLOR),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [WHITE, NEUTRAL_LIGHT]),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
            ('TOPPADDING', (0,0), (-1,-1), 6),
        ]))
        story.append(pat_table)
        
    story.append(PageBreak())
    
    # 8. Testing & Unit Test Generation
    story.append(Paragraph("Recommended Unit Test Suites", h1_style))
    story.append(Paragraph("To ensure reliability, improve engineering quality, and avoid regressions, the mentor recommends implementing unit test cases:", body_style))
    
    for idx, test_suite in enumerate(review.unit_tests_needed[:3]): # print up to 3 test suggestions
        story.append(Paragraph(f"<b>{idx+1}. Target file:</b> [ {test_suite.file} ]", h2_style))
        story.append(Paragraph(test_suite.explanation, body_style))
        # Ensure code strings don't break page flow
        formatted_code = Preformatted(test_suite.test_code, code_style)
        story.append(KeepTogether([formatted_code]))
        story.append(Spacer(1, 10))
        
    # 9. Learning resources
    story.append(Spacer(1, 10))
    story.append(Paragraph("Recommended Study & Mentorship Resources", h1_style))
    for res in review.learning_resources:
        story.append(Paragraph(f"&bull; <b>{res.topic}:</b> <font color='#2B6CB0'><u>{res.url}</u></font>", body_style))
        
    # Build document
    doc.build(story)

import streamlit as st
import httpx
import os
from pathlib import Path
from components.sidebar import render_sidebar
from components.dashboard import render_dashboard
from components.tabs import render_tabs

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# Setup Streamlit page configuration
st.set_page_config(
    page_title="AI Software Engineering Mentor",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load Custom CSS styling
css_path = Path(__file__).parent / "styles.css"
if css_path.exists():
    with open(css_path, "r") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# Main Title Header
st.markdown("""
<div style="background: linear-gradient(135deg, #1A365D 0%, #2A4365 100%); padding: 1.5rem; border-radius: 12px; margin-bottom: 2rem; border: 1px solid rgba(255,255,255,0.05);">
    <h1 style="color: #FFFFFF; margin: 0; font-size: 2.25rem;">🎓 AI Software Engineering Mentor</h1>
    <p style="color: #CBD5E0; margin: 5px 0 0 0; font-size: 1.1rem;">Automated code grading, cyclomatic complexity profiling, architecture reviews, and senior developer mentorship.</p>
</div>
""", unsafe_allow_html=True)

# Call sidebar render
render_sidebar()

# Check if report analysis results are ready in session state
if "analysis" in st.session_state:
    project_id = st.session_state["project_id"]
    analysis = st.session_state["analysis"]
    
    # PDF download row
    st.markdown("### Mentorship Session Results")
    
    # PDF fetch button
    col1, col2 = st.columns([8, 2])
    with col1:
        st.write(f"Showing evaluation for project ID: `{project_id}`")
    with col2:
        try:
            # We request PDF from backend
            pdf_url = f"{BACKEND_URL}/api/download/{project_id}"
            response = httpx.get(pdf_url, timeout=30.0)
            if response.status_code == 200:
                st.download_button(
                    label="⬇️ Download PDF Report",
                    data=response.content,
                    file_name=f"AI_Mentor_Report_{project_id}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
            else:
                st.error("Failed to build PDF.")
        except Exception as e:
            st.warning("Backend offline for PDF download link.")
            
    # Render dashboard components
    render_dashboard(analysis)
    
    # Render tabbed metrics
    render_tabs(analysis)
    
else:
    # Empty State Landing Welcome Page
    st.markdown(r"""
    ### Welcome to the AI Software Engineering Mentor!
    
    This platform operates like a Senior Software Engineer conducting a comprehensive code review. It parses project files, runs static style & security checkers, computes cyclomatic complexities, and queries LLMs to output structural JSON reviews.
    
    #### How to use:
    1. **Upload your code:** Use the left sidebar to upload a **ZIP** archive of your repository, or enter a public **GitHub URL** to clone.
    2. **Choose your model engine:**
       - **Ollama**: Run code evaluations using models like `qwen2.5` or `llama3` running on your local machine.
       - **Groq & Hugging Face**: Fast cloud inference models using an API key or token if you do not have local GPUs.
    3. **Run Mentor Review**: Execute the full AST code walk, scoring rubric, and AI reviews.
    
    #### What you will receive:
    * **Senior Developer Grade (0-100)**: Rubric evaluation across readability, maintainability, tests, architecture, security, performance, docs, and error handling.
    * **Defects & Security Flags**: Programmatic linter detections and AI-supported explanations.
    * **Time/Space Complexity Ratings**: Real Big-O notations ($O(n \log n)$, $O(n^2)$) for heavy loop nodes.
    * **SOLID Refactoring and Patterns**: Recommendations for applying clean patterns (e.g., Factory, Strategy).
    * **Downloadable PDF Report**: Beautifully formatted executive summaries and scorecard spreadsheets.
    """)
    
    # Visual cards grid
    st.markdown("""
    <div class="metric-container" style="margin-top: 2rem;">
        <div class="metric-card">
            <div class="metric-label" style="color: #319795;">1. CODE PARSING & AST</div>
            <div class="metric-value" style="font-size: 1.25rem;">Deterministic Analysis</div>
            <div class="metric-desc">Inspects modules, functions, decorators, naming style violations, and cyclomatic complexity branch values.</div>
        </div>
        <div class="metric-card">
            <div class="metric-label" style="color: #3182CE;">2. AI MENTORSHIP REVIEW</div>
            <div class="metric-value" style="font-size: 1.25rem;">Cognitive Review</div>
            <div class="metric-desc">Leverages instruction-following LLMs to spot design pattern opportunities, architectural leaks, and mock tests.</div>
        </div>
        <div class="metric-card">
            <div class="metric-label" style="color: #E53E3E;">3. EXECUTIVE REPORTING</div>
            <div class="metric-value" style="font-size: 1.25rem;">PDF Generation</div>
            <div class="metric-desc">Builds structured, styled PDF reports combining grading rubric metrics and full refactoring guides.</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

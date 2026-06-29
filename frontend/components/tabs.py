import streamlit as st
import pandas as pd

def render_tabs(analysis_data: dict):
    review = analysis_data["review"]
    lint_issues = analysis_data["lint_issues"]
    metrics = analysis_data["metrics"]
    
    # 7 Tab panels
    tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
        "Overview", 
        "Bugs & Security", 
        "Code Smells", 
        "Design Patterns", 
        "Complexity", 
        "Unit Tests", 
        "Architecture"
    ])
    
    # Tab 1: Overview
    with tab1:
        st.markdown("### Executive Summary")
        st.write(review["summary"])
        
        st.markdown("### Key Strengths")
        for strg in review["strengths"]:
            st.markdown(f"- :white_check_mark: {strg}")
            
        st.markdown("### Developer Best Practices")
        for practice in review["best_practices"]:
            st.markdown(f"- :bulb: {practice}")
            
        st.markdown("### Learning & Mentorship Resources")
        for res in review["learning_resources"]:
            st.markdown(f"- [{res['topic']}]({res['url']})")

    # Tab 2: Bugs & Security
    with tab2:
        st.markdown("### Bug & Security Tracker")
        
        # Segment issues into tables
        bugs = review["bugs"]
        security = review["security_issues"]
        
        # Display Bugs
        if bugs:
            st.markdown("#### Code Defects & Logical Errors")
            for bug in bugs:
                severity_class = f"tag-{bug['severity'].lower()}"
                st.markdown(f"""
                <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 10px; margin-bottom: 12px;">
                    <span class="issue-tag {severity_class}">{bug['severity']}</span>
                    <strong>{bug['issue']}</strong> in <code>{bug['file']}:{bug['line']}</code>
                    <p style="margin-top: 5px; font-size: 0.9rem; color: #E2E8F0;">{bug['explanation']}</p>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.success("No logical bugs flagged by the AI mentor.")
            
        # Display Security
        if security:
            st.markdown("#### Security & Privacy Risks")
            for sec in security:
                severity_class = f"tag-{sec['severity'].lower()}"
                st.markdown(f"""
                <div style="background: rgba(255, 62, 62, 0.05); border: 1px solid rgba(229, 62, 62, 0.3); border-radius: 8px; padding: 10px; margin-bottom: 12px;">
                    <span class="issue-tag {severity_class}">{sec['severity']}</span>
                    <strong>{sec['issue']}</strong> in <code>{sec['file']}:{sec['line']}</code>
                    <p style="margin-top: 5px; font-size: 0.9rem; color: #E2E8F0;">{sec['explanation']}</p>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.success("No major security vulnerabilities found.")

        # Display static linters warnings
        if lint_issues:
            st.markdown("#### Linter Code Quality Violations")
            df_lint = pd.DataFrame(lint_issues)
            # Reorder columns
            df_lint = df_lint[["severity", "code", "file", "line", "message"]]
            st.dataframe(df_lint, use_container_width=True)

    # Tab 3: Code Smells
    with tab3:
        st.markdown("### Code Smells & Refactoring Suggestions")
        refactoring = review["refactoring_suggestions"]
        
        if refactoring:
            for smell in refactoring:
                st.markdown(f"**Target Location:** `{smell.get('file', 'Global')}`")
                st.info(smell.get("details", ""))
        else:
            st.success("Codebase follows clean guidelines; no major design smells identified.")

    # Tab 4: Design Patterns
    with tab4:
        st.markdown("### Design Patterns Audit")
        
        st.markdown("#### Detected Design Patterns")
        detected = review["design_patterns_detected"]
        if detected:
            cols = st.columns(len(detected))
            for idx, pat in enumerate(detected):
                with cols[idx]:
                    st.success(pat)
        else:
            st.info("No standardized object-oriented design patterns were recognized.")
            
        st.markdown("#### Recommended Architectural Patterns")
        recommended = review["recommended_design_patterns"]
        if recommended:
            for rec in recommended:
                st.markdown(f"##### :gear: {rec['pattern']}")
                st.markdown(f"**Apply here:** `{rec['where']}`")
                st.markdown(f"**Rationale:** {rec['why']}")
                st.markdown("---")

    # Tab 5: Complexity
    with tab5:
        st.markdown("### Algorithmic Complexity Analysis")
        st.write("Calculations mapping nesting conditions, AST depths, loop indicators, and Big-O efficiency analysis:")
        
        complexity_reports = review["time_complexity_analysis"]
        if complexity_reports:
            for item in complexity_reports:
                st.markdown(f"#### Function: `{item['function']}()`")
                col1, col2 = st.columns([1, 3])
                with col1:
                    st.metric(label="Time Complexity", value=item["complexity"])
                with col2:
                    st.write(f"**Rationale:** {item['reason']}")
                    st.write(f"**Improvement Pathway:** {item['suggestion']}")
                st.markdown("---")
        else:
            st.info("No complex loops or recursions were detected.")

    # Tab 6: Unit Tests
    with tab6:
        st.markdown("### Unit Test Generation Suite")
        st.write("Review the test suites generated by your AI engineering mentor:")
        
        tests = review["unit_tests_needed"]
        if tests:
            for idx, test in enumerate(tests):
                st.markdown(f"#### Code Coverage Plan: `{test['file']}`")
                st.write(test["explanation"])
                
                # Show Code
                st.code(test["test_code"], language="python")
                
                # Download button
                filename = f"test_{test['file'].split('/')[-1]}"
                st.download_button(
                    label=f"Download {filename}",
                    data=test["test_code"],
                    file_name=filename,
                    mime="text/plain",
                    key=f"dl_test_{idx}"
                )
                st.markdown("---")
        else:
            st.info("No unit test blocks were requested for this codebase.")

    # Tab 7: Architecture
    with tab7:
        st.markdown("### Codebase Architecture & Restructuring")
        st.markdown("#### Current Structure Evaluation")
        st.markdown(review["architecture_improvements"])
        
        st.markdown("#### Suggested Layered File Layout")
        st.markdown("""
        To optimize separation of concerns and scaling, consider shifting the directories to a layered structure:
        ```text
        project_root/
        ├── app/
        │   ├── core/           # Configurations, environment loads, security configs
        │   ├── database/       # DB interfaces, repositories
        │   ├── domain/         # Core business entities, schemas, domain rules
        │   ├── services/       # Business workflows, external client services
        │   ├── controllers/    # API routing, controllers, input mapping
        │   └── main.py         # Entry runner
        ├── tests/              # Pytest or testing suite files
        ├── requirements.txt
        └── README.md
        ```
        """)

import streamlit as st
import plotly.graph_objects as go

def render_score_gauge(score: int):
    fig = go.Figure(go.Indicator(
        mode = "gauge+number",
        value = score,
        domain = {'x': [0, 1], 'y': [0, 1]},
        title = {'text': "Senior Developer Score", 'font': {'size': 20, 'color': '#FFFFFF'}},
        gauge = {
            'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': "#718096"},
            'bar': {'color': "#319795"},
            'bgcolor': "rgba(255,255,255,0.05)",
            'borderwidth': 2,
            'bordercolor': "rgba(255,255,255,0.1)",
            'steps': [
                {'range': [0, 40], 'color': 'rgba(229, 62, 62, 0.2)'},
                {'range': [40, 70], 'color': 'rgba(221, 107, 32, 0.2)'},
                {'range': [70, 90], 'color': 'rgba(49, 130, 206, 0.2)'},
                {'range': [90, 100], 'color': 'rgba(72, 187, 120, 0.2)'}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': score
            }
        }
    ))
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font={'color': "#FFFFFF", 'family': "Outfit"},
        height=280,
        margin=dict(l=20, r=20, t=40, b=20)
    )
    return fig

def render_rating_stars(val: int, max_val: int) -> str:
    percentage = (val / max_val) * 100
    if percentage >= 90:
        return "★★★★★"
    elif percentage >= 70:
        return "★★★★☆"
    elif percentage >= 50:
        return "★★★☆☆"
    elif percentage >= 30:
        return "★★☆☆☆"
    else:
        return "★☆☆☆☆"

def render_dashboard(analysis_data: dict):
    score = analysis_data["score"]
    metrics = analysis_data["metrics"]
    
    # Grid summary rows
    col1, col2 = st.columns([1, 1.5])
    
    with col1:
        # High fidelity Plotly Gauge
        st.plotly_chart(render_score_gauge(score["total"]), use_container_width=True)
        
    with col2:
        st.markdown("### Engineering Evaluation Grid")
        st.write("Weighted metrics computed from AST code tree structure, comment distribution, linter patterns, and LLM code reviews:")
        
        # Grid layout for cards
        st.markdown(f"""
        <div class="metric-container">
            <div class="metric-card" style="border-left: 4px solid #3182CE;">
                <div class="metric-label">Readability</div>
                <div class="metric-value">{score['readability']} <span style="font-size:1rem;color:#718096;">/15</span></div>
                <div class="metric-desc">Style patterns: {render_rating_stars(score['readability'], 15)}</div>
            </div>
            <div class="metric-card" style="border-left: 4px solid #319795;">
                <div class="metric-label">Maintainability</div>
                <div class="metric-value">{score['maintainability']} <span style="font-size:1rem;color:#718096;">/15</span></div>
                <div class="metric-desc">Branch complexity: {render_rating_stars(score['maintainability'], 15)}</div>
            </div>
            <div class="metric-card" style="border-left: 4px solid #48BB78;">
                <div class="metric-label">Testing Quality</div>
                <div class="metric-value">{score['testing']} <span style="font-size:1rem;color:#718096;">/15</span></div>
                <div class="metric-desc">Unit coverage: {render_rating_stars(score['testing'], 15)}</div>
            </div>
        </div>
        
        <div class="metric-container">
            <div class="metric-card" style="border-left: 4px solid #ED8936;">
                <div class="metric-label">Architecture</div>
                <div class="metric-value">{score['architecture']} <span style="font-size:1rem;color:#718096;">/15</span></div>
                <div class="metric-desc">Coupling index: {render_rating_stars(score['architecture'], 15)}</div>
            </div>
            <div class="metric-card" style="border-left: 4px solid #E53E3E;">
                <div class="metric-label">Security</div>
                <div class="metric-value">{score['security']} <span style="font-size:1rem;color:#718096;">/15</span></div>
                <div class="metric-desc">Vulnerability rating: {render_rating_stars(score['security'], 15)}</div>
            </div>
            <div class="metric-card" style="border-left: 4px solid #ECC94B;">
                <div class="metric-label">Performance</div>
                <div class="metric-value">{score['performance']} <span style="font-size:1rem;color:#718096;">/10</span></div>
                <div class="metric-desc">Nesting depth: {render_rating_stars(score['performance'], 10)}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown("---")

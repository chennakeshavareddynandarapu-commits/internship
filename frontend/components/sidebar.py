import streamlit as st
import httpx
import os

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

def render_sidebar():
    st.sidebar.image("https://images.unsplash.com/photo-1531482615713-2afd69097998?auto=format&fit=crop&w=400&q=80", use_column_width=True, caption="Senior Engineering Mentor")
    st.sidebar.title("Configuration")
    
    # 1. Project upload type
    upload_type = st.sidebar.radio(
        "Upload Project Source",
        ["Upload ZIP", "GitHub URL"]
    )
    
    project_id = None
    file_count = 0
    languages = []
    tree = None
    
    if upload_type == "Upload ZIP":
        uploaded_file = st.sidebar.file_uploader("Choose a ZIP project archive", type="zip")
        if uploaded_file is not None:
            # Prevent double upload via caching project metadata in session
            if "last_uploaded_name" not in st.session_state or st.session_state["last_uploaded_name"] != uploaded_file.name:
                with st.spinner("Uploading and extracting project..."):
                    try:
                        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/zip")}
                        response = httpx.post(f"{BACKEND_URL}/api/upload", files=files, timeout=60.0)
                        if response.status_code == 200:
                            data = response.json()
                            st.session_state["project_id"] = data["project_id"]
                            st.session_state["file_count"] = data["file_count"]
                            st.session_state["languages"] = data["languages"]
                            st.session_state["tree"] = data["tree"]
                            st.session_state["last_uploaded_name"] = uploaded_file.name
                            # Clear old run results
                            if "analysis" in st.session_state:
                                del st.session_state["analysis"]
                            st.sidebar.success("Extracted successfully!")
                        else:
                            st.sidebar.error(f"Upload failed: {response.text}")
                    except Exception as e:
                        st.sidebar.error(f"Error connecting to backend: {str(e)}")
                        
    else:
        repo_url = st.sidebar.text_input("Git Repository URL", placeholder="https://github.com/user/repo")
        if st.sidebar.button("Clone & Import Repo"):
            if repo_url:
                with st.spinner("Cloning git repository..."):
                    try:
                        payload = {"repo_url": repo_url}
                        response = httpx.post(f"{BACKEND_URL}/api/upload/git", json=payload, timeout=60.0)
                        if response.status_code == 200:
                            data = response.json()
                            st.session_state["project_id"] = data["project_id"]
                            st.session_state["file_count"] = data["file_count"]
                            st.session_state["languages"] = data["languages"]
                            st.session_state["tree"] = data["tree"]
                            # Clear old run results
                            if "analysis" in st.session_state:
                                del st.session_state["analysis"]
                            st.sidebar.success("Repository cloned successfully!")
                        else:
                            st.sidebar.error(f"Failed to clone: {response.json().get('detail', 'Unknown error')}")
                    except Exception as e:
                        st.sidebar.error(f"Error connecting to backend: {str(e)}")
            else:
                st.sidebar.warning("Please enter a URL first.")

    st.sidebar.markdown("---")
    
    # 2. Model configuration
    st.sidebar.subheader("Review Engine Model")
    provider = st.sidebar.selectbox("LLM Provider", ["Ollama (Local)", "Groq (API Cloud)", "Hugging Face (Serverless API)"])
    
    provider_val = "ollama"
    model_name = "qwen2.5"
    api_key = ""
    
    if provider == "Ollama (Local)":
        provider_val = "ollama"
        model_name = st.sidebar.text_input("Ollama Model Name", value=st.session_state.get("model_name", "qwen2.5"))
        st.session_state["model_name"] = model_name
        st.sidebar.info("Tip: Ensure 'ollama serve' is running locally on port 11434 and the model is pulled.")
    elif provider == "Groq (API Cloud)":
        provider_val = "groq"
        model_name = st.sidebar.text_input("Groq Model Name", value=st.session_state.get("groq_model", "llama-3.3-70b-versatile"))
        st.session_state["groq_model"] = model_name
        api_key = st.sidebar.text_input("Groq API Key", type="password", value=st.session_state.get("groq_key", ""))
        st.session_state["groq_key"] = api_key
        st.sidebar.info("Recommended: llama-3.3-70b-versatile, llama-3.1-8b-instant")
    else: # Hugging Face (Serverless API)
        provider_val = "huggingface"
        model_name = st.sidebar.text_input("HF Model ID", value=st.session_state.get("hf_model", "meta-llama/Llama-3.2-3B-Instruct"))
        st.session_state["hf_model"] = model_name
        api_key = st.sidebar.text_input("Hugging Face API Token", type="password", value=st.session_state.get("hf_token", ""))
        st.session_state["hf_token"] = api_key
        st.sidebar.info("Recommended: meta-llama/Llama-3.2-3B-Instruct, Qwen/Qwen2.5-7B-Instruct")

    # 3. Analyze button
    st.sidebar.markdown("---")
    if "project_id" in st.session_state:
        st.sidebar.write(f"**Files:** {st.session_state['file_count']}")
        st.sidebar.write(f"**Detected Languages:** {', '.join(st.session_state['languages'])}")
        
        if st.sidebar.button("Run Mentorship Review", type="primary"):
            with st.spinner("Analyzing code, running linters, and querying LLM mentor... (This may take a minute)"):
                try:
                    payload = {
                        "project_id": st.session_state["project_id"],
                        "provider": provider_val,
                        "api_key": api_key if api_key else None,
                        "model_name": model_name if model_name else None
                    }
                    response = httpx.post(f"{BACKEND_URL}/api/analyze", json=payload, timeout=120.0)
                    if response.status_code == 200:
                        st.session_state["analysis"] = response.json()
                        st.rerun()
                    else:
                        st.sidebar.error(f"Analysis failed: {response.json().get('detail', 'Unknown error')}")
                except Exception as e:
                    st.sidebar.error(f"Error triggering analysis: {str(e)}")
    else:
        st.sidebar.info("Upload a ZIP file or enter a GitHub URL to start the review process.")

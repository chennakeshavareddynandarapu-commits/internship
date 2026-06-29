# AI Software Engineering Mentor

An AI-powered mentoring platform that parses codebase files, performs cyclomatic complexity analysis, evaluates style and security warnings using static code analyzers, grades the codebase against a senior developer rubric, and provides structural, educational feedback using local LLMs (Ollama) or cloud models (Gemini API).

---

## System Architecture

```
                   User
                     │
         Upload Project / GitHub URL
                     │
         ┌───────────▼───────────┐
         │   Streamlit Frontend  │
         └───────────┬───────────┘
                     │ REST API
         ┌───────────▼───────────┐
         │    FastAPI Backend    │
         └───────────┬───────────┘
                     ├───────────────────────┬───────────────────────┐
                     ▼                       ▼                       ▼
             [Upload Service]         [Project Parser]       [Static Analysis]
             (ZIPs, Git Clones)       (AST, complexity)      (Ruff, Flake8)
                     │                       │                       │
                     └───────────────────────┼───────────────────────┘
                                             ▼
                                     [Review Engine]
                             (Ollama or Gemini LLM Provider)
                                             │
                               Structured JSON Review Report
                                             │
                                   PDF + Dashboard Output
```

---

## Key Features

1. **Multi-Format Upload Service**: Upload ZIP files, single source files, or public GitHub links directly.
2. **Abstract Syntax Tree (AST) Parsing**: Extract metadata about functions, classes, import libraries, and lines of comments without loading entire files into LLM token counts.
3. **Cyclomatic Complexity Rating**: Calculate code branch density using `radon` (with custom AST visitor fallback).
4. **Programmatic Lints & Bad Smells**: Detect unused modules, bare exception blocks, hardcoded passwords, active breakpoints, and mutable arguments using `ruff` and fallback regex scanning.
5. **Weighted Rating Scorecard**: Grades software out of 100 points based on Readability (15), Maintainability (15), Testing (15), Architecture (15), Security (15), Performance (10), Documentation (10), and Error Handling (5).
6. **Time/Space Complexity Estimations**: Spot nested loops and estimate algorithm speed in Big-O notations ($O(1)$, $O(n \log n)$, $O(n^2)$).
7. **Refactoring Suggestions**: Recommends SOLID patterns (Strategy, Factory, Singleton) and generates copy-pasteable unit test files.
8. **Stunning PDF Reports**: Downloads styled executive summary sheets built dynamically with `reportlab`.

---

## Installation & Setup

You can run the application either **locally** or via **Docker Compose**.

### Option A: Local Run (Recommended for Development)

#### 1. Backend Server Setup
Navigate to the `backend/` directory:
```bash
cd backend
python -m venv venv
# On Windows
.\venv\Scripts\activate
# On Linux/macOS
source venv/bin/activate

pip install -r requirements.txt
```
Run the FastAPI backend server:
```bash
python -m app.main
```
The API docs will be available at `http://localhost:8000/docs`.

#### 2. Frontend Interface Setup
Navigate to the `frontend/` directory (in a new terminal):
```bash
cd frontend
python -m venv venv
# On Windows
.\venv\Scripts\activate
# On Linux/macOS
source venv/bin/activate

pip install -r requirements.txt
```
Run the Streamlit dashboard:
```bash
streamlit run app.py
```
The dashboard will open at `http://localhost:8501`.

---

### Option B: Docker Compose Execution

Ensure Docker and Docker Compose are installed on your machine, then run:
```bash
docker compose up --build
```
This builds and connects:
* **Backend**: FastAPI running at `http://localhost:8000`
* **Frontend**: Streamlit running at `http://localhost:8501`

*Note for local Ollama usage inside Docker*: The backend container accesses Ollama on the host via `http://host.docker.internal:11434`.

---

## Configure AI Review Models

Our review engine is dual-driven to maximize portability:

### 1. Local LLM via Ollama (Default)
Download and run Ollama from [ollama.com](https://ollama.com). Then pull your preferred model:
```bash
ollama run qwen2.5
# or
ollama run llama3
```
Ensure Ollama is running (`ollama serve`) on port `11434` before triggering a review from the sidebar.

### 2. Gemini API Fallback
If you do not have a dedicated GPU to run local LLMs, switch the **LLM Provider** to **Gemini API** in the sidebar and enter a Gemini API Key. The review engine will query Google's cloud model to complete the evaluation immediately.

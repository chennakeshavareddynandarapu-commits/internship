import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.utils.config import HOST, PORT
from app.api import health, upload, analyze, report

app = FastAPI(
    title="AI Software Engineering Mentor API",
    description="Backend analysis and AI review engine for grading software projects.",
    version="1.0.0"
)

# CORS Policy configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all origins for dev/docker ease
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(health.router, prefix="/api", tags=["System"])
app.include_router(upload.router, prefix="/api", tags=["Upload"])
app.include_router(analyze.router, prefix="/api", tags=["Analysis"])
app.include_router(report.router, prefix="/api", tags=["Reports"])

@app.get("/")
def read_root():
    return {
        "message": "Welcome to the AI Software Engineering Mentor API. Use POST /api/upload or POST /api/analyze.",
        "docs": "/docs"
    }

if __name__ == "__main__":
    uvicorn.run("main:app", host=HOST, port=PORT, reload=True)

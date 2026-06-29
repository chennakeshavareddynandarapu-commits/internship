from fastapi import APIRouter

router = APIRouter()

@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "services": {
            "uploader": "active",
            "parser": "active",
            "static_analyzer": "active",
            "scoring_engine": "active"
        }
    }

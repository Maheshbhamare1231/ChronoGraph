
from fastapi import FastAPI

app = FastAPI(
    title="ChronoGraph API",
    description="Temporal GraphRAG for Enterprise Forensics",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "project": "ChronoGraph",
        "message": "Welcome to ChronoGraph API",
        "status": "Running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "project": "ChronoGraph"
    }

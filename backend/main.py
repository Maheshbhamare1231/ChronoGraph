
import os
import requests

from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.retrieval.graph_retriever import retrieve_graph_events
from backend.generation.answer_generator import generate_answer


# =====================================
# LOAD ENVIRONMENT VARIABLES
# =====================================

load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env")

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")


# =====================================
# CHRONOGRAPH FASTAPI APPLICATION
# =====================================

app = FastAPI(
    title="ChronoGraph API",
    description="Temporal GraphRAG for Enterprise Forensics",
    version="1.0.0"
)


# =====================================
# CORS CONFIGURATION
# =====================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================
# HOME ENDPOINT
# =====================================

@app.get("/")
def home():
    return {
        "project": "ChronoGraph",
        "message": "Welcome to ChronoGraph API",
        "status": "Running"
    }


# =====================================
# HEALTH CHECK
# =====================================

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "project": "ChronoGraph"
    }


# =====================================
# API STATUS
# =====================================

@app.get("/api/status")
def api_status():
    return {
        "project": "ChronoGraph",
        "backend": "Connected",
        "integrations": {
            "github": "Configured" if GITHUB_TOKEN else "Public API only",
            "slack": "Not connected",
            "jira": "Not connected"
        },
        "retrieval": "GraphRAG enabled",
        "answer_generation": "Gemini AI with deterministic fallback"
    }


# =====================================
# CHAT REQUEST MODEL
# =====================================

class ChatRequest(BaseModel):
    question: str
    start_date: str | None = None
    end_date: str | None = None
    source: str | None = None
    sort_by: str = "relevance"


# =====================================
# CHAT ENDPOINT - REAL GRAPHRAG
# =====================================

@app.post("/api/chat")
def chat(request: ChatRequest):

    question = request.question.strip()

    if not question:
        return {
            "question": question,
            "answer": "Please enter a question.",
            "sources": [],
            "total_evidence": 0,
            "confidence": "LOW",
            "generation_method": "none"
        }

    try:

        # STEP 1: Retrieve historical events using GraphRAG.
        retrieval_result = retrieve_graph_events(
            question=question,
            start_date=request.start_date,
            end_date=request.end_date,
            source=request.source,
            top_k=5,
            max_hops=2,
            sort_by=request.sort_by
        )

        # STEP 2: Generate an evidence-based answer.
        answer_result = generate_answer(
            question=question,
            retrieval_result=retrieval_result
        )

        # STEP 3: Return answer, sources and retrieval metadata.
        return {
            "question": question,
            "answer": answer_result["answer"],
            "sources": answer_result["sources"],
            "total_evidence": answer_result["total_evidence"],
            "confidence": answer_result["confidence"],
            "generation_method": answer_result["generation_method"],
            "retrieval": {
                "type": retrieval_result.get("retrieval_type"),
                "total_matches": retrieval_result.get("total_matches", 0),
                "returned_results": retrieval_result.get("returned_results", 0),
                "query_entities": retrieval_result.get("query_entities", []),
                "graph_expansion": retrieval_result.get("graph_expansion", {})
            }
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"ChronoGraph retrieval failed: {str(error)}"
        )


# =====================================
# GITHUB REPOSITORY ENDPOINT
# =====================================

@app.get("/api/github/repos")
def get_github_repositories():

    owner = "Maheshbhamare1231"
    repository = "ChronoGraph"

    url = f"https://api.github.com/repos/{owner}/{repository}"

    headers = {
        "Accept": "application/vnd.github+json"
    }

    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=15
        )

        if response.status_code == 404:
            raise HTTPException(
                status_code=404,
                detail="Repository not found or not accessible."
            )

        if response.status_code == 401:
            raise HTTPException(
                status_code=401,
                detail="GitHub authentication failed. Check your token."
            )

        response.raise_for_status()
        repo = response.json()

        return {
            "status": "Connected",
            "repository": {
                "name": repo["name"],
                "full_name": repo["full_name"],
                "description": repo.get("description"),
                "url": repo["html_url"],
                "private": repo["private"],
                "default_branch": repo["default_branch"]
            }
        }

    except requests.exceptions.Timeout:
        raise HTTPException(
            status_code=504,
            detail="GitHub request timed out."
        )

    except requests.exceptions.RequestException as error:
        raise HTTPException(
            status_code=502,
            detail=f"GitHub connection failed: {str(error)}"
        )


# =====================================
# GITHUB COMMIT HISTORY ENDPOINT
# =====================================

@app.get("/api/github/commits")
def get_github_commits():

    owner = "Maheshbhamare1231"
    repository = "ChronoGraph"

    url = (
        f"https://api.github.com/repos/"
        f"{owner}/{repository}/commits"
    )

    headers = {
        "Accept": "application/vnd.github+json"
    }

    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"

    try:
        response = requests.get(
            url,
            headers=headers,
            params={"per_page": 20},
            timeout=15
        )

        if response.status_code == 404:
            raise HTTPException(
                status_code=404,
                detail="Repository or commit history not found."
            )

        if response.status_code == 401:
            raise HTTPException(
                status_code=401,
                detail="GitHub authentication failed. Check your token."
            )

        response.raise_for_status()

        commits = response.json()

        return {
            "status": "success",
            "total_commits_returned": len(commits),
            "commits": [
                {
                    "sha": commit["sha"],
                    "message": commit["commit"]["message"],
                    "author": commit["commit"]["author"]["name"],
                    "date": commit["commit"]["author"]["date"],
                    "url": commit["html_url"]
                }
                for commit in commits
            ]
        }

    except requests.exceptions.Timeout:
        raise HTTPException(
            status_code=504,
            detail="GitHub request timed out."
        )

    except requests.exceptions.RequestException as error:
        raise HTTPException(
            status_code=502,
            detail=f"GitHub API error: {str(error)}"
        )

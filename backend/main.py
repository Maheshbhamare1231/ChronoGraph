
import os
import re
import requests

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# =====================================
# LOAD ENVIRONMENT VARIABLES
# =====================================

load_dotenv()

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
        }
    }

# =====================================
# CHAT REQUEST MODEL
# =====================================

class ChatRequest(BaseModel):
    question: str

# =====================================
# CHAT ENDPOINT - GITHUB SEARCH
# =====================================

@app.post("/api/chat")
def chat(request: ChatRequest):

    question = request.question.strip()

    if not question:
        return {
            "answer": "Please enter a question.",
            "sources": []
        }

    # Fetch actual GitHub commit history
    github_data = get_github_commits()

    commits = github_data.get("commits", [])

    if not commits:
        return {
            "answer": "No GitHub commits were found.",
            "sources": []
        }

    # Words to ignore during searching
    stop_words = {
        "what", "when", "where", "who", "why", "how",
        "the", "is", "was", "were", "did", "does", "do",
        "we", "our", "a", "an", "in", "on", "of",
        "to", "for", "and", "me", "tell", "about",
        "please", "can", "you", "show", "find"
    }

    # Convert question into searchable words
    question_words = {
        word
        for word in re.findall(r"[a-z0-9]+", question.lower())
        if word not in stop_words
    }

    if not question_words:
        return {
            "answer": "Please ask a more specific question about the project.",
            "sources": []
        }

    # =====================================
    # SEARCH GITHUB COMMITS
    # =====================================

    matching_commits = []

    for commit in commits:

        message = commit.get("message", "")
        author = commit.get("author", "")
        date = commit.get("date", "")

        searchable_text = (
            message + " " + author + " " + date
        ).lower()

        commit_words = set(
            re.findall(r"[a-z0-9]+", searchable_text)
        )

        # Calculate matching word score
        score = len(question_words.intersection(commit_words))

        if score > 0:
            matching_commits.append({
                "score": score,
                "commit": commit
            })

    # =====================================
    # SORT RESULTS BY RELEVANCE
    # =====================================

    matching_commits.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    if not matching_commits:
        return {
            "answer": (
                "I couldn't find any GitHub commits "
                "matching your question. Try asking "
                "about a development day, feature, or change."
            ),
            "sources": []
        }

    # Select top 5 matching commits
    selected_commits = [
        item["commit"]
        for item in matching_commits[:5]
    ]

    # =====================================
    # GENERATE CHATBOT ANSWER
    # =====================================

    answer = (
        f"I found {len(matching_commits)} matching "
        f"GitHub commit(s) in the project history.\n\n"
        "Here are the most relevant changes:\n"
    )

    for index, commit in enumerate(selected_commits, start=1):

        answer += (
            f"\n{index}. {commit['message']}"
            f"\n   Author: {commit['author']}"
            f"\n   Date: {commit['date']}\n"
        )

    # =====================================
    # PREPARE GITHUB SOURCES
    # =====================================

    sources = [
        {
            "platform": "GitHub",
            "title": commit["message"],
            "date": commit["date"],
            "url": commit["url"]
        }
        for commit in selected_commits
    ]

    return {
        "answer": answer,
        "sources": sources
    }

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
                    "author": (
                        commit["commit"]["author"]["name"]
                    ),
                    "date": (
                        commit["commit"]["author"]["date"]
                    ),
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

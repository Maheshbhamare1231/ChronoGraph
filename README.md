
# ChronoGraph
### Temporal GraphRAG for Enterprise Forensics

ChronoGraph is an intelligent enterprise knowledge retrieval system that connects historical organizational data from Slack, GitHub, and Jira to answer complex questions using Graph Retrieval-Augmented Generation (GraphRAG).

It helps reconstruct historical events, discover relationships between people and projects, and generate answers supported by historical evidence.

## Project Objective

To build an intelligent system that transforms disconnected organizational records into a connected knowledge graph, enabling evidence-based historical analysis and enterprise forensics.

## Key Features

- **Multi-Source Data Integration:** Combines historical Slack, GitHub, and Jira records.
- **Unified Event Processing:** Converts raw records into a unified chronological event dataset.
- **Knowledge Graph Construction:** Represents people, projects, repositories, technologies, and tickets as connected entities.
- **Graph-Based Retrieval:** Uses keyword matching and graph expansion to discover relevant historical events.
- **Temporal Filtering:** Supports start-date and end-date filtering.
- **Source Filtering:** Retrieves evidence from selected platforms.
- **Chronological Sorting:** Displays retrieved evidence in chronological order.
- **AI Answer Generation:** Uses Google Gemini to generate natural-language answers.
- **Fallback Mechanism:** Provides deterministic answer generation when Gemini is unavailable.
- **Evidence References:** Includes historical event identifiers in generated answers.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, JavaScript |
| Backend | Python, FastAPI |
| Knowledge Graph | NetworkX |
| AI Model | Google Gemini |
| Data Processing | Python, JSON |
| API Testing | FastAPI Swagger UI |
| Version Control | Git, GitHub |

## System Architecture

1. Historical data is collected from Slack, GitHub, and Jira datasets.
2. Raw records are transformed into unified events.
3. Entities and relationships are extracted.
4. A NetworkX knowledge graph is constructed.
5. User questions are processed through the FastAPI backend.
6. Keyword retrieval and graph expansion identify relevant evidence.
7. Google Gemini generates an answer using retrieved evidence.
8. The React frontend displays the answer and supporting sources.

## Project Structure

```text
ChronoGraph/
│
├── backend/
│   ├── generation/
│   │   └── answer_generator.py
│   ├── retrieval/
│   │   ├── graph_retriever.py
│   │   └── retriever.py
│   └── main.py
│
├── data/
│   ├── raw/
│   └── processed/
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── vite.config.js
│
├── .gitignore
└── README.md
```

## Installation and Execution

### 1. Clone the repository

```bash
git clone https://github.com/Maheshbhamare1231/ChronoGraph.git
cd ChronoGraph
```

### 2. Start the backend

Create and activate a Python virtual environment, install the backend dependencies, and configure the required Gemini API credentials in your local environment.

Run:

```bash
uvicorn backend.main:app --reload
```

Backend URL:

```text
http://127.0.0.1:8000
```

### 3. Access API documentation

Open:

```text
http://127.0.0.1:8000/docs
```

### 4. Start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend URL:

```text
http://localhost:5173
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API information |
| GET | `/health` | Health check |
| GET | `/api/status` | System status |
| POST | `/api/chat` | Ask historical questions |
| GET | `/api/github/repos` | Retrieve GitHub repositories |
| GET | `/api/github/commits` | Retrieve GitHub commits |

## Example Query

**Question:**

"What happened during the NexaCloud migration?"

**Expected capabilities:**

- Identify migration planning activities.
- Retrieve relevant Slack and Jira records.
- Identify people and their assigned responsibilities.
- Present an evidence-supported historical summary.

## Testing

Run the backend test suite:

```bash
python -m unittest discover -s backend -t . -p "test_*.py" -v
```

The current backend test suite contains 21 tests covering retrieval, graph expansion, date and source filtering, chronological sorting, answer generation, and Gemini fallback behavior.

## Current Project Scope

ChronoGraph currently uses historical sample datasets for Slack, GitHub, and Jira.

The project demonstrates temporal event retrieval, graph-based relationship discovery, and AI-powered evidence-supported question answering.

It is a prototype and does not currently represent a live integration with enterprise Slack, Jira, or GitHub environments.

## Future Enhancements

- Live Slack and Jira integrations.
- Interactive knowledge graph visualization.
- Timeline-based historical exploration.
- Direct access to original evidence records.
- Improved temporal relationship reasoning.
- Advanced evidence verification.

## Author

**Mahesh Bhamare**

AI & Data Science Student | Aspiring AI Developer

GitHub: https://github.com/Maheshbhamare1231

---

*ChronoGraph — Connecting organizational history through intelligent graph reasoning.*

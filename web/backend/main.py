
import json
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "processed"

CANDIDATES_FILE = DATA_DIR / "task2_rule_based_candidates_v11.json"
REPORT_FILE = DATA_DIR / "task2_rule_based_report_v11.json"
NORMALIZATION_FILE = DATA_DIR / "task2_normalization_audit.json"

app = FastAPI(
    title="Drug Safety Knowledge Graph API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def load_json(path: Path):
    if not path.exists():
        raise FileNotFoundError(f"Data file not found: {path}")
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


@app.get("/")
def root():
    return {
        "message": "Drug Safety Knowledge Graph API",
        "status": "running"
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "task": "Task 2",
        "version": "V11"
    }


@app.get("/api/summary")
def summary():
    report = load_json(REPORT_FILE)
    normalization = load_json(NORMALIZATION_FILE)

    return {
        "extraction": report,
        "normalization": normalization.get("metadata", {}),
    }


@app.get("/api/candidates")
def candidates(
    relation: Optional[str] = Query(default=None),
    review_status: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
):
    data = load_json(CANDIDATES_FILE)

    if isinstance(data, dict):
        records = data.get("candidates", data.get("results", []))
    else:
        records = data

    filtered = records

    if relation:
        filtered = [
            item for item in filtered
            if item.get("relation", "").upper() == relation.upper()
        ]

    if review_status:
        filtered = [
            item for item in filtered
            if item.get("review_status", "").upper() == review_status.upper()
        ]

    if search:
        term = search.casefold()
        filtered = [
            item for item in filtered
            if term in str(item.get("subject", "")).casefold()
            or term in str(item.get("object", "")).casefold()
            or term in str(item.get("evidence", "")).casefold()
        ]

    total = len(filtered)

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "results": filtered[offset:offset + limit]
    }


@app.get("/api/normalization")
def normalization():
    return load_json(NORMALIZATION_FILE)


@app.get("/api/candidates/{candidate_id}")
def candidate_detail(candidate_id: str):
    data = load_json(CANDIDATES_FILE)

    records = (
        data.get("candidates", data.get("results", []))
        if isinstance(data, dict)
        else data
    )

    for item in records:
        if str(item.get("candidate_id")) == candidate_id:
            return item

    return {"error": "Candidate not found"}

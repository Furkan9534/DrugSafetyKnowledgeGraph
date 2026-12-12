
import json
from pathlib import Path
from typing import Optional
from fastapi.middleware.cors import CORSMiddleware

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from web.backend import query_engine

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
    allow_origin_regex=r"^http://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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



# ---------------------------------------------------------
# KNOWLEDGE GRAPH QUERY ENDPOINTS
# ---------------------------------------------------------

@app.get("/api/query/summary")
def graph_query_summary():
    return query_engine.query_summary()


@app.get("/api/query/drugs")
def search_graph_drugs(search: str = ""):
    return {
        "results": query_engine.find_drugs(search)
    }


@app.get("/api/query/drug/{drug_name}")
def query_drug_relationships(
        drug_name: str,
        relation: Optional[str] = Query(default=None)
):
    allowed_relations = ["TREATS", "CAUSES", "INTERACTS_WITH"]

    if relation and relation.upper() not in allowed_relations:
        return {"error": "Unsupported relation"}

    return query_engine.drug_relationships(
        drug_name,
        relation=relation
    )

@app.get("/api/query/disease/{disease_name}")
def query_disease_treatments(disease_name: str):
    return query_engine.drugs_for_disease(disease_name)


@app.get("/api/query/manufacturer/{manufacturer_name}")
def query_manufacturer_drugs(manufacturer_name: str):
    return query_engine.drugs_by_manufacturer(manufacturer_name)


@app.get("/api/query/interactions")
def query_drug_interactions(
    drug_a: str,
    drug_b: str
):
    return query_engine.interactions_between(drug_a, drug_b)


@app.get("/api/query/top")
def query_top_drugs(
    relation: str = "CAUSES",
    limit: int = Query(10, ge=1, le=100)
):
    if relation not in ["CAUSES", "INTERACTS_WITH", "TREATS"]:
        return {"error": "Unsupported relation"}

    return query_engine.top_drugs(relation, limit)


@app.get("/api/query/shared-diseases")
def query_shared_diseases(
    drug_a: str,
    drug_b: str
):
    return query_engine.shared_diseases(drug_a, drug_b)


@app.get("/api/query/review")
def query_review_queue(
    review_status: str = "PENDING",
    relation: Optional[str] = None,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0)
):
    if review_status not in ["PENDING", "MANUAL_REVIEW"]:
        return {"error": "Unsupported review status"}

    return query_engine.review_queue(
        review_status=review_status,
        relation=relation,
        limit=limit,
        offset=offset
    )


@app.get("/api/query/evidence/{candidate_id}")
def query_candidate_evidence(candidate_id: str):
    return query_engine.evidence_lookup(candidate_id)


@app.get("/api/query/research/q5")
def research_question_5(
    drug_a: str,
    drug_b: str
):
    return query_engine.common_side_effects_for_interacting_drugs(
        drug_a,
        drug_b
    )

# ---------------------------------------------------------
# RESEARCH QUESTIONS Q1-Q4
# ---------------------------------------------------------

@app.get("/api/query/research/q1")
def research_question_1():
    result = query_engine.drug_relationships(
        "Ibuprofen",
        relation="TREATS"
    )

    result["research_question"] = "Q1"
    result["total_treatment_relationships"] = result.get(
        "total_relationships", 0
    )

    return result


@app.get("/api/query/research/q2")
def research_question_2():
    result = query_engine.drugs_for_disease("rheumatoid arthritis")
    result["research_question"] = "Q2"
    return result


@app.get("/api/query/research/q3")
def research_question_3(
    disease_name: str = "rheumatoid arthritis"
):
    return query_engine.adverse_effects_for_disease(disease_name)


@app.get("/api/query/research/q4")
def research_question_4(
    drug_a: str,
    drug_b: str
):
    return query_engine.interactions_between(drug_a, drug_b)



import json
from pathlib import Path
from collections import Counter, defaultdict

import networkx as nx


# ---------------------------------------------------------
# PATHS AND DATA LOADING
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "processed"
GRAPH_FILE = PROJECT_ROOT / "output" / "drug_safety_knowledge_graph.graphml"

CANDIDATES_FILE = DATA_DIR / "task2_rule_based_candidates_v11.json"
PASSAGES_FILE = DATA_DIR / "task2_passages.json"


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


G = nx.read_graphml(GRAPH_FILE)
CANDIDATES = load_json(CANDIDATES_FILE)
PASSAGES = load_json(PASSAGES_FILE)

# Source ID -> Task 1 Drug nodes
SOURCE_TO_DRUGS = defaultdict(list)

for node_id, attrs in G.nodes(data=True):
    if attrs.get("node_type") != "Drug":
        continue

    source_ids = set()

    single_id = attrs.get("source_label_id")
    if single_id:
        source_ids.add(single_id)

    multiple_ids = attrs.get("source_label_ids", "")
    if multiple_ids:
        source_ids.update(
            item.strip()
            for item in multiple_ids.split("|")
            if item.strip()
        )

    for source_id in source_ids:
        SOURCE_TO_DRUGS[source_id].append(node_id)

# Passage ID -> passage
PASSAGE_INDEX = {
    passage.get("passage_id"): passage
    for passage in PASSAGES
    if passage.get("passage_id")
}


# ---------------------------------------------------------
# COMMON HELPERS
# ---------------------------------------------------------

def normalize(value):
    return str(value or "").strip().casefold()


def node_data(node_id):
    attrs = dict(G.nodes[node_id])
    attrs["node_id"] = node_id
    return attrs


def find_drugs(search=""):
    search = normalize(search)
    results = []

    for node_id, attrs in G.nodes(data=True):
        if attrs.get("node_type") != "Drug":
            continue

        name = attrs.get("name", "")
        brand = attrs.get("brand_name", "")

        if not search or search in normalize(name) or search in normalize(brand):
            results.append(node_data(node_id))

    return results


def find_drug_nodes(name):
    search = normalize(name)

    return [
        node_id
        for node_id, attrs in G.nodes(data=True)
        if attrs.get("node_type") == "Drug"
        and (
            search in normalize(attrs.get("name"))
            or search in normalize(attrs.get("brand_name"))
        )
    ]


def get_candidate_passage(candidate):
    passage_id = candidate.get("passage_id")
    return PASSAGE_INDEX.get(passage_id)


def candidate_result(candidate):
    result = dict(candidate)

    passage = get_candidate_passage(candidate)
    result["passage_found"] = passage is not None

    if passage:
        result["passage_text"] = passage.get("passage_text")
        result["original_source_text"] = passage.get("original_source_text")
        result["manufacturers"] = passage.get("manufacturers", [])
        result["generic_names"] = passage.get("generic_names", [])

    source_id = candidate.get("source_label_id")
    matches = SOURCE_TO_DRUGS.get(source_id, [])

    result["graph_match_status"] = (
        "UNIQUE_MATCH" if len(matches) == 1
        else "MULTIPLE_MATCHES" if len(matches) > 1
        else "NO_MATCH"
    )
    result["graph_drug_nodes"] = matches

    return result



def relationship_entity_key(value):
    """Create a stable key for string or graph-node entities."""
    if isinstance(value, dict):
        return normalize(
            value.get("name")
            or value.get("generic_name")
            or value.get("node_id")
        )

    return normalize(value)


def aggregate_relationships(records, subject_field, object_field):
    """
    Group duplicate subject-relation-object records while preserving
    every original evidence record and its review status.
    """
    groups = {}

    for record in records:
        subject = record.get(subject_field)
        obj = record.get(object_field)

        key = (
            relationship_entity_key(subject),
            normalize(record.get("relation")),
            relationship_entity_key(obj)
        )

        if key not in groups:
            groups[key] = {
                "subject": subject,
                "relation": record.get("relation"),
                "object": obj,
                "evidence_records": [],
                "candidate_ids": [],
                "source_label_ids": [],
                "review_status_counts": {},
                "source_types": []
            }

        group = groups[key]
        group["evidence_records"].append(record)

        candidate_id = record.get("candidate_id")
        if candidate_id and candidate_id not in group["candidate_ids"]:
            group["candidate_ids"].append(candidate_id)

        source_label_id = record.get("source_label_id")
        if source_label_id and source_label_id not in group["source_label_ids"]:
            group["source_label_ids"].append(source_label_id)

        status = (
            record.get("review_status")
            or record.get("status")
            or "UNKNOWN"
        )
        counts = group["review_status_counts"]
        counts[status] = counts.get(status, 0) + 1

        source_type = record.get("source_type", "TASK2_CANDIDATE")
        if source_type not in group["source_types"]:
            group["source_types"].append(source_type)

    results = []

    for group in groups.values():
        group["evidence_count"] = len(group["evidence_records"])
        group["candidate_count"] = len(group["candidate_ids"])
        results.append(group)

    return results


# ---------------------------------------------------------
# 1. DRUG RELATIONSHIPS
# -----------

def drug_relationships(
        drug_name,
        include_candidates=True,
        relation=None
):
    drug_nodes = find_drug_nodes(drug_name)

    if not drug_nodes:
        return {
            "query": drug_name,
            "found": False,
            "total_relationships": 0,
            "unique_relationships": 0,
            "relationships": []
        }

    selected_relation = normalize(relation) if relation else None
    relationships = []

    # Task 1 graph relationships
    for node_id in drug_nodes:
        for _, target, edge_data in G.out_edges(node_id, data=True):
            current_relation = edge_data.get("relation")

            if (
                    selected_relation
                    and normalize(current_relation) != selected_relation
            ):
                continue

            relationships.append({
                "source": node_data(node_id),
                "target": node_data(target),
                "relation": current_relation,
                "source_type": "TASK1_GRAPH",
                "status": edge_data.get("status"),
                "source_label_id": edge_data.get("source_label_id"),
                "source_field": edge_data.get("source_field"),
                "evidence": edge_data.get("evidence")
            })

    # Task 2 extracted candidates
    if include_candidates:
        for candidate in CANDIDATES:
            current_relation = candidate.get("relation")

            if (
                    selected_relation
                    and normalize(current_relation) != selected_relation
            ):
                continue

            matches = SOURCE_TO_DRUGS.get(
                candidate.get("source_label_id"), []
            )

            if not set(matches).intersection(drug_nodes):
                continue

            relationships.append({
                "source": candidate.get("subject"),
                "target": candidate.get("object"),
                "relation": current_relation,
                "source_type": "TASK2_CANDIDATE",
                "status": candidate.get("review_status"),
                "normalization_status": candidate.get(
                    "normalization_status"
                ),
                "interaction_scope": candidate.get(
                    "interaction_scope"
                ),
                "source_label_id": candidate.get("source_label_id"),
                "source_field": candidate.get("source_field"),
                "evidence": candidate.get("evidence"),
                "candidate_id": candidate.get("candidate_id"),
                "passage_id": candidate.get("passage_id")
            })

    total_evidence_records = len(relationships)

    grouped = aggregate_relationships(
        relationships,
        subject_field="source",
        object_field="target"
    )

    return {
        "query": drug_name,
        "found": True,
        "filter_relation": relation,
        "matched_drugs": [node_data(n) for n in drug_nodes],
        "total_relationships": total_evidence_records,
        "unique_relationships": len(grouped),
        "relationships": grouped
    }


# ---------------------------------------------------------
# 2. DISEASE / TREATMENT QUERY
# ---------------------------------------------------------

def drugs_for_disease(disease_name, include_candidates=True):
    search = normalize(disease_name)
    results = []

    # Task 1 graph
    for source, target, attrs in G.edges(data=True):
        if attrs.get("relation") != "TREATS":
            continue

        target_attrs = G.nodes[target]

        if search not in normalize(target_attrs.get("name")):
            continue

        results.append({
            "drug": node_data(source),
            "disease": node_data(target),
            "relation": "TREATS",
            "source_type": "TASK1_GRAPH",
            "status": attrs.get("status"),
            "evidence": attrs.get("evidence"),
            "source_label_id": attrs.get("source_label_id")
        })

    # Task 2 candidates
    if include_candidates:
        for candidate in CANDIDATES:
            if candidate.get("relation") != "TREATS":
                continue

            if search not in normalize(candidate.get("object")):
                continue

            results.append({
                "drug": candidate.get("subject"),
                "disease": candidate.get("object"),
                "relation": "TREATS",
                "source_type": "TASK2_CANDIDATE",
                "status": candidate.get("review_status"),
                "normalization_status": candidate.get(
                    "normalization_status"
                ),
                "evidence": candidate.get("evidence"),
                "candidate_id": candidate.get("candidate_id"),
                "source_label_id": candidate.get("source_label_id"),
                "passage_id": candidate.get("passage_id")
            })

    total_evidence_records = len(results)

    grouped = aggregate_relationships(
        results,
        subject_field="drug",
        object_field="disease"
    )

    return {
        "disease": disease_name,
        "total_results": total_evidence_records,
        "unique_relationships": len(grouped),
        "results": grouped
    }


# ---------------------------------------------------------
# 3. MANUFACTURER QUERY
# ---------------------------------------------------------

def drugs_by_manufacturer(manufacturer_name):
    search = normalize(manufacturer_name)
    results = []

    for source, target, attrs in G.edges(data=True):
        if attrs.get("relation") != "MANUFACTURED_BY":
            continue

        manufacturer = G.nodes[target]
        manufacturer_value = manufacturer.get("name", "")

        if search not in normalize(manufacturer_value):
            continue

        results.append({
            "drug": node_data(source),
            "manufacturer": node_data(target),
            "relation": "MANUFACTURED_BY",
            "status": attrs.get("status")
        })

    return {
        "manufacturer": manufacturer_name,
        "total_results": len(results),
        "results": results
    }


# ---------------------------------------------------------
# 4. INTERACTIONS BETWEEN TWO DRUGS
# ---------------------------------------------------------


def interactions_between(drug_a, drug_b):
    a = normalize(drug_a)
    b = normalize(drug_b)
    results = []

    for candidate in CANDIDATES:
        if candidate.get("relation") != "INTERACTS_WITH":
            continue

        subject = normalize(candidate.get("subject"))
        obj = normalize(candidate.get("object"))

        direct_match = a in subject and b in obj
        reverse_match = b in subject and a in obj

        if direct_match or reverse_match:
            results.append(candidate_result(candidate))

    total_evidence_records = len(results)

    grouped = aggregate_relationships(
        results,
        subject_field="subject",
        object_field="object"
    )

    return {
        "drug_a": drug_a,
        "drug_b": drug_b,
        "total_results": total_evidence_records,
        "unique_relationships": len(grouped),
        "results": grouped
    }


# ---------------------------------------------------------
# 5. TOP DRUGS BY CANDIDATE RELATIONSHIPS
# ---------------------------------------------------------

def top_drugs(relation="CAUSES", limit=10):
    counts = Counter()

    for candidate in CANDIDATES:
        if candidate.get("relation") != relation:
            continue

        subject = candidate.get("subject")
        if subject:
            counts[subject] += 1

    results = [
        {"drug": drug, "candidate_count": count}
        for drug, count in counts.most_common(limit)
    ]

    return {
        "relation": relation,
        "total_drugs": len(counts),
        "results": results
    }


# ---------------------------------------------------------
# 6. SHARED DISEASES BETWEEN TWO DRUGS
# ---------------------------------------------------------

def shared_diseases(drug_a, drug_b):
    nodes_a = find_drug_nodes(drug_a)
    nodes_b = find_drug_nodes(drug_b)

    diseases_a = set()
    diseases_b = set()

    for node in nodes_a:
        for _, target, attrs in G.out_edges(node, data=True):
            if attrs.get("relation") == "TREATS":
                diseases_a.add(target)

    for node in nodes_b:
        for _, target, attrs in G.out_edges(node, data=True):
            if attrs.get("relation") == "TREATS":
                diseases_b.add(target)

    common = diseases_a.intersection(diseases_b)

    return {
        "drug_a": drug_a,
        "drug_b": drug_b,
        "shared_diseases": [
            node_data(node_id) for node_id in common
        ],
        "total_shared_diseases": len(common)
    }


# ---------------------------------------------------------
# 7. REVIEW QUEUE
# ---------------------------------------------------------

def review_queue(
    review_status="PENDING",
    relation=None,
    limit=100,
    offset=0
):
    results = []

    for candidate in CANDIDATES:
        if candidate.get("review_status") != review_status:
            continue

        if relation and candidate.get("relation") != relation:
            continue

        results.append(candidate_result(candidate))

    total = len(results)
    selected = results[offset:offset + limit]

    return {
        "review_status": review_status,
        "relation": relation,
        "total_results": total,
        "offset": offset,
        "limit": limit,
        "results": selected
    }


# ---------------------------------------------------------
# 8. EVIDENCE LOOKUP
# ---------------------------------------------------------

def evidence_lookup(candidate_id):
    matches = [
        candidate
        for candidate in CANDIDATES
        if candidate.get("candidate_id") == candidate_id
    ]

    if not matches:
        return {
            "found": False,
            "candidate_id": candidate_id
        }

    return {
        "found": True,
        "results": [
            candidate_result(candidate)
            for candidate in matches
        ]
    }


# ---------------------------------------------------------
# 9. SUMMARY
# ---------------------------------------------------------

def query_summary():
    relation_counts = Counter(
        candidate.get("relation")
        for candidate in CANDIDATES
    )

    review_counts = Counter(
        candidate.get("review_status")
        for candidate in CANDIDATES
    )

    return {
        "graph_nodes": G.number_of_nodes(),
        "graph_edges": G.number_of_edges(),
        "task2_candidates": len(CANDIDATES),
        "passages": len(PASSAGES),
        "relation_counts": dict(relation_counts),
        "review_counts": dict(review_counts)
    }



# ---------------------------------------------------------
# 10. Q3 - ADVERSE EFFECTS OF DRUGS FOR A DISEASE
# ---------------------------------------------------------

def canonical_ingredients(candidate):
    values = candidate.get("subject_canonical_ingredients") or []
    return {normalize(value) for value in values if normalize(value)}


def adverse_effects_for_disease(disease_name):
    search = normalize(disease_name)

    treatment_candidates = [
        candidate for candidate in CANDIDATES
        if candidate.get("relation") == "TREATS"
           and search in normalize(candidate.get("object"))
    ]

    drug_ingredients = set()
    treatment_sources = []

    for candidate in treatment_candidates:
        ingredients = canonical_ingredients(candidate)

        if ingredients:
            drug_ingredients.update(ingredients)

        treatment_sources.append({
            "drug": candidate.get("subject"),
            "disease": candidate.get("object"),
            "relation": "TREATS",
            "candidate_id": candidate.get("candidate_id"),
            "review_status": candidate.get("review_status"),
            "evidence": candidate.get("evidence"),
            "source_label_id": candidate.get("source_label_id")
        })

    # Also include drugs from Task 1 graph.
    for source, target, attrs in G.edges(data=True):
        if attrs.get("relation") != "TREATS":
            continue

        if search not in normalize(G.nodes[target].get("name")):
            continue

        drug_name = G.nodes[source].get("name")
        if drug_name:
            drug_ingredients.add(normalize(drug_name))

    effects = []

    for candidate in CANDIDATES:
        if candidate.get("relation") != "CAUSES":
            continue

        ingredients = canonical_ingredients(candidate)

        if not ingredients.intersection(drug_ingredients):
            continue

        effects.append(candidate_result(candidate))

    total_evidence_records = len(effects)

    grouped_effects = aggregate_relationships(
        effects,
        subject_field="subject",
        object_field="object"
    )

    grouped_treatments = aggregate_relationships(
        treatment_sources,
        subject_field="drug",
        object_field="disease"
    )

    return {
        "research_question": "Q3",
        "disease": disease_name,
        "treatment_relationships": grouped_treatments,
        "total_treatment_relationships": len(treatment_sources),
        "unique_treatment_relationships": len(grouped_treatments),
        "total_adverse_effect_candidates": total_evidence_records,
        "unique_adverse_effect_relationships": len(grouped_effects),
        "adverse_effect_candidates": grouped_effects,
        "interpretation": (
            "These are extracted adverse-effect candidates from FDA labeling. "
            "They do not independently establish causality."
        )
    }

    # ---------------------------------------------------------
    # 11. Q5 - COMMON ADVERSE EFFECTS OF TWO INTERACTING DRUGS
    # ---------------------------------------------------------


def common_side_effects_for_interacting_drugs(drug_a, drug_b):
    a = normalize(drug_a)
    b = normalize(drug_b)

    # Collect adverse-effect evidence by canonical ingredient.
    effects = defaultdict(lambda: defaultdict(dict))

    for candidate in CANDIDATES:
        if candidate.get("relation") != "CAUSES":
            continue

        for ingredient in canonical_ingredients(candidate):
            effect = normalize(candidate.get("object"))

            if not effect:
                continue

            effects[ingredient][effect][candidate.get("candidate_id")] = (
                candidate_result(candidate)
            )

    # Find interaction evidence between the two drugs.
    interactions = []

    for candidate in CANDIDATES:
        if candidate.get("relation") != "INTERACTS_WITH":
            continue

        subjects = canonical_ingredients(candidate)
        targets = {
            normalize(x)
            for x in (candidate.get("target_canonical_ingredients") or [])
        }

        direct = a in subjects and b in targets
        reverse = b in subjects and a in targets

        if direct or reverse:
            interactions.append(candidate_result(candidate))

    grouped_interactions = aggregate_relationships(
        interactions,
        subject_field="subject",
        object_field="object"
    )

    # Find common adverse-effect names.
    common_names = (
            set(effects.get(a, {}))
            & set(effects.get(b, {}))
    )

    common_effects = []

    for effect in sorted(common_names):
        drug_a_records = list(effects[a][effect].values())
        drug_b_records = list(effects[b][effect].values())

        common_effects.append({
            "side_effect": effect,
            "drug_a_evidence": drug_a_records,
            "drug_b_evidence": drug_b_records,
            "drug_a_evidence_count": len(drug_a_records),
            "drug_b_evidence_count": len(drug_b_records)
        })

    return {
        "research_question": "Q5",
        "drug_a": drug_a,
        "drug_b": drug_b,
        "interaction_found": bool(grouped_interactions),
        "total_interaction_evidence": len(interactions),
        "unique_interaction_relationships": len(grouped_interactions),
        "interaction_evidence": grouped_interactions,
        "total_common_side_effects": len(common_effects),
        "common_side_effects": common_effects,
        "interpretation": (
            "Common reported adverse-effect candidates for two drugs "
            "with an extracted interaction relationship. These findings "
            "do not establish clinical causality or a confirmed interaction."
        )
    }



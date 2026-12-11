import json
from pathlib import Path
from collections import Counter
from collections import Counter, defaultdict
import networkx as nx
import re

PROJECT_DIR = Path(__file__).resolve().parents[1]

GRAPH_FILE = (
    PROJECT_DIR
    / "output"
    / "drug_safety_knowledge_graph.graphml"
)

CANDIDATES_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_rule_based_candidates_v10.json"
)

PASSAGES_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_passages.json"
)

REPORT_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_integration_report.json"
)


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)



def inspect_graph(graph):
    print("\n" + "=" * 65)
    print("TASK 1 GRAPH STRUCTURE")
    print("=" * 65)

    print("Graph type:", type(graph).__name__)
    print("Nodes:", graph.number_of_nodes())
    print("Edges:", graph.number_of_edges())

    node_types = Counter(
        attrs.get("type", attrs.get("node_type", "UNKNOWN"))
        for _, attrs in graph.nodes(data=True)
    )

    print("\nNode types:")
    for node_type, count in node_types.items():
        print(f"  {node_type}: {count}")

    print("\nSample nodes:")
    for node_id, attrs in list(graph.nodes(data=True))[:3]:
        print("ID:", node_id)
        print("Attributes:", attrs)

    print("\nSample edges:")
    for source, target, attrs in list(graph.edges(data=True))[:3]:
        print("Source:", source)
        print("Target:", target)
        print("Attributes:", attrs)


def inspect_json(name, data):
    print("\n" + "=" * 65)
    print(name)
    print("=" * 65)

    print("Top-level type:", type(data).__name__)

    if isinstance(data, dict):
        print("Top-level keys:", list(data.keys()))

        for key, value in data.items():
            print(f"\nSection: {key}")
            print("Type:", type(value).__name__)

            if isinstance(value, list):
                print("Number of items:", len(value))

                if value:
                    print("First item:", value[0])

            elif isinstance(value, dict):
                print("Nested keys:", list(value.keys()))

    elif isinstance(data, list):
        print("Number of items:", len(data))

        if data:
            print("First item:", data[0])




def audit_candidate_matching(graph, candidates, passages):

    source_id_mismatches = []
    print("\n" + "=" * 65)
    print("TASK 2 - MATCHING AUDIT")
    print("=" * 65)

    # Build FDA source ID index for Task 1 Drug nodes
    drug_index = defaultdict(list)

    for node_id, attrs in graph.nodes(data=True):

        if attrs.get("node_type") != "Drug":
            continue

        source_ids = set()

        if attrs.get("source_label_id"):
            source_ids.add(attrs["source_label_id"])

        if attrs.get("source_label_ids"):
            source_ids.update(
                item.strip()
                for item in attrs["source_label_ids"].split("|")
                if item.strip()
            )

        for source_id in source_ids:
            drug_index[source_id].append({
                "node_id": node_id,
                "name": attrs.get("name"),
                "stable_id": attrs.get("stable_id")
            })

    # Build passage index
    passage_index = {
        passage["passage_id"]: passage
        for passage in passages
        if passage.get("passage_id")
    }

    # Audit counters
    graph_match_counts = Counter()
    passage_match_counts = Counter()
    relation_counts = Counter()
    review_status_counts = Counter()
    normalization_counts = Counter()

    unmatched_candidates = []
    multiple_matches = []
    missing_passages = []
    manufacturer_mismatches = []

    for candidate in candidates:

        source_id = candidate.get("source_label_id")
        passage_id = candidate.get("passage_id")

        # Check graph matching
        matches = drug_index.get(source_id, [])

        if len(matches) == 0:
            graph_match_counts["NO_MATCH"] += 1
            unmatched_candidates.append(candidate)

        elif len(matches) == 1:
            graph_match_counts["UNIQUE_MATCH"] += 1

        else:
            graph_match_counts["MULTIPLE_MATCHES"] += 1
            multiple_matches.append({
                "candidate_id": candidate.get("candidate_id"),
                "source_label_id": source_id,
                "matched_nodes": matches
            })

        # Check passage matching
        passage = passage_index.get(passage_id)

        if passage is None:
            passage_match_counts["MISSING"] += 1
            missing_passages.append(candidate)
            passage_match_counts["FOUND"] += 1



            # Check manufacturer consistency
            if len(matches) == 1:
                graph_manufacturers = set()

                for _, target, edge_attrs in graph.out_edges(
                    matches[0]["node_id"], data=True
                ):
                    if edge_attrs.get("relation") == "MANUFACTURED_BY":
                        manufacturer = graph.nodes[target].get("name")

                        if manufacturer:
                            graph_manufacturers.add(
                                normalize_manufacturer_name(manufacturer)
                            )

                passage_manufacturers = {
                    normalize_manufacturer_name(name)
                    for name in passage.get("manufacturers", [])
                    if name.strip()
                }

                if (
                    graph_manufacturers
                    and passage_manufacturers
                    and graph_manufacturers.isdisjoint(
                        passage_manufacturers
                    )
                ):
                    manufacturer_mismatches.append({
                        "candidate_id": candidate.get("candidate_id"),
                        "source_label_id": source_id,
                        "graph_manufacturers": sorted(graph_manufacturers),
                        "passage_manufacturers": sorted(
                            passage_manufacturers
                        )
                    })

        if passage is None:
            passage_match_counts["MISSING"] += 1
            missing_passages.append(candidate)

        else:
            passage_match_counts["FOUND"] += 1

            if passage.get("source_label_id") != source_id:
                source_id_mismatches.append({
                    "candidate_id": candidate.get("candidate_id"),
                    "candidate_source_id": source_id,
                    "passage_source_id": passage.get("source_label_id")
                })


        relation_counts[candidate.get("relation", "UNKNOWN")] += 1

        review_status_counts[
            candidate.get("review_status", "UNKNOWN")
        ] += 1

        normalization_counts[
            candidate.get("normalization_status", "UNKNOWN")
        ] += 1

    print("\nGRAPH MATCH RESULTS")
    for key, value in graph_match_counts.items():
        print(f"{key}: {value}")

    print("\nPASSAGE MATCH RESULTS")
    for key, value in passage_match_counts.items():
        print(f"{key}: {value}")

    print("\nRELATION DISTRIBUTION")
    for key, value in relation_counts.most_common():
        print(f"{key}: {value}")

    print("\nREVIEW STATUS DISTRIBUTION")
    for key, value in review_status_counts.most_common():
        print(f"{key}: {value}")

    print("\nNORMALIZATION STATUS DISTRIBUTION")
    for key, value in normalization_counts.most_common():
        print(f"{key}: {value}")

    print("\nADDITIONAL CHECKS")
    print(
        "Passage source ID mismatches:",
        len(source_id_mismatches)
    )

    for item in source_id_mismatches[:5]:
        print(item)
    print("Multiple graph matches:", len(multiple_matches))
    print("Manufacturer mismatches:", len(manufacturer_mismatches))

    print("\nUNMATCHED CANDIDATE SAMPLES")
    for candidate in unmatched_candidates[:5]:
        print({
            "candidate_id": candidate.get("candidate_id"),
            "subject": candidate.get("subject"),
            "source_label_id": candidate.get("source_label_id")
        })

    print("\nMISSING PASSAGE SAMPLES")
    for candidate in missing_passages[:5]:
        print({
            "candidate_id": candidate.get("candidate_id"),
            "passage_id": candidate.get("passage_id")
        })

    print("\nMULTIPLE MATCH SAMPLES")
    for item in multiple_matches[:3]:
        print(item)

    print("\nMANUFACTURER MISMATCH SAMPLES")
    for item in manufacturer_mismatches[:3]:
        print(item)

    print("\n" + "=" * 65)
    print("MATCHING AUDIT COMPLETED")
    print("=" * 65)

def normalize_manufacturer_name(name):
    name = name.casefold().strip()

    # Remove punctuation differences
    name = re.sub(r"[^\w\s]", " ", name)

    # Normalize multiple spaces
    name = re.sub(r"\s+", " ", name)

    return name.strip()


def main():
    print("=" * 65)
    print("TASK 2 - DATA STRUCTURE INSPECTION")
    print("=" * 65)

    graph = nx.read_graphml(GRAPH_FILE)

    candidates = load_json(CANDIDATES_FILE)
    passages = load_json(PASSAGES_FILE)

    inspect_graph(graph)

    inspect_json("TASK 2 V10 CANDIDATES", candidates)

    inspect_json("TASK 2 PASSAGES", passages)

    audit_candidate_matching(graph, candidates, passages)

    for relation in ["TREATS", "CAUSES"]:
        print("\n" + "=" * 70)
        print(f"SEMANTIC INSPECTION: {relation}")
        print("=" * 70)

        samples = [
            c for c in candidates
            if c.get("relation") == relation
        ]

        for item in samples[:10]:
            print("\nCandidate ID:", item.get("candidate_id"))
            print("Subject:", item.get("subject"))
            print("Relation:", item.get("relation"))
            print("Object:", item.get("object"))
            print("Evidence:", item.get("evidence"))
            print("Source field:", item.get("source_field"))
            print("Rule:", item.get("rule_id"))
            print("Review status:", item.get("review_status"))
            print("Normalization:", item.get("normalization_status"))

    passage_by_id = {
        p["passage_id"]: p
        for p in passages
    }

    print("\n" + "=" * 70)
    print("CAUSES - PASSAGE AND EVIDENCE COMPARISON")
    print("=" * 70)

    causes_samples = [
        c for c in candidates
        if c.get("relation") == "CAUSES"
    ][:5]

    for candidate in causes_samples:
        passage = passage_by_id.get(candidate.get("passage_id"))

        print("\nCandidate:", candidate.get("candidate_id"))
        print("Drug:", candidate.get("subject"))
        print("Side effect:", candidate.get("object"))

        print("\nEvidence length:",
              len(candidate.get("evidence", "")))

        print("Passage text length:",
              len(passage.get("passage_text", "")) if passage else "NOT FOUND")

        print("\n--- CANDIDATE EVIDENCE ---")
        print(candidate.get("evidence"))

        print("\n--- PASSAGE TEXT ---")
        print(passage.get("passage_text") if passage else "NOT FOUND")

        print("\n" + "-" * 70)

if __name__ == "__main__":
    main()

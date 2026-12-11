from pathlib import Path
from collections import Counter
import networkx as nx


# --------------------------------------------------
# 1. PATHS
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent

GRAPH_FILE = (
    PROJECT_DIR / "output"
    / "drug_safety_knowledge_graph.graphml"
)

REPORT_FILE = (
    PROJECT_DIR / "output"
    / "graph_validation_report.txt"
)


# --------------------------------------------------
# 2. LOAD GRAPH
# --------------------------------------------------

G = nx.read_graphml(GRAPH_FILE, force_multigraph=True)

errors = []
warnings = []


# --------------------------------------------------
# 3. ALLOWED NODE TYPES AND RELATIONSHIPS
# --------------------------------------------------

allowed_node_types = {
    "Drug",
    "Disease",
    "SideEffect",
    "Manufacturer"
}

allowed_relationships = {
    "MANUFACTURED_BY",
    "TREATS",
    "CAUSES"
}

expected_endpoints = {
    "MANUFACTURED_BY": ("Drug", "Manufacturer"),
    "TREATS": ("Drug", "Disease"),
    "CAUSES": ("Drug", "SideEffect")
}


# --------------------------------------------------
# 4. VALIDATE NODES
# --------------------------------------------------

node_types = Counter()
all_source_ids = set()

for node_id, data in G.nodes(data=True):

    node_type = data.get("node_type")
    stable_id = data.get("stable_id")
    source_label_id = data.get("source_label_id")
    source_label_ids = data.get("source_label_ids", "")

    node_types[node_type] += 1

    # Check node type
    if node_type not in allowed_node_types:
        errors.append(
            f"Invalid node type: {node_id} -> {node_type}"
        )

    # Check stable ID
    if not stable_id:
        errors.append(
            f"Missing stable_id: {node_id}"
        )
    elif stable_id != node_id:
        errors.append(
            f"stable_id does not match node ID: {node_id}"
        )

    # Check source_label_id
    if not source_label_id:
        errors.append(
            f"Missing source_label_id: {node_id}"
        )

    # Check source_label_ids
    if not source_label_ids:
        errors.append(
            f"Missing source_label_ids: {node_id}"
        )

    node_source_ids = {
        item.strip()
        for item in str(source_label_ids).split("|")
        if item.strip()
    }

    if source_label_id and source_label_id not in node_source_ids:
        errors.append(
            f"source_label_id is not included in source_label_ids: {node_id}"
        )

    all_source_ids.update(node_source_ids)


# --------------------------------------------------
# 5. VALIDATE EDGES
# --------------------------------------------------

relationship_counts = Counter()
exact_edge_signatures = Counter()
logical_relationships = Counter()

for source, target, key, data in G.edges(
    keys=True,
    data=True
):

    relation = data.get("relation")
    source_label_id = data.get("source_label_id")

    relationship_counts[relation] += 1

    # Check relationship type
    if relation not in allowed_relationships:
        errors.append(
            f"Invalid relationship: {source} -> {target} ({relation})"
        )
        continue

    # Check source record ID
    if not source_label_id:
        errors.append(
            f"Missing edge source_label_id: {source} -> {target}"
        )
    elif source_label_id not in all_source_ids:
        errors.append(
            f"Unknown edge source_label_id: {source_label_id}"
        )

    # Check endpoint node types
    source_type = G.nodes[source].get("node_type")
    target_type = G.nodes[target].get("node_type")

    expected_source, expected_target = expected_endpoints[relation]

    if source_type != expected_source:
        errors.append(
            f"Wrong source type for {relation}: {source} ({source_type})"
        )

    if target_type != expected_target:
        errors.append(
            f"Wrong target type for {relation}: {target} ({target_type})"
        )

    # Exact duplicate: same endpoints, relation and source record
    exact_signature = (
        source,
        target,
        relation,
        source_label_id
    )

    exact_edge_signatures[exact_signature] += 1

    # Same logical fact across different source records
    logical_signature = (
        source,
        target,
        relation
    )

    logical_relationships[logical_signature] += 1


# --------------------------------------------------
# 6. DUPLICATE ANALYSIS
# --------------------------------------------------

exact_duplicate_count = sum(
    count - 1
    for count in exact_edge_signatures.values()
    if count > 1
)

repeated_fact_groups = sum(
    1
    for count in logical_relationships.values()
    if count > 1
)

repeated_fact_extras = sum(
    count - 1
    for count in logical_relationships.values()
    if count > 1
)


# --------------------------------------------------
# 7. GRAPH STRUCTURE
# --------------------------------------------------

isolated_nodes = list(nx.isolates(G))

weak_components = (
    nx.number_weakly_connected_components(G)
    if G.number_of_nodes() > 0
    else 0
)

if isolated_nodes:
    warnings.append(
        f"Isolated nodes found: {len(isolated_nodes)}"
    )


# --------------------------------------------------
# 8. VALIDATION SUMMARY
# --------------------------------------------------

report = []

report.append("========== KNOWLEDGE GRAPH VALIDATION ==========")

report.append(f"Total nodes: {G.number_of_nodes()}")
report.append(f"Total edges: {G.number_of_edges()}")

report.append("\nNode types:")
for node_type, count in sorted(node_types.items()):
    report.append(f"{node_type}: {count}")

report.append("\nRelationship types:")
for relation, count in sorted(relationship_counts.items()):
    report.append(f"{relation}: {count}")

report.append("\nProvenance checks:")
report.append("Node stable IDs checked.")
report.append("Node source_label_id checked.")
report.append("Node source_label_ids checked.")
report.append("Edge source_label_id checked.")

report.append("\nDuplicate analysis:")
report.append(
    f"Exact duplicate relationships: {exact_duplicate_count}"
)
report.append(
    f"Repeated logical fact groups across records: {repeated_fact_groups}"
)
report.append(
    f"Additional repeated facts across records: {repeated_fact_extras}"
)

report.append("\nGraph structure:")
report.append(f"Isolated nodes: {len(isolated_nodes)}")
report.append(f"Weakly connected components: {weak_components}")

report.append(f"\nErrors: {len(errors)}")
report.append(f"Warnings: {len(warnings)}")


# --------------------------------------------------
# 9. ERRORS AND WARNINGS
# --------------------------------------------------

if errors:
    report.append("\nERROR DETAILS:")
    for error in errors:
        report.append("- " + error)

if warnings:
    report.append("\nWARNING DETAILS:")
    for warning in warnings:
        report.append("- " + warning)


# --------------------------------------------------
# 10. FINAL STATUS
# --------------------------------------------------

if errors:
    report.append("\nVALIDATION FAILED")
else:
    report.append("\nVALIDATION PASSED")


# --------------------------------------------------
# 11. SAVE REPORT
# --------------------------------------------------

report_text = "\n".join(report)

print(report_text)

with open(REPORT_FILE, "w", encoding="utf-8") as file:
    file.write(report_text)

print("\nReport saved to:", REPORT_FILE)
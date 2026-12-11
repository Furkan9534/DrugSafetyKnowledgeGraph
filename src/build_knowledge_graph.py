import json
import re
from pathlib import Path
from collections import Counter

import pandas as pd
import networkx as nx


# --------------------------------------------------
# 1. PATHS
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent

RAW_FILE = PROJECT_DIR / "data" / "processed" / "openfda_nsaid_labels_300.json"
ANNOTATION_FILE = PROJECT_DIR / "data" / "processed" / "manual_annotations.csv"

OUTPUT_DIR = PROJECT_DIR / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. HELPER FUNCTIONS
# --------------------------------------------------

def normalize(value):
    value = str(value).strip().lower()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    return value.strip("_")


def add_source_id(node_data, label_id):
    """Add a source ID without duplicating existing IDs."""
    existing = node_data.get("source_label_ids", "")

    ids = set(existing.split("|")) if existing else set()

    if label_id:
        ids.add(str(label_id))

    node_data["source_label_ids"] = "|".join(sorted(ids))

    if ids and not node_data.get("source_label_id"):
        node_data["source_label_id"] = sorted(ids)[0]


def add_unique_value(node_data, field, value):
    """Append a value to a pipe-separated node property."""
    if not value:
        return

    existing = node_data.get(field, "")
    values = set(existing.split("|")) if existing else set()
    values.add(str(value))

    node_data[field] = "|".join(sorted(values))



# --------------------------------------------------
# 3. LOAD DATA
# --------------------------------------------------

with open(RAW_FILE, "r", encoding="utf-8") as file:
    data = json.load(file)

# Support both the original API response and a direct list
if isinstance(data, dict):
    records = data.get("results", [])
else:
    records = data

annotations = pd.read_csv(ANNOTATION_FILE)

print("Source records loaded:", len(records))
print("Manual annotations loaded:", len(annotations))


# --------------------------------------------------
# 4. INITIALIZE GRAPH
# --------------------------------------------------

G = nx.MultiDiGraph()
# Track source record processing
record_stats = Counter()
record_stats["total_records"] = len(records)

skipped_records = []

# Map original FDA record IDs and manufacturers to Drug nodes.
drug_lookup = {}


# --------------------------------------------------
# 5. CREATE DRUG AND MANUFACTURER NODES
# --------------------------------------------------

for record in records:

    label_id = str(record.get("id", "")).strip()

    if not label_id:
        record_stats["missing_fda_id"] += 1

        skipped_records.append({
            "source_label_id": None,
            "reason": "Missing FDA record ID"
        })

        continue

    openfda = record.get("openfda", {})

    generic_names = openfda.get("generic_name", [])
    manufacturer_names = openfda.get("manufacturer_name", [])
    brand_names = openfda.get("brand_name", [])
    product_types = openfda.get("product_type", [])

    if not generic_names or not manufacturer_names:

        missing_fields = []

        if not generic_names:
            missing_fields.append("openfda.generic_name")

        if not manufacturer_names:
            missing_fields.append("openfda.manufacturer_name")

        record_stats["missing_required_metadata"] += 1

        skipped_records.append({
            "source_label_id": label_id,
            "reason": "Missing required metadata",
            "missing_fields": missing_fields
        })

        continue

    record_stats["accepted_records"] += 1

    generic_name = " + ".join(
        sorted(set(generic_names), key=str.lower)
    )

    for manufacturer in sorted(set(manufacturer_names)):

        if not manufacturer:
            continue

        current_drug_id = (
            f"drug:{normalize(generic_name)}:"
            f"{normalize(manufacturer)}"
        )

        manufacturer_id = (
            f"manufacturer:{normalize(manufacturer)}"
        )

        # Create or update Drug node
        if not G.has_node(current_drug_id):

            G.add_node(
                current_drug_id,
                node_type="Drug",
                stable_id=current_drug_id,
                name=generic_name,
                source_label_id=label_id,
                source_label_ids=label_id,
                brand_name="",
                product_type=""
            )

        drug_data = G.nodes[current_drug_id]

        add_source_id(drug_data, label_id)

        for brand in brand_names:
            add_unique_value(drug_data, "brand_name", brand)

        for product_type in product_types:
            add_unique_value(drug_data, "product_type", product_type)

        # Map FDA record ID to its exact Drug node
        drug_lookup[(label_id, normalize(manufacturer))] = (
            current_drug_id
        )

        # Create or update Manufacturer node
        if not G.has_node(manufacturer_id):

            G.add_node(
                manufacturer_id,
                node_type="Manufacturer",
                stable_id=manufacturer_id,
                name=manufacturer,
                source_label_id=label_id,
                source_label_ids=label_id
            )

        manufacturer_data = G.nodes[manufacturer_id]
        add_source_id(manufacturer_data, label_id)

        # Add structured relationship
        edge_key = f"MANUFACTURED_BY|{label_id}"

        G.add_edge(
            current_drug_id,
            manufacturer_id,
            key=edge_key,
            relation="MANUFACTURED_BY",
            source_label_id=label_id,
            source_field="openfda.manufacturer_name",
            status="structured"
        )


# --------------------------------------------------
# 6. ADD MANUALLY ANNOTATED RELATIONSHIPS
# --------------------------------------------------

unresolved_annotations = []

for _, annotation in annotations.iterrows():

    label_id = str(annotation["source_label_id"]).strip()
    manufacturer = str(annotation["manufacturer"]).strip()

    lookup_key = (label_id, normalize(manufacturer))

    current_drug_id = drug_lookup.get(lookup_key)

    # Do not invent a Drug node if source matching fails
    if current_drug_id is None:

        unresolved_annotations.append({
            "source_label_id": label_id,
            "drug": annotation["drug"],
            "manufacturer": manufacturer,
            "target": annotation["target"],
            "reason": "FDA source record and manufacturer mapping not found"
        })

        continue

    target_name = str(annotation["target"]).strip()
    target_type = str(annotation["target_type"]).strip()
    relation = str(annotation["relation"]).strip()
    source_field = str(annotation["source_field"]).strip()
    evidence = str(annotation["evidence"]).strip()

    target_id = (
        f"{target_type.lower()}:{normalize(target_name)}"
    )

    # Create Disease or SideEffect node
    if not G.has_node(target_id):

        G.add_node(
            target_id,
            node_type=target_type,
            stable_id=target_id,
            name=target_name,
            source_label_id=label_id,
            source_label_ids=label_id
        )

    else:
        add_source_id(G.nodes[target_id], label_id)

    # Add evidence-supported relationship
    edge_key = (
        f"{relation}|{label_id}|{target_id}"
    )

    G.add_edge(
        current_drug_id,
        target_id,
        key=edge_key,
        relation=relation,
        source_label_id=label_id,
        source_field=source_field,
        evidence=evidence,
        status="manually_annotated",
        annotation_method="manual"
    )


# --------------------------------------------------
# 7. SAVE UNRESOLVED ANNOTATIONS
# --------------------------------------------------

unresolved_file = (
    PROJECT_DIR / "data" / "processed"
    / "unresolved_annotations.json"
)

with open(unresolved_file, "w", encoding="utf-8") as file:
    json.dump(
        unresolved_annotations,
        file,
        ensure_ascii=False,
        indent=2
    )


# --------------------------------------------------
# 8. GRAPH STATISTICS
# --------------------------------------------------

node_types = Counter(
    data["node_type"]
    for _, data in G.nodes(data=True)
)

edge_types = Counter(
    data["relation"]
    for _, _, _, data in G.edges(keys=True, data=True)
)

# Save source record processing report
processing_report = {
    "total_records": record_stats["total_records"],
    "accepted_records": record_stats["accepted_records"],
    "missing_fda_id": record_stats["missing_fda_id"],
    "missing_required_metadata": record_stats["missing_required_metadata"],
    "skipped_records": skipped_records
}

PROCESSING_REPORT_FILE = (
    PROJECT_DIR / "data" / "processed" / "record_processing_report.json"
)

with open(PROCESSING_REPORT_FILE, "w", encoding="utf-8") as file:
    json.dump(processing_report, file, indent=4, ensure_ascii=False)

print("\n========== RECORD PROCESSING REPORT ==========")
print(f"Total records: {record_stats['total_records']}")
print(f"Accepted records: {record_stats['accepted_records']}")
print(f"Missing FDA ID: {record_stats['missing_fda_id']}")
print(f"Missing required metadata: {record_stats['missing_required_metadata']}")
print(f"Skipped records: {len(skipped_records)}")
print(f"Report saved to: {PROCESSING_REPORT_FILE}")


print("\n========== KNOWLEDGE GRAPH STATISTICS ==========")

print("Total nodes:", G.number_of_nodes())
print("Total edges:", G.number_of_edges())

print("\nNode types:")
for node_type, count in sorted(node_types.items()):
    print(f"{node_type}: {count}")

print("\nRelationship types:")
for relation, count in sorted(edge_types.items()):
    print(f"{relation}: {count}")

print("\nUnresolved annotations:", len(unresolved_annotations))


# --------------------------------------------------
# 9. EXPORT GRAPH
# --------------------------------------------------

graphml_file = OUTPUT_DIR / "drug_safety_knowledge_graph.graphml"
json_file = OUTPUT_DIR / "drug_safety_knowledge_graph.json"

nx.write_graphml(G, graphml_file)

graph_data = nx.node_link_data(G, edges="edges")

with open(json_file, "w", encoding="utf-8") as file:
    json.dump(
        graph_data,
        file,
        ensure_ascii=False,
        indent=2
    )


# --------------------------------------------------
# 10. COMPLETION
# --------------------------------------------------

print("\n========== EXPORT COMPLETED ==========")
print("GraphML:", graphml_file)
print("JSON:", json_file)
print("Unresolved report:", unresolved_file)

if unresolved_annotations:
    print("\nWARNING: Some annotations could not be linked.")
else:
    print("\nSUCCESS: All annotations were linked to their FDA Drug nodes.")
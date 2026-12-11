import json
import networkx as nx
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent

GRAPH_FILE = PROJECT_DIR / "output" / "drug_safety_knowledge_graph.graphml"
RESULT_FILE = PROJECT_DIR / "output" / "query_results.json"

# Load graph
G = nx.read_graphml(GRAPH_FILE)


def get_outgoing_nodes(node_id, relation):
    """Return connected nodes for a specific relationship."""
    results = []

    for _, target, edge_data in G.out_edges(node_id, data=True):
        if edge_data.get("relation") == relation:
            results.append(target)

    return results


def find_nodes(node_type, search_name):
    """Find nodes by type and name."""
    search_name = search_name.lower()

    return [
        node_id
        for node_id, data in G.nodes(data=True)
        if data.get("node_type") == node_type
        and search_name in data.get("name", "").lower()
    ]


# --------------------------------------------------
# QUERY 1
# What diseases does Ibuprofen treat?
# --------------------------------------------------

def query_1():
    results = []

    drugs = find_nodes("Drug", "ibuprofen")

    for drug in drugs:
        diseases = get_outgoing_nodes(drug, "TREATS")

        for disease in diseases:
            results.append({
                "drug": G.nodes[drug]["name"],
                "treats": G.nodes[disease]["name"]
            })

    return results


# --------------------------------------------------
# QUERY 2
# Which drugs treat Rheumatoid Arthritis?
# --------------------------------------------------

def query_2():
    results = []

    diseases = find_nodes("Disease", "rheumatoid arthritis")

    for disease in diseases:
        for drug in G.predecessors(disease):

            if G.nodes[drug].get("node_type") == "Drug":
                if any(
                    data.get("relation") == "TREATS"
                    for data in G.get_edge_data(drug, disease).values()
                ):
                    results.append({
                        "disease": G.nodes[disease]["name"],
                        "drug": G.nodes[drug]["name"]
                    })

    return results


# --------------------------------------------------
# QUERY 3 - MULTI-HOP
# Which side effects are associated with drugs
# treating Rheumatoid Arthritis?
# --------------------------------------------------

def query_3():
    results = []

    diseases = find_nodes("Disease", "rheumatoid arthritis")

    for disease in diseases:

        # Step 1: Disease <- TREATS - Drug
        for drug in G.predecessors(disease):

            if G.nodes[drug].get("node_type") != "Drug":
                continue

            treats_relation_exists = any(
                data.get("relation") == "TREATS"
                for data in G.get_edge_data(drug, disease).values()
            )

            if not treats_relation_exists:
                continue

            # Step 2: Drug - CAUSES -> SideEffect
            side_effects = get_outgoing_nodes(drug, "CAUSES")

            for side_effect in side_effects:
                results.append({
                    "disease": G.nodes[disease]["name"],
                    "drug": G.nodes[drug]["name"],
                    "side_effect": G.nodes[side_effect]["name"]
                })

    return results


# --------------------------------------------------
# EXECUTE QUERIES
# --------------------------------------------------

query_results = {
    "Q1_ibuprofen_treatments": query_1(),
    "Q2_drugs_for_rheumatoid_arthritis": query_2(),
    "Q3_multi_hop_side_effects": query_3()
}

# Print results
for query_name, results in query_results.items():

    print("\n====================================")
    print(query_name)
    print("====================================")

    if not results:
        print("No results found.")

    for result in results:
        print(result)

# Save results
with open(RESULT_FILE, "w", encoding="utf-8") as file:
    json.dump(query_results, file, ensure_ascii=False, indent=2)

print("\nQuery results saved to:", RESULT_FILE)

import networkx as nx
import matplotlib.pyplot as plt
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent

GRAPH_FILE = PROJECT_DIR / "output" / "drug_safety_knowledge_graph.graphml"
IMAGE_FILE = PROJECT_DIR / "output" / "rheumatoid_arthritis_graph.png"

# Load the knowledge graph
G = nx.read_graphml(GRAPH_FILE)

# Select rheumatoid arthritis and its connected drugs
disease_node = None

for node, data in G.nodes(data=True):
    if (
        data.get("node_type") == "Disease"
        and data.get("name", "").lower() == "rheumatoid arthritis"
    ):
        disease_node = node
        break

if disease_node is None:
    print("ERROR: Rheumatoid arthritis node not found.")
    raise SystemExit

# Find drugs connected through TREATS
drug_nodes = [
    source
    for source, target, data in G.edges(data=True)
    if target == disease_node and data.get("relation") == "TREATS"
]

# Find side effects connected through CAUSES
side_effect_nodes = set()

for drug in drug_nodes:
    for source, target, data in G.out_edges(drug, data=True):
        if data.get("relation") == "CAUSES":
            side_effect_nodes.add(target)

# Build a focused subgraph
selected_nodes = {disease_node} | set(drug_nodes) | side_effect_nodes
subgraph = G.subgraph(selected_nodes).copy()

# Draw graph
plt.figure(figsize=(16, 10))

pos = nx.spring_layout(subgraph, seed=42, k=1.5)

node_colors = []

for node in subgraph.nodes():
    node_type = subgraph.nodes[node].get("node_type")

    if node_type == "Disease":
        node_colors.append("lightcoral")
    elif node_type == "Drug":
        node_colors.append("lightblue")
    elif node_type == "SideEffect":
        node_colors.append("lightgreen")
    else:
        node_colors.append("lightgray")

nx.draw_networkx_nodes(
    subgraph,
    pos,
    node_color=node_colors,
    node_size=2200,
    alpha=0.9
)

nx.draw_networkx_labels(
    subgraph,
    pos,
    font_size=8,
    font_weight="bold"
)

nx.draw_networkx_edges(
    subgraph,
    pos,
    arrows=True,
    arrowsize=20,
    width=1.5
)

edge_labels = {
    (source, target): data.get("relation", "")
    for source, target, data in subgraph.edges(data=True)
}

nx.draw_networkx_edge_labels(
    subgraph,
    pos,
    edge_labels=edge_labels,
    font_size=8
)

plt.title(
    "Drug Safety Knowledge Graph: Rheumatoid Arthritis",
    fontsize=15
)

plt.axis("off")
plt.tight_layout()

plt.savefig(IMAGE_FILE, dpi=300, bbox_inches="tight")
plt.show()

print("Visualization saved to:", IMAGE_FILE)
print("Nodes displayed:", subgraph.number_of_nodes())
print("Edges displayed:", subgraph.number_of_edges())

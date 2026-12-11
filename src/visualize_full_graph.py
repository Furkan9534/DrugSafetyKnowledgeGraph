
import networkx as nx
import matplotlib.pyplot as plt
from pathlib import Path
from collections import Counter

PROJECT_DIR = Path(__file__).resolve().parent.parent

GRAPH_FILE = PROJECT_DIR / "output" / "drug_safety_knowledge_graph.graphml"
IMAGE_FILE = PROJECT_DIR / "output" / "full_knowledge_graph.png"

# Load the complete knowledge graph
G = nx.read_graphml(GRAPH_FILE)

print("========== FULL KNOWLEDGE GRAPH ==========")
print("Total nodes:", G.number_of_nodes())
print("Total edges:", G.number_of_edges())

# Count node types
node_types = Counter(
    data.get("node_type", "Unknown")
    for _, data in G.nodes(data=True)
)

print("\nNode type distribution:")
for node_type, count in node_types.items():
    print(f"{node_type}: {count}")

# Assign colors according to node types
color_map = {
    "Drug": "lightblue",
    "Manufacturer": "orange",
    "Disease": "lightcoral",
    "SideEffect": "lightgreen"
}

node_colors = [
    color_map.get(G.nodes[node].get("node_type"), "lightgray")
    for node in G.nodes()
]

# Draw the complete graph
plt.figure(figsize=(24, 18))

pos = nx.spring_layout(G, seed=42, k=0.25)

nx.draw_networkx_nodes(
    G,
    pos,
    node_color=node_colors,
    node_size=100,
    alpha=0.8
)

nx.draw_networkx_edges(
    G,
    pos,
    alpha=0.15,
    width=0.4,
    arrows=False
)

plt.title(
    "Complete Drug Safety Knowledge Graph",
    fontsize=18
)

plt.axis("off")
plt.tight_layout()

plt.savefig(IMAGE_FILE, dpi=300, bbox_inches="tight")
plt.show()

print("\nVisualization saved to:", IMAGE_FILE)

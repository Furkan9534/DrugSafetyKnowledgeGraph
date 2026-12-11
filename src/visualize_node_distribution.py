
import networkx as nx
import matplotlib.pyplot as plt
from pathlib import Path
from collections import Counter

# Project paths
PROJECT_DIR = Path(__file__).resolve().parent.parent

GRAPH_FILE = PROJECT_DIR / "output" / "drug_safety_knowledge_graph.graphml"
IMAGE_FILE = PROJECT_DIR / "output" / "node_type_distribution.png"

# Load the complete knowledge graph
G = nx.read_graphml(GRAPH_FILE)

# Count nodes by type
node_types = Counter(
    data.get("node_type", "Unknown")
    for _, data in G.nodes(data=True)
)

# Print statistics
print("========== NODE TYPE DISTRIBUTION ==========")
print("Total nodes:", G.number_of_nodes())

for node_type, count in sorted(node_types.items()):
    print(f"{node_type}: {count}")

# Prepare chart data
labels = list(node_types.keys())
values = list(node_types.values())

# Create bar chart
plt.figure(figsize=(10, 6))

bars = plt.bar(labels, values)

plt.title("Knowledge Graph: Node Type Distribution", fontsize=15)
plt.xlabel("Node Type")
plt.ylabel("Number of Nodes")
plt.grid(axis="y", alpha=0.3)

# Display values above bars
for bar, value in zip(bars, values):
    plt.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height(),
        str(value),
        ha="center",
        va="bottom",
        fontsize=11
    )

plt.tight_layout()

# Save chart
plt.savefig(IMAGE_FILE, dpi=300, bbox_inches="tight")
plt.show()

print("\nVisualization saved to:", IMAGE_FILE)

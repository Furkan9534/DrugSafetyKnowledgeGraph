import hashlib
import subprocess
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent.parent

BUILD_SCRIPT = PROJECT_DIR / "src" / "build_knowledge_graph.py"

OUTPUT_FILES = [
    PROJECT_DIR / "output" / "drug_safety_knowledge_graph.graphml",
    PROJECT_DIR / "output" / "drug_safety_knowledge_graph.json"
]


def calculate_hash(file_path):
    with open(file_path, "rb") as file:
        return hashlib.sha256(file.read()).hexdigest()


print("========== REBUILD CONSISTENCY TEST ==========")

# 1. Save hashes before rebuilding
before_hashes = {
    file_path.name: calculate_hash(file_path)
    for file_path in OUTPUT_FILES
}

print("Initial output files recorded.")

# 2. Run the graph-building script again
print("\nRebuilding knowledge graph...")

subprocess.run(
    [sys.executable, str(BUILD_SCRIPT)],
    check=True
)

# 3. Calculate hashes after rebuilding
after_hashes = {
    file_path.name: calculate_hash(file_path)
    for file_path in OUTPUT_FILES
}

# 4. Compare results
print("\n========== TEST RESULTS ==========")

all_identical = True

for file_name in before_hashes:
    identical = before_hashes[file_name] == after_hashes[file_name]

    print(f"{file_name}: {'IDENTICAL' if identical else 'CHANGED'}")

    if not identical:
        all_identical = False

if all_identical:
    print("\nSUCCESS: Rebuilding produced identical output files.")
    print("No additional nodes or relationships were introduced.")
else:
    print("\nWARNING: Output files changed after rebuilding.")
    print("Further investigation is required.")
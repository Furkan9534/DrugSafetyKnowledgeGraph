
import json
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_normalization_audit.json"
)

with open(INPUT_FILE, "r", encoding="utf-8") as file:
    data = json.load(file)

print("========== TOP LEVEL KEYS ==========")
print(list(data.keys()))

print("\n========== METADATA ==========")
print(json.dumps(
    data.get("metadata", {}),
    indent=4,
    ensure_ascii=False
))

print("\n========== FIRST 3 RESULTS ==========")
for item in data.get("results", [])[:3]:
    print(json.dumps(
        item,
        indent=4,
        ensure_ascii=False
    ))

print("\n========== REVIEW REQUIRED SAMPLE ==========")
for item in data.get("results", []):
    if item.get("status") == "REVIEW_REQUIRED":
        print(json.dumps(
            item,
            indent=4,
            ensure_ascii=False
        ))
        break

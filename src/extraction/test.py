
import json
from pathlib import Path

project_dir = Path(
    r"C:\Users\Furkan-KALKAN\Desktop\DrugSafetyKnowledgeGraph"
)

candidates_file = (
    project_dir / "data" / "processed"
    / "task2_rule_based_candidates_v10.json"
)

passages_file = (
    project_dir / "data" / "processed"
    / "task2_passages.json"
)

with open(candidates_file, encoding="utf-8") as f:
    candidates = json.load(f)

with open(passages_file, encoding="utf-8") as f:
    passages = json.load(f)

# İlk CAUSES adayını bul
candidate = next(
    item for item in candidates
    if item["relation"] == "CAUSES"
)

passage = next(
    item for item in passages
    if item["passage_id"] == candidate["passage_id"]
)

print("REACTION:", candidate["object"])
print("PRODUCT:", candidate["subject"])
print("PASSAGE ID:", candidate["passage_id"])
print("SOURCE FIELD:", candidate["source_field"])
print("PASSAGE LENGTH:", len(passage["passage_text"]))

print("\n" + "=" * 80)
print("ORIGINAL FDA PASSAGE")
print("=" * 80)

print(passage["passage_text"])

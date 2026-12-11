
import json
import random
from pathlib import Path
from collections import Counter

PROJECT_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_rule_based_candidates.json"
)

SAMPLE_SIZE = 10
RANDOM_SEED = 42


def main():
    print("=" * 70)
    print("TASK 2 - RULE-BASED CANDIDATE INSPECTION")
    print("=" * 70)

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        candidates = json.load(file)

    print("\nTotal candidates:", len(candidates))

    relation_groups = {}

    for candidate in candidates:
        relation = candidate["relation"]
        relation_groups.setdefault(relation, []).append(candidate)

    rng = random.Random(RANDOM_SEED)

    for relation in ["TREATS", "CAUSES", "INTERACTS_WITH"]:
        group = relation_groups.get(relation, [])

        sample_count = min(SAMPLE_SIZE, len(group))
        samples = rng.sample(group, sample_count)

        print("\n" + "=" * 70)
        print(f"RELATION: {relation}")
        print(f"Total candidates: {len(group)}")
        print(f"Showing samples: {sample_count}")
        print("=" * 70)

        for index, candidate in enumerate(samples, start=1):
            print(f"\n--- CANDIDATE {index} ---")
            print("Candidate ID:", candidate["candidate_id"])
            print("Subject:", candidate["subject"])
            print("Relation:", candidate["relation"])
            print("Object:", candidate["object"])
            print("Object type:", candidate["object_type"])
            print("Source field:", candidate["source_field"])
            print("Rule:", candidate["rule_id"])
            print("Passage ID:", candidate["passage_id"])
            print("Evidence:", candidate["evidence"])

    print("\n" + "=" * 70)
    print("CANDIDATE DISTRIBUTION")
    print("=" * 70)

    for relation, group in relation_groups.items():
        print(f"{relation}: {len(group)}")


if __name__ == "__main__":
    main()

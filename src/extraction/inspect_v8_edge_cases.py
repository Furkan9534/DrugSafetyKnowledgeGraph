
import json
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_rule_based_candidates_v8.json"
)


def main():

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        candidates = json.load(file)

    print("=" * 70)
    print("V8 - TARGETED EDGE CASE INSPECTION")
    print("=" * 70)

    target_cases = {
        "ulceration": "ulceration",
        "abdominal pain": "abdominal pain"
    }

    for case_name, target_object in target_cases.items():

        matches = [
            item for item in candidates
            if item["relation"] == "CAUSES"
            and item["object"].lower() == target_object
        ]

        print("\n" + "=" * 70)
        print("TARGET:", case_name.upper())
        print("TOTAL CANDIDATES:", len(matches))
        print("=" * 70)

        for item in matches[:10]:

            print("\nCandidate ID:", item["candidate_id"])
            print("Subject:", item["subject"])
            print("Review:", item["review_status"])

            print(
                "Context:",
                item.get("evidence_context_status")
            )

            print("Evidence:")
            print(item["evidence"])
            print("-" * 70)


if __name__ == "__main__":
    main()


import json
import random
from pathlib import Path
from collections import defaultdict

PROJECT_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_rule_based_candidates_v9.json"
)

random.seed(42)


def print_candidate(candidate):
    print("\n" + "-" * 70)
    print("Candidate ID:", candidate["candidate_id"])
    print("Subject:", candidate["subject"])
    print("Relation:", candidate["relation"])
    print("Object:", candidate["object"])
    print("Review:", candidate["review_status"])

    if candidate["relation"] == "CAUSES":
        print(
            "Evidence context:",
            candidate.get("evidence_context_status")
        )

    if candidate["relation"] == "INTERACTS_WITH":
        print(
            "Interaction scope:",
            candidate.get("interaction_scope")
        )
        print(
            "Matched alias:",
            candidate.get("matched_drug_alias")
        )

    if candidate.get("attributed_component"):
        print(
            "Attributed component:",
            candidate["attributed_component"]
        )

    print("Evidence:")
    print(candidate["evidence"][:900])

def main():
    print("JSON FILE:", INPUT_FILE)
    print("FILE EXISTS:", INPUT_FILE.exists())

    if INPUT_FILE.exists():
        print("FILE SIZE:", INPUT_FILE.stat().st_size, "bytes")

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        preview = file.read(500)

        print("\n========== JSON CONTENT CHECK ==========")
        print("FIRST 500 CHARACTERS:")
        print(repr(preview))
        print("FIRST CHARACTER:", repr(preview[:1]))
        print("========================================\n")

        file.seek(0)
        candidates = json.load(file)

    groups = defaultdict(list)

    for candidate in candidates:
        if candidate["relation"] == "CAUSES":
            key = (
                "CAUSES",
                candidate.get(
                    "evidence_context_status",
                    "UNKNOWN"
                )
            )

        elif candidate["relation"] == "INTERACTS_WITH":
            key = (
                "INTERACTS_WITH",
                candidate.get(
                    "interaction_scope",
                    "UNKNOWN"
                )
            )

        else:
            continue

        groups[key].append(candidate)

    print("=" * 70)
    print("TASK 2 - V7 CANDIDATE INSPECTION")
    print("=" * 70)

    inspection_groups = [
        ("CAUSES", "STRONG_CONTEXT"),
        ("CAUSES", "WEAK_CONTEXT"),
        ("CAUSES", "UNSPECIFIED_CONTEXT"),
        ("INTERACTS_WITH", "DRUG_SPECIFIC"),
        ("INTERACTS_WITH", "DRUG_CLASS_GENERAL"),
    ]

    for key in inspection_groups:
        samples = groups[key]

        print("\n\n" + "=" * 70)
        print(f"{key[0]} - {key[1]}")
        print("Available candidates:", len(samples))
        print("=" * 70)

        if key == ("CAUSES", "UNSPECIFIED_CONTEXT"):
            selected = [
                item for item in samples
                if item.get("object") in [
                    "diarrhea",
                    "edema",
                    "vomiting",
                ]
            ][:10]
        else:
            selected = random.sample(
                samples,
                min(5, len(samples))
            )

        for candidate in selected:
            print_candidate(candidate)

    attributed = [
        candidate
        for candidate in candidates
        if candidate.get("attributed_component")
    ]

    print("\n\n" + "=" * 70)
    print("ATTRIBUTED COMPONENT SAMPLES")
    print("Total:", len(attributed))
    print("=" * 70)

    for candidate in attributed[:10]:
        print_candidate(candidate)


if __name__ == "__main__":
    main()

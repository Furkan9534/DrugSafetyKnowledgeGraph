
import json
import random
from pathlib import Path
from collections import Counter

PROJECT_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_rule_based_candidates_v2.json"
)

random.seed(42)


def main():
    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        candidates = json.load(file)

    print("=" * 65)
    print("TASK 2 - V2 CANDIDATE INSPECTION")
    print("=" * 65)

    # Basic statistics
    relation_counts = Counter(
        item["relation"] for item in candidates
    )

    combination_candidates = [
        item for item in candidates
        if len(item.get("subject_canonical_ingredients", [])) > 1
    ]

    print("\n========== SUMMARY ==========")
    print("Total candidates:", len(candidates))
    print("Candidates with multiple source ingredients:",
          len(combination_candidates))

    print("\nCandidates by relation:")
    for relation, count in relation_counts.items():
        print(f"{relation}: {count}")

    # Random samples by relation
    for relation in [
        "TREATS",
        "CAUSES",
        "INTERACTS_WITH"
    ]:
        items = [
            item for item in candidates
            if item["relation"] == relation
        ]

        sample_size = min(5, len(items))
        samples = random.sample(items, sample_size)

        print(f"\n========== {relation} SAMPLES ==========")

        for index, item in enumerate(samples, start=1):
            print(f"\n--- Sample {index} ---")
            print("Subject:", item["subject"])
            print("Original generic names:",
                  item["subject_original_generic_names"])
            print("Canonical ingredients:",
                  item["subject_canonical_ingredients"])
            print("Relation:", item["relation"])
            print("Object:", item["object"])
            print("Matched drug alias:",
                  item.get("matched_drug_alias"))
            print("Normalization status:",
                  item["normalization_status"])
            print("Review status:", item["review_status"])
            print("Evidence:", item["evidence"])

    # Combination-product samples
    print("\n========== COMBINATION PRODUCT SAMPLES ==========")

    for index, item in enumerate(
        combination_candidates[:10],
        start=1
    ):
        print(f"\n--- Combination {index} ---")
        print("Subject:", item["subject"])
        print("Ingredients:",
              item["subject_canonical_ingredients"])
        print("Relation:", item["relation"])
        print("Object:", item["object"])
        print("Evidence:", item["evidence"])

    # Interaction target review
    interaction_candidates = [
        item for item in candidates
        if item["relation"] == "INTERACTS_WITH"
    ]

    target_status_counts = Counter(
        item.get("target_normalization_status")
        for item in interaction_candidates
    )

    print("\n========== INTERACTION TARGET STATUS ==========")
    for status, count in target_status_counts.items():
        print(f"{status}: {count}")

    print("\n========== COMBINATION PRODUCT DISTRIBUTION ==========")

    combination_counts = Counter()

    for item in combination_candidates:
        product_name = " + ".join(
            item["subject_original_generic_names"]
        )

        combination_counts[product_name] += 1

    for product_name, count in combination_counts.most_common(15):
        print(f"{product_name}: {count}")


    print("\n========== CANDIDATE DATA STRUCTURE ==========")

    if candidates:
        first_candidate = candidates[0]

        for key, value in first_candidate.items():
            print(f"{key}: {value}")


    print("\nSUCCESS: V2 inspection completed.")


if __name__ == "__main__":
    main()

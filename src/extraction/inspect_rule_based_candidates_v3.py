
import json
import random
from pathlib import Path
from collections import Counter


PROJECT_DIR = Path(__file__).resolve().parents[2]

CANDIDATES_FILE = (
    PROJECT_DIR / "data" / "processed"
    / "task2_rule_based_candidates_v3.json"
)

SAMPLE_SIZE = 5
RANDOM_SEED = 42


def load_candidates():
    with open(
        CANDIDATES_FILE,
        "r",
        encoding="utf-8"
    ) as file:
        return json.load(file)


def print_candidate(candidate):
    print("\n" + "-" * 70)

    print("Candidate ID:", candidate["candidate_id"])
    print("Product ID:", candidate["product_id"])
    print("Subject:", candidate["subject"])
    print("Original generic names:",
          candidate["subject_original_generic_names"])
    print("Canonical ingredients:",
          candidate["subject_canonical_ingredients"])

    print("Relation:", candidate["relation"])
    print("Object:", candidate["object"])
    print("Object type:", candidate["object_type"])

    print("Matched drug alias:",
          candidate["matched_drug_alias"])

    print("Target ingredients:",
          candidate["target_canonical_ingredients"])

    print("Source field:", candidate["source_field"])
    print("Review status:", candidate["review_status"])

    if candidate["relation"] == "CAUSES":
        print(
            "Evidence context:",
            candidate.get("evidence_context_status")
        )

        print(
            "Relation semantics:",
            candidate.get("relation_semantics")
        )

    print("Evidence:")
    print(candidate["evidence"])


def main():
    print("=" * 70)
    print("TASK 2 - V3 CANDIDATE INSPECTION")
    print("=" * 70)

    candidates = load_candidates()

    random.seed(RANDOM_SEED)

    print("\n========== SUMMARY ==========")
    print("Total candidates:", len(candidates))

    relation_counts = Counter(
        item["relation"] for item in candidates
    )

    product_counts = Counter(
        item["product_id"] for item in candidates
    )

    review_counts = Counter(
        item["review_status"] for item in candidates
    )

    print("\nCandidates by relation:")
    for relation, count in relation_counts.items():
        print(f"{relation}: {count}")

    print("\nCandidates by review status:")
    for status, count in review_counts.items():
        print(f"{status}: {count}")

    print("\nUnique product groups:", len(product_counts))

    print("\n========== PRODUCT GROUP DISTRIBUTION ==========")

    for product_id, count in product_counts.most_common():
        print(f"{product_id}: {count}")

    for relation in [
        "TREATS",
        "CAUSES",
        "INTERACTS_WITH"
    ]:
        relation_candidates = [
            item for item in candidates
            if item["relation"] == relation
        ]

        print("\n" + "=" * 70)
        print(f"{relation} SAMPLES")
        print("=" * 70)

        sample = random.sample(
            relation_candidates,
            min(SAMPLE_SIZE, len(relation_candidates))
        )

        for candidate in sample:
            print_candidate(candidate)

    print("\n========== COMBINATION PRODUCT SAMPLES ==========")

    combination_candidates = [
        item for item in candidates
        if len(item["subject_canonical_ingredients"]) > 1
    ]

    print(
        "Candidates with multiple ingredients:",
        len(combination_candidates)
    )

    combination_sample = random.sample(
        combination_candidates,
        min(10, len(combination_candidates))
    )

    for candidate in combination_sample:
        print_candidate(candidate)

    print("\n========== INTERACTION TARGET SUMMARY ==========")

    interactions = [
        item for item in candidates
        if item["relation"] == "INTERACTS_WITH"
    ]

    target_counts = Counter(
        item["object"] for item in interactions
    )

    for target, count in target_counts.most_common(20):
        print(f"{target}: {count}")

    print("\nSUCCESS: V3 inspection completed.")


if __name__ == "__main__":
    main()

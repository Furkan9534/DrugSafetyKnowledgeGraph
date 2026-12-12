
import json
from pathlib import Path
from collections import Counter


PROJECT_DIR = Path(__file__).resolve().parents[1]

V10_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_rule_based_candidates_v10.json"
)

V11_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_rule_based_candidates_v11.json"
)


def load_candidates(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        if "candidates" in data:
            return data["candidates"]

    raise ValueError(
        f"Unexpected JSON structure: {file_path}"
    )


def candidate_key(item):
    return (
        item.get("product_id"),
        item.get("relation"),
        item.get("object"),
        item.get("passage_id")
    )


def build_candidate_index(candidates):
    index = {}
    duplicates = []

    for candidate in candidates:
        key = candidate_key(candidate)

        if key in index:
            duplicates.append(key)
        else:
            index[key] = candidate

    return index, duplicates

SUSPICIOUS_WARNING_TERMS = [
    "Hematologic Toxicity",
    "Cardiovascular Thrombotic Events",
    "GI Bleeding",
    "GI Bleeding, Ulceration and Perforation",
    "Hepatotoxicity",
    "Renal Toxicity and Hyperkalemia",
    "Anaphylactic Reactions",
    "Serious Skin Reactions",
]


def main():

    print("=" * 70)
    print("TASK 2 - V10 vs V11 COMPARISON")
    print("=" * 70)

    print("\nV10 file exists:", V10_FILE.exists())
    print("V11 file exists:", V11_FILE.exists())

    if not V10_FILE.exists() or not V11_FILE.exists():
        print("\nERROR: Candidate JSON file not found.")
        return

    v10_candidates = load_candidates(V10_FILE)
    v11_candidates = load_candidates(V11_FILE)

    v10_index, v10_duplicates = build_candidate_index(
        v10_candidates
    )

    v11_index, v11_duplicates = build_candidate_index(
        v11_candidates
    )

    v10_keys = set(v10_index.keys())
    v11_keys = set(v11_index.keys())

    common_keys = v10_keys & v11_keys
    added_keys = v11_keys - v10_keys
    removed_keys = v10_keys - v11_keys

    changed_evidence = []
    unchanged_evidence = []

    for key in common_keys:

        old_candidate = v10_index[key]
        new_candidate = v11_index[key]

        old_evidence = old_candidate.get("evidence")
        new_evidence = new_candidate.get("evidence")

        if old_evidence != new_evidence:
            changed_evidence.append(
                (old_candidate, new_candidate)
            )
        else:
            unchanged_evidence.append(key)

    print("\n" + "=" * 70)
    print("1. RECORD COUNTS")
    print("=" * 70)

    print("V10 candidates:", len(v10_candidates))
    print("V11 candidates:", len(v11_candidates))

    print("\nV10 unique keys:", len(v10_index))
    print("V11 unique keys:", len(v11_index))

    print("\nCommon candidates:", len(common_keys))
    print("Added in V11:", len(added_keys))
    print("Removed in V11:", len(removed_keys))

    print("\nV10 duplicate keys:", len(v10_duplicates))
    print("V11 duplicate keys:", len(v11_duplicates))

    print("\n" + "=" * 70)
    print("2. EVIDENCE COMPARISON")
    print("=" * 70)

    print("Changed evidence:", len(changed_evidence))
    print("Unchanged evidence:", len(unchanged_evidence))

    changed_by_relation = Counter(
        new_candidate.get("relation")
        for _, new_candidate in changed_evidence
    )

    print("\nChanged evidence by relation:")

    for relation, count in changed_by_relation.items():
        print(f"{relation}: {count}")

    non_causes_changes = sum(
        1
        for _, candidate in changed_evidence
        if candidate.get("relation") != "CAUSES"
    )

    print("\nNon-CAUSES evidence changes:", non_causes_changes)

    print("\n" + "=" * 70)
    print("3. CHANGED EVIDENCE SAMPLES")
    print("=" * 70)

    suspicious_samples = [
        (old_candidate, new_candidate)
        for old_candidate, new_candidate in changed_evidence
        if any(
            term.lower() in str(
                new_candidate.get("evidence", "")
            ).lower()
            for term in SUSPICIOUS_WARNING_TERMS
        )
    ]

    print("\nSuspicious evidence samples:", len(suspicious_samples))

    for index, (old_candidate, new_candidate) in enumerate(
        suspicious_samples[:5],
        start=1
    ):

        print(f"\nSAMPLE {index}")
        print("-" * 70)

        print("Product:", new_candidate.get("product_id"))
        print("Relation:", new_candidate.get("relation"))
        print("Object:", new_candidate.get("object"))
        print("Passage:", new_candidate.get("passage_id"))

        print("\nV10 evidence:")
        print(
            str(old_candidate.get("evidence", ""))[:500]
        )

        print("\nV11 evidence:")
        print(
            str(new_candidate.get("evidence", ""))[:500]
        )

    print("\n" + "=" * 70)
    print("COMPARISON COMPLETED")
    print("=" * 70)


if __name__ == "__main__":
    main()

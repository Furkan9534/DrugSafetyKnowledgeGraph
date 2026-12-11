
import json
from pathlib import Path
from collections import defaultdict, Counter

PROJECT_DIR = Path(__file__).resolve().parents[2]

NORMALIZATION_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_normalization_audit.json"
)

PASSAGES_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_passages.json"
)

# These names were explicitly marked for manual review
# in drug_normalizer.py.
MANUAL_REVIEW_GENERIC_NAMES = {
    "BAYER ASPIRIN EXTRA STRENGTH",
    "DICLOFENAC SODIUM, KINESIOLOGY TAPE",
    (
        "HYDROCORTISONE, BACITRACIN ZINC, "
        "NEOMYCIN SULFATE, POLYMYXIN B SULFATE, IBUPROFEN"
    ),
}


def normalize_name(name):
    return str(name).strip().upper()


def main():
    with open(NORMALIZATION_FILE, "r", encoding="utf-8") as file:
        normalization_data = json.load(file)

    with open(PASSAGES_FILE, "r", encoding="utf-8") as file:
        passages = json.load(file)

    # Generic name -> canonical ingredient sets
    generic_mapping = defaultdict(set)

    for item in normalization_data["results"]:
        for generic_name in item.get("generic_names", []):
            key = normalize_name(generic_name)

            ingredients = tuple(
                sorted(item.get("canonical_ingredients", []))
            )

            generic_mapping[key].add(ingredients)

    # Detect conflicting canonical mappings
    conflicts = {
        name: mappings
        for name, mappings in generic_mapping.items()
        if len(mappings) > 1
    }

    # Classify each generic name independently
    generic_status = {}

    for name in generic_mapping:
        if name in MANUAL_REVIEW_GENERIC_NAMES:
            generic_status[name] = "MANUAL_REVIEW"
        elif name in conflicts:
            generic_status[name] = "CONFLICT"
        else:
            generic_status[name] = "MAPPED"

    # Count unique generic names by status
    unique_name_counts = Counter(generic_status.values())

    # Classify passages
    passage_counts = Counter()
    unmapped_names = Counter()

    for passage in passages:
        generic_names = passage.get("generic_names") or []

        if not generic_names:
            passage_counts["NO_GENERIC_NAME"] += 1
            continue

        statuses = []

        for generic_name in generic_names:
            key = normalize_name(generic_name)

            status = generic_status.get(key)

            if status is None:
                status = "UNMAPPED"
                unmapped_names[key] += 1

            statuses.append(status)

        if "UNMAPPED" in statuses:
            passage_counts["UNMAPPED"] += 1
        elif "CONFLICT" in statuses:
            passage_counts["CONFLICT"] += 1
        elif "MANUAL_REVIEW" in statuses:
            passage_counts["MANUAL_REVIEW"] += 1
        else:
            passage_counts["MAPPED"] += 1

    print("=" * 60)
    print("NORMALIZATION INTEGRATION AUDIT - CORRECTED")
    print("=" * 60)

    print("\n========== UNIQUE GENERIC NAME STATUS ==========")
    print("Total unique generic names:", len(generic_status))

    for status, count in sorted(unique_name_counts.items()):
        print(f"{status}: {count}")

    print("\n========== MANUAL REVIEW GENERIC NAMES ==========")
    for name in sorted(MANUAL_REVIEW_GENERIC_NAMES):
        if name in generic_status:
            print(
                f"{name}: "
                f"{generic_status[name]} -> "
                f"{generic_mapping[name]}"
            )
        else:
            print(f"{name}: NOT FOUND")

    print("\n========== PASSAGE COVERAGE ==========")
    print("Total passages:", len(passages))

    for status in [
        "MAPPED",
        "MANUAL_REVIEW",
        "CONFLICT",
        "UNMAPPED",
        "NO_GENERIC_NAME"
    ]:
        print(f"{status}: {passage_counts[status]}")

    print("\n========== UNMAPPED PASSAGE NAMES ==========")
    if unmapped_names:
        for name, count in unmapped_names.items():
            print(f"{name}: {count}")
    else:
        print("None")

    print("\n========== CONFLICTING MAPPINGS ==========")
    if conflicts:
        for name, mappings in conflicts.items():
            print(f"{name}: {mappings}")
    else:
        print("None")

    print("\nSUCCESS: Corrected integration audit completed.")


if __name__ == "__main__":
    main()


import json
from pathlib import Path
from collections import defaultdict


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "openfda_nsaid_labels_300.json"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "task2_record_level_drug_mappings.json"
)


def clean_names(value):

    if not isinstance(value, list):
        value = [value]

    return {
        item.strip().upper()
        for item in value
        if isinstance(item, str) and item.strip()
    }


def main():

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    records = data["results"] if isinstance(data, dict) else data

    mappings = defaultdict(lambda: {
        "generic_names": set(),
        "brand_names": set(),
        "record_ids": set()
    })

    for index, record in enumerate(records):

        openfda = record.get("openfda", {})

        if not isinstance(openfda, dict):
            continue

        generic_names = clean_names(
            openfda.get("generic_name", [])
        )

        brand_names = clean_names(
            openfda.get("brand_name", [])
        )

        if not generic_names or not brand_names:
            continue

        record_id = (
            record.get("id")
            or record.get("set_id")
            or f"record_{index}"
        )

        # Store relationships at FDA record level.
        for brand in brand_names:

            mappings[brand]["generic_names"].update(
                generic_names
            )

            mappings[brand]["record_ids"].add(
                str(record_id)
            )

    output = []

    for brand, info in sorted(mappings.items()):

        generic_names = sorted(info["generic_names"])

        output.append({
            "brand_name": brand,
            "generic_names": generic_names,
            "record_count": len(info["record_ids"]),
            "mapping_status": (
                "REVIEW_REQUIRED"
                if len(generic_names) > 1
                else "SINGLE_CANDIDATE"
            ),
            "record_ids": sorted(info["record_ids"])
        })

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:

        json.dump(
            output,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("=" * 60)
    print("TASK 2 - RECORD LEVEL DRUG MAPPING AUDIT")
    print("=" * 60)

    print(f"\nFDA records: {len(records)}")
    print(f"Brands with generic mapping: {len(output)}")

    single = sum(
        1 for item in output
        if item["mapping_status"] == "SINGLE_CANDIDATE"
    )

    review = sum(
        1 for item in output
        if item["mapping_status"] == "REVIEW_REQUIRED"
    )

    print(f"Single candidate mappings: {single}")
    print(f"Mappings requiring review: {review}")

    print("\n========== REVIEW REQUIRED ==========")

    for item in output:

        if item["mapping_status"] == "REVIEW_REQUIRED":

            print(f"\n{item['brand_name']}")

            for generic in item["generic_names"]:
                print(f"    -> {generic}")

            print(f"    Records: {item['record_count']}")

    print(f"\nOutput: {OUTPUT_FILE}")
    print("\nSUCCESS")


if __name__ == "__main__":
    main()

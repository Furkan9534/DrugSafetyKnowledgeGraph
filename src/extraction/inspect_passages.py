
import json
from pathlib import Path
from collections import Counter

PROJECT_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_passages.json"
)

SAMPLE_SIZE = 5


def main():
    print("=" * 65)
    print("TASK 2 - PASSAGE INSPECTION")
    print("=" * 65)

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        passages = json.load(file)

    print("\nTotal passages:", len(passages))

    field_counts = Counter(
        passage["source_field"] for passage in passages
    )

    print("\n========== FIELD DISTRIBUTION ==========")

    for field, count in field_counts.items():
        print(f"{field}: {count}")

    for field in [
        "indications_and_usage",
        "adverse_reactions",
        "drug_interactions"
    ]:
        print(f"\n{'=' * 65}")
        print(f"FIELD: {field}")
        print("=" * 65)

        samples = [
            passage
            for passage in passages
            if passage["source_field"] == field
        ][:SAMPLE_SIZE]

        for index, passage in enumerate(samples, start=1):
            print(f"\n--- SAMPLE {index} ---")
            print("Passage ID:", passage["passage_id"])
            print("Source Label:", passage["source_label_id"])
            print("Generic Names:", passage["generic_names"])
            print("Brand Names:", passage["brand_names"])
            print("Text:")
            print(passage["passage_text"])


if __name__ == "__main__":
    main()

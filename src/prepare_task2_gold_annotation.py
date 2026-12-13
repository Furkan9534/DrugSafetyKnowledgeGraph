
import csv
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "processed"

INPUT_FILE = DATA_DIR / "task2_evaluation_passages_50.csv"
OUTPUT_FILE = DATA_DIR / "task2_evaluation_gold_annotations.csv"


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    # Never overwrite an existing annotation file.
    if OUTPUT_FILE.exists():
        raise FileExistsError(
            f"Output already exists; refusing to overwrite: {OUTPUT_FILE}"
        )

    with open(INPUT_FILE, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        passages = list(reader)

    if len(passages) != 50:
        raise ValueError(
            f"Expected 50 passages, found {len(passages)}"
        )

    required = {
        "evaluation_id",
        "passage_id",
        "source_label_id",
        "source_field",
        "drug",
        "passage_text"
    }

    if not required.issubset(
        set(passages[0].keys())
    ):
        raise ValueError("Input CSV is missing required columns.")

    evaluation_ids = [
        row["evaluation_id"] for row in passages
    ]

    if len(set(evaluation_ids)) != 50:
        raise ValueError("Duplicate evaluation IDs found.")

    fieldnames = [
        "evaluation_id",
        "passage_id",
        "source_label_id",
        "source_field",
        "drug",
        "passage_text",
        "annotation_status",
        "relation",
        "target_type",
        "target",
        "evidence",
        "reviewer_notes"
    ]

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as f:
        writer = csv.DictWriter(
            f,
            fieldnames=fieldnames
        )
        writer.writeheader()

        for passage in passages:
            writer.writerow({
                "evaluation_id": passage["evaluation_id"],
                "passage_id": passage["passage_id"],
                "source_label_id": passage["source_label_id"],
                "source_field": passage["source_field"],
                "drug": passage["drug"],
                "passage_text": passage["passage_text"],
                "annotation_status": "PENDING",
                "relation": "",
                "target_type": "",
                "target": "",
                "evidence": "",
                "reviewer_notes": ""
            })

    print("=" * 60)
    print("TASK 2 - GOLD ANNOTATION TEMPLATE")
    print("=" * 60)
    print("Passages:", len(passages))
    print("Unique evaluation IDs:", len(set(evaluation_ids)))
    print("Created:", OUTPUT_FILE)
    print("SUCCESS")


if __name__ == "__main__":
    main()

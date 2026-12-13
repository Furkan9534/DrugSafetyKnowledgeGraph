
import json
import csv
import random
from pathlib import Path
from collections import Counter

PROJECT_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    PROJECT_DIR / "data" / "processed"
    / "task2_passages.json"
)

OUTPUT_DIR = PROJECT_DIR / "data" / "processed"

SAMPLE_FILE = OUTPUT_DIR / "task2_evaluation_passages_50.csv"
GOLD_FILE = OUTPUT_DIR / "task2_evaluation_gold_template.csv"
REPORT_FILE = OUTPUT_DIR / "task2_evaluation_sample_report.json"

SEED = 42

FIELD_QUOTAS = {
    "indications_and_usage": 17,
    "adverse_reactions": 17,
    "drug_interactions": 16
}


def main():
    print("=" * 60)
    print("TASK 2 - EVALUATION SAMPLE CREATION")
    print("=" * 60)

    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        passages = json.load(f)

    rng = random.Random(SEED)

    selected = []
    used_passage_ids = set()
    used_source_ids = set()

    for field, quota in FIELD_QUOTAS.items():

        candidates = [
            p for p in passages
            if p.get("source_field") == field
            and p.get("passage_id")
            and p.get("source_label_id")
            and p.get("passage_text", "").strip()
        ]

        rng.shuffle(candidates)

        # First pass: prefer different FDA source records.
        chosen = []

        for passage in candidates:
            if passage["source_label_id"] not in used_source_ids:
                chosen.append(passage)
                used_source_ids.add(passage["source_label_id"])

            if len(chosen) == quota:
                break

        # Second pass: fill remaining quota if necessary.
        if len(chosen) < quota:
            for passage in candidates:
                if passage["passage_id"] in used_passage_ids:
                    continue

                if passage in chosen:
                    continue

                chosen.append(passage)

                if len(chosen) == quota:
                    break

        if len(chosen) < quota:
            raise ValueError(
                f"Not enough passages for {field}. "
                f"Required: {quota}, found: {len(chosen)}"
            )

        for passage in chosen:
            pid = passage["passage_id"]

            if pid in used_passage_ids:
                raise ValueError(f"Duplicate passage ID: {pid}")

            used_passage_ids.add(pid)
            selected.append(passage)

    rng.shuffle(selected)

    # Evaluation passage file
    passage_rows = []

    for index, p in enumerate(selected, start=1):
        passage_rows.append({
            "evaluation_id": f"EV-{index:03d}",
            "passage_id": p["passage_id"],
            "source_label_id": p["source_label_id"],
            "source_field": p["source_field"],
            "drug": "; ".join(p.get("generic_names") or []),
            "brand": "; ".join(p.get("brand_names") or []),
            "manufacturer": "; ".join(p.get("manufacturers") or []),
            "passage_text": p["passage_text"]
        })

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with open(SAMPLE_FILE, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(passage_rows[0].keys())
        )
        writer.writeheader()
        writer.writerows(passage_rows)

    # Empty gold annotation template.
    # Add one row per extracted relation.
    gold_rows = []

    for row in passage_rows:
        gold_rows.append({
            "evaluation_id": row["evaluation_id"],
            "passage_id": row["passage_id"],
            "source_label_id": row["source_label_id"],
            "source_field": row["source_field"],
            "drug": row["drug"],
            "annotation_status": "PENDING",
            "relation": "",
            "target_type": "",
            "target": "",
            "evidence": "",
            "reviewer_notes": ""
        })

    with open(GOLD_FILE, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(gold_rows[0].keys())
        )
        writer.writeheader()
        writer.writerows(gold_rows)

    field_counts = Counter(
        p["source_field"] for p in selected
    )

    report = {
        "sample_size": len(selected),
        "random_seed": SEED,
        "sampling_method": "stratified_random_sampling",
        "field_counts": dict(field_counts),
        "unique_passage_ids": len(used_passage_ids),
        "unique_source_records": len(used_source_ids),
        "manual_annotation_status": "PENDING",
        "evaluation_set_used_for_tuning": False
    }

    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=4, ensure_ascii=False)

    print("\nSelected passages:", len(selected))
    print("Unique passage IDs:", len(used_passage_ids))
    print("Unique source records:", len(used_source_ids))

    print("\nPassages by field:")
    for field, count in field_counts.items():
        print(f"{field}: {count}")

    print("\nCreated files:")
    print(SAMPLE_FILE)
    print(GOLD_FILE)
    print(REPORT_FILE)

    print("\nSUCCESS")


if __name__ == "__main__":
    main()

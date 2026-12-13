
import csv
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
CSV_FILE = (
    PROJECT_DIR / "data" / "processed"
    / "task2_evaluation_gold_annotations.csv"
)

ANNOTATIONS = {
    "EV-031": [
        ("Symptom", "MINOR ACHES AND PAINS"),
        ("Symptom", "MINOR PAIN OF ARTHRITIS"),
        ("Symptom", "MUSCULAR ACHES"),
        ("Symptom", "BACKACHE"),
        ("Symptom", "MENSTRUAL CRAMPS"),
        ("Symptom", "HEADACHE"),
        ("Symptom", "TOOTHACHE"),
        ("Disease", "COMMON COLD"),
        ("Symptom", "FEVER"),
    ],
    "EV-032": [
        ("SideEffect", "GASTROINTESTINAL REACTIONS"),
    ],
    "EV-033": [],
    "EV-034": [
        ("Symptom", "MINOR ACHES AND PAINS"),
        ("Symptom", "HEADACHE"),
        ("Symptom", "MUSCLE PAIN"),
        ("Symptom", "BACKACHE"),
        ("Symptom", "TOOTHACHE"),
        ("Symptom", "MENSTRUAL PAIN"),
        ("Disease", "COLDS"),
        ("Symptom", "MINOR ARTHRITIS PAIN"),
        ("Symptom", "FEVER"),
    ],
    "EV-035": [],
    "EV-036": [
        ("Disease", "RHEUMATOID ARTHRITIS"),
        ("Disease", "OSTEOARTHRITIS"),
    ],
    "EV-037": [
        ("DrugClass", "OTHER NSAIDS"),
        ("DrugClass", "SALICYLATES"),
    ],
    "EV-038": [
        ("Drug", "METHOTREXATE"),
    ],
    "EV-039": [],
    "EV-040": [
        ("Drug", "ASPIRIN"),
    ],
}

EVIDENCE = {
    "EV-031": "Temporarily relieves minor aches and pains; temporarily reduces fever.",
    "EV-032": "Gastrointestinal reactions were more frequent and more severe in patients taking 1500 mg naproxen.",
    "EV-034": "For the temporary relief of minor aches and pains; temporarily reduces fever.",
    "EV-036": "Ibuprofen tablets are indicated for relief of the signs and symptoms of rheumatoid arthritis and osteoarthritis.",
    "EV-037": "Concomitant use of diclofenac with other NSAIDs or salicylates increases the risk of GI toxicity.",
    "EV-038": "During concomitant use of naproxen delayed-release tablets and methotrexate, monitor patients for methotrexate toxicity.",
    "EV-040": "Concomitant use of an NSAID and aspirin was associated with a significantly increased incidence of GI adverse reactions.",
}


def main():
    if not CSV_FILE.exists():
        raise FileNotFoundError(CSV_FILE)

    with open(CSV_FILE, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        rows = list(reader)

    original_rows = {}

    for row in rows:
        original_rows.setdefault(row["evaluation_id"], row)

    expected_ids = set(ANNOTATIONS)
    missing = expected_ids - set(original_rows)

    if missing:
        raise ValueError(f"Missing IDs: {sorted(missing)}")

    # Prevent accidental re-annotation.
    for evaluation_id in expected_ids:
        if original_rows[evaluation_id]["annotation_status"] != "PENDING":
            raise ValueError(
                f"{evaluation_id} is not PENDING. "
                "Check the CSV before running again."
            )

    new_rows = [
        row for row in rows
        if row["evaluation_id"] not in expected_ids
    ]

    for evaluation_id, targets in ANNOTATIONS.items():
        original = original_rows[evaluation_id]

        if not targets:
            annotation = original.copy()
            annotation["annotation_status"] = "NO_RELATION"
            annotation["relation"] = "NO_RELATION"
            annotation["target_type"] = ""
            annotation["target"] = ""
            annotation["evidence"] = ""
            annotation["reviewer_notes"] = (
                "No supported target relation expressed in this passage."
            )
            new_rows.append(annotation)
            continue

        for target_type, target in targets:
            annotation = original.copy()
            annotation["annotation_status"] = "ANNOTATED"
            annotation["target_type"] = target_type
            annotation["target"] = target
            annotation["evidence"] = EVIDENCE[evaluation_id]
            annotation["reviewer_notes"] = ""

            if evaluation_id in ("EV-032",):
                relation = "CAUSES"
            elif evaluation_id in ("EV-037", "EV-038", "EV-040"):
                relation = "INTERACTS_WITH"
            else:
                relation = "TREATS"

            annotation["relation"] = relation
            new_rows.append(annotation)

    order = {f"EV-{i:03d}": i for i in range(1, 51)}
    new_rows.sort(key=lambda r: order[r["evaluation_id"]])

    with open(CSV_FILE, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(new_rows)

    print("Annotated passages:", len(ANNOTATIONS))
    print("CSV annotation rows:", len(new_rows))
    print("Updated:", CSV_FILE)
    print("SUCCESS")


if __name__ == "__main__":
    main()

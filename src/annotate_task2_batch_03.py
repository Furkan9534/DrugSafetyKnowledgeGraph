
import csv
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
CSV_FILE = (
    PROJECT_DIR / "data" / "processed"
    / "task2_evaluation_gold_annotations.csv"
)

ANNOTATIONS = {
    "EV-021": [
        ("SideEffect", "DRY SKIN"),
        ("SideEffect", "CONTACT DERMATITIS"),
        ("SideEffect", "CONTACT DERMATITIS WITH VESICLES"),
        ("SideEffect", "PRURITUS"),
    ],
    "EV-022": [
        ("Drug", "PEMETREXED"),
    ],
    "EV-023": [
        ("DrugClass", "ORAL NSAIDS"),
    ],
    "EV-024": None,
    "EV-025": [
        ("SideEffect", "GASTROINTESTINAL COMPLAINTS"),
    ],
    "EV-026": [
        ("Symptom", "MINOR ACHES AND PAINS"),
        ("Symptom", "HEADACHE"),
        ("Symptom", "MUSCULAR ACHES"),
        ("Symptom", "TOOTHACHE"),
        ("Disease", "COMMON COLD"),
        ("Symptom", "BACKACHE"),
        ("Symptom", "MENSTRUAL CRAMPS"),
        ("Symptom", "MINOR ARTHRITIS PAIN"),
        ("Symptom", "FEVER"),
    ],
    "EV-027": [
        ("SideEffect", "CONSTIPATION"),
        ("SideEffect", "DIARRHEA"),
        ("SideEffect", "DYSPEPSIA"),
        ("SideEffect", "NAUSEA"),
        ("SideEffect", "FLATULENCE"),
        ("SideEffect", "ABDOMINAL PAIN"),
        ("SideEffect", "EDEMA"),
    ],
    "EV-028": [
        ("Symptom", "MINOR ACHES AND PAINS"),
    ],
    "EV-029": None,
    "EV-030": [
        ("SideEffect", "DECREASED FEMALE FERTILITY"),
    ],
}

EVIDENCE = {
    "EV-021": "The most frequent of these reactions were dry skin, contact dermatitis and pruritus.",
    "EV-022": "NSAIDs with short elimination half-lives should be avoided around administration of pemetrexed.",
    "EV-023": "Do not use combination therapy with diclofenac sodium topical solution and an oral NSAID unless the benefit outweighs the risk.",
    "EV-025": "Patients reporting one or more gastrointestinal complaints ranged from 4% to 16%.",
    "EV-026": "Temporarily relieves minor aches and pain; temporarily reduces fever.",
    "EV-027": "Adverse events ... included constipation, diarrhea, dyspepsia, nausea, flatulence, abdominal pain, edema.",
    "EV-028": "Uses for temporary relief of minor aches and pains.",
    "EV-030": "Female fertility decreased.",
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

        if targets is None:
            annotation = original.copy()
            annotation["annotation_status"] = "UNCERTAIN"
            annotation["relation"] = ""
            annotation["target_type"] = ""
            annotation["target"] = ""
            annotation["evidence"] = ""
            annotation["reviewer_notes"] = (
                "Insufficient context to identify a reliable relation."
            )
            new_rows.append(annotation)
            continue

        for target_type, target in targets:
            annotation = original.copy()
            annotation["annotation_status"] = "ANNOTATED"

            if evaluation_id in ("EV-021", "EV-025", "EV-027", "EV-030"):
                relation = "CAUSES"
            elif evaluation_id in ("EV-022", "EV-023"):
                relation = "INTERACTS_WITH"
            else:
                relation = "TREATS"

            annotation["relation"] = relation
            annotation["target_type"] = target_type
            annotation["target"] = target
            annotation["evidence"] = EVIDENCE[evaluation_id]
            annotation["reviewer_notes"] = ""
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

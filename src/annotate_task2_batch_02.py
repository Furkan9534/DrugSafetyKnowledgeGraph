
import csv
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
CSV_FILE = (
    PROJECT_DIR / "data" / "processed"
    / "task2_evaluation_gold_annotations.csv"
)

ANNOTATIONS = {
    "EV-011": [
        ("SideEffect", x)
        for x in [
            "HEARTBURN", "ABDOMINAL PAIN", "NAUSEA",
            "CONSTIPATION", "DIARRHEA", "DYSPEPSIA",
            "STOMATITIS", "HEADACHE", "DIZZINESS",
            "DROWSINESS", "LIGHTHEADEDNESS", "VERTIGO",
            "PRURITUS", "SKIN ERUPTIONS", "ECCHYMOSES",
            "SWEATING", "PURPURA", "TINNITUS",
            "VISUAL DISTURBANCES", "HEARING DISTURBANCES",
            "EDEMA", "PALPITATIONS", "DYSPNEA", "THIRST"
        ]
    ],
    "EV-012": [
        ("Drug", "ANTACIDS (MAGNESIUM OXIDE OR ALUMINUM HYDROXIDE)"),
        ("Drug", "SUCRALFATE"),
    ],
    "EV-013": [],
    "EV-014": [],
    "EV-015": None,
    "EV-016": [
        ("Symptom", "MINOR ACHES AND PAINS"),
        ("Symptom", "HEADACHE"),
        ("Symptom", "TOOTHACHE"),
        ("Symptom", "BACKACHE"),
        ("Symptom", "MENSTRUAL CRAMPS"),
        ("Symptom", "MUSCULAR ACHES"),
        ("Symptom", "MINOR ARTHRITIS PAIN"),
    ],
    "EV-017": None,
    "EV-018": [
        ("Drug", "CYCLOSPORINE"),
    ],
    "EV-019": [
        ("DrugClass", "CYP2C9 INHIBITORS"),
        ("DrugClass", "CYP2C9 INDUCERS"),
    ],
    "EV-020": [
        ("Disease", "PRIMARY DYSMENORRHEA"),
        ("Symptom", "MILD TO MODERATE PAIN"),
        ("Disease", "OSTEOARTHRITIS"),
        ("Disease", "RHEUMATOID ARTHRITIS"),
    ],
}

EVIDENCE = {
    "EV-011": "The most frequently reported adverse experiences included:",
    "EV-012": "Concomitant administration of antacids and sucralfate with naproxen sodium is not recommended.",
    "EV-016": "Temporarily relieves minor aches and pains due to:",
    "EV-018": "During concomitant use of diclofenac and cyclosporine",
    "EV-019": "Coadministration of diclofenac with CYP2C9 inhibitors and CYP2C9 inducers",
    "EV-020": "Diclofenac potassium tablets are indicated:",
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
        raise ValueError(f"Missing evaluation IDs: {sorted(missing)}")

    # Protect against accidentally overwriting reviewed annotations.
    for evaluation_id in expected_ids:
        if original_rows[evaluation_id]["annotation_status"] != "PENDING":
            raise ValueError(
                f"{evaluation_id} is not PENDING. "
                "Check the CSV before running this script again."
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
                "Insufficient context to determine a reliable relation."
            )
            new_rows.append(annotation)

        elif not targets:
            annotation = original.copy()
            annotation["annotation_status"] = "NO_RELATION"
            annotation["relation"] = "NO_RELATION"
            annotation["target_type"] = ""
            annotation["target"] = ""
            annotation["evidence"] = ""
            annotation["reviewer_notes"] = (
                "No target relation expressed in this passage."
            )
            new_rows.append(annotation)

        else:
            for target_type, target in targets:
                annotation = original.copy()
                annotation["annotation_status"] = "ANNOTATED"

                if evaluation_id == "EV-011":
                    relation = "CAUSES"
                elif evaluation_id in ("EV-012", "EV-018", "EV-019"):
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

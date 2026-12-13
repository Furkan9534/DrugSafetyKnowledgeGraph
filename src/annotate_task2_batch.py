
import csv
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
CSV_FILE = (
    PROJECT_DIR /"data" / "processed"
    / "task2_evaluation_gold_annotations.csv"
)

ANNOTATIONS = {
    "EV-001": [
        {
            "status": "ANNOTATED",
            "relation": "INTERACTS_WITH",
            "target_type": "Drug",
            "target": "LITHIUM",
            "evidence": "ibuprofen and lithium are administered concurrently"
        }
    ],
    "EV-002": [
        {
            "status": "NO_RELATION",
            "relation": "NO_RELATION",
            "target_type": "",
            "target": "",
            "evidence": ""
        }
    ],
    "EV-003": [
        {
            "status": "ANNOTATED",
            "relation": "INTERACTS_WITH",
            "target_type": "DrugClass",
            "target": "OTHER NSAIDS",
            "evidence": "concomitant use of naproxen with other NSAIDs"
        },
        {
            "status": "ANNOTATED",
            "relation": "INTERACTS_WITH",
            "target_type": "DrugClass",
            "target": "SALICYLATES",
            "evidence": "concomitant use of naproxen with ... salicylates"
        }
    ],
    "EV-004": [
        {
            "status": "NO_RELATION",
            "relation": "NO_RELATION",
            "target_type": "",
            "target": "",
            "evidence": ""
        }
    ],
    "EV-005": [
        {
            "status": "NO_RELATION",
            "relation": "NO_RELATION",
            "target_type": "",
            "target": "",
            "evidence": ""
        }
    ],
    "EV-006": [
        {
            "status": "ANNOTATED",
            "relation": "CAUSES",
            "target_type": "SideEffect",
            "target": "DIPLOPIA",
            "evidence": "Vision: diplopia."
        }
    ],
    "EV-007": [
        {
            "status": "UNCERTAIN",
            "relation": "",
            "target_type": "",
            "target": "",
            "evidence": "",
            "notes": "Risk reduction for gastric ulcers; not clearly a TREATS relation."
        }
    ],
    "EV-008": [
        {
            "status": "UNCERTAIN",
            "relation": "",
            "target_type": "",
            "target": "",
            "evidence": "",
            "notes": "Context-dependent statement; causal agent and target are unclear."
        }
    ],
    "EV-009": [
        {
            "status": "ANNOTATED",
            "relation": "INTERACTS_WITH",
            "target_type": "Drug",
            "target": "CHOLESTYRAMINE",
            "evidence": "Concomitant administration of cholestyramine can delay the absorption of naproxen."
        }
    ],
    "EV-010": [
        {
            "status": "ANNOTATED",
            "relation": "INTERACTS_WITH",
            "target_type": "Drug",
            "target": "ANTACIDS (MAGNESIUM OXIDE OR ALUMINUM HYDROXIDE)",
            "evidence": "some antacids ... can delay the absorption of naproxen"
        },
        {
            "status": "ANNOTATED",
            "relation": "INTERACTS_WITH",
            "target_type": "Drug",
            "target": "SUCRALFATE",
            "evidence": "sucralfate can delay the absorption of naproxen"
        }
    ]
}


def main():
    if not CSV_FILE.exists():
        raise FileNotFoundError(CSV_FILE)

    with open(CSV_FILE, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        rows = list(reader)

    by_id = {}
    for row in rows:
        by_id.setdefault(row["evaluation_id"], row)

    for evaluation_id, annotations in ANNOTATIONS.items():
        if evaluation_id not in by_id:
            raise ValueError(f"Missing evaluation ID: {evaluation_id}")

        original = by_id[evaluation_id]

        # Remove the old single-row representation.
        rows = [
            row for row in rows
            if row["evaluation_id"] != evaluation_id
        ]

        for annotation in annotations:
            new_row = original.copy()
            new_row["annotation_status"] = annotation["status"]
            new_row["relation"] = annotation["relation"]
            new_row["target_type"] = annotation["target_type"]
            new_row["target"] = annotation["target"]
            new_row["evidence"] = annotation["evidence"]
            new_row["reviewer_notes"] = annotation.get("notes", "")
            rows.append(new_row)

    # Keep evaluation IDs in their original order.
    order = {
        f"EV-{i:03d}": i for i in range(1, 51)
    }
    rows.sort(key=lambda r: order[r["evaluation_id"]])

    with open(CSV_FILE, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print("Annotated passages:", len(ANNOTATIONS))
    print("CSV annotation rows:", len(rows))
    print("Updated:", CSV_FILE)
    print("SUCCESS")


if __name__ == "__main__":
    main()

import json
import re
import pandas as pd
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent

RAW_FILE = PROJECT_DIR / "data" / "raw" / "openfda_nsaid_labels.json"
ANNOTATION_FILE = PROJECT_DIR / "data" / "processed" / "manual_annotations.csv"
REPORT_FILE = PROJECT_DIR / "data" / "processed" / "annotation_verification.csv"


def normalize_text(value):
    """Normalize text for reliable evidence matching."""
    if isinstance(value, list):
        value = " ".join(str(item) for item in value)
    elif not isinstance(value, str):
        value = str(value)

    value = value.lower()
    value = re.sub(r"\s+", " ", value)
    return value.strip()


# Load FDA records
with open(RAW_FILE, "r", encoding="utf-8") as file:
    records = json.load(file)

# Load annotations
annotations = pd.read_csv(ANNOTATION_FILE)

# Index FDA records by their ID
records_by_id = {
    str(record.get("id", "")): record
    for record in records
}

results = []

for _, annotation in annotations.iterrows():

    label_id = str(annotation["source_label_id"])
    source_field = str(annotation["source_field"])
    evidence = normalize_text(annotation["evidence"])

    record = records_by_id.get(label_id)

    if record is None:
        status = "SOURCE_NOT_FOUND"
        source_text = ""

    else:
        source_text = normalize_text(record.get(source_field, ""))

        if not source_text:
            status = "SOURCE_FIELD_EMPTY"
        elif evidence in source_text:
            status = "VERIFIED"
        else:
            status = "EVIDENCE_NOT_FOUND"

    results.append({
        "source_label_id": label_id,
        "drug": annotation["drug"],
        "relation": annotation["relation"],
        "target": annotation["target"],
        "source_field": source_field,
        "evidence": annotation["evidence"],
        "verification_status": status
    })


# Save verification report
report = pd.DataFrame(results)
report.to_csv(REPORT_FILE, index=False, encoding="utf-8-sig")

# Print summary
print("\n========== ANNOTATION VERIFICATION ==========")

print("Total annotations:", len(report))

print("\nVerification results:")

for status, count in report["verification_status"].value_counts().items():
    print(f"{status}: {count}")

verified_count = (report["verification_status"] == "VERIFIED").sum()

print(f"\nVerified percentage: {verified_count / len(report) * 100:.1f}%")

print("\nReport saved to:", REPORT_FILE)

if verified_count == len(report):
    print("\nSUCCESS: All annotations are supported by their source text.")
else:
    print("\nWARNING: Some annotations need manual review.")
    print(
        report[report["verification_status"] != "VERIFIED"][
            ["drug", "relation", "target", "verification_status"]
        ].to_string(index=False)
    )
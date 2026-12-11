import json
from pathlib import Path
import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parent.parent

RAW_FILE = PROJECT_DIR / "data" / "raw" / "openfda_nsaid_labels.json"

ANNOTATION_FILE = (
    PROJECT_DIR / "data" / "processed"
    / "manual_annotations.csv"
)

OUTPUT_FILE = (
    PROJECT_DIR / "data" / "processed"
    / "manual_review_sample.csv"
)


# Load FDA records
with open(RAW_FILE, "r", encoding="utf-8") as file:
    records = json.load(file)

record_lookup = {
    str(record.get("id", "")): record
    for record in records
}

# Load annotations
annotations = pd.read_csv(ANNOTATION_FILE)

review_rows = []

for _, annotation in annotations.iterrows():

    label_id = str(annotation["source_label_id"])
    source_field = str(annotation["source_field"])

    record = record_lookup.get(label_id)

    if record is None:
        source_text = ""
    else:
        source_text = record.get(source_field, "")

        if isinstance(source_text, list):
            source_text = " ".join(
                str(item) for item in source_text
            )

    review_rows.append({
        "source_label_id": label_id,
        "drug": annotation["drug"],
        "manufacturer": annotation["manufacturer"],
        "relation": annotation["relation"],
        "target_type": annotation["target_type"],
        "target": annotation["target"],
        "source_field": source_field,
        "evidence": annotation["evidence"],
        "original_source_text": source_text,
        "review_decision": "PENDING",
        "reviewer_notes": ""
    })


review_df = pd.DataFrame(review_rows)

review_df.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)

print("========== MANUAL REVIEW SHEET ==========")
print("Total annotations:", len(review_df))
print("Output:", OUTPUT_FILE)
print("Review status: PENDING")
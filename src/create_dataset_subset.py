
import json
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_FILE = PROJECT_ROOT / "data" / "raw" / "openfda_nsaid_labels.json"
ANNOTATIONS_FILE = PROJECT_ROOT / "data" / "processed" / "manual_annotations.csv"
OUTPUT_FILE = PROJECT_ROOT / "data" / "processed" / "openfda_nsaid_labels_300.json"

TARGET_SIZE = 300

# Load original FDA records
with open(RAW_FILE, "r", encoding="utf-8") as file:
    data = json.load(file)

records = data if isinstance(data, list) else data["results"]

# Load manually annotated relationships
annotations = pd.read_csv(ANNOTATIONS_FILE)

required_ids = set(
    annotations["source_label_id"].dropna().astype(str)
)

# Index records by FDA ID
records_by_id = {
    str(record.get("id")): record
    for record in records
    if record.get("id")
}

missing_ids = required_ids - set(records_by_id)

if missing_ids:
    raise ValueError(
        f"Annotation source IDs missing from raw data: {missing_ids}"
    )

if len(required_ids) > TARGET_SIZE:
    raise ValueError("Required annotation records exceed dataset size.")

# Keep all records used by manual annotations
selected_ids = list(sorted(required_ids))

# Fill remaining places deterministically using sorted FDA IDs
remaining_ids = sorted(
    set(records_by_id.keys()) - required_ids
)

selected_ids.extend(
    remaining_ids[:TARGET_SIZE - len(selected_ids)]
)

selected_records = [
    records_by_id[record_id]
    for record_id in selected_ids
]

output_data = {
    "meta": {
        "source": "openFDA Drug Label API",
        "original_record_count": len(records),
        "selected_record_count": len(selected_records),
        "selection_method": (
            "All manually annotated source records were retained; "
            "remaining records were selected by sorted FDA ID."
        )
    },
    "results": selected_records
}

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
    json.dump(output_data, file, ensure_ascii=False, indent=4)

print("========== DATASET SUBSET ==========")
print(f"Original records: {len(records)}")
print(f"Selected records: {len(selected_records)}")
print(f"Required annotation source records: {len(required_ids)}")
print(f"Output: {OUTPUT_FILE}")

if len(selected_records) == TARGET_SIZE:
    print("SUCCESS: 300-record dataset created.")
else:
    print("ERROR: Unexpected dataset size.")

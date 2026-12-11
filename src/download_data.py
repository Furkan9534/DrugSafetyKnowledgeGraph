import requests
import json
from pathlib import Path
from datetime import datetime, timezone

# Project paths
PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

# NSAID medicines
ingredients = [
    "ibuprofen",
    "naproxen",
    "aspirin",
    "diclofenac"
]

BASE_URL = "https://api.fda.gov/drug/label.json"

all_records = []
download_summary = []

for ingredient in ingredients:

    print(f"\nDownloading: {ingredient}")

    params = {
        "search": f'openfda.generic_name:"{ingredient}"',
        "limit": 100
    }

    try:
        response = requests.get(
            BASE_URL,
            params=params,
            timeout=60
        )

        if response.status_code == 404:
            print(f"No records found for {ingredient}")
            continue

        response.raise_for_status()

        result = response.json()
        records = result.get("results", [])

        print(f"Records found: {len(records)}")

        all_records.extend(records)

        download_summary.append({
            "ingredient": ingredient,
            "records_downloaded": len(records),
            "total_available": result.get("meta", {})
                                   .get("results", {})
                                   .get("total", 0)
        })

    except requests.exceptions.RequestException as error:
        print(f"Download error for {ingredient}: {error}")

# Remove duplicate FDA label records using their unique IDs
unique_records = {}

for record in all_records:
    record_id = record.get("id")

    if record_id:
        unique_records[record_id] = record

final_records = list(unique_records.values())

# Save raw dataset
output_file = RAW_DIR / "openfda_nsaid_labels.json"

with open(output_file, "w", encoding="utf-8") as file:
    json.dump(final_records, file, ensure_ascii=False, indent=2)

# Save download metadata
metadata = {
    "source": "openFDA Drug Label API",
    "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
    "ingredients": ingredients,
    "summary": download_summary,
    "total_unique_records": len(final_records)
}

metadata_file = RAW_DIR / "download_metadata.json"

with open(metadata_file, "w", encoding="utf-8") as file:
    json.dump(metadata, file, ensure_ascii=False, indent=2)

print("\n========== DOWNLOAD SUMMARY ==========")
print("Total downloaded records:", len(all_records))
print("Unique records:", len(final_records))
print("Dataset saved to:", output_file)
print("Metadata saved to:", metadata_file)
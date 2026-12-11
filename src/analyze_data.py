import json
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = PROJECT_DIR / "data" / "raw" / "openfda_nsaid_labels.json"

# Load downloaded data
with open(DATA_FILE, "r", encoding="utf-8") as file:
    records = json.load(file)

print("========== DATASET OVERVIEW ==========")
print("Total records:", len(records))

# Analyze important fields
rows = []

for record in records:
    openfda = record.get("openfda", {})

    rows.append({
        "id": record.get("id"),
        "set_id": record.get("set_id"),
        "brand_name": bool(openfda.get("brand_name")),
        "generic_name": bool(openfda.get("generic_name")),
        "manufacturer_name": bool(openfda.get("manufacturer_name")),
        "product_type": bool(openfda.get("product_type")),
        "indications_and_usage": bool(record.get("indications_and_usage")),
        "adverse_reactions": bool(record.get("adverse_reactions")),
        "warnings": bool(record.get("warnings")),
    })

df = pd.DataFrame(rows)

print("\n========== FIELD COMPLETENESS ==========")

fields = [
    "brand_name",
    "generic_name",
    "manufacturer_name",
    "product_type",
    "indications_and_usage",
    "adverse_reactions",
    "warnings"
]

for field in fields:
    count = int(df[field].sum())
    percentage = count / len(df) * 100 if len(df) else 0

    print(f"{field}: {count}/{len(df)} ({percentage:.1f}%)")

# Check missing identifiers
missing_ids = df["id"].isna().sum()

# Check duplicate FDA label IDs
duplicate_ids = df["id"].duplicated().sum()

print("\n========== DATA QUALITY ==========")
print("Missing FDA IDs:", missing_ids)
print("Duplicate FDA IDs:", duplicate_ids)

# Show sample records
print("\n========== SAMPLE RECORDS ==========")

for record in records[:3]:
    openfda = record.get("openfda", {})

    print("\nFDA ID:", record.get("id"))
    print("Brand:", openfda.get("brand_name", []))
    print("Generic:", openfda.get("generic_name", []))
    print("Manufacturer:", openfda.get("manufacturer_name", []))
    print("Product type:", openfda.get("product_type", []))

# Save analysis
report_file = PROJECT_DIR / "data" / "processed" / "data_quality_report.csv"
report_file.parent.mkdir(parents=True, exist_ok=True)

df.to_csv(report_file, index=False, encoding="utf-8-sig")

print("\nReport saved to:", report_file)
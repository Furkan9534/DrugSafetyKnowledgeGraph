import json
import re
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = PROJECT_DIR / "data" / "raw" / "openfda_nsaid_labels.json"

with open(DATA_FILE, "r", encoding="utf-8") as file:
    records = json.load(file)

targets = [
    "IBUPROFEN",
    "NAPROXEN",
    "ASPIRIN",
    "DICLOFENAC"
]

print("========== SELECTED DRUG LABELS ==========")

for target in targets:

    selected = None

    for record in records:
        openfda = record.get("openfda", {})
        generic_names = openfda.get("generic_name", [])

        generic_text = " ".join(generic_names).upper()

        # Find the target ingredient and exclude combination products
        if (
            re.search(r"\b" + target + r"\b", generic_text)
            and "," not in generic_text
            and " AND " not in generic_text
            and record.get("indications_and_usage")
            and record.get("adverse_reactions")
        ):
            selected = record
            break

    print("\n" + "=" * 70)
    print("TARGET:", target)

    if selected is None:
        print("No suitable record found.")
        continue

    print("FDA ID:", selected.get("id"))
    print("Brand:", openfda.get("brand_name", []))
    print("Generic:", selected.get("openfda", {}).get("generic_name", []))
    print("Manufacturer:", selected.get("openfda", {}).get("manufacturer_name", []))

    print("\n--- INDICATIONS AND USAGE ---")
    print("\n".join(selected["indications_and_usage"])[:2500])

    print("\n--- ADVERSE REACTIONS ---")
    print("\n".join(selected["adverse_reactions"])[:2500])

print("\n========== INSPECTION COMPLETED ==========")
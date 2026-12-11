import json
from pathlib import Path
from collections import Counter

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = PROJECT_DIR / "data" / "raw" / "openfda_nsaid_labels.json"

with open(DATA_FILE, "r", encoding="utf-8") as file:
    records = json.load(file)

# Count records by generic ingredient
ingredient_counts = Counter()

for record in records:
    generic_names = record.get("openfda", {}).get("generic_name", [])

    for name in generic_names:
        ingredient_counts[name.upper()] += 1

print("========== RECORDS BY INGREDIENT ==========")

for ingredient, count in ingredient_counts.most_common():
    print(f"{ingredient}: {count}")

# Inspect records containing both text fields
print("\n========== TEXT EXAMPLES ==========")

examples = 0

for record in records:
    indications = record.get("indications_and_usage", [])
    adverse = record.get("adverse_reactions", [])

    if indications and adverse:
        openfda = record.get("openfda", {})

        print("\nFDA ID:", record.get("id"))
        print("Brand:", openfda.get("brand_name", []))
        print("Generic:", openfda.get("generic_name", []))

        print("\nINDICATIONS AND USAGE:")
        print(" ".join(indications)[:700])

        print("\nADVERSE REACTIONS:")
        print(" ".join(adverse)[:700])

        print("\n" + "=" * 60)

        examples += 1

    if examples == 5:
        break

print("\nNumber of examples displayed:", examples)
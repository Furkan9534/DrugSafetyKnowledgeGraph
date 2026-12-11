
import json
from pathlib import Path
from collections import defaultdict


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "task2_passages.json"
)


def collect_fields(obj, results):

    if isinstance(obj, dict):

        for key, value in obj.items():

            key = key.lower()

            if key in {"generic_name", "generic_names"}:

                values = value if isinstance(value, list) else [value]

                for item in values:
                    if isinstance(item, str) and item.strip():
                        results["generic"].add(item.strip().upper())

            elif key in {"brand_name", "brand_names"}:

                values = value if isinstance(value, list) else [value]

                for item in values:
                    if isinstance(item, str) and item.strip():
                        results["brand"].add(item.strip().upper())

            else:
                collect_fields(value, results)

    elif isinstance(obj, list):

        for item in obj:
            collect_fields(item, results)


def main():

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        passages = json.load(file)

    brand_to_generic = defaultdict(set)
    generic_to_brand = defaultdict(set)

    for passage in passages:

        names = {
            "generic": set(),
            "brand": set()
        }

        collect_fields(passage, names)

        for brand in names["brand"]:
            for generic in names["generic"]:

                if brand != generic:
                    brand_to_generic[brand].add(generic)
                    generic_to_brand[generic].add(brand)

    print("=" * 65)
    print("TASK 2 - BRAND / GENERIC RELATIONSHIP INSPECTION")
    print("=" * 65)

    print(f"\nUnique brand names: {len(brand_to_generic)}")
    print(f"Unique generic names: {len(generic_to_brand)}")

    print("\n========== BRAND TO GENERIC MAPPING ==========")

    for brand in sorted(brand_to_generic):

        generics = sorted(brand_to_generic[brand])

        print(f"\n{brand}")

        for generic in generics:
            print(f"    -> {generic}")

    print("\n========== AMBIGUOUS BRAND NAMES ==========")

    ambiguous = {
        brand: generics
        for brand, generics in brand_to_generic.items()
        if len(generics) > 1
    }

    print(f"Ambiguous brands: {len(ambiguous)}")

    for brand, generics in sorted(ambiguous.items()):

        print(f"\n{brand}")

        for generic in sorted(generics):
            print(f"    -> {generic}")

    print("\nSUCCESS")


if __name__ == "__main__":
    main()

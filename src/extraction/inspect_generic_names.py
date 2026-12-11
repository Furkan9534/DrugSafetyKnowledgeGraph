
import json
from pathlib import Path
from collections import Counter, defaultdict


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "openfda_nsaid_labels_300.json"
)


def main():

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    records = data["results"] if isinstance(data, dict) else data

    generic_counts = Counter()
    generic_examples = defaultdict(list)

    for index, record in enumerate(records):

        openfda = record.get("openfda", {})

        if not isinstance(openfda, dict):
            continue

        names = openfda.get("generic_name", [])

        if isinstance(names, str):
            names = [names]

        for name in names:

            if not isinstance(name, str) or not name.strip():
                continue

            normalized = " ".join(name.upper().split())

            generic_counts[normalized] += 1

            record_id = (
                record.get("id")
                or record.get("set_id")
                or f"record_{index}"
            )

            if len(generic_examples[normalized]) < 3:
                generic_examples[normalized].append(str(record_id))

    print("=" * 65)
    print("TASK 2 - GENERIC NAME INVENTORY")
    print("=" * 65)

    print(f"\nFDA records: {len(records)}")
    print(f"Unique generic names: {len(generic_counts)}")

    print("\n========== ALL GENERIC NAMES ==========")

    for index, (name, count) in enumerate(
        generic_counts.most_common(),
        start=1
    ):

        print(f"\n{index:02d}. {name}")
        print(f"    Record occurrences: {count}")
        print(
            "    Example record IDs: "
            + ", ".join(generic_examples[name])
        )

    print("\nSUCCESS")


if __name__ == "__main__":
    main()

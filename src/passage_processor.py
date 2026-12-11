
import json
import re
import hashlib
import html
from pathlib import Path
from collections import Counter


# ============================================================
# PATHS
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "openfda_nsaid_labels_300.json"
)

OUTPUT_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_passages.json"
)

REPORT_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_passage_report.json"
)


# ============================================================
# CONFIGURATION
# ============================================================

TEXT_FIELDS = [
    "indications_and_usage",
    "adverse_reactions",
    "drug_interactions"
]


# ============================================================
# TEXT CLEANING
# ============================================================

def clean_text(text):
    """Clean FDA text while preserving its original meaning."""

    text = html.unescape(str(text))

    # Remove HTML tags
    text = re.sub(r"<[^>]+>", " ", text)

    # Normalize whitespace
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# ============================================================
# SENTENCE SEGMENTATION
# ============================================================

def split_sentences(text):
    """
    Split text into sentence-level passages.

    This is a lightweight baseline segmenter.
    Original cleaned text is retained separately.
    """

    if not text:
        return []

    parts = re.split(
        r"(?<=[.!?])\s+(?=[A-Z0-9])",
        text
    )

    return [
        part.strip()
        for part in parts
        if part.strip()
    ]


# ============================================================
# SOURCE FIELD NORMALIZATION
# ============================================================

def get_field_text(record, field_name):
    """Support both list-based and string-based FDA fields."""

    value = record.get(field_name, [])

    if isinstance(value, list):
        text = " ".join(
            str(item)
            for item in value
            if item is not None
        )

    elif isinstance(value, str):
        text = value

    else:
        text = ""

    return clean_text(text)


# ============================================================
# STABLE PASSAGE ID
# ============================================================

def generate_passage_id(
    label_id,
    field_name,
    sentence_index,
    sentence
):
    """Generate a deterministic passage identifier."""

    raw_identifier = (
        f"{label_id}|"
        f"{field_name}|"
        f"{sentence_index}|"
        f"{sentence}"
    )

    digest = hashlib.sha256(
        raw_identifier.encode("utf-8")
    ).hexdigest()[:16]

    return f"passage:{digest}"


# ============================================================
# PASSAGE PROCESSING
# ============================================================

def process_records(records):

    passages = []

    field_counts = Counter()
    empty_fields = Counter()

    records_with_text = set()

    for record_index, record in enumerate(records):

        label_id = str(
            record.get("id") or f"missing_id_{record_index}"
        )

        openfda = record.get("openfda", {})

        brand_names = openfda.get("brand_name", [])
        generic_names = openfda.get("generic_name", [])
        manufacturers = openfda.get("manufacturer_name", [])

        for field_name in TEXT_FIELDS:

            original_text = get_field_text(
                record,
                field_name
            )

            if not original_text:
                empty_fields[field_name] += 1
                continue

            records_with_text.add(label_id)

            sentences = split_sentences(original_text)

            for sentence_index, sentence in enumerate(sentences):

                passage_id = generate_passage_id(
                    label_id,
                    field_name,
                    sentence_index,
                    sentence
                )

                passage = {
                    "passage_id": passage_id,
                    "source_label_id": label_id,
                    "source_field": field_name,
                    "sentence_index": sentence_index,
                    "brand_names": brand_names,
                    "generic_names": generic_names,
                    "manufacturers": manufacturers,
                    "passage_text": sentence,
                    "original_source_text": original_text
                }

                passages.append(passage)

                field_counts[field_name] += 1

    return passages, field_counts, empty_fields, records_with_text


# ============================================================
# MAIN
# ============================================================


def main():
    print("=" * 60)
    print("TASK 2 - PASSAGE PROCESSOR")
    print("=" * 60)

    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {INPUT_FILE}")

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    # Extract FDA records from the JSON structure
    if isinstance(data, dict) and isinstance(data.get("results"), list):
        records = data["results"]
    elif isinstance(data, list):
        records = data
    else:
        raise ValueError(
            "Unexpected JSON structure. Expected a list "
            "or a dictionary containing a 'results' list."
        )

    print("\n========== INPUT DATA ==========")
    print("Total FDA records:", len(records))

    passages, field_counts, empty_fields, records_with_text = (
        process_records(records)
    )

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(passages, file, indent=4, ensure_ascii=False)

    report = {
        "input_file": str(INPUT_FILE),
        "total_source_records": len(records),
        "records_with_text": len(records_with_text),
        "total_passages": len(passages),
        "passages_by_field": dict(field_counts),
        "empty_records_by_field": dict(empty_fields),
        "unique_passage_ids": len(
            {p["passage_id"] for p in passages}
        ),
        "duplicate_passage_ids": (
                len(passages) -
                len({p["passage_id"] for p in passages})
        )
    }

    with open(REPORT_FILE, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    print("\n========== PROCESSING RESULTS ==========")
    print("Source records:", len(records))
    print("Records with text:", len(records_with_text))
    print("Total passages:", len(passages))

    print("\nPassages by field:")
    for field, count in field_counts.items():
        print(f"{field}: {count}")

    print("\nEmpty fields:")
    for field, count in empty_fields.items():
        print(f"{field}: {count}")

    print("\nUnique passage IDs:", report["unique_passage_ids"])
    print("Duplicate passage IDs:", report["duplicate_passage_ids"])

    print("\nOutput:", OUTPUT_FILE)
    print("Report:", REPORT_FILE)

    print("\nSUCCESS: Passage processing completed.")


if __name__ == "__main__":
    main()

if __name__ == "__main__":
    main()

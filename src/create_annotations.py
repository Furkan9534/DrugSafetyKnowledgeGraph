import csv
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_DIR / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

annotations = [
    # IBUPROFEN - TREATS
    {
        "source_label_id": "5e595111-8477-4ec7-8d32-a0aeabc04e1a",
        "drug": "IBUPROFEN",
        "manufacturer": "Aurobindo Pharma Limited",
        "relation": "TREATS",
        "target": "Rheumatoid arthritis",
        "target_type": "Disease",
        "source_field": "indications_and_usage",
        "evidence": "indicated for relief of the signs and symptoms of rheumatoid arthritis"
    },
    {
        "source_label_id": "5e595111-8477-4ec7-8d32-a0aeabc04e1a",
        "drug": "IBUPROFEN",
        "manufacturer": "Aurobindo Pharma Limited",
        "relation": "TREATS",
        "target": "Osteoarthritis",
        "target_type": "Disease",
        "source_field": "indications_and_usage",
        "evidence": "indicated for relief of the signs and symptoms of rheumatoid arthritis and osteoarthritis"
    },
    {
        "source_label_id": "5e595111-8477-4ec7-8d32-a0aeabc04e1a",
        "drug": "IBUPROFEN",
        "manufacturer": "Aurobindo Pharma Limited",
        "relation": "TREATS",
        "target": "Primary dysmenorrhea",
        "target_type": "Disease",
        "source_field": "indications_and_usage",
        "evidence": "indicated for the treatment of primary dysmenorrhea"
    },

    # IBUPROFEN - CAUSES
    {
        "source_label_id": "5e595111-8477-4ec7-8d32-a0aeabc04e1a",
        "drug": "IBUPROFEN",
        "manufacturer": "Aurobindo Pharma Limited",
        "relation": "CAUSES",
        "target": "Nausea",
        "target_type": "SideEffect",
        "source_field": "adverse_reactions",
        "evidence": "Nausea"
    },
    {
        "source_label_id": "5e595111-8477-4ec7-8d32-a0aeabc04e1a",
        "drug": "IBUPROFEN",
        "manufacturer": "Aurobindo Pharma Limited",
        "relation": "CAUSES",
        "target": "Epigastric pain",
        "target_type": "SideEffect",
        "source_field": "adverse_reactions",
        "evidence": "epigastric pain"
    },
    {
        "source_label_id": "5e595111-8477-4ec7-8d32-a0aeabc04e1a",
        "drug": "IBUPROFEN",
        "manufacturer": "Aurobindo Pharma Limited",
        "relation": "CAUSES",
        "target": "Heartburn",
        "target_type": "SideEffect",
        "source_field": "adverse_reactions",
        "evidence": "heartburn"
    },
    {
        "source_label_id": "5e595111-8477-4ec7-8d32-a0aeabc04e1a",
        "drug": "IBUPROFEN",
        "manufacturer": "Aurobindo Pharma Limited",
        "relation": "CAUSES",
        "target": "Diarrhea",
        "target_type": "SideEffect",
        "source_field": "adverse_reactions",
        "evidence": "diarrhea"
    },

    # NAPROXEN - TREATS
    {
        "source_label_id": "8c45ef1f-f708-485b-bc20-60aa87ce6289",
        "drug": "NAPROXEN",
        "manufacturer": "A-S Medication Solutions",
        "relation": "TREATS",
        "target": "Rheumatoid arthritis",
        "target_type": "Disease",
        "source_field": "indications_and_usage",
        "evidence": "rheumatoid arthritis"
    },
    {
        "source_label_id": "8c45ef1f-f708-485b-bc20-60aa87ce6289",
        "drug": "NAPROXEN",
        "manufacturer": "A-S Medication Solutions",
        "relation": "TREATS",
        "target": "Osteoarthritis",
        "target_type": "Disease",
        "source_field": "indications_and_usage",
        "evidence": "osteoarthritis"
    },
    {
        "source_label_id": "8c45ef1f-f708-485b-bc20-60aa87ce6289",
        "drug": "NAPROXEN",
        "manufacturer": "A-S Medication Solutions",
        "relation": "TREATS",
        "target": "Ankylosing spondylitis",
        "target_type": "Disease",
        "source_field": "indications_and_usage",
        "evidence": "ankylosing spondylitis"
    },
    {
        "source_label_id": "8c45ef1f-f708-485b-bc20-60aa87ce6289",
        "drug": "NAPROXEN",
        "manufacturer": "A-S Medication Solutions",
        "relation": "TREATS",
        "target": "Polyarticular juvenile idiopathic arthritis",
        "target_type": "Disease",
        "source_field": "indications_and_usage",
        "evidence": "Polyarticular Juvenile Idiopathic Arthritis"
    },
    {
        "source_label_id": "8c45ef1f-f708-485b-bc20-60aa87ce6289",
        "drug": "NAPROXEN",
        "manufacturer": "A-S Medication Solutions",
        "relation": "TREATS",
        "target": "Acute gout",
        "target_type": "Disease",
        "source_field": "indications_and_usage",
        "evidence": "acute gout"
    },

    # NAPROXEN - CAUSES
    {
        "source_label_id": "8c45ef1f-f708-485b-bc20-60aa87ce6289",
        "drug": "NAPROXEN",
        "manufacturer": "A-S Medication Solutions",
        "relation": "CAUSES",
        "target": "Dyspepsia",
        "target_type": "SideEffect",
        "source_field": "adverse_reactions",
        "evidence": "Most common adverse reactions to naproxen were dyspepsia"
    },
    {
        "source_label_id": "8c45ef1f-f708-485b-bc20-60aa87ce6289",
        "drug": "NAPROXEN",
        "manufacturer": "A-S Medication Solutions",
        "relation": "CAUSES",
        "target": "Abdominal pain",
        "target_type": "SideEffect",
        "source_field": "adverse_reactions",
        "evidence": "abdominal pain"
    },
    {
        "source_label_id": "8c45ef1f-f708-485b-bc20-60aa87ce6289",
        "drug": "NAPROXEN",
        "manufacturer": "A-S Medication Solutions",
        "relation": "CAUSES",
        "target": "Nausea",
        "target_type": "SideEffect",
        "source_field": "adverse_reactions",
        "evidence": "nausea"
    },
    {
        "source_label_id": "8c45ef1f-f708-485b-bc20-60aa87ce6289",
        "drug": "NAPROXEN",
        "manufacturer": "A-S Medication Solutions",
        "relation": "CAUSES",
        "target": "Headache",
        "target_type": "SideEffect",
        "source_field": "adverse_reactions",
        "evidence": "headache"
    },
    {
        "source_label_id": "8c45ef1f-f708-485b-bc20-60aa87ce6289",
        "drug": "NAPROXEN",
        "manufacturer": "A-S Medication Solutions",
        "relation": "CAUSES",
        "target": "Rash",
        "target_type": "SideEffect",
        "source_field": "adverse_reactions",
        "evidence": "rash"
    },
    {
        "source_label_id": "8c45ef1f-f708-485b-bc20-60aa87ce6289",
        "drug": "NAPROXEN",
        "manufacturer": "A-S Medication Solutions",
        "relation": "CAUSES",
        "target": "Edema",
        "target_type": "SideEffect",
        "source_field": "adverse_reactions",
        "evidence": "edema"
    },

    # DICLOFENAC - TREATS
    {
        "source_label_id": "9f0592a4-9652-4315-8f56-0774af4c5fb5",
        "drug": "DICLOFENAC SODIUM",
        "manufacturer": "Alembic Pharmaceuticals Inc.",
        "relation": "TREATS",
        "target": "Osteoarthritis of the knee",
        "target_type": "Disease",
        "source_field": "indications_and_usage",
        "evidence": "treatment of the pain of osteoarthritis of the knee(s)"
    },

    # DICLOFENAC - CAUSES
    {
        "source_label_id": "9f0592a4-9652-4315-8f56-0774af4c5fb5",
        "drug": "DICLOFENAC SODIUM",
        "manufacturer": "Alembic Pharmaceuticals Inc.",
        "relation": "CAUSES",
        "target": "Application site dryness",
        "target_type": "SideEffect",
        "source_field": "adverse_reactions",
        "evidence": "dryness (22%)"
    },
    {
        "source_label_id": "9f0592a4-9652-4315-8f56-0774af4c5fb5",
        "drug": "DICLOFENAC SODIUM",
        "manufacturer": "Alembic Pharmaceuticals Inc.",
        "relation": "CAUSES",
        "target": "Application site exfoliation",
        "target_type": "SideEffect",
        "source_field": "adverse_reactions",
        "evidence": "exfoliation (7%)"
    },
    {
        "source_label_id": "9f0592a4-9652-4315-8f56-0774af4c5fb5",
        "drug": "DICLOFENAC SODIUM",
        "manufacturer": "Alembic Pharmaceuticals Inc.",
        "relation": "CAUSES",
        "target": "Application site erythema",
        "target_type": "SideEffect",
        "source_field": "adverse_reactions",
        "evidence": "erythema (4%)"
    },
    {
        "source_label_id": "9f0592a4-9652-4315-8f56-0774af4c5fb5",
        "drug": "DICLOFENAC SODIUM",
        "manufacturer": "Alembic Pharmaceuticals Inc.",
        "relation": "CAUSES",
        "target": "Application site pruritus",
        "target_type": "SideEffect",
        "source_field": "adverse_reactions",
        "evidence": "pruritus (2%)"
    },
    {
        "source_label_id": "9f0592a4-9652-4315-8f56-0774af4c5fb5",
        "drug": "DICLOFENAC SODIUM",
        "manufacturer": "Alembic Pharmaceuticals Inc.",
        "relation": "CAUSES",
        "target": "Application site rash",
        "target_type": "SideEffect",
        "source_field": "adverse_reactions",
        "evidence": "rash (2%)"
    }
]

output_file = OUTPUT_DIR / "manual_annotations.csv"

with open(output_file, "w", newline="", encoding="utf-8-sig") as file:
    writer = csv.DictWriter(file, fieldnames=annotations[0].keys())
    writer.writeheader()
    writer.writerows(annotations)

print("Manual annotations created successfully!")
print("Total annotations:", len(annotations))
print("TREATS relations:", sum(a["relation"] == "TREATS" for a in annotations))
print("CAUSES relations:", sum(a["relation"] == "CAUSES" for a in annotations))
print("Saved to:", output_file)
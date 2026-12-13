
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data" / "processed" / "task2_evaluation_gold_annotations.csv"

df = pd.read_csv(CSV_PATH)

batch_ids = [f"EV-{i:03d}" for i in range(41, 51)]

# Güvenlik kontrolü: Her passage henüz PENDING olmalı.
for evaluation_id in batch_ids:
    rows = df[df["evaluation_id"] == evaluation_id]

    if len(rows) != 1 or rows.iloc[0]["annotation_status"] != "PENDING":
        raise ValueError(
            f"{evaluation_id} beklenen PENDING durumunda değil. "
            "Dosyada değişiklik yapılmadı."
        )

annotations = []

def add(
    evaluation_id,
    status,
    relation="",
    target_type="",
    target="",
    evidence="",
    notes=""
):
    source = df[df["evaluation_id"] == evaluation_id].iloc[0]

    annotations.append({
        "evaluation_id": evaluation_id,
        "passage_id": source["passage_id"],
        "source_label_id": source["source_label_id"],
        "source_field": source["source_field"],
        "drug": source["drug"],
        "passage_text": source["passage_text"],
        "annotation_status": status,
        "relation": relation,
        "target_type": target_type,
        "target": target,
        "evidence": evidence,
        "reviewer_notes": notes
    })


# EV-041: Trial duration statistics; no specific relation.
add(
    "EV-041", "NO_RELATION",
    evidence="these percentages do not capture cumulative rates of occurrence",
    notes="Statistical limitation; no specific entity or relation."
)

# EV-042: Naproxen indications.
ev042 = [
    ("Disease", "Rheumatoid arthritis"),
    ("Disease", "Osteoarthritis"),
    ("Disease", "Ankylosing spondylitis"),
    ("Disease", "Polyarticular juvenile idiopathic arthritis"),
    ("Disease", "Tendonitis"),
    ("Disease", "Bursitis"),
    ("Disease", "Acute gout"),
    ("Symptom", "Pain"),
    ("Disease", "Primary dysmenorrhea"),
]

for target_type, target in ev042:
    add(
        "EV-042", "ANNOTATED", "TREATS",
        target_type, target,
        evidence=f"indicated for: the relief of the signs and symptoms of: {target}",
        notes="Indication explicitly listed in the passage."
    )

# EV-043: Generic statement without named adverse effects.
add(
    "EV-043", "NO_RELATION",
    evidence="additional adverse experiences reported in <1% of patients",
    notes="Generic introductory statement; no specific adverse effect named."
)

# EV-044: Naproxen sodium OTC indications.
ev044 = [
    ("Symptom", "Minor aches and pains"),
    ("Symptom", "Minor pain of arthritis"),
    ("Symptom", "Muscular aches"),
    ("Symptom", "Backache"),
    ("Symptom", "Menstrual cramps"),
    ("Symptom", "Headache"),
    ("Symptom", "Toothache"),
    ("Disease", "Common cold"),
    ("Symptom", "Fever"),
]

for target_type, target in ev044:
    add(
        "EV-044", "ANNOTATED", "TREATS",
        target_type, target,
        evidence=f"temporarily relieves minor aches and pains due to: {target}"
        if target != "Fever"
        else "temporarily reduces fever",
        notes="OTC indication explicitly listed in the passage."
    )

# EV-045: Diclofenac topical solution.
add(
    "EV-045", "ANNOTATED", "TREATS",
    "Disease", "Osteoarthritis of the knee",
    evidence="indicated for the treatment of the pain of osteoarthritis of the knee(s)",
    notes="Indication concerns knee osteoarthritis."
)

# EV-046: Animal-study adverse outcomes.
add(
    "EV-046", "ANNOTATED", "CAUSES",
    "SideEffect", "Delayed parturition",
    evidence="NSAIDs, including diclofenac, inhibit prostaglandin synthesis, cause delayed parturition",
    notes="Animal-study finding; do not interpret as established human clinical evidence."
)

add(
    "EV-046", "ANNOTATED", "CAUSES",
    "SideEffect", "Stillbirth",
    evidence="increase the incidence of stillbirth",
    notes="Animal-study finding; do not interpret as established human clinical evidence."
)

# EV-047: Usage instruction, not a drug-disease relation.
add(
    "EV-047", "NO_RELATION",
    evidence="If no pain relief in 7 days, stop use.",
    notes="Usage instruction; no extractable relation in the current ontology."
)

# EV-048: General description of reactions without named effects.
add(
    "EV-048", "NO_RELATION",
    evidence="The majority of these reactions were mild to moderate in severity",
    notes="No specific adverse reaction is identified in this passage."
)

# EV-049: Diclofenac indication.
add(
    "EV-049", "ANNOTATED", "TREATS",
    "Disease", "Osteoarthritis of the knee",
    evidence="indicated for the treatment of signs and symptoms of osteoarthritis of the knee(s)",
    notes="Indication explicitly stated."
)

# EV-050: Exposure and study-duration statistics.
add(
    "EV-050", "NO_RELATION",
    evidence="exposure to diclofenac sodium topical solution 1.5%",
    notes="Study population and exposure description; no specific relation."
)

new_df = pd.DataFrame(annotations)

# Replace only the ten PENDING placeholder rows.
df = df[~df["evaluation_id"].isin(batch_ids)].copy()

result = pd.concat([df, new_df], ignore_index=True)

# Final safety checks.
if result["evaluation_id"].nunique() != 50:
    raise ValueError("Expected exactly 50 unique evaluation IDs.")

if result["evaluation_id"].isin(batch_ids).sum() != len(new_df):
    raise ValueError("Unexpected number of rows in the final batch.")

if result["annotation_status"].eq("PENDING").any():
    pending = result.loc[
        result["annotation_status"] == "PENDING",
        "evaluation_id"
    ].unique().tolist()
    print("WARNING: Pending passages remain:", pending)

result.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")

print("Annotated passages:", len(batch_ids))
print("New annotation rows:", len(new_df))
print("CSV annotation rows:", len(result))
print("Unique evaluation IDs:", result["evaluation_id"].nunique())
print("Updated:", CSV_PATH)
print("SUCCESS")

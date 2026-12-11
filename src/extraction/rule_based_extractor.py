
import json
import re
from pathlib import Path
from collections import Counter, defaultdict

PROJECT_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_DIR / "data" / "processed" / "task2_passages.json"
)

OUTPUT_FILE = (
    PROJECT_DIR / "data" / "processed"
    / "task2_rule_based_candidates.json"
)

REPORT_FILE = (
    PROJECT_DIR / "data" / "processed"
    / "task2_rule_based_report.json"
)


# ---------------------------------------------------------
# 1. INITIAL MEDICAL CONCEPT LEXICONS
# ---------------------------------------------------------

CONDITION_TERMS = [
    "rheumatoid arthritis",
    "osteoarthritis",
    "primary dysmenorrhea",
    "mild to moderate pain",
    "acute pain",
    "chronic pain",
    "fever",
]

ADVERSE_REACTION_TERMS = [
    "nausea",
    "epigastric pain",
    "heartburn",
    "diarrhea",
    "dyspepsia",
    "abdominal pain",
    "headache",
    "rash",
    "edema",
    "vomiting",
    "constipation",
    "dizziness",
    "gastrointestinal bleeding",
    "ulceration",
]


# ---------------------------------------------------------
# 2. EXTRACTION RULES
# ---------------------------------------------------------

INDICATION_TRIGGERS = [
    r"\bindicated for\b",
    r"\bindicated in\b",
    r"\bfor the treatment of\b",
    r"\btreatment of\b",
    r"\bmanagement of\b",
    r"\brelief of\b",
]

INTERACTION_TRIGGERS = [
    r"\bconcomitant use\b",
    r"\bconcomitant administration\b",
    r"\bcoadministration\b",
    r"\bconcurrently\b",
    r"\bconcurrent use\b",
    r"\bdrug interaction\b",
    r"\binteract(?:s|ed|ing)? with\b",
    r"\bsynergistic effect\b",
    r"\bmay increase\b",
    r"\bincreases the\b",
    r"\bmay decrease\b",
    r"\bshould not be used with\b",
    r"\bavoid use with\b",
    r"\badministered with\b",
]


# Additional known drug names that may appear in FDA text
# even if they are not among the 300 selected labels.
ADDITIONAL_DRUG_NAMES = [
    "aspirin",
    "warfarin",
    "indomethacin",
    "lithium",
    "methotrexate",
    "digoxin",
    "furosemide",
    "ibuprofen",
    "naproxen",
    "ketoprofen",
    "diclofenac",
    "celecoxib",
    "acetaminophen",
    "prednisone",

]


# ---------------------------------------------------------
# 3. TEXT UTILITIES
# ---------------------------------------------------------

def normalize_text(text):
    return re.sub(r"\s+", " ", str(text)).strip().lower()


def contains_any_pattern(text, patterns):
    return any(
        re.search(pattern, text, flags=re.IGNORECASE)
        for pattern in patterns
    )


def find_lexicon_matches(text, terms):
    matches = []

    for term in terms:
        pattern = r"(?<!\w)" + re.escape(term) + r"(?!\w)"

        if re.search(pattern, text, flags=re.IGNORECASE):
            matches.append(term)

    return matches


# ---------------------------------------------------------
# 4. DRUG LEXICON
# ---------------------------------------------------------

def build_drug_lexicon(passages):
    """
    Maps drug aliases to canonical generic names.

    Example:
        ibuprofen -> IBUPROFEN
        naproxen  -> NAPROXEN
    """

    alias_to_canonical = {}

    for passage in passages:
        generic_names = passage.get("generic_names") or []
        brand_names = passage.get("brand_names") or []

        canonical = (
            str(generic_names[0]).strip()
            if generic_names
            else None
        )

        if not canonical:
            continue

        canonical = canonical.upper()

        for name in generic_names + brand_names:
            alias = normalize_text(name)

            if alias:
                alias_to_canonical[alias] = canonical

    for name in ADDITIONAL_DRUG_NAMES:
        alias = normalize_text(name)

        if alias and alias not in alias_to_canonical:
            alias_to_canonical[alias] = name.upper()

    return alias_to_canonical


def find_drug_mentions(text, drug_lexicon):
    found = {}

    for alias, canonical in drug_lexicon.items():
        pattern = r"(?<!\w)" + re.escape(alias) + r"(?!\w)"

        if re.search(pattern, text, flags=re.IGNORECASE):
            found[canonical] = alias

    return found


# ---------------------------------------------------------
# 5. CANDIDATE CREATION
# ---------------------------------------------------------

def create_candidate(
    passage,
    relation,
    object_name,
    rule_id,
    entity_type
):
    generic_names = passage.get("generic_names") or []

    if not generic_names:
        return None

    subject = str(generic_names[0]).strip().upper()

    return {
        "candidate_id": None,
        "subject": subject,
        "subject_type": "Drug",
        "relation": relation,
        "object": object_name,
        "object_type": entity_type,
        "source_field": passage["source_field"],
        "source_label_id": passage["source_label_id"],
        "passage_id": passage["passage_id"],
        "evidence": passage["passage_text"],
        "rule_id": rule_id,
        "review_status": "PENDING"
    }


# ---------------------------------------------------------
# 6. FIELD-SPECIFIC EXTRACTION
# ---------------------------------------------------------

def extract_indications(passage):
    text = normalize_text(passage["passage_text"])

    if not contains_any_pattern(text, INDICATION_TRIGGERS):
        return []

    matches = find_lexicon_matches(text, CONDITION_TERMS)

    candidates = []

    for condition in matches:
        candidate = create_candidate(
            passage=passage,
            relation="TREATS",
            object_name=condition,
            rule_id="RB_INDICATION_001",
            entity_type="Condition"
        )

        if candidate:
            candidates.append(candidate)

    return candidates


def extract_adverse_reactions(passage):
    text = normalize_text(passage["passage_text"])

    matches = find_lexicon_matches(
        text,
        ADVERSE_REACTION_TERMS
    )

    candidates = []

    for reaction in matches:
        candidate = create_candidate(
            passage=passage,
            relation="CAUSES",
            object_name=reaction,
            rule_id="RB_ADVERSE_001",
            entity_type="SideEffect"
        )

        if candidate:
            candidates.append(candidate)

    return candidates


def extract_drug_interactions(passage, drug_lexicon):
    text = normalize_text(passage["passage_text"])

    if not contains_any_pattern(text, INTERACTION_TRIGGERS):
        return []

    generic_names = passage.get("generic_names") or []

    if not generic_names:
        return []

    source_drug = str(generic_names[0]).strip().upper()

    mentioned_drugs = find_drug_mentions(
        text,
        drug_lexicon
    )

    candidates = []

    for mentioned_drug in mentioned_drugs:
        if mentioned_drug == source_drug:
            continue

        candidate = create_candidate(
            passage=passage,
            relation="INTERACTS_WITH",
            object_name=mentioned_drug,
            rule_id="RB_INTERACTION_001",
            entity_type="Drug"
        )

        if candidate:
            candidates.append(candidate)

    return candidates


# ---------------------------------------------------------
# 7. MAIN EXTRACTION PIPELINE
# ---------------------------------------------------------

def run_extraction(passages):
    drug_lexicon = build_drug_lexicon(passages)

    candidates = []

    for passage in passages:
        field = passage["source_field"]

        if field == "indications_and_usage":
            extracted = extract_indications(passage)

        elif field == "adverse_reactions":
            extracted = extract_adverse_reactions(passage)

        elif field == "drug_interactions":
            extracted = extract_drug_interactions(
                passage,
                drug_lexicon
            )

        else:
            extracted = []

        candidates.extend(extracted)

    # Remove duplicate candidates while preserving evidence records.
    unique_candidates = []
    seen = set()

    for candidate in candidates:
        key = (
            candidate["subject"],
            candidate["relation"],
            candidate["object"],
            candidate["passage_id"]
        )

        if key not in seen:
            seen.add(key)
            unique_candidates.append(candidate)

    for index, candidate in enumerate(unique_candidates, start=1):
        candidate["candidate_id"] = f"RB-{index:06d}"

    return unique_candidates, drug_lexicon


# ---------------------------------------------------------
# 8. REPORT
# ---------------------------------------------------------

def main():
    print("=" * 65)
    print("TASK 2 - RULE-BASED EXTRACTION")
    print("=" * 65)

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Passage file not found: {INPUT_FILE}"
        )

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        passages = json.load(file)

    candidates, drug_lexicon = run_extraction(passages)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            candidates,
            file,
            indent=4,
            ensure_ascii=False
        )

    relation_counts = Counter(
        candidate["relation"]
        for candidate in candidates
    )

    field_counts = Counter(
        candidate["source_field"]
        for candidate in candidates
    )

    report = {
        "total_passages": len(passages),
        "total_drug_aliases": len(drug_lexicon),
        "total_candidates": len(candidates),
        "candidates_by_relation": dict(relation_counts),
        "candidates_by_field": dict(field_counts),
        "unique_candidate_ids": len({
            candidate["candidate_id"]
            for candidate in candidates
        }),
        "evaluation_status": "NOT_EVALUATED",
        "review_status": "PENDING"
    }

    with open(REPORT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n========== EXTRACTION RESULTS ==========")
    print("Total passages:", len(passages))
    print("Drug aliases:", len(drug_lexicon))
    print("Total candidates:", len(candidates))

    print("\nCandidates by relation:")
    for relation, count in relation_counts.items():
        print(f"{relation}: {count}")

    print("\nCandidates by source field:")
    for field, count in field_counts.items():
        print(f"{field}: {count}")

    print("\nOutput:", OUTPUT_FILE)
    print("Report:", REPORT_FILE)

    print("\nSUCCESS: Rule-based extraction completed.")


if __name__ == "__main__":
    main()

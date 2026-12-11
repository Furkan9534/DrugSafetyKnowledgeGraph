
import json
import re
from pathlib import Path
from collections import Counter, defaultdict


PROJECT_DIR = Path(__file__).resolve().parents[2]

PASSAGES_FILE = (
    PROJECT_DIR / "data" / "processed" / "task2_passages.json"
)

NORMALIZATION_FILE = (
    PROJECT_DIR / "data" / "processed"
    / "task2_normalization_audit.json"
)

OUTPUT_FILE = (
    PROJECT_DIR / "data" / "processed"
    / "task2_rule_based_candidates_v2.json"
)

REPORT_FILE = (
    PROJECT_DIR / "data" / "processed"
    / "task2_rule_based_report_v2.json"
)


# ---------------------------------------------------------
# 1. MEDICAL CONCEPT LEXICONS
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

MANUAL_REVIEW_GENERIC_NAMES = {
    "BAYER ASPIRIN EXTRA STRENGTH",
    "DICLOFENAC SODIUM, KINESIOLOGY TAPE",
    (
        "HYDROCORTISONE, BACITRACIN ZINC, "
        "NEOMYCIN SULFATE, POLYMYXIN B SULFATE, IBUPROFEN"
    ),
}


# ---------------------------------------------------------
# 3. TEXT UTILITIES
# ---------------------------------------------------------

def normalize_text(text):
    return re.sub(r"\s+", " ", str(text)).strip().lower()


def normalize_name(name):
    return str(name).strip().upper()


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
# 4. NORMALIZATION DATA
# ---------------------------------------------------------

def load_normalization_data():
    with open(
        NORMALIZATION_FILE,
        "r",
        encoding="utf-8"
    ) as file:
        data = json.load(file)

    # Raw generic name -> canonical ingredient set
    generic_mapping = {}

    # Drug alias -> canonical ingredient set
    alias_mapping = defaultdict(set)

    # Alias -> normalization status
    alias_status = defaultdict(set)

    for item in data["results"]:
        ingredients = tuple(
            sorted(item.get("canonical_ingredients", []))
        )

        product_name = normalize_text(item["product_name"])
        status = item.get("status", "REVIEW_REQUIRED")

        if product_name and ingredients:
            alias_mapping[product_name].add(ingredients)
            alias_status[product_name].add(status)

        for generic_name in item.get("generic_names", []):
            key = normalize_name(generic_name)

            if key not in generic_mapping:
                generic_mapping[key] = set()

            generic_mapping[key].add(ingredients)

            alias = normalize_text(generic_name)

            if alias and ingredients:
                alias_mapping[alias].add(ingredients)

                # Only explicitly identified generic names
                # receive this manual review status.
                if key in MANUAL_REVIEW_GENERIC_NAMES:
                    alias_status[alias].add("REVIEW_REQUIRED")
                else:
                    alias_status[alias].add("MAPPED")

    # Additional drug names not necessarily represented
    # among the selected FDA labels.
    for name in ADDITIONAL_DRUG_NAMES:
        alias = normalize_text(name)
        canonical = name.upper()

        if alias not in alias_mapping:
            alias_mapping[alias].add((canonical,))
            alias_status[alias].add("EXTERNAL_ALIAS")

    # Detect ambiguous aliases.
    conflicting_aliases = {
        alias
        for alias, mappings in alias_mapping.items()
        if len(mappings) > 1
    }

    # Do not use ambiguous aliases for extraction.
    for alias in conflicting_aliases:
        alias_mapping.pop(alias, None)
        alias_status.pop(alias, None)

    return (
        generic_mapping,
        dict(alias_mapping),
        dict(alias_status),
        conflicting_aliases
    )


def get_source_ingredients(passage, generic_mapping):
    generic_names = passage.get("generic_names") or []

    ingredients = set()
    statuses = []

    for name in generic_names:
        key = normalize_name(name)
        mappings = generic_mapping.get(key)

        if not mappings:
            return set(), "UNMAPPED"

        if len(mappings) != 1:
            return set(), "CONFLICT"

        ingredients.update(next(iter(mappings)))

        if key in MANUAL_REVIEW_GENERIC_NAMES:
            statuses.append("MANUAL_REVIEW")

    status = (
        "MANUAL_REVIEW"
        if "MANUAL_REVIEW" in statuses
        else "MAPPED"
    )

    return ingredients, status


# ---------------------------------------------------------
# 5. DRUG MENTION DETECTION
# ---------------------------------------------------------

def build_drug_pattern(alias_mapping):
    aliases = sorted(
        alias_mapping.keys(),
        key=len,
        reverse=True
    )

    if not aliases:
        return None

    alternatives = "|".join(
        re.escape(alias)
        for alias in aliases
    )

    return re.compile(
        r"(?<!\w)(?:" + alternatives + r")(?!\w)",
        flags=re.IGNORECASE
    )


def find_drug_mentions(text, alias_mapping, alias_status, pattern):
    if pattern is None:
        return []

    mentions = []

    for match in pattern.finditer(text):
        alias = normalize_text(match.group(0))

        ingredients = alias_mapping.get(alias)

        if not ingredients:
            continue

        canonical_ingredients = next(iter(ingredients))

        statuses = alias_status.get(alias, {"MAPPED"})

        status = (
            "MANUAL_REVIEW"
            if "REVIEW_REQUIRED" in statuses
            else "MAPPED"
        )

        mentions.append({
            "alias": alias,
            "canonical_ingredients": list(canonical_ingredients),
            "normalization_status": status,
            "start": match.start(),
            "end": match.end()
        })

    return mentions


# ---------------------------------------------------------
# 6. CANDIDATE CREATION
# ---------------------------------------------------------

def create_candidate(
    passage,
    subject,
    relation,
    object_name,
    entity_type,
    rule_id,
    source_ingredients,
    normalization_status,
    matched_alias=None,
    target_normalization_status=None
):
    generic_names = passage.get("generic_names") or []

    review_required = (
        normalization_status == "MANUAL_REVIEW"
        or target_normalization_status == "MANUAL_REVIEW"
    )

    return {
        "candidate_id": None,

        "subject": subject,
        "subject_type": "Drug",

        "subject_original_generic_names": generic_names,
        "subject_canonical_ingredients": sorted(source_ingredients),

        "relation": relation,

        "object": object_name,
        "object_type": entity_type,

        "matched_drug_alias": matched_alias,
        "target_normalization_status": target_normalization_status,

        "source_field": passage["source_field"],
        "source_label_id": passage["source_label_id"],
        "passage_id": passage["passage_id"],
        "evidence": passage["passage_text"],

        "rule_id": rule_id,

        "normalization_status": normalization_status,

        "review_status": (
            "MANUAL_REVIEW"
            if review_required
            else "PENDING"
        )
    }


# ---------------------------------------------------------
# 7. INDICATION EXTRACTION
# ---------------------------------------------------------

def extract_indications(passage, generic_mapping):
    text = normalize_text(passage["passage_text"])

    if not contains_any_pattern(text, INDICATION_TRIGGERS):
        return []

    source_ingredients, status = get_source_ingredients(
        passage,
        generic_mapping
    )

    if not source_ingredients:
        return []

    matches = find_lexicon_matches(text, CONDITION_TERMS)

    candidates = []

    for ingredient in sorted(source_ingredients):
        for condition in matches:
            candidate = create_candidate(
                passage=passage,
                subject=ingredient,
                relation="TREATS",
                object_name=condition,
                entity_type="Condition",
                rule_id="RB_INDICATION_002",
                source_ingredients=source_ingredients,
                normalization_status=status
            )

            candidates.append(candidate)

    return candidates


# ---------------------------------------------------------
# 8. ADVERSE REACTION EXTRACTION
# ---------------------------------------------------------

def extract_adverse_reactions(passage, generic_mapping):
    text = normalize_text(passage["passage_text"])

    source_ingredients, status = get_source_ingredients(
        passage,
        generic_mapping
    )

    if not source_ingredients:
        return []

    matches = find_lexicon_matches(
        text,
        ADVERSE_REACTION_TERMS
    )

    candidates = []

    for ingredient in sorted(source_ingredients):
        for reaction in matches:
            candidate = create_candidate(
                passage=passage,
                subject=ingredient,
                relation="CAUSES",
                object_name=reaction,
                entity_type="SideEffect",
                rule_id="RB_ADVERSE_002",
                source_ingredients=source_ingredients,
                normalization_status=status
            )

            candidate["relation_semantics"] = (
                "Reported adverse reaction in FDA labeling; "
                "not proof of causality."
            )

            candidates.append(candidate)

    return candidates


# ---------------------------------------------------------
# 9. DRUG INTERACTION EXTRACTION
# ---------------------------------------------------------

def extract_drug_interactions(
    passage,
    generic_mapping,
    alias_mapping,
    alias_status,
    drug_pattern
):
    text = normalize_text(passage["passage_text"])

    if not contains_any_pattern(text, INTERACTION_TRIGGERS):
        return [], 0

    source_ingredients, source_status = get_source_ingredients(
        passage,
        generic_mapping
    )

    if not source_ingredients:
        return [], 0

    mentions = find_drug_mentions(
        text,
        alias_mapping,
        alias_status,
        drug_pattern
    )

    candidates = []
    filtered_self_mentions = 0

    for mention in mentions:
        target_ingredients = set(
            mention["canonical_ingredients"]
        )

        # If source and target share an active ingredient,
        # do not create a self-interaction candidate.
        if source_ingredients.intersection(target_ingredients):
            filtered_self_mentions += 1
            continue

        for source_ingredient in sorted(source_ingredients):
            for target_ingredient in sorted(target_ingredients):
                candidate = create_candidate(
                    passage=passage,
                    subject=source_ingredient,
                    relation="INTERACTS_WITH",
                    object_name=target_ingredient,
                    entity_type="Drug",
                    rule_id="RB_INTERACTION_002",
                    source_ingredients=source_ingredients,
                    normalization_status=source_status,
                    matched_alias=mention["alias"],
                    target_normalization_status=(
                        mention["normalization_status"]
                    )
                )

                candidates.append(candidate)

    return candidates, filtered_self_mentions


# ---------------------------------------------------------
# 10. MAIN EXTRACTION PIPELINE
# ---------------------------------------------------------

def run_extraction(passages):
    (
        generic_mapping,
        alias_mapping,
        alias_status,
        conflicting_aliases
    ) = load_normalization_data()

    drug_pattern = build_drug_pattern(alias_mapping)

    candidates = []
    filtered_self_mentions = 0

    normalization_status_counts = Counter()

    for passage in passages:
        field = passage["source_field"]

        if field == "indications_and_usage":
            extracted = extract_indications(
                passage,
                generic_mapping
            )

        elif field == "adverse_reactions":
            extracted = extract_adverse_reactions(
                passage,
                generic_mapping
            )

        elif field == "drug_interactions":
            extracted, filtered = extract_drug_interactions(
                passage,
                generic_mapping,
                alias_mapping,
                alias_status,
                drug_pattern
            )

            filtered_self_mentions += filtered

        else:
            extracted = []

        candidates.extend(extracted)

    # Remove duplicate candidates while preserving evidence.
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
        candidate["candidate_id"] = f"RB2-{index:06d}"

        normalization_status_counts[
            candidate["normalization_status"]
        ] += 1

    return (
        unique_candidates,
        alias_mapping,
        conflicting_aliases,
        filtered_self_mentions,
        normalization_status_counts
    )


# ---------------------------------------------------------
# 11. REPORT
# ---------------------------------------------------------

def main():
    print("=" * 65)
    print("TASK 2 - RULE-BASED EXTRACTION V2")
    print("=" * 65)

    if not PASSAGES_FILE.exists():
        raise FileNotFoundError(
            f"Passage file not found: {PASSAGES_FILE}"
        )

    if not NORMALIZATION_FILE.exists():
        raise FileNotFoundError(
            f"Normalization file not found: {NORMALIZATION_FILE}"
        )

    with open(PASSAGES_FILE, "r", encoding="utf-8") as file:
        passages = json.load(file)

    (
        candidates,
        drug_lexicon,
        conflicting_aliases,
        filtered_self_mentions,
        normalization_status_counts
    ) = run_extraction(passages)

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

    review_counts = Counter(
        candidate["review_status"]
        for candidate in candidates
    )

    report = {
        "total_passages": len(passages),
        "total_drug_aliases": len(drug_lexicon),
        "conflicting_aliases": sorted(conflicting_aliases),
        "total_candidates": len(candidates),
        "candidates_by_relation": dict(relation_counts),
        "candidates_by_field": dict(field_counts),
        "candidates_by_normalization_status": dict(
            normalization_status_counts
        ),
        "candidates_by_review_status": dict(review_counts),
        "filtered_self_interaction_mentions": (
            filtered_self_mentions
        ),
        "unique_candidate_ids": len({
            candidate["candidate_id"]
            for candidate in candidates
        }),
        "evaluation_status": "NOT_EVALUATED",
        "review_status": "PENDING",
        "adverse_reaction_semantics": (
            "Reported adverse reaction in FDA labeling; "
            "not proof of causality."
        )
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
    print("Conflicting aliases:", len(conflicting_aliases))
    print("Total candidates:", len(candidates))

    print("\nCandidates by relation:")
    for relation, count in relation_counts.items():
        print(f"{relation}: {count}")

    print("\nCandidates by source field:")
    for field, count in field_counts.items():
        print(f"{field}: {count}")

    print("\nCandidates by normalization status:")
    for status, count in normalization_status_counts.items():
        print(f"{status}: {count}")

    print("\nCandidates by review status:")
    for status, count in review_counts.items():
        print(f"{status}: {count}")

    print(
        "\nFiltered self-interaction mentions:",
        filtered_self_mentions
    )

    print("\nOutput:", OUTPUT_FILE)
    print("Report:", REPORT_FILE)

    print("\nSUCCESS: Rule-based extraction V2 completed.")


if __name__ == "__main__":
    main()

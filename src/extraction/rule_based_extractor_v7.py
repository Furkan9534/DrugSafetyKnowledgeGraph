
import json
import re
from pathlib import Path
from collections import Counter, defaultdict


PROJECT_DIR = Path(__file__).resolve().parents[2]

PASSAGES_FILE = (
    PROJECT_DIR / "data" / "processed"
    / "task2_passages.json"

)
print("PROJECT_DIR:", PROJECT_DIR)
print("PASSAGES_FILE:", PASSAGES_FILE)
print("PASSAGES EXISTS:", PASSAGES_FILE.exists())

NORMALIZATION_FILE = (
    PROJECT_DIR / "data" / "processed"
    / "task2_normalization_audit.json"
)

OUTPUT_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_rule_based_candidates_v7.json"
)

REPORT_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_rule_based_report_v7.json"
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

NEGATIVE_INDICATION_PATTERNS = [
    r"\bnot recommended\b",
    r"\bnot indicated\b",
    r"\bnot effective\b",
    r"\bcontraindicated\b",
    r"\bshould not be used\b",
    r"\bnot intended\b",
    r"\bnot appropriate\b",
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

DRUG_CLASS_TERMS = [
    "nsaid",
    "nsaids",
    "nonsteroidal anti-inflammatory drug",
    "nonsteroidal anti-inflammatory drugs",
    "anticoagulant",
    "anticoagulants",
    "antiplatelet agent",
    "antiplatelet agents",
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


def split_into_evidence_units(text):
    """
    Split a passage into sentence/list evidence units.
    Long table-like sections are additionally split by semicolons.
    """
    if not text:
        return []

    text = text.replace("\r\n", "\n").replace("\r", "\n")

    units = []

    # First split by lines and sentence boundaries.
    for line in text.split("\n"):
        line = line.strip()

        if not line:
            continue

        sentence_parts = re.split(
            r"(?<=[.!?])\s+(?=[A-Z0-9])",
            line
        )

        for sentence in sentence_parts:
            sentence = sentence.strip()

            if not sentence:
                continue

            # Split long table/list-like sections.
            if len(sentence) > 400 and ";" in sentence:
                sub_parts = sentence.split(";")

                for part in sub_parts:
                    part = part.strip()

                    if part:
                        units.append(part)
            else:
                units.append(sentence)

    return units


def find_term_evidence_units(text, term):
    """
    Return evidence units in which the requested term occurs.
    Matching is case-insensitive.
    """
    if not text or not term:
        return []

    evidence_units = split_into_evidence_units(text)
    matched_units = []

    pattern = re.compile(re.escape(term), re.IGNORECASE)

    for unit in evidence_units:
        if pattern.search(unit):
            matched_units.append(unit)

    return matched_units



def find_term_context(text, term, window=140):
    """
    Return a local context window around a medical term.
    """

    pattern = (
        r"(?<!\w)" + re.escape(term) + r"(?!\w)"
    )

    contexts = []

    for match in re.finditer(
        pattern,
        text,
        flags=re.IGNORECASE
    ):
        start = max(0, match.start() - window)
        end = min(len(text), match.end() + window)

        contexts.append(text[start:end])

    return contexts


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

    generic_mapping = {}
    alias_mapping = defaultdict(set)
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

            generic_mapping.setdefault(key, set())
            generic_mapping[key].add(ingredients)

            alias = normalize_text(generic_name)

            if alias and ingredients:
                alias_mapping[alias].add(ingredients)

                if key in MANUAL_REVIEW_GENERIC_NAMES:
                    alias_status[alias].add("REVIEW_REQUIRED")
                else:
                    alias_status[alias].add("MAPPED")

    for name in ADDITIONAL_DRUG_NAMES:
        alias = normalize_text(name)
        canonical = name.upper()

        if alias not in alias_mapping:
            alias_mapping[alias].add((canonical,))
            alias_status[alias].add("EXTERNAL_ALIAS")

    conflicting_aliases = {
        alias
        for alias, mappings in alias_mapping.items()
        if len(mappings) > 1
    }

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

        if not mappings or len(mappings) != 1:
            return set(), "UNMAPPED"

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
# 5. PRODUCT IDENTITY
# ---------------------------------------------------------

def create_product_identity(source_ingredients):
    ingredients = sorted(source_ingredients)

    product_id = "DP:" + "+".join(ingredients)
    product_name = " + ".join(ingredients)

    return product_id, product_name


# ---------------------------------------------------------
# 6. DRUG MENTION DETECTION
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


def find_drug_mentions(
    text,
    alias_mapping,
    alias_status,
    pattern
):
    if pattern is None:
        return []

    mentions = []
    seen = set()

    for match in pattern.finditer(text):
        alias = normalize_text(match.group(0))
        ingredients = alias_mapping.get(alias)

        if not ingredients:
            continue

        canonical_ingredients = next(iter(ingredients))

        key = (alias, canonical_ingredients)

        if key in seen:
            continue

        seen.add(key)

        statuses = alias_status.get(alias, {"MAPPED"})

        status = (
            "MANUAL_REVIEW"
            if "REVIEW_REQUIRED" in statuses
            else "MAPPED"
        )

        mentions.append({
            "alias": alias,
            "canonical_ingredients": list(
                canonical_ingredients
            ),
            "normalization_status": status,
            "start": match.start(),
            "end": match.end()
        })

    return mentions


# ---------------------------------------------------------
# 7. INDICATION EVIDENCE
# ---------------------------------------------------------

def is_negated_condition(text, condition):
    contexts = find_term_context(text, condition, window=150)

    for context in contexts:
        for pattern in NEGATIVE_INDICATION_PATTERNS:
            if re.search(
                pattern,
                context,
                flags=re.IGNORECASE
            ):
                return True

    return False


def find_attributed_component(text, source_ingredients):
    """
    Identify a component explicitly attributed by the label.

    Example:
    'The naproxen component ... is indicated for ...'
    """

    for ingredient in sorted(
        source_ingredients,
        key=len,
        reverse=True
    ):
        pattern = (
            r"\bthe\s+"
            + re.escape(ingredient.lower())
            + r"\s+component\b"
        )

        if re.search(pattern, text, flags=re.IGNORECASE):
            return ingredient

    return None


# ---------------------------------------------------------
# 8. ADVERSE REACTION EVIDENCE
# ---------------------------------------------------------

def split_adverse_evidence_units(text):
    """
    Split adverse-reaction evidence into sentence-like units.

    Periods, question marks and exclamation marks are used
    as boundaries. Decimal numbers are preserved.
    """

    if not text:
        return []

    text = re.sub(r"\s+", " ", text).strip()

    units = re.split(
        r"(?<=[.!?])\s+",
        text
    )

    return [
        unit.strip()
        for unit in units
        if unit.strip()
    ]


def classify_adverse_context(text, reaction):
    """
    V7 adverse-reaction evidence classifier.

    Evaluates only evidence units containing the reaction term.

    STRONG_CONTEXT:
        The unit contains an explicit adverse-reaction
        reporting pattern.

    WEAK_CONTEXT:
        The unit contains a warning or cross-reference heading.

    UNSPECIFIED_CONTEXT:
        No sufficiently clear reporting context is found.

    Strong context does not prove clinical causality.
    """

    if not text or not reaction:
        return "UNSPECIFIED_CONTEXT"

    evidence_units = split_adverse_evidence_units(text)

    reaction_pattern = re.compile(
        re.escape(reaction),
        re.IGNORECASE
    )

    strong_patterns = [
        # Explicit adverse reaction reporting
        r"\bmost common adverse reactions?\b",
        r"\bmost frequently reported adverse experiences?\b",
        r"\badditional adverse experiences reported\b",
        r"\badverse experiences? reported occasionally\b",
        r"\badverse reactions?\s+(?:included|include|were|are)\b",
        r"\breported adverse reactions?\b",
        r"\breported adverse experiences?\b",

        # Patient-related reporting
        r"\breported in patients\b",
        r"\bpatients\s+(?:taking|receiving|treated with)\b",

        # Direct reporting verbs
        r"\b(?:was|were)\s+reported\b",
        r"\b(?:experienced|developed|occurred|observed)\b",

        # Explicit association wording
        r"\b(?:can|may)\s+cause\b",
        r"\bassociated with\b",
        r"\b(?:probable|possible)\s+causal relationship\b",

        # Clinical trial and incidence tables
        r"\badverse events? reported during\b.*\bclinical trials\b",
        r"\breactions? occurring in\s+\d",
        r"\bincidence of reported reaction\b",
    ]

    weak_patterns = [
        r"\bsee warnings\b",
        r"\bwarnings and precautions\b",
        r"\bdiscussed in greater detail\b",
        r"\bserious skin reactions\b",
    ]

    strong_regex = [
        re.compile(pattern, re.IGNORECASE)
        for pattern in strong_patterns
    ]

    weak_regex = [
        re.compile(pattern, re.IGNORECASE)
        for pattern in weak_patterns
    ]

    strong_found = False
    weak_found = False

    for index, unit in enumerate(evidence_units):

        if not reaction_pattern.search(unit):
            continue

        context_unit = unit

        # Check whether the previous unit is a clinical-trial table heading.
        if index > 0:
            previous_unit = evidence_units[index - 1]

            table_heading_pattern = (
                r"\badverse events? reported during\b"
                r".*\bclinical trials\b"
            )

            if re.search(
                    table_heading_pattern,
                    previous_unit,
                    re.IGNORECASE
            ):
                strong_found = True
                continue

        unit_lower = context_unit.lower()

        if "causal relationship unknown" in unit_lower:
            continue

        if any(
                pattern.search(context_unit)
                for pattern in strong_regex
        ):
            strong_found = True

        elif any(
                pattern.search(context_unit)
                for pattern in weak_regex
        ):
            weak_found = True

    if strong_found:
        return "STRONG_CONTEXT"

    if weak_found:
        return "WEAK_CONTEXT"

    return "UNSPECIFIED_CONTEXT"


def test_adverse_context_classifier_v7():

    test_cases = [
        {
            "name": "Warning heading: Ulceration",
            "text": (
                "GI Bleeding, Ulceration and Perforation "
                "(see Warnings and Precautions)."
            ),
            "reaction": "ulceration",
            "expected": "WEAK_CONTEXT"
        },
        {
            "name": "Most common adverse reactions: Edema",
            "text": (
                "Most common adverse reactions to naproxen "
                "were dyspepsia, abdominal pain, nausea, "
                "headache, rash, and edema."
            ),
            "reaction": "edema",
            "expected": "STRONG_CONTEXT"
        },
        {
            "name": "Additional adverse experiences: GI bleeding",
            "text": (
                "Additional adverse experiences reported "
                "occasionally include gastrointestinal bleeding."
            ),
            "reaction": "gastrointestinal bleeding",
            "expected": "STRONG_CONTEXT"
        },
        {
            "name": "Clinical trial table: Dizziness",
            "text": (
                "Adverse Events Reported During Diclofenac "
                "Gel Phase 3 Clinical Trials. "
                "Dizziness 2%."
            ),
            "reaction": "dizziness",
            "expected": "STRONG_CONTEXT"
        },
        {
            "name": "Causal relationship unknown: Heartburn",
            "text": (
                "Causal Relationship Unknown. "
                "Gastrointestinal reactions include heartburn."
            ),
            "reaction": "heartburn",
            "expected": "UNSPECIFIED_CONTEXT"
        },
        {
            "name": "Warning heading + unrelated later statement",
            "text": (
                "GI Bleeding, Ulceration and Perforation "
                "(see Warnings and Precautions). "
                "The most common adverse reactions were "
                "nausea and headache."
            ),
            "reaction": "ulceration",
            "expected": "WEAK_CONTEXT"
        }
    ]

    print("\n" + "=" * 70)
    print("V7 - ADVERSE CONTEXT CLASSIFIER TEST")
    print("=" * 70)

    passed = 0

    for test in test_cases:

        actual = classify_adverse_context(
            test["text"],
            test["reaction"]
        )

        success = actual == test["expected"]

        if success:
            passed += 1

        print("\nTest:", test["name"])
        print("Expected:", test["expected"])
        print("Actual:", actual)
        print("Result:", "PASS" if success else "FAIL")

    print("\n" + "=" * 70)
    print(f"TEST SUMMARY: {passed}/{len(test_cases)} PASSED")
    print("=" * 70)


def test_adverse_context_classifier():
    test_cases = [
        {
                "name": "Warning heading",
                "text": (
                "GI Bleeding, Ulceration and Perforation "
                "[see Warnings and Precautions (5.2)]."
                ),
                "reaction": "ulceration",
                "expected": "WEAK_CONTEXT",
            },
            {
                "name": "Most common adverse reactions",
                "text": (
                    "Most common adverse reactions to naproxen "
                    "were dyspepsia, abdominal pain, nausea, "
                    "headache, rash, and edema."
                ),
                "reaction": "edema",
                "expected": "STRONG_CONTEXT",
            },
            {
                "name": "Reported in patients",
                "text": (
                    "Rare instances of profound diarrhea leading "
                    "to severe dehydration have been reported "
                    "in patients receiving misoprostol."
                ),
                "reaction": "diarrhea",
                "expected": "STRONG_CONTEXT",
            },
            {
                "name": "Clinical trial adverse experiences",
                "text": (
                    "In patients taking naproxen in clinical trials, "
                    "the most frequently reported adverse experiences "
                    "were heartburn, abdominal pain, and nausea."
                ),
                "reaction": "heartburn",
                "expected": "STRONG_CONTEXT",
            },
            {
                "name": "Causal relationship unknown",
                "text": (
                    "The causal relationship between the drug "
                    "and nausea is unknown."
                ),
                "reaction": "nausea",
                "expected": "UNSPECIFIED_CONTEXT",
            },
        ]

    print("\n" + "=" * 70)
    print("V7 - ADVERSE CONTEXT CLASSIFIER TEST")
    print("=" * 70)

    passed = 0

    for test in test_cases:
        actual = classify_adverse_context(
        test["text"],
        test["reaction"]
            )

        success = actual == test["expected"]

        if success:
            passed += 1

        print("\nTest:", test["name"])
        print("Expected:", test["expected"])
        print("Actual:", actual)
        print("Result:", "PASS" if success else "FAIL")

    print("\n" + "=" * 70)
    print(f"TEST SUMMARY: {passed}/{len(test_cases)} PASSED")
    print("=" * 70)

# ---------------------------------------------------------
# 9. INTERACTION EVIDENCE SCOPE
# ---------------------------------------------------------

def classify_interaction_scope(text):
    """
    Distinguish a named-drug statement from a drug-class
    statement.

    This checks for class terms in the evidence. It does
    not establish that the class statement applies to
    every individual drug.
    """

    if find_lexicon_matches(text, DRUG_CLASS_TERMS):
        return "DRUG_CLASS_GENERAL"

    return "DRUG_SPECIFIC"


# ---------------------------------------------------------
# 10. CANDIDATE CREATION
# ---------------------------------------------------------

def create_candidate(
    passage,
    source_ingredients,
    relation,
    object_name,
    entity_type,
    rule_id,
    normalization_status,
    matched_alias=None,
    target_ingredients=None,
    target_normalization_status=None,
    evidence_context_status=None,
    interaction_scope=None,
    attributed_component=None
):
    product_id, product_name = create_product_identity(
        source_ingredients
    )

    review_required = (
        normalization_status == "MANUAL_REVIEW"
        or target_normalization_status == "MANUAL_REVIEW"
        or evidence_context_status in {
            "WEAK_CONTEXT",
            "UNSPECIFIED_CONTEXT"
        }
        or interaction_scope == "DRUG_CLASS_GENERAL"
    )

    candidate = {
        "candidate_id": None,

        "product_id": product_id,
        "subject": product_name,
        "subject_type": "DrugProduct",

        "subject_original_generic_names": (
            passage.get("generic_names") or []
        ),

        "subject_canonical_ingredients": sorted(
            source_ingredients
        ),

        "attributed_component": attributed_component,

        "relation": relation,

        "object": object_name,
        "object_type": entity_type,

        "matched_drug_alias": matched_alias,

        "target_canonical_ingredients": (
            sorted(target_ingredients)
            if target_ingredients
            else None
        ),

        "target_normalization_status": (
            target_normalization_status
        ),

        "interaction_scope": interaction_scope,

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

    if relation == "CAUSES":
        candidate["relation_semantics"] = (
            "Reported adverse reaction in FDA labeling; "
            "not proof of causality."
        )

        candidate["evidence_context_status"] = (
            evidence_context_status
        )

    return candidate


# ---------------------------------------------------------
# 11. INDICATION EXTRACTION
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

    matches = find_lexicon_matches(
        text,
        CONDITION_TERMS
    )

    attributed_component = find_attributed_component(
        text,
        source_ingredients
    )

    candidates = []

    for condition in matches:
        if is_negated_condition(text, condition):
            continue

        candidate = create_candidate(
            passage=passage,
            source_ingredients=source_ingredients,
            relation="TREATS",
            object_name=condition,
            entity_type="Condition",
            rule_id="RB6_INDICATION_001",
            normalization_status=status,
            attributed_component=attributed_component
        )

        candidates.append(candidate)

    return candidates


# ---------------------------------------------------------
# 12. ADVERSE REACTION EXTRACTION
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

    attributed_component = find_attributed_component(
        text,
        source_ingredients
    )

    for reaction in matches:
        evidence_status = classify_adverse_context(
            text,
            reaction
        )

        candidate = create_candidate(
            passage=passage,
            source_ingredients=source_ingredients,
            relation="CAUSES",
            object_name=reaction,
            entity_type="SideEffect",
            rule_id="RB4_ADVERSE_001",
            normalization_status=status,
            evidence_context_status=evidence_status,
            attributed_component=attributed_component
        )

        candidates.append(candidate)

    return candidates


# ---------------------------------------------------------
# 13. DRUG INTERACTION EXTRACTION
# ---------------------------------------------------------

def extract_drug_interactions(
    passage,
    generic_mapping,
    alias_mapping,
    alias_status,
    drug_pattern
):
    text = normalize_text(passage["passage_text"])

    if not contains_any_pattern(
        text,
        INTERACTION_TRIGGERS
    ):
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

    interaction_scope = classify_interaction_scope(text)

    for mention in mentions:
        target_ingredients = set(
            mention["canonical_ingredients"]
        )

        if source_ingredients.intersection(target_ingredients):
            filtered_self_mentions += 1
            continue

        target_name = " + ".join(
            sorted(target_ingredients)
        )

        candidate = create_candidate(
            passage=passage,
            source_ingredients=source_ingredients,
            relation="INTERACTS_WITH",
            object_name=target_name,
            entity_type="Drug",
            rule_id="RB4_INTERACTION_001",
            normalization_status=source_status,
            matched_alias=mention["alias"],
            target_ingredients=target_ingredients,
            target_normalization_status=(
                mention["normalization_status"]
            ),
            interaction_scope=interaction_scope
        )

        candidates.append(candidate)

    return candidates, filtered_self_mentions


# ---------------------------------------------------------
# 14. MAIN EXTRACTION PIPELINE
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

    unique_candidates = []
    seen = set()

    for candidate in candidates:
        key = (
            candidate["product_id"],
            candidate["relation"],
            candidate["object"],
            candidate["passage_id"]
        )

        if key not in seen:
            seen.add(key)
            unique_candidates.append(candidate)

    for index, candidate in enumerate(
        unique_candidates,
        start=1
    ):
        candidate["candidate_id"] = f"RB6-{index:06d}"

    return (
        unique_candidates,
        alias_mapping,
        conflicting_aliases,
        filtered_self_mentions
    )


# ---------------------------------------------------------
# 15. REPORT
# ---------------------------------------------------------

def main():
    print("=" * 65)
    print("TASK 2 - RULE-BASED EXTRACTION V7")
    print("=" * 65)

    if not PASSAGES_FILE.exists():
        raise FileNotFoundError(
            f"Passage file not found: {PASSAGES_FILE}"
        )

    if not NORMALIZATION_FILE.exists():
        raise FileNotFoundError(
            f"Normalization file not found: {NORMALIZATION_FILE}"
        )

    with open(
        PASSAGES_FILE,
        "r",
        encoding="utf-8"
    ) as file:
        passages = json.load(file)

    (
        candidates,
        drug_lexicon,
        conflicting_aliases,
        filtered_self_mentions
    ) = run_extraction(passages)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            candidates,
            file,
            indent=4,
            ensure_ascii=False
        )

    relation_counts = Counter(
        item["relation"] for item in candidates
    )

    field_counts = Counter(
        item["source_field"] for item in candidates
    )

    review_counts = Counter(
        item["review_status"] for item in candidates
    )

    adverse_context_counts = Counter(
        item.get("evidence_context_status", "UNKNOWN")
        for item in candidates
        if item["relation"] == "CAUSES"
    )

    interaction_scope_counts = Counter(
        item.get("interaction_scope", "UNKNOWN")
        for item in candidates
        if item["relation"] == "INTERACTS_WITH"
    )

    attributed_component_counts = Counter(
        item["attributed_component"]
        for item in candidates
        if item.get("attributed_component")
    )

    product_counts = Counter(
        item["product_id"] for item in candidates
    )

    report = {
        "version": "V7",
        "total_passages": len(passages),
        "total_drug_aliases": len(drug_lexicon),
        "conflicting_aliases": sorted(conflicting_aliases),
        "total_candidates": len(candidates),
        "unique_products": len(product_counts),
        "candidates_by_relation": dict(relation_counts),
        "candidates_by_field": dict(field_counts),
        "candidates_by_review_status": dict(review_counts),
        "adverse_evidence_context": dict(
            adverse_context_counts
        ),
        "interaction_evidence_scope": dict(
            interaction_scope_counts
        ),
        "attributed_component_counts": dict(
            attributed_component_counts
        ),
        "filtered_self_interaction_mentions": (
            filtered_self_mentions
        ),
        "unique_candidate_ids": len({
            item["candidate_id"] for item in candidates
        }),
        "evaluation_status": "NOT_EVALUATED",
        "review_status": "PENDING",
        "adverse_reaction_semantics": (
            "Reported adverse reaction in FDA labeling; "
            "not proof of causality."
        )
    }

    with open(
        REPORT_FILE,
        "w",
        encoding="utf-8"
    ) as file:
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
    print("Unique products:", len(product_counts))

    print("\nCandidates by relation:")
    for key, value in relation_counts.items():
        print(f"{key}: {value}")

    print("\nCandidates by review status:")
    for key, value in review_counts.items():
        print(f"{key}: {value}")

    print("\nAdverse evidence context:")
    for key, value in adverse_context_counts.items():
        print(f"{key}: {value}")

    print("\nInteraction evidence scope:")
    for key, value in interaction_scope_counts.items():
        print(f"{key}: {value}")

    print("\nAttributed components:")
    for key, value in attributed_component_counts.items():
        print(f"{key}: {value}")

    print(
        "\nFiltered self-interaction mentions:",
        filtered_self_mentions
    )

    print("\nOutput:", OUTPUT_FILE)
    print("Report:", REPORT_FILE)

    print("\nSUCCESS: Rule-based extraction V7 completed.")

if __name__ == "__main__":
    test_adverse_context_classifier_v7()
    main()

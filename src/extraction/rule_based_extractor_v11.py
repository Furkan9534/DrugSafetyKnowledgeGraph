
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
    / "task2_rule_based_candidates_v11.json"
)

REPORT_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_rule_based_report_v11.json"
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
    if text is None:
        return ""

    text = str(text)

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    text = re.sub(r"[ \t]+", " ", text)

    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip().lower()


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


def find_lexicon_match_spans(text, terms):
    matches = []

    for term in terms:
        pattern = r"(?<!\w)" + re.escape(term) + r"(?!\w)"

        for match in re.finditer(
                pattern,
                text,
                flags=re.IGNORECASE
        ):
            matches.append({
                "term": term,
                "start": match.start(),
                "end": match.end()
            })

    return sorted(matches, key=lambda x: x["start"])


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


FDA_ADVERSE_SECTIONS = [
    "GASTROINTESTINAL",
    "CENTRAL NERVOUS SYSTEM",
    "DERMATOLOGIC",
    "SPECIAL SENSES",
    "HEMATOLOGIC",
    "METABOLIC/ENDOCRINE",
    "CARDIOVASCULAR",
    "ALLERGIC",

    # Additional FDA category formats
    "CARDIOVASCULAR SYSTEM",
    "DIGESTIVE SYSTEM",
    "HEMIC AND LYMPHATIC SYSTEM",
    "HEMATOLOGIC SYSTEM",
    "METABOLIC AND NUTRITIONAL",
    "NERVOUS SYSTEM",
    "RESPIRATORY SYSTEM",
    "SKIN AND APPENDAGES",
    "UROGENITAL SYSTEM",
    "BODY AS A WHOLE",
]

def find_adverse_section_positions(text):
    positions = []

    known_category_starts = [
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
        "congestive heart failure",
        "hypertension",
        "tachycardia",
        "syncope",
        "fever",
        "infection",
        "sepsis",
        "anemia",
        "ecchymosis",
        "eosinophilia",
        "leukopenia",
        "weight changes",
        "anxiety",
        "asthma",
        "dyspnea",
        "alopecia",
        "blurred vision",
        "cystitis",
        "dysuria",
        "hematuria",
        "syndrome",
    ]

    for section in sorted(
        FDA_ADVERSE_SECTIONS,
        key=len,
        reverse=True
    ):
        pattern = (
            r"(?<![A-Za-z])"
            + re.escape(section)
            + r"(?![A-Za-z])"
        )

        for match in re.finditer(
            pattern,
            text,
            flags=re.IGNORECASE
        ):
            after = text[match.end():]
            next_text = after.lstrip()

            if not next_text:
                continue

            # Do not accept a short category name when
            # it is followed by a longer category suffix.
            if re.match(
                r"(?i)^SYSTEM\b",
                next_text
            ):
                continue

            # Reject warning-section cross-references.
            if re.match(
                r"(?i)^(toxicity|thrombotic|bleeding|"
                r"ulceration|hepatotoxicity|"
                r"heart failure|renal toxicity|"
                r"anaphylactic|serious skin)\b",
                next_text
            ):
                continue

            # Standard FDA heading delimiters.
            valid_heading = (
                next_text.startswith((
                    ":",
                    "-",
                    "–",
                    "—"
                ))
            )

            # FDA gastrointestinal heading format.
            if re.match(
                r"(?i)^\(GI\)\s+Experiences?\s*,",
                next_text
            ):
                valid_heading = True

            # Legacy table format:
            # GASTROINTESTINAL Nausea
            if not valid_heading:
                for term in known_category_starts:
                    if re.match(
                        r"(?i)^" + re.escape(term) + r"(?![A-Za-z])",
                        next_text
                    ):
                        valid_heading = True
                        break

            if not valid_heading:
                continue

            normalized_section = section

            if section == "HEMATOLOGIC":
                normalized_section = "HEMIC AND LYMPHATIC SYSTEM"

            if any(
                match.start() >= item["start"]
                and match.end() <= item["end"]
                for item in positions
            ):
                continue

            positions.append({
                "section": normalized_section,
                "start": match.start(),
                "end": match.end()
            })

    return sorted(
        positions,
        key=lambda item: item["start"]
    )

def test_adverse_section_detection():
    test_text = """
     Cardiovascular system - congestive heart failure, hypertension.
     Digestive system - nausea, vomiting, gastritis.
     Hemic and lymphatic system - anemia, leukopenia.
     Metabolic and nutritional - weight changes.
     Nervous system - dizziness, headache.
     Respiratory system - asthma, dyspnea.
     Skin and appendages - alopecia, rash.
     Special senses - blurred vision.
     Urogenital system - cystitis, dysuria.
     Body as a whole - fever, infection.

     Hematologic Toxicity [see Warnings and Precautions].
     """

    positions = find_adverse_section_positions(test_text)

    print("\nADDITIONAL FDA CATEGORY TEST")
    print("=" * 60)

    for item in positions:
        print("Detected:", item["section"])

    print("\nTotal detected:", len(positions))


def find_adverse_reaction_occurrences(text, reaction):
    section_positions = find_adverse_section_positions(text)

    pattern = r"(?<!\w)" + re.escape(reaction) + r"(?!\w)"

    occurrences = []

    for match in re.finditer(
            pattern,
            text,
            flags=re.IGNORECASE
    ):
        preceding_sections = [
            section
            for section in section_positions
            if section["end"] <= match.start()
        ]

        matched_section = (
            preceding_sections[-1]
            if preceding_sections
            else None
        )

        occurrences.append({
            "reaction": reaction,
            "start": match.start(),
            "end": match.end(),
            "section": (
                matched_section["section"]
                if matched_section
                else None
            ),
            "section_start": (
                matched_section["start"]
                if matched_section
                else None
            ),
            "section_end": (
                matched_section["end"]
                if matched_section
                else None
            )
        })

    return occurrences

def test_nervous_system_overlap():

    test_text = """
    CENTRAL NERVOUS SYSTEM: headache, dizziness.
    NERVOUS SYSTEM: anxiety, insomnia.
    """

    positions = find_adverse_section_positions(test_text)

    print("\nNERVOUS SYSTEM OVERLAP TEST")
    print("=" * 60)

    for item in positions:
        print(
            "Detected:",
            item["section"],
            "| Position:",
            item["start"]
        )

    print("Total detected:", len(positions))

def test_adverse_reaction_section_mapping():

    test_text = """
    GASTROINTESTINAL: nausea, vomiting.
    CENTRAL NERVOUS SYSTEM: headache, dizziness.
    """

    repeated_text = """
    GASTROINTESTINAL: nausea, vomiting.
    CENTRAL NERVOUS SYSTEM: nausea, headache.
    """

    repeated_nausea = find_adverse_reaction_occurrences(
        repeated_text,
        "nausea"
    )

    after_section = find_adverse_reaction_occurrences(
        "GASTROINTESTINAL: vomiting. Nausea was reported.",
        "Nausea"
    )

    next_section = find_adverse_reaction_occurrences(
        "GASTROINTESTINAL: nausea. "
        "CENTRAL NERVOUS SYSTEM: headache.",
        "headache"
    )

    missing_reaction = find_adverse_reaction_occurrences(
        test_text,
        "chest pain"
    )

    before_section = find_adverse_reaction_occurrences(
        "Nausea was reported. GASTROINTESTINAL: vomiting.",
        "Nausea"
    )

    nausea = find_adverse_reaction_occurrences(
        test_text,
        "nausea"
    )

    headache = find_adverse_reaction_occurrences(
        test_text,
        "headache"
    )

    print("\nADVERSE REACTION SECTION MAPPING TEST")
    print("=" * 60)

    print("Nausea section:", nausea[0]["section"])
    print("Headache section:", headache[0]["section"])
    print(
        "Reaction before section:",
        before_section[0]["section"]
    )
    print("\nRepeated reaction test:")

    for item in repeated_nausea:
        print(
            "Reaction:", item["reaction"],
            "| Section:", item["section"]
        )

    print("Total occurrences:", len(repeated_nausea))
    print("\nReaction after section test:")
    print(
        "Reaction after section:",
        after_section[0]["section"]
    )
    print("\nNext section boundary test:")
    print(
        "Headache section:",
        next_section[0]["section"]
    )
    print("\nMissing reaction test:")
    print("Occurrences:", len(missing_reaction))
    print("Result:", missing_reaction)

def audit_all_fda_adverse_sections():
    with open(
        PASSAGES_FILE,
        "r",
        encoding="utf-8"
    ) as file:
        passages = json.load(file)

    sources = {}

    for passage in passages:
        if passage.get("source_field") != "adverse_reactions":
            continue

        source_id = passage.get("source_label_id")
        original_text = passage.get("original_source_text") or ""

        if source_id:
            sources[source_id] = original_text

    detected_sources = 0
    missing_sources = []
    category_counts = Counter()

    for source_id, source_text in sources.items():
        sections = find_adverse_section_positions(source_text)
        for section in sections:
            category_counts[section["section"]] += 1

            if section["section"] == "HEMATOLOGIC":
                print("\nSUSPICIOUS HEMATOLOGIC MATCH")
                print("SOURCE ID:", source_id)
                start = section["start"]
                print(source_text[max(0, start - 100):start + 200])

        if sections:
            detected_sources += 1
        else:
            missing_sources.append(source_id)

    print("\nREAL FDA SOURCE AUDIT")
    print("=" * 60)
    print("Total unique FDA sources:", len(sources))
    print("Sources with detected sections:", detected_sources)
    print("Sources without detected sections:", len(missing_sources))
    print("\nDETECTED FDA CATEGORY COUNTS")
    print("-" * 60)

    for category, count in category_counts.most_common():
        print(f"{category}: {count}")
    print("\nMissing source IDs:")

    for source_id in missing_sources:
        print("\n" + "=" * 60)
        print("SOURCE ID:", source_id)
        print("=" * 60)
        print(sources[source_id][:2500])


def extract_adverse_section_evidence(text, reaction):
    occurrences = find_adverse_reaction_occurrences(
        text,
        reaction
    )

    section_positions = find_adverse_section_positions(text)

    evidence_parts = []

    for occurrence in occurrences:
        section_start = occurrence["section_start"]

        if section_start is None:
            continue

        current_section = next(
            (
                section
                for section in section_positions
                if section["start"] == section_start
            ),
            None
        )

        if current_section is None:
            continue

        next_sections = [
            section
            for section in section_positions
            if section["start"] > current_section["start"]
        ]

        section_end = (
            next_sections[0]["start"]
            if next_sections
            else len(text)
        )

        section_text = text[
            current_section["start"]:section_end
        ].strip()

        evidence_parts.append(section_text)

    return " | ".join(dict.fromkeys(evidence_parts))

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


def split_adverse_evidence_units(text):
    """
    Split FDA adverse-reaction text into smaller evidence units.

    Separates:
    - sentence boundaries
    - line boundaries
    - known adverse-reaction reporting headings

    This prevents an unrelated reporting phrase later in a
    passage from strengthening an earlier warning heading.
    """

    if not text:
        return []

    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Split before common adverse-reaction reporting statements,
    # even when the source has no punctuation before the heading.
    reporting_boundaries = [
        r"(?=most common adverse reactions?)",
        r"(?=most frequently reported adverse experiences?)",
        r"(?=additional adverse experiences? reported)",
        r"(?=adverse experiences? reported occasionally)",
        r"(?=in patients taking\b)",
        r"(?=in patients treated with\b)",
        r"(?=in patients receiving\b)",
    ]

    units = []

    for line in text.split("\n"):

        line = line.strip()

        if not line:
            continue

        # First split by sentence boundaries.
        sentence_parts = re.split(
            r"(?<=[.!?])\s+",
            line
        )

        for sentence in sentence_parts:

            sentence = sentence.strip()

            if not sentence:
                continue

            # Then split before known reporting statements.
            sub_parts = re.split(
                "|".join(reporting_boundaries),
                sentence,
                flags=re.IGNORECASE
            )

            for part in sub_parts:

                part = part.strip()

                if part:
                    units.append(part)

    return units


def classify_adverse_context(text, reaction):
    """
    Classify adverse-reaction evidence using only evidence units
    that actually contain the reaction term.

    A strong phrase in an unrelated unit must not upgrade
    a warning-heading reaction to STRONG_CONTEXT.
    """

    if not text or not reaction:
        return "UNSPECIFIED_CONTEXT"

    units = split_adverse_evidence_units(text)

    strong_patterns = [
        r"\bmost common adverse reactions?\b",
        r"\bmost frequently reported adverse experiences?\b",
        r"\badditional adverse experiences? reported\b",
        r"\badverse experiences? reported occasionally\b",
        r"\badverse reactions?\s+(?:included|include|were|are)\s+(?!(?:discussed|described)\b)",
        r"\breported adverse reactions?\b",
        r"\breported adverse experiences?\b",
        r"\bwas reported\b",
        r"\bwere reported\b",
        r"\bexperienced\b",
        r"\bdeveloped\b",
        r"\boccurred\b",
        r"\bcan cause\b",
        r"\bmay cause\b",
        r"\bassociated with\b",
        r"\bprobable causal relationship\b",
        r"\bpossible causal relationship\b",
        r"\badverse events? reported during\b",
        r"\breactions? occurring in\b",
        r"\bincidence of\b",
    ]

    weak_patterns = [
        r"\bsee warnings\b",
        r"\bwarnings and precautions\b",
        r"\bdiscussed in greater detail\b",
        r"\bserious skin reactions?\b",
    ]

    table_heading_patterns = [
        r"\btable\s+\d+\b",
        r"\badverse reactions?\s+occurring\b",
        r"\badverse reactions?\s+in\b",
        r"\bclinical trials?\s+experience\b",
        r"\badverse events?\s+reported during\b",
    ]

    reaction_pattern = (
        rf"(?<!\w){re.escape(reaction)}(?!\w)"
    )

    strong_found = False
    weak_found = False

    has_table_heading = any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in table_heading_patterns
    )

    for index, unit in enumerate(units):

        # Only inspect units that contain the target reaction.
        if not re.search(
                reaction_pattern,
                unit,
                re.IGNORECASE
        ):
            continue

        # Do not interpret explicitly unknown causality as strong evidence.
        if re.search(
                r"\bcausal relationship unknown\b",
                unit,
                re.IGNORECASE
        ):
            continue

        # Weak context is specific to this reaction-containing unit.
        if any(
                re.search(pattern, unit, re.IGNORECASE)
                for pattern in weak_patterns
        ):
            weak_found = True

        # Strong context must also occur in this same unit.
        if any(
                re.search(pattern, unit, re.IGNORECASE)
                for pattern in strong_patterns
        ):
            strong_found = True

        # Table evidence: reaction followed by a numerical result.
        if has_table_heading:
            reaction_match = re.search(
                reaction_pattern,
                unit,
                re.IGNORECASE
            )

            if reaction_match:
                following_text = unit[
                    reaction_match.end():
                    reaction_match.end() + 120
                ]

                if re.search(
                        r"\b\d+(?:\.\d+)?\s*(?:\(\s*\d+(?:\.\d+)?\s*%\s*\)|%)?",
                        following_text
                ):
                    strong_found = True

        # Clinical-trial heading may precede the numerical table row.
        if index > 0:
            previous_units = units[max(0, index - 2):index]

            has_clinical_heading = any(
                re.search(
                    r"\bclinical trials?(?: experience)?\b|"
                    r"\badverse events? reported during\b",
                    previous,
                    re.IGNORECASE
                )
                for previous in previous_units
            )

            if has_clinical_heading and re.search(
                    r"\b\d+(?:\.\d+)?\s*(?:\(\s*\d+(?:\.\d+)?\s*%\s*\)|%)?",
                    unit
            ):
                strong_found = True

    if strong_found:
        return "STRONG_CONTEXT"

    if weak_found:
        return "WEAK_CONTEXT"

    return "UNSPECIFIED_CONTEXT"


def test_adverse_context_classifier_v10():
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
                "Gel Phase 3 Clinical Trials.\n"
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
        },
        {
            "name": "FDA table row: Abdominal Pain",
            "text": (
                "Table 2: Adverse Reactions Occurring in "
                "at least 1% of Patients.\n"
                "Abdominal Pain 54 (6%) 10 (3%)."
            ),
            "reaction": "abdominal pain",
            "expected": "STRONG_CONTEXT"
        },
        {
            "name": "Warning heading + unrelated common reactions",
            "text": (
                "6 ADVERSE REACTIONS The following adverse "
                "reactions are discussed in greater detail: "
                "GI Bleeding, Ulceration, and Perforation "
                "[see Warnings and Precautions]. "
                "Most common adverse reactions to naproxen "
                "were dyspepsia, abdominal pain, nausea, "
                "headache, rash, and edema."
            ),
            "reaction": "ulceration",
            "expected": "WEAK_CONTEXT"
        }
    ]

    debug_text = (
        "6 ADVERSE REACTIONS The following adverse "
        "reactions are discussed in greater detail: "
        "GI Bleeding, Ulceration, and Perforation "
        "[see Warnings and Precautions]. "
        "Most common adverse reactions to naproxen "
        "were dyspepsia, abdominal pain, nausea, "
        "headache, rash, and edema."
    )

    debug_reaction = "ulceration"

    print("\n" + "=" * 70)
    print("V10 DEBUG - CLASSIFICATION DETAILS")
    print("=" * 70)

    debug_units = split_adverse_evidence_units(debug_text)

    for index, unit in enumerate(debug_units):
        print(f"\nUNIT {index}:")
        print(unit)

        print(
            "Contains reaction:",
            bool(re.search(
                rf"(?<!\w){re.escape(debug_reaction)}(?!\w)",
                unit,
                re.IGNORECASE
            ))
        )

        print(
            "Contains strong phrase:",
            bool(re.search(
                r"\bmost common adverse reactions?\b",
                unit,
                re.IGNORECASE
            ))
        )

        print(
            "Contains weak phrase:",
            bool(re.search(
                r"\b(?:see warnings|warnings and precautions|"
                r"discussed in greater detail)\b",
                unit,
                re.IGNORECASE
            ))
        )

    print(
        "\nGLOBAL TABLE HEADING:",
        bool(re.search(
            r"\b(?:table\s+\d+|adverse reactions?\s+occurring|"
            r"adverse reactions?\s+in|clinical trials?\s+experience|"
            r"adverse events?\s+reported during)\b",
            debug_text,
            re.IGNORECASE
        ))
    )

    print(
        "\nFINAL CLASSIFICATION:",
        classify_adverse_context(debug_text, debug_reaction)

    )
    passed = 0

    print("\n" + "=" * 70)
    print("V10 - ADVERSE CONTEXT CLASSIFIER TEST")
    print("=" * 70)

    for test in test_cases:
        actual = classify_adverse_context(
            test["text"],
            test["reaction"]
        )

        success = actual == test["expected"]

        if success:
            passed += 1

        print(f"\nTest: {test['name']}")
        print(f"Expected: {test['expected']}")
        print(f"Actual: {actual}")
        print(f"Result: {'PASS' if success else 'FAIL'}")

    print("\n" + "=" * 70)
    print(f"TEST SUMMARY: {passed}/{len(test_cases)} PASSED")
    print("=" * 70)

    return passed == len(test_cases)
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
    attributed_component=None,
    evidence=None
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
        "evidence": (
            evidence
            if evidence is not None
            else passage["passage_text"]
        ),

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
            rule_id="RB10_INDICATION_001",
            normalization_status=status,
            attributed_component=attributed_component
        )

        candidates.append(candidate)

    return candidates

    # ---------------------------------------------------------
    # 12. ADVERSE REACTION EXTRACTION
    # ---------------------------------------------------------


def extract_adverse_reactions(passage, generic_mapping):
    original_text = passage["passage_text"]

    text = normalize_text(original_text)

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

        evidence = extract_adverse_section_evidence(
            original_text,
            reaction
        )

        if not evidence:
            evidence = original_text

        candidate = create_candidate(
            passage=passage,
            source_ingredients=source_ingredients,
            relation="CAUSES",
            object_name=reaction,
            entity_type="SideEffect",
            rule_id="RB11_ADVERSE_001",
            normalization_status=status,
            evidence_context_status=evidence_status,
            attributed_component=attributed_component,
            evidence=evidence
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
            rule_id="RB10_INTERACTION_001",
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
        candidate["candidate_id"] = f"RB11-{index:06d}"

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
    print("TASK 2 - RULE-BASED EXTRACTION V11")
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
        "version": "V11",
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

    print("\nSUCCESS: Rule-based extraction V11 completed.")

def test_v11_adverse_evidence_detection():
    sample = (
        "GASTROINTESTINAL Nausea, epigastric pain, "
        "heartburn, diarrhea "
        "CENTRAL NERVOUS SYSTEM Dizziness, headache "
        "CARDIOVASCULAR Edema, fluid retention "
        "ALLERGIC Syndrome of abdominal pain, fever, "
        "chills, nausea and vomiting."
    )

    for reaction in ["nausea", "headache", "edema", "vomiting"]:
        occurrences = find_adverse_reaction_occurrences(
            sample,
            reaction
        )

        print(f"\n{reaction.upper()}:")

        for occurrence in occurrences:
            print(
                f"  Section: {occurrence['section']}, "
                f"Position: {occurrence['start']}-{occurrence['end']}"
            )
        evidence = extract_adverse_section_evidence(
            sample,
            reaction
        )

        print("  EVIDENCE:")
        print(" ", evidence)

def test_inspect_naproxen_source():
    with open(PASSAGES_FILE, "r", encoding="utf-8") as file:
        passages = json.load(file)

    target_passage_id = "passage:d59104d45c3b985f"

    passage = next(
        (
            item for item in passages
            if item.get("passage_id") == target_passage_id
        ),
        None
    )

    if passage is None:
        print("Passage not found.")
        return

    print("\nPASSAGE ID:", passage["passage_id"])
    print("SOURCE ID:", passage.get("source_label_id"))

    print("\nORIGINAL SOURCE TEXT:\n")
    print(passage.get("original_source_text", ""))

def test_v11_real_fda_passage():
    import json

    with open(
            PASSAGES_FILE,
            "r",
            encoding="utf-8"
    ) as file:
        passages = json.load(file)

    target_passage_id = "passage:8ac5be6626742fd4"

    passage = next(
        (
            item for item in passages
            if item["passage_id"] == target_passage_id
        ),
        None
    )

    if passage is None:
        print("Target passage not found.")
        return

    print("\nDETECTED SECTIONS:", find_adverse_section_positions(passage["passage_text"]))
    generic_mapping, _, _, _ = load_normalization_data()

    candidates = extract_adverse_reactions(
        passage,
        generic_mapping
    )

    nausea_candidate = next(
        (
            candidate
            for candidate in candidates
            if candidate["object"].lower() == "nausea"
        ),
        None
    )

    print("\nV11 REAL FDA CANDIDATE TEST")
    print("Passage ID:", target_passage_id)

    if nausea_candidate is None:
        print("Nausea candidate not found.")
        print("Available candidates:")

        for candidate in candidates:
            print("-", candidate["object"])

        return

    print("\nCANDIDATE DETAILS")
    print("Relation:", nausea_candidate["relation"])
    print("Object:", nausea_candidate["object"])
    print("Available fields:", list(nausea_candidate.keys()))
    print("\nFULL CANDIDATE:")
    print(
        json.dumps(
            nausea_candidate,
            indent=2,
            ensure_ascii=False
        )
    )
    print("Rule ID:", nausea_candidate["rule_id"])
    print("Review status:", nausea_candidate["review_status"])
    print("Evidence context:", nausea_candidate["evidence_context_status"])

    print("\nEVIDENCE:")
    print(nausea_candidate["evidence"])


if __name__ == "__main__":
    audit_all_fda_adverse_sections()
    test_nervous_system_overlap()
    test_adverse_reaction_section_mapping()
    test_v11_real_fda_passage()
    main()
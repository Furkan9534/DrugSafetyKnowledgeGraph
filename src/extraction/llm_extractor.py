
import json
import re
import time
from pathlib import Path

import pandas as pd
import requests


# =========================================================
# PATHS AND SETTINGS
# =========================================================

ROOT_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    ROOT_DIR
    / "data"
    / "processed"
    / "task2_evaluation_passages_50.csv"
)

OUTPUT_FILE = (
    ROOT_DIR
    / "data"
    / "processed"
    / "task2_llm_candidates_qwen35_4b.json"
)

RAW_OUTPUT_FILE = (
    ROOT_DIR
    / "data"
    / "processed"
    / "task2_llm_raw_responses_qwen35_4b.json"
)

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen3.5:4b"

REQUEST_TIMEOUT = 300


# =========================================================
# RELATION CONFIGURATION
# =========================================================

FIELD_RELATIONS = {
    "indications_and_usage": "TREATS",
    "adverse_reactions": "CAUSES",
    "drug_interactions": "INTERACTS_WITH",
}


def get_object_type(relation):

    if relation == "TREATS":
        return "Condition"

    if relation == "CAUSES":
        return "SideEffect"

    if relation == "INTERACTS_WITH":
        return "Drug"

    return "Unknown"


# =========================================================
# JSON PARSER
# =========================================================

def parse_model_json(response_text):

    try:
        return json.loads(response_text)

    except json.JSONDecodeError:
        pass

    match = re.search(
        r"\{.*\}",
        response_text,
        re.DOTALL
    )

    if not match:
        raise ValueError(
            "No valid JSON object found in model response."
        )

    return json.loads(match.group(0))


# =========================================================
# PROMPT
# =========================================================

def build_prompt(passage):

    source_field = passage["source_field"]

    expected_relation = FIELD_RELATIONS.get(
        source_field
    )

    if not expected_relation:
        raise ValueError(
            f"Unsupported source field: {source_field}"
        )

    drug_name = passage["drug"]
    brand_name = passage["brand"]
    passage_text = passage["passage_text"]

    return f"""
You are a biomedical information extraction system.

Extract drug-related relationships from FDA drug label text.

SOURCE DRUG:
{drug_name}

BRAND:
{brand_name}

SOURCE FIELD:
{source_field}

EXPECTED RELATION:
{expected_relation}

PASSAGE TEXT:
{passage_text}

STRICT RULES:

1. Extract only relationships explicitly supported
   by the PASSAGE TEXT.

2. Do not invent entities or relationships.

3. Every extracted relationship must use:
   {expected_relation}

4. Evidence must be an exact substring copied
   from PASSAGE TEXT.

5. If no relationship is supported, return
   an empty relationships list.

6. For TREATS, the target must be a disease,
   condition, symptom, or indication.

7. For CAUSES, the target must be an adverse
   reaction or side effect.

8. For INTERACTS_WITH, the target must be
   another explicitly mentioned drug or
   drug ingredient.

9. Do not classify general NSAID class statements
   as specific interactions with the source drug.

10. Do not extract the source drug itself as
    an interaction target.

11. Return valid JSON only.

OUTPUT FORMAT:

{{
  "relationships": [
    {{
      "relation": "{expected_relation}",
      "target": "entity name",
      "target_type": "{get_object_type(expected_relation)}",
      "evidence": "exact text copied from PASSAGE TEXT"
    }}
  ]
}}

If no relationship is supported:

{{
  "relationships": []
}}
"""


# =========================================================
# OLLAMA REQUEST
# =========================================================

def call_ollama(prompt):

    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0
        }
    }

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()

    result = response.json()

    return result.get("response", ""), result


# =========================================================
# CANDIDATE CONVERSION
# =========================================================

def create_candidate(passage, relationship, index):

    drug = passage["drug"].strip().upper()

    brand = passage["brand"].strip()

    target = str(
        relationship.get("target", "")
    ).strip()

    relation = str(
        relationship.get("relation", "")
    ).strip().upper()

    evidence = str(
        relationship.get("evidence", "")
    ).strip()

    expected_relation = FIELD_RELATIONS.get(
        passage["source_field"]
    )

    if relation != expected_relation:
        return None

    if not target:
        return None

    passage_text = passage["passage_text"]

    # Evidence must be an exact substring.
    if not evidence or evidence not in passage_text:
        return None

    target_type = get_object_type(relation)

    return {
        "candidate_id": f"LLM-Q35-{index:06d}",

        "product_id": f"DP:{drug}",

        "subject": drug,

        "subject_type": "DrugProduct",

        "subject_original_generic_names": [
            drug
        ],

        "subject_canonical_ingredients": [
            drug
        ],

        "attributed_component": None,

        "relation": relation,

        "object": target,

        "object_type": target_type,

        "matched_drug_alias": None,

        "target_canonical_ingredients": None,

        "target_normalization_status": "NOT_EVALUATED",

        "interaction_scope": None,

        "source_field": passage["source_field"],

        "source_label_id": passage["source_label_id"],

        "passage_id": passage["passage_id"],

        "evidence": evidence,

        "rule_id": "LLM_QWEN3.5_4B",

        "normalization_status": "NOT_EVALUATED",

        "review_status": "PENDING",

        "brand": brand
    }


# =========================================================
# MAIN
# =========================================================

def main():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    df = pd.read_csv(
        INPUT_FILE,
        dtype=str
    ).fillna("")

    required_columns = [
        "evaluation_id",
        "passage_id",
        "source_label_id",
        "source_field",
        "drug",
        "brand",
        "passage_text"
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing CSV columns: {missing_columns}"
        )

    candidates = []
    raw_responses = []

    successful_passages = 0
    failed_passages = 0
    rejected_relationships = 0

    candidate_index = 1

    print("=" * 60)
    print("TASK 2 - LLM EXTRACTION")
    print("Model:", MODEL_NAME)
    print("Input passages:", len(df))
    print("=" * 60)

    for row_number, row in df.iterrows():

        passage = {
            "evaluation_id": row["evaluation_id"],
            "passage_id": row["passage_id"],
            "source_label_id": row["source_label_id"],
            "source_field": row["source_field"],
            "drug": row["drug"],
            "brand": row["brand"],
            "manufacturer": row.get("manufacturer", ""),
            "passage_text": row["passage_text"]
        }

        if passage["source_field"] not in FIELD_RELATIONS:

            print(
                f"[SKIP] {passage['evaluation_id']}: "
                "unsupported source field"
            )

            continue

        print(
            f"[{row_number + 1}/{len(df)}] "
            f"{passage['evaluation_id']} "
            f"({passage['source_field']})"
        )

        try:

            prompt = build_prompt(passage)

            response_text, ollama_result = call_ollama(
                prompt
            )

            parsed = parse_model_json(
                response_text
            )

            relationships = parsed.get(
                "relationships",
                []
            )

            if not isinstance(relationships, list):

                raise ValueError(
                    "The relationships field is not a list."
                )

            raw_responses.append({
                "evaluation_id": passage["evaluation_id"],
                "passage_id": passage["passage_id"],
                "source_label_id": passage["source_label_id"],
                "source_field": passage["source_field"],
                "raw_response": response_text,
                "parsed_response": parsed,
                "total_duration": ollama_result.get(
                    "total_duration"
                ),
                "eval_count": ollama_result.get(
                    "eval_count"
                )
            })

            successful_passages += 1

            accepted_this_passage = 0

            for relationship in relationships:

                if not isinstance(relationship, dict):

                    rejected_relationships += 1
                    continue

                candidate = create_candidate(
                    passage,
                    relationship,
                    candidate_index
                )

                if candidate is None:

                    rejected_relationships += 1
                    continue

                candidates.append(candidate)

                candidate_index += 1
                accepted_this_passage += 1

            print(
                f"  Model relationships: {len(relationships)}"
            )

            print(
                f"  Accepted candidates: {accepted_this_passage}"
            )

        except Exception as error:

            failed_passages += 1

            print("  ERROR:", str(error))

            raw_responses.append({
                "evaluation_id": passage["evaluation_id"],
                "passage_id": passage["passage_id"],
                "source_label_id": passage["source_label_id"],
                "source_field": passage["source_field"],
                "error": str(error)
            })

        time.sleep(0.2)

    # -----------------------------------------------------
    # SAVE CANDIDATES
    # -----------------------------------------------------

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            candidates,
            file,
            ensure_ascii=False,
            indent=2
        )

    # -----------------------------------------------------
    # SAVE RAW RESPONSES
    # -----------------------------------------------------

    with open(
        RAW_OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            raw_responses,
            file,
            ensure_ascii=False,
            indent=2
        )

    # -----------------------------------------------------
    # SUMMARY
    # -----------------------------------------------------

    print("\n" + "=" * 60)
    print("EXTRACTION COMPLETED")
    print("=" * 60)

    print("Input passages:", len(df))
    print("Successful passages:", successful_passages)
    print("Failed passages:", failed_passages)
    print("Accepted candidates:", len(candidates))
    print("Rejected relationships:", rejected_relationships)

    print("\nCandidate relation distribution:")

    if candidates:

        relation_counts = {}

        for candidate in candidates:

            relation = candidate["relation"]

            relation_counts[relation] = (
                relation_counts.get(relation, 0) + 1
            )

        for relation, count in relation_counts.items():

            print(f"{relation}: {count}")

    print("\nSaved files:")
    print(OUTPUT_FILE)
    print(RAW_OUTPUT_FILE)


if __name__ == "__main__":
    main()


import json
import re
import unicodedata
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"

GOLD_FILE = PROCESSED / "task2_evaluation_gold_annotations.csv"
PASSAGES_FILE = PROCESSED / "task2_evaluation_passages_50.csv"

RULE_FILE = PROCESSED / "task2_rule_based_candidates_v11.json"
LLM_FILE = PROCESSED / "task2_llm_candidates_qwen35_4b.json"
RAW_FILE = PROCESSED / "task2_llm_raw_responses_qwen35_4b.json"

METRICS_FILE = PROCESSED / "task2_comparison_evaluation_metrics.json"
DETAIL_FILE = PROCESSED / "task2_comparison_evaluation_details.csv"

TARGET_ALIASES = {
    "osteoarthritis of the knee": "osteoarthritis",
    "osteoarthritis of the knees": "osteoarthritis",
}


def normalize_text(value):
    if pd.isna(value):
        return ""

    value = unicodedata.normalize("NFKC", str(value))
    value = value.lower().strip()
    value = re.sub(r"[^\w\s]", " ", value)
    return re.sub(r"\s+", " ", value)


def normalize_target(value, use_aliases=False):
    target = normalize_text(value)

    if use_aliases:
        target = TARGET_ALIASES.get(target, target)

    return target


def calculate_metrics(gold, predicted):
    tp = len(gold & predicted)
    fp = len(predicted - gold)
    fn = len(gold - predicted)

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )

    return {
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def evaluate_method(candidates, method_name, passage_to_evaluation,
                    eligible_ids, gold_strict, gold_normalized):

    predicted_strict = set()
    predicted_normalized = set()
    raw_count = 0
    duplicate_count = 0
    seen = set()

    for candidate in candidates:
        passage_id = candidate.get("passage_id")
        evaluation_id = passage_to_evaluation.get(passage_id)

        if evaluation_id not in eligible_ids:
            continue

        relation = normalize_text(candidate.get("relation"))
        target = normalize_target(candidate.get("object"))

        if not relation or not target:
            continue

        raw_count += 1
        triple = (evaluation_id, relation, target)

        if triple in seen:
            duplicate_count += 1

        seen.add(triple)
        predicted_strict.add(triple)

        normalized_target = normalize_target(
            candidate.get("object"), use_aliases=True
        )
        predicted_normalized.add(
            (evaluation_id, relation, normalized_target)
        )

    results = {
        "method": method_name,
        "raw_prediction_count": raw_count,
        "unique_predicted_triples": len(predicted_strict),
        "duplicate_predictions": duplicate_count,
        "strict_matching": calculate_metrics(
            gold_strict, predicted_strict
        ),
        "normalized_matching": calculate_metrics(
            gold_normalized, predicted_normalized
        ),
        "passages_with_predictions": len({
            item[0] for item in predicted_strict
        }),
    }

    return results, predicted_strict


def main():
    print("Loading files...")

    gold_df = pd.read_csv(GOLD_FILE)
    passages_df = pd.read_csv(PASSAGES_FILE)

    rule_candidates = load_json(RULE_FILE)
    llm_candidates = load_json(LLM_FILE)
    raw_responses = load_json(RAW_FILE)

    if not all(isinstance(x, list) for x in [
        rule_candidates, llm_candidates, raw_responses
    ]):
        raise ValueError("Candidate and raw response files must contain lists.")

    # Only successfully processed LLM passages are eligible
    successful_ids = {
        item["evaluation_id"]
        for item in raw_responses
        if "parsed_response" in item
        and item.get("evaluation_id")
    }

    all_ids = set(passages_df["evaluation_id"])

    uncertain_ids = set(
        gold_df.loc[
            gold_df["annotation_status"] == "UNCERTAIN",
            "evaluation_id"
        ].dropna()
    )

    common_ids = successful_ids & all_ids
    eligible_ids = common_ids - uncertain_ids

    evaluation_to_passage = dict(
        zip(passages_df["evaluation_id"], passages_df["passage_id"])
    )

    passage_to_evaluation = {
        passage_id: evaluation_id
        for evaluation_id, passage_id in evaluation_to_passage.items()
    }

    # Gold triples restricted to the common evaluation subset
    gold_strict = set()
    gold_normalized = set()

    for _, row in gold_df.iterrows():
        evaluation_id = row["evaluation_id"]

        if row["annotation_status"] != "ANNOTATED":
            continue

        if evaluation_id not in eligible_ids:
            continue

        relation = normalize_text(row["relation"])
        target = normalize_target(row["target"])

        if not relation or not target:
            continue

        gold_strict.add((evaluation_id, relation, target))

        normalized_target = normalize_target(
            row["target"], use_aliases=True
        )
        gold_normalized.add(
            (evaluation_id, relation, normalized_target)
        )

    print("Evaluating Rule-Based...")
    rule_results, rule_predictions = evaluate_method(
        rule_candidates,
        "Rule-Based v11",
        passage_to_evaluation,
        eligible_ids,
        gold_strict,
        gold_normalized,
    )

    print("Evaluating LLM...")
    llm_results, llm_predictions = evaluate_method(
        llm_candidates,
        "Qwen 3.5 4B",
        passage_to_evaluation,
        eligible_ids,
        gold_strict,
        gold_normalized,
    )

    # Detailed comparison
    details = []

    for triple in sorted(
        gold_strict | rule_predictions | llm_predictions
    ):
        evaluation_id, relation, target = triple

        in_gold = triple in gold_strict
        in_rule = triple in rule_predictions
        in_llm = triple in llm_predictions

        details.append({
            "evaluation_id": evaluation_id,
            "relation": relation,
            "target": target,
            "in_gold": in_gold,
            "in_rule_based": in_rule,
            "in_llm": in_llm,
            "rule_outcome": (
                "TP" if in_gold and in_rule
                else "FP" if in_rule
                else "FN" if in_gold
                else "TN"
            ),
            "llm_outcome": (
                "TP" if in_gold and in_llm
                else "FP" if in_llm
                else "FN" if in_gold
                else "TN"
            ),
        })

    pd.DataFrame(details).to_csv(
        DETAIL_FILE, index=False, encoding="utf-8-sig"
    )

    report = {
        "evaluation_type": "Fair comparison on common successful passages",
        "total_sample_passages": len(all_ids),
        "llm_successful_passages": len(successful_ids),
        "llm_failed_passages": len(all_ids - successful_ids),
        "llm_technical_coverage": round(
            len(successful_ids) / len(all_ids), 4
        ) if all_ids else 0,
        "common_passages": len(common_ids),
        "uncertain_passages_in_common_subset": len(
            common_ids & uncertain_ids
        ),
        "eligible_common_passages": len(eligible_ids),
        "gold_positive_triples": len(gold_strict),
        "rule_based": rule_results,
        "llm": llm_results,
        "limitations": [
            "Both methods are evaluated on the same LLM-successful passages.",
            "Failed LLM generations are not treated as empty predictions.",
            "Uncertain gold passages are excluded from precision, recall and F1.",
            "Normalized matching uses explicitly documented target aliases.",
            "LLM technical coverage is reported separately from extraction quality.",
            "Gold annotations are model-assisted/manual and require independent expert validation.",
            "Entity resolution accuracy is not evaluated separately.",
            "The 50-passage sample is not sufficient to establish general performance."
        ]
    }

    with open(METRICS_FILE, "w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)

    print("\n=== TASK 2 FAIR COMPARISON ===")
    print("Total sample passages:", report["total_sample_passages"])
    print("LLM successful passages:", report["llm_successful_passages"])
    print("LLM failed passages:", report["llm_failed_passages"])
    print("LLM technical coverage:", report["llm_technical_coverage"])
    print("Common passages:", report["common_passages"])
    print("Eligible common passages:", report["eligible_common_passages"])
    print("Gold positive triples:", report["gold_positive_triples"])

    for result in [rule_results, llm_results]:
        print("\n---", result["method"], "---")
        print("Predictions:", result["raw_prediction_count"])
        print("Unique triples:", result["unique_predicted_triples"])
        print("Strict:", json.dumps(
            result["strict_matching"], indent=2
        ))
        print("Normalized:", json.dumps(
            result["normalized_matching"], indent=2
        ))

    print("\nSaved:")
    print(METRICS_FILE)
    print(DETAIL_FILE)


if __name__ == "__main__":
    main()

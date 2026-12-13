
import json
import re
import unicodedata
from pathlib import Path
from collections import Counter

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"

GOLD_FILE = PROCESSED / "task2_evaluation_gold_annotations.csv"
PASSAGES_FILE = PROCESSED / "task2_evaluation_passages_50.csv"
CANDIDATES_FILE = PROCESSED / "task2_rule_based_candidates_v11.json"

METRICS_FILE = PROCESSED / "task2_rule_based_evaluation_metrics.json"
DETAIL_FILE = PROCESSED / "task2_rule_based_evaluation_details.csv"


# Only explicitly justified equivalences are included.
# Strict results always use exact normalized text matching.
TARGET_ALIASES = {
    "osteoarthritis of the knee": "osteoarthritis",
    "osteoarthritis of the knees": "osteoarthritis",
}


def normalize_text(value):
    if pd.isna(value):
        return ""

    text = unicodedata.normalize("NFKC", str(value))
    text = text.lower().strip()
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text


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
        if precision + recall
        else 0.0
    )

    return {
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def main():
    print("Loading evaluation data...")

    gold_df = pd.read_csv(GOLD_FILE)
    passages_df = pd.read_csv(PASSAGES_FILE)

    with open(CANDIDATES_FILE, "r", encoding="utf-8") as file:
        candidates = json.load(file)

    if not isinstance(candidates, list):
        raise ValueError("Candidate JSON must contain a list.")

    evaluation_to_passage = dict(
        zip(passages_df["evaluation_id"], passages_df["passage_id"])
    )

    passage_to_evaluation = {
        passage_id: evaluation_id
        for evaluation_id, passage_id in evaluation_to_passage.items()
    }

    # Identify uncertain passages.
    uncertain_ids = set(
        gold_df.loc[
            gold_df["annotation_status"] == "UNCERTAIN",
            "evaluation_id"
        ].dropna()
    )

    # Passage-level status.
    passage_status = (
        gold_df.groupby("evaluation_id")["annotation_status"]
        .apply(lambda values: set(values.dropna()))
        .to_dict()
    )

    # Positive gold triples.
    gold_strict = set()
    gold_normalized = set()

    for _, row in gold_df.iterrows():
        if row["annotation_status"] != "ANNOTATED":
            continue

        relation = normalize_text(row["relation"])
        target_strict = normalize_target(row["target"])
        target_normalized = normalize_target(
            row["target"], use_aliases=True
        )

        evaluation_id = row["evaluation_id"]

        if not relation or not target_strict:
            continue

        gold_strict.add(
            (evaluation_id, relation, target_strict)
        )

        gold_normalized.add(
            (evaluation_id, relation, target_normalized)
        )

    # Predicted triples, excluding uncertain passages.
    predicted_strict = set()
    predicted_normalized = set()

    raw_prediction_count = 0
    duplicate_count = 0
    excluded_uncertain_count = 0

    seen_strict = set()

    for candidate in candidates:
        passage_id = candidate.get("passage_id")
        evaluation_id = passage_to_evaluation.get(passage_id)

        if evaluation_id is None:
            continue

        if evaluation_id in uncertain_ids:
            excluded_uncertain_count += 1
            continue

        relation = normalize_text(candidate.get("relation"))
        target_strict = normalize_target(candidate.get("object"))
        target_normalized = normalize_target(
            candidate.get("object"), use_aliases=True
        )

        if not relation or not target_strict:
            continue

        raw_prediction_count += 1

        triple = (evaluation_id, relation, target_strict)

        if triple in seen_strict:
            duplicate_count += 1

        seen_strict.add(triple)

        predicted_strict.add(triple)
        predicted_normalized.add(
            (evaluation_id, relation, target_normalized)
        )

    # Calculate metrics by relation.
    relations = ["TREATS", "CAUSES", "INTERACTS_WITH"]

    results = {
        "strict_matching": {},
        "normalized_matching": {},
    }

    for relation in relations:
        relation_key = normalize_text(relation)

        strict_gold = {
            item for item in gold_strict if item[1] == relation_key
        }
        strict_predicted = {
            item for item in predicted_strict if item[1] == relation_key
        }

        normalized_gold = {
            item for item in gold_normalized if item[1] == relation_key
        }
        normalized_predicted = {
            item for item in predicted_normalized if item[1] == relation_key
        }

        results["strict_matching"][relation] = calculate_metrics(
            strict_gold, strict_predicted
        )

        results["normalized_matching"][relation] = calculate_metrics(
            normalized_gold, normalized_predicted
        )

    results["strict_matching"]["MICRO_AVERAGE"] = calculate_metrics(
        gold_strict, predicted_strict
    )

    results["normalized_matching"]["MICRO_AVERAGE"] = calculate_metrics(
        gold_normalized, predicted_normalized
    )

    # Passage coverage.
    all_evaluation_ids = set(passages_df["evaluation_id"])

    predicted_passage_ids = {
        passage_to_evaluation[candidate["passage_id"]]
        for candidate in candidates
        if candidate.get("passage_id") in passage_to_evaluation
        and passage_to_evaluation[candidate["passage_id"]] not in uncertain_ids
    }

    eligible_passages = all_evaluation_ids - uncertain_ids

    # Detailed triple comparison.
    details = []

    for triple in sorted(gold_strict | predicted_strict):
        evaluation_id, relation, target = triple

        in_gold = triple in gold_strict
        in_prediction = triple in predicted_strict

        if in_gold and in_prediction:
            outcome = "TP"
        elif in_prediction:
            outcome = "FP"
        else:
            outcome = "FN"

        details.append({
            "evaluation_id": evaluation_id,
            "relation": relation,
            "target": target,
            "in_gold": in_gold,
            "in_prediction": in_prediction,
            "outcome": outcome,
        })

    pd.DataFrame(details).to_csv(
        DETAIL_FILE, index=False, encoding="utf-8-sig"
    )

    report = {
        "evaluation_type": "Rule-based extraction evaluation",
        "gold_passages": len(all_evaluation_ids),
        "uncertain_passages_excluded": len(uncertain_ids),
        "eligible_passages": len(eligible_passages),
        "passages_with_predictions": len(
            predicted_passage_ids & eligible_passages
        ),
        "passages_without_predictions": len(
            eligible_passages - predicted_passage_ids
        ),
        "gold_positive_triples": len(gold_strict),
        "predicted_unique_triples": len(predicted_strict),
        "raw_prediction_count": raw_prediction_count,
        "duplicate_prediction_count": duplicate_count,
        "predictions_excluded_from_uncertain_passages": (
            excluded_uncertain_count
        ),
        "strict_matching": results["strict_matching"],
        "normalized_matching": results["normalized_matching"],
        "limitations": [
            "Evaluation is based on a manually annotated 50-passage sample.",
            "Uncertain passages are excluded from metrics.",
            "No relation is inferred from entity co-occurrence alone.",
            "Normalized matching uses only explicitly documented aliases.",
            "Entity resolution accuracy is not measured by this script.",
            "The gold annotations require independent expert validation."
        ]
    }

    with open(METRICS_FILE, "w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)

    print("\n=== TASK 2 RULE-BASED EVALUATION ===")
    print("Gold passages:", report["gold_passages"])
    print("Uncertain passages excluded:", report["uncertain_passages_excluded"])
    print("Eligible passages:", report["eligible_passages"])
    print("Passages with predictions:", report["passages_with_predictions"])
    print("Passages without predictions:", report["passages_without_predictions"])
    print("Gold positive triples:", report["gold_positive_triples"])
    print("Predicted unique triples:", report["predicted_unique_triples"])
    print("Duplicate predictions:", report["duplicate_prediction_count"])

    print("\n=== STRICT MATCHING ===")
    print(json.dumps(results["strict_matching"], indent=2))

    print("\n=== NORMALIZED MATCHING ===")
    print(json.dumps(results["normalized_matching"], indent=2))

    print("\nSaved:")
    print(METRICS_FILE)
    print(DETAIL_FILE)


if __name__ == "__main__":
    main()

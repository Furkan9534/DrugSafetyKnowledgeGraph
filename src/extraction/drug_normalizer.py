
import json
from pathlib import Path
from collections import Counter


# ==================================================
# PATHS
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

GENERIC_MAPPING_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "task2_record_level_drug_mappings.json"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "task2_normalization_audit.json"
)


# ==================================================
# CANONICAL INGREDIENT MAPPING
# ==================================================

GENERIC_TO_INGREDIENTS = {

    # Single active ingredients

    "IBUPROFEN": ["IBUPROFEN"],
    "ASPIRIN": ["ASPIRIN"],
    "DICLOFENAC SODIUM": ["DICLOFENAC"],
    "DICLOFENAC POTASSIUM": ["DICLOFENAC"],
    "NAPROXEN": ["NAPROXEN"],
    "NAPROXEN SODIUM": ["NAPROXEN"],
    "DICLOFENAC EPOLAMINE": ["DICLOFENAC"],

    # Formulation variations

    "NAPROXEN SODIUM 220MG": ["NAPROXEN"],
    "DICLOFENAC SODIUM TOPICAL GEL, 1%": ["DICLOFENAC"],
    "DICLOFENAC SODIUM TOPICAL SOLUTION": ["DICLOFENAC"],
    "DICLOFENAC SODIUM TOPICAL": ["DICLOFENAC"],
    "DICLOFENAC POTASSIUM TABLETS": ["DICLOFENAC"],
    "DICLOFENAC POTASSIUM, FILM COATED": ["DICLOFENAC"],
    "IBUPROFEN TABLET, FILM-COATED": ["IBUPROFEN"],
    "IBUPROFEN TABLETS USP, 200MG": ["IBUPROFEN"],
    "IBUPROFEN TABLETS": ["IBUPROFEN"],
    "IBUPROFEN CAPSULE": ["IBUPROFEN"],
    "NAPROXEN ORAL": ["NAPROXEN"],

    # Combination products

    "ACETAMINOPHEN, ASPIRIN, CAFFEINE": [
        "ACETAMINOPHEN",
        "ASPIRIN",
        "CAFFEINE"
    ],

    "ACETAMINOPHEN AND IBUPROFEN": [
        "ACETAMINOPHEN",
        "IBUPROFEN"
    ],

    "ACETAMINOPHEN, ASPIRIN AND CAFFEINE": [
        "ACETAMINOPHEN",
        "ASPIRIN",
        "CAFFEINE"
    ],

    "ACETAMINOPHEN, ASPIRIN (NSAID), AND CAFFEINE": [
        "ACETAMINOPHEN",
        "ASPIRIN",
        "CAFFEINE"
    ],

    "ACETAMINOPHEN, ASPIRIN (NSAID), CAFFEINE": [
        "ACETAMINOPHEN",
        "ASPIRIN",
        "CAFFEINE"
    ],

    "ACETAMINOPHEN, IBUPROFEN": [
        "ACETAMINOPHEN",
        "IBUPROFEN"
    ],

    "ASPIRIN, CAFFEINE": [
        "ASPIRIN",
        "CAFFEINE"
    ],

    "ASPIRIN AND CAFFEINE": [
        "ASPIRIN",
        "CAFFEINE"
    ],

    "ASPIRIN,CAFFEINE": [
        "ASPIRIN",
        "CAFFEINE"
    ],

    "DICLOFENAC SODIUM AND MISOPROSTOL": [
        "DICLOFENAC",
        "MISOPROSTOL"
    ],

    "DICLOFENAC SODIUM/MISOPROSTOL": [
        "DICLOFENAC",
        "MISOPROSTOL"
    ],

    "DICLOFENAC SODIUM, METHYL SALICYLATE": [
        "DICLOFENAC",
        "METHYL SALICYLATE"
    ],

    "DICLOFENAC SODIUM, CAMPHOR AND MENTHOL": [
        "DICLOFENAC",
        "CAMPHOR",
        "MENTHOL"
    ],

    "DICLOFENAC SODIUM, KINESIOLOGY TAPE": [
        "DICLOFENAC"
    ],

    "DICLOFENAC SODIUM, CAPSAICIN": [
        "DICLOFENAC",
        "CAPSAICIN"
    ],

    "DICLOFENAC SODIUM AND MENTHOL, METHYL SALICYLATE": [
        "DICLOFENAC",
        "MENTHOL",
        "METHYL SALICYLATE"
    ],

    "NAPROXEN SODIUM AND PSEUDOEPHEDRINE HYDROCHLORIDE": [
        "NAPROXEN",
        "PSEUDOEPHEDRINE"
    ],

    "IBUPROFEN AND PSEUDOEPHEDRINE HCL": [
        "IBUPROFEN",
        "PSEUDOEPHEDRINE"
    ],

    "IBUPROFEN, PSEUDOEPHEDRINE HYDROCHLORIDE": [
        "IBUPROFEN",
        "PSEUDOEPHEDRINE"
    ],

    "NAPROXEN AND ESOMEPRAZOLE MAGNESIUM": [
        "NAPROXEN",
        "ESOMEPRAZOLE"
    ],

    "NAPROXEN SODIUM AND DIPHENHYDRAMINE HCL": [
        "NAPROXEN",
        "DIPHENHYDRAMINE"
    ],

    "DIPHENHYDRAMINE CITRATE, IBUPROFEN": [
        "DIPHENHYDRAMINE",
        "IBUPROFEN"
    ],

    "DICLOFENAC SODIUM AND MISOPROSTOL": [
        "DICLOFENAC",
        "MISOPROSTOL"
    ],

    "ASPIRIN, CHLORPHENIRAMINE MALEATE, PHENYLEPHRINE BITARTRATE": [
        "ASPIRIN",
        "CHLORPHENIRAMINE",
        "PHENYLEPHRINE"
    ],

    "ASPIRIN AND EXTENDED-RELEASE DIPYRIDAMOLE": [
        "ASPIRIN",
        "DIPYRIDAMOLE"
    ],

    "ASPIRIN, ANHYDROUS CITRIC ACID, SODIUM BICARBONATE": [
        "ASPIRIN",
        "CITRIC ACID",
        "SODIUM BICARBONATE"
    ],

    "ASPIRIN, SODIUM BICARBONATE, CITRIC ACID TABLET": [
        "ASPIRIN",
        "SODIUM BICARBONATE",
        "CITRIC ACID"
    ],

    "HYDROCORTISONE, BACITRACIN ZINC, NEOMYCIN SULFATE, POLYMYXIN B SULFATE, IBUPROFEN": [
        "HYDROCORTISONE",
        "BACITRACIN",
        "NEOMYCIN",
        "POLYMYXIN B",
        "IBUPROFEN"
    ],

    # Aspirin variations

    "BUFFERED ASPIRIN": ["ASPIRIN"],

    "ASPIRIN LOW DOSE CHEWABLE ORANGE PAIN RELIEVER": [
        "ASPIRIN"
    ],

    "ACETAMINOPHEN, ASPIRIN, CAFFEINE TABLET": [
        "ACETAMINOPHEN",
        "ASPIRIN",
        "CAFFEINE"
    ],

    "EXTRA STRENGHT HEADACHE RELIEF- ACETAMINOPHEN, ASPIRIN, CAFFEINE TABLET": [
        "ACETAMINOPHEN",
        "ASPIRIN",
        "CAFFEINE"
    ],
"ACETAMINOPHEN, ASPIRIN, AND CAFFEINE": [
    "ACETAMINOPHEN",
    "ASPIRIN",
    "CAFFEINE"
],

"IBUPROFEN, ACETAMINOPHEN TABLET, FILM COATED": [
    "IBUPROFEN",
    "ACETAMINOPHEN"
],

    "BAYER ASPIRIN EXTRA STRENGTH": ["ASPIRIN"],
}


# ==================================================
# MANUAL REVIEW RULES
# ==================================================

REVIEW_REQUIRED_GENERIC_NAMES = {
    "DICLOFENAC SODIUM, KINESIOLOGY TAPE",
    "HYDROCORTISONE, BACITRACIN ZINC, NEOMYCIN SULFATE, POLYMYXIN B SULFATE, IBUPROFEN",
    "BAYER ASPIRIN EXTRA STRENGTH"
}


# ==================================================
# NORMALIZATION FUNCTIONS
# ==================================================

def clean_name(value):

    if not isinstance(value, str):
        return ""

    return " ".join(value.upper().split())


def normalize_generic_name(generic_name):

    normalized = clean_name(generic_name)

    ingredients = GENERIC_TO_INGREDIENTS.get(normalized)

    if ingredients is None:

        return {
            "original_name": generic_name,
            "canonical_ingredients": [],
            "status": "UNMAPPED"
        }

    status = (
        "REVIEW_REQUIRED"
        if normalized in REVIEW_REQUIRED_GENERIC_NAMES
        else "MAPPED"
    )

    return {
        "original_name": generic_name,
        "canonical_ingredients": ingredients,
        "status": status
    }


# ==================================================
# MAIN AUDIT
# ==================================================

def main():

    print("=" * 60)
    print("TASK 2 - DRUG NORMALIZATION")
    print("=" * 60)

    with open(
        GENERIC_MAPPING_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        brand_mappings = json.load(file)

    results = []

    for item in brand_mappings:

        brand_name = item["brand_name"]

        generic_names = item["generic_names"]

        normalized_results = [
            normalize_generic_name(name)
            for name in generic_names
        ]

        all_ingredients = sorted({
            ingredient
            for result in normalized_results
            for ingredient in result["canonical_ingredients"]
        })

        if not all_ingredients:

            status = "UNMAPPED"

        elif len(generic_names) > 1:

            status = "REVIEW_REQUIRED"

        elif any(
            result["status"] == "REVIEW_REQUIRED"
            for result in normalized_results
        ):

            status = "REVIEW_REQUIRED"

        else:

            status = "MAPPED"

        results.append({
            "product_name": brand_name,
            "generic_names": generic_names,
            "canonical_ingredients": all_ingredients,
            "status": status
        })

    # Summary
    status_counts = Counter(
        item["status"] for item in results
    )

    ingredient_counts = Counter(
        ingredient
        for item in results
        for ingredient in item["canonical_ingredients"]
    )

    output = {
        "metadata": {
            "total_brand_names": len(results),
            "mapped": status_counts["MAPPED"],
            "review_required": status_counts["REVIEW_REQUIRED"],
            "unmapped": status_counts["UNMAPPED"],
            "normalization_dictionary_entries": len(
                GENERIC_TO_INGREDIENTS
            )
        },
        "results": results,
        "ingredient_frequency": dict(
            ingredient_counts.most_common()
        )
    }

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
            output,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n========== RESULTS ==========")

    print(f"Brand names: {len(results)}")
    print(f"Mapped: {status_counts['MAPPED']}")
    print(f"Review required: {status_counts['REVIEW_REQUIRED']}")
    print(f"Unmapped: {status_counts['UNMAPPED']}")

    print("\n========== UNMAPPED GENERIC NAMES ==========")

    unmapped = set()

    for item in results:

        if item["status"] == "UNMAPPED":

            unmapped.update(item["generic_names"])

    for name in sorted(unmapped):
        print(f"- {name}")

    print("\n========== TOP CANONICAL INGREDIENTS ==========")

    for ingredient, count in ingredient_counts.most_common(20):

        print(f"{ingredient}: {count}")

    print("\n========== REVIEW REQUIRED PRODUCTS ==========")

    for item in results:

        if item["status"] == "REVIEW_REQUIRED":
            print(f"\nProduct: {item['product_name']}")
            print(f"Generic names: {item['generic_names']}")
            print(
                "Canonical ingredients: "
                f"{item['canonical_ingredients']}"
            )


    print("\n========== OUTPUT ==========")
    print(OUTPUT_FILE)

    print("\nSUCCESS")


if __name__ == "__main__":
    main()

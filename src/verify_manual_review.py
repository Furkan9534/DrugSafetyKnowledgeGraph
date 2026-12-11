
import pandas as pd
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent

REVIEW_FILE = PROJECT_DIR / "data" / "processed" / "manual_review_sample.csv"
REPORT_FILE = PROJECT_DIR / "data" / "processed" / "manual_review_verification.csv"

# Load manual review sheet
review = pd.read_csv(REVIEW_FILE)

# Normalize review decisions
review["review_decision"] = (
    review["review_decision"]
    .fillna("")
    .astype(str)
    .str.strip()
    .str.upper()
)

# Check reviewer notes
review["reviewer_notes"] = (
    review["reviewer_notes"]
    .fillna("")
    .astype(str)
    .str.strip()
)

review["verification_status"] = "CONFIRMED"

review.loc[
    review["review_decision"] != "CONFIRMED",
    "verification_status"
] = "NOT_CONFIRMED"

review.loc[
    review["reviewer_notes"] == "",
    "verification_status"
] = "MISSING_REVIEWER_NOTES"

# Save detailed report
review.to_csv(REPORT_FILE, index=False, encoding="utf-8-sig")

# Summary
total = len(review)
confirmed = (review["verification_status"] == "CONFIRMED").sum()
not_confirmed = (review["verification_status"] == "NOT_CONFIRMED").sum()
missing_notes = (review["verification_status"] == "MISSING_REVIEWER_NOTES").sum()

print("\n========== MANUAL REVIEW VERIFICATION ==========")
print("Total reviewed annotations:", total)
print("Fully confirmed with notes:", confirmed)
print("Not confirmed:", not_confirmed)
print("Missing reviewer notes:", missing_notes)

if total > 0:
    print(f"Completion percentage: {confirmed / total * 100:.1f}%")

print("\nReport saved to:", REPORT_FILE)

if total == 24 and confirmed == 24:
    print("\nSUCCESS: All 24 annotations are manually confirmed with reviewer notes.")
else:
    print("\nWARNING: Manual review is incomplete.")
    print(
        review[review["verification_status"] != "CONFIRMED"][
            ["drug", "relation", "target", "review_decision", "reviewer_notes"]
        ].to_string(index=False)
    )

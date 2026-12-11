
import json
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]

JSON_FILE = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "task2_rule_based_candidates_v5.json"
)

BACKUP_FILE = JSON_FILE.with_suffix(".json.bak")

# Read original content
raw_text = JSON_FILE.read_text(encoding="utf-8")

# Remove only the unexpected prefix
if raw_text.startswith("cls\r\n"):
    cleaned_text = raw_text[5:]
elif raw_text.startswith("cls\n"):
    cleaned_text = raw_text[4:]
else:
    raise ValueError(
        "Unexpected prefix. Original file was not modified."
    )

# Validate JSON before modifying the original
data = json.loads(cleaned_text)

# Preserve original file as backup
BACKUP_FILE.write_text(
    raw_text,
    encoding="utf-8"
)

# Write validated JSON
JSON_FILE.write_text(
    json.dumps(data, indent=4, ensure_ascii=False),
    encoding="utf-8"
)

print("JSON REPAIR SUCCESS")
print("Candidates:", len(data))
print("Backup:", BACKUP_FILE)
print("Repaired file:", JSON_FILE)

import json
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent

FILE = PROJECT_DIR / "data" / "processed" / "openfda_nsaid_labels_300.json"

with open(FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

print("Root type:", type(data))
print("Root keys:", data.keys() if isinstance(data, dict) else "Not a dictionary")

print("\nFirst item:")
print(data["results"][0])

print("\nFirst item type:")
print(type(data["results"][0]))
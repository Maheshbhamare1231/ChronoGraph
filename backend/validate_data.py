
import json
from pathlib import Path

# Locate the raw data folder
data_folder = Path(__file__).parent.parent / "data" / "raw"

files = [
    "slack_messages.json",
    "github_commits.json",
    "jira_tickets.json"
]

total = 0
all_valid = True

for filename in files:
    file_path = data_folder / filename

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            records = json.load(file)

        if not isinstance(records, list):
            raise ValueError("Expected a JSON list")

        print(f"{filename}: {len(records)} records - VALID")
        total += len(records)

    except FileNotFoundError:
        print(f"{filename}: FILE NOT FOUND")
        all_valid = False

    except (json.JSONDecodeError, ValueError) as error:
        print(f"{filename}: INVALID - {error}")
        all_valid = False

print("\n------------------------------")
print(f"Total valid records: {total}")

if all_valid and total == 17:
    print("DAY 2 DATA VALIDATION SUCCESSFUL!")
else:
    print("VALIDATION NEEDS ATTENTION.")

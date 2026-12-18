from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "README.md",
    "CONTRIBUTING.md",
    "CHANGELOG.md",
    "docs/product-requirements.md",
    "docs/architecture.md",
    "docs/database-design.md",
]

missing = [name for name in REQUIRED if not (ROOT / name).is_file()]
if missing:
    print("Missing required project files:")
    for name in missing:
        print(f"- {name}")
    sys.exit(1)

empty = [name for name in REQUIRED if not (ROOT / name).read_text(encoding="utf-8").strip()]
if empty:
    print("Empty required project files:")
    for name in empty:
        print(f"- {name}")
    sys.exit(1)

print("Project documentation checks passed.")

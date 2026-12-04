"""Run all four independent examples, reporting one JSON document."""
import json
from pathlib import Path
import subprocess
import sys

DEMOS = ("decision_receipt", "action_permission", "human_handoff", "recovery_card")
ROOT = Path(__file__).resolve().parent


def main():
    report = {}
    for name in DEMOS:
        result = subprocess.run(
            [sys.executable, str(ROOT / (name + ".py"))],
            capture_output=True, check=True, text=True, timeout=10,
        )
        report[name] = json.loads(result.stdout)
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

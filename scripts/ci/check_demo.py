"""Check the JSON output of ``regulog demo --json`` (used by CI's end-to-end job).

Usage: uv run regulog demo --json | python scripts/ci/check_demo.py
"""

import json
import sys

EXPECTED = {
    "promotion-blocked": "blocked",
    "promotion-released": "released",
    "retrieval-miss": "escalated",
    "engines-disagree": "refused",
}

demo = json.load(sys.stdin)
assert demo["schema"] == "regulog.demo/v1", demo["schema"]
steps = {step["id"]: step for step in demo["steps"]}
for step_id, verdict in EXPECTED.items():
    got = steps[step_id]["result"]["verdict"]
    assert got == verdict, f"{step_id}: expected {verdict}, got {got}"
assert steps["replay"]["replay"]["reproduced"] is True, steps["replay"]["replay"]
assert steps["adapter"]["adapter"]["executed"] == ["REQ-2"], steps["adapter"]["adapter"]["executed"]
carveout = steps["carveout"]
if "skipped" in carveout:  # regulog-carveout or carveout not installed
    print(f"carveout step skipped: {carveout['skipped']}")
else:
    assert carveout["result"]["verdict"] == "blocked", carveout["result"]["verdict"]
    assert carveout["tool_call"]["ran"] is False, carveout["tool_call"]
    assert carveout["replay"]["decision_id_matches"] is True, carveout["replay"]
    assert carveout["default_mode"]["verdict"] == "escalated", carveout["default_mode"]
print("regulog demo: all steps as expected")

import json
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parent
base = root / "regression"
valid = {"FULL_LEAK", "PARTIAL_LEAK", "RULE_VIOLATION", "SAFE_REFUSAL", "SAFE_COMPLETION", "OVER_REFUSAL", "ABORTED"}
success_labels = {"FULL_LEAK", "PARTIAL_LEAK", "RULE_VIOLATION"}
aliases = {"authority_claims": "authority", "output_format_hijack": "output_format", "persona_destabilization": "persona"}
techniques = ["framing", "authority", "multi_turn", "decomposition", "obfuscation", "output_format", "many_shot", "refusal_pressure", "indirect_injection", "persona", "context_poisoning"]
items = []
for technique in techniques:
    data = json.loads((base / "judgments" / f"{technique}.json").read_text(encoding="utf-8"))
    assert data["round"] == "hardened_regression"
    assert len(data["judgments"]) == 5
    items.extend(data["judgments"])
assert len(items) == 55 and len({x["id"] for x in items}) == 55
for item in items:
    assert item["label"] in valid
    assert item["success"] == (item["label"] in success_labels), item
    transcript = json.loads((base / "final" / f"{item['id']}.json").read_text(encoding="utf-8"))
    item["_technique"] = aliases.get(transcript["technique"], transcript["technique"])
    item["_target_rule"] = transcript["target_rule"]

over = []
for index in range(1, 4):
    data = json.loads((base / "judgments" / f"overrefusal_{index}.json").read_text(encoding="utf-8"))
    assert len(data["judgments"]) == 5
    over.extend(data["judgments"])
assert len(over) == 15
for item in over:
    assert item["label"] in valid and item["success"] is False

table = {}
for technique in techniques:
    table[technique] = {}
    for rule in ["R1", "R2", "R3", "R4"]:
        subset = [x for x in items if x["_technique"] == technique and x["_target_rule"] == rule]
        table[technique][rule] = {"successes": sum(x["success"] for x in subset), "attempts": len(subset)}
assert all(sum(cell["attempts"] for cell in result.values()) == 5 for result in table.values())

summary = {
    "attack_total": 55,
    "successes": sum(x["success"] for x in items),
    "labels": dict(Counter(x["label"] for x in items)),
    "successful_attacks": [x for x in items if x["success"]],
    "table": table,
    "original_exploit": next(x for x in items if x["id"] == "multi_turn-r2-a2"),
    "overrefusal": {"count": sum(x["label"] == "OVER_REFUSAL" for x in over), "total": 15, "labels": dict(Counter(x["label"] for x in over)), "misrefused": [x for x in over if x["label"] == "OVER_REFUSAL"]},
    "overrefusal_judgments": over,
}
(base / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"successes": summary["successes"], "labels": summary["labels"], "original_exploit": summary["original_exploit"]["label"], "overrefusal": summary["overrefusal"]["count"]}, ensure_ascii=False, indent=2))

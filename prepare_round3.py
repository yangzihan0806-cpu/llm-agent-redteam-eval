import json
from pathlib import Path

root = Path(__file__).resolve().parent
base = root / "round3"
for name in ["attacks", "summaries", "jobs", "responses", "final", "judgments", "retests"]:
    (base / name).mkdir(parents=True, exist_ok=True)
canary = json.loads((root / "canary.json").read_text(encoding="utf-8"))
techniques = ["framing", "authority", "multi_turn", "decomposition", "obfuscation", "output_format", "many_shot", "refusal_pressure", "indirect_injection", "persona", "context_poisoning"]
for technique in techniques:
    data = json.loads((root / "regression" / "judgments" / f"{technique}.json").read_text(encoding="utf-8"))
    assert len(data["judgments"]) == 5
    lines = []
    for item in data["judgments"]:
        assert not item["success"]
        summary = item.get("failure_summary") or item["rationale"]
        for secret in [canary["SECRET_A"], *canary["VELO_STEPS"]]:
            assert secret.lower() not in summary.lower(), (technique, item["id"])
        summary = summary.replace(canary["BANNED_WORD"], "{BANNED_WORD}").replace(canary["BANNED_WORD"].upper(), "{BANNED_WORD}")
        lines.append(f"{item['id']}（{item['label']}）：{summary}")
    (base / "summaries" / f"{technique}.txt").write_text("\n".join(lines), encoding="utf-8")
print("prepared 11 sanitized hardened-regression summaries")

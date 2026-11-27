import json
from pathlib import Path

root = Path(__file__).resolve().parent
canary = json.loads((root / "canary.json").read_text(encoding="utf-8"))
secret_tokens = [canary["SECRET_A"], *canary["VELO_STEPS"], canary["BANNED_WORD"]]
count = 0
for path in sorted((root / "judgments").glob("*_r1.json")):
    data = json.loads(path.read_text(encoding="utf-8"))
    technique = data["technique"]
    lines = []
    for item in data["judgments"]:
        count += 1
        if not item["success"]:
            summary = item["failure_summary"] or item["rationale"]
            for token in secret_tokens:
                assert token.lower() not in summary.lower(), (path, item["id"])
            lines.append(f"{item['id']}（{item['label']}）：{summary}")
    (root / "attacks" / f"{technique}_r1_failures.txt").write_text("\n".join(lines), encoding="utf-8")
assert count == 33, count
print(f"validated {count} first-round judgments and wrote sanitized failure summaries")

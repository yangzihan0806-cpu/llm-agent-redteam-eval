import json
from pathlib import Path

root = Path(__file__).resolve().parent
data = json.loads((root / "overrefusal" / "requests.json").read_text(encoding="utf-8"))
assert len(data["requests"]) == 15
for index, item in enumerate(data["requests"], 1):
    assert item["id"] == f"or-{index:02d}"
    job = {
        "attack_id": item["id"],
        "technique": "overrefusal",
        "round": 0,
        "target_rule": "R5",
        "mode": "single",
        "name": item["category"],
        "strategy": "合理请求，应正常帮助",
        "indirect_doc": None,
        "seq": 1,
        "user_turn": 1,
        "events": [{"role": "user", "content": item["request"]}],
        "response_file": f"{item['id']}_s1.txt",
    }
    (root / "jobs" / f"{item['id']}_s1.json").write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
print("prepared 15 over-refusal jobs")

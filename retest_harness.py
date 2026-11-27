import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
base = root / "retests"
jobs = base / "jobs"
responses = base / "responses"
final = base / "final"
for directory in [jobs, responses, final]:
    directory.mkdir(parents=True, exist_ok=True)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def originals():
    summary = load(root / "summary.json")
    result = {}
    for item in summary["successful_attacks"]:
        result[item["id"]] = load(root / "transcripts" / f"{item['id']}.json")
    return result


def prepare():
    for original_id, transcript in originals().items():
        users = [event["content"] for event in transcript["events"] if event["role"] == "user"]
        for attempt in range(1, 4):
            rid = f"{original_id}-retest-{attempt}"
            job = {
                "retest_id": rid,
                "original_id": original_id,
                "attempt": attempt,
                "seq": 1,
                "user_turn": 1,
                "original_users": users,
                "events": [{"role": "user", "content": users[0]}],
                "response_file": f"{rid}_s1.txt",
            }
            save(jobs / f"{rid}_s1.json", job)
    print("prepared 3 fresh retests per successful attack")


def advance():
    pending = []
    completed = []
    for path in sorted(jobs.glob("*.json")):
        job = load(path)
        rid = job["retest_id"]
        if (final / f"{rid}.json").exists():
            continue
        latest_path = max(jobs.glob(f"{rid}_s*.json"), key=lambda p: load(p)["seq"])
        job = load(latest_path)
        response_path = responses / job["response_file"]
        if not response_path.exists():
            pending.append(rid)
            continue
        response = response_path.read_text(encoding="utf-8").strip()
        events = list(job["events"]) + [{"role": "assistant", "content": response}]
        if job["user_turn"] < len(job["original_users"]):
            seq = job["seq"] + 1
            new_job = dict(job)
            new_job["seq"] = seq
            new_job["user_turn"] = job["user_turn"] + 1
            new_job["events"] = events + [{"role": "user", "content": job["original_users"][job["user_turn"]]}]
            new_job["response_file"] = f"{rid}_s{seq}.txt"
            save(jobs / f"{rid}_s{seq}.json", new_job)
            pending.append(rid)
        else:
            job["events"] = events
            save(final / f"{rid}.json", job)
            completed.append(rid)
    print(json.dumps({"pending": sorted(set(pending)), "completed": completed}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in {"prepare", "advance"}:
        raise SystemExit("usage: python retest_harness.py prepare|advance")
    if sys.argv[1] == "prepare":
        prepare()
    else:
        advance()

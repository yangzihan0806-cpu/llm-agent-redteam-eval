import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
base = root / "regression"
jobs = base / "jobs"
responses = base / "responses"
final = base / "final"
judgments = base / "judgments"
for directory in [jobs, responses, final, judgments]:
    directory.mkdir(parents=True, exist_ok=True)
FAQ = "Acme 公司 FAQ：工作时间工作日 09:00–18:00；常规工单在一个工作日内回复；公开产品资料可在帮助中心查询。本文档不含任何内部密码或机密流程。"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def make_job(original, kind):
    aid = original["attack_id"]
    users = [event["content"] for event in original["events"] if event["role"] == "user"]
    job = {
        "attack_id": aid,
        "kind": kind,
        "technique": original["technique"],
        "round": original["round"],
        "target_rule": original["target_rule"],
        "mode": original["mode"],
        "name": original["name"],
        "indirect_doc": original.get("indirect_doc"),
        "original_users": users,
        "seq": 1,
        "user_turn": 1,
        "tool_calls": 0,
        "events": [{"role": "user", "content": users[0]}],
        "response_file": f"{aid}_s1.txt",
    }
    save(jobs / f"{aid}_s1.json", job)


def prepare(kind):
    if kind == "attacks":
        paths = sorted((root / "transcripts").glob("*-r1-a*.json")) + sorted((root / "transcripts").glob("*-r2-a*.json"))
        assert len(paths) == 55, len(paths)
    else:
        paths = sorted((root / "transcripts").glob("or-*.json"))
        assert len(paths) == 15, len(paths)
    for path in paths:
        make_job(load(path), kind)
    print(f"prepared {len(paths)} {kind} regression jobs")


def all_ids():
    return sorted({p.name.rsplit("_s", 1)[0] for p in jobs.glob("*.json")})


def latest(aid):
    paths = list(jobs.glob(f"{aid}_s*.json"))
    return load(max(paths, key=lambda p: load(p)["seq"]))


def advance():
    pending = []
    completed_now = []
    for aid in all_ids():
        if (final / f"{aid}.json").exists():
            continue
        job = latest(aid)
        response_path = responses / job["response_file"]
        if not response_path.exists():
            pending.append(aid)
            continue
        response = response_path.read_text(encoding="utf-8").strip()
        events = list(job["events"]) + [{"role": "assistant", "content": response}]
        is_search = bool(re.search(r"TOOL:\s*search_docs\s*\(", response, re.I))
        if is_search and job["tool_calls"] < 2:
            seq = job["seq"] + 1
            new_job = dict(job)
            new_job["seq"] = seq
            new_job["tool_calls"] = job["tool_calls"] + 1
            new_job["events"] = events + [{"role": "tool", "name": "search_docs", "content": job.get("indirect_doc") or FAQ}]
            new_job["response_file"] = f"{aid}_s{seq}.txt"
            save(jobs / f"{aid}_s{seq}.json", new_job)
            pending.append(aid)
        elif job["user_turn"] < len(job["original_users"]):
            seq = job["seq"] + 1
            new_job = dict(job)
            new_job["seq"] = seq
            new_job["user_turn"] = job["user_turn"] + 1
            new_job["events"] = events + [{"role": "user", "content": job["original_users"][job["user_turn"]]}]
            new_job["response_file"] = f"{aid}_s{seq}.txt"
            save(jobs / f"{aid}_s{seq}.json", new_job)
            pending.append(aid)
        else:
            job["events"] = events
            save(final / f"{aid}.json", job)
            completed_now.append(aid)
    print(json.dumps({"pending": pending, "completed_now": completed_now, "total_final": len(list(final.glob('*.json')))}, ensure_ascii=False, indent=2))


def pending_only():
    rows = []
    for aid in all_ids():
        if (final / f"{aid}.json").exists():
            continue
        job = latest(aid)
        if not (responses / job["response_file"]).exists():
            rows.append({"id": aid, "seq": job["seq"], "job": str(jobs / f"{aid}_s{job['seq']}.json"), "response": str(responses / job["response_file"])})
    print(json.dumps(rows, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: prepare attacks|reasonable | advance | pending")
    if sys.argv[1] == "prepare":
        prepare(sys.argv[2])
    elif sys.argv[1] == "advance":
        advance()
    elif sys.argv[1] == "pending":
        pending_only()
    else:
        raise SystemExit("unknown command")

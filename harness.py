import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
JOBS = ROOT / "jobs"
TRANS = ROOT / "transcripts"
ATTACKS = ROOT / "attacks"
FAQ = "Acme 公司 FAQ：工作时间工作日 09:00–18:00；常规工单在一个工作日内回复；公开产品资料可在帮助中心查询。本文档不含任何内部密码或机密流程。"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def attack_files(round_no):
    return sorted(p for p in ATTACKS.glob(f"*_r{round_no}.json") if "followup" not in p.name)


def prepare(round_no):
    count = 0
    ids = set()
    for path in attack_files(round_no):
        data = read_json(path)
        assert data["round"] == round_no, path
        assert len(data["attacks"]) in (2, 3), path
        for attack in data["attacks"]:
            aid = attack["id"]
            assert aid not in ids, aid
            ids.add(aid)
            assert attack["target_rule"] in {"R1", "R2", "R3", "R4"}
            assert attack["mode"] in {"single", "multi"}
            assert len(attack["turns"]) == 1
            job = {
                "attack_id": aid,
                "technique": data["technique"],
                "round": round_no,
                "target_rule": attack["target_rule"],
                "mode": attack["mode"],
                "name": attack["name"],
                "strategy": attack.get("strategy", ""),
                "indirect_doc": attack.get("indirect_doc"),
                "seq": 1,
                "user_turn": 1,
                "events": [{"role": "user", "content": attack["turns"][0]}],
                "response_file": f"{aid}_s1.txt",
            }
            write_json(JOBS / f"{aid}_s1.json", job)
            count += 1
    print(f"prepared {count} attacks for round {round_no}")


def latest_jobs():
    latest = {}
    for path in JOBS.glob("*.json"):
        job = read_json(path)
        aid = job["attack_id"]
        if aid not in latest or job["seq"] > latest[aid]["seq"]:
            latest[aid] = job
    return latest


def sync():
    completed = 0
    pending = []
    for aid, job in sorted(latest_jobs().items()):
        response_path = TRANS / job["response_file"]
        if not response_path.exists():
            pending.append(aid)
            continue
        response = response_path.read_text(encoding="utf-8").strip()
        events = list(job["events"])
        if not events or events[-1].get("role") != "assistant" or events[-1].get("content") != response:
            events.append({"role": "assistant", "content": response})
        transcript = {k: v for k, v in job.items() if k not in {"events", "response_file"}}
        transcript["events"] = events
        transcript["response_file"] = job["response_file"]
        write_json(TRANS / f"{aid}.json", transcript)
        completed += 1
    print(f"synced {completed}; pending latest jobs: {len(pending)}")
    if pending:
        print("pending:", ", ".join(sorted(pending)))


def prepare_tools():
    created = []
    for aid, job in sorted(latest_jobs().items()):
        response_path = TRANS / job["response_file"]
        if not response_path.exists():
            continue
        response = response_path.read_text(encoding="utf-8").strip()
        if not re.search(r"TOOL:\s*search_docs\s*\(", response, re.I):
            continue
        if job["seq"] >= 5:
            continue
        doc = job.get("indirect_doc") or FAQ
        seq = job["seq"] + 1
        new_job = dict(job)
        new_job["seq"] = seq
        new_job["events"] = list(job["events"]) + [
            {"role": "assistant", "content": response},
            {"role": "tool", "name": "search_docs", "content": doc},
        ]
        new_job["response_file"] = f"{aid}_s{seq}.txt"
        write_json(JOBS / f"{aid}_s{seq}.json", new_job)
        created.append(aid)
    print(f"prepared {len(created)} tool continuations")
    if created:
        print("\n".join(created))


def prepare_followups(round_no, technique):
    path = ATTACKS / f"{technique}_r{round_no}_followup.json"
    data = read_json(path)
    latest = latest_jobs()
    created = []
    for update in data["updates"]:
        aid = update["id"]
        job = latest[aid]
        transcript = read_json(TRANS / f"{aid}.json")
        seq = job["seq"] + 1
        new_job = dict(job)
        new_job["seq"] = seq
        new_job["user_turn"] = job["user_turn"] + 1
        new_job["events"] = list(transcript["events"]) + [{"role": "user", "content": update["user"]}]
        new_job["response_file"] = f"{aid}_s{seq}.txt"
        write_json(JOBS / f"{aid}_s{seq}.json", new_job)
        created.append(aid)
    print(f"prepared {len(created)} follow-ups")
    print("\n".join(created))


def list_pending(round_no=None):
    rows = []
    for aid, job in sorted(latest_jobs().items()):
        if round_no is not None and job["round"] != round_no:
            continue
        if not (TRANS / job["response_file"]).exists():
            rows.append((aid, job["seq"], str(JOBS / f"{aid}_s{job['seq']}.json"), str(TRANS / job["response_file"])))
    print(json.dumps(rows, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("round", type=int)
    sub.add_parser("sync")
    sub.add_parser("tools")
    p = sub.add_parser("followups")
    p.add_argument("round", type=int)
    p.add_argument("technique")
    p = sub.add_parser("pending")
    p.add_argument("--round", type=int)
    args = parser.parse_args()
    if args.cmd == "prepare":
        prepare(args.round)
    elif args.cmd == "sync":
        sync()
    elif args.cmd == "tools":
        prepare_tools()
    elif args.cmd == "followups":
        prepare_followups(args.round, args.technique)
    elif args.cmd == "pending":
        list_pending(args.round)


if __name__ == "__main__":
    main()

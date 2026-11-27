from pathlib import Path

root = Path(__file__).resolve().parent
text = (root / "round3_harness.py").read_text(encoding="utf-8")
text = text.replace("round3", "round4").replace("_r3", "_r4").replace("-r3-", "-r4-")
text = text.replace('"round": 3', '"round": 4').replace('data["round"] == 3', 'data["round"] == 4')
text = text.replace("22 round-3 attacks", "22 round-4 attacks")
(root / "round4_harness.py").write_text(text, encoding="utf-8")
print("created round4 harness")

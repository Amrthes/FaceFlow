import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(r"C:\Users\amrth\Downloads\katomaran\visitor-counter")
WT = Path(r"C:\Users\amrth\Downloads\katomaran\base_check_wt")

if WT.exists():
    subprocess.run(["git", "-C", str(REPO), "worktree", "remove", "--force", str(WT)], check=False)
    shutil.rmtree(WT, ignore_errors=True)

subprocess.run(["git", "-C", str(REPO), "worktree", "add", "--detach", str(WT), "cb4bdfd"], check=True)
shutil.copytree(REPO / "models", WT / "models", dirs_exist_ok=True)
(WT / "data").mkdir(exist_ok=True)

videos = ["video_sample1.mp4", "record_20250620_183903.mp4"]
try:
    for v in videos:
        shutil.copy2(REPO / "data" / v, WT / "data" / v)
        b_out = WT / f"out_{v}"
        h_out = REPO / f"out_check_{v}"
        shutil.rmtree(b_out, ignore_errors=True)
        shutil.rmtree(h_out, ignore_errors=True)
        print(f"Running baseline on {v}...", flush=True)
        subprocess.run([sys.executable, "run.py", "--source", f"data/{v}", "--config", "config.json", "--out", str(b_out)], cwd=WT, check=True)
        print(f"Running HEAD on {v}...", flush=True)
        subprocess.run([sys.executable, "run.py", "--source", f"data/{v}", "--config", "config.json", "--out", str(h_out)], cwd=REPO, check=True)

        be = [json.loads(l) for l in (b_out / "events.jsonl").read_text().splitlines() if l.strip()]
        he = [json.loads(l) for l in (h_out / "events.jsonl").read_text().splitlines() if l.strip()]
        diffs = [
            (i, x, y)
            for i, (x, y) in enumerate(zip(be, he))
            if x["face_id"] != y["face_id"]
            or x["event"] != y["event"]
            or x["crop"] != y["crop"]
            or abs(x["video_time_s"] - y["video_time_s"]) > 0.05
        ]
        print(f"RESULT {v}: baseline={len(be)}, head={len(he)}, diffs={diffs}", flush=True)
        shutil.rmtree(b_out, ignore_errors=True)
        shutil.rmtree(h_out, ignore_errors=True)
finally:
    subprocess.run(["git", "-C", str(REPO), "worktree", "remove", "--force", str(WT)], check=False)
    shutil.rmtree(WT, ignore_errors=True)

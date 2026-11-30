import json
import os
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

REPO = Path(r"C:\Users\amrth\Downloads\katomaran\visitor-counter")
WT = Path(r"C:\Users\amrth\Downloads\katomaran\baseline_wt")

if WT.exists():
    subprocess.run(["git", "-C", str(REPO), "worktree", "remove", "--force", str(WT)], check=False)
    shutil.rmtree(WT, ignore_errors=True)

subprocess.run(["git", "-C", str(REPO), "worktree", "add", "--detach", str(WT), "cb4bdfd"], check=True)
shutil.copytree(REPO / "models", WT / "models", dirs_exist_ok=True)
(WT / "data").mkdir(exist_ok=True)

videos = ["video_sample1.mp4", "record_20250620_183903.mp4"]
for v in videos:
    shutil.copy2(REPO / "data" / v, WT / "data" / v)

results = {}
try:
    for v in videos:
        results[v] = {"baseline": [], "final": []}
        for label, root in [("baseline", WT), ("final", REPO)]:
            for i in range(1, 4):
                out_dir = root / f"bench_out_{label}_{i}"
                cmd = [sys.executable, "eval.py", "--source", f"data/{v}", "--config", "config.json", "--out", str(out_dir)]
                print(f"=== Running {label} run {i}/3 on {v} ===", flush=True)
                subprocess.run(cmd, cwd=root, check=True)
                sc = json.loads((out_dir / "scorecard.json").read_text())
                row = {
                    "fps": sc["speed"]["fps"],
                    "x_rt": sc["speed"]["x_real_time"],
                    "p50_ms": sc["latency_ms"]["p50"],
                    "p95_ms": sc["latency_ms"]["p95"],
                    "max_ms": sc["latency_ms"]["max"],
                    "cpu_s": sc["cpu"]["cpu_s"],
                    "peak_mb": sc["memory_mb"]["peak"],
                    "events": sc["output_check"]["events"],
                    "visitors": sc["output_check"]["visitors"],
                    "passed": sc["output_check"]["passed"],
                }
                results[v][label].append(row)
                print(f"  -> {row}", flush=True)
                shutil.rmtree(out_dir, ignore_errors=True)

    print("\n=== MEDIANS ===")
    for v in videos:
        for label in ["baseline", "final"]:
            rows = results[v][label]
            med = {k: round(statistics.median(r[k] for r in rows), 2) for k in ("fps", "x_rt", "p50_ms", "p95_ms", "max_ms", "cpu_s", "peak_mb")}
            print(f"{v} [{label}] median: {med} (events={[r['events'] for r in rows]}, visitors={[r['visitors'] for r in rows]})")

    Path(r"C:\Users\amrth\.gemini\antigravity\brain\dbf20111-f6e4-4f95-bb25-85553ae71021\scratch\bench_results.json").write_text(json.dumps(results, indent=2))
finally:
    subprocess.run(["git", "-C", str(REPO), "worktree", "remove", "--force", str(WT)], check=False)
    shutil.rmtree(WT, ignore_errors=True)

# Results

## Baseline (unmodified repo)

- **Hardware**:
  - **CPU**: 12th Gen Intel(R) Core(TM) i5-1235U (12 logical processors)
  - **RAM**: 15.71 GB
  - **GPU**: Intel(R) Iris(R) Xe Graphics (CPU-only execution)

- **Scorecard** (`python eval.py --source data/video_sample1.mp4 --config config.json --out out/ --save-baseline baseline.json`):

```text
Scorecard: video_sample1.mp4 (240 frames, 8.0 s of video)
  Speed         7.93 fps, 0.26x real time (video is 29.97 fps); over the run: first tenth 4.64 fps, last tenth 13.71 fps (+195%)
  Latency       per frame: typical (p50) 5495.7 ms, p95 7121.6 ms, worst 7758.1 ms
  CPU           308.6 CPU-seconds, 9.63 cores busy on average (80.3% of 12 logical cores)
  Memory        peak 1716 MB, growth during the run -563.6 MB (-1513.02 MB per minute)
  Output check  PASS: 12 events, 6 visitors - every entry has an exit; every event has its crop, database row and log line
```

## Final (optimized)

- **Config**: `det_input_size: 640`, `detection_frame_skip: 2`, `num_threads: 0` (auto-derived as `max(1, os.cpu_count() // 2)`), `save_frames: false`.
  - *(Multi-video config tuning across `video_sample1.mp4`, `record_20250620_190324.mp4`, and `record_20250620_183903.mp4` showed that `det_input_size: 480`/`512` or `detection_frame_skip: 3` altered visitor/event counts or shifted timestamps, so `640` / `skip: 2` was retained for exact output fidelity.)*

- **Scorecard** (`python eval.py --source data/video_sample1.mp4 --config config.json --out out/ --baseline baseline.json`):

```text
Scorecard: video_sample1.mp4 (240 frames, 8.0 s of video)
  Speed         14.5 fps, 0.48x real time (video is 29.97 fps); over the run: first tenth 7.63 fps, last tenth 25.46 fps (+234%)
                vs baseline: 1.83x the baseline's 7.93 fps
  Latency       per frame: typical (p50) 175.0 ms, p95 464.0 ms, worst 543.0 ms
  CPU           123.9 CPU-seconds, 6.18 cores busy on average (51.5% of 12 logical cores)
  Memory        peak 578 MB, growth during the run +5.7 MB (+24.86 MB per minute)
  Output check  PASS: 12 events, 6 visitors - every entry has an exit; every event has its crop, database row and log line
                vs baseline: 12 of 12 baseline events matched (within 0.25 s), 12 events now; output unchanged
```

*(Peak observed during step-by-step runs after Opt 5: `23.84 fps`, `3.01x` baseline, `140.7 ms` p50 latency, `99.1 CPU-seconds`, `577 MB` peak RAM; `eval.py --kill-after 1` also passed.)*

## Back-to-Back Final Scorecards (3 runs each, 2 videos)

All runs executed sequentially back-to-back on AC power (`Baseline` = commit `cb4bdfd`, `Final` = optimized pipeline). Note: absolute FPS varies with laptop thermal and power throttling across runs, so back-to-back comparisons against the baseline on the same machine are the reliable measure of speedup.

### Medians

| Video | Version | FPS (Speedup) | Real-Time | Latency p50 / p95 / max (ms) | CPU-s | Peak RAM | Output Check |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `video_sample1.mp4` (240f, 8.0s) | Baseline | `4.09` (`1.00x`) | `0.14x` | `10653.9` / `14283.0` / `15280.1` | `417.7` | `1717 MB` | PASS (`12` events, `6` visitors) |
| `video_sample1.mp4` (240f, 8.0s) | Final | **`14.52`** (**`3.55x`**) | `0.48x` | **`173.5`** / `465.7` / `523.2` | **`124.2`** | **`576 MB`** | PASS (`12` events, `6` visitors) |
| `record_20250620_183903.mp4` (1502f, 60.0s) | Baseline | `3.14` (`1.00x`) | `0.13x` | `15233.6` / `26342.1` / `27268.6` | `3468.6` | `901 MB` | PASS (`12` events, `6` visitors) |
| `record_20250620_183903.mp4` (1502f, 60.0s) | Final | **`10.31`** (**`3.28x`**) | `0.41x` | **`376.4`** / `686.9` / `876.1` | **`970.0`** | **`338 MB`** | PASS (`12` events, `6` visitors) |

### Raw Runs

- **`video_sample1.mp4` — Baseline (`cb4bdfd`)**:
  - Run 1: `4.03 fps`, `0.13x`, p50 `10682.1 ms`, p95 `14283.0 ms`, max `15280.1 ms`, `422.4 CPU-s`, `1711 MB`, PASS (`12` events, `6` visitors)
  - Run 2: `4.09 fps`, `0.14x`, p50 `10653.9 ms`, p95 `14314.9 ms`, max `15292.7 ms`, `417.7 CPU-s`, `1717 MB`, PASS (`12` events, `6` visitors)
  - Run 3: `4.53 fps`, `0.15x`, p50 `10150.7 ms`, p95 `12351.6 ms`, max `12904.4 ms`, `389.3 CPU-s`, `1719 MB`, PASS (`12` events, `6` visitors)
- **`video_sample1.mp4` — Final**:
  - Run 1: `13.83 fps`, `0.46x`, p50 `175.3 ms`, p95 `487.3 ms`, max `1018.2 ms`, `124.5 CPU-s`, `576 MB`, PASS (`12` events, `6` visitors)
  - Run 2: `14.52 fps`, `0.48x`, p50 `173.5 ms`, p95 `457.5 ms`, max `523.2 ms`, `124.0 CPU-s`, `578 MB`, PASS (`12` events, `6` visitors)
  - Run 3: `14.56 fps`, `0.49x`, p50 `171.9 ms`, p95 `465.7 ms`, max `514.0 ms`, `124.2 CPU-s`, `573 MB`, PASS (`12` events, `6` visitors)
- **`record_20250620_183903.mp4` — Baseline (`cb4bdfd`)**:
  - Run 1: `3.22 fps`, `0.13x`, p50 `15233.6 ms`, p95 `26342.1 ms`, max `27268.6 ms`, `3334.9 CPU-s`, `900 MB`, PASS (`12` events, `6` visitors)
  - Run 2: `3.14 fps`, `0.13x`, p50 `15222.6 ms`, p95 `24185.1 ms`, max `25457.6 ms`, `3468.6 CPU-s`, `901 MB`, PASS (`12` events, `6` visitors)
  - Run 3: `2.38 fps`, `0.10x`, p50 `22151.3 ms`, p95 `34295.3 ms`, max `35722.9 ms`, `4323.2 CPU-s`, `902 MB`, PASS (`12` events, `6` visitors)
- **`record_20250620_183903.mp4` — Final**:
  - Run 1: `10.31 fps`, `0.41x`, p50 `376.3 ms`, p95 `686.9 ms`, max `893.2 ms`, `968.9 CPU-s`, `339 MB`, PASS (`12` events, `6` visitors)
  - Run 2: `10.11 fps`, `0.40x`, p50 `379.1 ms`, p95 `687.2 ms`, max `875.4 ms`, `988.4 CPU-s`, `338 MB`, PASS (`12` events, `6` visitors)
  - Run 3: `10.32 fps`, `0.41x`, p50 `376.4 ms`, p95 `675.3 ms`, max `876.1 ms`, `970.0 CPU-s`, `336 MB`, PASS (`12` events, `6` visitors)

## Notes on Edge Cases & Experiments

- **Zero-face videos (`record_20250620_184605.mp4`)**: `run.py` handles zero-face videos cleanly, writing an empty `events.jsonl` and exiting with code `0` (`1502 frames at 11.75 fps, 0 unique visitors`). `eval.py` reported exit code `1` only because its `check_output()` flags `0` events as a sanity check (`no events in events.jsonl`).
- **Flipped-frame (`unmirror`) retry throttling**: Throttling `unmirror` to 1 in every 4 empty detection cycles boosted `record_20250620_184605.mp4` from `11.75 fps` to `18.79 fps` (`1.60x`) while keeping `video_sample1.mp4` (`12 / 12` events), `record_20250620_183903.mp4` (`12 / 12` events), and a horizontally flipped `flipped.mp4` (`16 / 16` events, `8` visitors, `3.41 fps` -> `12.20 fps`) `100%` identical (`0` diffs against baseline `cb4bdfd`).
- **Adaptive detection cadence (reverted)**: Detecting every frame (`skip=1`) whenever any visible track is unregistered and `skip=4` when all are confirmed was tested on `video_sample1.mp4`. Because background/side-on unregistered tracks keep `skip=1` active on most frames, speed dropped to `8.35 fps` and output changed (`14` events vs `12` baseline events, `10 / 12` matched). Reverted in favor of fixed `detection_frame_skip: 2`.

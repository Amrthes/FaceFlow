import os
import shutil
import sys
import tempfile
import threading
import time
from collections import defaultdict
from pathlib import Path

import psutil

REPO = Path(r"C:\Users\amrth\Downloads\katomaran\visitor-counter")
sys.path.insert(0, str(REPO))
os.chdir(REPO)

import onnxruntime as ort
from run import load_config
from vcount import align, models, pipeline as pl, recognition, source as src_mod, store as st_mod, tracker as trk_mod

timings = defaultdict(float)
counts = defaultdict(int)

def wrap(obj, attr, key):
    orig = getattr(obj, attr)
    def wrapped(*a, **kw):
        t0 = time.perf_counter()
        try:
            return orig(*a, **kw)
        finally:
            timings[key] += time.perf_counter() - t0
            counts[key] += 1
    setattr(obj, attr, wrapped)

# Wrap key functions/methods
orig_ort_init = ort.InferenceSession.__init__
def wrapped_ort_init(self, *a, **kw):
    t0 = time.perf_counter()
    try:
        return orig_ort_init(self, *a, **kw)
    finally:
        timings["ort_InferenceSession_init"] += time.perf_counter() - t0
        counts["ort_InferenceSession_init"] += 1
ort.InferenceSession.__init__ = wrapped_ort_init

orig_ort_run = ort.InferenceSession.run
def wrapped_ort_run(self, *a, **kw):
    t0 = time.perf_counter()
    try:
        return orig_ort_run(self, *a, **kw)
    finally:
        timings["ort_InferenceSession_run"] += time.perf_counter() - t0
        counts["ort_InferenceSession_run"] += 1
ort.InferenceSession.run = wrapped_ort_run

wrap(pl, "align_face", "align_face")
wrap(pl, "face_quality", "face_quality")
wrap(recognition.Embedder, "embed", "embedder_embed")
wrap(recognition.Gallery, "match", "gallery_match")
wrap(trk_mod.Tracker, "update", "tracker_update")
wrap(st_mod.Store, "add_face", "store_add_face")
wrap(st_mod.Store, "add_event", "store_add_event")
wrap(st_mod.Store, "flush", "store_flush")
wrap(st_mod.Store, "save_frame", "store_save_frame")
wrap(src_mod.VideoSource, "read", "source_read_decode")

from vcount.detector import Detector
wrap(Detector, "detect", "detector_detect_total")

tmp_out = Path(tempfile.mkdtemp(prefix="stage_out_"))
try:
    cfg = load_config("config.json")
    stop = threading.Event()
    t_start = time.perf_counter()
    store = st_mod.Store(tmp_out)
    detector, embedder = models.load_models(cfg)
    pipe = pl.Pipeline(cfg, detector, embedder, store)
    source = src_mod.open_source("data/video_sample1.mp4")
    try:
        metrics = pl.run(pipe, source, stop)
    finally:
        source.close()
        store.close()
    total_wall = time.perf_counter() - t_start
    print(f"TOTAL_WALL_S: {total_wall:.3f}")
    print(f"METRICS: {metrics}")
    for k in sorted(timings, key=lambda x: -timings[x]):
        print(f"  {k:30s}: {timings[k]:7.3f}s  ({counts[k]} calls, {1000*timings[k]/max(counts[k],1):.2f} ms/call)")
finally:
    shutil.rmtree(tmp_out, ignore_errors=True)

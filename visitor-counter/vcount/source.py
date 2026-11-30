"""Video input. Every frame comes with its video time in seconds."""
import math
import threading
import time

import cv2


def open_source(src, skip=1):
    return LiveSource(src) if "://" in src else VideoSource(src, skip=skip)


def open_stream(url, timeout_ms=5000):
    params = [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, timeout_ms, cv2.CAP_PROP_READ_TIMEOUT_MSEC, timeout_ms]
    return cv2.VideoCapture(url, cv2.CAP_FFMPEG, params)


class VideoSource:
    """Reads every frame of a video in order, skipping full decode on non-detection frames."""

    def __init__(self, path, skip=1):
        self.cap = cv2.VideoCapture(path)
        if not self.cap.isOpened():
            raise RuntimeError(f"cannot open video {path}")
        self.skip = max(1, int(skip))
        self.frames_read = 0
        self.ended = False

    def read(self, timeout=None):
        """(frame_or_None, video_time_s, read_time) or None at the end of the file.
        Skipped frames are grabbed without retrieve() to avoid unnecessary color conversion."""
        idx = self.frames_read
        if not self.cap.grab():
            self.ended = True
            return None
        self.frames_read += 1
        read_t = time.perf_counter()
        if idx % self.skip != 0:
            return None, 0.0, read_t
        ok, frame = self.cap.retrieve()
        if not ok:
            self.ended = True
            return None
        return frame, self.cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0, read_t

    def close(self):
        self.cap.release()


class LiveSource:
    """RTSP (or any live URL). A reader thread decodes continuously and keeps only the latest frame,
    so a slow pipeline skips frames instead of falling behind. Reconnects when the stream drops."""

    def __init__(self, url, open_capture=open_stream, reconnect_s=1.0):
        self.url = url
        self.open_capture = open_capture
        self.reconnect_s = reconnect_s
        self.frames_read = 0
        self.ended = False  # a live stream never ends on its own
        self._latest = None
        self._cond = threading.Condition()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._reader, daemon=True)
        self._thread.start()

    def _reader(self):
        last_t = 0.0
        last_frame_mono = None
        while not self._stop.is_set():
            cap = None
            try:
                cap = self.open_capture(self.url)
                if cap is None or not cap.isOpened():
                    continue
                prev_pts = None
                prev_mono = None
                while not self._stop.is_set():
                    ok, frame = cap.read()
                    if not ok:
                        break
                    now_mono = time.monotonic()
                    pts = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
                    pts_valid = math.isfinite(pts) and pts > 0.0
                    if prev_mono is None:
                        # First frame of this connection: advance by reconnect gap if we had a prior frame.
                        if last_frame_mono is not None:
                            last_t += max(1e-3, now_mono - last_frame_mono)
                        prev_pts = pts if pts_valid else None
                    elif prev_pts is not None and pts_valid and pts > prev_pts:
                        last_t += pts - prev_pts
                        prev_pts = pts
                    else:
                        # Monotonic wall-clock fallback when CAP_PROP_POS_MSEC is 0, negative or non-monotonic.
                        last_t += max(1e-3, now_mono - prev_mono)
                    prev_mono = now_mono
                    last_frame_mono = now_mono
                    with self._cond:
                        self._latest = (frame, last_t, time.perf_counter())
                        self.frames_read += 1
                        self._cond.notify()
            finally:
                if cap is not None:
                    cap.release()
            self._stop.wait(self.reconnect_s)

    def read(self, timeout=0.5):
        """Latest frame not yet returned, or None if none arrived within timeout."""
        with self._cond:
            if self._latest is None and not self._stop.is_set():
                self._cond.wait(timeout)
            item, self._latest = self._latest, None
            return item

    def close(self):
        self._stop.set()
        with self._cond:
            self._cond.notify_all()
        self._thread.join(timeout=5)

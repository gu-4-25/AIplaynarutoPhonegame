"""Measure how many calibrated HUD indicators match their lit reference."""
import argparse
import json
import time
from pathlib import Path

import cv2
import numpy as np


def patch(frame, box):
    h, w = frame.shape[:2]
    x, y, a, b = np.rint(np.array(box) * [w, h, w, h]).astype(int)
    if not (0 <= x < a <= w and 0 <= y < b <= h):
        raise ValueError("Invalid or too small region")
    return frame[y:b, x:a]


def calibrate(frame):
    h, w = frame.shape[:2]
    scale = min(1, 1200 / w, 700 / h)
    preview = cv2.resize(frame, None, fx=scale, fy=scale)
    ph, pw = preview.shape[:2]
    boxes = cv2.selectROIs("Select lit centers, Enter per box, Esc to finish", preview)
    cv2.destroyAllWindows()
    if not len(boxes):
        raise ValueError("No regions selected")
    regions = []
    for x, y, width, height in boxes:
        box = [float(x / pw), float(y / ph), float((x + width) / pw),
               float((y + height) / ph)]
        regions.append([box, patch(frame, box).mean(axis=(0, 1)).tolist()])
    return regions


def measure(frame, regions, tolerance):
    return [bool(np.linalg.norm(patch(frame, box).mean(axis=(0, 1)) - color)
                 <= tolerance) for box, color in regions]


class Stable:
    def __init__(self, frames=3):
        self.frames = frames
        self.last = self.pending = None
        self.run = 0

    def update(self, state):
        self.run = self.run + 1 if self.pending == state else 1
        self.pending = state
        if self.run >= self.frames and self.last != state:
            self.last = state
            return True
        return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", help="Video path or cam:0")
    parser.add_argument("--config", type=Path, default=Path("regions.json"))
    parser.add_argument("--calibrate", action="store_true")
    parser.add_argument("--at", type=float, default=0, help="Reference second in video")
    parser.add_argument("--tolerance", type=float, default=65)
    args = parser.parse_args()
    camera = args.source.startswith("cam:")
    cap = cv2.VideoCapture(int(args.source[4:]) if camera else args.source)
    try:
        if args.calibrate:
            if not camera:
                cap.set(cv2.CAP_PROP_POS_MSEC, args.at * 1000)
            ok, frame = cap.read()
            if not ok:
                parser.error("Cannot read reference frame")
            args.config.write_text(json.dumps(calibrate(frame)), encoding="utf8")
            return
        regions = json.loads(args.config.read_text(encoding="utf8"))
        stable = Stable()
        start = time.monotonic()
        index = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                if not index:
                    parser.error("Cannot read source")
                break
            ms = (time.monotonic() - start) * 1000 if camera else cap.get(cv2.CAP_PROP_POS_MSEC)
            state = measure(frame, regions, args.tolerance)
            if stable.update(state):
                print(json.dumps(dict(frame=index, ms=round(ms), lit=state,
                                      count=sum(state))), flush=True)
            index += 1
    finally:
        cap.release()


if __name__ == "__main__":
    main()

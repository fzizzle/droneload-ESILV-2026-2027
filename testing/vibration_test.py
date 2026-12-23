# Measure how simulated vibration affects marker detection, in a short table:
#   python -m testing.vibration_test
# Or shake real footage, as a poorly stabilised camera would, and compare with the clean footage:
#   python -m testing.vibration_test --source FOOTAGE --dict DICTIONARY
# Add --write OUT.mp4 --level moderate to save the shaken footage instead.
import argparse
import math
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

from droneload.vision import detect
from droneload.vision.tracking.tracker import MarkerTracker

SIZE            = (1280, 720)
MARKER_ID       = 0
MARKER_SIDES_PX = [60, 120, 240]
BLUR_PX         = [0, 5, 10, 20, 30, 40]
WOBBLE_PX       = [0, 5, 10, 20, 40]
WOBBLE_PERIOD   = 100
TRIALS          = 12

# Shake amplitudes in px for an 800 px wide frame, scaled to the footage width:
# drift is slow sway, jitter is frame-to-frame shake, rot is in degrees,
# wobble is rolling shutter, and zoom crops the black borders the shake leaves
SHAKE_LEVELS = {
    "clean":    dict(drift=0,  jitter=0,  rot=0.0, wobble=0, zoom=1.00),
    "mild":     dict(drift=10, jitter=3,  rot=1.0, wobble=0, zoom=1.06),
    "moderate": dict(drift=25, jitter=10, rot=3.0, wobble=2, zoom=1.12),
    "severe":   dict(drift=40, jitter=25, rot=6.0, wobble=5, zoom=1.20),
}
SHAKE_WIDTH_PX  = 800
EXPOSURE        = 0.5  # share of the frame interval the shutter is open; sets blur length
REAL_MIN_FRAMES = 10   # a marker is real if the tracker confirms it in this many clean frames
SEED            = 1
DEFAULT_FPS     = 30   # used when the source does not report a frame rate

def make_frame(side_px):
    aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    width, height = SIZE
    frame = np.full((height, width), 200, np.uint8)
    x, y  = (width - side_px) // 2, (height - side_px) // 2
    frame[y:y + side_px, x:x + side_px] = cv2.aruco.generateImageMarker(aruco_dict, MARKER_ID, side_px)
    return cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)

def motion_blur(frame, length_px, angle_deg):
    """Smear the image along a line, as camera movement during exposure does."""
    if length_px == 0:
        return frame
    kernel = np.zeros((length_px, length_px), np.float32)
    middle = length_px // 2
    kernel[middle, :] = 1
    rotation = cv2.getRotationMatrix2D((middle, middle), angle_deg, 1.0)
    kernel   = cv2.warpAffine(kernel, rotation, (length_px, length_px))
    return cv2.filter2D(frame, -1, kernel / kernel.sum())

@lru_cache(maxsize=2)
def pixel_grid(width, height):
    """Return the x and y of every pixel, read-only because they are cached."""
    grid = np.meshgrid(np.arange(width, dtype=np.float32), np.arange(height, dtype=np.float32))
    for axis in grid:
        axis.flags.writeable = False
    return grid

def rolling_wobble(frame, amplitude_px, phase):
    """Shift each row sideways, as a rolling shutter does under vibration."""
    height, width = frame.shape[:2]
    grid_x, grid_y = pixel_grid(width, height)
    rows  = np.arange(height, dtype=np.float32)
    shift = amplitude_px * np.sin(2 * np.pi * rows / WOBBLE_PERIOD + phase)
    map_x = grid_x.copy()
    map_x += shift[:, np.newaxis]
    return cv2.remap(frame, map_x, grid_y, cv2.INTER_LINEAR)

def find_markers(frame, detector):
    """Return (id, cx, cy, side_px) for each marker, filtered as the detection loop does."""
    gray = detect.preprocess(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
    corners, ids, _ = detector.detectMarkers(gray)
    if ids is None:
        return []
    return [(int(marker_id), *detect.center_of(corner), side)
            for corner, marker_id in zip(corners, ids.flatten())
            if (side := detect.marker_min_side(corner)) >= detect.MIN_SIDE_PX]

def is_found(frame, detector):
    return any(marker_id == MARKER_ID for marker_id, *_ in find_markers(frame, detector))

def blur_rate(frame, length_px, detector):
    angles = np.linspace(0, 180, TRIALS, endpoint=False)
    return np.mean([is_found(motion_blur(frame, length_px, a), detector) for a in angles])

def wobble_rate(frame, amplitude_px, detector):
    phases = np.linspace(0, 2 * np.pi, TRIALS, endpoint=False)
    return np.mean([is_found(rolling_wobble(frame, amplitude_px, p), detector) for p in phases])

def print_table(name, levels, rate):
    print(f"{name:<12}" + "".join(f"{level:>6}" for level in levels))
    for side in MARKER_SIDES_PX:
        frame = make_frame(side)
        print(f"{side:>7} px  " + "".join(f"{100 * rate(frame, level):>5.0f}%" for level in levels))

class VideoFrames:
    """A source's frames, decoded again on each pass instead of kept in memory.

    shake_path needs an exact frame count to reproduce each seed. Count with grab()
    because headers can be wrong and only the first frame needs conversion to BGR."""
    def __init__(self, source):
        self.source = source
        self.count  = 0
        capture = cv2.VideoCapture(source)
        try:
            self.fps = capture.get(cv2.CAP_PROP_FPS) or DEFAULT_FPS
            ok, first = capture.read()
            if ok:
                self.size = (first.shape[1], first.shape[0])
                self.count = 1
                while capture.grab():
                    self.count += 1
        finally:
            capture.release()

    def __len__(self):
        return self.count

    def __iter__(self):
        capture = cv2.VideoCapture(self.source)
        try:
            while True:
                ok, frame = capture.read()
                if not ok:
                    return
                yield frame
        finally:
            capture.release()

def frame_size(frames):
    """Return (width, height) of the first frame."""
    if isinstance(frames, VideoFrames):
        return frames.size
    height, width = frames[0].shape[:2]
    return width, height

def shake_path(count, level, scale, seed=SEED):
    """Return (dx, dy, angle) per frame: slow random sway plus fast jitter."""
    rng  = np.random.default_rng(seed)
    t    = np.arange(count)
    path = np.zeros((count, 3))
    for axis, amplitude in enumerate([level["drift"] * scale, level["drift"] * scale, level["rot"]]):
        for _ in range(3):  # sines with random periods of 1-4 s at 30 fps
            period, phase = rng.uniform(30, 120), rng.uniform(0, 2 * np.pi)
            path[:, axis] += amplitude / 3 * np.sin(2 * np.pi * t / period + phase)
    path[:, :2] += rng.normal(0, level["jitter"] * scale, (count, 2))
    path[:, 2]  += rng.normal(0, level["rot"] / 3, count)
    return path

def shake_frame(frame, pose, previous_pose, level, scale, index):
    """Move the frame to pose, blurred along the move since the previous frame.

    Return the shaken frame, the move in px and the 2x3 affine matrix applied,
    which leaves out blur and wobble."""
    height, width = frame.shape[:2]
    dx, dy, angle = pose
    matrix = cv2.getRotationMatrix2D((width / 2, height / 2), angle, level["zoom"])
    matrix[:, 2] += (dx, dy)
    shaken = cv2.warpAffine(frame, matrix, (width, height))
    move_x, move_y = np.subtract(pose[:2], previous_pose[:2])
    blur_px = int(EXPOSURE * math.hypot(move_x, move_y))
    if blur_px >= 2:
        shaken = motion_blur(shaken, blur_px, math.degrees(math.atan2(move_y, move_x)))
    if level["wobble"]:
        shaken = rolling_wobble(shaken, level["wobble"] * scale, index * 1.7)
    return shaken, math.hypot(move_x, move_y), matrix

def shaken_passes(frames, passes):
    """Shake each frame once per (level, seed) pass, so the source is decoded only once.

    Yield the pass index, the shaken frame, its move in px and its matrix."""
    scale = frame_size(frames)[0] / SHAKE_WIDTH_PX
    paths = [shake_path(len(frames), level, scale, seed) for level, seed in passes]
    for index, frame in enumerate(frames):
        for number, ((level, _), path) in enumerate(zip(passes, paths)):
            yield number, *shake_frame(frame, path[index], path[max(index - 1, 0)], level, scale, index)

def shaken_frames(frames, level, seed=SEED):
    """Yield each frame shaken at the given level, with its move in px and its matrix."""
    for _, shaken, move, matrix in shaken_passes(frames, [(level, seed)]):
        yield shaken, move, matrix

def write_shaken(frames, fps, level, path):
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, frame_size(frames))
    try:
        if not writer.isOpened():
            raise OSError(f"Cannot write shaken video to {path}")
        for shaken, _, _ in shaken_frames(frames, level):
            writer.write(shaken)
    finally:
        writer.release()

def map_point(matrix, x, y):
    """Return where the affine matrix moves the point (x, y)."""
    mx, my = matrix @ (x, y, 1)
    return float(mx), float(my)

def position_errors(expected, found):
    """Return the distance in px for each ID in both {id: (x, y)} maps."""
    return [math.dist(expected[marker_id], found[marker_id]) for marker_id in expected if marker_id in found]

def first_by_id(markers):
    """Return {id: (cx, cy)}, keeping the first marker of each ID."""
    positions = {}
    for marker_id, cx, cy, *_ in markers:
        positions.setdefault(marker_id, (cx, cy))
    return positions

def shake_runs(frames, levels, detector):
    """Return per level the per-frame raw and tracked {id: (cx, cy)}, movement in px and shake matrices."""
    trackers = [MarkerTracker() for _ in levels]
    runs     = [([], [], [], []) for _ in levels]
    for number, shaken, move, matrix in shaken_passes(frames, [(level, SEED) for level in levels]):
        raw, tracked, moves, matrices = runs[number]
        found = find_markers(shaken, detector)
        raw.append(first_by_id(found))
        tracked.append(first_by_id(trackers[number].update(found)))
        moves.append(move)
        matrices.append(matrix)
    return runs

def mean_error(expected, found):
    errors = [e for exp, fnd in zip(expected, found) for e in position_errors(exp, fnd)]
    return float(np.mean(errors)) if errors else math.nan

def shake_rates(frames, detector):
    """Return the real marker IDs and, per level, the share of clean detections kept."""
    runs = dict(zip(SHAKE_LEVELS, shake_runs(frames, SHAKE_LEVELS.values(), detector)))
    clean_raw, clean_tracked, _, _ = runs["clean"]
    counts = {}
    for ids in clean_tracked:
        for marker_id in ids:
            counts[marker_id] = counts.get(marker_id, 0) + 1
    real      = {marker_id for marker_id, count in counts.items() if count >= REAL_MIN_FRAMES}
    reference = [ids.keys() & real for ids in clean_raw]
    total     = sum(len(ids) for ids in reference)
    rates = {}
    for name, (raw, tracked, moves, matrices) in runs.items():
        expected = [{marker_id: map_point(matrix, *positions[marker_id]) for marker_id in positions if marker_id in real}
                    for positions, matrix in zip(clean_raw, matrices)]
        rates[name] = dict(
            move_px     = float(np.mean(moves)),
            move_p95_px = float(np.percentile(moves, 95)),
            raw         = sum(len(r & s.keys()) for r, s in zip(reference, raw)) / total,
            tracked     = sum(len(r & s.keys()) for r, s in zip(reference, tracked)) / total,
            false_ids   = 100 * sum(len(s.keys() - real) for s in tracked) / len(frames),
            raw_err_px     = mean_error(expected, raw),
            tracked_err_px = mean_error(expected, tracked),
        )
    return real, rates

def format_px(value):
    return "-" if math.isnan(value) else f"{value:.1f}"

def print_shake_table(frames, detector):
    real, rates = shake_rates(frames, detector)
    print(f"{len(frames)} frames, real markers {sorted(real)}")
    print(f"{'level':<10}{'move px':>9}{'p95':>6}{'raw':>8}{'tracked':>9}{'false IDs/100 frames':>22}"
          f"{'raw err':>9}{'tracked err':>13}")
    for name, rate in rates.items():
        print(f"{name:<10}{rate['move_px']:>9.1f}{rate['move_p95_px']:>6.0f}{100 * rate['raw']:>7.1f}%"
              f"{100 * rate['tracked']:>8.1f}%{rate['false_ids']:>22.1f}"
              f"{format_px(rate['raw_err_px']):>9}{format_px(rate['tracked_err_px']):>13}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", help="footage to shake; without it, a generated marker is used")
    parser.add_argument("--dict", default=detect.ARUCO_DICT, help="cv2.aruco dictionary name")
    parser.add_argument("--write", metavar="OUT", help="save the footage shaken at --level instead of measuring")
    parser.add_argument("--level", default="moderate", choices=SHAKE_LEVELS, help="shake level for --write")
    args = parser.parse_args()

    if args.write and not args.source:
        parser.error("--write needs --source")
    if args.write and Path(args.write).resolve() == Path(args.source).resolve():
        parser.error("--write would overwrite --source while reading it")
    if args.source:
        frames = VideoFrames(args.source)
        if not frames:
            parser.error(f"no frames in {args.source}")
    if args.write:
        write_shaken(frames, frames.fps, SHAKE_LEVELS[args.level], args.write)
        print(f"[INFO] {len(frames)} frames shaken at {args.level} saved to {args.write}")
        return
    detector = detect.make_detector(args.dict)
    if args.source:
        print_shake_table(frames, detector)
        return
    print_table("blur px", BLUR_PX, lambda frame, level: blur_rate(frame, level, detector))
    print_table("wobble px", WOBBLE_PX, lambda frame, level: wobble_rate(frame, level, detector))

if __name__ == "__main__":
    main()

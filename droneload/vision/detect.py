from .camera_opencv import OpenCVCamera
from .recording import LiveRecorder, open_writer
from .tracking.tracker import MarkerTracker
from contextlib import ExitStack
import argparse
import cv2
import csv
import time
import os
import numpy as np

# ArUco settings 
ARUCO_DICT        = "DICT_4X4_50"
ARUCO_DICTS       = sorted(name for name in dir(cv2.aruco) if name.startswith("DICT_"))
MIN_SIDE_PX       = 10
DETECTION_LOG     = "detections.csv"
WRITE_COOLDOWN_MS = 1000
DEBUG_IMAGE_PATH  = "aruco_debug.jpg"
SAVE_EVERY_SEC    = 2.0
LOG_EVERY_SEC     = 2.0
REOPEN_AFTER_SEC  = 2.0  # a live camera is reopened after this long without frames
SHOW_WINDOW       = "droneload"
RECORD_FPS        = 30  # also the rate assumed for a file that reports none
REJECTED_COLOR    = (128, 128, 128)  # markers the tracker has not confirmed
CLAHE             = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))

# labels
ARUCO_LABELS = {
    0:  "zone_de_decollage",
    1:  "robot",
    2:  "align",
    3:  "align",
    4:  "fenetre_recto_droite_bas",
    5:  "fenetre_recto_droite_haut",
    6:  "fenetre_recto_gauche_haut",
    7:  "fenetre_recto_gauche_bas",
    8:  "fenetre_verso_bas",
    9:  "fenetre_verso_haut",
}

#  Helpers 
def now_ms() -> int:
    return int(time.time() * 1000)

def source_fps(camera):
    """Frame rate of a finite source (a file), or None for a live camera."""
    if not getattr(camera, "finite", False):
        return None
    return getattr(camera, "fps", 0) or RECORD_FPS

def frames_due(elapsed_s: float, written: int, fps: float = RECORD_FPS) -> int:
    """Copies of the current frame to write so a recording keeps real time."""
    return max(0, int(elapsed_s * fps) + 1 - written)

def show_delay_ms(due_s: float, now_s: float) -> int:
    """cv2.waitKey delay that holds a frame until due_s; waitKey needs at least 1 ms."""
    return max(1, round(1000 * (due_s - now_s)))

def preprocess(gray: np.ndarray) -> np.ndarray:
    """CLAHE adaptive contrast enhancement for variable lighting."""
    return CLAHE.apply(gray)

def make_detector(dict_name: str = ARUCO_DICT) -> cv2.aruco.ArucoDetector:
    aruco_dict = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, dict_name))
    params = cv2.aruco.DetectorParameters()

    # Adaptive threshold range - handles bright/dark scenes
    params.adaptiveThreshWinSizeMin  = 3
    params.adaptiveThreshWinSizeMax  = 53
    params.adaptiveThreshWinSizeStep = 10
    params.adaptiveThreshConstant    = 7

    # Allow smaller markers (useful when drone is higher)
    params.minMarkerPerimeterRate      = 0.02

    return cv2.aruco.ArucoDetector(aruco_dict, params)

def marker_min_side(corner) -> float:
    pts   = corner[0]
    sides = [float(cv2.norm(pts[i] - pts[(i + 1) % 4])) for i in range(4)]
    return min(sides)

def center_of(corner):
    pts = corner[0]
    return round(float(pts[:, 0].mean()), 1), round(float(pts[:, 1].mean()), 1)

def init_csv(path):
    exists = os.path.isfile(path)
    f      = open(path, "a", newline="")
    writer = csv.writer(f)
    if not exists:
        try:
            writer.writerow(["timestamp_ms", "id", "label", "cx", "cy"])
            f.flush()
        except BaseException:
            f.close()
            raise
    return f, writer

def print_detections(detect_ms, detected_info):
    print(f"\n[{time.strftime('%H:%M:%S')}] detect={detect_ms:.1f}ms")
    if detected_info:
        for mid, label, cx, cy in detected_info:
            print(f"  ID={mid:>2}  label={label:<40}  center=({cx},{cy})")
    else:
        print("  No markers detected.")

def draw_status(vis, detect_ms, fps, confirmed, rejected):
    """Draw detection time, frame rate and marker counts in the top-left corner."""
    text = f"detect {detect_ms:.1f} ms  {fps:.0f} fps  confirmed {confirmed}  rejected {rejected}"
    cv2.rectangle(vis, (0, 0), (520, 36), (0, 0, 0), -1)
    cv2.putText(vis, text, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)

def annotate(frame, raw, found, detect_ms, fps):
    """Copy the frame and draw the reported markers, the rejected ones and the status line.

    raw holds the (id, corner) detections, found the (id, cx, cy) positions reported from them.
    """
    vis       = frame.copy()
    corner_of = {}
    for marker_id, corner in raw:
        corner_of.setdefault(marker_id, []).append(corner)

    # Draw the raw outline nearest each reported position
    kept     = [min(corner_of[marker_id], key=lambda c: cv2.norm(c[0].mean(axis=0) - (cx, cy)))
                for marker_id, cx, cy in found]
    kept_set = {id(corner) for corner in kept}
    rejected = [corner for _, corner in raw if id(corner) not in kept_set]
    if rejected:
        cv2.aruco.drawDetectedMarkers(vis, rejected, borderColor=REJECTED_COLOR)
    if kept:
        cv2.aruco.drawDetectedMarkers(vis, kept, np.array([m for m, _, _ in found]).reshape(-1, 1))
    draw_status(vis, detect_ms, fps, len(kept), len(rejected))
    return vis

def make_camera(source):
    if source == "rubikpi-csi":
        from .camera_rubikpi_csi import RubikPiCSICamera
        return RubikPiCSICamera(camera=0, size=(1280, 720), fps=30)
    if source == "picamera":
        from .camera_picamera2 import PiCamera2Source
        return PiCamera2Source(size=(1280, 720))
    return OpenCVCamera(source, size=(1280, 720), fps=30)

# Main
def main():
    parser = argparse.ArgumentParser(description="Real-time ArUco marker detection")
    parser.add_argument("--source", default="0",
                        help="rubikpi-csi, picamera, or anything cv2.VideoCapture opens: "
                             "device index, video file, image sequence, GStreamer pipeline "
                             "(default: 0)")
    parser.add_argument("--dict", default=ARUCO_DICT, choices=ARUCO_DICTS, metavar="DICTIONARY",
                        help=f"cv2.aruco dictionary name (default: {ARUCO_DICT})")
    parser.add_argument("--no-track", action="store_true",
                        help="report every detection, without confirming it across frames")
    parser.add_argument("--show", action="store_true",
                        help="show the annotated video in a window; press q to stop")
    parser.add_argument("--record", metavar="FILE",
                        help="save the annotated video to FILE, e.g. out.mp4")
    args = parser.parse_args()

    csv_file = recorder = None
    cleanup  = ExitStack()   # runs every callback, even if one of them fails

    try:
        camera = make_camera(args.source)
        cleanup.callback(camera.release)
        if not camera.open():
            print("[ERROR] Camera failed to open. Exiting.")
            exit(1)

        detector         = make_detector(args.dict)
        tracker          = None if args.no_track else MarkerTracker()
        csv_file, writer = init_csv(DETECTION_LOG)
        cleanup.callback(csv_file.close)
        if args.show:
            cleanup.callback(cv2.destroyAllWindows)
        last_written     = {}
        last_save        = 0.0
        last_log         = 0.0
        last_frame       = None
        record_start     = 0.0
        show_start       = None
        last_tick        = None
        failing_since    = None
        fps              = 0.0
        file_fps         = source_fps(camera)
        start_ms         = now_ms()
        frame_index      = 0

        print("[INFO] Starting detection loop... Press Ctrl+C to stop.")

        while True:
            ret, frame = camera.read()
            if not ret or frame is None:
                if getattr(camera, "finite", False):
                    # Show the last frame, since tracking hides the first one
                    if last_frame is not None:
                        print_detections(*last_frame[:2])
                        cv2.imwrite(DEBUG_IMAGE_PATH, annotate(*last_frame[2]))
                    print("[INFO] End of source.")
                    break
                if failing_since is None:
                    failing_since = time.monotonic()
                    print("[WARNING] No frame from the camera. Retrying.")
                elif time.monotonic() - failing_since >= REOPEN_AFTER_SEC:
                    print("[WARNING] Reopening the camera.")
                    camera.release()
                    camera.open()
                    failing_since = time.monotonic()
                time.sleep(0.05)
                continue
            failing_since = None

            t0 = time.perf_counter()

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = preprocess(gray)
            corners, ids, _ = detector.detectMarkers(gray)

            detect_ms = (time.perf_counter() - t0) * 1000.0
            ts  = now_ms() if file_fps is None else start_ms + round(1000 * frame_index / file_fps)
            frame_index += 1
            now = time.time()

            detected_info  = []
            found          = []
            raw            = []
            if ids is not None and len(corners) > 0:
                for corner, marker_id in zip(corners, ids.flatten()):
                    side = marker_min_side(corner)
                    if side < MIN_SIDE_PX:
                        continue
                    found.append((int(marker_id), *center_of(corner), side))
                    raw.append((int(marker_id), corner))

            if tracker is not None:
                found = tracker.update(found)
            else:
                found = [(marker_id, cx, cy) for marker_id, cx, cy, _ in found]

            rows_written = False
            for marker_id, cx, cy in found:
                label = ARUCO_LABELS.get(marker_id, f"unknown_{marker_id}")
                detected_info.append((marker_id, label, cx, cy))

                last_ts = last_written.get(marker_id, 0)
                if ts - last_ts >= WRITE_COOLDOWN_MS:
                    writer.writerow([ts, marker_id, label, cx, cy])
                    last_written[marker_id] = ts
                    rows_written = True
            if rows_written:
                csv_file.flush()

            tick = time.perf_counter()
            if last_tick is not None:
                # Frames processed per second, smoothed so the number is readable
                dt  = max(tick - last_tick, 1e-6)
                fps = 0.9 * fps + 0.1 / dt if fps else 1 / dt
            last_tick = tick

            copies = 0
            if args.record:
                if recorder is None:
                    size = (frame.shape[1], frame.shape[0])
                    try:
                        if file_fps is None:
                            recorder = LiveRecorder(args.record, RECORD_FPS, size)
                        else:
                            recorder = open_writer(args.record, file_fps, size)
                    except OSError as error:
                        print(f"[ERROR] {error}")
                        if file_fps is not None:
                            exit(1)
                        print("[WARNING] Detection continues without recording.")
                        args.record = None
                    else:
                        cleanup.callback(recorder.release)
                        record_start = time.perf_counter()
                if recorder is not None:
                    # A file is encoded in full; a live camera must not wait for the encoder
                    copies = 1 if file_fps is not None else recorder.accept(
                        frames_due(time.perf_counter() - record_start, recorder.offered))

            # Drawing is only worth its cost on frames that are used
            save_due   = now - last_save >= SAVE_EVERY_SEC
            vis = annotate(frame, raw, found, detect_ms, fps) if copies or args.show or save_due else None

            for _ in range(copies):
                recorder.write(vis)

            if args.show:
                cv2.imshow(SHOW_WINDOW, vis)
                delay = 1
                if file_fps is not None:
                    # A video file plays at its own speed: hold each frame until the next is due
                    if show_start is None:
                        show_start = time.perf_counter()
                    delay = show_delay_ms(show_start + frame_index / file_fps, time.perf_counter())
                if cv2.waitKey(delay) & 0xFF == ord("q"):
                    print("\n[INFO] Stopping...")
                    break

            # Terminal log
            if now - last_log >= LOG_EVERY_SEC:
                last_log = now
                print_detections(detect_ms, detected_info)

            #  Save debug image 
            if save_due:
                last_save = now
                cv2.imwrite(DEBUG_IMAGE_PATH, vis)

            if file_fps is not None:
                last_frame = (detect_ms, detected_info, (frame, raw, found, detect_ms, fps))

    except KeyboardInterrupt:
        print("\n[INFO] Stopping...")

    finally:
        cleanup.close()
        if csv_file is not None:
            print(f"[INFO] Camera released. Detections saved to {DETECTION_LOG}")

    if recorder is not None and file_fps is not None:
        print(f"[INFO] Video saved to {args.record}")


if __name__ == "__main__":
    main()

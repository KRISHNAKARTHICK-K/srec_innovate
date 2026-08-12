"""
vehicle_entry_system.py
-----------------------
AI-Based Vehicle Entry and Exit Monitoring with Number Plate Recognition
=========================================================================

Full pipeline
─────────────
  Camera  →  [Stage 1] YOLOv8 vehicle detection
          →  [Stage 2] Contour-based plate localisation
          →  [Stage 3] Image preprocessing (upscale, filter, threshold, sharpen)
          →  [Stage 4] EasyOCR on cropped plate
          →  [Stage 5] OCR error correction + Indian regex validation
          →  [Stage 6] Plate tracking (de-duplication)
          →  OpenCV display with bounding boxes + timestamps

Run
───
    python vehicle_entry_system.py              # use webcam (index 0)
    python vehicle_entry_system.py --source 1   # webcam index 1
    python vehicle_entry_system.py --source video.mp4  # video file

Dependencies
────────────
    pip install ultralytics easyocr opencv-python numpy
"""

import argparse
import os
import time
from collections import deque
from datetime import datetime
import requests
import torch

import cv2
import numpy as np

# ── Ultralytics monkey-patches cv2.imshow with a broken headless wrapper.
# Save the real function BEFORE importing ultralytics, then restore it.
_real_imshow = cv2.imshow
from ultralytics import YOLO
cv2.imshow = _real_imshow   # restore the original GUI-capable imshow

from ocr_engine import read_plate_text
from plate_localizer import crop_plate, localise_plate
from plate_preprocessor import preprocess_plate
from plate_validator import validate_and_correct

# ─────────────────────────────────────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────────────────────────────────────

# COCO classes that count as "vehicles"
VEHICLE_CLASSES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}

# Minimum YOLO confidence to accept a vehicle detection
YOLO_CONF_THRESHOLD = 0.40          # increased: reduces false detections

# Minimum OCR confidence to attempt validation
OCR_CONF_THRESHOLD = 0.10           # accept weaker OCR reads

# When True the full frame is also scanned for plates even if no vehicle found
FULLFRAME_FALLBACK = True           # scan full frame when no vehicle detected

# Print per-stage debug info to console (set True to diagnose detection failures)
DEBUG = False

# How many frames a plate stays in the "recent" tracking window
TRACKING_TTL_FRAMES = 60

# How long (seconds) a confirmed plate is displayed on screen
DISPLAY_DURATION_SEC = 5.0

# OCR frame skip — run OCR only every Nth frame (1 = every frame, 5 = every 5th)
OCR_FRAME_SKIP = 5

# Minimum vehicle bounding box area (pixels²) to attempt OCR
MIN_VEHICLE_AREA = 8000

# Colours (BGR)
COL_GREEN  = (0, 220, 80)
COL_YELLOW = (0, 200, 255)
COL_RED    = (0, 60, 220)
COL_WHITE  = (255, 255, 255)
COL_BLACK  = (0, 0, 0)
COL_BLUE   = (255, 140, 0)


# ─────────────────────────────────────────────────────────────────────────────
# Fuzzy string matching
# ─────────────────────────────────────────────────────────────────────────────

def _levenshtein(a: str, b: str) -> int:
    """Pure-Python Levenshtein distance (no deps)."""
    m, n = len(a), len(b)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev = dp[:]
        dp[0] = i
        for j in range(1, n + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev[j - 1] + cost)
    return dp[n]


def _plate_similarity(a: str, b: str) -> float:
    """Return 0.0–1.0 similarity ratio between two plate strings."""
    if not a or not b:
        return 0.0
    max_len = max(len(a), len(b))
    dist = _levenshtein(a, b)
    return 1.0 - (dist / max_len)


# ─────────────────────────────────────────────────────────────────────────────
# Plate tracking  (with fuzzy matching + candidate stabilisation)
# ─────────────────────────────────────────────────────────────────────────────

# Minimum similarity to treat two OCR reads as the same vehicle
SIMILARITY_THRESHOLD = 0.70

# How many consistent OCR reads are needed before a plate is confirmed
CONFIRMATION_COUNT = 3

# Maximum candidate reads to keep for temporal smoothing / majority voting
MAX_CANDIDATE_HISTORY = 5


class LogisticsTracker:
    """
    Tracks vehicles by plate number. Features:
      • Fuzzy matching  – similar OCR reads (e.g. RJ11CV0026 vs RJ11CV0021)
        are treated as the same vehicle.
      • Candidate buffer – a plate is only "confirmed" after CONFIRMATION_COUNT
        consistent reads, eliminating noisy one-off OCR errors.
      • Temporal smoothing – maintains a rolling window of the last N OCR
        reads and picks the majority-vote plate string.
    """

    def __init__(self, cooldown_sec: float = 15.0):
        self.cooldown_sec = cooldown_sec
        self.wait_threshold_sec = 10.0      # > 10 seconds -> WAITING
        self.alert_threshold_sec = 30.0     # > 30 seconds -> ALERT
        self.vehicles: dict[str, dict] = {}
        self.current_frame = 0

        # ── candidate buffer for stabilisation ────────────────────────────
        # key = canonical plate, value = list of raw OCR reads
        self._candidates: dict[str, list[str]] = {}

    def tick(self):
        self.current_frame += 1

    # ── fuzzy lookup ──────────────────────────────────────────────────────

    def _find_similar_plate(self, plate: str) -> str | None:
        """
        Return the canonical plate string if *plate* closely matches an
        already-tracked vehicle (similarity >= SIMILARITY_THRESHOLD).
        """
        best_match = None
        best_sim = 0.0
        for known in self.vehicles:
            sim = _plate_similarity(plate, known)
            if sim > best_sim:
                best_sim = sim
                best_match = known
        if best_sim >= SIMILARITY_THRESHOLD:
            return best_match
        # Also check unconfirmed candidates
        for known in self._candidates:
            sim = _plate_similarity(plate, known)
            if sim > best_sim:
                best_sim = sim
                best_match = known
        if best_sim >= SIMILARITY_THRESHOLD and best_match in self._candidates:
            return best_match
        return None

    # ── majority vote ─────────────────────────────────────────────────────

    @staticmethod
    def _majority_vote(reads: list[str]) -> str:
        """Return the most common string in *reads*."""
        from collections import Counter
        if not reads:
            return ""
        counts = Counter(reads)
        return counts.most_common(1)[0][0]

    # ── stabilise: require N consistent reads ─────────────────────────────

    def stabilise(self, raw_plate: str) -> str | None:
        """
        Feed a raw OCR read. Returns the confirmed plate string once
        CONFIRMATION_COUNT consistent reads have been seen, else None.

        If the plate fuzzy-matches an already-confirmed vehicle, it is
        returned immediately (the vehicle is already tracked).
        """
        # Already tracking this exact plate → pass through
        if raw_plate in self.vehicles:
            return raw_plate

        # Fuzzy match to an existing tracked vehicle → use canonical
        match = self._find_similar_plate(raw_plate)
        if match and match in self.vehicles:
            return match

        # ── candidate buffer ──────────────────────────────────────────────
        # Find which candidate bucket this read belongs to
        bucket_key = match if (match and match in self._candidates) else None

        if bucket_key is None:
            # New candidate
            self._candidates[raw_plate] = [raw_plate]
            return None

        # Append to existing bucket
        self._candidates[bucket_key].append(raw_plate)
        reads = self._candidates[bucket_key][-MAX_CANDIDATE_HISTORY:]
        self._candidates[bucket_key] = reads

        if len(reads) >= CONFIRMATION_COUNT:
            confirmed = self._majority_vote(reads)
            # Clean up candidate buffer
            self._candidates.pop(bucket_key, None)
            return confirmed

        return None

    # ── main update ───────────────────────────────────────────────────────

    def update(self, plate: str) -> dict | None:
        """
        Updates tracker with a newly detected plate.
        Returns event dict if there is a significant change, else None.
        """
        now = time.time()

        if plate not in self.vehicles:
            # New entry
            self.vehicles[plate] = {
                'entryTime': now,
                'lastSeen': now,
                'status': 'Arrived',
                'alerted': False,
                'completed': False,
                'expireFrame': self.current_frame
            }
            return {'type': 'ENTRY', 'plate': plate, 'data': self.vehicles[plate]}

        v_data = self.vehicles[plate]
        time_since_last_seen = now - v_data['lastSeen']

        if v_data['completed']:
            # Reset state for a new entry if seen after cooldown
            if time_since_last_seen > self.cooldown_sec:
                v_data['entryTime'] = now
                v_data['lastSeen'] = now
                v_data['status'] = 'Arrived'
                v_data['alerted'] = False
                v_data['completed'] = False
                return {'type': 'ENTRY', 'plate': plate, 'data': v_data}
            return None

        v_data['lastSeen'] = now
        v_data['expireFrame'] = self.current_frame
        return None

    # ── background events (exit / waiting / alert) ────────────────────────

    def check_background_events(self) -> list[dict]:
        """Check all active vehicles for time-based status changes."""
        now = time.time()
        events = []

        for plate, v_data in list(self.vehicles.items()):
            if v_data['completed']:
                continue

            wait_time = now - v_data['entryTime']
            time_since_last_seen = now - v_data['lastSeen']
            old_status = v_data['status']

            if time_since_last_seen > self.cooldown_sec:
                v_data['status'] = 'Exited'
                v_data['exitTime'] = now
                v_data['completed'] = True
                events.append({'type': 'EXIT', 'plate': plate, 'data': v_data})
                continue

            if wait_time > self.alert_threshold_sec and not v_data.get('alerted'):
                v_data['status'] = 'ALERT'
                v_data['alerted'] = True
                events.append({'type': 'ALERT', 'plate': plate, 'data': v_data})
                continue

            if wait_time > self.wait_threshold_sec and old_status == 'Arrived':
                v_data['status'] = 'WAITING'
                events.append({'type': 'STATUS_CHANGE', 'plate': plate, 'data': v_data})

        return events

    # ── housekeeping ──────────────────────────────────────────────────────

    def cleanup(self):
        """Cleanup very old completed records to prevent memory leak."""
        now = time.time()
        plates_to_remove = [p for p, d in self.vehicles.items()
                            if d['completed'] and now - d['lastSeen'] > 300]
        for plate in plates_to_remove:
            self.vehicles.pop(plate, None)
        # Also purge stale candidates
        stale = [k for k, v in self._candidates.items() if len(v) < CONFIRMATION_COUNT]
        if self.current_frame % 150 == 0:   # every ~5 seconds at 30 fps
            for k in stale:
                self._candidates.pop(k, None)

    def get_active_vehicles(self):
        return [(p, d) for p, d in self.vehicles.items() if not d['completed']]

    @property
    def active_count(self) -> int:
        return len(self.get_active_vehicles())

    def get_wait_time_formatted(self, plate: str) -> str:
        if plate in self.vehicles:
            v_data = self.vehicles[plate]
            if v_data['completed']:
                seconds = int(v_data['exitTime'] - v_data['entryTime'])
            else:
                seconds = int(time.time() - v_data['entryTime'])
            mins, secs = divmod(seconds, 60)
            return f"{mins:02d}:{secs:02d}"
        return "00:00"


# ─────────────────────────────────────────────────────────────────────────────
# Logging & Console Output
# ─────────────────────────────────────────────────────────────────────────────

def print_console_update(plate: str, v_data: dict, is_exit: bool = False, is_alert: bool = False):
    entry_str = datetime.fromtimestamp(v_data['entryTime']).strftime("%H:%M")
    status = v_data['status']
    
    if is_alert:
        print("\n\u26A0 Vehicle waiting too long\n")
        return
        
    if is_exit:
        exit_str = datetime.fromtimestamp(v_data['exitTime']).strftime("%H:%M")
        wait_seconds = int(v_data['exitTime'] - v_data['entryTime'])
    else:
        wait_seconds = int(time.time() - v_data['entryTime'])
        
    wait_mins = wait_seconds // 60
    wait_str = f"{wait_mins} minutes" if wait_mins > 0 else f"{wait_seconds} seconds"
    
    print()
    print(f"Vehicle: {plate}")
    
    if is_exit:
        print(f"Exit Time: {exit_str}")
        print(f"Status: {status}")
    elif status == 'WAITING':
        print(f"Waiting Time: {wait_str}")
        print(f"Status: {status}")
    else: # Arrived
        print(f"Entry Time: {entry_str}")
        print(f"Status: {status}")
    print()

def send_vehicle_event(plate: str, status: str, confidence: float = 0.0):
    """Send tracking event to the FastAPI backend."""
    try:
        print(f"[DEBUG AI] Sending event to backend: plate={plate}, status={status}, conf={confidence:.2f}")
        response = requests.post(
            "http://localhost:8000/vehicle/event",
            json={
                "plate": plate,
                "status": status,
                "confidence": confidence
            },
            timeout=1.0
        )
        print(f"[DEBUG AI] Backend response: {response.status_code}")
    except Exception as e:
        if DEBUG:
            print(f"[WARN] Failed to send event to backend: {e}")


# ─────────────────────────────────────────────────────────────────────────────
# Drawing utilities
# ─────────────────────────────────────────────────────────────────────────────

def draw_vehicle_box(frame: np.ndarray,
                     x1: int, y1: int, x2: int, y2: int,
                     label: str):
    """Draw a thin vehicle bounding box."""
    cv2.rectangle(frame, (x1, y1), (x2, y2), COL_YELLOW, 1)
    cv2.putText(frame, label, (x1, y1 - 4),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, COL_YELLOW, 1, cv2.LINE_AA)

def draw_plate_box(frame: np.ndarray,
                   fx1: int, fy1: int,        # vehicle offset in full frame
                   px: int, py: int, pw: int, ph: int,
                   plate_text: str,
                   status: str,
                   wait_time: str):
    """Draw a prominent plate bounding box and overlay text."""
    ax1 = fx1 + px
    ay1 = fy1 + py
    ax2 = fx1 + px + pw
    ay2 = fy1 + py + ph

    # Plate rectangle
    cv2.rectangle(frame, (ax1, ay1), (ax2, ay2), COL_GREEN, 2)

    # Background pill for the text
    label = f"  {plate_text} | {status} ({wait_time})  "
    (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
    cv2.rectangle(frame, (ax1, ay1 - th - 10), (ax1 + tw + 4, ay1), COL_GREEN, -1)
    cv2.putText(frame, label, (ax1 + 2, ay1 - 4),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, COL_BLACK, 2, cv2.LINE_AA)


def draw_hud(frame: np.ndarray,
             fps: float,
             tracker: LogisticsTracker):
    """Draw a heads-up display on the top-left corner."""
    h, w = frame.shape[:2]

    # Semi-transparent dark panel
    all_vp = tracker.get_active_vehicles()
    start_idx = max(0, len(all_vp) - 5)
    active_items = [all_vp[i] for i in range(start_idx, len(all_vp))]
    panel_h = 24 + 18 * max(len(active_items), 1) + 48
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (320, panel_h), (20, 20, 20), -1)
    cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)

    y = 20
    cv2.putText(frame, "AI Logistics Monitor", (8, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, COL_WHITE, 1, cv2.LINE_AA)
    y += 18
    cv2.putText(frame, f"FPS: {fps:5.1f}  |  Vehicles Inside: {tracker.active_count}",
                (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, COL_YELLOW, 1, cv2.LINE_AA)
    y += 20
    cv2.putText(frame, "Active Vehicles:", (8, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, COL_WHITE, 1, cv2.LINE_AA)
    for plate, v_data in active_items:
        y += 18
        status = v_data['status']
        wait = tracker.get_wait_time_formatted(plate)
        cv2.putText(frame, f"  {plate} | Wait: {wait} | {status}", (8, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.44, COL_GREEN, 1, cv2.LINE_AA)


# ─────────────────────────────────────────────────────────────────────────────
# Main pipeline
# ─────────────────────────────────────────────────────────────────────────────

def run(source):
    # ----- initialise models ------------------------------------------------
    print("[INFO] Loading YOLOv8 model …")
    model = YOLO("yolov8n.pt")          # downloads automatically on first run

    # ── GPU acceleration ────────────────────────────────────────────────────
    use_gpu = torch.cuda.is_available()
    if use_gpu:
        model.to("cuda")
        print(f"[INFO] YOLOv8 running on GPU: {torch.cuda.get_device_name(0)}")
    else:
        print("[INFO] YOLOv8 running on CPU (install CUDA PyTorch for GPU).")
    print("[INFO] YOLOv8 ready.")
    print("[INFO] Opening video source …")

    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open source: {source}")

    # ── Camera buffer control — reduce latency ──────────────────────────────
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    tracker = LogisticsTracker(cooldown_sec=15.0)

    fps_counter = 0
    fps_display = 0.0
    fps_timer = time.time()

    print("[INFO] Running — press Q to quit.")
    print("[INFO] TIP  : Hold the plate clearly in front of the camera.")
    print("[INFO] DEBUG: Run with --debug flag to see per-stage output.\n")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[INFO] Stream ended.")
            break

        tracker.tick()
        fps_counter += 1

        # ── FPS calculation ─────────────────────────────────────────────────
        elapsed = time.time() - fps_timer
        if elapsed >= 1.0:
            fps_display = fps_counter / elapsed
            fps_counter = 0
            fps_timer = time.time()

        # ── Cleanup old records ─────────────────────────────────────────────
        tracker.cleanup()

        # ── Check background time-based events ──────────────────────────────
        bg_events = tracker.check_background_events()
        for event in bg_events:
            v_data = event['data']
            if event['type'] == 'ALERT':
                print_console_update(event['plate'], v_data, is_alert=True)
                send_vehicle_event(event['plate'], "ALERT")
            elif event['type'] == 'EXIT':
                print_console_update(event['plate'], v_data, is_exit=True)
                send_vehicle_event(event['plate'], "Exited")
            elif event['type'] == 'STATUS_CHANGE':
                print_console_update(event['plate'], v_data)
                send_vehicle_event(event['plate'], v_data['status'])

        # ── Resize frame for faster detection ────────────────────────────────
        frame = cv2.resize(frame, (960, 540))

        # ── Stage 1: YOLOv8 vehicle detection (tracking mode) ────────────────
        results = model.track(
            frame,
            conf=YOLO_CONF_THRESHOLD,
            classes=list(VEHICLE_CLASSES.keys()),
            verbose=False,
            persist=True,
        )

        detections = results[0].boxes
        frame_h, frame_w = frame.shape[:2]

        # ── Collect regions to scan ──────────────────────────────────────────
        regions_to_scan = []

        for box in detections:
            cls_id = int(box.cls[0])
            conf   = float(box.conf[0])
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(frame_w, x2), min(frame_h, y2)

            # ── Skip small vehicles ──────────────────────────────────────────
            box_area = (x2 - x1) * (y2 - y1)
            if box_area < MIN_VEHICLE_AREA:
                continue

            vehicle_label = f"{VEHICLE_CLASSES[cls_id]} {conf:.0%}"
            draw_vehicle_box(frame, x1, y1, x2, y2, vehicle_label)
            if DEBUG:
                print(f"[S1] Vehicle: {vehicle_label}  box=({x1},{y1},{x2},{y2})")
            regions_to_scan.append((frame[y1:y2, x1:x2], x1, y1))

        # Full-frame fallback — only when no vehicle detected AND no plates
        # are actively tracked (avoids expensive full-frame OCR when
        # the tracker already has vehicles).
        is_fullframe = False
        if FULLFRAME_FALLBACK and len(regions_to_scan) == 0:
            if tracker.active_count == 0:
                if DEBUG:
                    print("[S1] No vehicle detected — using full frame as fallback")
                regions_to_scan.append((frame, 0, 0))
                is_fullframe = True

        for (vehicle_crop, off_x, off_y) in regions_to_scan:
            if vehicle_crop.size == 0:
                continue

            # ── Stage 2: Plate localisation ──────────────────────────────────
            plate_box = localise_plate(vehicle_crop)
            if plate_box is None:
                if DEBUG:
                    print("[S2] No plate contour found")
                continue
            if DEBUG:
                print(f"[S2] Plate box: {plate_box}")

            plate_crop = crop_plate(vehicle_crop, plate_box)
            if plate_crop.size == 0:
                continue

            # ── Stage 3: Preprocessing ───────────────────────────────────────
            preprocessed = preprocess_plate(plate_crop)

            # ── Stage 4: OCR ─────────────────────────────────────────────────
            # Frame-skip: run OCR every Nth frame only (lighter skip
            # during fullframe mode so plates are still detected quickly)
            skip_interval = 3 if is_fullframe else OCR_FRAME_SKIP
            if tracker.current_frame % skip_interval != 0:
                continue

            # Skip small vehicle crops
            if not is_fullframe:
                vh, vw = vehicle_crop.shape[:2]
                if vh * vw < MIN_VEHICLE_AREA:
                    continue

            raw_text, ocr_conf = read_plate_text(preprocessed)
            if DEBUG:
                print(f"[S4] OCR raw={raw_text!r}  conf={ocr_conf:.2f}")
            if not raw_text or ocr_conf < OCR_CONF_THRESHOLD:
                if DEBUG:
                    print(f"[S4] Skipped — conf {ocr_conf:.2f} < threshold {OCR_CONF_THRESHOLD}")
                continue

            # ── Stage 5: Validation & correction ─────────────────────────────
            corrected, is_valid = validate_and_correct(raw_text)
            if DEBUG:
                print(f"[S5] corrected={corrected!r}  valid={is_valid}")
            if not corrected:
                continue

            # ── Skip OCR for already-tracked plates ──────────────────────────
            # If this plate is already being tracked, just refresh lastSeen
            # without going through the full stabilise pipeline again.
            if is_valid and corrected in tracker.vehicles:
                v = tracker.vehicles[corrected]
                if not v['completed']:
                    v['lastSeen'] = time.time()
                    v['expireFrame'] = tracker.current_frame
                    continue

            # ── Stage 6: Stabilise + Track ──────────────────────────────────
            if is_valid:
                # Fuzzy match + require N consistent reads before confirming
                confirmed_plate = tracker.stabilise(corrected)
                if confirmed_plate is None:
                    # Not yet stable — skip this frame for this plate
                    if DEBUG:
                        print(f"[S6] Candidate buffered: {corrected!r} (awaiting confirmation)")
                    continue

                event = tracker.update(confirmed_plate)
                if event:
                    v_data = event['data']
                    if event['type'] == 'ENTRY':
                        print_console_update(confirmed_plate, v_data)
                        send_vehicle_event(confirmed_plate, "Arrived", ocr_conf)
                    elif event['type'] == 'EXIT':
                        print_console_update(confirmed_plate, v_data, is_exit=True)
                        send_vehicle_event(confirmed_plate, "Exited", ocr_conf)
                    elif event['type'] == 'ALERT':
                        print_console_update(confirmed_plate, v_data, is_alert=True)
                        send_vehicle_event(confirmed_plate, "ALERT", ocr_conf)
                    elif event['type'] == 'STATUS_CHANGE':
                        print_console_update(confirmed_plate, v_data)
                        send_vehicle_event(confirmed_plate, v_data['status'], ocr_conf)

            # ── Draw plate overlay ────────────────────────────────────────────
            px, py, pw, ph = plate_box
            if corrected in tracker.vehicles:
                v_data = tracker.vehicles[corrected]
                age = tracker.current_frame - v_data.get('expireFrame', tracker.current_frame)
                if age < DISPLAY_DURATION_SEC * 30:
                    status = v_data['status']
                    wait_str = tracker.get_wait_time_formatted(corrected)
                    draw_plate_box(frame, off_x, off_y, px, py, pw, ph, corrected, status, wait_str)

        # ── HUD ─────────────────────────────────────────────────────────────
        draw_hud(frame, fps_display, tracker)

        # ── Display ──────────────────────────────────────────────────────────
        cv2.imshow("AI Vehicle Entry Monitor  [Q = quit]", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            print("[INFO] Quit requested.")
            break

    cap.release()
    cv2.destroyAllWindows()


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────

def _parse_args():
    parser = argparse.ArgumentParser(
        description="AI Vehicle Entry & Exit Monitor with Number Plate Recognition"
    )
    parser.add_argument(
        "--source", default=0,
        help="Camera index (0, 1, …) or path to a video file (default: 0)"
    )
    parser.add_argument(
        "--debug", action="store_true",
        help="Print per-stage detection info to console"
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    if args.debug:
        DEBUG = True
        print("[INFO] Debug mode ON")
    source = int(args.source) if str(args.source).isdigit() else args.source
    run(source)
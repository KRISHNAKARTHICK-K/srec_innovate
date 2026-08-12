"""
plate_localizer.py  (v2 – YOLO-first, contour fallback)
---------------------------------------------------------
Stage 2 – Detect the number plate region inside a vehicle/frame crop.

Strategy  (priority order)
──────────────────────────
  1. YOLO-based detector (plate_detector.pt if it exists)
       → Highest accuracy; use after running train_plate_detector.py
  2. Contour analysis  (morphology + shape heuristics)
       → Works without a trained model; decent accuracy
  3. Lower-third heuristic fallback
       → Always produces a region (last resort)

After training, plate_detector.pt is loaded automatically and replaces
the contour stage entirely.
"""

import os
import cv2
import numpy as np
from typing import Optional

# ─────────────────────────────────────────────────────────────────────────────
# YOLO-based detector (loads if trained model exists)
# ─────────────────────────────────────────────────────────────────────────────

TRAINED_MODEL_PATH = "plate_detector.pt"
_yolo_model        = None
_yolo_model_loaded = False


def _load_yolo_model():
    """Lazy-load the trained plate detector if available."""
    global _yolo_model, _yolo_model_loaded
    if _yolo_model_loaded:
        return _yolo_model
    _yolo_model_loaded = True
    if os.path.exists(TRAINED_MODEL_PATH):
        try:
            from ultralytics import YOLO
            _yolo_model = YOLO(TRAINED_MODEL_PATH)
            print(f"[Localizer] Loaded trained plate model: {TRAINED_MODEL_PATH}")
        except Exception as e:
            print(f"[Localizer] Could not load {TRAINED_MODEL_PATH}: {e}")
            _yolo_model = None
    else:
        print(f"[Localizer] No trained model at {TRAINED_MODEL_PATH} — using contour method.")
        print("[Localizer] Run  python train_plate_detector.py  to train a dedicated model.")
    return _yolo_model


def _yolo_detect(vehicle_crop: np.ndarray,
                 conf_thresh: float = 0.25) -> Optional[tuple[int,int,int,int]]:
    """
    Run the YOLO plate detector on *vehicle_crop*.
    Returns (x, y, w, h) or None.
    """
    model = _load_yolo_model()
    if model is None:
        return None
    results = model(vehicle_crop, conf=conf_thresh, verbose=False)
    boxes   = results[0].boxes
    if len(boxes) == 0:
        return None
    # Pick the box with the highest confidence
    best = sorted(boxes, key=lambda b: float(b.conf[0]), reverse=True)[0]
    x1, y1, x2, y2 = map(int, best.xyxy[0])
    h_c, w_c = vehicle_crop.shape[:2]
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(w_c, x2), min(h_c, y2)
    return (x1, y1, x2 - x1, y2 - y1)


# ─────────────────────────────────────────────────────────────────────────────
# Contour-based detector
# ─────────────────────────────────────────────────────────────────────────────

MIN_ASPECT   = 1.2           # widened: some real plates are squarish
MAX_ASPECT   = 8.5           # widened: some wide plates
MIN_AREA_RATIO = 0.0005      # lowered: catch small plates in full frame
MAX_AREA_RATIO = 0.90
MIN_SOLIDITY = 0.55          # lowered: plates with bolts/dirt have poor solidity
CANNY_LOW    = 30            # lowered: pick up faint edges too
CANNY_HIGH   = 120
MIN_SIDE     = 8             # lowered: support distant plates


def _solidity(contour) -> float:
    hull_area = cv2.contourArea(cv2.convexHull(contour))
    return cv2.contourArea(contour) / hull_area if hull_area > 0 else 0.0


def _is_plate_like(x, y, w, h, contour, frame_area) -> bool:
    if w < MIN_SIDE or h < MIN_SIDE:
        return False
    aspect = w / h
    if not (MIN_ASPECT <= aspect <= MAX_ASPECT):
        return False
    area_ratio = (w * h) / frame_area
    if not (MIN_AREA_RATIO <= area_ratio <= MAX_AREA_RATIO):
        return False
    if _solidity(contour) < MIN_SOLIDITY:
        return False
    return True


def _contour_detect(vehicle_crop: np.ndarray) -> Optional[tuple[int,int,int,int]]:
    h, w = vehicle_crop.shape[:2]
    frame_area = h * w
    gray  = cv2.cvtColor(vehicle_crop, cv2.COLOR_BGR2GRAY)
    blur  = cv2.bilateralFilter(gray, 9, 75, 75)
    edges = cv2.Canny(blur, CANNY_LOW, CANNY_HIGH)
    kern  = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 3))
    closed = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kern)
    contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_SIMPLE)
    best_box, best_score = None, -1
    for cnt in contours:
        peri  = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)
        bx, by, bw, bh = cv2.boundingRect(approx)
        if not _is_plate_like(bx, by, bw, bh, cnt, frame_area):
            continue
        area_score   = (bw * bh) / frame_area
        centre_y     = (by + bh / 2) / h
        pos_score    = 1.0 - abs(centre_y - 0.7)
        score        = area_score + 0.3 * pos_score
        if score > best_score:
            best_score = score
            best_box   = (bx, by, bw, bh)
    return best_box


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

def localise_plate(vehicle_crop: np.ndarray) -> Optional[tuple[int,int,int,int]]:
    """
    Detect the number plate inside *vehicle_crop*.

    Priority: YOLO model  →  contour detection  →  lower-third fallback.
    Returns (x, y, w, h) in vehicle_crop coordinates, or None.
    """
    # --- Pass 1: YOLO (only if model exists) --------------------------------
    box = _yolo_detect(vehicle_crop)
    if box is not None:
        return box

    # --- Pass 2: Contour ----------------------------------------------------
    box = _contour_detect(vehicle_crop)
    if box is not None:
        return box

    # --- Pass 3: Lower-third heuristic (always returns a region) ------------
    h, w = vehicle_crop.shape[:2]
    y_start = int(h * 0.50)
    y_end   = int(h * 0.90)
    x_start = int(w * 0.10)
    x_end   = int(w * 0.90)
    return (x_start, y_start, x_end - x_start, y_end - y_start)


def crop_plate(vehicle_crop: np.ndarray,
               box: tuple[int,int,int,int],
               padding: int = 6) -> np.ndarray:
    """Crop plate region with a small padding."""
    x, y, w, h = box
    H, W = vehicle_crop.shape[:2]
    x1 = max(0, x - padding)
    y1 = max(0, y - padding)
    x2 = min(W, x + w + padding)
    y2 = min(H, y + h + padding)
    return vehicle_crop[y1:y2, x1:x2]


# ─────────────────────────────────────────────────────────────────────────────
# Standalone test
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else None
    if path:
        img = cv2.imread(path)
        box = localise_plate(img)
        if box:
            x, y, w, h = box
            cv2.rectangle(img, (x, y), (x+w, y+h), (0, 255, 0), 2)
            cv2.imshow("Plate", img)
            cv2.waitKey(0)
    else:
        print("Usage: python plate_localizer.py <image>")

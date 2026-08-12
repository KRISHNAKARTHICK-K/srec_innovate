# AI-Based Vehicle Entry & Exit Monitoring — Number Plate Recognition

Real-time vehicle entry monitoring system using YOLOv8 + EasyOCR for accurate Indian number plate recognition from a webcam.

---

## Architecture

```
Camera Frame
    │
    ▼
[Stage 1] YOLOv8 Vehicle Detection
    │  Filters COCO classes: car, motorcycle, bus, truck
    │  Crops each vehicle region
    ▼
[Stage 2] Plate Localisation  (plate_localizer.py)
    │  Morphology + contour scoring
    │  Fallback: lower-third heuristic
    ▼
[Stage 3] Image Preprocessing  (plate_preprocessor.py)
    │  Upscale → Grayscale → Bilateral filter
    │  CLAHE → Adaptive threshold → Sharpen → Deskew
    ▼
[Stage 4] OCR  (ocr_engine.py)
    │  EasyOCR (alphanumeric allowlist, confidence gate)
    │  Multi-line merging
    ▼
[Stage 5] Validation  (plate_validator.py)
    │  Position-aware OCR error correction (O↔0, I/L↔1, Z↔2 …)
    │  Indian plate regex (standard + BH series)
    ▼
[Stage 6] Tracking & Logging
    │  PlateTracker deduplication with TTL
    │  CSV entry log
    ▼
OpenCV Display (bounding boxes, timestamps, HUD)
```

## File Structure

| File | Role |
|---|---|
| `vehicle_entry_system.py` | Main entry point / orchestrator |
| `plate_localizer.py` | Stage 2 — plate region detection |
| `plate_preprocessor.py` | Stage 3 — image pre-processing |
| `ocr_engine.py` | Stage 4 — EasyOCR wrapper |
| `plate_validator.py` | Stage 5 — correction + regex validation |
| `requirements.txt` | Python dependencies |
| `entry_log.csv` | Auto-generated entry log |

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

> YOLOv8 (`yolov8n.pt`) will download automatically on first run.  
> EasyOCR models also download automatically.

### 2. Run the system

```bash
# Default webcam (index 0)
python vehicle_entry_system.py

# Specific webcam
python vehicle_entry_system.py --source 1

# Video file
python vehicle_entry_system.py --source path/to/video.mp4
```

Press **Q** to quit.

---

## Indian Plate Formats Supported

| Format | Example | Pattern |
|---|---|---|
| Standard state plate | `MH12AB1234` | `XX00XX0000` |
| 1-3 letter series | `KA01C9999` | `XX00X0000` |
| BH (Bharat) series | `22BH1234AB` | `00BH0000XX` |

---

## Key Design Decisions

### Why crop before OCR?
Running OCR on the full frame reads road signs, storefronts, clothing labels, etc. Cropping to the plate region reduces the OCR surface by ~99%, eliminating most false positives.

### Why position-aware OCR correction?
Generic `O→0` replacement breaks state codes (e.g. `KA` becomes `KA`, but `MH` with an `O` would wrongly become `M0`). Correcting only digit-position characters and only letter-position characters is much more accurate.

### Why TTL-based tracking?
A simple `set()` never forgets. A vehicle that exits and re-enters later (delivery vehicle, parking-lot loop) would not be logged again. The TTL window (default 60 frames ≈ 2 s at 30 fps) strikes a balance.

---

## Tuning Parameters

Edit constants at the top of each file:

| Parameter | File | Default | Effect |
|---|---|---|---|
| `YOLO_CONF_THRESHOLD` | `vehicle_entry_system.py` | 0.40 | Raise to reduce false vehicle detections |
| `OCR_CONF_THRESHOLD` | `vehicle_entry_system.py` | 0.25 | Raise to reduce noisy OCR reads |
| `TRACKING_TTL_FRAMES` | `vehicle_entry_system.py` | 60 | Increase for slower cameras |
| `MIN_ASPECT` / `MAX_ASPECT` | `plate_localizer.py` | 1.5–6.0 | Adjust for non-standard plate shapes |
| `TARGET_HEIGHT` | `plate_preprocessor.py` | 64 | Increase for high-res cameras |
| `gpu=False` | `ocr_engine.py` | False | Set `True` if CUDA GPU is available |

---

## Optimisation Suggestions

1. **GPU acceleration**: Set `gpu=True` in `ocr_engine.py` and install `torch` with CUDA support — EasyOCR inference drops from ~300 ms to ~30 ms per plate.
2. **YOLO model size**: `yolov8s.pt` or `yolov8m.pt` gives better vehicle detection at the cost of speed. `yolov8n.pt` is fastest.
3. **Dedicated plate detection model**: Train a YOLOv8 model on a number plate dataset (e.g. [CCPD](https://github.com/detectRecog/CCPD)) for Stage 2 to replace the contour heuristic.
4. **Frame skip**: Process every other frame (`if frame_count % 2 == 0`) to halve CPU load.
5. **Threading**: Run OCR in a background thread so the main loop never blocks.

---

## Output

- **Live display**: OpenCV window with colored overlays.
- **CSV log** (`entry_log.csv`): Plate number, time, date for every new entry.

```
plate,timestamp,date
MH12AB1234,09:15:32,2026-03-10
KA01C9999,09:17:04,2026-03-10
```

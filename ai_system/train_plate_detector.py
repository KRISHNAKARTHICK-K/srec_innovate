"""
train_plate_detector.py
-----------------------
Fine-tune a YOLOv8 model specifically to detect Indian number plates.

This script:
  1. Downloads a public Indian license plate dataset from Roboflow
  2. Fine-tunes YOLOv8n (nano) on it for 50 epochs
  3. Saves the best weights as  plate_detector.pt
  4. Evaluates the result

After training, update plate_localizer.py to load plate_detector.pt
instead of the contour-based detector.

Requirements
────────────
    pip install ultralytics roboflow

Dataset used
────────────
  Roboflow Universe – "License Plate Recognition" (public, free)
  https://universe.roboflow.com/roboflow-universe-projects/license-plate-recognition-rxg4e

Run
───
    python train_plate_detector.py

  The trained model will be saved to:
    runs/detect/plate_detector/weights/best.pt

  Copy to the project root:
    copy runs\\detect\\plate_detector\\weights\\best.pt plate_detector.pt
"""

import os
import shutil
from pathlib import Path

from ultralytics import YOLO


# ─────────────────────────────────────────────────────────────────────────────
# Config
# ─────────────────────────────────────────────────────────────────────────────
ROBOFLOW_API_KEY  = "Onsc60vqkJpXX2EjURkh"
PROJECT_NAME      = "license-plate-recognition-rxg4e"
WORKSPACE_NAME    = "roboflow-universe-projects"
DATASET_VERSION   = 4                           # latest stable version

BASE_MODEL        = "yolov8n.pt"               # start from pretrained COCO nano
EPOCHS            = 50
IMAGE_SIZE        = 640
BATCH_SIZE        = 16                          # lower if VRAM < 4 GB
OUTPUT_NAME       = "plate_detector"
DEVICE            = "auto"                      # auto-detect GPU/CPU


# ─────────────────────────────────────────────────────────────────────────────
# Step 1 – Download dataset via Roboflow
# ─────────────────────────────────────────────────────────────────────────────

def download_dataset(api_key: str) -> str:
    """
    Download the dataset and return the path to the generated data.yaml.
    Falls back to a pre-downloaded local dataset if API key is missing.
    """
    if api_key == "YOUR_ROBOFLOW_API_KEY":
        print("\n" + "="*60)
        print("  No Roboflow API key set.")
        print("  1. Register free at https://roboflow.com")
        print("  2. Copy your API key")
        print(f"  3. Set ROBOFLOW_API_KEY in this script")
        print("="*60 + "\n")

        # Try local dataset as fallback
        local_yaml = _find_local_yaml()
        if local_yaml:
            print(f"[INFO] Using local dataset: {local_yaml}")
            return local_yaml
        raise ValueError(
            "No API key and no local dataset found. "
            "Set ROBOFLOW_API_KEY or provide dataset/data.yaml"
        )

    try:
        from roboflow import Roboflow
    except ImportError:
        raise ImportError("Install roboflow:  pip install roboflow")

    rf = Roboflow(api_key=api_key)
    project = rf.workspace(WORKSPACE_NAME).project(PROJECT_NAME)
    dataset  = project.version(DATASET_VERSION).download("yolov8")

    yaml_path = Path(dataset.location) / "data.yaml"
    print(f"[INFO] Dataset downloaded to: {dataset.location}")
    return str(yaml_path)


def _find_local_yaml() -> str | None:
    """Look for a data.yaml in common locations."""
    candidates = [
        str(Path(__file__).parent / "dataset" / "data.yaml"),
        "dataset/data.yaml",
        "data/data.yaml",
        "license-plate-recognition/data.yaml",
    ]
    for p in candidates:
        if os.path.exists(p):
            return str(Path(p).resolve())
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Step 2 – Fine-tune YOLOv8
# ─────────────────────────────────────────────────────────────────────────────

def train(yaml_path: str) -> Path:
    """Fine-tune YOLOv8 and return path to best weights."""
    print(f"\n[TRAIN] Starting fine-tune on: {yaml_path}")
    print(f"        Model : {BASE_MODEL}")
    print(f"        Epochs: {EPOCHS}  |  ImgSize: {IMAGE_SIZE}  |  Device: {DEVICE}\n")

    model = YOLO(BASE_MODEL)

    model.train(
        data=yaml_path,
        epochs=EPOCHS,
        imgsz=IMAGE_SIZE,
        batch=BATCH_SIZE,
        device=DEVICE,
        name=OUTPUT_NAME,
        patience=15,                # early stopping
        optimizer="AdamW",
        lr0=0.001,
        augment=True,               # mosaic + flip + hue shifts
        hsv_h=0.015,
        hsv_s=0.5,
        hsv_v=0.3,
        degrees=5.0,                # mild rotation augmentation
        translate=0.1,
        scale=0.3,
        mosaic=1.0,
        verbose=True,
    )

    best_weights = Path(f"runs/detect/{OUTPUT_NAME}/weights/best.pt")
    if not best_weights.exists():
        raise FileNotFoundError(f"Training output not found: {best_weights}")

    # Copy to project root for easy access
    dest = Path("plate_detector.pt")
    shutil.copy(best_weights, dest)
    print(f"\n[DONE] Best weights copied to: {dest.resolve()}")
    return dest


# ─────────────────────────────────────────────────────────────────────────────
# Step 3 – Quick evaluation
# ─────────────────────────────────────────────────────────────────────────────

def evaluate(weights_path: Path, yaml_path: str):
    """Print mAP metrics on the validation split."""
    print("\n[EVAL] Running validation …")
    model = YOLO(str(weights_path))
    metrics = model.val(data=yaml_path, imgsz=IMAGE_SIZE, device=DEVICE)
    print(f"\n[EVAL] mAP50     : {metrics.box.map50:.4f}")
    print(f"[EVAL] mAP50-95  : {metrics.box.map:.4f}")
    print(f"[EVAL] Precision : {metrics.box.mp:.4f}")
    print(f"[EVAL] Recall    : {metrics.box.mr:.4f}")


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    yaml_path   = download_dataset(ROBOFLOW_API_KEY)
    weights     = train(yaml_path)
    evaluate(weights, yaml_path)

    print("\n" + "="*60)
    print("  NEXT STEP")
    print("  The trained detector is saved as:  plate_detector.pt")
    print("  plate_localizer.py will automatically load it if present.")
    print("="*60)

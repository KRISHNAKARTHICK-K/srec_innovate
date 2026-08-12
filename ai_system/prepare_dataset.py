"""
prepare_dataset.py
------------------
Prepare a local license plate dataset for YOLOv8 training.

This script does TWO things:
  1. If you have RAW IMAGES with plates (no labels), it uses the existing
     contour-based plate localizer to auto-generate YOLO labels.
  2. Splits images into train/valid sets (80/20).

Usage
─────
  Option A: Place raw plate images in  dataset/raw/
            python prepare_dataset.py

  Option B: Download a labeled dataset from Roboflow
            (use train_plate_detector.py directly instead)

After running, the dataset/ folder will be ready:
    dataset/
     ├─ train/images/  train/labels/
     ├─ valid/images/  valid/labels/
     └─ data.yaml
"""

import os
import sys
import glob
import random
import shutil
from pathlib import Path

import cv2
import numpy as np

# Add parent dir so we can import existing modules
sys.path.insert(0, os.path.dirname(__file__))
from plate_localizer import _contour_detect


DATASET_DIR   = Path(__file__).parent / "dataset"
RAW_DIR       = DATASET_DIR / "raw"
TRAIN_SPLIT   = 0.80


def auto_label_image(img_path: str) -> list[tuple[float, float, float, float]]:
    """
    Use contour detection to find plate regions.
    Returns list of (x_center, y_center, width, height) in YOLO format (0-1).
    """
    img = cv2.imread(img_path)
    if img is None:
        return []
    h, w = img.shape[:2]
    box = _contour_detect(img)
    if box is None:
        return []
    bx, by, bw, bh = box
    x_center = (bx + bw / 2) / w
    y_center = (by + bh / 2) / h
    norm_w = bw / w
    norm_h = bh / h
    return [(x_center, y_center, norm_w, norm_h)]


def prepare():
    """Main preparation pipeline."""
    train_img = DATASET_DIR / "train" / "images"
    train_lbl = DATASET_DIR / "train" / "labels"
    valid_img = DATASET_DIR / "valid" / "images"
    valid_lbl = DATASET_DIR / "valid" / "labels"

    for d in [train_img, train_lbl, valid_img, valid_lbl]:
        d.mkdir(parents=True, exist_ok=True)

    # Check for raw images
    raw_images: list[str] = []
    if RAW_DIR.exists():
        for ext in ("*.jpg", "*.jpeg", "*.png", "*.bmp"):
            raw_images.extend(glob.glob(str(RAW_DIR / ext)))

    if not raw_images:
        # Check if train/images already has data
        existing = list(train_img.glob("*"))
        if existing:
            print(f"[INFO] Dataset already has {len(existing)} training images.")
            return
        print("=" * 60)
        print("  No images found!")
        print()
        print("  To prepare a dataset:")
        print("  1. Create folder: dataset/raw/")
        print("  2. Place license plate images in it")
        print("  3. Run this script again")
        print()
        print("  OR use train_plate_detector.py to download")
        print("  a pre-labeled dataset from Roboflow.")
        print("=" * 60)
        return

    print(f"[INFO] Found {len(raw_images)} raw images to process.")

    # Shuffle and split
    random.shuffle(raw_images)
    split: int = int(len(raw_images) * TRAIN_SPLIT)
    train_set: list[str] = raw_images[:split]
    valid_set: list[str] = raw_images[split:]

    labeled: int = 0
    skipped: int = 0

    for subset, img_dir, lbl_dir in [
        (train_set, train_img, train_lbl),
        (valid_set, valid_img, valid_lbl),
    ]:
        for img_path in subset:
            fname = Path(img_path).stem
            ext = Path(img_path).suffix

            # Auto-label
            boxes = auto_label_image(str(img_path))
            if not boxes:
                skipped += 1
                continue

            # Copy image
            shutil.copy2(img_path, img_dir / f"{fname}{ext}")

            # Write YOLO label
            with open(lbl_dir / f"{fname}.txt", "w") as f:
                for (xc, yc, w, h) in boxes:
                    f.write(f"0 {xc:.6f} {yc:.6f} {w:.6f} {h:.6f}\n")
            labeled += 1

    print(f"\n[DONE] Labeled: {labeled}  |  Skipped (no plate found): {skipped}")
    print(f"       Train: {len(train_set)}  |  Valid: {len(valid_set)}")
    print(f"\n[NEXT] Run:  python train_plate_detector.py")


if __name__ == "__main__":
    prepare()

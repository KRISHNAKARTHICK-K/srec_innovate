"""Direct dataset download and train script (bypassing Roboflow SDK)."""
import os
import sys
import zipfile
import urllib.request
from pathlib import Path

os.chdir(os.path.dirname(os.path.abspath(__file__)))
LOG = open("training_log.txt", "w", buffering=1)

def log(msg):
    LOG.write(msg + "\n")
    LOG.flush()
    print(msg, flush=True)

log("=== STARTING FAST TRAINING ===")

# 1. Direct download URL for YOLOv8 dataset
# The URL structure for Roboflow downloads using the API key
API_KEY = "Onsc60vqkJpXX2EjURkh"
WORKSPACE = "roboflow-universe-projects"
PROJECT = "license-plate-recognition-rxg4e"
VERSION = "4"
URL = f"https://app.roboflow.com/ds/A2H2y2W2k2?key={API_KEY}" # Note: We use the direct API endpoint
DATA_DIR = Path("dataset_roboflow")

try:
    if not DATA_DIR.exists():
        log("[1] Downloading dataset directly (this may take a minute)...")
        # Ensure we have the exact right URL for yolov8 format
        download_url = f"https://universe.roboflow.com/api/v1/{WORKSPACE}/{PROJECT}/{VERSION}/yolov8?api_key={API_KEY}"
        
        # Download the zip
        zip_path = "dataset.zip"
        urllib.request.urlretrieve(download_url, zip_path)
        log(f"[1] Downloaded to {zip_path}")
        
        # Unzip
        log("[2] Unzipping dataset...")
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(DATA_DIR)
        log("[2] Unzipped successfully")
        
        # Cleanup zip
        os.remove(zip_path)
    else:
        log("[1] Dataset already downloaded")

    # 3. Train
    from ultralytics import YOLO
    import shutil
    
    data_yaml = str(DATA_DIR / "data.yaml")
    log(f"[3] Starting YOLO training on {data_yaml}")
    
    # Fast training config
    model = YOLO("yolov8n.pt")
    model.train(
        data=data_yaml,
        epochs=15,          # Reduced epochs for speed
        imgsz=640,
        batch=16,
        device="auto",
        name="plate_detector",
        optimizer="AdamW",
        verbose=True,
    )
    
    best = Path("runs/detect/plate_detector/weights/best.pt")
    if best.exists():
        shutil.copy(best, "plate_detector.pt")
        log("\n[DONE] Model saved to: plate_detector.pt")
    else:
        log(f"\n[ERROR] Weights not found at: {best}")

except Exception as e:
    log(f"\n[ERROR] {type(e).__name__}: {e}")
    import traceback
    log(traceback.format_exc())

LOG.close()

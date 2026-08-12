"""
generate_synthetic_plates.py
----------------------------
Fast, no-internet dataset generator for YOLO license plate detection.
Generates 500 synthetic Indian license plates on various backgrounds, 
adds YOLO format labels, and trains the model for 15 epochs!
"""

import os
import random
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from ultralytics import YOLO

DATA_DIR = "dataset_synthetic"
TRAIN_IMG_DIR = os.path.join(DATA_DIR, "train", "images")
TRAIN_LBL_DIR = os.path.join(DATA_DIR, "train", "labels")
VALID_IMG_DIR = os.path.join(DATA_DIR, "valid", "images")
VALID_LBL_DIR = os.path.join(DATA_DIR, "valid", "labels")
YAML_PATH = os.path.join(DATA_DIR, "data.yaml")

# Indian states
STATES = ['MH', 'DL', 'KA', 'RJ', 'UP', 'TN', 'GJ']

def setup_dirs():
    for d in [TRAIN_IMG_DIR, TRAIN_LBL_DIR, VALID_IMG_DIR, VALID_LBL_DIR]:
        os.makedirs(d, exist_ok=True)
        
    yaml_content = f"""path: .
train: train/images
val: valid/images
nc: 1
names: ['plate']
"""
    with open(YAML_PATH, "w") as f:
        f.write(yaml_content)


def generate_plate_text():
    state = random.choice(STATES)
    rto = f"{random.randint(1, 99):02d}"
    series = "".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=random.randint(1, 2)))
    num = f"{random.randint(1, 9999):04d}"
    return f"{state}{rto}{series}{num}"


def draw_plate(text):
    # Base white plate
    w, h = 400, 100
    if random.random() > 0.5:
        # Some plates are two lines
        h = 200
    
    img = Image.new('RGB', (w, h), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    
    # Simple border
    draw.rectangle([5, 5, w-5, h-5], outline="black", width=3)
    
    # We will just use default font, scaled up, since we might not have a TTF file
    # OpenCV putText is faster and doesn't require font files
    cv_img = np.array(img)
    
    # Add text using OpenCV
    font = cv2.FONT_HERSHEY_SIMPLEX
    if h == 100:
        cv2.putText(cv_img, text, (20, 70), font, 1.5, (0, 0, 0), 3, cv2.LINE_AA)
    else:
        mid = len(text) // 2
        cv2.putText(cv_img, text[:mid], (50, 80), font, 1.5, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(cv_img, text[mid:], (50, 160), font, 1.5, (0, 0, 0), 3, cv2.LINE_AA)
        
    return cv_img


def create_dataset(num_images=500):
    print(f"[1] Generating {num_images} synthetic plates...")
    
    for i in range(num_images):
        # 1. Generate text and base plate
        text = generate_plate_text()
        plate_img = draw_plate(text)
        
        # 2. Add some random noise/color to plate
        noise = np.random.normal(0, 15, plate_img.shape).astype(np.uint8)
        plate_img = cv2.add(plate_img, noise)
        
        # 3. Create a random background (simulating a car)
        bg_w, bg_h = 640, 640
        # Random solid color background
        bg_color = [random.randint(50, 200) for _ in range(3)]
        bg = np.full((bg_h, bg_w, 3), bg_color, dtype=np.uint8)
        
        # Add random shapes to background to confuse model slightly
        for _ in range(5):
            cv2.rectangle(bg, 
                         (random.randint(0, bg_w), random.randint(0, bg_h)),
                         (random.randint(0, bg_w), random.randint(0, bg_h)),
                         [random.randint(0, 255) for _ in range(3)], -1)
                         
        # 4. Resize plate to realistic size and paste on background
        # Random scale
        scale = random.uniform(0.3, 0.8)
        ph, pw = plate_img.shape[:2]
        new_pw, new_ph = int(pw * scale), int(ph * scale)
        plate_img = cv2.resize(plate_img, (new_pw, new_ph))
        
        # Random position
        max_x = bg_w - new_pw
        max_y = bg_h - new_ph
        if max_x <= 0 or max_y <= 0:
            continue
            
        x = random.randint(0, max_x)
        y = random.randint(0, max_y)
        
        # Paste
        bg[y:y+new_ph, x:x+new_pw] = plate_img
        
        # 5. YOLO Label (center_x, center_y, w, h normalized)
        cx = (x + new_pw / 2.0) / bg_w
        cy = (y + new_ph / 2.0) / bg_h
        nw = new_pw / bg_w
        nh = new_ph / bg_h
        
        # 6. Save
        is_val = random.random() < 0.2
        img_dir = VALID_IMG_DIR if is_val else TRAIN_IMG_DIR
        lbl_dir = VALID_LBL_DIR if is_val else TRAIN_LBL_DIR
        
        img_name = f"synth_{i}.jpg"
        lbl_name = f"synth_{i}.txt"
        
        cv2.imwrite(os.path.join(img_dir, img_name), bg)
        with open(os.path.join(lbl_dir, lbl_name), "w") as f:
            f.write(f"0 {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}\n")
            
    print("[1] Synthetic dataset created successfully!")


def train():
    print(f"\n[2] Starting YOLO training on {DATA_DIR}/data.yaml")
    model = YOLO("yolov8n.pt")
    
    # Extremely fast training setup
    model.train(
        data=os.path.abspath(YAML_PATH),
        epochs=15,          
        imgsz=640,
        batch=16,
        device="cpu",     
        name="plate_detector",
        optimizer="AdamW",
        verbose=True
    )
    
    import shutil
    best = "runs/detect/plate_detector/weights/best.pt"
    if os.path.exists(best):
        shutil.copy(best, "plate_detector.pt")
        print("\n[DONE] Model saved to: plate_detector.pt")
    else:
        print(f"\n[ERROR] Weights not found at: {best}")

if __name__ == "__main__":
    setup_dirs()
    create_dataset(500)
    train()

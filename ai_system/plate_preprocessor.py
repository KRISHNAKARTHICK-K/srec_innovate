"""
plate_preprocessor.py  (v3 – improved 4/1 digit distinction)
------------------------------------------------------------
Preprocessing pipeline tuned for Indian number plates.

Changes from v2
────────────────
- Upscale target raised from 120px → 160px height (sharper thin strokes on 4, 7)
- Added morphological thickening step to preserve horizontal strokes
- Stronger sharpening kernel to bring out cross-strokes of digits like 4, H
- Reduced bilateral sigma to preserve edges better
- Added supersampled OCR variant for improved character distinction
"""

import cv2
import numpy as np


# ─────────────────────────────────────────────────────────────────────────────
# Constants (tunable)
# ─────────────────────────────────────────────────────────────────────────────
TARGET_HEIGHT      = 160          # px – higher = better character resolution
BILATERAL_D        = 9
BILATERAL_SIGMA    = 60           # reduced from 90 to preserve more edge detail
CLAHE_CLIP         = 3.0
CLAHE_GRID         = (8, 8)
ADAPTIVE_BLOCK     = 15           # must be odd
ADAPTIVE_C         = 8
PADDING            = 14           # px white border around plate before OCR


# ─────────────────────────────────────────────────────────────────────────────
# Individual steps
# ─────────────────────────────────────────────────────────────────────────────

def upscale(img: np.ndarray, target_h: int = TARGET_HEIGHT) -> np.ndarray:
    h, w = img.shape[:2]
    if h < target_h:
        scale = target_h / h
        img = cv2.resize(img, (int(w * scale), int(h * scale)),
                         interpolation=cv2.INTER_LANCZOS4)
    return img


def to_gray(img: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img


def gamma_correct(gray: np.ndarray, gamma: float = 1.5) -> np.ndarray:
    """Brighten dark plates without blowing out bright ones."""
    inv = 1.0 / gamma
    table = np.array([(i / 255.0) ** inv * 255 for i in range(256)],
                     dtype=np.uint8)
    return cv2.LUT(gray, table)


def denoise(gray: np.ndarray) -> np.ndarray:
    return cv2.bilateralFilter(gray, BILATERAL_D, BILATERAL_SIGMA, BILATERAL_SIGMA)


def remove_speckle(gray: np.ndarray) -> np.ndarray:
    """Morphological opening removes tiny noise blobs."""
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    return cv2.morphologyEx(gray, cv2.MORPH_OPEN, kernel)


def enhance_contrast(gray: np.ndarray) -> np.ndarray:
    clahe = cv2.createCLAHE(clipLimit=CLAHE_CLIP, tileGridSize=CLAHE_GRID)
    return clahe.apply(gray)


def thicken_strokes(gray: np.ndarray) -> np.ndarray:
    """
    Mild dilation to thicken thin character strokes.
    This is the key fix for 4→1 confusion: the horizontal bar of '4'
    is often too thin and gets lost in binarization, making it look like '1'.
    A small dilation preserves thin horizontal/diagonal strokes.
    """
    # Use a small horizontal kernel — preserves the cross-stroke of 4
    kernel_h = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 1))
    dilated = cv2.dilate(gray, kernel_h, iterations=1)
    # Blend with original to avoid over-thickening vertical strokes
    blended = cv2.addWeighted(gray, 0.5, dilated, 0.5, 0)
    return blended


def binarise(gray: np.ndarray) -> np.ndarray:
    """Adaptive Gaussian threshold – robust under uneven light."""
    return cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        ADAPTIVE_BLOCK,
        ADAPTIVE_C,
    )


def sharpen(img: np.ndarray) -> np.ndarray:
    """Strong unsharp-mask to make character edges crisp."""
    kernel = np.array([
        [-1, -1, -1],
        [-1,  9, -1],   # stronger centre weight to bring out thin strokes
        [-1, -1, -1],
    ], dtype=np.float32)
    return cv2.filter2D(img, -1, kernel)


def deskew(img: np.ndarray) -> np.ndarray:
    """Correct mild rotational skew (< 20°) via Hough lines."""
    edges = cv2.Canny(img, 50, 150, apertureSize=3)
    lines = cv2.HoughLines(edges, 1, np.pi / 180, threshold=60)
    if lines is None:
        return img
    angles = []
    for line in lines[:30]:
        rho, theta = line[0]
        angle = np.degrees(theta) - 90
        if abs(angle) < 20:
            angles.append(angle)
    if not angles:
        return img
    median_angle = float(np.median(angles))
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w // 2, h // 2), median_angle, 1.0)
    return cv2.warpAffine(img, M, (w, h),
                          flags=cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REPLICATE)


def add_padding(img: np.ndarray, pad: int = PADDING) -> np.ndarray:
    return cv2.copyMakeBorder(img, pad, pad, pad, pad,
                              cv2.BORDER_CONSTANT, value=255)


# ─────────────────────────────────────────────────────────────────────────────
# Full pipeline
# ─────────────────────────────────────────────────────────────────────────────

def preprocess_plate(crop: np.ndarray) -> np.ndarray:
    """
    Full preprocessing pipeline on a raw plate crop.
    Returns a clean, contrast-enhanced grayscale image.
    """
    img = upscale(crop)
    img = to_gray(img)
    img = gamma_correct(img, gamma=1.2)
    img = denoise(img)
    img = enhance_contrast(img)
    img = sharpen(img)              # sharpen BEFORE deskew to boost thin strokes
    img = thicken_strokes(img)      # thicken to preserve 4's horizontal bar
    img = deskew(img)
    img = add_padding(img)
    return img


# ─────────────────────────────────────────────────────────────────────────────
# Debug
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else None
    if path:
        raw = cv2.imread(path)
        processed = preprocess_plate(raw)
        cv2.imshow("Original",    raw)
        cv2.imshow("Preprocessed", processed)
        cv2.waitKey(0)
    else:
        print("Usage: python plate_preprocessor.py <image>")

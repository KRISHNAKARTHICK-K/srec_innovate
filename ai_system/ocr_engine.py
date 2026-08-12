"""
ocr_engine.py  (v5 – EasyOCR + Tesseract Ensemble, improved 4/1 distinction)
-----------------------------------------------------------------------------
Due to C++ inference bugs in PaddleOCR on Windows CPU, we reverted
to EasyOCR but added Tesseract as a secondary engine.

When two completely different OCR architectures (CRNN vs. LSTM) look 
at the same image, they rarely make the exact same mistake. 

1. We run EasyOCR (multi-pass variants with enhanced contrast variant).
2. We run Tesseract.
3. If their results disagree but Tesseract produces a length-10 
   alphanumeric string that fits the Indian pattern perfectly, 
   we let Tesseract override EasyOCR's hallucination.

v5 changes:
- Added a dilated+sharpened variant targeting thin strokes (4, 7, H)
- Lowered Tesseract trigger threshold from 0.40 → 0.35
- Always run Tesseract on short plates (≤8 chars) for cross-validation
"""

import threading
import numpy as np
import cv2
import easyocr
import re

# ─────────────────────────────────────────────────────────────────────────────
# Regex Pattern
# ─────────────────────────────────────────────────────────────────────────────
INDIAN_PLATE_PATTERN = re.compile(r"^[A-Z]{2}[0-9]{2}[A-Z]{1,3}[0-9]{4}$")

# ─────────────────────────────────────────────────────────────────────────────
# EasyOCR Singleton
# ─────────────────────────────────────────────────────────────────────────────

_reader_lock     = threading.Lock()
_reader_instance = None

def _get_reader() -> easyocr.Reader:
    global _reader_instance
    if _reader_instance is None:
        with _reader_lock:
            if _reader_instance is None:
                import torch
                use_gpu = torch.cuda.is_available()
                print(f"[OCR] Initialising EasyOCR (GPU={use_gpu}) …")
                _reader_instance = easyocr.Reader(
                    ["en"],
                    gpu=use_gpu,
                    download_enabled=True,
                )
                print("[OCR] EasyOCR ready.")
    return _reader_instance


# ─────────────────────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────────────────────

MIN_CONFIDENCE  = 0.15        
MIN_TOKEN_LEN   = 2
ALLOWLIST       = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


# ─────────────────────────────────────────────────────────────────────────────
# Image variants for multi-pass OCR (EasyOCR)
# ─────────────────────────────────────────────────────────────────────────────

def _make_variants(img: np.ndarray) -> list[np.ndarray]:
    variants = [img]

    # Inverted
    inverted = cv2.bitwise_not(img)
    variants.append(inverted)

    # Otsu threshold
    blurred = cv2.GaussianBlur(img, (3, 3), 0)
    _, thresh = cv2.threshold(blurred, 0, 255,
                              cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    variants.append(thresh)

    # Enhanced variant: dilate thin strokes then sharpen.
    # This is specifically designed to prevent 4→1 confusion
    # by making the horizontal bar of '4' more prominent.
    kernel_h = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 1))
    dilated = cv2.dilate(img, kernel_h, iterations=1)
    sharp_kernel = np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]], dtype=np.float32)
    sharpened = cv2.filter2D(dilated, -1, sharp_kernel)
    variants.append(sharpened)

    return variants


# ─────────────────────────────────────────────────────────────────────────────
# Tesseract Pass (Secondary Engine)
# ─────────────────────────────────────────────────────────────────────────────

def _tesseract_pass(img: np.ndarray) -> str:
    """
    Run Tesseract with PSM 8 (single word) and whitelist matching.
    """
    try:
        import pytesseract
        import shutil
        
        if shutil.which("tesseract"):
            pytesseract.pytesseract.tesseract_cmd = "tesseract"
        else:
            pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

        config = (
            "--psm 8 "                   # treat image as single word / single line
            "--oem 1 "                   # LSTM engine
            f"-c tessedit_char_whitelist={ALLOWLIST}"
        )
        text = pytesseract.image_to_string(img, config=config)
        return text.upper().strip().replace(" ", "").replace("\n", "")
    except Exception as e:
        return ""


def _tesseract_pass_psm7(img: np.ndarray) -> str:
    """
    Additional Tesseract pass with PSM 7 (single text line).
    PSM 7 can sometimes better segment multi-character plates.
    """
    try:
        import pytesseract
        import shutil
        
        if shutil.which("tesseract"):
            pytesseract.pytesseract.tesseract_cmd = "tesseract"
        else:
            pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

        config = (
            "--psm 7 "                   # single text line
            "--oem 1 "
            f"-c tessedit_char_whitelist={ALLOWLIST}"
        )
        text = pytesseract.image_to_string(img, config=config)
        return text.upper().strip().replace(" ", "").replace("\n", "")
    except Exception as e:
        return ""


# ─────────────────────────────────────────────────────────────────────────────
# EasyOCR Pass (Primary Engine)
# ─────────────────────────────────────────────────────────────────────────────

def _easyocr_pass(img: np.ndarray) -> tuple[str, float]:
    reader = _get_reader()
    results = reader.readtext(
        img,
        allowlist=ALLOWLIST,
        detail=1,
        paragraph=False,
    )
    if not results:
        return "", 0.0

    sorted_r = sorted(results, key=lambda r: (r[0][0][1] + r[0][2][1]) / 2)

    h_img = img.shape[0]
    tokens, confs = [], []
    for (bbox, text, prob) in sorted_r:
        if prob < MIN_CONFIDENCE:
            continue
            
        # Ignore small bounding boxes (IND logo, screws)
        h_box = max(p[1] for p in bbox) - min(p[1] for p in bbox)
        if h_box < 0.20 * h_img:
            continue
            
        cleaned = text.upper().strip()
        if len(cleaned) < MIN_TOKEN_LEN:
            continue
        tokens.append(cleaned)
        confs.append(prob)

    if not tokens:
        return "", 0.0

    return "".join(tokens), float(np.mean(confs))


# ─────────────────────────────────────────────────────────────────────────────
# Character-level voting (for the EasyOCR multi-pass array)
# ─────────────────────────────────────────────────────────────────────────────

def _vote(candidates: list[tuple[str, float]]) -> tuple[str, float]:
    candidates = [(t, c) for t, c in candidates if t]
    if not candidates:
        return "", 0.0

    lengths = [len(t) for t, _ in candidates]
    most_common_len = max(set(lengths), key=lengths.count) if lengths else 0
    same_len = [(t, c) for t, c in candidates if len(t) == most_common_len]

    if not same_len:
        same_len = candidates

    if len(same_len) == 1:
        return same_len[0]

    n = most_common_len
    result = []
    for i in range(n):
        char_votes: dict[str, float] = {}
        for text, conf in same_len:
            if i < len(text):
                ch = text[i]
                char_votes[ch] = char_votes.get(ch, 0.0) + conf
        if char_votes:
            result.append(max(char_votes, key=lambda k: char_votes[k]))
        else:
            result.append("?")

    voted_text = "".join(result)
    avg_conf = float(np.mean([c for _, c in same_len]))
    return voted_text, avg_conf


# ─────────────────────────────────────────────────────────────────────────────
# Public API: Ensemble Vote
# ─────────────────────────────────────────────────────────────────────────────

def read_plate_text(preprocessed_crop: np.ndarray) -> tuple[str, float]:
    """
    Ensemble OCR: EasyOCR (Multi-Pass Voting) + Tesseract
    Returns (raw_text, confidence)
    """
    # 1. EasyOCR Multi-pass
    variants = _make_variants(preprocessed_crop)
    easy_candidates = []

    for img in variants:
        text, conf = _easyocr_pass(img)
        if text:
            easy_candidates.append((text, conf))

    easy_text, easy_conf = _vote(easy_candidates)
    
    # 2. Tesseract Pass — run more aggressively
    # Run Tesseract if EasyOCR confidence is low OR plate is short (likely misread)
    run_tesseract = (easy_conf < 0.35) or (len(easy_text) <= 8 and easy_conf < 0.60)
    
    if run_tesseract:
        tess_text = _tesseract_pass(preprocessed_crop)
        # Also try PSM 7 if PSM 8 didn't produce valid
        if not INDIAN_PLATE_PATTERN.match(tess_text):
            tess_text_7 = _tesseract_pass_psm7(preprocessed_crop)
            if INDIAN_PLATE_PATTERN.match(tess_text_7):
                tess_text = tess_text_7
    else:
        tess_text = ""
    
    if not easy_text:
        return tess_text, 0.50
    if not tess_text:
        return easy_text, easy_conf

    # 3. Ensemble Decision Logic
    # If they agree, boost confidence
    if easy_text == tess_text:
        return easy_text, min(1.0, easy_conf + 0.20)
        
    # If they disagree, but Tesseract generated a perfectly valid Indian plate
    # and EasyOCR's string is invalid
    if INDIAN_PLATE_PATTERN.match(tess_text) and not INDIAN_PLATE_PATTERN.match(easy_text):
        print(f"[OCR] Ensemble Override: {easy_text} -> {tess_text} (Tesseract perfect regex match)")
        return tess_text, 0.75

    # If both match the pattern, prefer the one with more digits matching
    # (since digit zones are where 4→1 confusion happens)
    if INDIAN_PLATE_PATTERN.match(tess_text) and INDIAN_PLATE_PATTERN.match(easy_text):
        # Prefer Tesseract in digit zones if they disagree on digits
        # because Tesseract LSTM handles digit shape better
        if tess_text != easy_text:
            print(f"[OCR] Both valid: EasyOCR={easy_text}  Tesseract={tess_text}, using Tesseract (LSTM advantage on digits)")
            return tess_text, min(1.0, easy_conf + 0.10)
        
    return easy_text, easy_conf


# ─────────────────────────────────────────────────────────────────────────────
# Standalone test
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    from plate_preprocessor import preprocess_plate
    path = sys.argv[1] if len(sys.argv) > 1 else None
    if path:
        img = cv2.imread(path)
        processed = preprocess_plate(img)
        text, conf = read_plate_text(processed)
        print(f"OCR result : {text!r}")
        print(f"Confidence : {conf:.2f}")
    else:
        print("Usage: python ocr_engine.py <plate_image>")

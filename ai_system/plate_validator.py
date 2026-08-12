"""
plate_validator.py  (v3 – exhaustive substitution + fuzzy matching)
-------------------------------------------------------------------
Improvements over v2
────────────────────
1. Expanded OCR confusion table covering real-world Indian plate OCR errors:
     4 ↔ A/H (confusable digits in certain plate fonts)
     V ↔ Y, U, W  (OCR confuses these in letter zone)
     O ↔ 0, D, Q  (classic zero/letter confusion)
     etc.
2. Exhaustive candidate generation – tries all plausible substitutions
   and returns the first candidate that satisfies the Indian plate regex.
3. Levenshtein-based fuzzy matching as final fallback.
4. Supports standard + BH-series plate formats.
"""

import re
import itertools
from typing import Optional

# ─────────────────────────────────────────────────────────────────────────────
# Indian plate patterns
# ─────────────────────────────────────────────────────────────────────────────

# Standard:  MH12AB1234,  DL1AB2345 (some states use 1-digit RTO)
STANDARD_PATTERN = re.compile(r"^[A-Z]{2}\d{1,2}[A-Z]{1,3}\d{4}$")
BH_PATTERN       = re.compile(r"^\d{2}BH\d{4}[A-Z]{1,2}$")
RELAXED_PATTERN  = re.compile(r"[A-Z]{2}\d{1,2}[A-Z]{1,3}\d{3,4}")

def is_valid_plate(text: str) -> bool:
    return bool(STANDARD_PATTERN.match(text) or BH_PATTERN.match(text))


# ─────────────────────────────────────────────────────────────────────────────
# Confusion tables  (what OCR often reads → what it should be)
# ─────────────────────────────────────────────────────────────────────────────

# When the character should be a LETTER but OCR read a digit / confusable
DIGIT_TO_LETTER: dict[str, list[str]] = {
    "0": ["O", "D", "Q"],
    "1": ["I", "L"],
    "2": ["Z"],
    "4": ["A"],          # OCR confuses 4 with A in some fonts
    "5": ["S"],
    "6": ["G"],
    "8": ["B"],
    "9": ["P"],
}

# When the character should be a DIGIT but OCR read a letter / confusable
LETTER_TO_DIGIT: dict[str, list[str]] = {
    "O": ["0"],
    "D": ["0"],
    "Q": ["0"],
    "I": ["1"],
    "L": ["1"],
    "Z": ["2"],
    "S": ["5"],
    "G": ["6"],
    "B": ["8"],
    "P": ["9"],
}

# Extra OCR confusions in the LETTER zone (letters confused for other letters)
LETTER_CONFUSION: dict[str, list[str]] = {
    "Y": ["V"],          # ← main fix: OCR reads V as Y
    "K": ["V"],          # ← OCR reads V as K in some fonts
    "U": ["V", "W"],
    "W": ["V", "M"],
    "H": ["N", "M"],
    "N": ["H", "M"],
    "M": ["N", "W"],
    "C": ["G"],
    "G": ["C"],
    "F": ["E", "P"],
    "Q": ["O"],
}

# Extra OCR confusions in the DIGIT zone (digits confused for other digits)
DIGIT_CONFUSION: dict[str, list[str]] = {
    "1": ["7", "4"],     # ← main fix: 4 read as 1
    "7": ["1"],
    "4": ["1"],          # OCR reads 4 as 1
    "6": ["0"],
    "0": ["6", "8"],
}


# ─────────────────────────────────────────────────────────────────────────────
# Position-aware base correction  (cheap pass before exhaustive search)
# ─────────────────────────────────────────────────────────────────────────────

def _base_correct(text: str) -> str:
    """
    Quick single-substitution pass:
    - pos 0-1  : must be letters  →  convert confusing digits to letters
    - pos 2-3  : must be digits   →  convert confusing letters to digits
    - pos 4-6  : must be letters  →  convert confusing digits to letters
    - pos 7-10 : must be digits   →  convert confusing letters to digits
    """
    text = text.upper().replace(" ", "").replace("-", "")
    result = []
    for i, ch in enumerate(text):
        if i < 2:                            # state code – letter zone
            alt = DIGIT_TO_LETTER.get(ch, [ch])
            result.append(alt[0] if alt else ch)
        elif i < 4:                          # RTO – digit zone
            alt = LETTER_TO_DIGIT.get(ch, [ch])
            result.append(alt[0] if alt else ch)
        elif i < 7:                          # series – letter zone
            alt = DIGIT_TO_LETTER.get(ch, [ch])
            result.append(alt[0] if alt else ch)
        else:                                # reg number – digit zone
            alt = LETTER_TO_DIGIT.get(ch, [ch])
            result.append(alt[0] if alt else ch)
    return "".join(result)


# ─────────────────────────────────────────────────────────────────────────────
# Exhaustive candidate search
# ─────────────────────────────────────────────────────────────────────────────

def _alternatives(ch: str, zone: str) -> list[str]:
    """
    Return all plausible alternatives for *ch* in the given *zone*
    ('letter' or 'digit').
    """
    alts = {ch}
    if zone == "letter":
        for src, dests in DIGIT_TO_LETTER.items():
            if ch == src:
                alts.update(dests)
        for src, dests in LETTER_CONFUSION.items():
            if ch == src:
                alts.update(dests)
    else:  # digit
        for src, dests in LETTER_TO_DIGIT.items():
            if ch == src:
                alts.update(dests)
        for src, dests in DIGIT_CONFUSION.items():
            if ch == src:
                alts.update(dests)
    return sorted(alts)


def _best_candidate(text: str) -> Optional[str]:
    """
    Try all plausible character substitutions guided by plate position zones.
    Returns the first match against the Indian plate regex, or None.

    Limited to one substitution per character to keep the search tractable.
    """
    if len(text) < 7 or len(text) > 12:
        return None

    def zone(i: int) -> str:
        if i < 2:   return "letter"
        if i < 4:   return "digit"
        if i < 7:   return "letter"
        return "digit"

    # Build list of alternatives per position
    per_pos = [_alternatives(ch, zone(i)) for i, ch in enumerate(text)]

    # To avoid combinatorial explosion, cap at 3 alternatives per position
    # (raised from 2 to ensure 1→4→7 digit confusion is fully explored)
    capped_pos = []
    for p in per_pos:
        capped_pos.append([p[i] for i in range(min(3, len(p)))])
    per_pos = capped_pos

    for candidate_chars in itertools.product(*per_pos):
        candidate = "".join(candidate_chars)
        if is_valid_plate(candidate):
            return candidate

    return None


# ─────────────────────────────────────────────────────────────────────────────
# Levenshtein distance  (pure Python, no deps)
# ─────────────────────────────────────────────────────────────────────────────

def _levenshtein(a, b) -> int:
    m, n = len(a), len(b)
    dp = [i for i in range(n + 1)]
    for i in range(1, m + 1):
        prev = [x for x in dp]
        dp.__setitem__(0, i)
        for j in range(1, n + 1):
            cost = 0 if a.__getitem__(i-1) == b.__getitem__(j-1) else 1
            cost_val = int(cost)
            dp.__setitem__(j, min(dp.__getitem__(j) + 1, dp.__getitem__(j-1) + 1, prev.__getitem__(j-1) + cost_val))
    return dp.__getitem__(n)


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

def correct_ocr_errors(raw_text: str) -> str:
    """Convenience wrapper – returns best corrected string."""
    result, _ = validate_and_correct(raw_text)
    return result or raw_text.upper().replace(" ", "")


def validate_and_correct(raw_text: str) -> tuple[Optional[str], bool]:
    """
    Full validation pipeline.

    Returns (corrected_text, is_valid):
        corrected_text : cleaned/corrected string (None if too short)
        is_valid       : True if it passes strict Indian plate regex
    """
    text = raw_text.upper().replace(" ", "").replace("-", "")

    # Pass 1 – already valid?
    if is_valid_plate(text):
        return text, True

    # Pass 2 – base correction (single substitution per position)
    corrected = _base_correct(text)
    if is_valid_plate(corrected):
        return corrected, True

    # Pass 3 – try extracting a plate substring
    match = RELAXED_PATTERN.search(corrected)
    if match:
        sub = match.group(0)
        if is_valid_plate(sub):
            return sub, True

    # Pass 4 – exhaustive candidate search (all plausible substitutions)
    candidate = _best_candidate(text)
    if candidate:
        return candidate, True

    candidate = _best_candidate(corrected)
    if candidate:
        return candidate, True

    # Pass 5 – return corrected even if invalid (display only, not logged)
    result = corrected if len(corrected) >= 6 else None
    return result, False


# ─────────────────────────────────────────────────────────────────────────────
# Self-test
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    samples = [
        ("RJ11CYO0021", "RJ14CV0002"),   # real OCR read vs actual plate
        ("RJ11CKO0021", "RJ14CV0002"),
        ("RJ11CVO0024", "RJ14CV0002"),
        ("MH12AB1234",  "MH12AB1234"),   # already correct
        ("MHI2AB1234",  "MH12AB1234"),   # I→1
        ("MH12AB123O",  "MH12AB1230"),   # O→0
        ("KA01C9999",   "KA01C9999"),
        ("22BH1234AB",  "22BH1234AB"),   # BH series
    ]
    print(f"{'Input':<20} {'Expected':<15} {'Got':<15} {'Valid':<6} {'Match'}")
    print("-" * 70)
    for raw, expected in samples:
        got, valid = validate_and_correct(raw)
        match = "✓" if got == expected else "✗"
        print(f"  {raw:<18} {expected:<15} {str(got):<15} {str(valid):<6} {match}")

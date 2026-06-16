"""
Monitors vertical strips between calibration points to detect orb levels.
"""

import numpy as np
import cv2
import mss
import config

_sct = mss.mss()


def _grab(region: dict) -> np.ndarray:
    shot = _sct.grab(region)
    img = np.array(shot)
    return cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)


def _fraction_red(bgr: np.ndarray) -> float:
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    m1 = cv2.inRange(hsv, np.array(config.HEALTH_COLOR_LOWER),  np.array(config.HEALTH_COLOR_UPPER))
    m2 = cv2.inRange(hsv, np.array(config.HEALTH_COLOR_LOWER2), np.array(config.HEALTH_COLOR_UPPER2))
    mask = cv2.bitwise_or(m1, m2)
    total = mask.size
    return float(mask.sum()) / 255 / total if total > 0 else 0.0


def _fraction_blue(bgr: np.ndarray) -> float:
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array(config.MANA_COLOR_LOWER), np.array(config.MANA_COLOR_UPPER))
    total = mask.size
    return float(mask.sum()) / 255 / total if total > 0 else 0.0


def _strip_region(max_pt: dict, threshold_pt: dict) -> dict:
    """Vertical strip from max point down to threshold point."""
    x   = max_pt["x"]
    y1  = min(max_pt["y"], threshold_pt["y"])
    y2  = max(max_pt["y"], threshold_pt["y"])
    return {
        "left":   x - config.SAMPLE_RADIUS,
        "top":    y1,
        "width":  config.SAMPLE_RADIUS * 2,
        "height": max(y2 - y1, 4),
    }


def _orb_state(max_pt, threshold_pt, fill_fn):
    """
    Returns (display_fraction, should_trigger).

    display_fraction : rough 0–1 fill level for the overlay bar
    should_trigger   : True when the liquid has dropped below the threshold point
    """
    region = _strip_region(max_pt, threshold_pt)
    img    = _grab(region)

    display_fraction = min(1.0, max(0.0, fill_fn(img)))

    # Check the bottom slice of the strip (at the threshold level)
    h           = img.shape[0]
    check_rows  = max(2, h // 5)
    bottom      = img[h - check_rows:, :, :]
    should_trigger = fill_fn(bottom) < 0.15

    return display_fraction, should_trigger


def get_health():
    """Returns (display_fraction, should_trigger) for life orb."""
    return _orb_state(
        config.HEALTH_MAX_POINT,
        config.HEALTH_THRESHOLD_POINT,
        _fraction_red,
    )


def get_mana():
    """Returns (display_fraction, should_trigger) for mana orb."""
    return _orb_state(
        config.MANA_MAX_POINT,
        config.MANA_THRESHOLD_POINT,
        _fraction_blue,
    )

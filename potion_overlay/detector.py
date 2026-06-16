"""
Screen capture + colour detection for the life / mana orbs.

A vertical strip is sampled between each orb's MAX point and THRESHOLD point.
When the coloured liquid no longer reaches the bottom of that strip (the
threshold level), the orb is considered "below threshold" and the flask fires.
"""

from __future__ import annotations

import cv2
import mss
import numpy as np

from . import settings as S


class Detector:
    def __init__(self, cfg: S.Settings):
        self.cfg = cfg                 # shared by reference → live calibration
        self._sct = mss.mss()

    # ── Capture ───────────────────────────────────────────────────────────────
    def _grab(self, region: dict) -> np.ndarray:
        shot = self._sct.grab(region)
        return cv2.cvtColor(np.array(shot), cv2.COLOR_BGRA2BGR)

    # ── Colour fraction ───────────────────────────────────────────────────────
    @staticmethod
    def _fraction(bgr: np.ndarray, ranges) -> float:
        """Fraction (0–1) of pixels falling within any of the HSV ranges."""
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        mask = None
        for lower, upper in ranges:
            m = cv2.inRange(hsv, np.array(lower), np.array(upper))
            mask = m if mask is None else cv2.bitwise_or(mask, m)
        total = mask.size
        return float(mask.sum()) / 255 / total if total else 0.0

    # ── Per-orb evaluation ────────────────────────────────────────────────────
    def _below_threshold(self, max_xy, thr_xy, ranges) -> bool:
        x = max_xy[0]
        y1, y2 = sorted((max_xy[1], thr_xy[1]))
        region = {
            "left": x - S.SAMPLE_RADIUS,
            "top": y1,
            "width": S.SAMPLE_RADIUS * 2,
            "height": max(y2 - y1, 4),
        }
        img = self._grab(region)

        # Look at the bottom slice (the threshold level). If it is no longer
        # coloured, the liquid has dropped below the threshold point.
        rows = max(2, img.shape[0] // 5)
        bottom = img[-rows:, :, :]
        return self._fraction(bottom, ranges) < S.TRIGGER_FILL_THRESHOLD

    def health_below_threshold(self) -> bool:
        return self._below_threshold(
            self.cfg.health_max, self.cfg.health_thr, S.HEALTH_HSV_RANGES
        )

    def mana_below_threshold(self) -> bool:
        return self._below_threshold(
            self.cfg.mana_max, self.cfg.mana_thr, S.MANA_HSV_RANGES
        )

"""Standalone calibration — `py calibrate.py`."""

from potion_overlay import settings as S
from potion_overlay.calibrator import Calibrator

if __name__ == "__main__":
    Calibrator(S.load())

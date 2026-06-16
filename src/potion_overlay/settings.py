"""
User settings — persisted to %APPDATA%\\PotionOverlay\\settings.json.

Storing settings outside the source (instead of rewriting config.py) means
calibration keeps working once the app is frozen into a single .exe.

The dataclass defaults below double as the out-of-the-box calibration, so a
fresh install already works on the machine it was tuned for.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, fields

APP_NAME = "PotionOverlay"

# ── Fixed detection constants (not user-tunable through the JSON file) ────────
SAMPLE_RADIUS = 8                 # half-width (px) of the sampling strip
TRIGGER_FILL_THRESHOLD = 0.15     # fire when liquid fraction at the line drops below this
CAPTURE_FPS = 30                  # monitor loop frequency

# HSV colour ranges. Health is red (wraps around the hue circle → two ranges).
HEALTH_HSV_RANGES = [
    ((0,   100, 40), (10,  255, 255)),
    ((160, 100, 40), (180, 255, 255)),
]
MANA_HSV_RANGES = [
    ((100, 60, 40), (140, 255, 255)),
]

# The EMPTY life orb is dark and desaturated (sampled from the death screen:
# V≈35, S≈43). We fire health on the PRESENCE of this colour at the threshold
# line, rather than the ABSENCE of red — so an orb that is merely tinted
# (poison / chaos) but still full does not produce a false "empty" trigger.
HEALTH_EMPTY_HSV_RANGES = [
    ((0, 0, 0), (180, 150, 95)),   # any hue, low saturation, dark
]
EMPTY_FILL_THRESHOLD = 0.5         # fire when >50% of the line is empty-coloured


@dataclass
class Settings:
    """Everything the user can calibrate / tune at runtime."""

    # Life orb: MAX point (full) and THRESHOLD point (fire level)
    health_max_x: int = 161
    health_max_y: int = 1188
    health_thr_x: int = 160
    health_thr_y: int = 1208

    # Mana orb
    mana_max_x: int = 2392
    mana_max_y: int = 1187
    mana_thr_x: int = 2396
    mana_thr_y: int = 1265

    # Anti-spam cooldowns (seconds)
    health_cooldown: float = 0.6
    mana_cooldown: float = 0.8

    # Keys (French AZERTY: & = life, é = mana)
    health_key: str = "&"
    mana_key: str = "é"

    # Set to True once the onboarding wizard has completed. While False, the app
    # shows the first-run setup instead of the lightweight overlay.
    configured: bool = False

    # ── Convenience accessors ────────────────────────────────────────────────
    @property
    def health_max(self) -> tuple[int, int]:
        return self.health_max_x, self.health_max_y

    @property
    def health_thr(self) -> tuple[int, int]:
        return self.health_thr_x, self.health_thr_y

    @property
    def mana_max(self) -> tuple[int, int]:
        return self.mana_max_x, self.mana_max_y

    @property
    def mana_thr(self) -> tuple[int, int]:
        return self.mana_thr_x, self.mana_thr_y

    def update(self, **kwargs) -> None:
        """Mutate in place (used by the calibrator for live updates)."""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)


def settings_path() -> str:
    base = os.path.join(
        os.environ.get("APPDATA") or os.path.expanduser("~"), APP_NAME
    )
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, "settings.json")


def load() -> Settings:
    path = settings_path()
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            valid = {f.name for f in fields(Settings)}
            return Settings(**{k: v for k, v in data.items() if k in valid})
        except Exception:
            pass  # corrupt/old file → fall back to defaults
    return Settings()


def save(settings: Settings) -> None:
    with open(settings_path(), "w", encoding="utf-8") as f:
        json.dump(asdict(settings), f, indent=2, ensure_ascii=False)


def is_first_run() -> bool:
    """True when the onboarding wizard has not been completed yet."""
    return not load().configured

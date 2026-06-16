"""
Configuration for POE2 auto-potion overlay.
Run calibrate.py to set the 4 point coordinates.
"""

# --- 4 calibration points (set by calibrate.py) ---
# MAX point  : top of the orb liquid at 100% — reference for "full"
# THRESHOLD  : level where the flask should fire
# The bot monitors a vertical strip between MAX and THRESHOLD.
# When the liquid drops below THRESHOLD, the key is pressed.
HEALTH_MAX_POINT = {"x": 161, "y": 1188}
HEALTH_THRESHOLD_POINT = {"x": 160, "y": 1208}

MANA_MAX_POINT = {"x": 2392, "y": 1187}
MANA_THRESHOLD_POINT = {"x": 2396, "y": 1265}

# Half-width (pixels) of the sampling strip around each x coordinate
SAMPLE_RADIUS = 8

# --- Color ranges (HSV) ---
HEALTH_COLOR_LOWER  = (0,   100, 40)
HEALTH_COLOR_UPPER  = (10,  255, 255)
HEALTH_COLOR_LOWER2 = (160, 100, 40)
HEALTH_COLOR_UPPER2 = (180, 255, 255)

MANA_COLOR_LOWER  = (100, 60, 40)
MANA_COLOR_UPPER  = (140, 255, 255)

# --- Cooldowns (seconds) ---
HEALTH_COOLDOWN = 1.0
MANA_COOLDOWN   = 1.0

# --- Keys (French AZERTY keyboard) ---
HEALTH_KEY = "&"
MANA_KEY   = "é"

# --- Monitor loop ---
CAPTURE_FPS = 30

"""
Build a single-file Windows executable with PyInstaller.

    py -m pip install pyinstaller
    py build.py

Output: dist/PotionOverlay.exe
"""

import subprocess
import sys

NAME = "PotionOverlay"

ARGS = [
    sys.executable, "-m", "PyInstaller",
    "--noconfirm",
    "--onefile",
    "--windowed",            # no console window
    "--name", NAME,
    # pynput / mss / cv2 are picked up automatically; add hidden imports if a
    # build ever misses one:
    # "--hidden-import", "pynput.keyboard._win32",
    "main.py",
]


def main() -> int:
    print("Building", NAME, "…")
    result = subprocess.run(ARGS)
    if result.returncode == 0:
        print(f"\nDone -> dist/{NAME}.exe")
    else:
        print("\nBuild failed.")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())

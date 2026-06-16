"""
Build a single-file Windows executable with PyInstaller.

    py -m pip install pyinstaller
    py src/build.py

Output: PotionOverlay.exe in the project root (for easy double-click access).
Intermediate build files go to build/ and are git-ignored.
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))   # src/
ROOT = os.path.dirname(HERE)                          # project root
NAME = "PotionOverlay"

ARGS = [
    sys.executable, "-m", "PyInstaller",
    "--noconfirm",
    "--onefile",
    "--windowed",                                    # no console window
    "--name", NAME,
    "--distpath", ROOT,                              # exe -> project root
    "--workpath", os.path.join(ROOT, "build"),
    "--specpath", os.path.join(ROOT, "build"),
    # pynput / mss / cv2 are picked up automatically; add hidden imports if a
    # build ever misses one:
    # "--hidden-import", "pynput.keyboard._win32",
    os.path.join(HERE, "main.py"),
]


def main() -> int:
    print("Building", NAME, "...")
    result = subprocess.run(ARGS, cwd=HERE)
    if result.returncode == 0:
        print(f"\nDone -> {NAME}.exe (project root)")
    else:
        print("\nBuild failed.")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())

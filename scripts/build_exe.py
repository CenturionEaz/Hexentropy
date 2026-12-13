"""
scripts/build_exe.py
~~~~~~~~~~~~~~~~~~~~
Cross-platform PyInstaller packaging script for Hex Entropy.
Generates standalone desktop binary (.exe on Windows, standalone binary on Linux/macOS).
"""

import os
import sys
import subprocess

def build():
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    entry_point = os.path.join(root_dir, "hexentropy", "__main__.py")
    dist_dir = os.path.join(root_dir, "dist")
    build_dir = os.path.join(root_dir, "build")

    print("==================================================")
    print("Building Hex Entropy Standalone Executable...")
    print(f"Target OS: {sys.platform}")
    print(f"Root Directory: {root_dir}")
    print(f"Entry Point: {entry_point}")
    print("==================================================")

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name", "HexEntropy",
        "--onefile",
        "--clean",
        "--noconfirm",
        "--distpath", dist_dir,
        "--workpath", build_dir,
        "--hidden-import", "pygame",
        "--hidden-import", "numpy",
        "--hidden-import", "hexentropy",
        "--hidden-import", "hexentropy.hexgrid",
        "--hidden-import", "hexentropy.world",
        "--hidden-import", "hexentropy.entropy",
        "--hidden-import", "hexentropy.entities",
        "--hidden-import", "hexentropy.ai",
        "--hidden-import", "hexentropy.abilities",
        "--hidden-import", "hexentropy.weather",
        "--hidden-import", "hexentropy.render",
        "--hidden-import", "hexentropy.audio",
        "--hidden-import", "hexentropy.ui",
        "--hidden-import", "hexentropy.replay",
        "--hidden-import", "hexentropy.save",
        "--hidden-import", "hexentropy.daily_seed",
        "--hidden-import", "hexentropy.widget_mode",
        "--hidden-import", "hexentropy.game",
        "--hidden-import", "hexentropy.accounts",
        "--hidden-import", "hexentropy.guidebook",
        entry_point,
    ]

    # Windows specific windowed subsystem (no cmd console pop-up if desired, but we allow console for logs or use noconsole)
    # Using standard window mode:
    # cmd.append("--windowed")

    print("Running PyInstaller command:")
    print(" ".join(cmd))
    result = subprocess.run(cmd, cwd=root_dir)

    if result.returncode == 0:
        print("\nSUCCESS! Hex Entropy binary successfully packaged in:")
        print(dist_dir)
    else:
        print("\nFAILED: PyInstaller build encountered an error.")
        sys.exit(result.returncode)

if __name__ == "__main__":
    build()

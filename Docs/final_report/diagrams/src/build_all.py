"""Re-render every diagram: python build_all.py (needs matplotlib; fonts Arial + Consolas)."""
import glob, os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
for f in sorted(glob.glob(os.path.join(here, "fig_*.py"))):
    subprocess.run([sys.executable, f], check=True)

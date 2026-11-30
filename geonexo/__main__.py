import subprocess
import sys

raise SystemExit(subprocess.call([sys.executable, "-m", "streamlit", "run", "app.py"]))

"""Takes a picture of every view and drawing with Google Chrome, so you can look at the house without clicking. Run: python shots.py [path/to/index.html]
Writes shots/*.png next to the page. Set CHROME if Chrome is somewhere unusual."""
import os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

page = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "out/index.html").resolve(); out = page.parent / "shots"; out.mkdir(exist_ok=True)
tries = [os.environ.get("CHROME"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", *map(shutil.which, ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge")), r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
chrome = next((c for c in tries if c and Path(c).exists()), None)
if not chrome: sys.exit("Google Chrome was not found. Open the page yourself and add #garden, #rooms, #water, #power, #rain or #night to the address.")

def shoot(job):
    name, address, size = job
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        f = out / f"{name}.png"; f.unlink(missing_ok=True)
        try: subprocess.run([chrome, "--headless", "--force-prefers-reduced-motion", "--hide-scrollbars", "--enable-unsafe-swiftshader", f"--user-data-dir={d}", f"--window-size={size}", "--virtual-time-budget=15000", f"--screenshot={f}", address], capture_output=True, timeout=120)
        except subprocess.TimeoutExpired: pass
        return f if f.exists() else f"{name}: no picture"

jobs = [(n, f"{page.as_uri()}#{n}", "500,900" if n == "phone" else "1400,1000") for n in ("street", "garden", "above", "night", "rooms", "water", "power", "rain", "phone")]
jobs += [(f.stem, f.as_uri(), "1500,1061") for f in sorted((page.parent / "sheets").glob("*.svg"))]
with ThreadPoolExecutor(3) as pool:                 # three at a time is quick without choking a laptop
    for r in pool.map(shoot, jobs): print(r)

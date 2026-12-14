"""Open the dashboard in headed Chrome and verify all 16 tiles go LIVE."""
import json
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path("docs/images/wall_check.png")

with sync_playwright() as p:
    browser = p.chromium.launch(
        channel="chrome",
        headless=False,
        args=[
            "--use-fake-ui-for-media-stream",
            "--autoplay-policy=no-user-gesture-required",
            "--window-size=1920,1080",
        ],
    )
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.goto("http://localhost:8080/")
    # Wait for all 16 tiles to exist and report live
    page.wait_for_function("() => document.querySelectorAll('.tile.live').length >= 16", timeout=60000)
    t0 = time.time()
    while time.time() - t0 < 90:
        if page.evaluate("() => Array.from(document.querySelectorAll('.tile.live video')).every(v => v.videoWidth > 0)"):
            break
        time.sleep(2)
    result = page.evaluate("""() => {
      const tiles = Array.from(document.querySelectorAll('.tile'));
      return tiles.map(t => ({
        id: t.dataset.camId,
        state: [...t.classList].find(c => ['live','stalled','offline','connecting'].includes(c)) || '?',
        videoWidth: (t.querySelector('video') || {}).videoWidth || 0,
        videoHeight: (t.querySelector('video') || {}).videoHeight || 0,
      }));
    }""")
    page.screenshot(path=str(OUT), full_page=True)
    browser.close()

live = [t for t in result if t["state"] == "live"]
print(json.dumps(result, indent=1))
print("LIVE tiles:", len(live), "/", len(result))
print("screenshot:", OUT)
sys.exit(0 if len(live) == 16 else 1)

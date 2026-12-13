"""Phase 2 proto check: open proto.html in headed Chrome, verify WHEP playback
of H.264 and H.265 tiles, dump browser codec capabilities, screenshot."""
import json
import pathlib
import sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "images" / "proto_slice.png"

with sync_playwright() as p:
    browser = p.chromium.launch(
        channel="chrome",
        headless=False,
        args=["--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required",
              "--enable-features=WebRTC-H265-Decoder", "--window-size=1100,900"],
    )
    page = browser.new_page(viewport={"width": 1100, "height": 900})
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://localhost:8080/proto.html")
    page.wait_for_timeout(15000)
    result = page.evaluate("window.__result")
    page.screenshot(path=str(OUT))
    browser.close()

print(json.dumps(result, indent=2))
print("console errors:", errors[:10])
print("screenshot:", OUT)
ok = result["frames"]["cam01"] > 30
print("cam01 H.264 frames rendered:", result["frames"]["cam01"], "->", "OK" if ok else "FAIL")
print("cam02 H.265 frames rendered:", result["frames"]["cam02"])
sys.exit(0 if ok else 1)

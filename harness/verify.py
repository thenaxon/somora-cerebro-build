#!/usr/bin/env python3
"""Real check: does the animation actually start and progress?

uv run --no-project --with playwright --with pillow harness/verify.py <dir-with-index.html> [seconds]

Writes <dir>/verify/{pre,f01..}.png and verify.json; prints a verdict.
"""
import json
import sys
import time
from pathlib import Path

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright


def click_start(pg):
    # Try a visible start control before falling back to the page centre.
    clicked = None
    for sel in ['button:visible:has-text("start")', '[role=button]:visible:has-text("start")',
                'a:visible:has-text("start")', '#go:visible', '#start:visible', '#startBtn:visible',
                '*:visible:text-matches("click to start|start", "i")']:
        try:
            loc = pg.locator(sel).last if sel.startswith('*') else pg.locator(sel).first
            if loc.count() and loc.is_visible(timeout=300):
                loc.click(timeout=2000)
                clicked = sel
                break
        except Exception:
            pass
    if not clicked:
        pg.mouse.click(640, 360)
        clicked = "page centre"
    return clicked


def diff(a, b):
    with Image.open(a) as x, Image.open(b) as y:
        return round(sum(ImageStat.Stat(ImageChops.difference(x.convert("L"), y.convert("L"))).mean), 2)


def main():
    d = Path(sys.argv[1]).resolve()
    secs = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    html = d / "index.html"
    out = d / "verify"
    out.mkdir(exist_ok=True)
    for p in out.glob("*.png"):
        p.unlink()

    errors = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/chromium",
                              args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                                    "--autoplay-policy=no-user-gesture-required"])
        pg = b.new_page(viewport={"width": 1280, "height": 720})
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
        pg.goto(html.as_uri())
        time.sleep(6)
        pg.screenshot(path=str(out / "pre.png"))
        clicked = click_start(pg)
        frames = []
        n = 0
        t0 = time.time()
        while time.time() - t0 < secs:
            time.sleep(secs / 8)
            n += 1
            f = out / f"f{n:02d}.png"
            pg.screenshot(path=str(f))
            frames.append(f)
        b.close()

    vs_pre = [diff(out / "pre.png", f) for f in frames]
    steps = [diff(frames[i], frames[i + 1]) for i in range(len(frames) - 1)]
    started = max(vs_pre) > 3.0
    progressing = sum(1 for s in steps if s > 1.0) >= max(2, len(steps) // 2)
    uncaught = list(dict.fromkeys(e for e in errors if not e.startswith("console:")))
    verdict = "RUNS" if (started and progressing and not uncaught) else "FAILS"
    res = {"verdict": verdict, "started": started, "progressing": progressing,
           "diff_vs_start_screen": vs_pre, "diff_between_frames": steps,
           "uncaught_errors": uncaught, "console_errors": list(dict.fromkeys(e for e in errors if e.startswith("console:")))[:20], "error_events": len(errors),
           "seconds_observed": secs, "start_clicked": clicked, "renderer": "headless chromium, swiftshader (software)"}
    (out / "verify.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ("verdict", "started", "progressing", "uncaught_errors")}))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Record the model pages with a 30 Hz virtual clock.

uv run --no-project --with playwright --with pillow harness/record.py --help
Use --asset-cache with a directory of public files laid out as hostname/URL-path.
"""

import argparse
import base64
import concurrent.futures
import json
import mimetypes
import os
import shutil
import subprocess
import tempfile
import time
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

from verify import click_start

ROOT = Path(__file__).resolve().parents[1]
FPS = 30
WIDTH, HEIGHT = 1280, 720
PREVIEW_LIMIT = 1_500_000
# Known sequence lengths and completion markers observed in the original timelines.
ENDS = {
    "amazon-ergo-thinking": 116,
    "deepseek-v4.1-flash-1214-max": 82,
    "deepseek-v4.1-flash-max": 108,
    "fable-5.2-max": 103,
    "gemini-4-carbon-high": 104,
    "gpt-6.2-astra-max": 102,
    "nemochonk-nano-max": 110,
    "qwen3.8-flash-next-xhigh-fixed": 114.75,
}
END_SIGNALS = {
    "nemochonk-flash-max": ("document.querySelector('#finaleCard').classList.contains('show')", 8),
    "glm-5.3-flash-max-fixed": ("document.querySelector('#phase').textContent === 'COMPLETE'", 7.7),
    "qwen4-35b-xhigh": ("document.querySelector('#replay').style.display === 'inline-block'", 5),
}
FAILED_ORIGINALS = {"glm-5.3-flash-max", "qwen3.8-flash-next-xhigh"}
CLOCK = r"""
(() => {
    const epoch = Date.now();
    let now = 0, nextId = 0;
    const rafs = new Map(), timers = new Map(), animations = new WeakMap();
    Object.defineProperty(performance, 'now', {value: () => now});
    Date.now = () => epoch + Math.floor(now);
    window.requestAnimationFrame = fn => { rafs.set(++nextId, fn); return nextId; };
    window.cancelAnimationFrame = id => rafs.delete(id);
    function schedule(fn, delay, args, repeat) {
        const ms = Math.max(0, Number(delay) || 0);
        timers.set(++nextId, {fn, args, due: now + ms, repeat, ms});
        return nextId;
    }
    window.setTimeout = (fn, delay, ...args) => schedule(fn, delay, args, false);
    window.setInterval = (fn, delay, ...args) => schedule(fn, delay, args, true);
    window.clearTimeout = window.clearInterval = id => timers.delete(Number(id));
    function call(fn, ...args) {
        try {
            if (typeof fn === 'function') Reflect.apply(fn, window, args);
            else window.eval(String(fn));
        } catch (error) {
            window.reportError(error);
        }
    }
    window.__recordFrame = async frame => {
        now = frame * 1000 / 30;
        const due = [...timers].filter(([, timer]) => timer.due <= now)
            .sort((a, b) => a[1].due - b[1].due);
        for (const [id, timer] of due) {
            if (!timers.has(id)) continue;
            if (timer.repeat) timer.due = Math.max(now, timer.due + timer.ms);
            else timers.delete(id);
            call(timer.fn, ...timer.args);
            await Promise.resolve();
        }
        for (const id of [...rafs.keys()]) {
            const fn = rafs.get(id);
            if (!fn) continue;
            rafs.delete(id);
            call(fn, now);
            await Promise.resolve();
        }
        for (const animation of document.getAnimations()) {
            if (!animations.has(animation)) {
                if (animation.playState !== 'running') continue;
                animations.set(animation, now);
                animation.pause();
            }
            animation.currentTime = now - animations.get(animation);
        }
    };
})();
"""


def executable(name):
    path = shutil.which(name)
    if path:
        return path
    candidate = Path.home() / ".linuxbrew/bin" / name
    if not candidate.is_file():
        raise FileNotFoundError(f"{name} is required")
    return str(candidate)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sources():
    for path in sorted((ROOT / "runs").glob("*/index.html")):
        yield path.parent.name, path
        fixed = path.parent / "fixed" / path.name
        if fixed.is_file():
            yield f"{path.parent.name}-fixed", fixed


def cached_request(route, cache):
    url = urlsplit(route.request.url)
    path = cache / url.netloc / url.path.lstrip("/")
    if path.is_file() and path.resolve().is_relative_to(cache):
        content_type = "text/css" if url.netloc == "fonts.googleapis.com" else mimetypes.guess_type(path)[0]
        route.fulfill(path=path, content_type=content_type,
                      headers={"Access-Control-Allow-Origin": "*"})
    else:
        route.continue_()


def capture(run_id, source, output, args, ffmpeg):
    clip = output / "recording.mp4"
    command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "image2pipe",
               "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "pipe:0", "-an",
               "-c:v", "libx264", "-preset", "veryfast", "-threads", "2", "-crf", "23",
               "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(clip)]
    failed = run_id in FAILED_ORIGINALS
    known_end = ENDS.get(run_id)
    end_signal = END_SIGNALS.get(run_id)
    limit = args.seconds or (12 if failed else min(150, known_end + 5) if known_end else 150)
    errors = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=args.chromium,
            args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                  "--autoplay-policy=no-user-gesture-required", *args.chromium_arg],
        )
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
        last_frame = 0

        def note_error(message):
            errors.setdefault(message, last_frame)

        page.on("pageerror", lambda error: note_error(str(error)))
        page.on("console", lambda message: note_error(message.text) if message.type == "error" else None)
        if args.asset_cache:
            page.route("https://**/*", lambda route: cached_request(route, args.asset_cache))
        page.add_init_script(CLOCK)
        page.goto(source.as_uri(), wait_until="load", timeout=60_000)
        page.evaluate("document.fonts.ready.then(() => undefined)")
        cdp = page.context.new_cdp_session(page)
        page.evaluate("__recordFrame(0)")
        # Readiness timers also use the virtual clock. Advance them before clicking Start.
        warmup = 0
        disabled_start = page.locator('button:visible:has-text("start"):disabled')
        while disabled_start.count() and warmup < 6 * FPS:
            warmup += 1
            page.evaluate("__recordFrame", warmup)
        page.mouse.move(0, 0)
        print(f"{run_id}: start via {click_start(page)}; up to {limit:g} virtual seconds", flush=True)
        page.mouse.move(0, 0)
        started = last_report = time.monotonic()
        first_error_frame = None
        end_frame = None
        previous_sample = None
        last_change = 0
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            try:
                for last_frame in range(1, round(limit * FPS) + 1):
                    page.evaluate("__recordFrame", warmup + last_frame)
                    screenshot = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 93})
                    jpeg = base64.b64decode(screenshot["data"])
                    encoder.stdin.write(jpeg)
                    if failed and first_error_frame is None:
                        first_error_frame = next((frame for frame in errors.values() if frame > 0), None)
                    if first_error_frame and last_frame >= first_error_frame + 5 * FPS:
                        break
                    if end_frame and last_frame >= end_frame:
                        break
                    if last_frame % FPS == 0:
                        if end_signal and end_frame is None and page.evaluate(end_signal[0]):
                            end_frame = last_frame + round(end_signal[1] * FPS)
                            print(f"{run_id}: finale at {last_frame / FPS:g} s", flush=True)
                        sample = Image.open(BytesIO(jpeg)).resize((160, 90)).convert("L")
                        if previous_sample is None or ImageStat.Stat(
                            ImageChops.difference(previous_sample, sample)
                        ).mean[0] > 0.1:
                            last_change = last_frame
                        previous_sample = sample
                        if known_end is None and last_frame > 60 * FPS and last_frame - last_change >= 5 * FPS:
                            break
                    wall_time = time.monotonic()
                    if wall_time - last_report >= 60 or last_frame == 30:
                        last_report = wall_time
                        rate = last_frame / (wall_time - started)
                        print(f"{run_id}: {last_frame / FPS:g}/{limit:g} s ({rate:.1f} frames/s)", flush=True)
            finally:
                encoder.stdin.close()
            if encoder.wait() != 0:
                raise RuntimeError(f"{run_id}: ffmpeg encoding failed")
        browser.close()
    return last_frame, errors


def probe(clip, ffprobe):
    result = subprocess.check_output([
        ffprobe, "-v", "error", "-select_streams", "v:0", "-show_streams", "-show_format", "-of", "json", str(clip)
    ])
    info = json.loads(result)
    stream, = info["streams"]
    return stream, float(info["format"]["duration"])


def derivatives(run_id, output, frame_count, ffmpeg, ffprobe):
    clip = output / "recording.mp4"
    stream, duration = probe(clip, ffprobe)
    if (stream["width"], stream["height"], stream["r_frame_rate"], int(stream["nb_frames"])) != (
        WIDTH, HEIGHT, f"{FPS}/1", frame_count
    ) or abs(duration - frame_count / FPS) > 0.002:
        raise RuntimeError(f"{run_id}: unexpected encoded dimensions, frame count or duration")
    sample = subprocess.check_output([
        ffmpeg, "-hide_banner", "-loglevel", "error", "-threads", "2", "-i", str(clip),
        "-vf", "fps=1,scale=160:90,format=gray", "-filter_threads", "1", "-f", "rawvideo", "-"
    ])
    size = 160 * 90
    images = [Image.frombytes("L", (160, 90), sample[i:i + size]) for i in range(0, len(sample), size)]
    visible_samples = sum(ImageStat.Stat(image).stddev[0] > 2 for image in images)
    non_black = bool(images) and visible_samples >= 0.9 * len(images)
    changes = [ImageStat.Stat(ImageChops.difference(a, b)).mean[0] for a, b in zip(images, images[1:])]
    moving = sum(change > 0.2 for change in changes)
    if not non_black or (moving < max(1, len(changes) // 10) and run_id not in FAILED_ORIGINALS):
        raise RuntimeError(f"{run_id}: check failed (non-black={non_black}, changing samples={moving})")
    poster_second = max(0, duration - 3)
    poster = subprocess.check_output([
        ffmpeg, "-hide_banner", "-loglevel", "error", "-ss", str(poster_second), "-i", str(clip),
        "-frames:v", "1", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"
    ])
    Image.frombytes("RGB", (WIDTH, HEIGHT), poster).save(output / "poster.webp", quality=85)
    preview = output / "preview.mp4"
    subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-ss", str(max(0, duration - 12)), "-i", str(clip),
                    "-t", "8", "-an", "-vf", "scale=640:360", "-c:v", "libx264", "-threads", "2",
                    "-preset", "fast", "-crf", "24", "-maxrate", "1050k", "-bufsize", "550k", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(preview)], check=True)
    if preview.stat().st_size > PREVIEW_LIMIT:
        raise RuntimeError(f"{run_id}: preview exceeds {PREVIEW_LIMIT} bytes")
    return {"duration_seconds": duration, "frame_count": frame_count, "poster_second": poster_second,
            "non_black": non_black, "changing_sample_pairs": moving,
            "files": {path.name: path.stat().st_size for path in sorted(output.iterdir())}}


def record(run_id, source, args, ffmpeg, ffprobe):
    target = args.output / run_id
    with tempfile.TemporaryDirectory(prefix=f".{run_id}-", dir=args.output) as directory:
        output = Path(directory)
        count, errors = capture(run_id, source, output, args, ffmpeg)
        entry = derivatives(run_id, output, count, ffmpeg, ffprobe)
        entry["errors"] = [{"message": msg, "first_frame": frame} for msg, frame in errors.items()]
        if errors:
            print(f"{run_id}: browser errors: {entry['errors']}", flush=True)
        target.mkdir(exist_ok=True)
        for path in output.iterdir():
            path.replace(target / path.name)
    print(f"{run_id}: verified {count} frames, {entry['duration_seconds']:g} s", flush=True)
    return entry


def write_index(path, index):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as file:
        file.write(json.dumps(index, indent=2, sort_keys=True) + "\n")
    Path(file.name).replace(path)


def add_webm(run_id, target, entry, ffmpeg, ffprobe):
    with tempfile.TemporaryDirectory(prefix=f".{run_id}-webm-", dir=target.parent) as temp:
        webm = Path(temp) / "recording.webm"
        subprocess.run([
            ffmpeg, "-hide_banner", "-loglevel", "error", "-threads", "2", "-i", str(target / "recording.mp4"),
            "-an", "-c:v", "libvpx-vp9", "-deadline", "realtime", "-cpu-used", "6", "-row-mt", "1",
            "-threads", "2", "-crf", "35", "-b:v", "0", str(webm),
        ], check=True)
        stream, duration = probe(webm, ffprobe)
        if stream["codec_name"] != "vp9" or abs(duration - entry["duration_seconds"]) > 0.002:
            raise RuntimeError(f"{run_id}: unexpected WebM codec or duration")
        entry["files"][webm.name] = webm.stat().st_size
        webm.replace(target / webm.name)
    print(f"{run_id}: verified VP9 WebM", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="*", help="run IDs (default: all originals and repaired copies)")
    parser.add_argument("--output", type=Path, default=ROOT / "media")
    parser.add_argument("--chromium", default=os.environ.get("CHROMIUM_BIN") or shutil.which("chromium"),
                        help="Chromium executable (default: system Chromium or Playwright Chromium)")
    parser.add_argument("--chromium-arg", action="append", default=[], help="append a Chromium flag")
    parser.add_argument("--asset-cache", type=lambda path: Path(path).resolve())
    parser.add_argument("--seconds", type=float, help="override virtual duration for a pilot recording")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--webm", action="store_true", help="make WebMs from previously verified MP4s")
    args = parser.parse_args()
    if args.jobs < 1 or (args.seconds is not None and not 1 <= args.seconds <= 150):
        parser.error("--jobs must be positive and --seconds must be between 1 and 150")
    available = dict(sources())
    selected = dict.fromkeys(args.runs or available)
    if missing := selected.keys() - available.keys():
        parser.error(f"unknown run IDs: {', '.join(sorted(missing))}")
    ffmpeg, ffprobe = executable("ffmpeg"), executable("ffprobe")
    args.output.mkdir(parents=True, exist_ok=True)
    index_path = args.output / "index.json"
    index = read_json(index_path) if index_path.exists() else {}
    if args.webm:
        if missing := selected.keys() - index.keys():
            parser.error(f"record these runs before making WebMs: {', '.join(sorted(missing))}")
        for name in selected:
            add_webm(name, args.output / name, index[name], ffmpeg, ffprobe)
            write_index(index_path, index)
        return
    failures = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        jobs = {pool.submit(record, name, available[name], args, ffmpeg, ffprobe): name for name in selected}
        for future in concurrent.futures.as_completed(jobs):
            name = jobs[future]
            try:
                index[name] = future.result()
            except Exception as error:
                failures.append(name)
                print(f"{name}: {error}", flush=True)
                continue
            write_index(index_path, index)
    if failures:
        parser.exit(1, f"Recording failed: {', '.join(failures)}\n")


if __name__ == "__main__":
    main()

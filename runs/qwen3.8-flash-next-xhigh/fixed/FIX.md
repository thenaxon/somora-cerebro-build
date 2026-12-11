# Qwen3.8 Flash Next — repaired by somora (not part of the scoring)

The original answer ([original page](../index.html)) does not start: it stays on the start screen.
Somora repaired it by hand on 2026-12-11 for publication. See the [source diff](fix.diff).

Errors in the model's code and the fix (each found only after the previous one was fixed):
1. Six calls of its timeline helper `tk()` pass `{}` where an easing function belongs -> `tr.ez is not a function` on every frame.
   Fix: `tk()` falls back to the default easing when it gets no function.
2. Audio init calls `startAmb()`, which is never defined -> crash on the start click.
   Fix: call removed; `ambEl.userData={}` added because `fanLoop()` relies on it.
3. All twelve assembly steps call `step(name, idx, [camPos, camTarget], dur, fn)`, but `step()` is defined as
   `step(name, idx, camPos, camTarget, dur, fn)` -> `s.fn is not a function`.
   Fix: `step()` accepts the array form the calls use.
4. `bell(f, t=g=.0)` assigns to `g` before `g` is declared -> `ReferenceError: g is not defined`.
   Fix: `bell(f, t=0)`.

Without these fixes the animation would not have run. Everything else is unchanged.

## Open display issue (2026-12-11, not fixed)
On one MacBook (M4 Max, Chrome, external 6144×2560 display) the repaired copy starts and the HUD/timeline run, but the 3D view stays black.
It could not be reproduced: headless Chrome with GPU on the Mac Studio (real time, 2048×839 @2x, camera values checked every few seconds — valid) and headless Chrome on the same MacBook (virtual time, @2x and @3x) both render the scene normally with no errors.
Also black in an incognito window on that MacBook; on the Mac Studio (real Chrome window, GPU) and on an iPhone it runs. Treated as a local issue of that one machine, not a bug of the file. Cause unknown, code left as is. No lighting change was made (tested: not the cause).

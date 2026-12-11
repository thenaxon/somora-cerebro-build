# GLM 5.3 Flash — repaired by somora (not part of the scoring)

The original answer ([original page](../index.html)) does not run through: the presentation crashes right after the start.
Somora repaired it by hand on 2026-12-11 for publication. See the [source diff](fix.diff).

Errors in the model's code and the fix:
1. The chassis was never registered in its part table `PARTS`, but the presentation starts with the chassis
   -> `TypeError: Cannot read properties of undefined (reading 'g')`, the timeline stops.
   Fix: register the chassis and keep it in place during its presentation (the model special-cases the chassis everywhere else).
2. In `present()` the model used `p.r` / `p.spin` (the presentation entry, which has neither) instead of `P.r` / `P.spin` (the part)
   -> camera distance `NaN`, the picture turns black from the second part on.
   Fix: `p.` -> `P.` in those two places.

Without these fixes the animation would not have run. Everything else is unchanged.

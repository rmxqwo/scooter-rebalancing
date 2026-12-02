---
title: Web 3D: Verity smiley — fit the frame (measured numbers), correct face direction, move the 2D/3D switch aside
paths: web/app/egg3d.js, web/app/app.css, tests/test_egg3d.py, tests/test_web_app.py
done: pytest -q tests/test_egg3d.py tests/test_view3d.py tests/test_web_app.py
priority: 10
---
## Context
066b (`origin/task/066b-verity-smiley`, Qusshka) draws the right smiley but was NOT merged. Browser check, hard, Overview, 1440x900: the ball
went up behind the 2D/3D switch and out of the frame, no face visible, because margin grew with the radius. Also `toCam.y` uses
`cz + 551 - radius`: `cz` is a ground coordinate, not a height. Face error measured: 10.7 / 13.5 / 15.9 degrees on easy / medium / hard
(the test only checks easy).

## What to do
1. `git checkout origin/task/066b-verity-smiley -- web/app/egg3d.js tests/test_egg3d.py`; keep `makeEgg`.
2. `placeEgg`: radius = **0.07** x larger city side, margin = **0.09** x side (independent of radius); x = centre, behind the city.
   Measured with the overview camera on hard: top 18 px / bottom 124 px at 1120x854, 15 / 105 px at 744x719, so the whole ball is in frame.
3. `toCam.y = OVERVIEW_OFFSET[1] - radius`.
4. `app.css`: `#view-toggle` to the left, right after "Follow van..." (`left: 208px`, no translateX), same top and z-index, so it never
   covers the ball. It must not overlap the overlay buttons or the van windows at stage widths 744 and 1120.

## Check
On **easy, medium and hard**: cos(face, direction to the camera) > 0.999; ball top >= 8 px and bottom inside the stage at 1120x854 and 744x719;
nearest point z < minZ; the projected ball does not intersect the switch rectangle [208, 12, 112, 40]. Report what you saw in a browser.

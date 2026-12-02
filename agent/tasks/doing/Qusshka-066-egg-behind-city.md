---
title: Web 3D: move the Easter egg behind the city so it is visible from Overview
paths: web/app/egg3d.js, tests/test_egg3d.py
done: pytest -q tests/test_egg3d.py tests/test_view3d.py
priority: 10
---
## Context
063c placed the egg at the front-left corner (`minX - margin`, `maxZ + margin`). Browser check at 1024x768: from Overview it is outside
the frame and under the minimap, even after zooming out. The team lead wants it **behind the map**, seen from Overview.

## What to do
In `placeEgg`: x = centre of the bounds, z = `minZ - margin` (far side from the default camera, which looks towards -z from +z), face
turned to the centre as now. Raise RADIUS to about 5 % of the larger city side so it reads at that distance; margin = 2.5 x radius.
Change nothing else.

## Check
Outside the node bounds; on the far side (z < minZ); facing the centre; project the egg centre with the overview camera pose
(`overviewPosition()`: 45 degrees, OVERVIEW_RADIUS 780, fov 50, aspect 744/719): |ndc x| < 0.5 (not under the van windows) and |ndc y| < 0.75
(not under the 2D/3D switch). If the projection fails at that distance, move it closer and say so in the report.

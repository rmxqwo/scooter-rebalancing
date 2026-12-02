---
title: Web 3D: Verity smiley — bigger, smooth, like the reference, same place
paths: web/app/egg3d.js, tests/test_egg3d.py
done: pytest -q tests/test_egg3d.py tests/test_view3d.py
priority: 10
---
## Context
066 put the egg behind the city. Seen in a browser at 1440x900 (hard, Overview): visible but half hidden by the 2D/3D switch (top centre),
small and faceted. The team lead gave a reference picture, likes the current place and wants it bigger. Reference, in words (draw it with
geometry, no texture files): a **smooth glossy yellow ball** (`#F7EC13`, lighter highlight top right), two **tall black oval eyes** close
together above the middle (about 0.13 R to each side, height ~0.28 R, width ~0.13 R), and a **wide black smile** almost from edge to edge:
a crescent, thickest in the middle and thin at the ends, ends at about +-0.7 R slightly below the middle, lowest point ~0.6 R below the middle,
with a small black oval cheek mark at each end, tilted.

## What to do
- `makeEgg`: sphere 48x32, smooth shading (no flatShading), roughness ~0.3. Eyes, smile and cheeks lie **on the sphere surface** (project
  2D face points onto it, offset 1.01 R), so nothing sinks in or floats; smile as a crescent strip mesh of varying thickness.
- `placeEgg`: **keep the 066 position** (x = city centre, behind the city): the team lead looked at it and likes it. Only make the ball
  bigger: radius **9 % of the larger city side**; keep `margin = 2.5 x radius` measured so that the ball's nearest point stays where it is now or
  farther, touching no node.
- Turn the face to the **overview camera** (camera at city centre + (0, 551, 551)), not only around y, so the smile faces the viewer.

## Check
Radius ratio 0.08-0.10; x equals the city centre, z < minZ; outside the node bounds; ball centre inside the frustum for aspects 744/719 and
1120/854; face normal vs camera direction cos > 0.97; every face vertex within 0.99-1.06 R.
Report what you saw in a browser, or that you had none.

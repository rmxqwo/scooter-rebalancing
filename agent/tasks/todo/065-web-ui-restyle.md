---
title: Web UI restyle — control panel, playback, metrics; visible 2D/3D switch
paths: web/app/app.css, web/app/app.js, web/app/index.html, tests/test_web_app.py
done: pytest -q tests/test_web_app.py tests/test_web_e2e.py tests/test_web_multiview.py
priority: 10
---
## Context
Team lead: improve the look of the generation form, Play button, distance/metrics and so on; the 2D map must stay in the corner
**and** it must be possible to switch to full 2D. Measured at 1024x768: `#view-toggle` sits at (921,715,89,36) but
`elementFromPoint` there is the 3D CANVAS: `.view-pane` has z-index 1 and `#view-toggle` none, so the 2D/3D switch is hidden and
not clickable. The sidebar overflows sideways (scrollWidth 312, clientWidth 264) and shows a horizontal scrollbar.
Task 063c (parallel) owns view3d.js and city3d.js. No build step, no CDN, no new dependency.

## What to do
1. **2D/3D switch:** z-index above panes, windows and minimap; place it top-centre of `#stage` (the right side holds the camera
   windows, bottom-left the minimap), active state obvious. Add a small expand button on the minimap that opens full 2D.
2. **Playback:** a bar along the bottom of `#stage`, right of the minimap: large round play/pause button with an inline SVG icon
   (keep the accessible name "Play"/"Pause" as the button's text content for tests, visually hidden), slider, clock, time text, speed
   as compact buttons or select, reorder toggle. It must not cover the minimap or the windows.
3. **Metrics:** makespan, distance, replans, balanced as four cards with large tabular numbers and units; compare table
   with the best row highlighted, readable in dark mode.
4. **City and Algorithm forms:** grouped cards, labels above inputs, aligned grid, one primary button per group (Generate, Solve),
   secondary style for Compare all, visible hover, focus, disabled and busy states.
5. No horizontal scroll in the sidebar at 280-360 px; document never scrolls at 1024x768 and 1440x900; light and dark themes.
6. After Generate, clear the old timeline and metrics and show a hint "Press Solve": now the previous city stays on screen.
7. Keep every element id used by app.js and the e2e tests, and the keyboard shortcuts.

## Check
`tests/test_web_app.py`: `#view-toggle` z-index is greater than `.view-pane`; sidebar has `overflow-x: hidden` and inputs `min-width: 0`;
the Generate handler resets the timeline; all ids still present. If you have a browser, check with a **real pointer click**
(not element.click()) that 2D and 3D switch, and say so; otherwise say you could not.

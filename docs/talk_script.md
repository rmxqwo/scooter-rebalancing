# Defense talk: 9:30 plus a 30-second reserve

One speaker per role; timings include handovers. Role 5 turns the slides and keeps
time, Role 4 has the web app open before the talk starts. Numbers come from the
official seed-zero run (`results/metrics.json`) and the multi-seed report
(`results/tuning.md`).

Suggested speakers: Role 1 n.ionov, Role 2 p.iakovleva, Role 3 m.gerasimov,
Role 4 ma.akhmadullin, Role 5 e.bayazitov. Swap freely.

## Slide 1 — Title (Role 5, 00:00–00:20)

“Good morning. Our project is Smart Scooter Rebalancing: every night a few vans put
hundreds of scooters back where people will need them in the morning, even when
roads close on the way. Role 1 starts with the problem.”

## Slide 2 — Task and model (Role 1, 00:20–01:10)

“During the day scooters pile up in some districts and vanish from others. Green zones
have too many, red zones too few. Between ten in the evening and seven in the morning
we must fix that, and we minimise two things: when the last van finishes, and how far
all vans drive. The city is a weighted graph; the weight of a road is its travel time
in the current traffic slot. Vans start empty and carry at most ten scooters. We built
three benchmarks; the largest has one hundred junctions, five vans and three closures.”

Point at green, red, then the depot.

## Slide 3 — Responsibilities (Role 5, 01:10–01:35)

“I led the team: planned and distributed the tasks, reviewed and merged the results.
n.ionov worked on benchmarks and tools, p.iakovleva on experiments and the defence
materials, m.gerasimov on results and quality, ma.akhmadullin on 3D and the web interface.
The algorithm core is shared work of the team.”

## Slide 4 — Pipeline (Role 5, 01:35–02:10)

“The path from input to output has five steps: graph, travel matrix, allocation, route
sheets, simulation. This is a real route sheet: the zone, the exact road path, the time
of the leg, and the load after the stop. An independent validator replays every plan.
All twelve official plans pass. Role 2 explains how we find the roads.”

Follow one row with the pointer.

## Slide 5 — Shortest paths (Role 2, 02:10–02:55)

“Dijkstra is optimal but searches in every direction. A* adds a lower bound: the
straight line to the goal divided by the highest speed in the city. No path is shorter
than the straight line and no road is faster, so the bound never overestimates and A*
stays optimal. On hard it expands 41% fewer nodes with exactly the same path cost.
With landmarks we go even lower. Role 3 takes the allocation.”

## Slide 6 — Allocation algorithms (Role 3, 02:55–03:50)

“Greedy sends the first free van to the nearest useful zone: instant and always
feasible, but short-sighted. Simulated annealing changes the plan step by step and
sometimes accepts a worse one to leave a local optimum; we calibrate the temperature
and reheat when it is stuck. The genetic algorithm evolves the task order and the van
of each task; its decoder respects capacity, so every child is feasible. Hybrid runs the
genetic algorithm first and lets annealing polish the winner. We wrote everything ourselves.”

## Slide 7 — Benchmark results (Role 3, 03:50–04:35)

“This is the official run. On hard, Greedy needs 121.6 min and 216.7 km. The genetic
algorithm needs 86.2 min and 171.5 km: 29% less time and 21% less distance. On medium
Hybrid wins with 69.9 min, which is 27% faster than Greedy. On easy, Hybrid drives only
31.2 km, although SA has the shortest makespan, 48.4 min. A full search takes about one
second.”

## Slide 8 — Ten seeds and traffic (Role 5, 04:35–05:10)

“One lucky seed proves little, so we repeated every optimiser with ten seeds and the
same budgets. Hybrid is best on average on easy and medium. On hard, GA and Hybrid are
within the spread, and the official GA plan is the best of its ten runs. Traffic matters
too: at night the roads are free, but with evening multipliers the same city is much
slower. Role 4 closes a road.”

## Slide 9 — Replanning (Role 4, 05:10–05:40)

“When a road closes, only the vans that planned to use it react. A van finishes the
road it is on, then A* finds a detour to the same stop in under a millisecond. If there
is no way, it waits until a road opens. Greedy on hard grows to 124.6 min after its
detours; the GA plan replans once and still finishes on time. Now live.”

## Slide 10 — Live demo (Role 4, 05:40–07:40)

“This is the hard city with the GA plan. Five vans drive; the numbers on the cameras
are their loads. I pause and choose a road ahead of a van. Shift-click on the minimap:
the road is closed, the simulation answers with a new timeline, and you see the detour
and the entry in the log. The van keeps its load and its stops. I switch to the flat map,
where a plain click does the same. Finally Compare all runs the four algorithms on this
city, and at the end of the playback every zone is balanced.”

Follow `docs/demo_script.md`. If a step stalls for five seconds, go to the backup.

## Slide 11 — Pros & Cons (Role 1, 07:40–08:20)

“The strong side: a complete pipeline, proven shortest paths, plans checked by an
independent validator, and honest statistics. The weak side: the city and the demand are
synthetic, traffic is constant inside a slot, the allocation has no optimality bound, and
after a block we change the path but normally not the assignment.”

## Slide 12 — Future work (Role 2, 08:20–08:55)

“So the next steps follow from the cons: a min-cost-flow lower bound, A* with
time-dependent weights, handing stops over between vans after a block, real maps of
Innopolis or Kazan, demand learned from trips, and battery-aware tours.”

## Slide 13 — Repository and other teams (Role 5, 08:55–09:30)

“Everything is on GitHub. Our benchmarks are open to all teams: a documented JSON format,
a validator and a reference solver without dependencies, and a leaderboard. We did not use
functionality of other teams. Thank you, we are ready for your questions.”

## If something breaks

> Role 4 plays `results/3d/hard_ga.mp4` or `results/demo.gif`; the screenshots in
> `results/demo_scenario/` are the last resort. Role 5 keeps `results/presentation.pdf`
> open locally and watches the timer. Keep the final 30 seconds as reserve and run
> `scripts/preflight.py` on the defense laptop before going in.

# Defense talk: 9:30 plus a 30-second reserve

Replace role labels with real names before submission. Timings include handovers
and clicks. Role 5 opens the PDF and keeps time; Role 4 prepares the demo.
Figures use the official seed-zero Python 3.11+ run in `results/metrics.json`;
`results/tuning.md` shows the spread across seeds.

## Slide 1 — Smart Scooter Rebalancing (Role 5, 00:00–00:25)

“Our project moves shared scooters to where they will be needed next. We combine
route search, allocation and a simulation that responds to road closures. We will
show the model, compare feasible plans, and demonstrate a live disruption.
Role 1 will first explain the city and the demand.”

Point at the project title. Keep the introduction short.

## Slide 2 — Problem & model (Role 1, 00:25–01:10)

“Our city is an undirected weighted graph. A road's weight is travel time under
the selected traffic slot. Zones have current and target scooter counts; their
difference tells us where to collect and deliver. Vans start at the depot and
must respect their capacity after every stop. This is a synthetic benchmark,
designed to make algorithms comparable, rather than a forecast of a real city.
The map shows surplus and deficit zones. Role 5 will explain our responsibilities.”

Point at the zone colours and depot, then the capacity constraint.

## Slide 3 — Responsibilities (Role 5, 01:10–01:40)

“Role 1 owns the city and benchmark data. Role 2 owns shortest paths and
replanning. Role 3 owns allocation and optimisation. Role 4 owns the simulation
and demonstration. Role 5 owns validation, integration and presentation.
Our contribution report records Git authors and task commits; we will map these
authors to real names before submission. Role 3 will now show how we optimise.”

Point to each role. Do not invent an attribution for an absent team member.

## Slide 4 — Algorithms (Role 3, 01:40–02:35)

“We first build travel-time matrices and a feasible Greedy allocation. Simulated
annealing changes stop sequences and sometimes accepts a worse move to escape
a local optimum. The genetic algorithm searches over task orders and van
assignments; its decoder repairs the plan to keep transfers feasible. Both use
distance plus a weighted makespan objective. Neither guarantees a globally
optimal allocation. An independent validator checks capacity and zone balance.
The convergence picture shows improvement during search. Now look at the results.”

Point at the optimiser names and convergence curves, without claiming a proof
of optimality for the allocation.

## Slide 5 — Benchmark results (Role 3, 02:35–03:25)

“Makespan is the time when the last van finishes. Distance is summed over all
vans. On hard, the official seed-zero GA plan takes 86.2 min and travels 171.5 km;
Greedy takes 121.6 min and travels 216.7 km. GA is not the winner everywhere:
on easy, SA finishes in 48.4 min. These are official seeded runs, not averages.
The multi-seed tuning report shows a spread and uses a smaller search budget,
so it measures a different experiment. Role 5 will summarise the relative gains.”

Point at hard's GA and Greedy rows, then easy's SA row.

## Slide 6 — Change from Greedy (Role 5, 03:25–04:00)

“For hard, the official GA plan reduces makespan by about 29% and distance by
about 21% relative to Greedy. The comparison uses the same benchmark and the
same feasibility rules. These are static plan metrics, before road closures;
the simulation reports disruption effects separately. Search runtime is also a
separate measurement. Role 2 will now explain why route search is reliable.”

Point at the two hard improvement cells and their baseline.

## Slide 7 — A* vs Dijkstra (Role 2, 04:00–04:50)

“Dijkstra is our reference for shortest travel time. A* adds straight-line
distance divided by a maximum speed as a lower bound. A road cannot be shorter
than that straight line or faster than this bound, so the estimate does not
overestimate the remaining cost. On hard, A* expands about 41% fewer nodes than
Dijkstra on the sampled pairs, with the same optimal route cost. This does not
prove the scooter allocation optimal. Role 4 will now close a road in the demo.”

Point at the expanded-node columns and the route-cost agreement.

## Slide 8 — Live demo (Role 4, 04:50–06:50)

“This is hard with a GA plan. The clock and load labels show the simulation
state. We advance to around the rehearsed checkpoint, pause, and select a road
ahead of a driving van. The red road is closed. The log records replanning;
the old path is grey and the new path is highlighted. A van already on a road
finishes that segment before following the detour.

“Now I press G. This starts a fresh Greedy simulation, resetting the clock and
the manual closure; it does not continue the previous GA state. We increase
playback speed and show completion and balanced zones. The table, rather than
these partial live runs, is our numerical comparison. Role 1 will discuss limits.”

Follow `docs/demo_script.md`: first 20 seconds introduce the map; next 20 advance
and pause; next 40 close the road and show the highlight; final 40 switch to
Greedy and finish. If a step stalls, use the backup immediately.

## Slide 9 — Pros & Cons (Role 1, 06:50–07:40)

“The prototype works end to end, with a shared benchmark format and explicit
feasibility checks. Our search and optimisers are implemented in the repository.
However, demand and roads are synthetic, and traffic stays constant within a
slot. SA and GA depend on their budgets and seeds; reproducibility also needs
a recorded environment. Optional stop reordering exists, but the official runs
do not establish a consistent gain. Passing these benchmarks is evidence about
this model, not a claim about real deployment. Role 2 will describe next steps.”

Point at one strength and the limitations, rather than reading every bullet.

## Slide 10 — Future Work (Role 2, 07:40–08:30)

“We would first test real road graphs and demand data, then add traffic that
changes during a route. For allocation, we would compare against formulations
with quality bounds and evaluate seed sensitivity under a fixed budget.
The existing Hybrid optimiser, ALT landmarks and optional stop reordering are
starting points for further experiments. A browser viewer can reuse exported
simulation frames; live control would also require isolated server sessions.
We would measure quality, latency and failure recovery. Role 5 will show how to reproduce our work.”

Distinguish existing components from the proposed deployment and experiments.

## Slide 11 — Repository (Role 5, 08:30–09:00)

“The repository contains the benchmark schema, source code, tests and scripts
that produce the result tables. The README explains installation and the
solve, check and simulate commands. Other teams can also run the standalone
standard-library example and validate their plans against the same scenarios.
This link is the source of the artefacts we have shown.”

Point at https://github.com/rmxqwo/scooter-rebalancing and keep it visible.

## Slide 12 — Other teams' work (Role 5, 09:00–09:30)

“We have prepared a shared benchmark and a submission format for other teams.
We do not claim external adoption or a comparison that we have not verified.
Before submission, we will name any actual external benchmark or contribution
we used and identify it in the repository. Thank you. We are ready for questions,
and each member can explain their own part.”

If verified external work is added, replace the attribution before rehearsing.

## If something breaks

> Role 4 shows `results/demo.gif`, then `results/demo_scenario/` screenshots if
> needed. Role 5 keeps `results/presentation.pdf` open locally and watches the
> timer; if the PDF fails, use pre-opened slide images. Role 2 explains the detour;
> Role 3 answers plan-quality questions. Role 1 explains the recording.
> Keep the final 30 seconds as reserve. Before presenting, run
> `scripts/preflight.py` and verify the backups on the defense laptop.

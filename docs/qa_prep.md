# Defense Q&A

Use these short answers after the talk. The benchmark figures refer to the
recorded seed-0 runs. Check the multi-seed tuning report before generalizing
from a single run. [Benchmark summary](../results/summary.md) · [Tuning results](../results/tuning.md)

## Role 1

**Q1. Why model the city as a weighted graph?**

Nodes represent intersections or service zones, and roads carry distance and base travel time. `city.City` uses the traffic multiplier for the current slot to calculate travel time, so the fastest route can differ from the shortest route in distance.

**Q2. How do you know the target does not create scooters?**

`demand.compute_targets` divides the existing scooter total in proportion to the demand weights. The largest-remainder procedure allocates the leftover units to the biggest fractional remainders, preserving the total exactly.

**Q3. Why do the night and morning slots differ?**

The night slot controls travel times during the work, while the morning slot defines where scooters should be ready. `scenario.Scenario` stores the driving slot and the target slot separately so the van can plan for future demand using present traffic.

**Q4. How do you check that the synthetic city is plausible?**

The benchmark realism tests check that residential zones are farther from the center on average, center roads are slower than arterials, and morning targets favor hubs and universities. `io.load_benchmark` loads the exported fixtures so the checks run on the data other teams actually receive.

**Q5. How can another team use the benchmarks?**

The JSON files contain the network, traffic, zones, vans, and events, so teams can solve them in their own software. `io.load_benchmark` reads the same public format, and the standalone benchmark validator checks the graph, demand totals, and scheduled closures. [Benchmark format](benchmark_format.md)

## Role 2

**Q1. Why is your A* heuristic admissible?**

`pathfinding.astar` divides straight-line distance by an upper bound on road speed. Every possible path is at least as long as that straight line and no road is traversed above the speed bound, so the estimate never exceeds the remaining travel time.

**Q2. What did A* gain over Dijkstra?**

The recorded hard benchmark shows 41% fewer expanded nodes with the same optimal travel cost. `pathfinding.astar` uses a goal-directed priority, so it can spend less search effort on parts of the graph away from the destination.

**Q3. Why compute a travel matrix before allocation?**

`pathfinding.scenario_matrix` computes routes among the depot, van starts, and service zones. The optimizers can score many stop orders using those lookups, and the simulator recomputes routes when closures change the graph.

**Q4. What happens if a block disconnects a destination?**

`simulation.Simulation` preserves progress on a road the van has already entered and searches from the next usable node. If the destination remains unreachable, the van waits at the last reachable junction, never services the stop remotely, and continues when a road reopens; the unfinished run is visible in the simulation result.

**Q5. What does ALT add?**

`landmarks.alt_astar` uses precomputed distances to selected landmarks to bound the remaining travel time by the triangle inequality. The table costs time and memory to build, but it can cut node expansions when many routes are queried on the same road network.

## Role 3

**Q1. How do you keep a van within capacity?**

`allocation.greedy_allocate` limits a pickup to free space and available surplus, and limits a drop to the load and remaining deficit. `metrics.validate` independently replays the load after every stop and rejects an out-of-bounds plan.

**Q2. Why can simulated annealing visit infeasible plans?**

`optimizer.objective` penalizes capacity and flow violations, so they raise the search cost. `optimizer.simulated_annealing` tracks the best feasible plan for its output while allowing the search to explore other neighborhoods.

**Q3. How do you select the starting temperature?**

`optimizer.initial_temperature` estimates an uphill cost from sampled feasible moves and chooses a starting temperature using a target acceptance probability. `optimizer.simulated_annealing` then cools geometrically and can reheat if the search stalls.

**Q4. Which optimiser is the best?**

It depends on the case. In the official run Hybrid wins on easy and medium, and GA wins hard with 86.2 min against 99.2 min for SA. Over ten seeds Hybrid is best on average on easy and medium, while `optimizer.genetic_algorithm` and `optimizer.hybrid` are within each other's spread on hard, so we do not claim a single winner.

**Q5. Why combine GA and SA?**

`optimizer.hybrid` uses GA to find a candidate and starts SA from that plan to refine it. It returns the better feasible candidate under the same objective, with extra runtime for the second search.

## Role 4

**Q1. Does the frame rate change the simulation's answer?**

`simulation.Simulation` processes driving, service, and scheduled events within each simulation step. The display samples that state for animation, and the tests compare a no-event run with the planned makespan.

**Q2. What does clicking a road demonstrate?**

A click on a road in 2D, or Shift+click on the minimap in 3D, calls `simulation.Simulation` to toggle a closure and recompute affected paths. The map highlights the old and new paths, and the event log shows which van replanned.

**Q3. Why does stop reordering rarely fire?**

`simulation.Simulation` only applies a reorder after a relevant closure when its local search finds a strictly shorter feasible order. The official runs recorded zero reorders, while separate experiments can trigger them under different blocks and visit orders.

**Q4. Can a reorder make the final result worse?**

Yes, a shorter remaining route on the current graph can become less useful after another closure. `simulation.Simulation` therefore keeps reordering optional and reports the full run so we can compare path-only and reorder-enabled policies.

**Q5. What is the backup if the live demo fails?**

The backup GIF and rehearsal screenshots show the same traffic and road-closure behavior. `simulation.Simulation` drives both the live application and the offline export, so the recording follows the same vehicle and zone rules.

## Role 5

**Q1. How do you define makespan and total distance?**

`metrics.evaluate` takes the latest van finish time as makespan and sums the distance traveled by the fleet. Travel time includes service at stops, and the depot-return variant adds the final return leg for active vans.

**Q2. Why is simulated makespan sometimes higher than planned makespan?**

`metrics.evaluate` scores the plan using the original travel matrix, while `simulation.Simulation` applies road closures in time order. For the recorded hard Greedy run, the simulator reported 124.6 min compared with 121.6 min planned.

**Q3. What conditions does the validator enforce?**

`metrics.validate` checks the number of routes, zone IDs, pickup and drop direction, load bounds, and whether the plan closes every zone's imbalance. A plan must pass those checks before we describe it as feasible.

**Q4. How do route sheets relate to the stop lists?**

`routing.route_sheets` expands each consecutive pair of stops into its fastest road path. It records arrival and service times, distance, and the load after each stop so the dispatcher can follow the planned route.

**Q5. How can we reproduce and check a submitted plan?**

The command-line workflow is solve, check, then simulate on the same benchmark JSON. `cli.main` saves the solver output, invokes the validator for the check step, and can replay scheduled closures to verify the plan under events.

## General

**Q1. How much improvement did you demonstrate on the hardest benchmark?**

The recorded seed-0 comparison shows GA shortening the planned makespan from 121.6 min to 86.2 min and distance from 216.7 km to 171.5 km versus Greedy. These are outputs of `metrics.evaluate` for the official run. The tuning report repeats every optimiser with ten seeds and the same budgets; the official GA plan is the best of its ten.

**Q2. How would you scale the approach to a thousand scooters?**

I would benchmark larger scenarios, group nearby zones for initial assignment, and limit how often an optimizer can rescore candidates. `pathfinding.scenario_matrix` and `optimizer.genetic_algorithm` are starting points for profiling because they build repeated routes and score a population.

**Q3. What is the biggest limit on real-world use?**

The benchmarks use a synthetic map and hand-set demand and traffic weights. I would replace those inputs with a real street graph and observed trips, while keeping the conservation checks from `demand.compute_targets`.

**Q4. Is the entire solution optimal?**

`pathfinding.astar` finds an optimal route for one leg on the current road graph. `optimizer.genetic_algorithm` and simulated annealing are heuristics for assigning and ordering all stops, so their best feasible plan has no global optimality guarantee.

**Q5. What would change if demand or traffic changed during the shift?**

The current model selects fixed traffic multipliers for one driving slot and a target demand for the end of the shift. I would extend `city.City` with time-dependent road costs and recompute the remaining demand when updated forecasts arrive.

**Q6. What did you take from another team, and is the comparison fair?**

We ran their benchmarks-v2 set and their evaluator; none of their code is in our solution. `optimizer.hybrid` and the other optimisers are unchanged, every method submits explicit road paths, and all 1000 cases are complete. Their greedy is a simple baseline with no optimality guarantee, so we report an improvement over it, and the closures come from the input file, so the set does not independently prove online replanning. [External results](../results/benchmarks_v2/summary.md)

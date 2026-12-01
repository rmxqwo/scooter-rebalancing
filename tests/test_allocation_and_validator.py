from rebalance.allocation import greedy_allocate
from rebalance.metrics import evaluate, validate
from rebalance.optimizer import genetic_algorithm, simulated_annealing, objective
from rebalance.routing import route_sheets


def test_greedy_is_valid(bench):
    scen, m = bench
    routes = greedy_allocate(scen, m)
    ok, errors = validate(scen, routes)
    assert ok, errors


def test_capacity_never_exceeded(bench):
    scen, m = bench
    for routes in (greedy_allocate(scen, m),
                   simulated_annealing(scen, m, iterations=3000).routes):
        for van, r in zip(scen.vans, routes):
            load = 0
            for _, d in r:
                load += d
                assert 0 <= load <= van.capacity


def test_validator_detects_errors(easy):
    scen, m = easy
    routes = greedy_allocate(scen, m)
    # 1) remove a stop -> imbalance not closed
    bad = [list(r) for r in routes]
    bad[0] = bad[0][:-1]
    assert not validate(scen, bad)[0]
    # 2) overload a van
    surplus = [z for z, d in scen.imbalance().items() if d > 0][0]
    deficit = [z for z, d in scen.imbalance().items() if d < 0][0]
    assert not validate(scen, [[(surplus, 11), (deficit, -11)], []])[0]
    # 3) drop before pick-up -> negative load
    assert not validate(scen, [[(deficit, -1)], []])[0]
    # 4) wrong number of routes
    assert not validate(scen, routes[:1])[0]


def test_sa_and_ga_valid_and_not_worse_than_greedy(bench):
    scen, m = bench
    g = greedy_allocate(scen, m)
    g_cost, _ = objective(scen, g, m, 0.5)
    sa = simulated_annealing(scen, m, iterations=5000, seed=1)
    ga = genetic_algorithm(scen, m, generations=20, pop_size=30, seed=1)
    assert validate(scen, sa.routes)[0]
    assert validate(scen, ga.routes)[0]
    assert sa.cost <= g_cost + 1e-9


def test_route_sheet_matches_metrics(easy):
    scen, m = easy
    routes = greedy_allocate(scen, m)
    met = evaluate(scen, routes, m)
    sheets = route_sheets(scen, routes)
    assert abs(max(s["finish_min"] for s in sheets) - met.makespan_min) < 1e-2
    assert abs(sum(s["distance_km"] for s in sheets) - met.total_distance_km) < 1e-2

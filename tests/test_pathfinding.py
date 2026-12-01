import itertools
import math

from rebalance.pathfinding import astar, dijkstra, dijkstra_all


def test_astar_equals_dijkstra_cost(bench):
    scen, _ = bench
    city = scen.city
    nodes = list(city.nodes)[::3]
    for s, t in itertools.combinations(nodes, 2):
        a, d = astar(city, s, t), dijkstra(city, s, t)
        assert math.isclose(a.time_min, d.time_min, abs_tol=1e-9)
        assert a.expanded <= d.expanded


def test_heuristic_is_admissible(easy):
    scen, _ = easy
    city = scen.city
    v_max = city.max_speed_km_per_min()
    for goal in list(city.nodes)[:10]:
        true_cost, _ = dijkstra_all(city, goal)   # undirected -> cost to goal
        for n, c in true_cost.items():
            assert city.euclid_km(n, goal) / v_max <= c + 1e-9


def test_blocked_edge_is_avoided(easy):
    scen, _ = easy
    city = scen.city.copy()
    nodes = list(city.nodes)
    s, t = nodes[0], nodes[-1]
    before = astar(city, s, t)
    u, v = before.path[1], before.path[2]
    city.block(u, v)
    after = astar(city, s, t)
    assert after.found
    pairs = {frozenset(p) for p in zip(after.path, after.path[1:])}
    assert frozenset((u, v)) not in pairs
    assert after.time_min >= before.time_min


def test_no_path_when_isolated(easy):
    scen, _ = easy
    city = scen.city.copy()
    target = list(city.nodes)[-1]
    for nb in list(city.adj[target]):
        city.block(target, nb)
    assert not astar(city, list(city.nodes)[0], target).found

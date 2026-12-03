from rebalance.allocation import greedy_allocate
from rebalance.city import City, edge_key
from rebalance.demand import Zone
from rebalance.metrics import evaluate
from rebalance.scenario import Scenario, Van
from rebalance.simulation import Simulation


def test_simulation_without_blocks_matches_plan(bench):
    scen, m = bench
    routes = greedy_allocate(scen, m)
    res = Simulation(scen, routes, apply_events=False).run(dt=0.7)
    met = evaluate(scen, routes, m)
    assert res.balanced and res.all_done
    assert abs(res.makespan_min - met.makespan_min) < 1e-6
    assert abs(res.total_distance_km - met.total_distance_km) < 1e-6


def test_benchmark_events_trigger_replanning(bench):
    scen, m = bench
    routes = greedy_allocate(scen, m)
    res = Simulation(scen, routes).run()
    assert res.balanced and res.all_done
    assert len(res.replans) >= len(scen.events)   # events were generated to hit greedy
    for r in res.replans:
        assert r.ok
        pairs = {edge_key(a, b) for a, b in zip(r.new_path[1:], r.new_path[2:])}
        assert r.edge not in pairs


def test_manual_block_replans_driving_van(easy):
    scen, m = easy
    routes = greedy_allocate(scen, m)
    sim = Simulation(scen, routes, apply_events=False)
    sim.step(0.01)
    van = next(a for a in sim.vans if a.state == "driving" and len(a.path) >= 3)
    u, v = van.path[1], van.path[2]
    recs = sim.block_edge(u, v)
    if sim.city.is_connected(ignore_blocked=True):
        assert any(r.van == van.idx and r.ok for r in recs)
        assert edge_key(u, v) not in {edge_key(a, b) for a, b in zip(van.path[1:], van.path[2:])}
    res = sim.run()
    assert res.balanced


def test_simulation_does_not_mutate_input(easy):
    scen, m = easy
    before = {z.node: z.scooters for z in scen.zones.values()}
    Simulation(scen, greedy_allocate(scen, m)).run()
    assert before == {z.node: z.scooters for z in scen.zones.values()}
    assert not scen.city.blocked_edges()


def test_unreachable_stop_is_never_serviced_and_van_recovers():
    """A block that cuts off the destination must leave the van waiting, not working remotely."""
    city = City()
    for i in range(4):
        city.add_node(i, i, 0)
    for i in range(3):
        city.add_edge(i, i + 1, 1, 2, "residential")
    zones = {3: Zone(3, "mall", 5, 0), 0: Zone(0, "park", 0, 5)}
    scen = Scenario("line", city, zones, 0, [Van(0, 0)])
    sim = Simulation(scen, [[(3, 5), (0, -5)]], apply_events=False)
    sim.step(1.0)                     # the van is in the middle of road 0-1
    sim.block_edge(2, 3)
    for _ in range(40):
        sim.step(0.5)
    assert sim.vans[0].state == "stuck" and sim.vans[0].load == 0
    assert sim.zones[3].scooters == 5
    sim.unblock_edge(2, 3)
    res = sim.run()
    assert res.all_done and res.balanced and sim.zones[0].scooters == 5

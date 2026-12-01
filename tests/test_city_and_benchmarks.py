from rebalance.demand import largest_remainder
from rebalance.generator import generate_scenario


def test_largest_remainder_exact_sum():
    for total in (0, 1, 7, 150, 199):
        out = largest_remainder([0.3, 1.7, 2.0, 0.01], total)
        assert sum(out) == total and min(out) >= 0


def test_benchmark_is_consistent(bench):
    scen, _ = bench
    assert scen.city.is_connected()
    assert sum(z.target for z in scen.zones.values()) == scen.total_scooters
    assert sum(scen.imbalance().values()) == 0
    assert all(v.initial_load == 0 and v.capacity == 10 for v in scen.vans)
    for e in scen.city.edges.values():   # roads never shorter than a straight line
        assert e.length_km >= scen.city.euclid_km(e.u, e.v) - 1e-3


def test_blocks_keep_city_connected(bench):
    scen, _ = bench
    city = scen.city.copy()
    for ev in scen.events:
        city.block(ev.u, ev.v)
    assert city.is_connected(ignore_blocked=True)


def test_generator_is_deterministic():
    a = generate_scenario("x", 5, 5, 10, 2, 100, seed=5, n_block_events=1).to_dict()
    b = generate_scenario("x", 5, 5, 10, 2, 100, seed=5, n_block_events=1).to_dict()
    assert a == b

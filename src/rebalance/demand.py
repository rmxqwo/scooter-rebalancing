"""Demand model: zone types, target scooter counts per slot, imbalance.

The target of a zone in a slot is proportional to the demand weight of its
type in that slot. Targets are rounded with the *largest remainder* method so
that the sum of targets equals the total number of scooters exactly
(scooters never appear or disappear).

    imbalance(zone) = current - target
        > 0  -> surplus  (van must PICK UP)
        < 0  -> deficit  (van must DROP OFF)
    sum of all imbalances == 0
"""
from __future__ import annotations

from dataclasses import dataclass

ZONE_TYPES = ("residential", "transport_hub", "university", "business",
              "mall", "park", "nightlife")

# Relative demand of each zone type in each slot (bigger = more scooters needed).
DEMAND_WEIGHTS: dict[str, dict[str, float]] = {
    # 7-10: people leave home for hubs / universities
    "morning": {"residential": 1.0, "transport_hub": 3.0, "university": 3.0,
                "business": 2.0, "mall": 0.3, "park": 0.3, "nightlife": 0.2},
    # 10-17: centre, offices, malls, parks
    "daytime": {"residential": 0.6, "transport_hub": 1.2, "university": 1.5,
                "business": 2.5, "mall": 2.5, "park": 2.0, "nightlife": 0.8},
    # 17-22: back home, bars, parks
    "evening": {"residential": 3.0, "transport_hub": 1.0, "university": 0.5,
                "business": 0.5, "mall": 1.5, "park": 1.5, "nightlife": 2.5},
    # 22-7: scooters rest mostly near homes
    "night": {"residential": 3.0, "transport_hub": 0.5, "university": 0.3,
              "business": 0.3, "mall": 0.3, "park": 0.5, "nightlife": 1.5},
}


@dataclass
class Zone:
    node: int          # graph node id where the zone is located
    type: str          # one of ZONE_TYPES
    scooters: int      # current number of scooters
    target: int = 0    # desired number at the start of the next slot

    @property
    def imbalance(self) -> int:
        return self.scooters - self.target


def largest_remainder(weights: list[float], total: int) -> list[int]:
    """Split integer `total` proportionally to `weights` (sum is exact)."""
    s = sum(weights)
    if s <= 0:
        raise ValueError("weights must have a positive sum")
    raw = [w / s * total for w in weights]
    out = [int(r) for r in raw]
    rest = total - sum(out)
    order = sorted(range(len(raw)), key=lambda i: (raw[i] - out[i], -i), reverse=True)
    for i in order[:rest]:
        out[i] += 1
    return out


def compute_targets(zones: list[Zone], slot: str, total: int | None = None,
                    weights: dict[str, dict[str, float]] | None = None) -> list[int]:
    """Target scooter count for each zone in `slot` (sum == total)."""
    weights = weights or DEMAND_WEIGHTS
    if total is None:
        total = sum(z.scooters for z in zones)
    return largest_remainder([weights[slot][z.type] for z in zones], total)


def imbalances(zones: dict[int, Zone] | list[Zone]) -> dict[int, int]:
    """Non-zero imbalances {node: current - target}."""
    it = zones.values() if isinstance(zones, dict) else zones
    return {z.node: z.imbalance for z in it if z.imbalance != 0}

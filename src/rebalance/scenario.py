"""Scenario = one complete benchmark instance (shared interface, keep stable).

A scenario contains everything needed to solve and simulate a problem:
city graph, zones (current + target), vans, parameters and road-block events.

Solution format used everywhere in the project
----------------------------------------------
    Routes = list[list[Stop]]          # routes[i] belongs to scenario.vans[i]
    Stop   = tuple[int, int]           # (zone_node, delta)
        delta > 0  -> van picks up `delta` scooters at that zone
        delta < 0  -> van drops off `-delta` scooters at that zone
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field

from .city import City
from .demand import Zone, imbalances

Stop = tuple[int, int]
Routes = list[list[Stop]]


@dataclass
class Van:
    id: int
    start_node: int
    capacity: int = 10
    initial_load: int = 0


@dataclass
class RoadEvent:
    """A road-block (or unblock) event that happens during the simulation."""
    time_min: float
    u: int
    v: int
    type: str = "block_edge"   # "block_edge" | "unblock_edge"


@dataclass
class Scenario:
    name: str
    city: City
    zones: dict[int, Zone]            # node id -> Zone
    depot: int
    vans: list[Van]
    slot: str = "night"               # slot in which the vans drive (traffic)
    target_slot: str = "morning"      # slot whose demand defines the targets
    service_time_per_scooter_min: float = 0.5
    return_to_depot: bool = False
    slot_window_min: float = 540.0    # time available before next slot (22-7 = 9h)
    events: list[RoadEvent] = field(default_factory=list)
    description: str = ""
    seed: int | None = None

    @property
    def total_scooters(self) -> int:
        return sum(z.scooters for z in self.zones.values())

    def imbalance(self) -> dict[int, int]:
        """{zone_node: current - target} for unbalanced zones."""
        return imbalances(self.zones)

    def copy(self) -> "Scenario":
        return copy.deepcopy(self)

    # ------------------------------------------------------------ serialise
    def to_dict(self) -> dict:
        d = {
            "format_version": "1.0",
            "name": self.name,
            "description": self.description,
            "seed": self.seed,
            "slot": self.slot,
            "target_slot": self.target_slot,
            "params": {
                "service_time_per_scooter_min": self.service_time_per_scooter_min,
                "return_to_depot": self.return_to_depot,
                "slot_window_min": self.slot_window_min,
            },
            "depot": self.depot,
            "vans": [{"id": v.id, "start_node": v.start_node, "capacity": v.capacity,
                      "initial_load": v.initial_load} for v in self.vans],
            "zones": [{"node": z.node, "type": z.type, "scooters": z.scooters,
                       "target": z.target} for z in self.zones.values()],
            "events": [{"type": e.type, "time_min": e.time_min, "u": e.u, "v": e.v}
                       for e in self.events],
        }
        d.update(self.city.to_dict())
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Scenario":
        slot = d.get("slot", "night")
        city = City.from_dict(d, slot=slot)
        p = d.get("params", {})
        zones = {int(z["node"]): Zone(int(z["node"]), z["type"], int(z["scooters"]),
                                      int(z["target"])) for z in d["zones"]}
        vans = [Van(int(v["id"]), int(v["start_node"]), int(v.get("capacity", 10)),
                    int(v.get("initial_load", 0))) for v in d["vans"]]
        events = [RoadEvent(float(e["time_min"]), int(e["u"]), int(e["v"]),
                            e.get("type", "block_edge")) for e in d.get("events", [])]
        return cls(
            name=d.get("name", "unnamed"), city=city, zones=zones,
            depot=int(d["depot"]), vans=vans, slot=slot,
            target_slot=d.get("target_slot", "morning"),
            service_time_per_scooter_min=float(p.get("service_time_per_scooter_min", 0.5)),
            return_to_depot=bool(p.get("return_to_depot", False)),
            slot_window_min=float(p.get("slot_window_min", 540.0)),
            events=events, description=d.get("description", ""), seed=d.get("seed"),
        )

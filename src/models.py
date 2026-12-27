"""Data models and JSON scenario loader for Warehouse Robot Simulation."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

Coord = Tuple[int, int]


@dataclass
class Scenario:
    scenario_id: str
    title: str
    description: str
    width: int
    height: int
    robot_capacity: int
    start: Coord
    goal: Coord
    obstacles: List[Coord]
    items: List[Coord]
    expected_reachable: bool = True

    @property
    def obstacle_set(self) -> set[Coord]:
        return set(self.obstacles)

    def in_bounds(self, pos: Coord) -> bool:
        x, y = pos
        return 0 <= x < self.width and 0 <= y < self.height

    def is_walkable(self, pos: Coord) -> bool:
        return self.in_bounds(pos) and pos not in self.obstacle_set

    def to_dict(self) -> Dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "title": self.title,
            "description": self.description,
            "width": self.width,
            "height": self.height,
            "robot_capacity": self.robot_capacity,
            "start": list(self.start),
            "goal": list(self.goal),
            "obstacles": [list(o) for o in self.obstacles],
            "items": [list(i) for i in self.items],
            "expected_reachable": self.expected_reachable,
        }


@dataclass
class TripResult:
    trip_index: int
    item: Coord
    start_pos: Coord
    goal_pos: Coord
    reachable: bool
    path_cost: int
    manhattan_round_trip: int
    detour_ratio: Optional[float]
    nodes_expanded: int
    runtime_ms: float
    path_to_item: List[Coord] = field(default_factory=list)
    path_to_goal: List[Coord] = field(default_factory=list)
    explored_cells: List[Coord] = field(default_factory=list)

    def to_dict(self, include_paths: bool = True) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "trip_index": self.trip_index,
            "item": list(self.item),
            "start_pos": list(self.start_pos),
            "goal_pos": list(self.goal_pos),
            "reachable": self.reachable,
            "path_cost": self.path_cost,
            "manhattan_round_trip": self.manhattan_round_trip,
            "detour_ratio": round(self.detour_ratio, 3) if self.detour_ratio is not None else None,
            "nodes_expanded": self.nodes_expanded,
            "runtime_ms": round(self.runtime_ms, 4),
        }
        if include_paths:
            data["path_to_item"] = [list(p) for p in self.path_to_item]
            data["path_to_goal"] = [list(p) for p in self.path_to_goal]
            data["explored_cells"] = [list(p) for p in self.explored_cells]
        return data


@dataclass
class SimulationResult:
    scenario_id: str
    title: str
    algorithm: str
    expected_reachable: bool
    all_reachable: bool
    passed: bool
    total_items: int
    reachable_items: int
    unreachable_items: int
    total_path_cost: int
    total_nodes_expanded: int
    total_runtime_ms: float
    avg_detour_ratio: Optional[float]
    max_detour_ratio: Optional[float]
    trips: List[TripResult]

    def to_dict(self, include_paths: bool = True) -> Dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "title": self.title,
            "algorithm": self.algorithm,
            "expected_reachable": self.expected_reachable,
            "all_reachable": self.all_reachable,
            "passed": self.passed,
            "total_items": self.total_items,
            "reachable_items": self.reachable_items,
            "unreachable_items": self.unreachable_items,
            "total_path_cost": self.total_path_cost,
            "total_nodes_expanded": self.total_nodes_expanded,
            "total_runtime_ms": round(self.total_runtime_ms, 4),
            "avg_detour_ratio": round(self.avg_detour_ratio, 3) if self.avg_detour_ratio is not None else None,
            "max_detour_ratio": round(self.max_detour_ratio, 3) if self.max_detour_ratio is not None else None,
            "trips": [t.to_dict(include_paths=include_paths) for t in self.trips],
        }


def load_scenario(path: Path) -> Scenario:
    with path.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    return Scenario(
        scenario_id=raw["scenario_id"],
        title=raw.get("title", raw["scenario_id"]),
        description=raw.get("description", ""),
        width=int(raw["width"]),
        height=int(raw["height"]),
        robot_capacity=int(raw.get("robot_capacity", 1)),
        start=(int(raw["start"][0]), int(raw["start"][1])),
        goal=(int(raw["goal"][0]), int(raw["goal"][1])),
        obstacles=[(int(o[0]), int(o[1])) for o in raw.get("obstacles", [])],
        items=[(int(i[0]), int(i[1])) for i in raw.get("items", [])],
        expected_reachable=bool(raw.get("expected_reachable", True)),
    )


def load_all_scenarios(scenarios_dir: Path) -> List[Scenario]:
    files = sorted(scenarios_dir.glob("*.json"))
    return [load_scenario(p) for p in files]

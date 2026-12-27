"""Core AI search algorithms: Sequential Single-Item A* and UCS."""

from __future__ import annotations

import heapq
import time
from typing import Dict, List, Optional, Set, Tuple

from .models import Coord, Scenario, SimulationResult, TripResult

# State per trip: ((x, y), carrying_item: bool)
State = Tuple[Coord, bool]

# 4-directional orthogonal movements (cost = 1)
DIRECTIONS: List[Coord] = [(0, -1), (0, 1), (-1, 0), (1, 0)]


def manhattan(p: Coord, q: Coord) -> int:
    """Manhattan distance between two 2D grid coordinates."""
    return abs(p[0] - q[0]) + abs(p[1] - q[1])


def heuristic(pos: Coord, carrying: bool, item: Coord, goal: Coord) -> int:
    """
    Admissible heuristic h(s_k) for single-carry trip:
      - If carrying == False: d_M(pos, item) + d_M(item, goal)
      - If carrying == True : d_M(pos, goal)
    """
    if not carrying:
        return manhattan(pos, item) + manhattan(item, goal)
    return manhattan(pos, goal)


def _reconstruct_split_paths(
    came_from: Dict[State, Optional[State]],
    goal_state: State,
) -> Tuple[List[Coord], List[Coord]]:
    """Reconstruct outbound (to item) and return (to goal) coordinate lists."""
    states: List[State] = []
    cur: Optional[State] = goal_state
    while cur is not None:
        states.append(cur)
        cur = came_from[cur]
    states.reverse()

    path_to_item: List[Coord] = []
    path_to_goal: List[Coord] = []
    for pos, carrying in states:
        if not carrying:
            path_to_item.append(pos)
        else:
            path_to_goal.append(pos)

    # Ensure continuity at pickup point if robot started on item
    if not path_to_item and path_to_goal:
        path_to_item.append(path_to_goal[0])

    return path_to_item, path_to_goal


def _neighbors(scenario: Scenario, state: State, item: Coord) -> List[Tuple[State, int]]:
    """Generate valid transitions (next_state, step_cost) from current state."""
    pos, carrying = state
    result: List[Tuple[State, int]] = []

    # Action: Ambil_Barang() (cost = 0)
    if not carrying and pos == item:
        result.append(((pos, True), 0))

    # Action: Bergerak(Atas/Bawah/Kiri/Kanan) (cost = 1)
    x, y = pos
    for dx, dy in DIRECTIONS:
        nxt = (x + dx, y + dy)
        if scenario.is_walkable(nxt):
            result.append(((nxt, carrying), 1))

    return result


def solve_single_trip(
    scenario: Scenario,
    start_pos: Coord,
    item: Coord,
    trip_index: int,
    algorithm: str = "astar",
) -> TripResult:
    """
    Solve one single-carry trip: start_pos -> pick item -> deliver to scenario.goal.
    Supported algorithms: 'astar', 'ucs'.
    """
    algo = algorithm.lower()
    if algo not in {"astar", "ucs"}:
        raise ValueError(f"Unsupported algorithm: {algorithm}")

    t0 = time.perf_counter()
    manhattan_rt = manhattan(start_pos, item) + manhattan(item, scenario.goal)

    if not scenario.is_walkable(start_pos) or not scenario.is_walkable(item) or not scenario.is_walkable(scenario.goal):
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return TripResult(
            trip_index=trip_index,
            item=item,
            start_pos=start_pos,
            goal_pos=scenario.goal,
            reachable=False,
            path_cost=0,
            manhattan_round_trip=manhattan_rt,
            detour_ratio=None,
            nodes_expanded=0,
            runtime_ms=elapsed_ms,
        )

    start_state: State = (start_pos, False)
    goal_state: State = (scenario.goal, True)

    came_from: Dict[State, Optional[State]] = {start_state: None}
    g_score: Dict[State, int] = {start_state: 0}
    explored_order: List[Coord] = []
    explored_coords_seen: Set[Coord] = set()
    nodes_expanded = 0
    found = False

    # Priority queue for A* (f = g + h) and UCS (f = g)
    counter = 0
    h0 = heuristic(start_pos, False, item, scenario.goal) if algo == "astar" else 0
    # Tie-break by lower h (prefer closer to goal), then counter
    frontier: List[Tuple[int, int, int, State]] = [(h0, h0, counter, start_state)]
    closed: Set[State] = set()

    while frontier:
        _, _, _, current = heapq.heappop(frontier)
        if current in closed:
            continue
        closed.add(current)
        nodes_expanded += 1
        if current[0] not in explored_coords_seen:
            explored_coords_seen.add(current[0])
            explored_order.append(current[0])

        if current == goal_state:
            found = True
            break

        cur_g = g_score[current]
        for nxt_state, step_cost in _neighbors(scenario, current, item):
            if nxt_state in closed:
                continue
            tentative_g = cur_g + step_cost
            if nxt_state not in g_score or tentative_g < g_score[nxt_state]:
                g_score[nxt_state] = tentative_g
                came_from[nxt_state] = current
                h_val = (
                    heuristic(nxt_state[0], nxt_state[1], item, scenario.goal)
                    if algo == "astar"
                    else 0
                )
                f_val = tentative_g + h_val
                counter += 1
                heapq.heappush(frontier, (f_val, h_val, counter, nxt_state))

    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    if not found:
        return TripResult(
            trip_index=trip_index,
            item=item,
            start_pos=start_pos,
            goal_pos=scenario.goal,
            reachable=False,
            path_cost=0,
            manhattan_round_trip=manhattan_rt,
            detour_ratio=None,
            nodes_expanded=nodes_expanded,
            runtime_ms=elapsed_ms,
            explored_cells=explored_order,
        )

    path_to_item, path_to_goal = _reconstruct_split_paths(came_from, goal_state)
    cost = g_score[goal_state]
    detour = (cost / manhattan_rt) if manhattan_rt > 0 else 1.0

    return TripResult(
        trip_index=trip_index,
        item=item,
        start_pos=start_pos,
        goal_pos=scenario.goal,
        reachable=True,
        path_cost=cost,
        manhattan_round_trip=manhattan_rt,
        detour_ratio=detour,
        nodes_expanded=nodes_expanded,
        runtime_ms=elapsed_ms,
        path_to_item=path_to_item,
        path_to_goal=path_to_goal,
        explored_cells=explored_order,
    )


def run_sequential_simulation(scenario: Scenario, algorithm: str = "astar") -> SimulationResult:
    """
    Run sequential single-carry simulation for all queued items in a scenario.
    Robot starts at scenario.start, picks one item at a time, and delivers to scenario.goal.
    """
    trips: List[TripResult] = []
    current_pos = scenario.start

    for idx, item in enumerate(scenario.items, start=1):
        trip = solve_single_trip(
            scenario=scenario,
            start_pos=current_pos,
            item=item,
            trip_index=idx,
            algorithm=algorithm,
        )
        trips.append(trip)
        if trip.reachable:
            current_pos = scenario.goal

    reachable_trips = [t for t in trips if t.reachable]
    unreachable_trips = [t for t in trips if not t.reachable]
    all_reachable = len(unreachable_trips) == 0
    passed = all_reachable == scenario.expected_reachable

    detours = [t.detour_ratio for t in reachable_trips if t.detour_ratio is not None]
    avg_detour = (sum(detours) / len(detours)) if detours else None
    max_detour = max(detours) if detours else None

    return SimulationResult(
        scenario_id=scenario.scenario_id,
        title=scenario.title,
        algorithm=algorithm.lower(),
        expected_reachable=scenario.expected_reachable,
        all_reachable=all_reachable,
        passed=passed,
        total_items=len(scenario.items),
        reachable_items=len(reachable_trips),
        unreachable_items=len(unreachable_trips),
        total_path_cost=sum(t.path_cost for t in reachable_trips),
        total_nodes_expanded=sum(t.nodes_expanded for t in trips),
        total_runtime_ms=sum(t.runtime_ms for t in trips),
        avg_detour_ratio=avg_detour,
        max_detour_ratio=max_detour,
        trips=trips,
    )

"""CLI test runner and launcher for Warehouse Robot Prototype v1 (M3)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List

from src.models import load_all_scenarios
from src.search import run_sequential_simulation

ROOT_DIR = Path(__file__).resolve().parent
SCENARIOS_DIR = ROOT_DIR / "data" / "scenarios"
RESULTS_PATH = ROOT_DIR / "results" / "m3_hasil_uji_awal.json"


def run_batch_evaluation() -> Dict[str, Any]:
    """Run all scenarios with A* (core) and UCS (baseline) and return aggregate report."""
    scenarios = load_all_scenarios(SCENARIOS_DIR)
    rows: List[Dict[str, Any]] = []

    for sc in scenarios:
        res_astar = run_sequential_simulation(sc, algorithm="astar")
        res_ucs = run_sequential_simulation(sc, algorithm="ucs")

        cost_equal = res_astar.total_path_cost == res_ucs.total_path_cost
        node_saving_pct = (
            ((res_ucs.total_nodes_expanded - res_astar.total_nodes_expanded) / res_ucs.total_nodes_expanded) * 100.0
            if res_ucs.total_nodes_expanded > 0
            else 0.0
        )

        rows.append(
            {
                "scenario_id": sc.scenario_id,
                "title": sc.title,
                "grid": f"{sc.width}x{sc.height}",
                "items_count": len(sc.items),
                "expected_reachable": sc.expected_reachable,
                "astar": res_astar.to_dict(include_paths=False),
                "ucs": res_ucs.to_dict(include_paths=False),
                "optimal_match": cost_equal,
                "node_saving_pct": round(node_saving_pct, 2),
                "status": "BERHASIL" if (res_astar.passed and cost_equal) else "GAGAL",
            }
        )

    passed_count = sum(1 for r in rows if r["status"] == "BERHASIL")
    avg_saving = (
        round(sum(r["node_saving_pct"] for r in rows) / len(rows), 2) if rows else 0.0
    )

    return {
        "prototype_version": "v1.0-M3",
        "total_scenarios": len(rows),
        "passed_scenarios": passed_count,
        "failed_scenarios": len(rows) - passed_count,
        "avg_node_saving_pct": avg_saving,
        "results": rows,
    }


def print_summary(report: Dict[str, Any]) -> None:
    print("=" * 98)
    print("  PROTOTIPE v1 (M3) - SIMULASI ROBOT GUDANG SINGLE-CARRY (SEQUENTIAL A* vs BASELINE UCS)")
    print("=" * 98)
    header = (
        f"{'Skenario':<36} | {'Cost':>5} | {'Node A*':>7} | {'Node UCS':>8} | "
        f"{'Hemat':>7} | {'Detour':>6} | {'Status':<8}"
    )
    print(header)
    print("-" * 98)

    for r in report["results"]:
        astar = r["astar"]
        ucs = r["ucs"]
        detour_str = f"{astar['avg_detour_ratio']:.2f}x" if astar["avg_detour_ratio"] is not None else "-"
        print(
            f"{r['scenario_id']:<36} | {astar['total_path_cost']:>5} | "
            f"{astar['total_nodes_expanded']:>7} | {ucs['total_nodes_expanded']:>8} | "
            f"{r['node_saving_pct']:>6.1f}% | {detour_str:>6} | {r['status']:<8}"
        )

    print("-" * 98)
    print(
        f"Total Lulus: {report['passed_scenarios']}/{report['total_scenarios']} skenario | "
        f"Rata-rata Penghematan Node A* vs UCS: {report['avg_node_saving_pct']:.2f}%"
    )
    print("=" * 98)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Prototipe v1 (M3) Robot Gudang Single-Carry Sequential A*"
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="Jalankan antarmuka web visualisasi Grid 2D interaktif",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port server web (default: 8000)",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Jangan buka browser otomatis saat menjalankan --web",
    )
    args = parser.parse_args()

    if args.web:
        from app import run_server

        run_server(port=args.port, open_browser=not args.no_browser)
        return

    report = run_batch_evaluation()
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with RESULTS_PATH.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print_summary(report)
    print(f"Hasil uji tersimpan di: {RESULTS_PATH.relative_to(ROOT_DIR)}")
    print("Tip: Jalankan 'python main.py --web' atau 'python app.py' untuk membuka Visualisasi Grid 2D Interaktif.")


if __name__ == "__main__":
    main()

"""Zero-dependency local web server for Interactive 2D Grid Warehouse Robot Visualizer."""

from __future__ import annotations

import argparse
import json
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import parse_qs, urlparse

from main import run_batch_evaluation
from src.models import load_all_scenarios
from src.search import run_sequential_simulation

ROOT_DIR = Path(__file__).resolve().parent
SCENARIOS_DIR = ROOT_DIR / "data" / "scenarios"
WEB_DIR = ROOT_DIR / "web"


class WarehouseHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, path: Path) -> None:
        if not path.exists():
            self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return
        body = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        route = parsed.path
        params = parse_qs(parsed.query)

        if route in {"/", "/index.html"}:
            self._send_html(WEB_DIR / "index.html")
            return

        if route == "/api/scenarios":
            scenarios = load_all_scenarios(SCENARIOS_DIR)
            self._send_json([s.to_dict() for s in scenarios])
            return

        if route == "/api/run":
            scenario_id = params.get("scenario_id", [None])[0]
            algo = params.get("algorithm", ["astar"])[0].lower()
            scenarios = {s.scenario_id: s for s in load_all_scenarios(SCENARIOS_DIR)}
            if not scenario_id or scenario_id not in scenarios:
                self._send_json({"error": "Skenario tidak ditemukan"}, HTTPStatus.NOT_FOUND)
                return

            sc = scenarios[scenario_id]
            res_primary = run_sequential_simulation(sc, algorithm=algo)
            res_astar = res_primary if algo == "astar" else run_sequential_simulation(sc, algorithm="astar")
            res_ucs = res_primary if algo == "ucs" else run_sequential_simulation(sc, algorithm="ucs")

            node_saving_pct = (
                ((res_ucs.total_nodes_expanded - res_astar.total_nodes_expanded) / res_ucs.total_nodes_expanded)
                * 100.0
                if res_ucs.total_nodes_expanded > 0
                else 0.0
            )

            llm_payload: Dict[str, Any] = {
                "scenario_id": sc.scenario_id,
                "grid": f"{sc.width}x{sc.height}",
                "robot_capacity": sc.robot_capacity,
                "astar_total_path_cost": res_astar.total_path_cost,
                "ucs_total_path_cost": res_ucs.total_path_cost,
                "astar_nodes_expanded": res_astar.total_nodes_expanded,
                "ucs_nodes_expanded": res_ucs.total_nodes_expanded,
                "node_saving_pct": round(node_saving_pct, 2),
                "reachable_items": res_astar.reachable_items,
                "unreachable_items": res_astar.unreachable_items,
                "avg_detour_ratio": round(res_astar.avg_detour_ratio, 3) if res_astar.avg_detour_ratio else None,
                "max_detour_ratio": round(res_astar.max_detour_ratio, 3) if res_astar.max_detour_ratio else None,
                "trips": [t.to_dict(include_paths=False) for t in res_astar.trips],
            }

            self._send_json(
                {
                    "scenario": sc.to_dict(),
                    "result": res_primary.to_dict(include_paths=True),
                    "comparison": {
                        "astar_cost": res_astar.total_path_cost,
                        "ucs_cost": res_ucs.total_path_cost,
                        "astar_nodes": res_astar.total_nodes_expanded,
                        "ucs_nodes": res_ucs.total_nodes_expanded,
                        "astar_ms": round(res_astar.total_runtime_ms, 3),
                        "ucs_ms": round(res_ucs.total_runtime_ms, 3),
                        "node_saving_pct": round(node_saving_pct, 2),
                    },
                    "llm_json_preview": llm_payload,
                }
            )
            return

        if route == "/api/run-all":
            self._send_json(run_batch_evaluation())
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Endpoint not found")

    def log_message(self, format: str, *args: Any) -> None:
        # Keep terminal output clean
        pass


def run_server(port: int = 8000, open_browser: bool = True) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), WarehouseHandler)
    url = f"http://127.0.0.1:{port}"
    print("=" * 72)
    print("  ANTARMUKA WEB VISUALISASI GRID 2D - ROBOT GUDANG (M3 PROTOTIPE v1)")
    print(f"  Buka di browser: {url}")
    print("  Tekan Ctrl+C untuk menghentikan server.")
    print("=" * 72)
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
    finally:
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Web UI Robot Gudang 2D")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    run_server(port=args.port, open_browser=not args.no_browser)

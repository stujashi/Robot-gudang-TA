#include <iostream>
#include <vector>
#include <queue>
#include <set>
#include <map>
#include <cmath>
#include <chrono>
#include <iomanip>
#include <algorithm>

using namespace std;

struct Point {
    int x, y;
    bool operator==(const Point& other) const {
        return x == other.x && y == other.y;
    }
    bool operator<(const Point& other) const {
        if (x != other.x) return x < other.x;
        return y < other.y;
    }
};

struct Scenario {
    string id;
    int width, height;
    Point start, goal;
    set<Point> obstacles;
    vector<Point> items;
    bool expected_reachable;
};

struct State {
    int x, y;
    int mask; // Bitmask untuk barang yang BELUM diambil (1 = tersisa, 0 = sudah diambil)
    bool operator<(const State& other) const {
        if (x != other.x) return x < other.x;
        if (y != other.y) return y < other.y;
        return mask < other.mask;
    }
    bool operator==(const State& other) const {
        return x == other.x && y == other.y && mask == other.mask;
    }
};

struct Node {
    int f, g;
    State state;
    bool operator>(const Node& other) const {
        if (f != other.f) return f > other.f;
        return g > other.g;
    }
};

struct Result {
    bool found;
    int path_cost;
    int nodes_expanded;
    double time_ms;
    vector<Point> path;
};

// Jarak Manhattan: |x1 - x2| + |y1 - y2|
int manhattan(Point p, Point q) {
    return abs(p.x - q.x) + abs(p.y - q.y);
}

// Heuristik Admissible untuk Multi-Item Picking
int heuristic(int x, int y, int mask, const Scenario& sc) {
    Point pos = {x, y};
    if (mask == 0) {
        return manhattan(pos, sc.goal);
    }
    int max_dist = 0;
    for (size_t i = 0; i < sc.items.size(); ++i) {
        if (mask & (1 << i)) { // Jika barang ke-i masih tersisa
            int d = manhattan(pos, sc.items[i]) + manhattan(sc.items[i], sc.goal);
            if (d > max_dist) max_dist = d;
        }
    }
    return max_dist;
}

// Mesin Pencarian: A* (use_astar = true) dan Baseline UCS/BFS (use_astar = false)
Result solve_warehouse(const Scenario& sc, bool use_astar) {
    auto start_time = chrono::high_resolution_clock::now();

    int init_mask = (1 << sc.items.size()) - 1;
    State start_state = {sc.start.x, sc.start.y, init_mask};
    State goal_state = {sc.goal.x, sc.goal.y, 0};

    // Jika titik start langsung memiliki item, ambil otomatis (biaya 0)
    for (size_t i = 0; i < sc.items.size(); ++i) {
        if (sc.start == sc.items[i]) {
            start_state.mask &= ~(1 << i);
        }
    }

    priority_queue<Node, vector<Node>, greater<Node>> frontier;
    map<State, int> visited;
    map<State, State> parent;

    int h_init = use_astar ? heuristic(start_state.x, start_state.y, start_state.mask, sc) : 0;
    frontier.push({h_init, 0, start_state});
    visited[start_state] = 0;

    int nodes_expanded = 0;
    int dx[4] = {0, 0, 1, -1};
    int dy[4] = {1, -1, 0, 0};

    while (!frontier.empty()) {
        Node current = frontier.top();
        frontier.pop();

        State cs = current.state;
        int g = current.g;

        if (visited.count(cs) && visited[cs] < g) continue;
        nodes_expanded++;

        // Cek kondisi goal: semua barang terambil & kembali ke drop-off
        if (cs == goal_state) {
            auto end_time = chrono::high_resolution_clock::now();
            double elapsed_ms = chrono::duration<double, milli>(end_time - start_time).count();

            // Rekonstruksi rute
            vector<Point> path;
            State cur = cs;
            while (!(cur == start_state)) {
                path.push_back({cur.x, cur.y});
                cur = parent[cur];
            }
            path.push_back({start_state.x, start_state.y});
            reverse(path.begin(), path.end());

            return {true, g, nodes_expanded, elapsed_ms, path};
        }

        // Ekspansi tetangga ortogonal (biaya langkah = 1)
        for (int i = 0; i < 4; ++i) {
            int nx = cs.x + dx[i];
            int ny = cs.y + dy[i];

            if (nx >= 0 && nx < sc.width && ny >= 0 && ny < sc.height && !sc.obstacles.count({nx, ny})) {
                int next_mask = cs.mask;
                // Aksi Ambil_Barang() bernilai biaya 0 jika melewati koordinat item
                for (size_t j = 0; j < sc.items.size(); ++j) {
                    if (nx == sc.items[j].x && ny == sc.items[j].y) {
                        next_mask &= ~(1 << j);
                    }
                }

                State ns = {nx, ny, next_mask};
                int next_g = g + 1;

                if (!visited.count(ns) || next_g < visited[ns]) {
                    visited[ns] = next_g;
                    parent[ns] = cs;
                    int h = use_astar ? heuristic(nx, ny, next_mask, sc) : 0;
                    frontier.push({next_g + h, next_g, ns});
                }
            }
        }
    }

    auto end_time = chrono::high_resolution_clock::now();
    double elapsed_ms = chrono::duration<double, milli>(end_time - start_time).count();
    return {false, -1, nodes_expanded, elapsed_ms, {}};
}

// Visualisasi Grid 2D di Terminal
void print_grid(const Scenario& sc, const vector<Point>& path) {
    set<Point> path_set(path.begin(), path.end());
    set<Point> item_set(sc.items.begin(), sc.items.end());

    for (int y = 0; y < sc.height; ++y) {
        for (int x = 0; x < sc.width; ++x) {
            Point p = {x, y};
            if (p == sc.start) cout << "D ";
            else if (sc.obstacles.count(p)) cout << "# ";
            else if (item_set.count(p)) cout << "B ";
            else if (path_set.count(p)) cout << "* ";
            else cout << ". ";
        }
        cout << "\n";
    }
}

int main() {
    // Skenario contoh sesuai dokumen M2: S01_lorong_15x15_3item
    Scenario sc;
    sc.id = "S01_lorong_15x15_3item";
    sc.width = 15;
    sc.height = 15;
    sc.start = {0, 0};
    sc.goal = {0, 0};
    sc.obstacles = {{2, 2}, {2, 3}, {2, 4}, {5, 2}, {5, 3}, {5, 4}};
    sc.items = {{3, 4}, {10, 8}, {13, 12}};
    sc.expected_reachable = true;

    cout << "=== Skenario: " << sc.id << " ===\n";

    // 1. Jalankan Baseline UCS/BFS
    Result ucs_res = solve_warehouse(sc, false);
    cout << "\n[Baseline UCS/BFS]\n";
    cout << "  Status          : " << (ucs_res.found ? "Ditemukan" : "Unreachable") << "\n";
    cout << "  Path Cost       : " << ucs_res.path_cost << "\n";
    cout << "  Node Diekspansi : " << ucs_res.nodes_expanded << "\n";
    cout << "  Waktu Komputasi : " << fixed << setprecision(3) << ucs_res.time_ms << " ms\n";

    // 2. Jalankan A* Search
    Result astar_res = solve_warehouse(sc, true);
    cout << "\n[A* Search (Manhattan)]\n";
    cout << "  Status          : " << (astar_res.found ? "Ditemukan" : "Unreachable") << "\n";
    cout << "  Path Cost       : " << astar_res.path_cost << "\n";
    cout << "  Node Diekspansi : " << astar_res.nodes_expanded << "\n";
    cout << "  Waktu Komputasi : " << fixed << setprecision(3) << astar_res.time_ms << " ms\n";

    if (astar_res.found) {
        cout << "\nVisualisasi Rute A*:\n";
        print_grid(sc, astar_res.path);
    }

    return 0;
}
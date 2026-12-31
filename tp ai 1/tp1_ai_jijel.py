import osmnx as ox
import networkx as nx
import matplotlib
matplotlib.use("TkAgg")          # interactive backend (works on Windows)
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import heapq
import time
import math
from collections import deque

# ─────────────────────────────────────────────────────────────────────────────
# 1.  GRAPH CONSTRUCTION
# ─────────────────────────────────────────────────────────────────────────────

def build_graph(place: str = "Jijel, Algeria") -> nx.MultiDiGraph:
    """Download the drivable road network for *place* from OpenStreetMap."""
    print(f"[INFO] Downloading road network for: {place}")
    G = ox.graph_from_place(place, network_type="drive")
    # OSMnx 2.x adds edge lengths automatically; only call for older versions
    if not any("length" in data for _, _, data in G.edges(data=True)):
        G = ox.add_edge_lengths(G)
    print(f"[INFO] Graph loaded -> {len(G.nodes):,} nodes, {len(G.edges):,} edges")
    return G


def city_to_node(G: nx.MultiDiGraph, city: str) -> int:
    """Geocode *city* and return the nearest OSM node in *G*."""
    lat, lon = ox.geocode(city)
    node = ox.distance.nearest_nodes(G, X=lon, Y=lat)
    return node


def latlon_to_node(G: nx.MultiDiGraph, lat: float, lon: float) -> int:
    """Convert a (lat, lon) click coordinate to the nearest graph node."""
    return ox.distance.nearest_nodes(G, X=lon, Y=lat)


def reverse_geocode_name(lat: float, lon: float) -> str:
    """
    Return a human-readable place name for (lat, lon) via OSM Nominatim.
    Falls back to coordinate string if request fails or times out.
    """
    try:
        import requests
        url = "https://nominatim.openstreetmap.org/reverse"
        params = {"lat": lat, "lon": lon, "format": "json",
                  "zoom": 14, "addressdetails": 1}
        headers = {"User-Agent": "PW1-AI-Search/1.0"}
        r = requests.get(url, params=params, headers=headers, timeout=5)
        data = r.json()
        addr = data.get("address", {})
        for key in ("neighbourhood", "suburb", "quarter",
                    "village", "hamlet", "town", "city",
                    "county", "state"):
            if key in addr:
                return addr[key]
        display = data.get("display_name", "")
        if display:
            return display.split(",")[0].strip()
    except Exception:
        pass
    return f"{lat:.4f}, {lon:.4f}"


# ─────────────────────────────────────────────────────────────────────────────
# 2.  HEURISTIC
# ─────────────────────────────────────────────────────────────────────────────

def euclidean_heuristic(G: nx.MultiDiGraph, node: int, goal: int) -> float:
    """Haversine great-circle distance in metres between *node* and *goal*."""
    R = 6_371_000
    lat1 = math.radians(G.nodes[node]['y'])
    lon1 = math.radians(G.nodes[node]['x'])
    lat2 = math.radians(G.nodes[goal]['y'])
    lon2 = math.radians(G.nodes[goal]['x'])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return R * 2 * math.asin(math.sqrt(a))


# ─────────────────────────────────────────────────────────────────────────────
# 3.  SEARCH ALGORITHMS
# ─────────────────────────────────────────────────────────────────────────────

def bfs(G: nx.MultiDiGraph, start: int, goal: int) -> dict:
    """Breadth-First Search -- minimises hops, NOT optimal for weighted graphs."""
    queue    = deque([(start, [start])])
    visited  = {start}
    expanded = 0
    t0 = time.perf_counter()
    while queue:
        node, path = queue.popleft()
        expanded += 1
        if node == goal:
            return {"path": path, "cost_m": _path_length(G, path),
                    "expanded_nodes": expanded,
                    "runtime_s": time.perf_counter() - t0, "found": True}
        for nb in G.successors(node):
            if nb not in visited:
                visited.add(nb)
                queue.append((nb, path + [nb]))
    return {"found": False, "expanded_nodes": expanded,
            "runtime_s": time.perf_counter() - t0}


def ucs(G: nx.MultiDiGraph, start: int, goal: int) -> dict:
    """Uniform-Cost Search -- optimal, expands by cumulative distance."""
    heap     = [(0.0, 0, start, [start])]
    visited  = {}
    expanded = 0
    counter  = 0
    t0 = time.perf_counter()
    while heap:
        cost, _, node, path = heapq.heappop(heap)
        if node in visited:
            continue
        visited[node] = cost
        expanded += 1
        if node == goal:
            return {"path": path, "cost_m": cost,
                    "expanded_nodes": expanded,
                    "runtime_s": time.perf_counter() - t0, "found": True}
        for nb in G.successors(node):
            if nb not in visited:
                counter += 1
                heapq.heappush(heap, (cost + _min_edge_length(G, node, nb),
                                      counter, nb, path + [nb]))
    return {"found": False, "expanded_nodes": expanded,
            "runtime_s": time.perf_counter() - t0}


def astar(G: nx.MultiDiGraph, start: int, goal: int) -> dict:
    """A* Search -- optimal and fastest thanks to the Haversine heuristic."""
    heap     = [(euclidean_heuristic(G, start, goal), 0.0, 0, start, [start])]
    visited  = {}
    expanded = 0
    counter  = 0
    t0 = time.perf_counter()
    while heap:
        f, g, _, node, path = heapq.heappop(heap)
        if node in visited:
            continue
        visited[node] = g
        expanded += 1
        if node == goal:
            return {"path": path, "cost_m": g,
                    "expanded_nodes": expanded,
                    "runtime_s": time.perf_counter() - t0, "found": True}
        for nb in G.successors(node):
            if nb not in visited:
                new_g = g + _min_edge_length(G, node, nb)
                counter += 1
                heapq.heappush(heap, (new_g + euclidean_heuristic(G, nb, goal),
                                      new_g, counter, nb, path + [nb]))
    return {"found": False, "expanded_nodes": expanded,
            "runtime_s": time.perf_counter() - t0}


# ─────────────────────────────────────────────────────────────────────────────
# 4.  HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def _min_edge_length(G: nx.MultiDiGraph, u: int, v: int) -> float:
    return min(d.get("length", float("inf")) for d in G[u][v].values())


def _path_length(G: nx.MultiDiGraph, path: list) -> float:
    return sum(_min_edge_length(G, u, v) for u, v in zip(path, path[1:]))


# ─────────────────────────────────────────────────────────────────────────────
# 5.  CITY LABEL GEOCODING
# ─────────────────────────────────────────────────────────────────────────────

# Cities to always label on the map
LABEL_CITIES = {
    "Jijel":        "Jijel, Algeria",
    "Taher":        "Taher, Jijel, Algeria",
    "El Milia":     "El Milia, Algeria",
    "Texenna":      "Texenna, Algeria",
    "Ziama Mans.":  "Ziama Mansouriah, Algeria",
    "Setif":        "Setif, Algeria",
}

_label_cache: dict = {}


def get_label_coords() -> dict:
    """Geocode label cities once and return {name: (lat, lon)} dict."""
    global _label_cache
    if not _label_cache:
        print("[INFO] Geocoding city labels ...")
        for name, query in LABEL_CITIES.items():
            try:
                lat, lon = ox.geocode(query)
                _label_cache[name] = (lat, lon)
            except Exception:
                pass
    return _label_cache


def _add_city_labels(ax, label_coords: dict,
                     exclude: tuple = (), color: str = "#CCCCCC"):
    """Annotate city names on *ax*, skipping cities in *exclude*."""
    for city_name, (lat, lon) in label_coords.items():
        if city_name in exclude:
            continue
        ax.annotate(city_name,
                    xy=(lon, lat),
                    color=color, fontsize=7.5, ha="center", va="bottom",
                    bbox=dict(boxstyle="round,pad=0.25", fc="#1A1A2E",
                              ec="#444466", alpha=0.75),
                    zorder=7)



def visualise(G: nx.MultiDiGraph, result: dict,
              start_node: int, goal_node: int,
              start_name: str, goal_name: str,
              title: str, filename: str) -> None:
    
    if not result.get("found"):
        print("[WARN] No path found -- skipping visualisation.")
        return

    path = result["path"]

    # ── Per-node colour and size (must match G.nodes() order) ───────────────
    node_list = list(G.nodes())
    nc, ns = [], []
    for n in node_list:
        if n == start_node:
            nc.append("#00FF44")   # bright green
            ns.append(150)
        elif n == goal_node:
            nc.append("#FF2222")   # bright red
            ns.append(150)
        else:
            nc.append("#444444")
            ns.append(3)

    fig, ax = ox.plot_graph_route(
        G, path,
        route_color="#3399FF",
        route_linewidth=3.5,
        route_alpha=0.9,
        node_color=nc,
        node_size=ns,
        bgcolor="#0D1117",
        edge_color="#1E1E2E",
        edge_linewidth=0.4,
        show=False,
        close=False,
    )

    # ── Annotate start / goal with arrows and boxes ──────────────────────────
    s_x = G.nodes[start_node]['x']
    s_y = G.nodes[start_node]['y']
    g_x = G.nodes[goal_node]['x']
    g_y = G.nodes[goal_node]['y']

    ax.annotate(f"START\n{start_name}",
                xy=(s_x, s_y),
                xytext=(s_x + 0.012, s_y + 0.012),
                color="#00FF44", fontsize=8.5, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color="#00FF44", lw=1.5),
                bbox=dict(boxstyle="round,pad=0.35", fc="#001a00",
                          ec="#00FF44", alpha=0.9),
                zorder=10)

    ax.annotate(f"GOAL\n{goal_name}",
                xy=(g_x, g_y),
                xytext=(g_x + 0.012, g_y - 0.018),
                color="#FF2222", fontsize=8.5, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color="#FF2222", lw=1.5),
                bbox=dict(boxstyle="round,pad=0.35", fc="#1a0000",
                          ec="#FF2222", alpha=0.9),
                zorder=10)

    # ── Other city labels ────────────────────────────────────────────────────
    label_coords = get_label_coords()
    _add_city_labels(ax, label_coords, exclude=(start_name, goal_name))

    # ── Legend ───────────────────────────────────────────────────────────────
    patches = [
        mpatches.Patch(color="#00FF44", label=f"Start: {start_name}"),
        mpatches.Patch(color="#FF2222", label=f"Goal:  {goal_name}"),
        mpatches.Patch(color="#3399FF",
                       label=f"A* shortest path  ({result['cost_m']/1000:.2f} km)"),
    ]
    ax.legend(handles=patches, loc="upper left",
              facecolor="#1A1A2E", labelcolor="white",
              fontsize=8, edgecolor="#555566")
    ax.set_title(title, color="white", fontsize=10, pad=10)

    fig.savefig(filename, dpi=150, bbox_inches="tight", facecolor="#0D1117")
    plt.close(fig)
    print(f"[INFO] Saved -> {filename}")


# ─────────────────────────────────────────────────────────────────────────────
# 7.  INTERACTIVE CLICK MODE
# ─────────────────────────────────────────────────────────────────────────────

def interactive_mode(G: nx.MultiDiGraph) -> None:
    """
    Interactive map: click to choose START (green) then GOAL (red).
    A* path is drawn instantly.
    Keyboard shortcuts:
      R  – reset (pick a new pair)
      S  – save current map as PNG
      Q  – quit
    """
    print("\n" + "=" * 60)
    print("  INTERACTIVE MODE")
    print("  1st click -> START node (green dot)")
    print("  2nd click -> GOAL  node (red dot) + A* runs automatically")
    print("  R = reset   S = save PNG   Q = quit")
    print("=" * 60)

    label_coords = get_label_coords()

    state = {
        "clicks": [],       # list of snapped OSM node IDs
        "markers": [],      # matplotlib artists to remove on reset
        "path_line": None,  # the blue route polyline
        "save_count": 0,    # counter for saved PNGs
        "start_name": "",   # reverse-geocoded name for start
        "goal_name":  "",   # reverse-geocoded name for goal
    }

    # ── Draw base map ─────────────────────────────────────────────────────────
    fig, ax = ox.plot_graph(
        G,
        bgcolor="#0D1117",
        node_color="#333344",
        node_size=2,
        edge_color="#1E1E2E",
        edge_linewidth=0.4,
        show=False,
        close=False,
    )

    _add_city_labels(ax, label_coords, color="#BBBBCC")
    ax.set_title(
        "Click START (1st) then GOAL (2nd)  |  R=reset  S=save  Q=quit",
        color="white", fontsize=9)
    fig.canvas.manager.set_window_title(
        "PW1 – Interactive Shortest Path  (Jijel, Algeria)")

    # ─────────────────────────────────────────────────────────────────────────
    def clear_route():
        for art in state["markers"]:
            try:
                art.remove()
            except Exception:
                pass
        state["markers"].clear()
        if state["path_line"]:
            try:
                state["path_line"].remove()
            except Exception:
                pass
            state["path_line"] = None
        state["clicks"].clear()
        ax.set_title(
            "Click START (1st) then GOAL (2nd)  |  R=reset  S=save  Q=quit",
            color="white", fontsize=9)
        fig.canvas.draw_idle()

    # ─────────────────────────────────────────────────────────────────────────
    def on_click(event):
        if event.inaxes != ax or event.xdata is None:
            return

        lon, lat = event.xdata, event.ydata
        node = latlon_to_node(G, lat, lon)
        nx_ = G.nodes[node]['x']
        ny_ = G.nodes[node]['y']

        n_clicks = len(state["clicks"])

        if n_clicks == 0:
            # First click – START: reverse-geocode to get real place name
            place_name = reverse_geocode_name(ny_, nx_)
            state["start_name"] = place_name
            dot, = ax.plot(nx_, ny_, "o", color="#00FF44",
                           markersize=14, zorder=8)
            ann = ax.annotate(
                f"START\n{place_name}",
                xy=(nx_, ny_), xytext=(nx_ + 0.007, ny_ + 0.007),
                color="#00FF44", fontsize=9, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color="#00FF44", lw=1.2),
                bbox=dict(boxstyle="round,pad=0.3", fc="#001a00",
                          ec="#00FF44", alpha=0.9),
                zorder=9)
            state["markers"] += [dot, ann]
            state["clicks"].append(node)
            ax.set_title(f"START: {place_name}  –  now click GOAL (red dot)",
                         color="#00FF44", fontsize=9)
            fig.canvas.draw_idle()

        elif n_clicks == 1:
            # Second click – GOAL then run A*
            place_name = reverse_geocode_name(ny_, nx_)
            state["goal_name"] = place_name
            dot, = ax.plot(nx_, ny_, "o", color="#FF2222",
                           markersize=14, zorder=8)
            ann = ax.annotate(
                f"GOAL\n{place_name}",
                xy=(nx_, ny_), xytext=(nx_ + 0.007, ny_ - 0.012),
                color="#FF2222", fontsize=9, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color="#FF2222", lw=1.2),
                bbox=dict(boxstyle="round,pad=0.3", fc="#1a0000",
                          ec="#FF2222", alpha=0.9),
                zorder=9)
            state["markers"] += [dot, ann]
            state["clicks"].append(node)

            s_node, g_node = state["clicks"]
            ax.set_title("Running A* ...", color="yellow", fontsize=9)
            fig.canvas.draw_idle()
            plt.pause(0.01)

            res = astar(G, s_node, g_node)

            if res["found"]:
                xs = [G.nodes[n]['x'] for n in res["path"]]
                ys = [G.nodes[n]['y'] for n in res["path"]]
                line, = ax.plot(xs, ys, color="#3399FF",
                                linewidth=3, alpha=0.9, zorder=5)
                state["path_line"] = line
                s_lbl = state.get("start_name", "Start")
                g_lbl = state.get("goal_name",  "Goal")
                ax.set_title(
                    f"A*: {s_lbl} → {g_lbl}  |  "
                    f"{res['cost_m']/1000:.2f} km  |  "
                    f"{res['expanded_nodes']} nodes  |  "
                    f"{res['runtime_s']:.3f} s  |  R=reset  S=save",
                    color="#3399FF", fontsize=9)
                print(f"[A*] {res['cost_m']/1000:.2f} km  |  "
                      f"{res['expanded_nodes']} nodes expanded  |  "
                      f"{res['runtime_s']:.4f} s")
            else:
                ax.set_title("No path found. Press R to reset.",
                             color="#FF4444", fontsize=9)
                print("[WARN] A* found no path between the two clicked nodes.")

            fig.canvas.draw_idle()
        # ignore extra clicks until reset

    # ─────────────────────────────────────────────────────────────────────────
    def on_key(event):
        if event.key in ("r", "R"):
            clear_route()
        elif event.key in ("s", "S"):
            state["save_count"] += 1
            fname = f"interactive_path_{state['save_count']}.png"
            fig.savefig(fname, dpi=150, bbox_inches="tight",
                        facecolor="#0D1117")
            print(f"[INFO] Saved interactive map -> {fname}")
        elif event.key in ("q", "Q"):
            plt.close(fig)

    fig.canvas.mpl_connect("button_press_event", on_click)
    fig.canvas.mpl_connect("key_press_event",    on_key)
    plt.show()


# ─────────────────────────────────────────────────────────────────────────────
# 8.  EXPERIMENT RUNNER
# ─────────────────────────────────────────────────────────────────────────────

CITY_PAIRS = [
    ("Jijel, Algeria",         "Taher, Algeria"),
    ("Jijel, Algeria",         "El Milia, Algeria"),
    ("Taher, Algeria",         "Setif, Algeria"),          # Chekfa -> Setif
    ("El Milia, Algeria",      "Texenna, Algeria"),
    ("Jijel, Algeria",         "Ziama Mansouriah, Algeria"),
]


def run_experiments(G: nx.MultiDiGraph) -> None:
    """Run all 5 pairs with BFS/UCS/A*, print table, save ONE A* PNG per pair."""

    # Pre-fetch city labels before experiments start
    get_label_coords()

    header = (f"{'Pair':<38} {'Algo':<5} {'Path(m)':>12} "
              f"{'Expanded':>10} {'Time(s)':>9}")
    print("\n" + "=" * len(header))
    print(header)
    print("=" * len(header))

    for start_city, goal_city in CITY_PAIRS:
        try:
            s_node = city_to_node(G, start_city)
            g_node = city_to_node(G, goal_city)
        except Exception as e:
            print(f"[WARN] Geocode failed ({start_city} -> {goal_city}): {e}")
            continue

        s_name = start_city.split(",")[0].strip()
        g_name = goal_city.split(",")[0].strip()
        pair_label = f"{s_name} -> {g_name}"
        astar_result = None

        for algo_name, algo_fn in [("BFS", bfs), ("UCS", ucs), ("A*", astar)]:
            res = algo_fn(G, s_node, g_node)
            if res["found"]:
                print(f"{pair_label:<38} {algo_name:<5} "
                      f"{res['cost_m']:>12,.0f} "
                      f"{res['expanded_nodes']:>10,} "
                      f"{res['runtime_s']:>9.4f}")
                if algo_name == "A*":
                    astar_result = res
            else:
                print(f"{pair_label:<38} {algo_name:<5} {'NO PATH':>12} "
                      f"{'---':>10} {'---':>9}")

        # Save only the A* (shortest) path PNG
        if astar_result:
            safe  = f"{s_name}_{g_name}".replace(" ", "_")
            fname = f"shortest_path_{safe}.png"
            visualise(G, astar_result,
                      s_node, g_node,
                      start_name=s_name,
                      goal_name=g_name,
                      title=(f"A* Shortest Path: {s_name} -> {g_name}  |  "
                             f"{astar_result['cost_m']/1000:.2f} km  |  "
                             f"{astar_result['expanded_nodes']} nodes expanded"),
                      filename=fname)

    print("=" * len(header))


# ─────────────────────────────────────────────────────────────────────────────
# 9.  MAIN
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    G = build_graph("Jijel, Algeria")

    print("\n-- Quick demo: Jijel -> Taher --")
    s = city_to_node(G, "Jijel, Algeria")
    g = city_to_node(G, "Taher, Algeria")
    for name, fn in [("BFS", bfs), ("UCS", ucs), ("A*", astar)]:
        r = fn(G, s, g)
        if r["found"]:
            print(f"  {name:<4}: {r['cost_m']:>10,.0f} m  |  "
                  f"{r['expanded_nodes']:>6} nodes  |  "
                  f"{r['runtime_s']:.4f} s")
        else:
            print(f"  {name}: no path found")

    run_experiments(G)

    print("\n[DONE] Experiments complete. Launching interactive map ...")
    print("       (Use R=reset  S=save  Q=quit inside the map window)")
    interactive_mode(G)
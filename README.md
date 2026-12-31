# AI Module Projects

A collection of Artificial Intelligence practical works (TPs) and mini-projects covering search algorithms, constraint satisfaction problems (CSP), and adversarial game AI.

## Projects

### 1. Shortest Path Finder — Jijel, Algeria (`tp ai 1/`)
- **What it does:** Downloads the drivable road network of Jijel, Algeria from OpenStreetMap using `osmnx` and `networkx`, then computes and visualizes shortest paths between cities or interactively clicked points on the map.
- **Key file:** `tp ai 1/tp1_ai_jijel.py`
- **Tech:** Python, `osmnx`, `networkx`, `matplotlib`

![Shortest Path Jijel to El Milia](tp%20ai%201/shortest_path_Jijel_El_Milia.png)

### 2. University Timetable CSP Solver (`tp2 AI/`)
- **What it does:** Models university course scheduling (CM, TD, TP) across days, time slots, teachers, and student groups as a Constraint Satisfaction Problem (CSP) and generates conflict-free timetables.
- **Key files:** `tp2 AI/mytimetable.py`, `tp2 AI/timetable.py`, `tp2 AI/cspTIMETABLE.html`
- **Live demo:** [Open Timetable CSP](https://malakkl.github.io/AI_module_projects/tp2%20AI/cspTIMETABLE.html)
- **Tech:** Python, HTML

### 3. Connect Four Adversarial AI (`tp3 ai/`)
- **What it does:** A Connect Four game against an AI opponent with three difficulty levels (Beginner, Intermediate, Advanced) powered by Minimax, positional/strategic heuristics, and iterative deepening.
- **Key files:** `tp3 ai/main.py`, `tp3 ai/minimax.py`, `tp3 ai/heuristic.py`, `tp3 ai/board.py`, `tp3 ai/gui.html`
- **Live demo:** [Play Connect Four AI](https://malakkl.github.io/AI_module_projects/tp3%20ai/gui.html)
- **Tech:** Python, HTML

### 4. Maze Robot Pathfinding (`maze_robot.py`)
- **What it does:** A `pygame` visualization of graph search and pathfinding algorithms (such as BFS and heuristic-guided search) navigating a maze graph from start node `A` to goal node `B`.
- **Key file:** `maze_robot.py`
- **Tech:** Python, `pygame`

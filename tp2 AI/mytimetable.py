import random
import time
import sys
import io
from collections import deque


# ═══════════════════════════════════════════════════════════════════════════════
# 1.  PROBLEM DEFINITION
#     We define the week structure, the 8 courses, and their sessions.
# ═══════════════════════════════════════════════════════════════════════════════

DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"]

# Tuesday only has 3 morning slots; all other days have 5.
SLOTS_PER_DAY = {
    "Sunday":    5,
    "Monday":    5,
    "Tuesday":   3,
    "Wednesday": 5,
    "Thursday":  5,
}

GROUPS = [0, 1, 2]      # internally 0-indexed; displayed as G1, G2, G3

COURSES = [
    {
        "name": "Sécurité",
        "abbr": "SEC",
        "cm": True,  "td": True,  "tp": False,
        "t_cm": "T1", "t_td": "T1", "t_tp": [],
    },
    {
        "name": "Méthodes Formelles",
        "abbr": "MF",
        "cm": True,  "td": True,  "tp": False,
        "t_cm": "T2", "t_td": "T2", "t_tp": [],
    },
    {
        "name": "Analyse Numérique",
        "abbr": "AN",
        "cm": True,  "td": True,  "tp": False,
        "t_cm": "T3", "t_td": "T3", "t_tp": [],
    },
    {
        "name": "Entrepreneuriat",
        "abbr": "ENT",
        "cm": True,  "td": False, "tp": False,
        "t_cm": "T4", "t_td": None, "t_tp": [],
    },
    {
        "name": "Rech. Opérationnelle 2",
        "abbr": "RO",
        "cm": True,  "td": True,  "tp": False,
        "t_cm": "T5", "t_td": "T5", "t_tp": [],
    },
    {
        "name": "Distrib. Architecture",
        "abbr": "DA",
        "cm": True,  "td": True,  "tp": False,
        "t_cm": "T6", "t_td": "T6", "t_tp": [],
    },
    {
        "name": "Réseaux 2",
        "abbr": "RX",
        "cm": True,  "td": True,  "tp": True,
        "t_cm": "T7", "t_td": "T7", "t_tp": ["T8", "T9"],
    },
    {
        "name": "Artificial Intelligence",
        "abbr": "AI",
        "cm": True,  "td": True,  "tp": True,
        "t_cm": "T10", "t_td": "T10", "t_tp": ["T11", "T12"],
    },
]


# ═══════════════════════════════════════════════════════════════════════════════
# 2.  SLOT  —  a (day, slot_number) pair
# ═══════════════════════════════════════════════════════════════════════════════

class Slot:
    """
    Represents one time period in the week.
    e.g.  Slot("Monday", 2)  →  Monday, 2nd period
    """

    def __init__(self, day: str, slot: int):
        self.day  = day
        self.slot = slot

    def key(self) -> str:
        """Unique string id used for clash detection."""
        return f"{self.day}:{self.slot}"

    def __repr__(self):
        return f"{self.day[:3]}-S{self.slot}"

    def __eq__(self, other):
        return isinstance(other, Slot) and self.key() == other.key()

    def __hash__(self):
        return hash(self.key())


# Build the complete list of 23 slots once.
ALL_SLOTS: list = [
    Slot(day, s)
    for day in DAYS
    for s in range(1, SLOTS_PER_DAY[day] + 1)
]


# ═══════════════════════════════════════════════════════════════════════════════
# 3.  VARIABLE  —  one session that needs a time slot
# ═══════════════════════════════════════════════════════════════════════════════

class Variable:
    """
    A CSP variable = one session that must be scheduled.

    Examples:
        Variable(id=0, course="AI", type="CM", group=0, teacher="T10")
        → "AI Lecture for Group 1, taught by T10"
    """

    def __init__(self, vid: int, course: str, full_name: str,
                 session_type: str, group: int, teacher: str):
        self.id        = vid
        self.course    = course
        self.full_name = full_name
        self.type      = session_type    # "CM", "TD", or "TP"
        self.group     = group           # 0, 1, or 2
        self.teacher   = teacher

    def label(self) -> str:
        return f"{self.course}-{self.type}-G{self.group + 1}"

    def __repr__(self):
        return self.label()


def build_variables() -> list:
    """
    Create one Variable per (course × session_type × group).
    Interleaved so CM and TD of the same course are adjacent —
    prevents the solver assigning all CMs to one day.
    """
    variables = []
    vid = 0
    for course in COURSES:
        for stype in ["CM", "TD", "TP"]:
            for g in GROUPS:
                if stype == "CM" and course["cm"]:
                    variables.append(Variable(
                        vid, course["abbr"], course["name"], "CM", g, course["t_cm"]
                    ))
                    vid += 1
                elif stype == "TD" and course["td"]:
                    variables.append(Variable(
                        vid, course["abbr"], course["name"], "TD", g, course["t_td"]
                    ))
                    vid += 1
                elif stype == "TP" and course["tp"]:
                    teacher = course["t_tp"][g % len(course["t_tp"])]
                    variables.append(Variable(
                        vid, course["abbr"], course["name"], "TP", g, teacher
                    ))
                    vid += 1
    return variables


# ═══════════════════════════════════════════════════════════════════════════════
# 4.  DOMAINS
#     Each variable gets ALL 23 slots shuffled with a unique seed so
#     different session types try different days first → no clustering.
# ═══════════════════════════════════════════════════════════════════════════════

def make_domain(var: Variable) -> list:
    """
    Shuffled copy of ALL_SLOTS unique to this variable.
    Seed derived from (id, group) so CM and TD of same course
    get different orderings and land on different days.
    """
    domain = list(ALL_SLOTS)
    seed = 42 + var.id * 31337 + var.group * 9973
    rng = random.Random(seed)
    rng.shuffle(domain)
    return domain


def init_domains(variables: list) -> dict:
    """Return {var.id → [Slot, …]} for every variable."""
    return {v.id: make_domain(v) for v in variables}


# ═══════════════════════════════════════════════════════════════════════════════
# 5.  CONSTRAINT CHECKING
# ═══════════════════════════════════════════════════════════════════════════════

def are_constrained(va: Variable, vb: Variable) -> bool:
    """Two variables are constrained if they share a GROUP or a TEACHER."""
    return va.group == vb.group or va.teacher == vb.teacher


def check_hc1_hc2(var, slot, assignment, variables) -> bool:
    """
    HC1 — No two sessions for the same GROUP at the same slot.
    HC2 — No TEACHER teaches two sessions at the same slot.
    """
    for other_id, other_slot in assignment.items():
        if other_slot.key() != slot.key():
            continue
        other = variables[other_id]
        if other.group == var.group:
            return False   # HC1
        if other.teacher == var.teacher:
            return False   # HC2
    return True


def check_hc3(var, slot, assignment, variables) -> bool:
    """
    HC3 — Maximum 3 CONSECUTIVE sessions per day per group.
    Collect all slot numbers for this group on this day,
    add the candidate, find the longest consecutive run.
    """
    day_slots = set()
    for other_id, other_slot in assignment.items():
        other = variables[other_id]
        if other.group == var.group and other_slot.day == slot.day:
            day_slots.add(other_slot.slot)
    day_slots.add(slot.slot)

    sorted_slots = sorted(day_slots)
    max_run = current_run = 1
    for i in range(1, len(sorted_slots)):
        if sorted_slots[i] == sorted_slots[i - 1] + 1:
            current_run += 1
            max_run = max(max_run, current_run)
        else:
            current_run = 1
    return max_run <= 3


def check_soft_constraint(var, slot, assignment, variables) -> bool:
    """
    SOFT CONSTRAINT (+2 pts) — Each teacher works at most 2 days/week.
    """
    teacher_days = set()
    for other_id, other_slot in assignment.items():
        if variables[other_id].teacher == var.teacher:
            teacher_days.add(other_slot.day)
    teacher_days.add(slot.day)
    return len(teacher_days) <= 2


def is_consistent(var, slot, assignment, variables, use_soft) -> bool:
    """Master check — all active constraints must pass."""
    if not check_hc1_hc2(var, slot, assignment, variables):
        return False
    if not check_hc3(var, slot, assignment, variables):
        return False
    if use_soft and not check_soft_constraint(var, slot, assignment, variables):
        return False
    return True


# ═══════════════════════════════════════════════════════════════════════════════
# 6.  AC-3  —  ARC CONSISTENCY
# ═══════════════════════════════════════════════════════════════════════════════

def ac3(variables: list, domains: dict):
    """
    For every arc (Xi → Xj): remove values from Xi's domain that have
    no compatible value in Xj's domain. Repeat until no changes.
    Returns (feasible, total_pruned).
    """
    queue = deque()
    n = len(variables)
    for i in range(n):
        for j in range(n):
            if i != j and are_constrained(variables[i], variables[j]):
                queue.append((i, j))

    total_pruned = 0

    while queue:
        xi_idx, xj_idx = queue.popleft()
        xi = variables[xi_idx]
        xj = variables[xj_idx]

        removed = _revise(xi, xj, domains)
        total_pruned += removed

        if len(domains[xi.id]) == 0:
            return False, total_pruned

        if removed > 0:
            for k in range(n):
                if k != xi_idx and k != xj_idx:
                    if are_constrained(variables[k], xi):
                        queue.append((k, xi_idx))

    return True, total_pruned


def _revise(xi: Variable, xj: Variable, domains: dict) -> int:
    """Remove values from xi's domain that have no support in xj's domain."""
    removed = 0
    surviving = []
    for sx in domains[xi.id]:
        has_support = False
        for sy in domains[xj.id]:
            if sx.key() != sy.key():
                has_support = True
                break
            if xi.group != xj.group and xi.teacher != xj.teacher:
                has_support = True
                break
        if has_support:
            surviving.append(sx)
        else:
            removed += 1
    domains[xi.id] = surviving
    return removed


# ═══════════════════════════════════════════════════════════════════════════════
# 7.  HEURISTICS
# ═══════════════════════════════════════════════════════════════════════════════

def select_mrv(variables, assignment, domains):
    """
    MRV: pick the unassigned variable with the smallest domain (fail-first).
    Tie-break: Degree heuristic — most constraints with unassigned vars.
    """
    unassigned = [v for v in variables if v.id not in assignment]
    if not unassigned:
        return None

    min_domain_size = min(len(domains[v.id]) for v in unassigned)
    candidates = [v for v in unassigned if len(domains[v.id]) == min_domain_size]

    if len(candidates) == 1:
        return candidates[0]

    best = candidates[0]
    best_degree = -1
    for v in candidates:
        degree = sum(1 for u in unassigned
                     if u.id != v.id and are_constrained(v, u))
        if degree > best_degree:
            best_degree = degree
            best = v
    return best


def select_simple(variables, assignment):
    """Plain: first unassigned variable."""
    for v in variables:
        if v.id not in assignment:
            return v
    return None


def order_lcv(var, assignment, domains, variables):
    """
    LCV: order domain values by how few options they eliminate
    from neighbouring variables (least constraining first).
    """
    def count_eliminated(slot):
        total = 0
        for other in variables:
            if other.id in assignment or other.id == var.id:
                continue
            if not are_constrained(var, other):
                continue
            for other_slot in domains[other.id]:
                if other_slot.key() == slot.key():
                    if other.group == var.group or other.teacher == var.teacher:
                        total += 1
        return total

    return sorted(domains[var.id], key=count_eliminated)


# ═══════════════════════════════════════════════════════════════════════════════
# 8.  BACKTRACKING SEARCH
# ═══════════════════════════════════════════════════════════════════════════════

class Stats:
    def __init__(self):
        self.backtracks = 0
        self.ac3_pruned = 0
        self.time_ms    = 0.0


def backtrack(assignment, variables, domains, use_heuristics, use_soft, stats):
    """
    Recursive backtracking:
    1. Pick next variable (MRV or simple).
    2. Try each slot (LCV order or as-is).
    3. Check constraints.
    4. Forward check: prune neighbours' domains immediately.
    5. Recurse. If fail → undo and try next slot.
    """
    if len(assignment) == len(variables):
        return dict(assignment)

    var = select_mrv(variables, assignment, domains) if use_heuristics \
          else select_simple(variables, assignment)
    if not var:
        return None

    ordered_domain = (
        order_lcv(var, assignment, domains, variables)
        if use_heuristics
        else list(domains[var.id])
    )

    domain_snapshot = {k: list(v) for k, v in domains.items()}

    for slot in ordered_domain:
        if not is_consistent(var, slot, assignment, variables, use_soft):
            continue

        assignment[var.id] = slot

        # Forward checking
        domain_wiped = False
        if use_heuristics:
            for other in variables:
                if other.id in assignment:
                    continue
                if not are_constrained(var, other):
                    continue
                domains[other.id] = [
                    s for s in domains[other.id]
                    if not (s.key() == slot.key() and
                            (other.group == var.group or other.teacher == var.teacher))
                ]
                if len(domains[other.id]) == 0:
                    domain_wiped = True
                    break

        if not domain_wiped:
            result = backtrack(assignment, variables, domains,
                               use_heuristics, use_soft, stats)
            if result is not None:
                return result

        stats.backtracks += 1
        del assignment[var.id]
        for k, v in domain_snapshot.items():
            domains[k] = list(v)

    return None


# ═══════════════════════════════════════════════════════════════════════════════
# 9.  SOLVER DISPATCHER
# ═══════════════════════════════════════════════════════════════════════════════

def solve(algorithm: str = "mrv", use_soft: bool = False, verbose: bool = True):
    """
    algorithm: "bt" | "ac3bt" | "mrv"
    Returns (assignment, variables, stats).
    """
    variables = build_variables()
    domains   = init_domains(variables)
    stats     = Stats()

    if verbose:
        print(f"\n{'═'*62}")
        algo_names = {
            "bt":    "Plain Backtracking",
            "ac3bt": "AC-3 + Backtracking",
            "mrv":   "MRV + Degree Heuristic + LCV + Forward Checking",
        }
        print(f"  Algorithm  : {algo_names.get(algorithm, algorithm)}")
        print(f"  Variables  : {len(variables)}")
        print(f"  Domain size: {len(ALL_SLOTS)} slots per variable")
        print(f"  Soft HC    : {'ON  (teacher ≤ 2 workdays/week)' if use_soft else 'OFF'}")
        print(f"{'═'*62}")

    t_start = time.perf_counter()

    if algorithm == "ac3bt":
        if verbose:
            print("\n  [AC-3] Running arc consistency preprocessing…")
        feasible, pruned = ac3(variables, domains)
        stats.ac3_pruned = pruned
        if verbose:
            print(f"  [AC-3] Pruned {pruned} values from domains.")
        if not feasible:
            if verbose:
                print("  [AC-3] A domain is empty → UNSATISFIABLE")
            stats.time_ms = (time.perf_counter() - t_start) * 1000
            return None, variables, stats
        if verbose:
            print("  [BT]   Running backtracking on reduced domains…")
        assignment = backtrack({}, variables, domains, False, use_soft, stats)

    elif algorithm == "mrv":
        if verbose:
            print("\n  [MRV]  Running MRV + Degree + LCV + Forward Checking…")
        assignment = backtrack({}, variables, domains, True, use_soft, stats)

    else:
        if verbose:
            print("\n  [BT]   Running plain backtracking…")
        assignment = backtrack({}, variables, domains, False, use_soft, stats)

    stats.time_ms = (time.perf_counter() - t_start) * 1000

    if verbose:
        if assignment:
            print(f"\n  ✓  Solution found!")
            print(f"     Time       : {stats.time_ms:.1f} ms")
            print(f"     Backtracks : {stats.backtracks}")
            print(f"     AC-3 pruned: {stats.ac3_pruned}")
        else:
            print(f"\n  ✗  No solution found (UNSATISFIABLE)")
            print(f"     Time       : {stats.time_ms:.1f} ms")
            print(f"     Backtracks : {stats.backtracks}")

    return assignment, variables, stats


# ═══════════════════════════════════════════════════════════════════════════════
# 10.  VERIFICATION
# ═══════════════════════════════════════════════════════════════════════════════

def verify(assignment, variables, use_soft) -> bool:
    print(f"\n{'─'*62}")
    print("  CONSTRAINT VERIFICATION")
    print(f"{'─'*62}")

    entries = list(assignment.items())
    hc1_ok = hc2_ok = hc3_ok = True

    for i in range(len(entries)):
        id_a, slot_a = entries[i]
        var_a = variables[id_a]
        for j in range(i + 1, len(entries)):
            id_b, slot_b = entries[j]
            var_b = variables[id_b]
            if slot_a.key() != slot_b.key():
                continue
            if var_a.group == var_b.group:
                print(f"    ✗ HC1 FAIL: {var_a.label()} ∥ {var_b.label()} @ {slot_a}")
                hc1_ok = False
            if var_a.teacher == var_b.teacher:
                print(f"    ✗ HC2 FAIL: {var_a.label()} ∥ {var_b.label()} @ {slot_a}")
                hc2_ok = False

    for g in GROUPS:
        for day in DAYS:
            day_slots = sorted([
                slot.slot for vid, slot in assignment.items()
                if variables[vid].group == g and slot.day == day
            ])
            max_run = cur_run = 1
            for k in range(1, len(day_slots)):
                cur_run = cur_run + 1 if day_slots[k] == day_slots[k-1] + 1 else 1
                max_run = max(max_run, cur_run)
            if max_run > 3:
                print(f"    ✗ HC3 FAIL: G{g+1} has {max_run} consecutive on {day}")
                hc3_ok = False

    print(f"    HC1  (no group clash)     : {'✓ PASS' if hc1_ok  else '✗ FAIL'}")
    print(f"    HC2  (no teacher clash)   : {'✓ PASS' if hc2_ok  else '✗ FAIL'}")
    print(f"    HC3  (≤ 3 consecutive)    : {'✓ PASS' if hc3_ok  else '✗ FAIL'}")

    if use_soft:
        teacher_days = {}
        for vid, slot in assignment.items():
            t = variables[vid].teacher
            teacher_days.setdefault(t, set()).add(slot.day)
        violations = {t: d for t, d in teacher_days.items() if len(d) > 2}
        soft_ok = len(violations) == 0
        if violations:
            for t, d in violations.items():
                print(f"    ⚠  Soft FAIL: {t} works {len(d)} days → {sorted(d)}")
        print(f"    Soft (≤ 2 workdays/teacher): {'✓ PASS' if soft_ok else '⚠ PARTIAL'}")

    all_ok = hc1_ok and hc2_ok and hc3_ok
    print(f"{'─'*62}")
    print(f"    Overall: {'✓ ALL HARD CONSTRAINTS SATISFIED' if all_ok else '✗ VIOLATIONS FOUND'}")
    return all_ok


# ═══════════════════════════════════════════════════════════════════════════════
# 11.  TIMETABLE DISPLAY
# ═══════════════════════════════════════════════════════════════════════════════

SESSION_ICONS = {"CM": "📘", "TD": "📗", "TP": "🔬"}


def display_timetable(assignment, variables, group_filter=None):
    """Print a formatted timetable grid to the console."""
    label = f"Group {group_filter + 1}" if group_filter is not None else "All Groups"
    print(f"\n{'═'*70}")
    print(f"  TIMETABLE — {label}")
    print(f"{'═'*70}")

    grid = {day: {s: [] for s in range(1, SLOTS_PER_DAY[day] + 1)} for day in DAYS}
    for vid, slot in assignment.items():
        var = variables[vid]
        if group_filter is not None and var.group != group_filter:
            continue
        grid[slot.day][slot.slot].append(var)

    col_w     = 18
    max_slots = max(SLOTS_PER_DAY.values())

    header = f"{'Slot':<8}" + "".join(f"{d[:3]:<{col_w}}" for d in DAYS)
    print(header)
    print("─" * (8 + col_w * len(DAYS)))

    for s in range(1, max_slots + 1):
        max_rows = max(len(grid[day].get(s, [])) for day in DAYS
                       if s <= SLOTS_PER_DAY[day]) or 1

        for row_i in range(max_rows):
            line = f"  S{s:<6}" if row_i == 0 else " " * 8
            for day in DAYS:
                if s > SLOTS_PER_DAY[day]:
                    line += ("·" * col_w if row_i == 0 else " " * col_w)
                    continue
                sessions = grid[day][s]
                if row_i < len(sessions):
                    v   = sessions[row_i]
                    ico = SESSION_ICONS.get(v.type, "")
                    gl  = f"/G{v.group+1}" if group_filter is None else ""
                    cell = f"{ico}{v.course}-{v.type}{gl}"
                    line += f"{cell:<{col_w}}"
                else:
                    line += " " * col_w
            print(line)

        if s < max_slots:
            print(" " * 8 + "·" * (col_w * len(DAYS)))

    print("─" * (8 + col_w * len(DAYS)))
    print("  📘 CM = Lecture    📗 TD = Tutorial    🔬 TP = Lab")


def display_teacher_workdays(assignment, variables):
    print(f"\n{'─'*62}")
    print("  TEACHER WORKDAY SUMMARY")
    print(f"{'─'*62}")
    teacher_days = {}
    for vid, slot in assignment.items():
        t = variables[vid].teacher
        teacher_days.setdefault(t, set()).add(slot.day)
    for teacher in sorted(teacher_days.keys()):
        days = sorted(teacher_days[teacher], key=lambda d: DAYS.index(d))
        flag = "⚠ " if len(days) > 2 else "✓ "
        print(f"  {flag}{teacher:<6}: {len(days)} day(s)  →  {', '.join(d[:3] for d in days)}")


def display_algorithm_comparison():
    """Run all 3 algorithms and print a comparison table."""
    print(f"\n{'═'*62}")
    print("  ALGORITHM COMPARISON  (same problem, three approaches)")
    print(f"{'═'*62}")
    print(f"  {'Algorithm':<35} {'BT':>8} {'AC3':>8} {'ms':>8}  Result")
    print(f"  {'─'*35} {'─'*8} {'─'*8} {'─'*8}  {'─'*6}")

    algo_labels = {
        "bt":    "1. Plain Backtracking",
        "ac3bt": "2. AC-3 + Backtracking",
        "mrv":   "3. MRV + Degree + LCV",
    }

    for algo in ["bt", "ac3bt", "mrv"]:
        old_stdout = sys.stdout
        sys.stdout = io.StringIO()
        assignment, variables, stats = solve(algo, use_soft=False, verbose=False)
        sys.stdout = old_stdout

        result_str = "SAT  ✓" if assignment else "UNSAT ✗"
        print(f"  {algo_labels[algo]:<35} {stats.backtracks:>8} "
              f"{stats.ac3_pruned:>8} {stats.time_ms:>7.1f}ms  {result_str}")

    print(f"{'═'*62}")
    print("  BT = backtracks,  AC3 = values pruned by arc consistency")


# ═══════════════════════════════════════════════════════════════════════════════
# 12.  MAIN
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║       CSP TIMETABLE SCHEDULER  —  Semester 2, 1CS  (3 Groups)             ║
╚══════════════════════════════════════════════════════════════════════════════╝
    """)

    # ── Step 1: Compare all algorithms ──────────────────────────────────────
    print("► STEP 1 — Algorithm comparison")
    display_algorithm_comparison()

    # ── Step 2: Full solution with best algorithm ────────────────────────────
    print("\n\n► STEP 2 — Full solution with MRV + Degree + LCV")
    assignment, variables, stats = solve("mrv", use_soft=False, verbose=True)

    if not assignment:
        print("No solution found. Exiting.")
        return

    # ── Step 3: Verify constraints ───────────────────────────────────────────
    print("\n► STEP 3 — Verification")
    verify(assignment, variables, use_soft=False)

    # ── Step 4: Timetable per group ──────────────────────────────────────────
    print("\n► STEP 4 — Timetables per group")
    for g in GROUPS:
        display_timetable(assignment, variables, group_filter=g)

    # ── Step 5: Combined timetable ───────────────────────────────────────────
    print("\n► STEP 5 — Combined timetable (all groups)")
    display_timetable(assignment, variables, group_filter=None)

    # ── Step 6: Teacher workday summary ─────────────────────────────────────
    print("\n► STEP 6 — Teacher workday summary")
    display_teacher_workdays(assignment, variables)

    # ── Step 7: Soft constraint (+2 pts) ────────────────────────────────────
    print("\n\n► STEP 7 — Solving WITH soft constraint (teacher ≤ 2 workdays)")
    assignment_soft, variables_soft, stats_soft = solve(
        "mrv", use_soft=True, verbose=True
    )
    if assignment_soft:
        verify(assignment_soft, variables_soft, use_soft=True)
        display_teacher_workdays(assignment_soft, variables_soft)
        print("\n  Timetable (Group 1) with soft constraint active:")
        display_timetable(assignment_soft, variables_soft, group_filter=0)
    else:
        print("  No solution found with soft constraint active.")

    print(f"\n{'═'*62}")
    print("  Done. All algorithms demonstrated successfully.")
    print(f"{'═'*62}\n")


if __name__ == "__main__":
    main()


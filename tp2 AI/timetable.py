import copy
from collections import deque


# 1. WEEK STRUCTURE
DAYS = {
    "Sunday": 5,
    "Monday": 5,
    "Tuesday": 3,
    "Wednesday": 5,
    "Thursday": 5,
}


# All slots as (day, slot_number)
ALL_SLOTS = [(day, s) for day, count in DAYS.items() for s in range(1, count + 1)]


GROUPS = ["G1", "G2", "G3"]


# 2. COURSES & SESSIONS
COURSES = [
    # (course_name, sessions, teacher_lecture, teacher_td, teacher_tp_list)
    ("Securite", ["Lecture", "TD"], "T1", "T1", []),
    ("Methodes_Formelles", ["Lecture", "TD"], "T2", "T2", []),
    ("Analyse_Numerique", ["Lecture", "TD"], "T3", "T3", []),
    ("Entrepreneuriat", ["Lecture"], "T4", None, []),
    ("RO2", ["Lecture", "TD"], "T5", "T5", []),
    ("Distrib_Arch", ["Lecture", "TD"], "T6", "T6", []),
    ("Reseaux2", ["Lecture", "TD", "TP"], "T7", "T7", ["T8", "T9"]),
    ("AI", ["Lecture", "TD", "TP"], "T10", "T10", ["T11", "T12"]),
]


def build_variables():
    variables = []
    teachers = {}
    is_lecture = {}
    lecture_vars = {} # course -> lecture variable name (shared)


    for (course, sessions, t_lec, t_td, t_tp) in COURSES:
        for session_type in sessions:
            if session_type == "Lecture":
                # One variable for all groups (shared lecture)
                var = f"{course}_Lecture"
                if var not in variables:
                    variables.append(var)
                teachers[var] = [t_lec]
                is_lecture[var] = True
                lecture_vars[course] = var
            elif session_type == "TD":
                for g in GROUPS:
                    var = f"{course}_TD_{g}"
                    variables.append(var)
                    teachers[var] = [t_td]
                    is_lecture[var] = False
            elif session_type == "TP":
                for g in GROUPS:
                    var = f"{course}_TP_{g}"
                    variables.append(var)
                    teachers[var] = t_tp # list of tp teachers (one per group)
                    is_lecture[var] = False


    return variables, teachers, is_lecture


# 3. CSP CLASS
class TimetableCSP:
    def __init__(self):
        self.variables, self.teachers, self.is_lecture = build_variables()
        # domains: each variable -> list of possible slots
        self.domains = {var: list(ALL_SLOTS) for var in self.variables}
        # assignment: var -> slot
        self.assignment = {}
        # group of each variable
        self.group_of = self._build_group_map()


    def _build_group_map(self):
        """Map each variable to its group(s)."""
        gmap = {}
        for var in self.variables:
            if self.is_lecture[var]:
                gmap[var] = GROUPS # affects all groups
            else:
                # Extract group from var name (last part)
                for g in GROUPS:
                    if var.endswith(f"_{g}"):
                        gmap[var] = [g]
                        break
        return gmap


    # ── CONSTRAINTS ──────────────────────────


    def _groups_overlap(self, v1, v2):
        """Do two variables share at least one group?"""
        return bool(set(self.group_of[v1]) & set(self.group_of[v2]))


    def _teachers_overlap(self, v1, v2):
        """Do two variables share at least one teacher?"""
        return bool(set(self.teachers[v1]) & set(self.teachers[v2]))


    def is_consistent(self, var, slot, assignment):
        """Check all hard constraints for assigning slot to var."""
        day, slot_num = slot


        for other_var, other_slot in assignment.items():
            if other_var == var:
                continue
            if other_slot != slot:
                continue # different slot → no conflict on time


            # Same slot → check group conflict
            if self._groups_overlap(var, other_var):
                return False # HC1: same group, same time


            # Same slot → check teacher conflict
            if self._teachers_overlap(var, other_var):
                return False # HC2: same teacher, same time


        # HC3: max 3 consecutive sessions per day per group
        if not self._check_consecutive(var, slot, assignment):
            return False


        return True


    def _check_consecutive(self, var, slot, assignment):
        """Ensure no group has more than 3 consecutive sessions on a day."""
        day, slot_num = slot
        for group in self.group_of[var]:
            # Collect all slots on this day for this group (including new one)
            slots_on_day = [slot_num]
            for other_var, other_slot in assignment.items():
                if other_var == var:
                    continue
                if other_slot[0] == day and group in self.group_of[other_var]:
                    slots_on_day.append(other_slot[1])
            slots_on_day.sort()
            # Check max consecutive run
            max_run = self._max_consecutive_run(slots_on_day)
            if max_run > 3:
                return False
        return True


    @staticmethod
    def _max_consecutive_run(sorted_slots):
        if not sorted_slots:
            return 0
        max_run = run = 1
        for i in range(1, len(sorted_slots)):
            if sorted_slots[i] == sorted_slots[i-1] + 1:
                run += 1
                max_run = max(max_run, run)
            else:
                run = 1
        return max_run


    # ── SOFT CONSTRAINT (extra credit) ───────


    def soft_score(self, assignment):
        """
        Soft constraint: each teacher should work at most 2 days.
        Returns number of violations.
        """
        teacher_days = {}
        for var, slot in assignment.items():
            day = slot[0]
            for t in self.teachers[var]:
                teacher_days.setdefault(t, set()).add(day)
        violations = sum(max(0, len(days) - 2) for days in teacher_days.values())
        return violations


    # ── ARCS for AC-3 ────────────────────────


    def get_arcs(self):
        """Return all constraint arcs (v1, v2) where v1 ≠ v2 and they share group or teacher."""
        arcs = []
        n = len(self.variables)
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                v1, v2 = self.variables[i], self.variables[j]
                if self._groups_overlap(v1, v2) or self._teachers_overlap(v1, v2):
                    arcs.append((v1, v2))
        return arcs


    def revise(self, domains, v1, v2):
        """
        Remove values from domains[v1] that have no support in domains[v2].
        Returns True if domain was revised.
        """
        revised = False
        to_remove = []
        for slot1 in domains[v1]:
            # Check if there's at least one slot2 in domains[v2] consistent with slot1
            supported = False
            for slot2 in domains[v2]:
                if slot1 == slot2:
                    # Same slot: conflict if groups or teachers overlap
                    if not self._groups_overlap(v1, v2) and not self._teachers_overlap(v1, v2):
                        supported = True
                        break
                else:
                    supported = True
                    break
            if not supported:
                to_remove.append(slot1)
                revised = True
        for s in to_remove:
            domains[v1].remove(s)
        return revised


    # ── AC-3 ─────────────────────────────────


    def ac3(self, domains=None):
        """
        AC-3 Arc Consistency algorithm.
        Prunes domains to reduce search space.
        Returns False if a domain becomes empty (problem is unsolvable).
        """
        if domains is None:
            domains = self.domains


        queue = deque(self.get_arcs())
        while queue:
            v1, v2 = queue.popleft()
            if self.revise(domains, v1, v2):
                if not domains[v1]:
                    return False # domain wiped out
                # Add all arcs (vk, v1) where vk ≠ v2
                for vk in self.variables:
                    if vk != v2 and (self._groups_overlap(vk, v1) or self._teachers_overlap(vk, v1)):
                        queue.append((vk, v1))
        return True


    # ── MRV HEURISTIC ────────────────────────


    def select_unassigned_variable_mrv(self, assignment, domains):
        """
        MRV: pick the unassigned variable with the smallest domain.
        Tie-break with Degree heuristic (most constraints with unassigned vars).
        """
        unassigned = [v for v in self.variables if v not in assignment]
        # MRV: minimum domain size
        min_size = min(len(domains[v]) for v in unassigned)
        candidates = [v for v in unassigned if len(domains[v]) == min_size]
        if len(candidates) == 1:
            return candidates[0]
       
        # Degree heuristic tie-break: most constraints on unassigned variables
        def degree(v):
            return sum(
                1 for u in unassigned
                if u != v and (self._groups_overlap(v, u) or self._teachers_overlap(v, u))
            )
        return max(candidates, key=degree)


    # ── LCV ORDERING ─────────────────────────


    def order_domain_values_lcv(self, var, assignment, domains):
        """
        LCV: order values by least constraining (fewest eliminated from neighbors).
        """
        def count_eliminated(slot):
            count = 0
            for other in self.variables:
                if other in assignment or other == var:
                    continue
                if self._groups_overlap(var, other) or self._teachers_overlap(var, other):
                    for s in domains[other]:
                        if s == slot and (self._groups_overlap(var, other) or self._teachers_overlap(var, other)):
                            count += 1
            return count
        return sorted(domains[var], key=count_eliminated)


    # ── BACKTRACKING ─────────────────────────


    def backtrack(self, assignment, domains):
        """
        Backtracking search with:
        - MRV + Degree for variable selection
        - LCV for value ordering
        - Forward checking (prune domains after each assignment)
        """
        if len(assignment) == len(self.variables):
            return assignment # complete assignment
       
        var = self.select_unassigned_variable_mrv(assignment, domains)


        for slot in self.order_domain_values_lcv(var, assignment, domains):
            if self.is_consistent(var, slot, assignment):
                assignment[var] = slot


                # Forward checking: copy and prune domains
                new_domains = {v: list(d) for v, d in domains.items()}
                new_domains[var] = [slot]


                # Prune neighbors
                pruned_ok = True
                for other in self.variables:
                    if other in assignment:
                        continue
                    if self._groups_overlap(var, other) or self._teachers_overlap(var, other):
                        new_domains[other] = [
                            s for s in new_domains[other]
                            if not (s == slot and (self._groups_overlap(var, other) or self._teachers_overlap(var, other)))
                        ]
                        if not new_domains[other]:
                            pruned_ok = False
                            break


                if pruned_ok:
                    result = self.backtrack(assignment, new_domains)
                    if result is not None:
                        return result


                del assignment[var]


        return None # failure


    def solve(self):
        """Run AC-3 then Backtracking. Returns assignment or None."""
        print("Running AC-3 preprocessing...")
        domains = {v: list(d) for v, d in self.domains.items()}
        if not self.ac3(domains):
            print("AC-3: Problem is unsolvable (empty domain).")
            return None
        print(f"AC-3 done. Domain sizes: min={min(len(d) for d in domains.values())}, "
              f"max={max(len(d) for d in domains.values())}, "
              f"avg={sum(len(d) for d in domains.values())//len(domains)}")


        print("Running Backtracking with MRV + Degree + LCV...")
        result = self.backtrack({}, domains)
        if result:
            score = self.soft_score(result)
            print(f"Solution found! Soft constraint violations (teacher workdays > 2): {score}")
        else:
            print("No solution found.")
        return result


# ─────────────────────────────────────────────
# 4. VISUALIZATION
# ─────────────────────────────────────────────


# ANSI colors
COLORS = {
    "G1": "\033[94m", # Blue
    "G2": "\033[92m", # Green
    "G3": "\033[91m", # Red
    "LEC": "\033[95m", # Magenta (shared lecture)
    "RESET": "\033[0m",
    "BOLD": "\033[1m",
    "HEADER": "\033[93m", # Yellow
    "BG": "\033[100m",
}


SESSION_SHORT = {
    "Lecture": "LEC",
    "TD": "TD ",
    "TP": "TP ",
}


COURSE_SHORT = {
    "Securite": "SEC",
    "Methodes_Formelles": "MF ",
    "Analyse_Numerique": "AN ",
    "Entrepreneuriat": "ENT",
    "RO2": "RO2",
    "Distrib_Arch": "DA ",
    "Reseaux2": "RX2",
    "AI": "AI ",
}


def parse_var(var):
    """Parse variable name into (course, session_type, group_or_None)."""
    parts = var.split("_")
    # Find session type
    for i, p in enumerate(parts):
        if p in ("Lecture", "TD", "TP"):
            course = "_".join(parts[:i])
            session = p
            group = parts[i+1] if i+1 < len(parts) else None
            return course, session, group
    return var, "?", None


def display_timetable(assignment):
    """Display a colored timetable grouped by group."""
    days = list(DAYS.keys())
    max_slots = max(DAYS.values())


    for group in GROUPS:
        print(f"\n{COLORS['BOLD']}{COLORS['HEADER']}{'─'*65}")
        print(f" TIMETABLE — {group}")
        print(f"{'─'*65}{COLORS['RESET']}")


        # Header
        header = f"{'Slot':<6}"
        for day in days:
            header += f"{day:<13}"
        print(f"{COLORS['BOLD']}{header}{COLORS['RESET']}")
        print("─" * 65)


        for slot_num in range(1, max_slots + 1):
            row = f" {slot_num} "
            for day in days:
                if slot_num > DAYS[day]:
                    row += f"{'':13}"
                    continue
                slot = (day, slot_num)
                cell = ""
                for var, assigned_slot in assignment.items():
                    if assigned_slot != slot:
                        continue
                    course, session, grp = parse_var(var)
                    # Include if lecture (all groups) or matches this group
                    if grp is None or grp == group:
                        c_short = COURSE_SHORT.get(course, course[:3])
                        s_short = SESSION_SHORT.get(session, session[:3])
                        color = COLORS["LEC"] if session == "Lecture" else COLORS[group]
                        cell += f"{color}{c_short}/{s_short}{COLORS['RESET']} "


                row += f"{cell:<13}"
            print(row)
        print()


    # Teacher schedule summary
    print(f"\n{COLORS['BOLD']}{COLORS['HEADER']}{'─'*65}")
    print(" TEACHER WORKDAY SUMMARY")
    print(f"{'─'*65}{COLORS['RESET']}")
   
    csp = TimetableCSP.__new__(TimetableCSP)
    csp.variables, csp.teachers, csp.is_lecture = build_variables()
    csp.group_of = {}
   
    # Re-build group_of
    for var in csp.variables:
        if csp.is_lecture[var]:
            csp.group_of[var] = GROUPS
        else:
            for g in GROUPS:
                if var.endswith(f"_{g}"):
                    csp.group_of[var] = [g]
                    break


    teacher_days = {}
    for var, slot in assignment.items():
        day = slot[0]
        for t in csp.teachers[var]:
            teacher_days.setdefault(t, set()).add(day)


    for teacher, days_worked in sorted(teacher_days.items()):
        flag = ""
        if len(days_worked) > 2:
            flag = f" {COLORS['G3']}⚠ SOFT CONSTRAINT VIOLATION{COLORS['RESET']}"
        print(f" {COLORS['BOLD']}{teacher}{COLORS['RESET']}: {len(days_worked)} day(s) → {', '.join(sorted(days_worked))}{flag}")


def display_full_grid(assignment):
    """Display a full weekly grid showing all groups side by side."""
    days = list(DAYS.keys())
    max_slots = max(DAYS.values())


    print(f"\n{COLORS['BOLD']}{COLORS['HEADER']}{'═'*90}")
    print(" FULL WEEKLY GRID (All Groups)")
    print(f"{'═'*90}{COLORS['RESET']}")


    for day in days:
        print(f"\n{COLORS['BOLD']} {day.upper()}{COLORS['RESET']}")
        print(f" {'Slot':<6} {'G1':<22} {'G2':<22} {'G3':<22}")
        print(" " + "─"*72)


        for slot_num in range(1, DAYS[day]+1):
            slot = (day, slot_num)
            cells = {g: [] for g in GROUPS}


            for var, assigned_slot in assignment.items():
                if assigned_slot != slot:
                    continue
                course, session, grp = parse_var(var)
                c_short = COURSE_SHORT.get(course, course[:3])
                s_short = SESSION_SHORT.get(session, session[:3])
                label = f"{c_short}/{s_short}"
                if grp is None: # lecture
                    for g in GROUPS:
                        cells[g].append((label, "LEC"))
                else:
                    cells[grp].append((label, grp))


            row = f" {slot_num:<6}"
            for g in GROUPS:
                if cells[g]:
                    parts = []
                    for label, ctype in cells[g]:
                        color = COLORS["LEC"] if ctype == "LEC" else COLORS[g]
                        parts.append(f"{color}{label}{COLORS['RESET']}")
                    cell_str = " ".join(parts)
                else:
                    cell_str = "──────"
                row += f" {cell_str:<30}"
            print(row)


# ─────────────────────────────────────────────
# 5. MAIN
# ─────────────────────────────────────────────
if __name__ == "__main__":
    print(f"{COLORS['BOLD']}{COLORS['HEADER']}")
    print("╔══════════════════════════════════════════════════╗")
    print("║ CSP Timetable Scheduling — 1CS Semester 2        ║")
    print("║ Backtracking + AC-3 + MRV + Degree + LCV         ║")
    print("╚══════════════════════════════════════════════════╝")
    print(COLORS['RESET'])


    csp = TimetableCSP()


    print(f"Variables: {len(csp.variables)}")
    print(f"Total slots available: {len(ALL_SLOTS)}")
    print()


    assignment = csp.solve()


    if assignment:
        display_timetable(assignment)
        display_full_grid(assignment)


        # Verify hard constraints
        print(f"\n{COLORS['BOLD']}{COLORS['HEADER']}{'─'*65}")
        print(" CONSTRAINT VERIFICATION")
        print(f"{'─'*65}{COLORS['RESET']}")


        # HC1 & HC2
        conflicts_group = 0
        conflicts_teacher = 0
        items = list(assignment.items())
        for i in range(len(items)):
            for j in range(i+1, len(items)):
                v1, s1 = items[i]
                v2, s2 = items[j]
                if s1 == s2:
                    if csp._groups_overlap(v1, v2):
                        print(f" ⚠ GROUP CONFLICT: {v1} & {v2} at {s1}")
                        conflicts_group += 1
                    if csp._teachers_overlap(v1, v2):
                        print(f" ⚠ TEACHER CONFLICT: {v1} & {v2} at {s1}")
                        conflicts_teacher += 1


        # HC3
        conflicts_consec = 0
        for group in GROUPS:
            day_slots = {}
            for var, slot in assignment.items():
                if group in csp.group_of[var]:
                    day_slots.setdefault(slot[0], []).append(slot[1])
            for day, slots in day_slots.items():
                slots.sort()
                run = csp._max_consecutive_run(slots)
                if run > 3:
                    print(f" ⚠ CONSECUTIVE VIOLATION: {group} on {day} has {run} consecutive sessions")
                    conflicts_consec += 1


        if conflicts_group + conflicts_teacher + conflicts_consec == 0:
            print(f" {COLORS['G2']}✓ All hard constraints satisfied!{COLORS['RESET']}")


        soft = csp.soft_score(assignment)
        if soft == 0:
            print(f" {COLORS['G2']}✓ Soft constraint satisfied (all teachers ≤ 2 workdays)!{COLORS['RESET']}")
        else:
            print(f" {COLORS['G3']}✗ Soft constraint: {soft} teacher(s) work more than 2 days.{COLORS['RESET']}")
    else:
        print("Could not find a valid timetable.")

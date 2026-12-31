import pygame, sys, heapq, math
from collections import deque

# ─────────────────────────────────────────────────────────────────────────────
#  GRAPH
# ─────────────────────────────────────────────────────────────────────────────
GRAPH = {
    "A":  ["1"],
    "1":  ["A", "2"],
    "2":  ["1", "3", "4"],
    "3":  ["2", "5"],
    "4":  ["2", "10"],
    "5":  ["3", "6", "7", "9"],
    "6":  ["5", "8"],
    "7":  ["5"],
    "8":  ["6"],
    "9":  ["5"],
    "10": ["4", "11", "12"],
    "11": ["10"],
    "12": ["10", "13"],
    "13": ["12", "14"],
    "14": ["13", "15", "17"],
    "15": ["14"],
    "16": ["21"],
    "17": ["14", "18", "20"],
    "18": ["17"],
    "19": ["B"],
    "20": ["17", "21"],
    "21": ["20", "16", "B"],
    "B":  ["19", "21"],
}

H_TABLE = {
    "A": 8,  "1": 6,  "2": 6,  "3": 6,  "4": 7,  "5": 4,
    "6": 12, "7": 7,  "8": 15, "9": 18, "10": 6, "11": 8,
    "12": 6, "13": 5, "14": 4, "15": 8, "16": 6, "17": 3,
    "18": 5, "19": 5, "20": 2, "21": 1, "B": 0,
}

START, GOAL = "A", "B"

# ─────────────────────────────────────────────────────────────────────────────
#  ALGORITHMS
# ─────────────────────────────────────────────────────────────────────────────
def bfs(start, goal):
    q = deque([(start, [start])])
    vis = {start}; order = []
    while q:
        node, path = q.popleft()
        order.append(node)
        if node == goal: return path, order
        for nb in GRAPH.get(node, []):
            if nb not in vis:
                vis.add(nb); q.append((nb, path + [nb]))
    return None, order

def dfs(start, goal):
    stack = [(start, [start])]
    vis = set(); order = []
    while stack:
        node, path = stack.pop()
        if node in vis: continue
        vis.add(node); order.append(node)
        if node == goal: return path, order
        for nb in reversed(GRAPH.get(node, [])):
            if nb not in vis: stack.append((nb, path + [nb]))
    return None, order

def astar(start, goal):
    pq = [(H_TABLE[start], 0, start, [start])]
    vis = {}; order = []
    while pq:
        f, g, node, path = heapq.heappop(pq)
        if node in vis: continue
        vis[node] = g; order.append(node)
        if node == goal: return path, order
        for nb in GRAPH.get(node, []):
            if nb not in vis:
                ng = g + 1
                heapq.heappush(pq, (ng + H_TABLE.get(nb,0), ng, nb, path+[nb]))
    return None, order

W, O = True, False

MAZE = [
# r0 (8, 9, 11, 18, 19, B)
  [O, W, O, W, O, W, W, W, W, W, O, O, O, W, W, W],
# r1 (10, 12, 13)
  [W, W, W, W, O, W, O, W, O, W, W, W, W, W, W, W],
# r2 (6, 5, 7, 14, 17)
  [O, W, O, O, W, W, W, W, O, W, O, W, W, W, W, W],
# r3 (3, 2, 4, 20, 21)
  [W, W, O, O, O, W, W, W, W, W, O, W, O, W, W, W],
# r4-r7 wall band
  [W, W, W, W, O, W, W, W, W, W, O, W, O, W, W, W],
  [W, W, W, W, O, W, W, W, W, W, O, W, O, W, W, W],
  [W, W, W, W, O, W, W, W, W, W, O, W, O, W, W, W],
  [W, W, W, W, O, W, W, W, W, W, O, W, O, W, W, W],
# r8 (A, 1, 15, 16)
  [O, W, W, O, W, W, W, W, O, W, W, W, O, W, W, W],
# border
  [W, W, W, W, W, W, W, W, W, W, W, W, W, W, W, W],
]

ROWS = len(MAZE)
COLS = len(MAZE[0])


NODE_GRID = {
    "8":  ( 0, 0), "9":  ( 2, 0), "11": ( 4, 0), "18": (10, 0), "19": (11, 0), "B":  (12, 0),
    "10": ( 4, 1), "12": ( 6, 1), "13": ( 8, 1),
    "14": ( 8, 2), "17": (10, 2),
    "6":  ( 0, 2), "5":  ( 2, 2), "7":  ( 3, 2),
    "3":  ( 2, 3), "2":  ( 3, 3), "4":  ( 4, 3), "20": (10, 3), "21": (12, 3),
    "A":  ( 0, 8), "1":  ( 3, 8), "15": ( 8, 8), "16": (12, 8),
}

# ─────────────────────────────────────────────────────────────────────────────
#  SCREEN  — BIG window
# ─────────────────────────────────────────────────────────────────────────────
TILE    = 46
MAZE_W  = COLS * TILE
MAZE_H  = ROWS * TILE
TOP_H   = 72
PANEL_W = 320
WIN_W   = MAZE_W + PANEL_W
WIN_H   = MAZE_H + TOP_H
NODE_R  = 16

def node_px(gc, gr):
    return (gc * TILE + TILE // 2, TOP_H + gr * TILE + TILE // 2)

NODE_POS = {n: node_px(c, r) for n, (c, r) in NODE_GRID.items()}

# ─────────────────────────────────────────────────────────────────────────────
#  COLOURS
# ─────────────────────────────────────────────────────────────────────────────
C_BG        = ( 14,   8,  28)
C_OPEN      = ( 28,  16,  54)
C_WALL      = ( 62,  42,  98)
C_WALL_LT   = (108,  82, 160)
C_WALL_DK   = ( 38,  28,  62)
C_GRID      = ( 44,  28,  82)

C_VISITED   = (255,   0, 212)
C_VISITED_G = (130,   0, 110)
C_SOL       = (  0, 255, 178)
C_SOL_G     = (  0, 150, 100)
C_START     = ( 80, 255,  50)
C_GOAL      = (255, 230,   0)
C_EDGE      = ( 90,  62, 142)
C_NODE_DEF  = ( 42,  28,  88)
C_NODE_BD   = (122,  88, 202)

C_PANEL     = ( 10,   5,  22)
C_TOPBAR    = (  6,   4,  16)
C_WHITE     = (255, 255, 255)
C_GRAY      = (150, 140, 180)
C_LGRAY     = (220, 210, 255)
C_ACCENT    = (255,   0, 180)

BTN = {
    "BFS": (( 14,  40,  92), ( 22,  98, 232), ( 78, 188, 255)),
    "DFS": (( 50,  14,  88), (132,  28, 212), (202, 102, 255)),
    "A*":  (( 78,  50,   8), (202, 138,  10), (255, 202,  48)),
}

# ─────────────────────────────────────────────────────────────────────────────
#  DRAW — MAZE
# ─────────────────────────────────────────────────────────────────────────────
def draw_maze(surf):
    for r in range(ROWS):
        for c in range(COLS):
            rx, ry = c*TILE, TOP_H + r*TILE
            if MAZE[r][c]:
                pygame.draw.rect(surf, C_WALL, (rx, ry, TILE, TILE))
                pygame.draw.line(surf, C_WALL_LT,(rx,ry),(rx+TILE-1,ry),2)
                pygame.draw.line(surf, C_WALL_LT,(rx,ry),(rx,ry+TILE-1),2)
                pygame.draw.line(surf, C_WALL_DK,(rx+TILE-1,ry),(rx+TILE-1,ry+TILE-1),2)
                pygame.draw.line(surf, C_WALL_DK,(rx,ry+TILE-1),(rx+TILE-1,ry+TILE-1),2)
            else:
                pygame.draw.rect(surf, C_OPEN, (rx, ry, TILE, TILE))
                pygame.draw.rect(surf, C_GRID, (rx, ry, TILE, TILE), 1)
    pygame.draw.rect(surf, C_ACCENT, (0, TOP_H, MAZE_W, MAZE_H), 3)

# ─────────────────────────────────────────────────────────────────────────────
#  DRAW — EDGES
# ─────────────────────────────────────────────────────────────────────────────
def draw_edges(surf):
    drawn = set()
    for n, nbs in GRAPH.items():
        if n not in NODE_POS: continue
        x1, y1 = NODE_POS[n]
        for nb in nbs:
            if nb not in NODE_POS: continue
            key = tuple(sorted([n, nb]))
            if key in drawn: continue
            drawn.add(key)
            x2, y2 = NODE_POS[nb]
            pygame.draw.line(surf, C_EDGE, (x1,y1), (x2,y2), 2)

# ─────────────────────────────────────────────────────────────────────────────
#  DRAW — NODES
# ─────────────────────────────────────────────────────────────────────────────
def node_col(n, vis, sol):
    if n == START: return C_START
    if n == GOAL:  return C_GOAL
    if n in sol:   return C_SOL
    if n in vis:   return C_VISITED
    return C_NODE_DEF

def glow_circle(surf, cx, cy, col, radius, alpha=60):
    s = pygame.Surface((radius*2, radius*2), pygame.SRCALPHA)
    pygame.draw.circle(s, (*col, alpha), (radius, radius), radius)
    surf.blit(s, (cx-radius, cy-radius))

def draw_nodes(surf, vis, sol, fnod):
    for n, (nx, ny) in NODE_POS.items():
        col = node_col(n, vis, sol)
        if n in sol:
            glow_circle(surf, nx, ny, C_SOL_G, NODE_R*2, 80)
        elif n in vis and n not in (START, GOAL):
            glow_circle(surf, nx, ny, C_VISITED_G, NODE_R+10, 62)
        pygame.draw.circle(surf, col, (nx, ny), NODE_R)
        pygame.draw.circle(surf, C_NODE_BD, (nx, ny), NODE_R, 2)
        t = fnod.render(n, True, C_WHITE)
        surf.blit(t, (nx - t.get_width()//2, ny - t.get_height()//2))

# ─────────────────────────────────────────────────────────────────────────────
#  DRAW — ROBOT (animated sci-fi bot)
# ─────────────────────────────────────────────────────────────────────────────
def draw_robot(surf, node, frame):
    if node is None or node not in NODE_POS: return
    nx, ny = NODE_POS[node]
    bob = int(math.sin(frame * 0.09) * 4)
    cx, cy = nx, ny - NODE_R - 30 + bob

    # drop shadow
    sh = pygame.Surface((40, 12), pygame.SRCALPHA)
    pygame.draw.ellipse(sh, (0,0,0,90), (0,0,40,12))
    surf.blit(sh, (cx-20, ny - NODE_R))

    # thruster pulse
    ta = int(72 + 58 * math.sin(frame * 0.25))
    tg = pygame.Surface((22, 14), pygame.SRCALPHA)
    pygame.draw.ellipse(tg, (80, 200, 255, ta), (0,0,22,14))
    surf.blit(tg, (cx-11, cy+25))

    # body
    body = pygame.Rect(cx-13, cy+6, 26, 20)
    pygame.draw.rect(surf, (20, 58, 152), body, border_radius=6)
    pygame.draw.rect(surf, (62, 142, 255), body, 2, border_radius=6)
    pygame.draw.rect(surf, (36, 92, 198), pygame.Rect(cx-7,cy+9,14,10), border_radius=2)

    # head
    head = pygame.Rect(cx-11, cy-13, 22, 20)
    pygame.draw.rect(surf, (15, 44, 125), head, border_radius=5)
    pygame.draw.rect(surf, (62, 142, 255), head, 2, border_radius=5)

    # visor
    pygame.draw.rect(surf, (0, 192, 238), pygame.Rect(cx-9,cy-8,18,6), border_radius=2)

    # eyes
    blink = (frame % 80) < 4
    ec = (255, 245, 78)
    if not blink:
        pygame.draw.circle(surf, ec, (cx-4, cy-1), 3)
        pygame.draw.circle(surf, ec, (cx+5, cy-1), 3)
    else:
        pygame.draw.line(surf, ec, (cx-7,cy-1),(cx-1,cy-1), 1)
        pygame.draw.line(surf, ec, (cx+2, cy-1),(cx+8,cy-1), 1)

    # antenna
    sway = int(math.sin(frame * 0.14) * 5)
    tip_x, tip_y = cx + sway, cy - 23
    pygame.draw.line(surf, (108, 168, 255), (cx, cy-13), (tip_x, tip_y), 2)
    pulse = abs(math.sin(frame * 0.1))
    orb_col = (int(78 + 177*pulse), int(188 + 67*pulse), 255)
    pygame.draw.circle(surf, orb_col, (tip_x, tip_y), 5)
    pygame.draw.circle(surf, C_WHITE,  (tip_x, tip_y), 5, 1)

    # shoulder pods
    for sx in (cx-17, cx+11):
        pygame.draw.rect(surf, (30, 72, 162), pygame.Rect(sx,cy+7,7,10), border_radius=2)
        pygame.draw.rect(surf, (62,142,255),  pygame.Rect(sx,cy+7,7,10), 1, border_radius=2)

    # legs
    for lx in (cx-8, cx+2):
        pygame.draw.rect(surf, (18, 52, 142), pygame.Rect(lx,cy+26,7,9), border_radius=2)

# ─────────────────────────────────────────────────────────────────────────────
#  DRAW — TOP BAR
# ─────────────────────────────────────────────────────────────────────────────
def draw_topbar(surf, ftitle, fsml, algo, speed, paused, buttons, mouse_pos):
    pygame.draw.rect(surf, C_TOPBAR, (0, 0, WIN_W, TOP_H))
    for i in range(5):
        a = 1 - i/5
        lc = tuple(int(c*a) for c in C_ACCENT)
        pygame.draw.line(surf, lc, (0, TOP_H-5+i), (WIN_W, TOP_H-5+i))

    t = ftitle.render("MAZE SOLVING ROBOT  ·  A → B", True, C_WHITE)
    surf.blit(t, (16, 12))

    sc = (255, 200, 50) if paused else (68, 228, 108)
    st = "  PAUSED" if paused else "  RUNNING"
    ss = fsml.render(f"{'⏸' if paused else '▶'}{st}   |   Speed: {speed}", True, sc)
    surf.blit(ss, (16, 40))

    for i, name in enumerate(["BFS", "DFS", "A*"]):
        rect   = buttons[i]
        off_bg, on_bg, txt_col = BTN[name]
        is_on  = (name == algo)
        hover  = rect.collidepoint(mouse_pos)
        bg = on_bg if is_on else (tuple(min(v+28,255) for v in off_bg) if hover else off_bg)
        pygame.draw.rect(surf, bg, rect, border_radius=10)
        bc = txt_col if is_on else ((118,128,162) if hover else (52,66,102))
        pygame.draw.rect(surf, bc, rect, 2, border_radius=10)
        if is_on:
            gs = pygame.Surface((rect.w+12, rect.h+12), pygame.SRCALPHA)
            pygame.draw.rect(gs, (*txt_col, 48), (0,0,rect.w+12,rect.h+12), border_radius=13)
            surf.blit(gs, (rect.x-6, rect.y-6))
        ls = ftitle.render(name, True, txt_col if is_on else C_LGRAY)
        surf.blit(ls, (rect.x+rect.w//2-ls.get_width()//2,
                       rect.y+rect.h//2-ls.get_height()//2))

# ─────────────────────────────────────────────────────────────────────────────
#  DRAW — SIDE PANEL
# ─────────────────────────────────────────────────────────────────────────────
def draw_panel(surf, algo, phase, vis_cnt, path_len,
               ord_list, sol_list, fbig, fsml, fmed):
    px = MAZE_W
    pygame.draw.rect(surf, C_PANEL, (px, 0, PANEL_W, WIN_H))
    pygame.draw.line(surf, C_ACCENT, (px, 0), (px, WIN_H), 2)

    x, y = px+16, 12
    def ln(text, col=C_WHITE, f=None, gap=4):
        nonlocal y
        f = f or fsml
        s = f.render(text, True, col)
        surf.blit(s, (x, y))
        y += s.get_height() + gap
    def div():
        nonlocal y
        pygame.draw.line(surf,(46,58,90),(x,y),(x+PANEL_W-32,y),1)
        y += 8

    # algo banner
    _, on_bg, txt_col = BTN[algo]
    pygame.draw.rect(surf, on_bg,   pygame.Rect(px+3,y,PANEL_W-6,42), border_radius=6)
    pygame.draw.rect(surf, txt_col, pygame.Rect(px+3,y,PANEL_W-6,42), 2, border_radius=6)
    ab = fbig.render(algo, True, txt_col)
    surf.blit(ab, (px+PANEL_W//2-ab.get_width()//2, y+9)); y += 52

    # phase pill
    pm = {
        "idle":      ((152,152,152),(30,34,50)),
        "Exploring": ((255,182,28),(52,38,6)),
        "Tracing":   ((52,218,102),(6,44,14)),
        "Done!":     ((255,208,0),(50,44,0)),
        "No path":   ((238,50,66),(50,8,10)),
    }
    pc, pbg = pm.get(phase, (C_WHITE, C_PANEL))
    pr = pygame.Rect(x, y, PANEL_W-32, 28)
    pygame.draw.rect(surf, pbg, pr, border_radius=12)
    pygame.draw.rect(surf, pc,  pr, 1, border_radius=12)
    ps = fsml.render(f"  Phase: {phase}", True, pc)
    surf.blit(ps, (x+10, y+6)); y += 38

    ln("STATS", C_GRAY, fmed); y += 2
    ln(f"Explored : {vis_cnt} nodes")
    ln(f"Path len : {path_len if path_len is not None else chr(8212)}",
       (255,210,50) if path_len is not None else C_GRAY)
    y += 5; div()

    ln("LEGEND", C_GRAY, fmed); y += 2
    for col, lbl in [
        (C_START,   "Start  (A)"),
        (C_GOAL,    "Goal   (B)"),
        (C_VISITED, "Explored"),
        (C_SOL,     "Solution path"),
        ((25, 72, 185), "Robot"),
    ]:
        pygame.draw.circle(surf, col, (x+7, y+8), 6)
        surf.blit(fsml.render(lbl, True, C_LGRAY), (x+18, y+1))
        y += 20
    y += 4; div()

    ln("EXPLORED ORDER", C_GRAY, fmed); y += 2
    for i in range(0, len(ord_list), 6):
        ln(" > ".join(ord_list[i:i+6]), (122, 180, 255), gap=2)
    y += 4

    if sol_list:
        ln("SOLUTION PATH", C_GRAY, fmed); y += 2
        for i in range(0, len(sol_list), 6):
            ln(" > ".join(sol_list[i:i+6]), (255, 210, 50), gap=2)
        y += 4
    div()

    ln("CONTROLS", C_GRAY, fmed); y += 2
    for line in ["Click BFS / DFS / A* to switch",
                 "[SPACE] pause / resume",
                 "[R] reset      [ESC] quit",
                 "[UP / DOWN] speed"]:
        ln(line, (98, 112, 152), gap=3)

# ─────────────────────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────────────────────
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption("Maze Solving Robot – Exercise 3")
    clock = pygame.time.Clock()

    ftitle = pygame.font.SysFont("Verdana", 16, bold=True)
    fbig   = pygame.font.SysFont("Verdana", 22, bold=True)
    fmed   = pygame.font.SysFont("Verdana", 11, bold=True)
    fsml   = pygame.font.SysFont("Verdana", 11)
    fnod   = pygame.font.SysFont("Verdana", 12, bold=True)

    ALGOS = {0:("BFS",bfs), 1:("DFS",dfs), 2:("A*",astar)}
    ai = 2  # default A*

    # Buttons in top bar
    btn_w, btn_h = 62, 32
    btn_y = (TOP_H - btn_h) // 2
    gap   = 10
    bx    = WIN_W - PANEL_W - (btn_w*3 + gap*2) - 20
    buttons = [pygame.Rect(bx + i*(btn_w+gap), btn_y, btn_w, btn_h)
               for i in range(3)]

    path = order = None
    vis_set = sol_set = set()
    ord_list = sol_list = []
    robot = START; step = sstep = 0
    phase = "idle"; paused = False; speed = 4
    frame = 0

    def reset():
        nonlocal path,order,vis_set,sol_set,ord_list,sol_list
        nonlocal robot,step,sstep,phase,paused
        _,fn = ALGOS[ai]
        path,order = fn(START,GOAL)
        vis_set=set(); sol_set=set()
        ord_list=[]; sol_list=[]
        robot=START; step=sstep=0
        phase="Exploring"; paused=False

    reset()

    while True:
        clock.tick(60)
        frame += 1
        mouse_pos = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if   event.key == pygame.K_ESCAPE: pygame.quit(); sys.exit()
                elif event.key == pygame.K_SPACE:  paused = not paused
                elif event.key == pygame.K_r:      reset()
                elif event.key == pygame.K_UP:     speed = min(12, speed+1)
                elif event.key == pygame.K_DOWN:   speed = max(1,  speed-1)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for i, rect in enumerate(buttons):
                    if rect.collidepoint(event.pos):
                        ai = i; reset()

        if not paused:
            ticks = max(3, 28 - speed*2)
            if frame % ticks == 0:
                if phase == "Exploring":
                    if step < len(order):
                        n = order[step]; step += 1
                        vis_set.add(n); ord_list.append(n); robot = n
                    else:
                        phase = "Tracing" if path else "No path"
                elif phase == "Tracing":
                    if sstep < len(path):
                        n = path[sstep]; sstep += 1
                        sol_set.add(n); sol_list.append(n); robot = n
                    else:
                        phase = "Done!"

        screen.fill(C_BG)
        draw_topbar(screen, ftitle, fsml, ALGOS[ai][0], speed, paused,
                    buttons, mouse_pos)
        draw_maze(screen)
        draw_edges(screen)
        draw_nodes(screen, vis_set, sol_set, fnod)
        draw_robot(screen, robot, frame)
        draw_panel(screen, ALGOS[ai][0], phase,
                   len(vis_set),
                   len(path)-1 if path else None,
                   ord_list, sol_list, fbig, fsml, fmed)
        pygame.display.flip()

if __name__ == "__main__":
    main()
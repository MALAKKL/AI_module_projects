import time
import math
from board import get_valid_cols, drop_disc, check_win, is_draw, P1, AI
from heuristic import get_heuristic

# Time budget for IDDFS (Advanced difficulty only)
IDDFS_TIME_LIMIT = 5.0   # seconds


# ── Core Minimax + Alpha-Beta ─────────────────────────────────────────────────

def minimax(board, depth, alpha, beta, maximizing, difficulty):
   
    # ── Terminal / depth-limit checks ────────────────────────────────────────
    if check_win(board, AI):
        return {"score": 100_000 + depth}      # winning sooner is better
    if check_win(board, P1):
        return {"score": -100_000 - depth}     # losing sooner is worse
    if is_draw(board) or depth == 0:
        return {"score": get_heuristic(board, AI, difficulty)
                       - get_heuristic(board, P1, difficulty)}

    cols = get_valid_cols(board)
    best_col = cols[0]

    if maximizing:
        best = -math.inf
        for col in cols:
            nb = drop_disc(board, col, AI)
            result = minimax(nb, depth - 1, alpha, beta, False, difficulty)
            if result["score"] > best:
                best = result["score"]
                best_col = col
            alpha = max(alpha, best)
            if alpha >= beta:       # β cut-off
                break
        return {"score": best, "col": best_col}
    else:
        best = math.inf
        for col in cols:
            nb = drop_disc(board, col, P1)
            result = minimax(nb, depth - 1, alpha, beta, True, difficulty)
            if result["score"] < best:
                best = result["score"]
                best_col = col
            beta = min(beta, best)
            if alpha >= beta:       # α cut-off
                break
        return {"score": best, "col": best_col}


# ── Iterative Deepening (Extra Credit) ───────────────────────────────────────

def minimax_iddfs(board, difficulty, time_limit=IDDFS_TIME_LIMIT):
    
    deadline = time.time() + time_limit
    best_col = get_valid_cols(board)[0]   # fallback
    depth = 1

    while time.time() < deadline:
        try:
            result = minimax(board, depth, -math.inf, math.inf, True, difficulty)
            best_col = result["col"]
            # If we already found a definitive win, no need to go deeper
            if abs(result["score"]) >= 100_000:
                break
        except Exception:
            break
        depth += 1
        # Hard cap so it doesn't hang on an empty board
        if depth > 12:
            break

    return {"col": best_col, "depth_reached": depth - 1}


# ── Public entry point ────────────────────────────────────────────────────────

DEPTH_MAP = {
    "beginner": 2,
    "intermediate": 4,
    "advanced": None,   # uses IDDFS
}


def get_best_move(board, difficulty):
   
    if difficulty == "advanced":
        return minimax_iddfs(board, difficulty)
    depth = DEPTH_MAP[difficulty]
    return minimax(board, depth, -math.inf, math.inf, True, difficulty)
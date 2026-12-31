

from board import ROWS, COLS, EMPTY, P1, AI


def score_window(window, player):
   
    opp = P1 if player == AI else AI
    pc = window.count(player)
    oc = window.count(opp)
    ec = window.count(EMPTY)

    if pc == 4:
        return 1000
    if pc == 3 and ec == 1:
        return 10
    if pc == 2 and ec == 2:
        return 3
    if oc == 3 and ec == 1:
        return -80
    if oc == 2 and ec == 2:
        return -2
    return 0


# ── Level 1: Basic ────────────────────────────────────────────────────────────

def heuristic_basic(board, player):
  
    opp = P1 if player == AI else AI
    score = 0
    for r in range(ROWS):
        for c in range(COLS - 3):
            window = [board[r][c + i] for i in range(4)]
            if window.count(player) == 4:
                score += 1000
            if window.count(opp) == 4:
                score -= 1000
    return score


# ── Level 2: Positional ───────────────────────────────────────────────────────

def heuristic_positional(board, player):
    
    score = 0
    mid = COLS // 2

    # Centre column preference
    for r in range(ROWS):
        if board[r][mid] == player:
            score += 3

    # Horizontal
    for r in range(ROWS):
        for c in range(COLS - 3):
            score += score_window([board[r][c + i] for i in range(4)], player)

    # Vertical
    for c in range(COLS):
        for r in range(ROWS - 3):
            score += score_window([board[r + i][c] for i in range(4)], player)

    # Diagonal down-right
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            score += score_window([board[r + i][c + i] for i in range(4)], player)

    # Diagonal down-left
    for r in range(ROWS - 3):
        for c in range(3, COLS):
            score += score_window([board[r + i][c - i] for i in range(4)], player)

    return score


# ── Level 3: Strategic ────────────────────────────────────────────────────────

def heuristic_strategic(board, player):
   
    score = heuristic_positional(board, player)
    mid = COLS // 2
    for c in range(COLS):
        dist = abs(c - mid)
        for r in range(ROWS):
            if board[r][c] == player:
                score += (3 - dist)   # +3 centre, +2 adjacent, +1 next, +0 edge
    return score


# ── Dispatcher ────────────────────────────────────────────────────────────────

def get_heuristic(board, player, difficulty):
    """Return the heuristic score for `player` at the selected difficulty."""
    if difficulty == "beginner":
        return heuristic_basic(board, player)
    if difficulty == "intermediate":
        return heuristic_positional(board, player)
    return heuristic_strategic(board, player)
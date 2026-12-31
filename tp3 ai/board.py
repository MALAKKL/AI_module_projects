ROWS = 6
COLS = 7
EMPTY = 0
P1 = 1
AI = 2

def new_board():

    return [[EMPTY] * COLS for _ in range(ROWS)]


def is_valid_col(board, col):
   
    return board[0][col] == EMPTY


def get_valid_cols(board):
    
    center_order = [3, 2, 4, 1, 5, 0, 6]
    return [c for c in center_order if is_valid_col(board, c)]


def get_next_row(board, col):
    
    for r in range(ROWS - 1, -1, -1):
        if board[r][col] == EMPTY:
            return r
    return -1


def drop_disc(board, col, player):
   

    row = get_next_row(board, col)
    if row < 0:
        return None
    new = [r[:] for r in board]   
    new[row][col] = player
    return new


def check_win(board, player):
   

    for r in range(ROWS):
        for c in range(COLS - 3):
            if all(board[r][c + i] == player for i in range(4)):
                return [(r, c + i) for i in range(4)]
    # Vertical
    for r in range(ROWS - 3):
        for c in range(COLS):
            if all(board[r + i][c] == player for i in range(4)):
                return [(r + i, c) for i in range(4)]
    # Diagonal down-right
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            if all(board[r + i][c + i] == player for i in range(4)):
                return [(r + i, c + i) for i in range(4)]
    # Diagonal down-left
    for r in range(ROWS - 3):
        for c in range(3, COLS):
            if all(board[r + i][c - i] == player for i in range(4)):
                return [(r + i, c - i) for i in range(4)]
    return None


def is_draw(board):
    
    return all(board[0][c] != EMPTY for c in range(COLS))


def print_board(board):
   
    print("\n  " + "  ".join(str(c) for c in range(COLS)))
    symbols = {EMPTY: ".", P1: "X", AI: "O"}
    for row in board:
        print("| " + "  ".join(symbols[cell] for cell in row) + " |")
    print()
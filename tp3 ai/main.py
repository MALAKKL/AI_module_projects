from board import new_board, drop_disc, check_win, is_draw, print_board, P1, AI
from players import HumanPlayer, AIPlayer


DIFFICULTIES = ["beginner", "intermediate", "advanced"]
DIFFICULTY_INFO = {
    "beginner":     "Depth 2  · Basic heuristic      · Looks for immediate wins/blocks",
    "intermediate": "Depth 4  · Positional heuristic  · Understands centre control",
    "advanced":     "IDDFS 5s · Strategic heuristic   · Searches as deep as time allows",
}


def choose_difficulty():
    """Ask the user to pick a difficulty and return the string key."""
    print("\n┌─────────────────────────────────────────────────────┐")
    print("│            CONNECT FOUR  ·  Adversarial AI           │")
    print("└─────────────────────────────────────────────────────┘\n")
    print("Select difficulty:\n")
    for i, d in enumerate(DIFFICULTIES, 1):
        print(f"  [{i}] {d.capitalize():15} {DIFFICULTY_INFO[d]}")
    print()
    while True:
        choice = input("Enter 1, 2 or 3: ").strip()
        if choice in ("1", "2", "3"):
            return DIFFICULTIES[int(choice) - 1]
        print("  Please enter 1, 2, or 3.")


def play_game(difficulty, scores):
   

    board = new_board()
    human = HumanPlayer(name="You (X)")
    ai = AIPlayer(difficulty=difficulty, name="AI  (O)")

   
    current_player = P1
    players = {P1: human, AI: ai}
    player_ids = {P1: "p1", AI: "ai"}

    print(f"\n  Difficulty: {difficulty.upper()}")
    print("  You are X  ·  AI is O\n")
    print_board(board)

    while True:
        player_obj = players[current_player]
        col = player_obj.get_move(board)
        board = drop_disc(board, col, current_player)
        print_board(board)

        win_cells = check_win(board, current_player)
        if win_cells:
            if current_player == P1:
                print("  ★  You win! Well played.\n")
                scores["p1"] += 1
            else:
                print("  ✗  AI wins! Better luck next time.\n")
                scores["ai"] += 1
            break

        if is_draw(board):
            print("  It's a draw!\n")
            scores["draw"] += 1
            break

        # Switch turns
        current_player = AI if current_player == P1 else P1

    print(f"  Score  →  You: {scores['p1']}  |  AI: {scores['ai']}  |  Draws: {scores['draw']}")
    again = input("\n  Play again? (y/n): ").strip().lower()
    return again == "y"


def main():
    difficulty = choose_difficulty()
    scores = {"p1": 0, "ai": 0, "draw": 0}
    while True:
        if not play_game(difficulty, scores):
            print("\n  Thanks for playing!\n")
            break


if __name__ == "__main__":
    main()
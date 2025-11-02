import random
from functools import lru_cache
from typing import List, Tuple, Optional

# ============ Helpers ============

def draw_heaps(heaps: List[int]) -> None:
    print("\nCurrent heaps:")
    for i, h in enumerate(heaps, 1):
        bar = "#" * min(h, 40)
        end = "" if h <= 40 else f" (+{h-40})"
        print(f"  Heap {i}: {h:>2} | {bar}{end}")
    print()

def nonzero_indices(heaps: List[int]) -> List[int]:
    return [i for i, h in enumerate(heaps) if h > 0]

def nim_sum(heaps: List[int]) -> int:
    x = 0
    for h in heaps:
        x ^= h
    return x

def read_move(heaps: List[int], player: str, max_take: Optional[int]) -> Tuple[int, int]:
    """Return (heap_idx, remove_count), where heap_idx is 0-based."""
    tip = f" (max {max_take} per move)" if max_take else ""
    while True:
        s = input(f"{player}'s turn{tip}. Enter: <heap_index> <count>; or q to quit: ").strip().lower()
        if s in ("q", "quit", "exit"):
            raise KeyboardInterrupt
        parts = s.split()
        if len(parts) != 2 or not all(p.isdigit() for p in parts):
            print("Example: 2 1   (take 1 from heap #2)")
            continue
        hi, rc = map(int, parts)
        if not (1 <= hi <= len(heaps)):
            print("Invalid heap index.")
            continue
        if rc <= 0:
            print("Count must be positive.")
            continue
        if max_take and rc > max_take:
            print(f"This game caps each move at {max_take}.")
            continue
        if heaps[hi-1] < rc:
            print("Not enough matches in that heap.")
            continue
        return hi-1, rc

# ============ AI (Easy / Optimal) ============

def ai_easy(heaps: List[int], max_take: Optional[int]) -> Tuple[int, int]:
    """Easy: pick the largest heap and remove a random 1..cap."""
    idxs = nonzero_indices(heaps)
    hi = max(idxs, key=lambda i: heaps[i])
    cap = heaps[hi] if not max_take else min(max_take, heaps[hi])
    rc = random.randint(1, cap)
    return hi, rc

# ---- Normal rules: unlimited = classic Nim; cap==2 = 'mod-3 Nim' optimal ----

def ai_optimal_normal(heaps: List[int], max_take: Optional[int]) -> Tuple[int, int]:
    if not max_take:
        # Classic Nim: move to nim-sum = 0
        x = nim_sum(heaps)
        if x == 0:
            return ai_easy(heaps, max_take)
        for i, h in enumerate(heaps):
            t = h ^ x
            if t < h:
                return i, h - t
        return ai_easy(heaps, max_take)

    if max_take == 2:
        # 'mod-3 Nim': XOR of (heap % 3); remove 1 or 2 to make XOR zero
        mods = [h % 3 for h in heaps]
        x = 0
        for m in mods:
            x ^= m
        if x == 0:
            return ai_easy(heaps, max_take)
        for i, h in enumerate(heaps):
            n = h % 3
            target = n ^ x
            if h >= 1 and ((n - 1) % 3) == target:
                return i, 1
            if h >= 2 and ((n - 2) % 3) == target:
                return i, 2
        return ai_easy(heaps, max_take)

    # Other caps: fallback to easy
    return ai_easy(heaps, max_take)

# ---- Misère rules: cap==None uses classic misère strategy; cap==2 uses cached search ----

def ai_optimal_misere_unlimited(heaps: List[int]) -> Tuple[int, int]:
    """Classic misère Nim (unlimited take)."""
    nz = nonzero_indices(heaps)
    ones = sum(1 for h in heaps if h == 1)
    big_idxs = [i for i, h in enumerate(heaps) if h > 1]

    if len(big_idxs) == 0:
        # Only 1's remain: leave opponent an odd number of 1's
        i = nz[0]
        return i, 1

    if len(big_idxs) >= 2:
        # Play like normal Nim
        return ai_optimal_normal(heaps, None)

    # Exactly one heap > 1
    i = big_idxs[0]
    if ones % 2 == 1:
        # Clear the big heap
        return i, heaps[i]
    else:
        # Reduce the big heap to 1
        return i, heaps[i] - 1

def ai_optimal_misere_capped2(heaps: List[int]) -> Tuple[int, int]:
    """Misère with cap=2: exact cached search (optimal for small states)."""
    def norm(state: Tuple[int, ...]) -> Tuple[int, ...]:
        return tuple(sorted([x for x in state if x > 0]))

    @lru_cache(None)
    def winning(state: Tuple[int, ...]) -> bool:
        # Misère: empty state => player to move wins (opponent just took the last and loses)
        if not state:
            return True
        L = list(state)
        for idx, h in enumerate(L):
            for rc in (1, 2):
                if h >= rc:
                    nl = L.copy()
                    nl[idx] = h - rc
                    nxt = norm(tuple(nl))
                    if not winning(nxt):
                        return True
        return False

    # Find a winning move in the original heap order (if any)
    for i, h in enumerate(heaps):
        for rc in (1, 2):
            if h >= rc:
                nl = heaps.copy()
                nl[i] = h - rc
                if not winning(tuple(sorted([x for x in nl if x > 0]))):
                    return i, rc
    # No winning move found: random legal move
    return ai_easy(heaps, 2)

def ai_optimal_misere(heaps: List[int], max_take: Optional[int]) -> Tuple[int, int]:
    if not max_take:
        return ai_optimal_misere_unlimited(heaps)
    if max_take == 2:
        return ai_optimal_misere_capped2(heaps)
    return ai_easy(heaps, max_take)

# ============ Game Flow ============

def someone_wins_after_move(heaps: List[int], misere: bool, current_player: str, next_player: str) -> bool:
    """Call after a legal move is applied."""
    if any(h > 0 for h in heaps):
        return False
    if not misere:
        print(f"All cleared! {current_player} wins 🎉")
    else:
        print(f"All cleared! Misère (last move loses), so {next_player} wins 🎉")
    return True

def choose_mode() -> Tuple[str, bool, Optional[int], str]:
    print("Choose mode:\n  1) Human vs AI\n  2) Human vs Human")
    while True:
        m = input("Enter 1 or 2 (default 1): ").strip() or "1"
        if m in ("1", "2"):
            break
        print("Invalid choice.")

    print("\nRules:\n  1) Normal (taking the last wins)\n  2) Misère (taking the last loses)")
    while True:
        r = input("Enter 1 or 2 (default 1): ").strip() or "1"
        if r in ("1", "2"):
            break
        print("Invalid choice.")
    misere = (r == "2")

    print("\nPer-move cap:\n  1) Max 2 per move (recommended)\n  2) Unlimited (classic Nim)")
    while True:
        c = input("Enter 1 or 2 (default 1): ").strip() or "1"
        if c in ("1", "2"):
            max_take = 2 if c == "1" else None
            break
        print("Invalid choice.")

    ai_level = "none"
    if m == "1":
        print("\nAI difficulty:\n  1) Easy (random)\n  2) Optimal / Strong")
        while True:
            a = input("Enter 1 or 2 (default 2): ").strip() or "2"
            if a in ("1", "2"):
                ai_level = "easy" if a == "1" else "optimal"
                break
            print("Invalid choice.")
    return m, misere, max_take, ai_level

def choose_heaps() -> List[int]:
    print("\nInitial heaps:\n  1) Classic [3, 5, 7]\n  2) Random (3–5 heaps, each 1–9)\n  3) Custom (e.g., 1 4 6)")
    while True:
        s = input("Enter 1/2/3 (default 1): ").strip() or "1"
        if s not in ("1", "2", "3"):
            print("Invalid choice.")
            continue
        if s == "1":
            return [3, 5, 7]
        if s == "2":
            k = random.randint(3, 5)
            return [random.randint(1, 9) for _ in range(k)]
        # Custom
        line = input("Enter heap sizes (space-separated positive integers): ").strip()
        try:
            heaps = [int(x) for x in line.split() if int(x) > 0]
            if not heaps:
                raise ValueError
            return heaps
        except Exception:
            print("Invalid format. Try again.")

def main():
    print("=== Nim (Matchstick Heaps) — Terminal Edition v2 ===")
    print("Each turn: choose one heap and remove >=1 matches.")
    print("  - Normal: the player who takes the last match WINS;")
    print("  - Misère: the player who takes the last match LOSES.\n")

    mode, misere, max_take, ai_level = choose_mode()
    heaps = choose_heaps()
    print(f"\nGame start! Rule: {'Misère' if misere else 'Normal'}; Cap: {'≤2 per move' if max_take==2 else 'Unlimited'}; Heaps: {heaps}\n")

    # Turn order
    if mode == "1":
        p1 = input("Your name (default You): ").strip() or "You"
        who_first = (input("Move first? y/n (default y): ").strip().lower() or "y")
        human_first = (who_first == "y")
        human = p1
        ai_name = ("AI-Optimal" if ai_level == "optimal" else "AI-Easy")
        cur_name = human if human_first else ai_name
        nxt_name = ai_name if human_first else human
    else:
        p1 = input("Player 1 name (default Player1): ").strip() or "Player1"
        p2 = input("Player 2 name (default Player2): ").strip() or "Player2"
        cur_name, nxt_name = p1, p2

    try:
        while True:
            draw_heaps(heaps)
            # Decide a move
            if mode == "1":
                human_turn = (cur_name not in ("AI-Optimal", "AI-Easy"))
                if human_turn:
                    hi, rc = read_move(heaps, cur_name, max_take)
                else:
                    if ai_level == "optimal":
                        if misere:
                            hi, rc = ai_optimal_misere(heaps, max_take)
                        else:
                            hi, rc = ai_optimal_normal(heaps, max_take)
                    else:
                        hi, rc = ai_easy(heaps, max_take)
                    print(f"{cur_name} moves: take {rc} from heap #{hi+1}.")
            else:
                hi, rc = read_move(heaps, cur_name, max_take)

            heaps[hi] -= rc

            if someone_wins_after_move(heaps, misere, cur_name, nxt_name):
                break

            cur_name, nxt_name = nxt_name, cur_name

    except KeyboardInterrupt:
        print("\nGame exited.")

if __name__ == "__main__":
    main()

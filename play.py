"""Play against the bot in the terminal:  python play.py"""

from bluffbot.hand import Hand, load_strategy

NAMES = {"f": "fold", "k": "check", "c": "call", "r": "raise"}


def show(entry):
    who, verb = entry["who"], entry["word"]
    return f"  {who} {verb.rstrip('s') if who == 'You' else verb}"


def main():
    strategy = load_strategy()
    total, seat = 0, 0
    print("Six cards: two Jacks, two Queens, two Kings. You get one, the bot gets one,")
    print("and one board card comes after the first round. A pair with the board wins,")
    print("otherwise the higher card does. Type q to quit.\n")
    while True:
        hand = Hand(strategy, seat)
        shown = 0
        print(f"--- New hand. You hold {hand.deal[seat]} and act {['first', 'second'][seat]}. ---")
        board_shown = False
        while True:
            for entry in hand.log[shown:]:
                if entry["round"] == 2 and not board_shown:
                    print(f"  Board card: {hand.deal[2]}")
                    board_shown = True
                print(show(entry))
            shown = len(hand.log)
            if hand.over:
                break
            if hand.board and not board_shown:
                print(f"  Board card: {hand.board}")
                board_shown = True
            names = {a: NAMES[a] for a in hand.table.actions}
            if "k" in names:
                names["r"] = "bet"  # the first bet in a round is not a raise
            options = {name[0]: a for a, name in names.items()}
            prompt = ", ".join(f"[{name[0]}]{name[1:]}" for name in names.values())
            pick = input(f"  Pot {sum(hand.table.paid)}, {hand.to_call} to call. {prompt}? ")
            pick = pick.strip().lower()[:1]
            if pick == "q":
                print(f"You finished {total:+d} chips.")
                return
            if pick in options:
                hand.act(options[pick])
        total += hand.result()
        print(f"  Bot had {hand.deal[hand.bot]}. You {hand.result():+d}, total {total:+d}.")
        if any(entry["bluff"] for entry in hand.log):
            print("  The bot was bluffing!")
        print()
        seat = 1 - seat


if __name__ == "__main__":
    main()

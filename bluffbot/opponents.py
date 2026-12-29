"""Simple hand-written players to measure the AI against."""

from bluffbot.bluffs import win_chance


def _build(game, choose):
    """Make a policy by calling choose(card, board, actions) in every situation."""
    policy = {}

    def walk(deal, history):
        table = game.table(history)
        if not table.actions:
            return
        infoset = game.infoset(deal, history)
        cards = infoset.split(":")[0]
        policy[infoset] = choose(cards[0], cards[1:], table.actions)
        for action in table.actions:
            walk(deal, game.play(history, action))

    for deal, _ in game.deals():
        walk(deal, "")
    return policy


def random_player(game):
    return _build(game, lambda card, board, actions: {a: 1 / len(actions) for a in actions})


def always_call(game):
    return _build(game, lambda card, board, actions: {"c" if "c" in actions else "k": 1.0})


def honest_player(game):
    """Bets good hands, calls with average ones, gives up on weak ones. Never bluffs."""

    def choose(card, board, actions):
        chance = win_chance(game, card, board)
        if chance > 0.5 and "r" in actions:
            return {"r": 1.0}
        if "k" in actions:
            return {"k": 1.0}
        return {"c" if chance >= 0.5 else "f": 1.0}

    return _build(game, choose)

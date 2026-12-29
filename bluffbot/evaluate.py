"""Exact scores. Every deal and betting line is counted, so there is no sampling noise.

A policy is {infoset: {action: probability}}.
"""


def expected_value(game, policy0, policy1):
    """Average chips per hand for player 0."""

    def walk(deal, history):
        table = game.table(history)
        if not table.actions:
            return game.payoff(deal, history)
        policy = policy0 if table.player == 0 else policy1
        choices = policy[game.infoset(deal, history)]
        return sum(p * walk(deal, game.play(history, a)) for a, p in choices.items() if p > 0)

    return sum(chance * walk(deal, "") for deal, chance in game.deals())


def head_to_head(game, ours, theirs):
    """Our average chips per hand when both sides swap seats."""
    return (expected_value(game, ours, theirs) - expected_value(game, theirs, ours)) / 2


def best_response_value(game, policy, responder):
    """Chips per hand for a perfect opponent who knows the policy and sits in one seat.

    All deals move down the tree together. The responder cannot see the hidden card, so
    it must pick one action for all the deals that look the same from its seat.
    """

    def walk(history, reach):
        """reach: {deal: probability}. Returns {deal: probability-weighted chips}."""
        table = game.table(history)
        if not table.actions:
            sign = 1 if responder == 0 else -1
            return {d: sign * p * game.payoff(d, history) for d, p in reach.items()}

        if table.player != responder:
            total = dict.fromkeys(reach, 0.0)
            for action in table.actions:
                after = {
                    d: p * policy[game.infoset(d, history)].get(action, 0.0) if p else 0.0
                    for d, p in reach.items()
                }
                for d, value in walk(game.play(history, action), after).items():
                    total[d] += value
            return total

        options = [walk(game.play(history, a), reach) for a in table.actions]
        groups = {}
        for d in reach:
            groups.setdefault(game.infoset(d, history), []).append(d)
        best = {}
        for deals in groups.values():
            winner = max(options, key=lambda values: sum(values[d] for d in deals))
            best.update({d: winner[d] for d in deals})
        return best

    return sum(walk("", dict(game.deals())).values())


def exploitability(game, policy):
    """How much a perfect opponent wins per hand, averaged over seats. 0 is unbeatable."""
    return (best_response_value(game, policy, 0) + best_response_value(game, policy, 1)) / 2

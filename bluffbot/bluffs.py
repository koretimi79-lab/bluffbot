"""What counts as a bluff, and how often a policy does it.

A bluff is a bet or raise with a weak hand. A hand is weak when, using only what its
owner can see, it would win a showdown against a random card less than half the time.
The learner never sees this file. It is only used to measure what was learned.
"""

from functools import lru_cache
from itertools import permutations

from bluffbot.game import strength


@lru_cache(maxsize=None)
def win_chance(game, card, board=""):
    """Chance of winning a showdown against a random card. A tie counts as half."""
    unseen = list(game.deck)
    unseen.remove(card)
    if board:
        unseen.remove(board)
        futures = [(other, board) for other in unseen]
    elif game.has_board:
        futures = list(permutations(unseen, 2))
    else:
        futures = [(other, "") for other in unseen]
    points = 0  # count in halves so that exactly 50% stays exact
    for other, shown in futures:
        ours, theirs = strength(card, shown), strength(other, shown)
        points += 2 if ours > theirs else 1 if ours == theirs else 0
    return points / (2 * len(futures))


def is_weak(game, infoset):
    cards = infoset.split(":")[0]
    return win_chance(game, cards[0], cards[1:]) < 0.5


def is_bluff(game, infoset, action):
    return action == "r" and is_weak(game, infoset)


def bluff_stats(game, policy):
    """Measure bluffing when the policy plays itself, over every deal and line."""
    raises = bluffs = chances = 0.0

    def walk(deal, history, reach):
        nonlocal raises, bluffs, chances
        table = game.table(history)
        if not table.actions or reach == 0:
            return
        infoset = game.infoset(deal, history)
        choices = policy[infoset]
        if "r" in table.actions:
            p_raise = reach * choices.get("r", 0.0)
            raises += p_raise
            if is_weak(game, infoset):
                chances += reach
                bluffs += p_raise
        for action, prob in choices.items():
            walk(deal, game.play(history, action), reach * prob)

    for deal, chance in game.deals():
        walk(deal, "", chance)
    return {
        "weak_hand_bet_rate": bluffs / chances,        # weak and could bet: how often it did
        "share_of_bets_that_bluff": bluffs / raises if raises else 0.0,
    }

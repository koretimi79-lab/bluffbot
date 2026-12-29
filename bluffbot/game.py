"""The poker games. One class covers both, because they differ only in settings.

A deal is (player 0's card, player 1's card, board card). Kuhn poker has no board.
A history is a string of actions, with "/" where the board card is turned over:
    f = fold, k = check, c = call, r = bet or raise
"""

from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from itertools import permutations

ANTE = 1
RANKS = "JQK"  # weakest to strongest


@dataclass(frozen=True)
class Table:
    """Everything both players can see, worked out from the history."""

    player: int        # whose turn it is
    actions: str       # what they may do; empty when the hand is over
    paid: tuple        # chips each player has put in the pot
    round: int
    folded: int | None  # who folded, if anyone


@dataclass(frozen=True)
class Game:
    name: str
    deck: str
    bet_sizes: tuple   # one fixed bet size per betting round
    max_raises: int    # bets plus raises allowed in one round

    @property
    def has_board(self):
        return len(self.bet_sizes) > 1

    def deals(self):
        """Every possible deal with its probability. Suits never matter, so merge them."""
        cards = 3 if self.has_board else 2
        counts = Counter(permutations(self.deck, cards))
        total = sum(counts.values())
        return [((*deal, "")[:3], n / total) for deal, n in counts.items()]

    @lru_cache(maxsize=None)
    def table(self, history):
        paid = [ANTE, ANTE]
        rnd, player, raises, acted = 0, 0, 0, 0
        for action in history.replace("/", ""):
            if action == "f":
                return Table(player, "", tuple(paid), rnd, folded=player)
            if action == "c":
                paid[player] = paid[1 - player]
            if action == "r":
                paid[player] = paid[1 - player] + self.bet_sizes[rnd]
                raises += 1
            acted += 1
            player = 1 - player
            # A round ends when both have acted and the bets are level.
            if acted >= 2 and paid[0] == paid[1]:
                rnd, player, raises, acted = rnd + 1, 0, 0, 0
                if rnd == len(self.bet_sizes):
                    return Table(player, "", tuple(paid), rnd - 1, folded=None)
        actions = "fc" if paid[0] != paid[1] else "k"
        if raises < self.max_raises:
            actions += "r"
        return Table(player, actions, tuple(paid), rnd, folded=None)

    def play(self, history, action):
        """The history after an action, with "/" added when the board card comes."""
        after = history + action
        turned = self.table(after).round > self.table(history).round
        return after + "/" if turned else after

    def infoset(self, deal, history):
        """What the player to act knows: own card, board if shown, and the betting."""
        table = self.table(history)
        board = deal[2] if table.round == 1 else ""
        return f"{deal[table.player]}{board}:{history}"

    def payoff(self, deal, history):
        """Chips player 0 wins (negative if they lose) once the hand is over."""
        table = self.table(history)
        if table.folded is not None:
            return table.paid[1] if table.folded == 1 else -table.paid[0]
        ours, theirs = strength(deal[0], deal[2]), strength(deal[1], deal[2])
        if ours == theirs:
            return 0
        return table.paid[1] if ours > theirs else -table.paid[0]


def strength(card, board):
    """A pair with the board beats everything. Otherwise the higher card wins."""
    return (card == board, RANKS.index(card))


KUHN = Game("Kuhn poker", deck="JQK", bet_sizes=(1,), max_raises=1)
LEDUC = Game("Leduc hold'em", deck="JJQQKK", bet_sizes=(2, 4), max_raises=2)

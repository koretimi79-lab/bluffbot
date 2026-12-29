"""One hand of Leduc between a person and the bot. Used by the terminal and web apps."""

import json
import random
from pathlib import Path

from bluffbot.bluffs import is_bluff
from bluffbot.game import LEDUC

STRATEGY_FILE = Path(__file__).parent.parent / "results" / "strategy.json"


def load_strategy():
    return json.loads(STRATEGY_FILE.read_text())


class Hand:
    def __init__(self, strategy, person_seat, rng=random):
        self.strategy = strategy
        self.person = person_seat  # seat 0 acts first in both rounds
        self.bot = 1 - person_seat
        self.rng = rng
        self.deal = tuple(rng.sample(LEDUC.deck, 3))
        self.history = ""
        self.log = []  # one entry per action, for the display and the reveal
        self._let_bot_act()

    @property
    def table(self):
        return LEDUC.table(self.history)

    @property
    def over(self):
        return not self.table.actions

    @property
    def board(self):
        """The board card once it has been turned over, otherwise an empty string."""
        return self.deal[2] if self.table.round == 1 else ""

    @property
    def to_call(self):
        paid = self.table.paid
        return paid[self.bot] - paid[self.person]

    def act(self, action):
        if self.over or action not in self.table.actions:
            raise ValueError(f"cannot play {action!r} now")
        self._record(action)
        self._let_bot_act()

    def result(self):
        """Chips the person won, negative if they lost."""
        chips = LEDUC.payoff(self.deal, self.history)
        return chips if self.person == 0 else -chips

    def _let_bot_act(self):
        while not self.over and self.table.player == self.bot:
            # The infoset holds only the bot's own card and public information.
            choices = self.strategy[LEDUC.infoset(self.deal, self.history)]
            action = self.rng.choices(list(choices), weights=list(choices.values()))[0]
            self._record(action, choices)

    def _record(self, action, choices=None):
        infoset = LEDUC.infoset(self.deal, self.history)
        facing_bet = self.table.paid[0] != self.table.paid[1]
        words = {"f": "folds", "k": "checks", "c": "calls", "r": "raises" if facing_bet else "bets"}
        self.log.append({
            "who": "You" if choices is None else "Bot",
            "round": self.table.round + 1,
            "word": words[action],
            "action": action,
            "choices": choices,  # the bot's probabilities, shown only after the hand
            "bluff": choices is not None and is_bluff(LEDUC, infoset, action),
        })
        self.history = LEDUC.play(self.history, action)

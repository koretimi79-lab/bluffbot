"""Score our saved strategy with OpenSpiel, DeepMind's game library, as an outside check."""

import json
from pathlib import Path

import pytest

from bluffbot.evaluate import exploitability
from bluffbot.game import LEDUC

pyspiel = pytest.importorskip("pyspiel")
from open_spiel.python import policy as spiel_policy  # noqa: E402
from open_spiel.python.algorithms import exploitability as spiel_exploitability  # noqa: E402

STRATEGY = Path(__file__).parent.parent / "results" / "strategy.json"


def to_our_history(state):
    """OpenSpiel numbers its cards 0-5 and its actions fold=0, check/call=1, raise=2."""
    history, cards = "", []
    for move in state.full_history():
        if move.player == pyspiel.PlayerId.CHANCE:
            cards.append("JJQQKK"[move.action])
        elif move.action == 1:
            history = LEDUC.play(history, "c" if "c" in LEDUC.table(history).actions else "k")
        else:
            history = LEDUC.play(history, "f" if move.action == 0 else "r")
    return tuple((cards + [""])[:3]), history


def test_openspiel_agrees_on_exploitability():
    ours = json.loads(STRATEGY.read_text())
    game = pyspiel.load_game("leduc_poker")

    def action_probabilities(state):
        choices = ours[LEDUC.infoset(*to_our_history(state))]
        number = {"f": 0, "k": 1, "c": 1, "r": 2}
        return {number[a]: p for a, p in choices.items()}

    theirs = spiel_policy.tabular_policy_from_callable(game, action_probabilities)
    assert spiel_exploitability.exploitability(game, theirs) == pytest.approx(
        exploitability(LEDUC, ours), abs=1e-9
    )

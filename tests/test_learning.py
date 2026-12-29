"""Compare what the learner finds with answers that are known from theory."""

import pytest

from bluffbot.bluffs import bluff_stats, is_bluff, win_chance
from bluffbot.cfr import Trainer
from bluffbot.evaluate import best_response_value, expected_value, exploitability
from bluffbot.game import KUHN, LEDUC
from bluffbot.opponents import always_call, honest_player, random_player


@pytest.fixture(scope="module")
def kuhn():
    trainer = Trainer(KUHN)
    trainer.train(2000)
    return trainer.policy()


def test_kuhn_matches_theory(kuhn):
    assert expected_value(KUHN, kuhn, kuhn) == pytest.approx(-1 / 18, abs=1e-4)
    assert exploitability(KUHN, kuhn) < 1e-3
    # In every equilibrium the second player bluffs a Jack exactly one time in three,
    # and the first player bets a King three times as often as it bluffs a Jack.
    assert kuhn["J:k"]["r"] == pytest.approx(1 / 3, abs=0.01)
    assert kuhn["K:"]["r"] == pytest.approx(3 * kuhn["J:"]["r"], abs=0.03)


def test_kuhn_learns_to_bluff_from_an_honest_start(kuhn):
    honest = honest_player(KUHN)
    trainer = Trainer(KUHN, start=honest)
    trainer.train(1)
    assert bluff_stats(KUHN, trainer.policy())["weak_hand_bet_rate"] == 0
    trainer.train(1999)
    assert trainer.policy()["J:k"]["r"] == pytest.approx(1 / 3, abs=0.01)


def test_leduc_gets_close_to_its_known_value():
    trainer = Trainer(LEDUC)
    trainer.train(150)
    policy = trainer.policy()
    assert len(policy) == 288
    assert exploitability(LEDUC, policy) < 0.02
    assert expected_value(LEDUC, policy, policy) == pytest.approx(-0.0856, abs=0.01)


def test_banned_actions_are_never_played():
    trainer = Trainer(KUHN, forbid=lambda infoset, action: is_bluff(KUHN, infoset, action))
    trainer.train(50)
    assert bluff_stats(KUHN, trainer.policy())["weak_hand_bet_rate"] == 0


@pytest.mark.parametrize("make", [random_player, always_call, honest_player])
def test_best_response_is_at_least_as_good_as_any_other_reply(make):
    policy = make(LEDUC)
    for reply in (random_player(LEDUC), always_call(LEDUC), honest_player(LEDUC)):
        assert best_response_value(LEDUC, policy, 0) >= expected_value(LEDUC, reply, policy) - 1e-9
        assert best_response_value(LEDUC, policy, 1) >= -expected_value(LEDUC, policy, reply) - 1e-9


def test_win_chance():
    assert win_chance(KUHN, "J") == 0
    assert win_chance(LEDUC, "Q") == 0.5
    assert win_chance(LEDUC, "J", "J") == 1
    assert win_chance(LEDUC, "J", "K") == pytest.approx(0.5 / 4)  # ties a Jack, loses to the rest

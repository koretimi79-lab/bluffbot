import random
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import play
from bluffbot.game import LEDUC
from bluffbot.hand import Hand, load_strategy

STRATEGY = load_strategy()


def test_random_hands_finish_and_follow_the_rules():
    rng = random.Random(1)
    for n in range(500):
        hand = Hand(STRATEGY, person_seat=n % 2, rng=rng)
        while not hand.over:
            assert hand.table.player == hand.person
            hand.act(rng.choice(hand.table.actions))
        paid = hand.table.paid
        assert hand.result() in (0, paid[hand.bot], -paid[hand.person])


def test_illegal_action_is_refused():
    hand = Hand(STRATEGY, person_seat=0)
    with pytest.raises(ValueError):
        hand.act("c")  # nothing to call yet


def test_bot_cannot_use_the_persons_card():
    """Same bot card, betting and random numbers: the person's card must not matter."""

    class Fixed(random.Random):
        def sample(self, deck, count):
            return self.cards

    def log(person_card):
        rng = Fixed(3)
        rng.cards = [person_card, "Q", "J"]
        hand = Hand(STRATEGY, person_seat=0, rng=rng)
        while not hand.over:
            hand.act("k" if "k" in hand.table.actions else "c")
        return [entry["action"] for entry in hand.log]

    assert log("J") == log("Q") == log("K")


def test_terminal_game(monkeypatch, capsys):
    answers = iter(["c"] * 12 + ["x", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    play.main()
    assert "You finished" in capsys.readouterr().out


def test_web_app_plays_hands():
    app = AppTest.from_file(str(Path(__file__).parent.parent / "app.py"), default_timeout=30).run()
    for _ in range(25):
        assert not app.exception
        assert "Bluff!" not in " ".join(m.value for m in app.markdown) or app.session_state.hand.over
        app.button[0].click().run()
    assert app.session_state.hands > 3


def test_every_strategy_is_a_probability_distribution():
    for infoset, choices in STRATEGY.items():
        assert sum(choices.values()) == pytest.approx(1)
        assert "".join(choices) == LEDUC.table(infoset.split(":")[1]).actions

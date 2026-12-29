import pytest

from bluffbot.game import KUHN, LEDUC


def walk(game, history=""):
    yield history
    for action in game.table(history).actions:
        yield from walk(game, game.play(history, action))


@pytest.mark.parametrize("game, deals", [(KUHN, 6), (LEDUC, 24)])
def test_deal_probabilities_add_up(game, deals):
    assert len(game.deals()) == deals
    assert sum(p for _, p in game.deals()) == pytest.approx(1)


def test_raises_are_capped():
    assert LEDUC.table("").actions == "kr"
    assert LEDUC.table("r").actions == "fcr"
    assert LEDUC.table("rr").actions == "fc"


def test_board_comes_after_round_one():
    assert LEDUC.play("k", "k") == "kk/"
    assert LEDUC.play("k", "r") == "kr"
    assert LEDUC.infoset(("J", "Q", "K"), "kr") == "J:kr"  # the board is still hidden
    assert LEDUC.infoset(("J", "Q", "K"), "kk/k") == "QK:kk/k"


@pytest.mark.parametrize("deal, history, chips", [
    (("J", "Q", "K"), "rf", 1),               # a fold loses only the ante
    (("J", "Q", "K"), "rrf", -3),
    (("K", "Q", "Q"), "kk/kk", -1),           # a pair beats a higher card
    (("K", "Q", "J"), "rrc/rrc", 13),         # 1 + 2 + 2 + 4 + 4
    (("K", "K", "J"), "rc/rc", 0),
])
def test_leduc_payoffs(deal, history, chips):
    assert LEDUC.payoff(deal, history) == chips


def test_nobody_wins_more_than_the_other_paid():
    for history in walk(LEDUC):
        table = LEDUC.table(history)
        if not table.actions:
            for deal, _ in LEDUC.deals():
                assert abs(LEDUC.payoff(deal, history)) <= min(table.paid)

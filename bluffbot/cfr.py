"""Self-play learning with counterfactual regret minimization (CFR and CFR+).

The learner starts by playing at random. After every pass over the game it asks, for each
situation: "how much better would each action have done than what I actually did?" That
difference is regret. It then plays each action in proportion to its positive regret.
The average of all the strategies it has played approaches a Nash equilibrium.

Nothing here mentions bluffing. It only ever sees chips won and lost.
"""

START_WEIGHT = 0.01


class Trainer:
    def __init__(self, game, plus=True, forbid=None, start=None):
        """plus=False gives the original CFR. forbid(infoset, action) bans actions.
        start is a policy to begin from instead of random play."""
        self.game = game
        self.plus = plus
        self.forbid = forbid or (lambda infoset, action: False)
        self.start = start
        self.deals = game.deals()
        self.regret = {}        # infoset -> {action: regret so far}
        self.average = {}       # infoset -> {action: weighted sum of probabilities}
        self.current = {}       # infoset -> {action: probability}, fixed during a pass
        self.iteration = 0

    def train(self, iterations):
        for _ in range(iterations):
            self.iteration += 1
            for learner in (0, 1):
                self.current = {}
                for deal, chance in self.deals:
                    self._walk(deal, "", learner, 1.0, chance)
                if self.plus:  # CFR+ forgets negative regret, so it recovers faster
                    for regrets in self.regret.values():
                        for action in regrets:
                            regrets[action] = max(regrets[action], 0.0)

    def _walk(self, deal, history, learner, my_reach, other_reach):
        """Return the learner's expected chips from here, updating regrets on the way.

        my_reach is the probability that the learner's own choices lead here.
        other_reach is the probability that the cards and the opponent do.
        """
        table = self.game.table(history)
        if not table.actions:
            chips = self.game.payoff(deal, history)
            return chips if learner == 0 else -chips

        infoset = self.game.infoset(deal, history)
        strategy = self._strategy(infoset, table.actions)
        mine = table.player == learner

        values = {}
        for action, prob in strategy.items():
            values[action] = self._walk(
                deal,
                self.game.play(history, action),
                learner,
                my_reach * prob if mine else my_reach,
                other_reach if mine else other_reach * prob,
            )
        value = sum(strategy[a] * values[a] for a in strategy)

        if mine:
            weight = self.iteration if self.plus else 1  # CFR+ trusts later play more
            for action in strategy:
                self.regret[infoset][action] += other_reach * (values[action] - value)
                self.average[infoset][action] += weight * my_reach * strategy[action]
        return value

    def _strategy(self, infoset, actions):
        """Regret matching: play each action in proportion to its positive regret."""
        if infoset not in self.current:
            if infoset not in self.regret:
                allowed = [a for a in actions if not self.forbid(infoset, a)]
                # A tiny head start is enough to set the first move, and is soon outweighed.
                first = self.start[infoset] if self.start else {}
                self.regret[infoset] = {a: START_WEIGHT * first.get(a, 0.0) for a in allowed}
                self.average[infoset] = dict.fromkeys(allowed, 0.0)
            positive = {a: max(r, 0.0) for a, r in self.regret[infoset].items()}
            self.current[infoset] = normalize(positive)
        return self.current[infoset]

    def policy(self):
        """The average strategy, which is the one that converges."""
        return {infoset: normalize(sums) for infoset, sums in self.average.items()}


def normalize(weights):
    total = sum(weights.values())
    if total <= 0:
        return {a: 1 / len(weights) for a in weights}
    return {a: w / total for a, w in weights.items()}

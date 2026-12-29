"""Train the bot by self-play, measure it, and save everything the app needs.

    python train.py

Runs five separate training runs side by side, then writes:
    results/strategy.json   the trained Leduc strategy
    results/learning.csv    how each run improved
    results/metrics.json    every number quoted in the README
"""

import argparse
import csv
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from bluffbot.bluffs import bluff_stats, is_bluff
from bluffbot.cfr import Trainer
from bluffbot.evaluate import expected_value, exploitability, head_to_head
from bluffbot.game import KUHN, LEDUC
from bluffbot.opponents import always_call, honest_player, random_player

RESULTS = Path(__file__).parent / "results"


def learn(name, iterations):
    """Train on Leduc, pausing at 1, 2, 4, 8... iterations to measure progress."""
    settings = {
        "random start": {},
        "honest start": {"start": honest_player(LEDUC)},
        "original CFR": {"plus": False},
    }
    trainer = Trainer(LEDUC, **settings[name])
    rows = []
    checkpoint = 1
    while trainer.iteration < iterations:
        checkpoint = min(checkpoint, iterations)
        trainer.train(checkpoint - trainer.iteration)
        policy = trainer.policy()
        rows.append({
            "run": name,
            "iteration": trainer.iteration,
            "exploitability": exploitability(LEDUC, policy),
            **bluff_stats(LEDUC, policy),
        })
        checkpoint *= 2
    return rows, policy


def learn_without_bluffing(seat, iterations):
    """The best player who may never bluff, for one seat. The opponent may do anything."""

    def forbid(infoset, action):
        history = infoset.split(":")[1]
        return LEDUC.table(history).player == seat and is_bluff(LEDUC, infoset, action)

    trainer = Trainer(LEDUC, forbid=forbid)
    trainer.train(iterations)
    return {
        infoset: choices
        for infoset, choices in trainer.policy().items()
        if LEDUC.table(infoset.split(":")[1]).player == seat
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=2000)
    iterations = parser.parse_args().iterations
    started = time.time()

    print(f"Training for {iterations} iterations...")
    with ProcessPoolExecutor() as pool:
        names = ["random start", "honest start", "original CFR"]
        runs = [pool.submit(learn, name, iterations) for name in names]
        seats = [pool.submit(learn_without_bluffing, seat, iterations) for seat in (0, 1)]
        kuhn = Trainer(KUHN)
        kuhn.train(iterations)
        rows, policies = [], {}
        for name, run in zip(names, runs):
            run_rows, policies[name] = run.result()
            rows += run_rows
        no_bluff = {**seats[0].result(), **seats[1].result()}

    bot = policies["random start"]
    kuhn_policy = kuhn.policy()
    opponents = {
        "random": random_player(LEDUC),
        "always calls": always_call(LEDUC),
        "honest": honest_player(LEDUC),
        "best without bluffing": no_bluff,
    }
    metrics = {
        "iterations": iterations,
        "situations": len(bot),
        "leduc_value": expected_value(LEDUC, bot, bot),
        "exploitability": {
            "trained bot": exploitability(LEDUC, bot),
            "original CFR": exploitability(LEDUC, policies["original CFR"]),
            **{name: exploitability(LEDUC, policy) for name, policy in opponents.items()},
        },
        "bot_chips_per_hand_against": {
            name: head_to_head(LEDUC, bot, policy) for name, policy in opponents.items()
        },
        "bluffing": {name: bluff_stats(LEDUC, policies[name]) for name in names[:2]},
        "kuhn_value": expected_value(KUHN, kuhn_policy, kuhn_policy),
        "kuhn_jack_bluff_after_check": kuhn_policy["J:k"]["r"],
    }

    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "strategy.json").write_text(json.dumps(bot, indent=1))
    (RESULTS / "metrics.json").write_text(json.dumps(metrics, indent=2))
    with open(RESULTS / "learning.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)

    print(json.dumps(metrics, indent=2))
    print(f"Done in {time.time() - started:.0f} seconds.")


if __name__ == "__main__":
    main()

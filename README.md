# BluffBot

A poker bot that learns to bluff by playing against itself. The code that trains it knows only the rules and who won the chips. It uses counterfactual regret minimization (CFR+), written from scratch in plain Python, and you can play against the result.

![A hand where the bot was caught bluffing](docs/play.png)

## Quick start

You need Python 3.10 or newer.

```sh
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The trained strategy is included. `python train.py` trains it again in well under a minute on a 4-core machine, and `python play.py` is a terminal version of the game.

## The game

Leduc hold'em is a small poker game often used in research. The deck is two Jacks, two Queens and two Kings.

1. Each player puts in 1 chip and gets one private card.
2. There is a round of betting, with bets of 2.
3. One board card is turned over, followed by another round, with bets of 4.
4. A pair with the board wins. Otherwise the higher card does.

Each round allows one bet and one raise. That leaves 288 different situations a player can be in, few enough to measure the bot exactly.

## Results

All numbers are computed over every possible deal and betting line, so there is no sampling error. They come from `results/metrics.json`, after 2,000 iterations.

**It is close to unbeatable.** Exploitability is how many chips per hand a perfect opponent, who knows the whole strategy, would win. Zero is a perfect score.

| Player | Exploitability | Bot's winnings against it, chips per hand |
|---|---:|---:|
| **BluffBot** | **0.00008** | |
| Best possible player who never bluffs | 0.045 | 0.012 |
| Honest: bets good hands, folds weak ones | 0.867 | 0.143 |
| Always calls | 1.467 | 0.633 |
| Random | 2.374 | 0.707 |

**It bluffs because bluffing pays.** The second row was trained the same way, but banned from betting weak hands. Its opponent had no such ban. The ban costs it 0.045 chips per hand.

**It finds the same amount of bluffing from opposite starts.** One run began at random and bet 44% of its weak hands. Another began as an honest player and bet none of them. Both ended at 9.5%.

![Bluffing and exploitability during training](docs/learning.png)

A bluff here means a bet or raise with a hand that would win a showdown against a random card less than half the time. This definition is only used for measuring. The learner never sees it.

## How it learns

```mermaid
flowchart LR
    A[Play every deal<br>against itself] --> B[For each action:<br>how much better would<br>it have done?]
    B --> C[Add that to<br>its regret]
    C --> D[Play actions in proportion<br>to positive regret]
    D --> A
    D --> E[Average of all strategies<br>= the final bot]
```

If the bot only bet strong hands, opponents would fold to every bet. Then betting a Jack wins the pot for free, so regret for not betting it grows, and the bot starts to bluff. If it bluffs too much, opponents call more, and the regret moves the other way.

| File | Job |
|---|---|
| `bluffbot/game.py` | Rules of Kuhn poker and Leduc hold'em |
| `bluffbot/cfr.py` | The learner |
| `bluffbot/evaluate.py` | Exact winnings, perfect opponent, exploitability |
| `bluffbot/bluffs.py` | Defines and counts bluffs |
| `bluffbot/opponents.py` | Hand-written players to compare with |
| `bluffbot/hand.py` | One hand between a person and the bot |
| `train.py`, `play.py`, `app.py` | Training, terminal game, web app |

## How I know it is right

- **Kuhn poker has a solution on paper.** In that three-card game, the second player should bluff a Jack exactly 1/3 of the time. The learner reaches 0.333, and the game's value comes out at the known -1/18.
- **An outside library agrees.** A test scores the saved strategy with [OpenSpiel](https://github.com/google-deepmind/open_spiel) and gets the same exploitability to nine decimal places.
- **The bot cannot peek.** A test changes your card and checks that the bot plays the same way.

Run the 25 tests with `pip install -r requirements-dev.txt && pytest`.

## Limits

- This is a small game, not Texas hold'em. Full hold'em has far too many situations for a table, so large poker bots group similar hands together or use neural networks.
- The bot plays a fixed, balanced strategy. It does not study you or adjust to your mistakes, so it wins less from a weak player than a bot built to exploit them.
- Being close to unbeatable is about the long run. You can still win a session by luck.

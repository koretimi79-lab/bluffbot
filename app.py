"""Web app:  streamlit run app.py"""

import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from bluffbot.bluffs import is_weak
from bluffbot.game import LEDUC
from bluffbot.hand import STRATEGY_FILE, Hand, load_strategy

BLUE, ORANGE = "#257de0", "#f47230"
ACTIONS = {"f": "Fold", "k": "Check", "c": "Call", "r": "Raise"}
CARD_NAMES = {"J": "Jack", "Q": "Queen", "K": "King"}

st.set_page_config(page_title="BluffBot", page_icon="🃏")


@st.cache_data
def load_results(changed_at):
    folder = STRATEGY_FILE.parent
    metrics = json.loads((folder / "metrics.json").read_text())
    return load_strategy(), metrics, pd.read_csv(folder / "learning.csv")


strategy, metrics, learning = load_results(STRATEGY_FILE.stat().st_mtime)


def card(label, face):
    style = (
        "background:#fff;color:#191919;border:1px solid #bbb"
        if face
        else "background:#257de0;color:#fff;border:1px solid #257de0"
    )
    return (
        f"<div style='text-align:center'><div style='{style};border-radius:10px;width:84px;"
        f"height:118px;line-height:118px;font-size:44px;font-weight:700;margin:auto'>"
        f"{face or '?'}</div><div style='margin-top:6px;color:#666'>{label}</div></div>"
    )


def new_hand():
    state = st.session_state
    state.seat = 1 - state.get("seat", 1)
    state.hand = Hand(strategy, state.seat)
    settle()


def act(action):
    st.session_state.hand.act(action)
    settle()


def settle():
    state = st.session_state
    if state.hand.over:
        state.hands = state.get("hands", 0) + 1
        state.chips = state.get("chips", 0) + state.hand.result()


def action_name(action, options):
    """The first bet in a round is called a bet. After that it is a raise."""
    return "Bet" if action == "r" and "k" in options else ACTIONS[action]


def percent(p):
    return "under 1%" if 0 < p < 0.01 else f"{p:.0%}"


def describe(entry, reveal):
    you = entry["who"] == "You"
    line = f"Round {entry['round']}: **{entry['who']}** {entry['word'][:-1] if you else entry['word']}"
    if reveal and not you:
        line += f" (it does this {percent(entry['choices'][entry['action']])} of the time here)"
        if entry["bluff"]:
            line += " **Bluff!**"
    return line


def play_tab():
    st.write(
        "The deck is two Jacks, two Queens and two Kings. You each get one card. After a round "
        "of betting, one board card is turned over, and you bet again. A pair with the board "
        "wins, otherwise the higher card does."
    )
    if "hand" not in st.session_state:
        new_hand()
    hand = st.session_state.hand
    folded = hand.table.folded is not None

    cards, info = st.columns([3, 2])
    with cards:
        left, middle, right = st.columns(3)
        left.markdown(card("You", hand.deal[hand.person]), unsafe_allow_html=True)
        middle.markdown(card("Board", hand.board), unsafe_allow_html=True)
        right.markdown(card("Bot", hand.deal[hand.bot] if hand.over else ""), unsafe_allow_html=True)
    with info:
        one, two = st.columns(2)
        one.metric("Pot", sum(hand.table.paid))
        two.metric("To call", hand.to_call if not hand.over else 0)
        chips = st.session_state.get("chips", 0)
        one.metric("Your chips", f"{chips:+d}" if chips else "0")
        two.metric("Hands", st.session_state.get("hands", 0))

    if hand.over:
        chips = hand.result()
        if folded:
            ending = "You folded." if hand.table.folded == hand.person else "The bot folded."
        else:
            ending = "Showdown."
        outcome = "It is a tie." if chips == 0 else f"You {'win' if chips > 0 else 'lose'} {abs(chips)} chips."
        (st.success if chips > 0 else st.info)(f"{ending} {outcome}")
        st.button("Next hand", type="primary", on_click=new_hand)
    else:
        for column, action in zip(st.columns(3), hand.table.actions):
            label = action_name(action, hand.table.actions)
            if action == "r":
                label += f" {LEDUC.bet_sizes[hand.table.round]}"
            column.button(label, on_click=act, args=(action,), key=action, width="stretch")

    for entry in hand.log:
        st.markdown(describe(entry, reveal=hand.over))


def line_chart(runs, column, percent=False, log=False):
    figure = go.Figure()
    for (run, name), color in zip(runs.items(), (BLUE, ORANGE)):
        rows = learning[learning["run"] == run]
        figure.add_scatter(
            x=rows["iteration"], y=rows[column], name=name, mode="lines+markers",
            line={"color": color, "width": 2}, marker={"size": 8},
        )
    figure.update_xaxes(type="log", title="Training iterations (log scale)", dtick=1)
    figure.update_yaxes(gridcolor="#eee", tickformat=".0%" if percent else "~g")
    if percent:
        figure.update_yaxes(range=[-0.01, 0.5])
    if log:
        figure.update_yaxes(type="log", dtick=1)
    figure.update_layout(
        height=340, margin={"t": 40, "b": 10, "l": 10, "r": 10}, hovermode="x unified",
        legend={"orientation": "h", "y": 1.15, "x": 0},
    )
    st.plotly_chart(figure, width="stretch")


def learning_tab():
    st.subheader("How often it bets a weak hand")
    st.write(
        "Both runs were told only the rules and the chips won. One began by playing at random. "
        "The other began as a player that never bluffs. They settled on the same amount of "
        "bluffing."
    )
    line_chart(
        {"random start": "Started random", "honest start": "Started honest"},
        "weak_hand_bet_rate", percent=True,
    )
    st.subheader("How beatable it is")
    st.write(
        "Chips per hand that a perfect opponent, who knows the whole strategy, would win. "
        "Lower is better."
    )
    line_chart(
        {"random start": "CFR+ (this bot)", "original CFR": "Original CFR"},
        "exploitability", log=True,
    )
    beatable = metrics["exploitability"]
    st.write(
        f"The best possible player who never bluffs loses {beatable['best without bluffing']:.3f} "
        f"chips per hand to a perfect opponent. This bot loses {beatable['trained bot']:.5f}."
    )
    with st.expander("Show the numbers"):
        st.dataframe(learning, hide_index=True)


def strategy_tab():
    st.write("Pick what the bot can see, and read off what it does.")
    left, middle, right = st.columns(3)
    own = left.selectbox("Its card", list(CARD_NAMES), format_func=CARD_NAMES.get)
    boards = {"": "Not shown yet", **CARD_NAMES}
    board = middle.selectbox("Board card", list(boards), format_func=boards.get)
    histories = sorted(
        {key.split(":")[1] for key in strategy if ("/" in key) == bool(board)},
        key=lambda h: (len(h), h),
    )
    history = right.selectbox("Betting so far", histories, format_func=spell_out)
    infoset = f"{own}{board}:{history}"
    choices = strategy[infoset]
    figure = go.Figure(go.Bar(
        x=list(choices.values()),
        y=[action_name(a, choices) for a in choices],
        orientation="h",
        marker={"color": BLUE, "cornerradius": 4},
        text=[percent(p) for p in choices.values()],
        textposition="outside",
        cliponaxis=False,
        width=0.45,
    ))
    figure.update_xaxes(range=[0, 1.12], visible=False)
    figure.update_yaxes(autorange="reversed")
    figure.update_layout(height=220, margin={"t": 10, "b": 10, "l": 10, "r": 10})
    st.plotly_chart(figure, width="stretch")
    if is_weak(LEDUC, infoset):
        st.write("This is a weak hand, so any bet or raise here is a bluff.")
    st.caption("Some of these situations almost never come up, because the bot avoids them.")


def spell_out(history):
    if not history:
        return "None"
    words = {"k": "check", "c": "call", "r": "bet or raise", "/": "board card"}
    return ", ".join(words[letter] for letter in history)


st.title("BluffBot")
st.write("A poker bot that taught itself to bluff by playing against itself.")
play, learned, inside = st.tabs(["Play", "How it learned", "Its strategy"])
with play:
    play_tab()
with learned:
    learning_tab()
with inside:
    strategy_tab()

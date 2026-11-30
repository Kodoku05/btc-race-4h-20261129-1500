"""Deterministic long-only dip strategy with bounded activity churn."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars


SYMBOL = "CBBTC"
DIP_BPS = 20
EXIT_BPS = 200
ACTIVITY_BARS = 20
SLICE_QUOTE = 110_000_000
MIN_NOTIONAL = 100_000_000
MAX_SLIPPAGE_BPS = 500

closes = []
last_fill_bar = -10**9
entry_close = None
pending_order = None
churn_followup = None


def submit(state, side, amount, kind, close, was_flat=False):
    """Send one order and remember its intended role until its fill arrives."""
    global pending_order
    client_id = f"b{state.seq}"
    pending_order = {
        "client_id": client_id,
        "kind": kind,
        "close": close,
        "was_flat": was_flat,
    }
    if side == "buy":
        return [{
            "side": "buy",
            "client_id": client_id,
            "symbol": SYMBOL,
            "notional_quote_units": amount,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }]
    return [{
        "side": "sell",
        "client_id": client_id,
        "symbol": SYMBOL,
        "qty": amount,
        "max_slippage_bps": MAX_SLIPPAGE_BPS,
    }]


def on_batch(state, batch):
    global last_fill_bar, entry_close, pending_order, churn_followup

    current_close = None
    for bar in batch["bars"]:
        if bar["symbol"] == SYMBOL:
            current_close = int(bar["c"])
            closes.append(current_close)
            break

    # Fills confirm whether the last decision changed the account.
    if pending_order is not None:
        for fill in batch["fills"]:
            if fill["client_id"] != pending_order["client_id"]:
                continue
            order = pending_order
            pending_order = None
            if fill["status"] == "filled":
                # The fill confirms on the next batch after the decision that filled.
                # Use that order's window-local decision index for the activity cadence.
                last_fill_bar = batch["seq"] - 1
                kind = order["kind"]
                if kind in ("core_buy", "churn_buy", "churn_rebuy") and order["was_flat"]:
                    entry_close = order["close"]
                if kind in ("core_sell", "churn_sell_all", "churn_sell_slice") and SYMBOL not in state.positions:
                    entry_close = None
                if kind == "churn_buy":
                    churn_followup = "sell_all"
                elif kind == "churn_sell_slice":
                    churn_followup = "buy_slice"
            break

    # Always build the close history, including bars that cannot send orders.
    if state.warming_up or current_close is None:
        return []
    if pending_order is not None:
        return []

    held = state.positions.get(SYMBOL)
    was_flat = held is None

    # Complete a churn round trip one decision after its first leg fills.
    if churn_followup == "sell_all":
        churn_followup = None
        if held is not None:
            return submit(state, "sell", held.qty, "churn_sell_all", current_close)
    elif churn_followup == "buy_slice":
        churn_followup = None
        amount = min(SLICE_QUOTE, state.cash)
        if amount >= MIN_NOTIONAL:
            return submit(state, "buy", amount, "churn_rebuy", current_close, was_flat)

    # Core exits are measured from the close that decided the filled entry.
    if held is not None and entry_close is not None:
        if current_close * 10_000 >= entry_close * (10_000 + EXIT_BPS):
            return submit(state, "sell", held.qty, "core_sell", current_close)
        if current_close * 10_000 <= entry_close * (10_000 - EXIT_BPS):
            return submit(state, "sell", held.qty, "core_sell", current_close)

    # Dip entry: 20 bps below SMA(12), while above the SMA(120) trend filter.
    if was_flat and len(closes) >= 120:
        sum12 = sum(closes[-12:])
        sum120 = sum(closes[-120:])
        if (current_close * 10_000 * 12 <= sum12 * (10_000 - DIP_BPS)
                and current_close * 120 > sum120):
            if state.cash >= MIN_NOTIONAL:
                return submit(state, "buy", state.cash, "core_buy", current_close, True)

    # Churn only when no core order was sent on this bar.
    if batch["seq"] - last_fill_bar >= ACTIVITY_BARS:
        if held is None:
            amount = min(SLICE_QUOTE, state.cash)
            if amount >= MIN_NOTIONAL:
                return submit(state, "buy", amount, "churn_buy", current_close, True)
        else:
            slice_qty = min(held.qty, SLICE_QUOTE * 10_000_000 // current_close)
            empties_position = slice_qty == held.qty
            if slice_qty > 0 and (empties_position or state.value(SYMBOL, slice_qty, current_close) >= MIN_NOTIONAL):
                kind = "churn_sell_all" if empties_position else "churn_sell_slice"
                return submit(state, "sell", slice_qty, kind, current_close)

    return []


makefun_bars.run(on_batch)

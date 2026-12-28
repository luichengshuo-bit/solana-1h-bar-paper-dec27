import os, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

HIST = {}          # symbol -> [(o, h, l, c), ...]
FILLED = [0]
BOOK = {}          # symbol -> {"kind","entry","seq","peak"}
PENDING = {}       # symbol -> kind for buys awaiting fills
MICRO = {}         # symbol -> [stage, seq]
MICRO_LAST = [-999]
EQ_PEAK = [None]


def on_hello(state):
    HIST.clear()
    BOOK.clear()
    PENDING.clear()
    MICRO.clear()
    FILLED[0] = 0
    MICRO_LAST[0] = -999
    EQ_PEAK[0] = None


def _ind(sym):
    h = HIST.get(sym, [])
    if len(h) < 8:
        return None
    cs = [b[3] for b in h]
    sma8 = sum(cs[-8:]) / 8.0
    var = sum((c - sma8) ** 2 for c in cs[-8:]) / 8.0
    std = math.sqrt(var)
    z = (cs[-1] - sma8) / std if std > 0.0 else 0.0

    alpha = 2.0 / 7.0
    ema6 = float(cs[-6])
    for c in cs[-5:]:
        ema6 = alpha * c + (1.0 - alpha) * ema6

    prev = h[-7:-1]
    hi6 = max(b[1] for b in prev)
    avg_range = sum(b[1] - b[2] for b in prev) / 6.0
    trs = []
    for i in range(max(1, len(h) - 6), len(h)):
        _, hi, lo, _ = h[i]
        pc = h[i - 1][3]
        trs.append(max(hi - lo, abs(hi - pc), abs(lo - pc)))
    atr6 = sum(trs) / max(1, len(trs))
    ret6 = cs[-1] / cs[-7] - 1.0 if cs[-7] else 0.0
    return {
        "sma8": sma8, "ema6": ema6, "z": z, "hi6": hi6,
        "atr": atr6, "range": h[-1][1] - h[-1][2],
        "avg_range": avg_range, "ret6": ret6,
        "close": cs[-1], "prev": cs[-2],
    }


def on_batch(state, batch):
    for f in batch.get("fills", []):
        sym, side, status = f.get("symbol"), f.get("side"), f.get("status")
        if sym in MICRO:
            if status == "filled":
                FILLED[0] += 1
                if side == "buy":
                    MICRO[sym] = ["hold", state.seq]
                    c = state.close(sym)
                    BOOK[sym] = {"kind": "micro", "entry": c or 0,
                                 "seq": state.seq, "peak": c or 0}
                elif side == "sell":
                    MICRO.pop(sym, None)
                    BOOK.pop(sym, None)
            elif status == "rejected":
                if side == "buy":
                    MICRO.pop(sym, None)
                elif side == "sell":
                    MICRO[sym] = ["hold", state.seq]
            continue

        if status == "filled":
            FILLED[0] += 1
            if side == "buy":
                kind = PENDING.pop(sym, "breakout")
                c = state.close(sym)
                if c is not None:
                    BOOK[sym] = {"kind": kind, "entry": c,
                                 "seq": state.seq, "peak": c}
            elif side == "sell":
                BOOK.pop(sym, None)
        elif status == "rejected" and side == "buy":
            PENDING.pop(sym, None)

    for bar in sorted(batch.get("bars", []), key=lambda b: b["symbol"]):
        sym = bar["symbol"]
        HIST.setdefault(sym, []).append(
            (int(bar["o"]), int(bar["h"]), int(bar["l"]), int(bar["c"]))
        )

    eq = state.equity
    if EQ_PEAK[0] is None or eq > EQ_PEAK[0]:
        EQ_PEAK[0] = eq
    dd = ((EQ_PEAK[0] - eq) / EQ_PEAK[0]
          if EQ_PEAK[0] and EQ_PEAK[0] > 0 else 0.0)

    if state.warming_up:
        return []

    cap = int(state.hello["caps"]["max_orders_per_bar"])
    min_notional = int(state.hello["fees"]["min_notional_quote_units"])
    warmup = int(getattr(state, "warmup_bars", 0))
    scaled_bar = state.seq - warmup

    for sym in list(MICRO):
        stage, sent_seq = MICRO[sym]
        if stage == "wait" and state.seq > sent_seq + 3:
            MICRO.pop(sym, None)

    sells, sold = [], set()
    for sym in sorted(state.positions):
        held = state.positions[sym]
        if held.qty <= 0:
            continue
        if sym in MICRO:
            if MICRO[sym][0] == "hold":
                sells.append({"side": "sell", "symbol": sym,
                              "qty": held.qty, "max_slippage_bps": 300})
            sold.add(sym)
            continue

        ind = _ind(sym)
        if ind is None:
            continue
        c = ind["close"]
        book = BOOK.get(sym)
        if book is None:
            book = {"kind": "snap", "entry": c, "seq": state.seq, "peak": c}
            BOOK[sym] = book
        hold = state.seq - book["seq"]
        entry = book["entry"]
        exit_now = False

        if book["kind"] == "breakout":
            peak = max(book.get("peak", c), c)
            book["peak"] = peak
            exit_now = (
                c < peak - 1.4 * ind["atr"]
                or c < ind["ema6"]
                or c < entry * 0.95
                or hold >= 36
            )
        else:
            exit_now = (
                c >= entry * 1.022
                or c >= ind["sma8"]
                or c <= entry * 0.985
                or hold >= 5
            )

        if exit_now:
            sells.append({"side": "sell", "symbol": sym,
                          "qty": held.qty, "max_slippage_bps": 300})
            sold.add(sym)

    rets = []
    for sym in sorted(HIST):
        h = HIST[sym]
        if len(h) >= 7 and h[-7][3]:
            rets.append(h[-1][3] / h[-7][3] - 1.0)
    rets.sort()
    med_ret = rets[len(rets) // 2] if rets else 0.0

    candidates = []
    for item in sorted(state.hello["symbols"], key=lambda s: s["symbol"]):
        sym = item["symbol"]
        if (sym in state.positions or sym in sold or sym in PENDING
                or sym in MICRO):
            continue
        ind = _ind(sym)
        if ind is None:
            continue
        breakout = (
            med_ret > 0.0
            and ind["close"] > ind["hi6"]
            and ind["range"] > ind["avg_range"]
        )
        snapback = ind["z"] < -1.5 and ind["close"] > ind["prev"]
        if breakout:
            candidates.append((0, -ind["ret6"], sym, 18, "breakout"))
        elif snapback:
            frac = 8 if med_ret <= 0.0 else 11
            candidates.append((1, ind["z"], sym, frac, "snapback"))
    candidates.sort()

    avail = state.cash
    buys, bought_now = [], set()
    halt = dd > 0.08
    half = dd > 0.04

    for _, _, sym, frac, kind in candidates:
        if halt or len(sells) + len(buys) >= cap:
            continue
        if len(state.positions) + len(buys) >= 10:
            continue
        target = state.equity * frac // 100
        if half:
            target //= 2
        amt = min(target, avail, state.weight_room(sym) * 98 // 100)
        imp = state.impact_bps(sym, amt) if amt > 0 else None
        if amt >= min_notional and imp is not None and imp <= 15:
            buys.append({"side": "buy", "symbol": sym,
                         "notional_quote_units": amt, "max_slippage_bps": 150})
            PENDING[sym] = kind
            bought_now.add(sym)
            avail -= amt

    if (FILLED[0] < 8 and scaled_bar >= 18 and not MICRO
            and state.seq - MICRO_LAST[0] >= 6
            and len(sells) + len(buys) < cap):
        micro_syms = ["SOL", "WETH", "JITOSOL"]
        start = state.seq % len(micro_syms)
        for k in range(len(micro_syms)):
            sym = micro_syms[(start + k) % len(micro_syms)]
            if (sym in state.positions or sym in sold or sym in PENDING
                    or sym in MICRO or sym in bought_now
                    or state.close(sym) is None):
                continue
            amt = min(12_000_000, avail,
                      state.weight_room(sym) * 98 // 100)
            imp = state.impact_bps(sym, amt) if amt > 0 else None
            if amt >= min_notional and imp is not None and imp <= 15:
                buys.append({"side": "buy", "symbol": sym,
                             "notional_quote_units": amt,
                             "max_slippage_bps": 150})
                MICRO[sym] = ["wait", state.seq]
                MICRO_LAST[0] = state.seq
                avail -= amt
                break

    return (sells + buys)[:cap]


if __name__ == "__main__":
    makefun_bars.run(on_batch, on_hello=on_hello)

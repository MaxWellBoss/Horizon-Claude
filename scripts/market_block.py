"""Print the number blocks of "Ринок акцій" from raw/market/<KEY>.json.

  python3 scripts/market_block.py raw/market/2026-12-28.json

Prints two blocks: PAGE (markdown tables for docs/digests) and TELEGRAM
(lines with icons). Claude copies them as they are and adds only the words:
the short summary and the movers with their news reasons. Numbers, signs and
icons come from here, so they are always right.
"""

import json
import sys

FG_ZONES = [(24, "🔴", "крайній страх"), (44, "🟠", "страх"), (54, "⚪", "нейтрально"),
            (74, "🟢", "жадібність"), (100, "💚", "крайня жадібність")]


def num(s):
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    try:
        return float(str(s).replace(",", "").replace("%", "").replace("+", ""))
    except ValueError:
        return None


def ua(x, dec=2, sign=False):
    """Ukrainian style: space for thousands, comma for decimals, real minus."""
    if x is None:
        return "—"
    s = f"{abs(x):,.{dec}f}".replace(",", " ").replace(".", ",")
    if x < 0:
        return "−" + s
    return ("+" + s) if sign else s


def pct(q):
    return num((q or {}).get("change_pct"))


def icon(ch, inverse=False):
    if ch is None or abs(ch) < 0.005:
        return "⚪"
    up = ch > 0
    if inverse:
        up = not up
    return "🟢" if up else "🔴"


def fg_zone(score):
    for top, ic, name in FG_ZONES:
        if score <= top:
            return ic, name
    return "⚪", ""


def fx_dec(pair):
    return 2 if "HUF" in pair.split("/")[-1] else 4


def main():
    m = json.load(open(sys.argv[1], encoding="utf-8"))
    ind, fut = m.get("indices") or {}, m.get("futures") or {}
    rfc, etf = m.get("rates_fx_commodities") or {}, m.get("etf_ytd") or {}
    fx_off, fx_live = m.get("fx_official") or {}, m.get("fx_live") or {}
    hist = m.get("history_changes") if isinstance(m.get("history_changes"), dict) else {}

    def q(group, name):
        return group.get(name) or {}

    def last(group, name, dec=2):
        return ua(num(q(group, name).get("last")), dec)

    def chg(group, name):
        return ua(pct(q(group, name)), 2, True) + "%" if pct(q(group, name)) is not None else "—"

    def bp(name):
        qq = q(rfc, name)
        now, prev = num(qq.get("last")), num(qq.get("previous_close"))
        return None if now is None or prev is None else round((now - prev) * 100)

    us = next((v.get("last_time", "")[:10] for v in ind.values() if v.get("last_time")), "")
    print("===== PAGE =====")
    print(f"*Знімок: США — закриття {us[8:10]}.{us[5:7]}, Європа й ф'ючерси — на "
          f"{m.get('generated_utc', '')[11:16]} UTC. Дані: CNBC, CNN Fear & Greed, ЄЦБ, НБУ.*\n")
    print("| Показник | Значення | Зміна |\n|---|---|---|")
    for name in ("S&P 500", "Nasdaq 100", "Dow Jones", "Russell 2000", "Stoxx Europe 600", "Euro Stoxx 50"):
        if name in ind:
            print(f"| {name} | {last(ind, name)} | {chg(ind, name)} |")
    for name in fut:
        print(f"| Ф'ючерси {name.replace(' futures', '')} | {last(fut, name)} | {chg(fut, name)} |")
    if "VIX" in rfc:
        print(f"| VIX | {last(rfc, 'VIX')} | {chg(rfc, 'VIX')} |")
    for name, label in (("UST 2Y yield", "UST 2Y"), ("UST 10Y yield", "UST 10Y")):
        if name in rfc:
            b = bp(name)
            print(f"| {label} | {last(rfc, name, 3)}% | {ua(b, 0, True) + ' б.п.' if b is not None else '—'} |")
    for name, label in (("USD Index", "USD Index"), ("EUR/USD", "EUR/USD (ринок)"), ("Gold", "Золото"),
                        ("WTI oil", "WTI"), ("Brent oil", "Brent"), ("Bitcoin", "Біткоїн")):
        if name in rfc:
            dec = 4 if "EUR" in name else 2
            print(f"| {label} | {last(rfc, name, dec)} | {chg(rfc, name)} |")
    ytd = " · ".join(f"{k} {ua(v.get('ytd_pct'), 1, True)}%" for k, v in etf.items() if v.get("ytd_pct") is not None)
    if all(abs(v.get("ytd_pct") or 0) < 0.05 for v in etf.values()):
        ytd = ""  # first days of January: the year has no trading days yet
    fg = m.get("fear_greed") or {}
    fgc = m.get("fear_greed_crypto") or {}
    fg_txt = f"Fear & Greed {fg.get('score')} ({fg_zone(fg['score'])[1]})" if fg.get("score") is not None else ""
    if fgc.get("score") is not None:
        fg_txt += f" · крипто {fgc['score']} ({fg_zone(fgc['score'])[1]})"
    if ytd or fg_txt:
        print("\n" + " · ".join(x for x in (f"**З початку року:** {ytd}" if ytd else "", fg_txt) if x))
    if hist:
        names = [("spx", "S&P 500"), ("nasdaq100", "Nasdaq 100"), ("vix", "VIX"),
                 ("ust10y", "UST 10Y"), ("brent", "Brent"), ("btc", "Біткоїн")]
        parts = []
        for key, label in names:
            h = hist.get(key) or {}
            for per, word in (("week", "тиждень"), ("month", "місяць")):
                for suf, unit in (("_pct", "%"), ("_bp", " б.п."), ("_pts", " п.")):
                    v = h.get(per + suf)
                    if v is not None:
                        parts.append(f"{label} {ua(v, 1 if unit != '%' else 2, True)}{unit} ({word})")
        if parts:
            print("\n**За тиждень / місяць:** " + " · ".join(parts))
    print("\n**Валюти (офіційні курси):**\n\n| Пара | Курс | День | Тиждень |\n|---|---|---|---|")
    for pair in ("EUR/USD", "EUR/HUF", "USD/HUF", "USD/UAH", "EUR/UAH", "100 HUF/UAH"):
        o = fx_off.get(pair)
        if o:
            print(f"| {pair} ({o.get('source', '').split(' ')[0]}, {o.get('date', '')[8:10]}.{o.get('date', '')[5:7]}) "
                  f"| {ua(o.get('value'), fx_dec(pair))} | {ua(o.get('day_pct'), 2, True)}% | {ua(o.get('week_pct'), 2, True)}% |")
        elif pair in fx_live:
            print(f"| {pair} (ринковий) | {last(fx_live, pair, 4)} | {chg(fx_live, pair)} | — |")

    print("\n===== TELEGRAM =====")
    for name, short in (("S&P 500", "S&P 500"), ("Nasdaq 100", "Nasdaq 100"), ("Dow Jones", "Dow Jones"),
                        ("Russell 2000", "Russell 2000"), ("Stoxx Europe 600", "Stoxx 600"),
                        ("Euro Stoxx 50", "Euro Stoxx 50")):
        if name in ind:
            print(f"{icon(pct(q(ind, name)))} {short}: {last(ind, name)} {chg(ind, name)}")
    if "VIX" in rfc:
        print(f"{icon(pct(q(rfc, 'VIX')), inverse=True)} VIX: {last(rfc, 'VIX')} {chg(rfc, 'VIX')}")
    if "UST 10Y yield" in rfc:
        b = bp("UST 10Y yield")
        arrow = "⚪" if not b else ("🔺" if b > 0 else "🔻")
        print(f"{arrow} UST 10Y: {last(rfc, 'UST 10Y yield', 3)}% ({ua(b, 0, True) if b is not None else '—'} б.п.)")
    for name, label in (("Brent oil", "Brent"), ("Gold", "Золото"), ("Bitcoin", "Біткоїн")):
        if name in rfc:
            print(f"{icon(pct(q(rfc, name)))} {label}: {last(rfc, name)} {chg(rfc, name)}")
    if ytd:
        print(f"З початку року: {ytd}")
    if fg.get("score") is not None:
        ic, zone = fg_zone(fg["score"])
        line = f"{ic} Fear & Greed: {fg['score']} — {zone}"
        if fgc.get("score") is not None:
            line += f" · крипто {fgc['score']} — {fg_zone(fgc['score'])[1]}"
        print(line)
    if fut:
        print("Ф'ючерси: " + ", ".join(f"{n.replace(' futures', '')} {chg(fut, n)}" for n in fut))
    print("\nВалюти")
    for pair in ("EUR/USD", "EUR/HUF", "USD/UAH", "EUR/UAH"):
        o = fx_off.get(pair)
        if o:
            print(f"{icon(o.get('day_pct'))} {pair}: {ua(o.get('value'), fx_dec(pair))} {ua(o.get('day_pct'), 2, True)}%")
        elif pair in fx_live:
            print(f"{icon(pct(q(fx_live, pair)))} {pair}: {last(fx_live, pair, 4)} {chg(fx_live, pair)} (ринковий)")
    if m.get("errors"):
        print(f"\n(market errors: {m['errors']})", file=sys.stderr)


if __name__ == "__main__":
    main()

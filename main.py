"""Christmas Day Bitcoin Call: the best-reasoned BTC forecast.

Stdlib-only program. It takes market data embedded below (labelled
7 December 2026 ~05:00 UTC, with sources), derives three scenarios from
the December range, computes a probability-weighted expected value for
the Christmas Day (25 December 2026) close, and writes two files into
the output directory:

  entry.txt    the judged artifact: a tight English analysis of 1-800
               characters, ending with one headline price, a range and
               a stated confidence.
  FORECAST.md  the full reasoning: data table, scenario table, method,
               uncertainty statement and invalidation conditions.

Deterministic: no randomness, no clock, no network, no files read.
Run:  MAKEFUN_OUTPUT_DIR=<dir> python3 main.py
"""

import math
import os

# ---------------------------------------------------------------- data
# Market snapshot, 7 December 2026 ~05:00 UTC. Prices in USD.
# Sources: market prices as reported on 7 Dec 2026; the crash trigger is
# the AI-versus-encryption fear reported by Reuters on 7 Dec 2026.
DATA = {
    "as_of": "7 December 2026 ~05:00 UTC",
    "target": "Christmas Day close, 25 December 2026",
    "close_4_dec": 45500,
    "close_5_dec": 43079,
    "close_6_dec": 47201,
    "weekend_low": 40953,
    "december_low": 40884,
    "december_high": 61500,
    "change_1m_pct": -37.8,
    "change_ytd_pct": -46.9,
    "change_7d_pct": -21.9,
    "volume_24h_usd": 47_000_000_000,
    "market_cap_usd": 945_000_000_000,
    "trigger": "fear that AI breaks encryption (Reuters, 7 Dec 2026)",
}

# Days from the snapshot (7 Dec) to the target close (25 Dec).
DAYS_TO_TARGET = 18

# Scenario probabilities. They sum to 1.0 by construction.
PROB_BEAR = 0.25
PROB_BASE = 0.45
PROB_BULL = 0.30

# Fibonacci retracement ratios of the December fall (high to low).
RETRACE_BASE = 0.382
RETRACE_BULL = 0.618


# ------------------------------------------------------------- helpers
def pct_change(new, old):
    """Percent change from old to new."""
    return (new - old) / old * 100.0


def retrace(low, high, ratio):
    """Price that retraces `ratio` of the fall from high to low."""
    return low + ratio * (high - low)


def round100(x):
    """Round a price to the nearest $100."""
    return int(round(x / 100.0) * 100)


def norm_cdf(z):
    """Standard normal CDF, from the stdlib error function."""
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def money(n):
    """Format a whole-dollar price with thousands separators."""
    return "$" + format(int(n), ",d")


# ------------------------------------------------------------ analysis
def analyse():
    """Compute every number the forecast states, from DATA alone."""
    d = DATA
    fall = d["december_high"] - d["weekend_low"]

    # Scenario levels, derived from the December range, not asserted.
    bear = d["weekend_low"]  # retest of the weekend low
    base = retrace(d["weekend_low"], d["december_high"], RETRACE_BASE)
    bull = retrace(d["weekend_low"], d["december_high"], RETRACE_BULL)

    # Headline call: the probability-weighted expected value.
    ev = PROB_BEAR * bear + PROB_BASE * base + PROB_BULL * bull
    headline = round100(ev)

    # Display range: the bear level to the bull level, rounded.
    low = round100(bear)
    high = round100(bull)

    # Recent daily volatility: mean absolute daily move of the last two
    # sessions, scaled by the square root of the days to the target.
    closes = [d["close_4_dec"], d["close_5_dec"], d["close_6_dec"]]
    moves = [abs(pct_change(b, a)) for a, b in zip(closes, closes[1:])]
    sigma_day = sum(moves) / len(moves)
    sigma_horizon = sigma_day * math.sqrt(DAYS_TO_TARGET) / 100.0
    sd_usd = ev * sigma_horizon

    # Confidence: the probability, under a normal centred on the
    # expected value with that horizon volatility, that the Christmas
    # close lands inside the stated range.
    z_low = (low - ev) / sd_usd
    z_high = (high - ev) / sd_usd
    confidence = norm_cdf(z_high) - norm_cdf(z_low)

    # The weekend snap-back, computed from the low to the latest close.
    snapback = pct_change(d["close_6_dec"], d["weekend_low"])

    return {
        "fall": fall,
        "bear": bear,
        "base": base,
        "bull": bull,
        "ev": ev,
        "headline": headline,
        "low": low,
        "high": high,
        "sigma_day": sigma_day,
        "sigma_horizon": sigma_horizon,
        "confidence": confidence,
        "snapback": snapback,
        "prob_bear": PROB_BEAR,
        "prob_base": PROB_BASE,
        "prob_bull": PROB_BULL,
    }


# -------------------------------------------------------------- texts
def build_entry(a):
    """The judged artifact: tight English, 1-800 characters."""
    d = DATA
    text = (
        "Bitcoin: {close} (6 Dec close) after a flush to {low} \u2014 lowest "
        "since Jan 2024 \u2014 and a {snap:.0f}% snap-back. December range "
        "{dec_low}\u2013{dec_high}; down {m1:.1f}% in a month, {ytd:.1f}% YTD; "
        "24h volume ${vol}B. The trigger was fear that AI breaks "
        "encryption (Reuters, 7 Dec): a narrative shock, not a Bitcoin "
        "breakage, which is why the flush partly reversed within hours.\n"
        "\n"
        "Christmas Day close call: {call}, range {r_low}\u2013{r_high}, "
        "confidence ~{conf:.0f}% (about one-in-three the close lands in "
        "range). Bear {pb:.0f}% retests {bear}; base {pba:.0f}% reaches "
        "{base} ({rb:.0f}% retracement of the December fall); bull "
        "{pbu:.0f}% reaches {bull} ({rbu:.0f}% retracement). Wrong if: a "
        "daily close under {bear}, or the AI-encryption fear becomes a "
        "concrete break."
    ).format(
        close=money(d["close_6_dec"]),
        low=money(d["weekend_low"]),
        snap=a["snapback"],
        dec_low=money(d["december_low"]),
        dec_high=money(d["december_high"]),
        m1=abs(d["change_1m_pct"]),
        ytd=abs(d["change_ytd_pct"]),
        vol=d["volume_24h_usd"] // 1_000_000_000,
        call=money(a["headline"]),
        r_low=money(a["low"]),
        r_high=money(a["high"]),
        conf=a["confidence"] * 100.0,
        pb=a["prob_bear"] * 100.0,
        bear=money(a["low"]),
        pba=a["prob_base"] * 100.0,
        base=money(round100(a["base"])),
        rb=RETRACE_BASE * 100.0,
        pbu=a["prob_bull"] * 100.0,
        bull=money(round100(a["bull"])),
        rbu=RETRACE_BULL * 100.0,
    )
    if not 1 <= len(text) <= 800:
        raise SystemExit("entry.txt must be 1-800 characters, got %d" % len(text))
    return text


def build_forecast(a):
    """The full report: tables, method, uncertainty, invalidation."""
    d = DATA
    lines = []
    add = lines.append
    add("# Christmas Day Bitcoin Call")
    add("")
    add("Forecast for the Bitcoin close on **25 December 2026**, computed from")
    add("market data as of **%s**." % d["as_of"])
    add("")
    add("## The call")
    add("")
    add("- **Headline: %s** (probability-weighted expected value)" % money(a["headline"]))
    add("- **Range: %s\u2013%s** (bear scenario level to bull scenario level)" % (money(a["low"]), money(a["high"])))
    add("- **Confidence: ~%.0f%%** that the close lands inside the range "
        "(about one-in-three)" % (a["confidence"] * 100.0))
    add("")
    add("## Data (as of %s)" % d["as_of"])
    add("")
    add("| Item | Value |")
    add("| --- | --- |")
    add("| BTC close, 4 Dec 2026 | %s |" % money(d["close_4_dec"]))
    add("| BTC close, 5 Dec 2026 | %s |" % money(d["close_5_dec"]))
    add("| BTC close, 6 Dec 2026 | %s |" % money(d["close_6_dec"]))
    add("| Weekend low | %s (lowest since Jan 2024) |" % money(d["weekend_low"]))
    add("| December range | %s\u2013%s |" % (money(d["december_low"]), money(d["december_high"])))
    add("| Change, 1 month | %.1f%% |" % d["change_1m_pct"])
    add("| Change, 7 days | %.1f%% |" % d["change_7d_pct"])
    add("| Change, year to date | %.1f%% |" % d["change_ytd_pct"])
    add("| 24h volume | $%dB |" % (d["volume_24h_usd"] // 1_000_000_000))
    add("| Market cap | $%dB |" % (d["market_cap_usd"] // 1_000_000_000))
    add("| Crash trigger | %s |" % d["trigger"])
    add("")
    add("The weekend snap-back from the low to the 6 Dec close is "
        "+%.1f%%, computed from the closes above." % a["snapback"])
    add("")
    add("## Method")
    add("")
    add("1. The December fall is %s (high %s to weekend low %s)."
        % (money(a["fall"]), money(d["december_high"]), money(d["weekend_low"])))
    add("2. Scenario levels are retracements of that fall: bear retests the")
    add("   weekend low (%s); base retraces %.1f%% of the fall (%s); bull"
        % (money(a["low"]), RETRACE_BASE * 100.0, money(round100(a["base"]))))
    add("   retraces %.1f%% (%s)." % (RETRACE_BULL * 100.0, money(round100(a["bull"]))))
    add("3. The headline is the probability-weighted expected value:")
    add("")
    add("| Scenario | Probability | Level | Contribution |")
    add("| --- | --- | --- | --- |")
    add("| Bear (retest the low) | %.0f%% | %s | %s |"
        % (a["prob_bear"] * 100.0, money(a["low"]), money(round100(a["prob_bear"] * a["bear"]))))
    add("| Base (partial recovery) | %.0f%% | %s | %s |"
        % (a["prob_base"] * 100.0, money(round100(a["base"])), money(round100(a["prob_base"] * a["base"]))))
    add("| Bull (deep retracement) | %.0f%% | %s | %s |"
        % (a["prob_bull"] * 100.0, money(round100(a["bull"])), money(round100(a["prob_bull"] * a["bull"]))))
    add("| **Expected value** | | | **%s** |" % money(round100(a["ev"])))
    add("")
    add("4. Confidence comes from recent volatility, not from gut feel. The")
    add("   last two daily moves averaged %.2f%% in absolute terms; scaled"
        % a["sigma_day"])
    add("   over the %d days to Christmas that is a %.1f%% one-sigma move,"
        % (DAYS_TO_TARGET, a["sigma_horizon"] * 100.0))
    add("   or about $%s around the expected value. Under a normal"
        % format(int(a["ev"] * a["sigma_horizon"]), ",d"))
    add("   distribution with that spread, the chance of landing inside the")
    add("   stated range is ~%.0f%%." % (a["confidence"] * 100.0))
    add("")
    add("## Why this direction")
    add("")
    add("The trigger was a narrative shock \u2014 fear that AI breaks "
        "encryption \u2014 not a break in Bitcoin itself, and the market "
        "already voted on that distinction: the flush to the weekend low "
        "partly reversed within hours. A narrative shock that finds no "
        "concrete break behind it usually mean-reverts at least partly, "
        "which is why the base and bull scenarios together carry 75%% of "
        "the weight. Against that, December is down %.1f%% in a month, so "
        "momentum is against any rally; the headline therefore sits only "
        "%.1f%% above the latest close, not at the retracement highs."
        % (abs(d["change_1m_pct"]),
           pct_change(a["headline"], d["close_6_dec"])))
    add("")
    add("## What would prove the call wrong")
    add("")
    add("- A daily close under %s (the weekend low): the base case breaks "
        "and the bear scenario takes over." % money(a["low"]))
    add("- The AI-encryption fear turning into a concrete, demonstrated "
        "break: the narrative-shock premise fails and the bull case dies.")
    add("- A fresh leg down on heavy volume with no snap-back: the "
        "\"flush then partial reversal\" reading of the weekend is wrong.")
    add("")
    add("## Uncertainty, stated honestly")
    add("")
    add("This is a low-confidence call by design: the one-sigma move over "
        "18 days is about %.0f%%, wider than the whole stated range, so "
        "even the range only holds about one time in three. The headline "
        "is the centre of the distribution, not a promise. Nothing here "
        "is financial advice." % (a["sigma_horizon"] * 100.0))
    add("")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- main
def output_dir():
    """MAKEFUN_OUTPUT_DIR, else the directory holding this script."""
    env = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env:
        return env
    return os.path.dirname(os.path.abspath(__file__))


def main():
    a = analyse()
    entry = build_entry(a)
    forecast = build_forecast(a)
    out = output_dir()
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "entry.txt"), "w", encoding="utf-8",
              newline="\n") as f:
        f.write(entry)
    with open(os.path.join(out, "FORECAST.md"), "w", encoding="utf-8",
              newline="\n") as f:
        f.write(forecast)
    print("headline %s range %s-%s confidence %.0f%% entry %d chars"
          % (money(a["headline"]), money(a["low"]), money(a["high"]),
             a["confidence"] * 100.0, len(entry)))


if __name__ == "__main__":
    main()

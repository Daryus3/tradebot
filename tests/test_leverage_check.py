"""Binance kaldıraç kademesi kontrolü (leverage_check, main.py --kaldirac-kontrol): salt okuma, sahte borsayla."""
import math
from dataclasses import replace

import pytest

import leverage_check as lc
from futures_exchange import FuturesExchange, ccxt_symbol
from state import BotState
from test_futures import FakeCcxt, fcfg  # noqa: F401 - pytest fikstürü

# Küçük coin kademeleri (Binance biçimi): 5 bine kadar 20x, 25 bine kadar 15x, 100 bine kadar 10x, sonra 5x
TIGHT = [{"tier": 1, "maxLeverage": 20, "minNotional": 0, "maxNotional": 5_000},
         {"tier": 2, "maxLeverage": 15, "minNotional": 5_000, "maxNotional": 25_000},
         {"tier": 3, "maxLeverage": 10, "minNotional": 25_000, "maxNotional": 100_000},
         {"tier": 4, "maxLeverage": 5, "minNotional": 100_000, "maxNotional": 250_000}]
WIDE = [{"tier": 1, "maxLeverage": 75, "minNotional": 0, "maxNotional": 50_000},
        {"tier": 2, "maxLeverage": 25, "minNotional": 50_000, "maxNotional": 600_000},
        {"tier": 3, "maxLeverage": 10, "minNotional": 600_000, "maxNotional": 3_000_000}]


@pytest.fixture
def wcfg(fcfg):
    """Rapor 48 H22 boyu: 6 pozisyon, ekler ilkinin %16.7'si, kullanım %95, 13x, kâr yastığı 2 kat / %125."""
    return replace(fcfg, futures_max_positions=6, futures_extra_size_pct=16.7, futures_margin_usage_pct=95.0,
                   futures_leverage=13, futures_cushion_x=2.0, futures_cushion_size_pct=125.0,
                   futures_depth_cap_pct=0.0, futures_bounce_boost_pct=0.0)


def test_notional_cap_follows_the_bracket_table():
    assert lc.max_leverage(TIGHT) == 20
    assert lc.notional_cap(TIGHT, 10) == 100_000
    assert lc.notional_cap(TIGHT, 14) == 25_000 == lc.notional_cap(TIGHT, 15)
    assert lc.notional_cap(TIGHT, 16) == 5_000
    assert lc.notional_cap(TIGHT, 21) == 0.0                 # Kaldıraç hiç ayarlanamaz
    assert lc.max_leverage([]) == 0 and lc.notional_cap([], 5) == 0.0


def test_first_position_at_4000_usdt_crosses_the_15x_bracket_at_13x(wcfg):
    share = 0.95 / (1 + 5 * 0.167)
    assert lc.first_margin_share(wcfg) == pytest.approx(share)
    r13 = lc.check_coin(wcfg, "XYZUSDT", TIGHT, 4000.0, 13)
    assert r13.first == pytest.approx(4000 * share * 13)    # ~26.9 bin > 25 bin: reddedilir
    assert r13.lev_ok and not r13.ok
    r12 = lc.check_coin(wcfg, "XYZUSDT", TIGHT, 4000.0, 12)
    assert r12.ok and r12.first == pytest.approx(24_850, abs=1)
    # Yastıksız boy 8.000'lik yastık eşiğinden önce sınıra varır: 25.000 / (pay × 12)
    assert r12.max_capital == pytest.approx(25_000 / (share * 12))
    assert not lc.check_coin(wcfg, "XYZUSDT", TIGHT, 4000.0, 21).lev_ok


def test_depth_cap_keeps_the_position_inside_the_bracket(wcfg):
    r = lc.check_coin(wcfg, "XYZUSDT", TIGHT, 4000.0, 13, depth_cap=20_000.0)
    assert r.size == 20_000 and r.ok and math.isinf(r.max_capital)


def test_max_fitting_capital_with_profit_cushion():
    unit = 7.0
    assert lc.max_fitting_capital(35_000, unit, 1.25, 8_000) == pytest.approx(5_000)      # eşikten önce
    assert lc.max_fitting_capital(700_000, unit, 1.25, 8_000) == pytest.approx(80_000)    # yastıklı boyla
    assert lc.max_fitting_capital(60_000, unit, 1.25, 8_000) == pytest.approx(8_000)      # eşikte yastık aşar
    assert lc.max_fitting_capital(700_000, unit, 1.0, 0.0) == pytest.approx(100_000)      # yastık kapalı


def test_report_and_summary_name_the_rejected_coins(wcfg):
    symbols = ["BTCUSDT", "XYZUSDT"]
    tiers = {"BTCUSDT": WIDE, "XYZUSDT": TIGHT}
    rows = lc.check_all(wcfg, symbols, tiers, 4000.0, 13)
    summary = lc.summary_by_leverage(wcfg, symbols, tiers, 4000.0, 13)
    assert summary == {11: [], 12: [], 13: ["XYZUSDT"], 14: ["XYZUSDT"], 15: ["XYZUSDT"]}
    text = "\n".join(lc.format_report(wcfg, rows, 4000.0, 13, "canlı botun evreni", summary))
    assert "✅ BTC" in text and "❌ XYZ" in text and "reddedilir (-2027)" in text
    assert "1 / 2 coinde sığmıyor: XYZ" in text
    assert "12x 0 | 13x 1 (XYZ)" in text
    rows_hi = lc.check_all(wcfg, symbols, tiers, 4000.0, 21)
    assert "21x ayarlanamaz" in "\n".join(lc.format_report(wcfg, rows_hi, 4000.0, 21, "x", {}))


def test_live_symbols_prefers_the_saved_ranking(wcfg):
    state = BotState(mode="paper", start_capital=4000.0)
    state.futures_ranking = {"symbols": ["BTCUSDT", "ETHUSDT", "XYZUSDT"]}
    cfg = replace(wcfg, futures_universe=2, futures_universe_with_list=False)
    rank = lambda syms: sorted(syms)  # noqa: E731
    syms, source = lc.live_symbols(cfg, state, lambda: ["AAAUSDT"], rank, lambda: ["SOL"])
    assert syms == ["BTCUSDT", "ETHUSDT"] and source == "canlı botun evreni"
    syms, source = lc.live_symbols(cfg, None, lambda: ["ZZZUSDT", "AAAUSDT", "MMMUSDT"], rank, lambda: ["SOL"])
    assert syms == ["AAAUSDT", "MMMUSDT"] and "hacme" in source
    syms, _ = lc.live_symbols(replace(cfg, futures_universe_with_list=True), state, list, rank, lambda: ["SOL"])
    assert syms == ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
    syms, source = lc.live_symbols(replace(cfg, futures_universe=0), state, list, rank, lambda: ["SOL", "BTC"])
    assert syms == ["SOLUSDT", "BTCUSDT"] and source == "FUTURES_COINS listesi"
    assert lc.rank_by_volume({"A": {"qv": 1.0}, "B": {"qv": 5.0}}, ["A", "B", "C"]) == ["B", "A", "C"]


class TierCcxt(FakeCcxt):
    def fetch_leverage_tiers(self, symbols=None, params=None):
        self.calls.append(("fetch_leverage_tiers", tuple(symbols or ())))
        return {ccxt_symbol("BTCUSDT"): WIDE, ccxt_symbol("ETHUSDT"): TIGHT}


def test_exchange_reads_tiers_keyed_by_symbol(wcfg):
    fake = TierCcxt()
    ex = FuturesExchange(wcfg, exchange=fake)
    tiers = ex.leverage_tiers(["BTCUSDT", "ETHUSDT", "NOPEUSDT"])
    assert tiers == {"BTCUSDT": WIDE, "ETHUSDT": TIGHT, "NOPEUSDT": []}
    assert fake.calls[-1] == ("fetch_leverage_tiers", (ccxt_symbol("BTCUSDT"), ccxt_symbol("ETHUSDT"),
                                                       ccxt_symbol("NOPEUSDT")))


class CheckExchange:
    """run_check'in kullandığı FuturesExchange yüzü: emir ucu yok (kontrol emir veremez)."""

    def __init__(self, fail_depth=()):
        self.fail_depth = set(fail_depth)
        self.loaded = False

    def load_markets(self):
        self.loaded = True
        return 3

    def eligible_symbols(self, min_age_days=0.0):
        return ["BTCUSDT", "XYZUSDT", "ETHUSDT", "GONEUSDT"]

    @staticmethod
    def has_market(symbol):
        return symbol != "GONEUSDT"

    def tickers_24h(self):
        return {"BTCUSDT": {"qv": 9e9}, "GONEUSDT": {"qv": 8e9}, "XYZUSDT": {"qv": 5e8}, "ETHUSDT": {"qv": 1e6}}

    def leverage_tiers(self, symbols):
        return {s: (TIGHT if s == "XYZUSDT" else WIDE) for s in symbols}

    def book_depth(self, symbol, pct=1.0):
        if symbol in self.fail_depth:
            raise RuntimeError("defter yok")
        return 100.0, 100.1, 1e9, 1e9


def test_run_check_prints_the_table_without_trading(wcfg):
    lines = []
    cfg = replace(wcfg, futures_universe=3, futures_universe_with_list=False, futures_depth_cap_pct=20.0)
    ex = CheckExchange(fail_depth={"XYZUSDT"})
    assert lc.run_check(cfg, 4000.0, None, exchange=ex, out=lines.append, max_allowed=20) == 0
    text = "\n".join(lines)
    assert ex.loaded and "24 saatlik hacme göre en hacimliler" in text
    assert "❌ XYZ" in text and "✅ BTC" in text
    assert "Emir defteri okunamayan coinler (derinlik sınırı yok sayıldı): XYZ" in text
    assert "bulunamayan pariteler (atlandı): GONE" in text and "ETH" not in text   # Evren: ilk 3 → BTC, GONE, XYZ
    assert not hasattr(ex, "market_order")


def test_run_check_needs_api_keys(wcfg):
    lines = []
    assert not wcfg.has_binance_keys
    assert lc.run_check(wcfg, 4000.0, out=lines.append) == 1
    assert "BINANCE_API_KEY" in lines[0]


def test_main_flag_parses_and_refuses_spot(cfg):
    import main
    args = main.parse_args(["--kaldirac-kontrol", "--sermaye", "5000"])
    assert args.kaldirac_kontrol and args.sermaye == 5000
    assert main.leverage_check_cli(cfg, args) == main.EXIT_CONFIG     # Spot stratejide anlamsız

"""Derin çöküşte derinlik sınırı (FUTURES_DEPTH_CAP_DEEP_PCT / FUTURES_DEPTH_DEEP_X; rapor 42 araştırması, 29 Kasım):
çöküşün düşüşü eşiğin X katı ve üstündeyse derinliğe göre boy daha büyük yüzdeyle (diğer sinyallerde
FUTURES_DEPTH_CAP_PCT). Ortak kural (config), ayarlar, backtest (sınır, işlem bayrağı, rapor satırları), canlı bot
(girişten önce defter) ve Telegram satırları. Sahte borsa ve verilerle; gerçek emir yok."""
from dataclasses import replace

import pytest

import futures_backtest as fb
from config import ConfigError, _setting_notes, depth_cap_pct_for, load_config
from runtime_settings import EDITABLE
from strategy import FUT_BAR_MS, FuturesSignal
from test_futures import BASE_MS, fcfg, make_fbot, params, window  # noqa: F401 - pytest fikstürü
from test_futures_cascade import live_cfg, press
from test_futures_depth import WIN, DepthCcxt, FakeDepth, bt_data, bt_sig, depth_closes
from test_settings_menu import buttons, env_text, fut  # noqa: F401 - pytest fikstürü

DEEP = {"tactic": 1.0, "drop_pct": 20.0, "thr_pct": 10.0}         # Düşüş / eşik = 2
MILD = {"tactic": 1.0, "drop_pct": 12.0, "thr_pct": 10.0}         # 1.2


# ====================================================================== ortak kural ve ayarlar
def test_shared_rule():
    assert depth_cap_pct_for(20.0, 30.0, 1.5, DEEP) == 30.0
    assert depth_cap_pct_for(20.0, 30.0, 1.5, MILD) == 20.0
    assert depth_cap_pct_for(20.0, 30.0, 2.5, DEEP) == 20.0                     # Oran 2 < 2.5
    assert depth_cap_pct_for(20.0, 0.0, 1.5, DEEP) == 20.0                      # Kural kapalı
    assert depth_cap_pct_for(0.0, 30.0, 1.5, DEEP) == 0.0                       # Derinliğe göre boy kapalı
    assert depth_cap_pct_for(20.0, 30.0, 1.5, {"tactic": 2.0}) == 20.0          # Ek modül: oran yok
    assert depth_cap_pct_for(20.0, 30.0, 1.5, None) == 20.0


def test_settings_defaults_validation_env_note(fcfg, monkeypatch, tmp_path):
    assert (fcfg.futures_depth_cap_deep_pct, fcfg.futures_depth_deep_x) == (0.0, 2.0)
    on = replace(fcfg, futures_depth_cap_pct=20.0, futures_depth_cap_deep_pct=30.0, futures_depth_deep_x=1.5)
    on.validate()
    for bad in (dict(futures_depth_cap_deep_pct=60.0), dict(futures_depth_cap_deep_pct=0.5),
                dict(futures_depth_deep_x=1.0), dict(futures_depth_deep_x=11.0)):
        with pytest.raises(ConfigError):
            replace(on, **bad).validate()
    monkeypatch.setenv("FUTURES_DEPTH_CAP_PCT", "20")
    monkeypatch.setenv("FUTURES_DEPTH_CAP_DEEP_PCT", "30")
    monkeypatch.setenv("FUTURES_DEPTH_DEEP_X", "1.5")
    for key in ("FUTURES_DEPTH_CAP_DEEP_PCT", "FUTURES_DEPTH_DEEP_X"):
        assert EDITABLE[key].attr == key.lower()
    loaded = load_config(env_file=str(tmp_path / "x.env"), mode_override="paper")
    p = fb.params_from_cfg(loaded)
    assert (loaded.futures_depth_cap_deep_pct, p.depth_deep_pct, p.depth_deep_x) == (30.0, 30.0, 1.5)
    assert not any("DEPTH_CAP_DEEP" in n for n in _setting_notes(on))
    note = [n for n in _setting_notes(replace(on, futures_depth_cap_pct=0.0)) if "DEPTH_CAP_DEEP" in n]
    assert len(note) == 1 and "etkisiz" in note[0]


# ====================================================================== backtest
def deep_case(**over):
    deep = bt_sig("AAAUSDT", BASE_MS)
    deep.metrics.update(DEEP)
    mild = bt_sig("BBBUSDT", BASE_MS + 2 * FUT_BAR_MS)
    mild.metrics.update(MILD)
    w = {(s.symbol, s.close_ms): window(WIN, start=s.close_ms) for s in (deep, mild)}
    base = dict(tp_pct=3.0, sl_pct=4.0, be_enabled=False, start_capital=1_000.0, depth_cap_pct=10.0,
                depth_deep_pct=30.0, depth_deep_x=1.5)
    p = params(**{**base, **over})                            # İstenen ~10.000; sınır %10 → 4.000, %30 → 12.000
    data = bt_data(FakeDepth({"AAAUSDT": 40_000, "BBBUSDT": 40_000}))
    return p, data, fb.simulate(p, data, [deep, mild], w)


def test_engine_uses_the_deep_cap_only_for_deep_crashes():
    p, data, res = deep_case()
    a, b = res.trades
    assert (a.symbol, b.symbol) == ("AAAUSDT", "BBBUSDT")
    assert a.depth_deep and not a.depth_capped and a.notional == pytest.approx(10_000)     # %30 → 12.000: bağlamadı
    assert not b.depth_deep and b.depth_capped and b.notional == pytest.approx(4_000)      # %10
    line = [x for x in fb.depth_lines(p, data, res) if x.startswith("🕳️")]
    assert line and "eşiğin 1.5 katı ve üstündeyse sınır küçük tarafın %30'i (diğerlerinde %10" in line[0]
    assert "A'da 1 işlem, 0'i yine sınıra takıldı" in line[0]
    _p, _d, strict = deep_case(depth_deep_x=2.5)                                 # Oran 2 < 2.5: ana sınır
    assert not strict.trades[0].depth_deep and strict.trades[0].notional == pytest.approx(4_000)
    _p, _d, off = deep_case(depth_deep_pct=0.0)
    assert off.trades[0].notional == pytest.approx(4_000) and not off.trades[0].depth_deep
    assert [x for x in fb.depth_lines(_p, _d, off) if x.startswith("🕳️")] == []
    _p, _d, wave = deep_case(max_positions=2)                                    # Dalga modu motoru
    assert wave.trades[0].depth_deep and not wave.trades[0].depth_capped


def test_variant_rows(fcfg):
    base = fb.params_from_cfg(replace(fcfg, futures_depth_cap_pct=20.0))
    assert dict(fb.depth_deep_rows(base, lambda **kw: kw)) == {
        "Derin çöküşte (≥ eşik ×2) derinlik sınırı %30": {"depth_deep_pct": 30.0, "depth_deep_x": 2.0}}
    on = fb.params_from_cfg(replace(fcfg, futures_depth_cap_pct=20.0, futures_depth_cap_deep_pct=30.0))
    got = dict(fb.depth_deep_rows(on, lambda **kw: kw))
    assert got == {"Derin çöküş sınırı kapalı": {"depth_deep_pct": 0.0},
                   "Derin çöküş sınırı %25 (şimdi %30)": {"depth_deep_pct": 25.0},
                   "Derin çöküş: düşüş ≥ eşik ×1.5 (şimdi ×2)": {"depth_deep_x": 1.5},
                   "Derin çöküş: düşüş ≥ eşik ×3 (şimdi ×2)": {"depth_deep_x": 3.0}}
    assert fb.depth_deep_rows(fb.params_from_cfg(fcfg), lambda **kw: kw) == []   # Derinliğe göre boy kapalı


# ====================================================================== canlı bot
def test_live_entry_uses_the_deep_cap(fcfg, tmp_path):
    cfg = live_cfg(fcfg, futures_leverage=2, futures_depth_cap_pct=10.0, futures_depth_cap_deep_pct=30.0)
    fake = DepthCcxt(depth_closes(), {"SOLUSDT": 20_000, "ADAUSDT": 20_000}, free=3_000.0)
    bot, _fake, _notes, _clock = make_fbot(cfg, tmp_path, fake=fake)
    deep = FuturesSignal("SOLUSDT", "long", 95.0, BASE_MS - FUT_BAR_MS, 9.0, dict(DEEP))
    assert bot._apply_depth_cap(deep, 2_500.0, 2) == 2_500.0                   # 5.000 < %30 sınırı 6.000
    assert "depth_cap" not in deep.metrics
    deep2 = FuturesSignal("SOLUSDT", "long", 95.0, BASE_MS - FUT_BAR_MS, 9.0, dict(DEEP))
    assert bot._apply_depth_cap(deep2, 4_000.0, 2) == pytest.approx(3_000.0)   # 8.000 → 6.000
    assert deep2.metrics["depth_deep_pct"] == 30.0
    assert "Derinliğe göre boy: pozisyon 6.000 USDT ile sınırlı (derin çöküş: %30; ±%1 içinde" in deep2.note()
    mild = FuturesSignal("ADAUSDT", "long", 92.0, BASE_MS - FUT_BAR_MS, 9.0, dict(MILD))
    assert bot._apply_depth_cap(mild, 2_500.0, 2) == pytest.approx(1_000.0)    # Ana sınır %10 → 2.000
    assert "depth_deep_pct" not in mild.metrics
    bot.cfg = replace(cfg, futures_depth_cap_deep_pct=0.0)
    bot._depth_cache.clear()
    off = FuturesSignal("SOLUSDT", "long", 95.0, BASE_MS - FUT_BAR_MS, 9.0, dict(DEEP))
    assert bot._apply_depth_cap(off, 2_500.0, 2) == pytest.approx(1_000.0)     # Kural kapalı: ana sınır


# ====================================================================== Telegram
def test_risk_page_deep_rows_and_status(fut):
    bot, notes = fut
    press(bot, "risk")
    assert not any("FUTURES_DEPTH_CAP_DEEP_PCT" in d for d in buttons(notes.menus[-1][1]))   # Defter sınırı kapalı
    press(bot, "kv:risk:FUTURES_DEPTH_CAP_PCT:20")
    text, keyboard, _mid = notes.menus[-1]
    data = buttons(keyboard)
    assert "🕳️ Derin çöküşte: aynı sınır" in text and "kv:risk:FUTURES_DEPTH_CAP_DEEP_PCT:30" in data
    assert not any("FUTURES_DEPTH_DEEP_X" in d for d in data)
    press(bot, "kv:risk:FUTURES_DEPTH_CAP_DEEP_PCT:30")
    assert bot.cfg.futures_depth_cap_deep_pct == 30.0 and "FUTURES_DEPTH_CAP_DEEP_PCT=30" in env_text(bot)
    text, keyboard, _mid = notes.menus[-1]
    assert "düşüş eşiğin 2 katı ve üstündeyse sınır %30" in text
    assert "kv:risk:FUTURES_DEPTH_DEEP_X:3" in buttons(keyboard)
    press(bot, "kv:risk:FUTURES_DEPTH_DEEP_X:3")
    assert bot.cfg.futures_depth_deep_x == 3.0 and "FUTURES_DEPTH_DEEP_X=3" in env_text(bot)

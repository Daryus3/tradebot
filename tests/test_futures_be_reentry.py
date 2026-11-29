"""Başabaştan sonra yeniden giriş (FUTURES_BE_REENTRY_X / _SIZE_PCT; rapor 40 araştırması, 29 Kasım): ek pozisyon başabaş
stopuyla kapanınca, çöküş düşüşü eşiğin X katı ve üstündeyse ve dalgada başka pozisyon hâlâ açıksa aynı coine hemen yeniden
girilir; yeni pozisyon kendi Kâr Al / zarar kes / zaman stopu / başabaşıyla izlenir. Ortak kural (config), ayarlar,
backtest (sentetik sinyal, işlem bayrağı, rapor satırları), canlı / test modunda yeniden giriş ve pozisyon notu, Telegram
satırı. Sahte borsalarla; gerçek emir yok."""
from dataclasses import replace

import pytest

import futures_backtest as fb
from config import (BE_REENTRY_BE_PCT, BE_REENTRY_FLOOR_PCT, BE_REENTRY_HOLD_MIN, BE_REENTRY_SL_PCT, BE_REENTRY_TP_PCT,
                    ConfigError, _setting_notes, be_reentry_metrics, be_reentry_ok, futures_be_trigger, futures_tp_pct,
                    load_config)
from runtime_settings import EDITABLE
from test_futures import BASE_MS, fcfg, make_fbot, params, signal, window  # noqa: F401 - pytest fikstürü
from test_futures_cascade import press
from test_futures_day_brake import bt_data, bt_sig

MIN = fb.MIN_MS
FLAT = [(100, 100.2, 99.8, 100.0)] * 60
# +%0.5 (ek pozisyon başabaşı +%0.4 tetiklenir), tabana (+%0.15) iner, sonraki mum yatay, sonra +%5 (yeniden giriş Kâr Al)
WAVE = [(100, 100.5, 99.9, 100.4), (100.4, 100.45, 100.1, 100.2), (100.2, 100.3, 100.1, 100.25),
        (100.25, 105.5, 100.2, 105.0)] + FLAT
EARLY_TP = [(100, 100.2, 99.8, 100.0), (100, 103.5, 99.9, 103.0)] + FLAT      # İlk pozisyon 2. mumda Kâr Al (%3)
DEEP = {"tactic": 1.0, "drop_pct": 20.0, "thr_pct": 10.0}                         # Düşüş / eşik = 2
WAVE_CFG = dict(futures_max_positions=4, futures_leverage=3, breakeven_enabled=True, breakeven_trigger_pct=1.1,
                breakeven_floor_pct=0.15, futures_extra_be_trigger_pct=0.4, futures_extra_size_pct=100.0)


# ====================================================================== ortak kural ve ayarlar
def test_shared_rule():
    assert be_reentry_ok(1.5, True, DEEP, False)
    assert not be_reentry_ok(0.0, True, DEEP, False)                                # Kapalı
    assert not be_reentry_ok(1.5, False, DEEP, False)                               # İlk pozisyon değil
    assert not be_reentry_ok(1.5, True, DEEP, True)                                 # Kendisi yeniden giriş: zincir yok
    assert not be_reentry_ok(1.5, True, {"drop_pct": 14.0, "thr_pct": 10.0}, False)  # Oran 1.4 < 1.5
    assert not be_reentry_ok(1.5, True, {"tactic": 2.0}, False)                     # Oran yok (ek modül)
    m = be_reentry_metrics({**DEEP, "hot_be": 0.8, "be_trigger": 0.4, "tp_pct": 8.0, "extra": 1.0, "size_pct": 50.0},
                           50.0)
    assert m["drop_pct"] == 20.0 and "hot_be" not in m and "be_trigger" not in m and "extra" not in m
    assert (m["be_re"], m["re_tp"], m["re_sl"], m["re_hold"], m["re_be"], m["re_floor"], m["re_size_pct"]) == (
        1.0, BE_REENTRY_TP_PCT, BE_REENTRY_SL_PCT, float(BE_REENTRY_HOLD_MIN), BE_REENTRY_BE_PCT, BE_REENTRY_FLOOR_PCT,
        50.0)
    assert "re_size_pct" not in be_reentry_metrics(DEEP, 100.0)


def test_exit_overrides(fcfg):
    cfg = replace(fcfg, take_profit_pct=6.0, futures_small_tp_x=1.5, futures_small_tp_pct=5.0, **WAVE_CFG)
    re_m = be_reentry_metrics({"tactic": 1.0, "drop_pct": 11.0, "thr_pct": 10.0, "hot_deep_tp": 8.0}, 100.0)
    assert futures_tp_pct(cfg, re_m) == BE_REENTRY_TP_PCT                           # Küçük çöküş / sıcak Kâr Al değil
    assert futures_be_trigger(cfg, 1, re_m) == BE_REENTRY_BE_PCT
    assert futures_be_trigger(cfg, 1, {"hot_be": 0.8}) == 0.8 and futures_be_trigger(cfg, 1) == 0.4


def test_settings_defaults_validation_env_note(fcfg, monkeypatch, tmp_path):
    assert (fcfg.futures_be_reentry_x, fcfg.futures_be_reentry_size_pct) == (0.0, 100.0)
    on = replace(fcfg, futures_be_reentry_x=1.5, futures_be_reentry_size_pct=50.0, **WAVE_CFG)
    on.validate()
    for bad in (dict(futures_be_reentry_x=0.5), dict(futures_be_reentry_x=11.0), dict(futures_be_reentry_size_pct=5.0),
                dict(futures_be_reentry_size_pct=150.0)):
        with pytest.raises(ConfigError):
            replace(on, **bad).validate()
    monkeypatch.setenv("FUTURES_BE_REENTRY_X", "1.5")
    monkeypatch.setenv("FUTURES_BE_REENTRY_SIZE_PCT", "50")
    for key in ("FUTURES_BE_REENTRY_X", "FUTURES_BE_REENTRY_SIZE_PCT"):
        assert EDITABLE[key].attr == key.lower()
    loaded = load_config(env_file=str(tmp_path / "x.env"), mode_override="paper")
    p = fb.params_from_cfg(loaded)
    assert (loaded.futures_be_reentry_x, p.be_reentry_x, p.be_reentry_size_pct) == (1.5, 1.5, 50.0)
    assert (p.be_reentry_tp_pct, p.be_reentry_sl_pct, p.be_reentry_hold_min) == (5.0, 5.0, 120)
    assert not any("BE_REENTRY" in n for n in _setting_notes(on))                 # Açılış notu yok
    for off in (dict(futures_max_positions=1), dict(breakeven_enabled=False), dict(futures_entry_order="limit")):
        note = [n for n in _setting_notes(replace(on, **off)) if "BE_REENTRY" in n]
        assert len(note) == 1 and "etkisiz" in note[0]


# ====================================================================== backtest
def reentry_case(over, first_rows=FLAT, extra_metrics=DEEP):
    """İlk pozisyon (AAA, açık kalır) ve ek pozisyon (BBB, başabaşla kapanır, sonra fiyat +%5 gider)."""
    first = bt_sig("AAAUSDT", BASE_MS)
    extra = bt_sig("BBBUSDT", BASE_MS + MIN)
    extra.metrics.update(extra_metrics)
    w = {(first.symbol, first.close_ms): window(first_rows, start=first.close_ms),
         (extra.symbol, extra.close_ms): window(WAVE, start=extra.close_ms)}
    base = dict(tp_pct=3.0, sl_pct=4.0, be_enabled=True, be_trigger_pct=1.1, be_floor_pct=0.15, extra_be_trigger_pct=0.4,
                hold_min=30, max_positions=3, taker_fee=0.001, loss_cooldown_min=240)   # Başabaş komisyonla eksi
    p = params(**{**base, **over})
    res = fb.simulate(p, bt_data(), [first, extra], w)
    return p, res


def test_engine_reenters_after_breakeven():
    p, res = reentry_case(dict(be_reentry_x=1.5, be_reentry_size_pct=50.0))
    a, b, c = res.trades
    assert (a.symbol, b.symbol, c.symbol) == ("AAAUSDT", "BBBUSDT", "BBBUSDT")
    assert b.reason == "BE" and not b.be_re and b.pnl < 0                         # Komisyonla küçük eksi: bekleme başlar
    assert c.be_re and c.entry_ms == b.exit_ms + MIN and c.entry == pytest.approx(100.2)
    assert c.reason == "TP" and c.exit == pytest.approx(100.2 * 1.05)            # Yeniden girişin Kâr Al'ı %5
    assert c.margin / b.margin == pytest.approx(0.5, rel=0.02)                    # Boy %50 (bekleme uygulanmadı)
    _p, plain = reentry_case(dict(be_reentry_x=0.0))
    late = bt_sig("BBBUSDT", c.entry_ms)                                          # Aynı anda gerçek sinyal: beklemede
    late.metrics.update(DEEP)
    assert fb.cooldown_block(_p, late, {"BBBUSDT": c.entry_ms + 60 * MIN}, {}) is not None
    line = fb.be_reentry_line(p, res)
    assert line.startswith("♻️ Başabaştan sonra yeniden giriş: ek pozisyon başabaşla kapanınca, çöküş düşüşü eşiğin 1.5")
    assert "boy normalin %50'si" in line and "A'da 1 yeniden giriş" in line
    _p, off = reentry_case({})
    assert len(off.trades) == 2 and fb.be_reentry_line(_p, off) == ""            # Kural kapalı
    _p, mild = reentry_case(dict(be_reentry_x=1.5), extra_metrics={"tactic": 1.0, "drop_pct": 12.0, "thr_pct": 10.0})
    assert len(mild.trades) == 2                                                  # Oran 1.2 < 1.5
    _p, alone = reentry_case(dict(be_reentry_x=1.5), first_rows=EARLY_TP)
    assert len(alone.trades) == 2 and alone.skipped[fb.BE_REENTRY_ALONE] == 1     # Dalgada açık pozisyon kalmadı
    _p, nobe = reentry_case(dict(be_reentry_x=1.5, be_enabled=False))
    assert not any(t.be_re for t in nobe.trades)                                  # Başabaş kapalı: başabaş çıkışı yok


def test_variant_rows(fcfg):
    wave = replace(fcfg, **WAVE_CFG)
    rows = dict(fb.be_reentry_rows(fb.params_from_cfg(wave), lambda **kw: kw))
    assert rows == {"Başabaştan sonra yeniden giriş (≥ eşik ×1.5, boy %50)": {"be_reentry_x": 1.5,
                                                                             "be_reentry_size_pct": 50.0}}
    on = fb.params_from_cfg(replace(wave, futures_be_reentry_x=1.5, futures_be_reentry_size_pct=50.0))
    got = dict(fb.be_reentry_rows(on, lambda **kw: kw))
    assert got["Başabaştan sonra yeniden giriş kapalı"] == {"be_reentry_x": 0.0}
    assert got["Yeniden giriş: düşüş ≥ eşik ×2 (şimdi ×1.5)"] == {"be_reentry_x": 2.0}
    assert got["Yeniden giriş boyu %100 (şimdi %50)"] == {"be_reentry_size_pct": 100.0}
    assert got["Yeniden giriş zaman stopu 90 dk (şimdi 120 dk)"] == {"be_reentry_hold_min": 90} and len(got) == 5
    assert fb.be_reentry_rows(fb.params_from_cfg(fcfg), lambda **kw: kw) == []    # Tek pozisyonda satır yok


# ====================================================================== canlı / test modu
def live_bot(fcfg, tmp_path, **over):
    cfg = replace(fcfg, **{**WAVE_CFG, "futures_be_reentry_x": 1.5, "futures_be_reentry_size_pct": 50.0, **over})
    return make_fbot(cfg, tmp_path)


def be_close(bot, fake, symbol, t):
    """Fiyat +%0.5'e çıkar (ek pozisyon başabaşı), sonra tabanın altına iner: başabaş stopuyla kapanır."""
    pos = bot.state.positions[symbol]
    trig = float(pos.metrics.get("be_trigger", 1.1))
    fake.prices[symbol] = round(pos.entry_price * (1 + (trig + 0.1) / 100), 2)
    bot.manage_positions(t)
    assert bot.state.positions[symbol].breakeven_active
    fake.prices[symbol] = round(pos.entry_price * 0.999, 2)
    bot.manage_positions(t + 60)


def test_live_reentry_after_breakeven(fcfg, tmp_path):
    bot, fake, notes, clock = live_bot(fcfg, tmp_path)
    bot.open_futures(signal("BTCUSDT"), clock.t)
    eth = signal("ETHUSDT")
    eth.metrics.update(DEEP)
    first_eth = bot.open_futures(eth, clock.t)
    assert first_eth.metrics["extra"] == 1.0 and first_eth.metrics["be_trigger"] == 0.4
    be_close(bot, fake, "ETHUSDT", clock.t + 60)
    again = bot.state.positions["ETHUSDT"]                                       # Hemen yeniden girildi
    assert again is not first_eth and again.metrics["be_re"] == 1.0
    m = again.metrics
    assert (m["tp_pct"], m["sl_pct"], m["be_trigger"], m["be_floor"], m["hold_min"]) == (5.0, 5.0, 2.0, 0.5, 120.0)
    assert again.tp_price == pytest.approx(round(again.entry_price * 1.05, 2), abs=0.011)
    assert again.sl_price == pytest.approx(round(again.entry_price * 0.95, 2), abs=0.011)
    assert again.margin_usdt / first_eth.margin_usdt == pytest.approx(0.5, rel=0.1)
    assert "Başabaştan sonra yeniden giriş: Kâr Al %5, zarar kes %5, başabaş +%2 → +%0.5, 120 dk, boy %50" in \
        again.signal_note
    msg = [x for x in notes.messages if "POZİSYON AÇILDI" in x and "ETHUSDT" in x][-1]
    assert "fiyat -%5 → ROE" in msg and "yeniden giriş" in msg and "%0.5 üstüne çekilir" in msg
    be_close(bot, fake, "ETHUSDT", clock.t + 300)                                 # Yeniden giriş de başabaşla kapanır:
    assert "ETHUSDT" not in bot.state.positions                                  # zincir yok


def test_live_no_reentry_cases(fcfg, tmp_path):
    bot, fake, _notes, clock = live_bot(fcfg, tmp_path / "mild")
    bot.open_futures(signal("BTCUSDT"), clock.t)
    eth = signal("ETHUSDT")
    eth.metrics.update({"tactic": 1.0, "drop_pct": 12.0, "thr_pct": 10.0})       # Oran 1.2 < 1.5
    bot.open_futures(eth, clock.t)
    be_close(bot, fake, "ETHUSDT", clock.t + 60)
    assert "ETHUSDT" not in bot.state.positions
    alone, fake2, _n, clock2 = live_bot(fcfg, tmp_path / "alone")
    alone.open_futures(signal("BTCUSDT"), clock2.t)
    eth = signal("ETHUSDT")
    eth.metrics.update(DEEP)
    alone.open_futures(eth, clock2.t)
    alone.close_position(alone.state.positions["BTCUSDT"], __import__("risk").ExitReason.MANUAL)
    be_close(alone, fake2, "ETHUSDT", clock2.t + 60)                             # Dalgada açık pozisyon kalmadı
    assert not alone.state.positions
    off, fake3, _n, clock3 = live_bot(fcfg, tmp_path / "off", futures_be_reentry_x=0.0)
    off.open_futures(signal("BTCUSDT"), clock3.t)
    eth = signal("ETHUSDT")
    eth.metrics.update(DEEP)
    off.open_futures(eth, clock3.t)
    be_close(off, fake3, "ETHUSDT", clock3.t + 60)
    assert "ETHUSDT" not in off.state.positions                                  # Kural kapalı


# ====================================================================== Telegram
def test_wave_page_rows_and_status(fcfg, tmp_path):
    bot, _fake, notes, _clock = make_fbot(replace(fcfg, futures_tactic="crash", **WAVE_CFG), tmp_path)
    env = tmp_path / ".env"
    env.write_text("BINANCE_API_KEY=gizli\n", encoding="utf-8")
    bot.settings_path = env
    press(bot, "pg:fw")
    data = [d for row in notes.menus[-1][1] for _l, d in row]
    assert "kv:fw:FUTURES_BE_REENTRY_X:1.5" in data and not any("FUTURES_BE_REENTRY_SIZE_PCT" in d for d in data)
    press(bot, "kv:fw:FUTURES_BE_REENTRY_X:1.5")
    assert bot.cfg.futures_be_reentry_x == 1.5 and "FUTURES_BE_REENTRY_X=1.5" in env.read_text()
    data = [d for row in notes.menus[-1][1] for _l, d in row]
    assert "kv:fw:FUTURES_BE_REENTRY_SIZE_PCT:50" in data
    press(bot, "kv:fw:FUTURES_BE_REENTRY_SIZE_PCT:50")
    text = notes.menus[-1][0]
    assert ("♻️ Başabaştan sonra yeniden giriş: ek pozisyon başabaşla kapanınca (düşüş ≥ eşik ×1.5, dalgada başka "
            "pozisyon açıkken) aynı coine hemen girilir: Kâr Al %5, zarar kes %5, başabaş +%2 → +%0.5, 120 dk, boy %50.")\
        in text and len(text) <= 4000


def test_live_skips_stale_breakeven_exit(fcfg, tmp_path):
    """Kapanış geç fark edildiyse (ör. bağlantı kesintisi) eski başabaşa göre yeniden girilmez."""
    from risk import ExitReason
    bot, _fake, _notes, clock = live_bot(fcfg, tmp_path)
    bot.open_futures(signal("BTCUSDT"), clock.t)
    eth = signal("ETHUSDT")
    eth.metrics.update(DEEP)
    pos = bot.open_futures(eth, clock.t)
    pos.breakeven_active = True
    bot._finalize_futures(pos, pos.entry_price * 1.0015, 0.0, ExitReason.BREAKEVEN,
                          exit_ms=int((clock.t - 600) * 1000))                  # 10 dk önce kapanmış
    assert "ETHUSDT" not in bot.state.positions
    pos2 = bot.open_futures(eth, clock.t)
    pos2.metrics.update(DEEP)
    bot._finalize_futures(pos2, pos2.entry_price * 1.0015, 0.0, ExitReason.BREAKEVEN, exit_ms=int(clock.t * 1000))
    assert bot.state.positions["ETHUSDT"].metrics.get("be_re") == 1.0          # Taze kapanış: girildi

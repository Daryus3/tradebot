"""Sıcak seride ek pozisyonun başabaş tetiği (FUTURES_STREAK_HOT_BE_PCT; rapor 38 araştırması, 29 Kasım): son işlemlerin
ortalaması sıcak eşikteyken (FUTURES_STREAK_HOT_PCT) açılan ek pozisyon, ek pozisyon başabaşı (FUTURES_EXTRA_BE_TRIGGER_PCT)
yerine bu tetikle izlenir: dalga dönerken ek pozisyon erken başabaşa takılmaz. Ortak kural (config.futures_be_trigger),
ayarlar, backtest (yuvalı motor, işlem bayrağı, rapor satırları), canlı / test modunda pozisyonun başabaşı ve notu,
Telegram satırı. Sahte borsalarla; gerçek emir yok."""
from dataclasses import replace

import pytest

import futures_backtest as fb
from config import ConfigError, _setting_notes, futures_be_trigger, futures_streak_on, load_config
from runtime_settings import EDITABLE
from test_futures import BASE_MS, fcfg, make_fbot, params, signal, window  # noqa: F401 - pytest fikstürü
from test_futures_cascade import press
from test_futures_day_brake import LOSS, WIN, bt_data, bt_sig

MIN = fb.MIN_MS
FLAT = [(100, 100.2, 99.8, 100.0)] * 40                     # Ne hedef ne stop: zaman stopuna kadar açık
# +%0.6'ya çıkar (ek pozisyon başabaşı +%0.4 tetiklenir, +%0.8 tetiklenmez), tabana (+%0.15) iner, sonra Kâr Al'a (%3)
WAVE = [(100, 100.6, 99.9, 100.5), (100.5, 100.5, 100.1, 100.2)] + [(100.2, 103.5, 100.2, 103.2)] + FLAT
WAVE_CFG = dict(futures_max_positions=4, futures_leverage=3, breakeven_enabled=True, breakeven_trigger_pct=1.1,
                breakeven_floor_pct=0.15, futures_extra_be_trigger_pct=0.4)


# ====================================================================== ortak kural ve ayarlar
def test_shared_rule(fcfg):
    cfg = replace(fcfg, **WAVE_CFG)
    assert futures_be_trigger(cfg, 0) == 1.1 and futures_be_trigger(cfg, 1) == 0.4
    assert futures_be_trigger(cfg, 1, {"hot_be": 0.8}) == 0.8                   # Sıcak seride ek pozisyon
    assert futures_be_trigger(cfg, 0, {"hot_be": 0.8}) == 1.1                   # İlk pozisyona uygulanmaz
    assert futures_be_trigger(cfg, 2, {"hot_be": 0.0}) == 0.4                   # Kapalı
    assert futures_be_trigger(cfg, 2, {"hot_be": "x"}) == 0.4                   # Bozuk değer: ek pozisyon tetiği
    plain = replace(cfg, futures_extra_be_trigger_pct=0.0)                      # Faz 8 kapalıyken de çalışır
    assert futures_be_trigger(plain, 1) == 1.1 and futures_be_trigger(plain, 1, {"hot_be": 0.8}) == 0.8


def test_settings_defaults_validation_env_note(fcfg, monkeypatch, tmp_path):
    assert fcfg.futures_streak_hot_be_pct == 0.0
    wave = replace(fcfg, futures_streak_hot_be_pct=0.8, **WAVE_CFG)
    wave.validate()
    assert futures_streak_on(wave) and not futures_streak_on(replace(wave, futures_streak_hot_be_pct=0.0))
    for bad in (-0.5, 11.0, 0.1):                                               # 0.1 ≤ başabaş tabanı (%0.15)
        with pytest.raises(ConfigError):
            replace(wave, futures_streak_hot_be_pct=bad).validate()
    monkeypatch.setenv("FUTURES_STREAK_HOT_BE_PCT", "0.8")
    assert EDITABLE["FUTURES_STREAK_HOT_BE_PCT"].attr == "futures_streak_hot_be_pct"
    loaded = load_config(env_file=str(tmp_path / "x.env"), mode_override="paper")
    assert loaded.futures_streak_hot_be_pct == 0.8 and fb.params_from_cfg(loaded).streak_hot_be_pct == 0.8
    assert not any("HOT_BE" in n for n in _setting_notes(wave))                 # Açılış notu yok
    note = [n for n in _setting_notes(replace(wave, breakeven_enabled=False)) if "HOT_BE" in n]
    assert len(note) == 1 and "etkisiz" in note[0]                              # Başabaş kapalıyken etkisiz


# ====================================================================== backtest
def hot_be_case(over, outcome=WIN):
    """3 işlem kapanır (outcome), sonra ilk pozisyon (açık kalır) ve ek pozisyon (WAVE yolu) gelir."""
    sigs = [bt_sig(f"P{i}USDT", BASE_MS + i * 10 * MIN) for i in range(3)]
    first = bt_sig("AAAUSDT", BASE_MS + 40 * MIN)
    extra = bt_sig("BBBUSDT", BASE_MS + 41 * MIN)
    sigs += [first, extra]
    rows = {"AAAUSDT": FLAT, "BBBUSDT": WAVE}
    w = {(s.symbol, s.close_ms): window(rows.get(s.symbol, outcome), start=s.close_ms) for s in sigs}
    base = dict(tp_pct=3.0, sl_pct=4.0, be_enabled=True, be_trigger_pct=1.1, be_floor_pct=0.15, extra_be_trigger_pct=0.4,
                hold_min=30, max_positions=3, streak_trades=3)
    p = params(**{**base, **over})
    res = fb.simulate(p, bt_data(), sigs, w)
    return p, {t.symbol: t for t in res.trades}, res


def test_engine_hot_extra_uses_own_be_trigger():
    _p, off, _r = hot_be_case({})
    p_on, on, res = hot_be_case(dict(streak_hot_be_pct=0.8))
    assert off["BBBUSDT"].reason == "BE" and not off["BBBUSDT"].hot_be           # +%0.4'te başabaş, tabanda çıktı
    assert on["BBBUSDT"].reason == "TP" and on["BBBUSDT"].hot_be                 # +%0.8 tetiklenmedi: Kâr Al'a gitti
    assert not on["AAAUSDT"].hot_be and on["AAAUSDT"].reason == off["AAAUSDT"].reason   # İlk pozisyona uygulanmaz
    assert on["BBBUSDT"].margin == pytest.approx(off["BBBUSDT"].margin)          # Boy değişmez
    _p, cold, _r = hot_be_case(dict(streak_hot_be_pct=0.8), outcome=LOSS)       # Zararlı seride kural işlemez
    assert cold["BBBUSDT"].reason == "BE" and not cold["BBBUSDT"].hot_be
    _p, nobe, _r = hot_be_case(dict(streak_hot_be_pct=0.8, be_enabled=False))   # Başabaş kapalı: bayrak yok
    assert not nobe["BBBUSDT"].hot_be
    line = fb.streak_line(p_on, res)
    assert "sıcak seride (+%0.8 ve üstü) ek pozisyonun başabaş tetiği +%0.8" in line
    assert line.endswith("1 ek pozisyon sıcak başabaş tetiğiyle izlendi")
    assert fb.streak_on(p_on) and not fb.streak_on(replace(p_on, streak_hot_be_pct=0.0))


def test_variant_rows(fcfg):
    cold = dict(futures_streak_cold_size_pct=50.0)
    wave = replace(fcfg, **WAVE_CFG, **cold)
    rows = dict(fb.streak_rows(fb.params_from_cfg(wave), lambda **kw: kw))
    assert rows["Sıcak seride ek pozisyon başabaşı +%0.8"] == {"streak_hot_be_pct": 0.8}
    on = dict(fb.streak_rows(fb.params_from_cfg(replace(wave, futures_streak_hot_be_pct=0.8)), lambda **kw: kw))
    assert on["Sıcak seride ek pozisyon başabaşı normal"] == {"streak_hot_be_pct": 0.0}
    assert on["Sıcak seride ek pozisyon başabaşı +%0.6 (şimdi +%0.8)"] == {"streak_hot_be_pct": 0.6}
    assert on["Sıcak seride ek pozisyon başabaşı +%1 (şimdi +%0.8)"] == {"streak_hot_be_pct": 1.0}
    off = dict(fb.streak_rows(fb.params_from_cfg(replace(wave, breakeven_enabled=False)), lambda **kw: kw))
    assert not any("başabaş" in k for k in off)                                 # Başabaş kapalı: satır yok


# ====================================================================== canlı / test modu
def live_bot(fcfg, tmp_path, nets, **over):
    cfg = replace(fcfg, futures_extra_size_pct=100.0, **WAVE_CFG, **over)
    bot, fake, notes, clock = make_fbot(cfg, tmp_path)
    for i, n in enumerate(nets):
        bot.state.note_trade(clock.t - 1000 + i, n)
    return bot, fake, notes, clock


def test_live_extra_position_be_trigger_and_note(fcfg, tmp_path):
    bot, _fake, notes, clock = live_bot(fcfg, tmp_path / "hot", [1.0] * 6, futures_streak_hot_be_pct=0.8)
    first = bot.open_futures(signal("BTCUSDT"), clock.t)
    assert "be_trigger" not in first.metrics and "hot_be" not in first.metrics  # İlk pozisyon: ana tetik (+%1.1)
    extra = bot.open_futures(signal("ETHUSDT"), clock.t)
    assert extra.metrics["be_trigger"] == 0.8 and bot._be_trigger_pct(extra) == 0.8
    assert "Sıcak seri: başabaş tetiği +%0.8 (dalga dönerken ek pozisyona daha geniş alan)" in extra.signal_note
    assert any("Başabaş kalkanı" in m and "+%0.8" in m for m in notes.messages)
    cold, *_ = live_bot(fcfg, tmp_path / "cold", [-2.0] * 6, futures_streak_hot_be_pct=0.8)
    cold.open_futures(signal("BTCUSDT"), clock.t)
    plain = cold.open_futures(signal("ETHUSDT"), clock.t)
    assert plain.metrics["be_trigger"] == 0.4 and "hot_be" not in plain.metrics  # Soğuk seri: ek pozisyon tetiği
    off, *_ = live_bot(fcfg, tmp_path / "off", [1.0] * 6, futures_streak_cold_size_pct=50.0)
    off.open_futures(signal("BTCUSDT"), clock.t)
    assert off.open_futures(signal("ETHUSDT"), clock.t).metrics["be_trigger"] == 0.4   # Kural kapalı


# ====================================================================== Telegram
def test_wave_page_row_and_status(fcfg, tmp_path):
    bot, _fake, notes, _clock = live_bot(replace(fcfg, futures_tactic="crash"), tmp_path, [1.0] * 6)
    env = tmp_path / ".env"
    env.write_text("BINANCE_API_KEY=gizli\n", encoding="utf-8")
    bot.settings_path = env
    press(bot, "pg:fw")
    data = [d for row in notes.menus[-1][1] for _l, d in row]
    assert "kv:fw:FUTURES_STREAK_HOT_BE_PCT:0.8" in data
    press(bot, "kv:fw:FUTURES_STREAK_HOT_BE_PCT:0.8")
    assert bot.cfg.futures_streak_hot_be_pct == 0.8 and "FUTURES_STREAK_HOT_BE_PCT=0.8" in env.read_text()
    text = notes.menus[-1][0]
    assert "sıcakta ek pozisyon başabaşı +%0.8 | şu an %+1.00" in text and len(text) <= 4000


def test_open_message_labels_hot_deep_take_profit(fcfg, tmp_path):
    """Pozisyon mesajı: sıcak seride derin ek pozisyonun uzak Kâr Al'ı "küçük çöküş" diye yazılmaz (rapor 36 düzeltmesi)."""
    bot, _fake, notes, clock = live_bot(fcfg, tmp_path, [1.0] * 6, futures_extra_deep_x=3.0,
                                        futures_streak_hot_deep_tp_pct=8.0, take_profit_pct=6.0)
    bot.open_futures(signal("BTCUSDT"), clock.t)
    deep = signal("ETHUSDT")
    deep.metrics.update({"tactic": 1.0, "drop_pct": 35.0, "thr_pct": 10.0})
    pos = bot.open_futures(deep, clock.t)
    assert pos.metrics["tp_pct"] == 8.0
    msg = next(m for m in notes.messages if "POZİSYON AÇILDI" in m and "ETHUSDT" in m)
    assert "+%8 → ROE" in msg and "sıcak seri + derin çöküş" in msg and "küçük çöküş" not in msg

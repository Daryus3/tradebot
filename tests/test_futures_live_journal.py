"""Canlı vadeli bot: en hacimli N sıralamasının dayanıklılığı (geçici 24 saatlik hacim sıralaması, kayıtlı sıralama,
uyarı) ve canlı tarama kaydının backtest raporundaki "canlı bot karşılaştırması" bölümü."""
import json
from dataclasses import replace

import pytest
import requests

import futures_backtest as fb
from config import scan_log_path
from futures_exchange import FuturesError
from risk import ExitReason
from strategy import FUT_BAR_MS
from test_futures import BASE_MS, fcfg, make_fbot  # noqa: F401 - pytest fikstürü
from test_futures_universe import META, TICKERS, UniCcxt, ucfg  # noqa: F401 - pytest fikstürü


def journal(bot):
    return [json.loads(line) for line in bot.scan_log_path.read_text(encoding="utf-8").splitlines()]


# ====================================================================== sıralama
def test_ranking_failure_uses_24h_volume_and_warns_then_recovers(ucfg, tmp_path, monkeypatch):
    import futures_exchange
    calls = []

    def broken(self, *a):
        calls.append(1)
        raise FuturesError("bağlantı reddedildi")
    monkeypatch.setattr(futures_exchange.FuturesExchange, "seasoned_ranking", broken)
    bot, fake, notes, clock = make_fbot(ucfg, tmp_path, fake=UniCcxt(TICKERS, META))
    # Geçici evren: köklü paritelerin 24 saatlik hacmi (MID yaş filtresine takılır, stabil / hisse / endeks yok)
    assert bot.universe == ["BTCUSDT", "ETHUSDT", "SOLUSDT"] and bot._ranking_source == "24h"
    assert "geçici: 24 saatlik hacme göre" in bot.universe_label()
    assert any("sıralaması alınamadı" in m and "bağlantı reddedildi" in m for m in notes.messages)
    bot._refresh_universe(clock.t + 60)                                   # 10 dk dolmadan yeniden denenmez
    assert len(calls) == 1
    monkeypatch.setattr(futures_exchange.FuturesExchange, "seasoned_ranking",
                        lambda self, *a: [("SOLUSDT", 3.0), ("BTCUSDT", 2.0), ("ETHUSDT", 1.0)])
    bot._refresh_universe(clock.t + 700)
    assert bot.universe == ["SOLUSDT", "BTCUSDT", "ETHUSDT"] and bot._ranking_source == "avg"
    assert any(m.startswith("✅ En hacimli coin sıralaması alındı") for m in notes.messages)
    assert bot.state.futures_ranking["symbols"][:3] == ["SOLUSDT", "BTCUSDT", "ETHUSDT"]


def test_empty_ranking_without_fallback_keeps_list_and_shows_in_scan_report(fcfg, tmp_path, monkeypatch):
    import futures_exchange
    monkeypatch.setattr(futures_exchange.FuturesExchange, "seasoned_ranking", lambda self, *a: [])
    monkeypatch.setattr(futures_exchange.FuturesExchange, "eligible_symbols", lambda self, *a: [])
    cfg = replace(fcfg, futures_universe=20, futures_universe_with_list=True)
    bot, fake, notes, clock = make_fbot(cfg, tmp_path, fake=UniCcxt(TICKERS, META))
    assert bot.universe == [] and bot.universe_label().startswith("yalnız liste")
    assert sum("sıralaması alınamadı" in m for m in notes.messages) == 1
    bot.scan_and_enter(clock.t)
    report = bot.scan_report()
    assert "🪙 Evren: yalnız liste" in report and "sıralama boş geldi" in report


def test_saved_ranking_is_reused_after_restart(ucfg, tmp_path):
    fake = UniCcxt(TICKERS, META)
    bot, fake, _notes, clock = make_fbot(ucfg, tmp_path, fake=fake)
    saved = bot.state.futures_ranking
    assert saved["symbols"][:3] == ["BTCUSDT", "ETHUSDT", "SOLUSDT"] and saved["key"] == [1095, 180]
    (tmp_path / "2").mkdir()
    bot2, _f, _n, _c = make_fbot(ucfg, tmp_path / "2", fake=fake, clock=clock)
    fake.calls.clear()
    bot2._ranking, bot2._ranking_key = [], ()                            # Yeni süreç: bellekte sıralama yok,
    bot2.state.futures_ranking = dict(saved)                             # durum dosyasında var (yeniden başlatma)
    bot2._refresh_universe(clock.t + 60)
    assert bot2.universe == ["BTCUSDT", "ETHUSDT", "SOLUSDT"] and bot2._ranking_source == "avg"
    assert not [c for c in fake.calls if c[0] == "klines" and c[2] == "1d"]
    bot2._ranking = []
    bot2._refresh_universe(clock.t + 25 * 3600)                          # Kayıt bayat: yeniden sıralanır
    assert [c for c in fake.calls if c[0] == "klines" and c[2] == "1d"]


def test_seasoned_ranking_skips_few_network_errors_aborts_on_many(ucfg, tmp_path):
    fake = UniCcxt(TICKERS, META)
    bot, fake, _notes, _clock = make_fbot(ucfg, tmp_path, fake=fake)
    ex = bot.exchange
    orig = ex.average_volume

    def flaky(symbol, days):
        if symbol == "ETHUSDT":
            raise requests.ConnectionError("zaman aşımı")
        return orig(symbol, days)
    ex.average_volume = flaky
    assert [s for s, _v in ex.seasoned_ranking(1095, 180)] == ["BTCUSDT", "SOLUSDT", "DOGEUSDT"]
    ex.average_volume = lambda symbol, days: (_ for _ in ()).throw(requests.ConnectionError("ağ yok"))
    assert ex.seasoned_ranking(1095, 180) == []      # 4 parite (eşik 5): hepsi atlanır, sıralama boş
    ex.eligible_symbols = lambda min_age=0.0: [f"C{i}USDT" for i in range(40)]
    try:
        ex.seasoned_ranking(1095, 180)                # 40 paritenin 10'undan fazlası alınamadı: vazgeçilir
        raised = False
    except FuturesError as exc:
        raised = "paritenin hacim geçmişi alınamadı" in str(exc)
    assert raised


# ====================================================================== tarama kaydı
def test_scan_journal_records_scans_and_skip_reasons(ucfg, tmp_path):
    bot, fake, _notes, clock = make_fbot(ucfg, tmp_path, fake=UniCcxt(TICKERS, META))
    assert bot.scan_log_path == scan_log_path(tmp_path, "paper")
    bot.next_scan_at = 0
    bot.tick()                                                            # Tarama yapılır
    bot.state.paused = True
    clock.t += 300
    bot.next_scan_at = 0
    bot.tick()                                                            # Durdurulmuş: neden kaydedilir
    rows = journal(bot)
    assert rows[0]["t"] % FUT_BAR_MS == 0 and rows[0]["u"] == ["BTC", "ETH", "SOL"] and "a" in rows[0]
    assert rows[1]["skip"].startswith("yeni işlemler durdurulmuş")
    bot.state.paused = False
    clock.t += 300
    bot.next_scan_at = 0
    bot.tick()
    assert "u" not in journal(bot)[-1]                                    # Evren yalnızca değişince yazılır


def test_scan_journal_outcomes_and_prune(ucfg, tmp_path):
    bot, fake, _notes, clock = make_fbot(ucfg, tmp_path, fake=UniCcxt(TICKERS, META))
    bot._journal_scan(BASE_MS, ["BTCUSDT", "ETHUSDT"], ["ETHUSDT"], 9, {"ETHUSDT": "açıldı"}, 1, ["BTCUSDT"])
    row = journal(bot)[-1]
    assert row == {"t": BASE_MS, "u": ["BTC", "ETH"], "a": ["ETH"], "b": 9, "s": {"ETH": "açıldı"}, "x": ["BTC"],
                   "e": 1}
    old = BASE_MS - 40 * 86_400_000
    bot.scan_log_path.write_text(json.dumps({"t": old, "u": ["X"], "a": []}) + "\n"
                                 + json.dumps({"t": BASE_MS, "a": ["X"]}) + "\n", encoding="utf-8")
    bot._prune_scan_log()
    rows = journal(bot)
    assert rows == [{"t": BASE_MS, "a": ["X"], "u": ["X"]}]              # Eski satır silindi, evren taşındı


# ====================================================================== backtest karşılaştırması
def _trade(symbol, ms):
    return fb.FutTrade(symbol, "long", ms, ms + 600_000, 1.0, 1.01, "TP", 3, 1.0, 3.0, 0.0, 0.0, 0.03, 3.0, 0.0, 0.0,
                       0.0, False, False, 60_000)


def test_live_comparison_explains_each_backtest_trade(fcfg, tmp_path):
    t0 = BASE_MS
    path = tmp_path / "futures_scans_paper.jsonl"
    rows = [{"t": t0, "u": ["BTC", "ETH", "SOL"], "a": ["ETH", "SOL"], "s": {"ETH": "açıldı", "SOL": "boş yer yok"}},
            {"t": t0 + FUT_BAR_MS, "skip": "yeni işlemler durdurulmuş (/durdur)"},
            {"t": t0 + 2 * FUT_BAR_MS, "a": ["BTC"], "x": ["SOL"]},
            {"t": t0 + 4 * FUT_BAR_MS, "a": []}]
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    data = fb.FutData(t0, t0 + 6 * FUT_BAR_MS, [fb.Segment(t0 - 1, t0 + 6 * FUT_BAR_MS, ("BTC", "ETH", "SOL", "ZEC"))],
                      {}, ((), (), ()), (None, None), {}, None, "5m")
    trades = [_trade("ETHUSDT", t0), _trade("SOLUSDT", t0), _trade("BTCUSDT", t0 + FUT_BAR_MS),
              _trade("SOLUSDT", t0 + 2 * FUT_BAR_MS), _trade("BTCUSDT", t0 + 2 * FUT_BAR_MS),
              _trade("ZECUSDT", t0 + 4 * FUT_BAR_MS), _trade("ETHUSDT", t0 + 3 * FUT_BAR_MS),
              _trade("ETHUSDT", t0 + 9 * FUT_BAR_MS)]
    text = "\n".join(fb.live_comparison(fcfg, data, trades, path=path))
    assert "CANLI BOT KARŞILAŞTIRMASI" in text and "Kayıtlı 5 dk mum: 4 / 5" in text
    assert "backtestte olup canlıda olmayan: ZEC" in text
    assert "ETH: ✅ canlı da açtı" in text and "SOL: sinyal vardı ama boş yer yok" in text
    assert "BTC: taranmadı: yeni işlemler durdurulmuş" in text and "SOL: coin beklemedeydi" in text
    assert "BTC: coin analiz edildi ama canlı mumlarda sinyal çıkmadı" in text
    assert "ZEC: coin canlı evrende yoktu (canlı 3 coin tarıyordu)" in text
    assert "ETH: kayıt yok" in text                                      # O mumda kayıt yok (bot kapalı)
    assert "Backtest işlemleri bu aralıkta: 7 | canlı da açtı: 1" in text   # Kayıt sonrası işlem sayılmaz
    empty = fb.live_comparison(fcfg, data, trades, path=tmp_path / "yok.jsonl")
    assert "henüz yok" in empty[1]
    later = tmp_path / "later" / "futures_scans_paper.jsonl"
    later.parent.mkdir()
    later.write_text(json.dumps({"t": t0 + 30 * FUT_BAR_MS, "a": []}) + "\n", encoding="utf-8")
    assert "bir sonraki backtestte görünür" in fb.live_comparison(fcfg, data, trades, path=later)[1]
    other = tmp_path / "other"
    other.mkdir()
    (other / "futures_scans_live.jsonl").write_text(json.dumps({"t": t0, "a": []}) + "\n", encoding="utf-8")
    assert any("başka modda" in x for x in fb.live_comparison(fcfg, data, trades,
                                                              path=other / "futures_scans_paper.jsonl"))


def test_run_cli_report_includes_live_comparison(fcfg, tmp_path, monkeypatch):
    """run_cli raporu: kayıt varsa karşılaştırma bölümü A) bölümünden önce gelir (veri ve simülasyon sahte)."""
    t0 = BASE_MS
    data = fb.FutData(t0, t0 + FUT_BAR_MS, [fb.Segment(t0 - 1, t0 + FUT_BAR_MS, ("BTC",))], {}, ((), (), ()),
                      (None, None), {}, None, "5m")
    seen = {}
    monkeypatch.setattr(fb, "prepare", lambda *a, **k: data)
    monkeypatch.setattr(fb, "find_signals", lambda cfg, d: ([], fb.Funnel()))
    monkeypatch.setattr(fb, "load_windows", lambda *a, **k: {})
    monkeypatch.setattr(fb, "evaluate", lambda *a, **k: "ev")
    monkeypatch.setattr(fb, "live_comparison", lambda cfg, d, trades, **kw: ["🔍 CANLI BOT KARŞILAŞTIRMASI (deneme)"])
    monkeypatch.setattr(fb, "live_sized_run", lambda *a, **k: None)

    class Ev:
        trades = []

        class chained:
            trades = []
    monkeypatch.setattr(fb, "evaluate", lambda *a, **k: Ev)

    def fake_report(cfg, d, ev, funnel, levs, grid, variants, live=None):
        seen["live"] = live
        return "RAPOR"
    monkeypatch.setattr(fb, "format_report", fake_report)
    monkeypatch.setattr(fb, "save_trades_csv", lambda trades, path: path)
    report, _chart, _ev = fb.run_cli(fcfg, 7, None, tmp_path, chart=False, sensitivity=False, progress=lambda m: None)
    assert seen["live"] == ["🔍 CANLI BOT KARŞILAŞTIRMASI (deneme)"] and report.startswith("RAPOR")


# ====================================================================== canlı hesap büyüklüğünde backtest (rapor 50)
def _local(ms):
    from datetime import datetime
    return datetime.fromtimestamp(ms / 1000).strftime("%Y-%m-%d %H:%M:%S")


def _sized_files(tmp_path, t0):
    path = tmp_path / "futures_scans_paper.jsonl"
    rows = [{"t": t0, "u": ["BTC", "ETH", "SOL"], "a": ["ETH", "SOL", "BTC"],
             "s": {"ETH": "açıldı", "SOL": "açıldı", "BTC": "boş yer yok"}},
            {"t": t0 + FUT_BAR_MS, "a": ["BTC"]},
            {"t": t0 + 2 * FUT_BAR_MS, "a": []}]
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    (tmp_path / "equity_futures_paper.csv").write_text(
        "zaman,gerceklesen_bakiye,acik_kz,toplam_bakiye,acik_pozisyon\n"
        f"{_local(t0 - 3_600_000)},1500.0000,0,1500.0000,0\n{_local(t0 - 60_000)},1640.0000,0,1640.0000,0\n"
        f"{_local(t0 + 3_600_000)},900.0000,0,900.0000,0\n", encoding="utf-8")
    from state import TradeLog
    head = ",".join(TradeLog.HEADER)
    pad = "," * (len(TradeLog.HEADER) - 13)
    trades = [(t0 - 86_400_000, -5.0), (t0, -405.95), (t0 + 60_000, -66.62), (t0 + FUT_BAR_MS, 1.61)]
    body = "".join(f"{_local(o)},{_local(o + 60_000)},XUSDT,1,1,1,1,1,{p},0,0,STOP_LOSS,1{pad}\n" for o, p in trades)
    (tmp_path / "trades_futures_paper.csv").write_text(head + "\n" + body, encoding="utf-8")
    return path


def test_live_capital_and_trades_files(tmp_path):
    t0 = BASE_MS
    _sized_files(tmp_path, t0)
    eq = tmp_path / "equity_futures_paper.csv"
    assert fb.live_capital_at(eq, t0) == 1640.0                          # Hemen önceki kayıt
    assert fb.live_capital_at(eq, t0 - 7_200_000) == 1500.0              # Öncesi yok: ilk kayıt
    assert fb.live_capital_at(tmp_path / "yok.csv", t0) is None
    n, total = fb.live_trades_between(tmp_path / "trades_futures_paper.csv", t0, t0 + 2 * FUT_BAR_MS)
    assert n == 3 and total == pytest.approx(-405.95 - 66.62 + 1.61)     # Önceki günün işlemi sayılmaz
    assert fb.live_trades_between(tmp_path / "yok.csv", t0, t0) is None


def test_live_sized_run_starts_at_live_balance(fcfg, tmp_path, monkeypatch):
    t0 = BASE_MS
    path = _sized_files(tmp_path, t0)
    data = fb.FutData(t0 - FUT_BAR_MS, t0 + 6 * FUT_BAR_MS, [fb.Segment(t0 - FUT_BAR_MS, t0 + 6 * FUT_BAR_MS,
                                                                       ("BTC", "ETH", "SOL"))],
                      {}, ((), (), ()), (None, None), {}, None, "5m")
    seen = {}

    def fake_sim(p, d, sigs, win, kill_switch=False, start_ms=None, end_ms=None):
        seen.update(cap=p.start_capital, kill=kill_switch, start=start_ms, end=end_ms)
        return fb.FutResult(p, [_trade("ETHUSDT", t0), _trade("BTCUSDT", t0 + FUT_BAR_MS)],
                            [(t0, p.start_capital), (t0 + FUT_BAR_MS, p.start_capital - 12.34)], fb.Counter(),
                            start_ms, end_ms)
    monkeypatch.setattr(fb, "simulate", fake_sim)
    sized = fb.live_sized_run(fcfg, data, [], {}, path=path)
    assert seen == {"cap": 1640.0, "kill": True, "start": t0, "end": t0 + 3 * FUT_BAR_MS}
    assert sized["capital"] == 1640.0 and sized["pnl"] == pytest.approx(-12.34)
    assert sized["live"][0] == 3 and sized["live"][1] == pytest.approx(-470.96)
    text = "\n".join(fb.live_comparison(fcfg, data, [], path=path, sized=sized))
    assert "A hesabıyla (2020'den beri büyüyen tek hesap" in text and "Bu aralıkta backtestte işlem yok." in text
    assert "👤 Canlı hesap büyüklüğünde backtest (kayıt başındaki gerçekleşen bakiye 1.640,00 USDT" in text
    assert "Sonuç bu aralıkta: backtest 2 işlem, -12.34 USDT | canlı bot: 3 işlem, -470.96 USDT" in text
    assert "Backtest işlemleri: 2 | canlı da açtı: 1" in text and "BTC: taranmadı" not in text
    assert "ETH: ✅ canlı da açtı" in text and "BTC: coin analiz edildi ama canlı mumlarda sinyal çıkmadı" in text
    assert "Canlıda açılıp bu backtestte açılmayan: 1 (" in text and " SOL)" in text
    (tmp_path / "equity_futures_paper.csv").unlink()
    assert fb.live_sized_run(fcfg, data, [], {}, path=path) is None          # Bakiye kaydı yoksa kurulmaz
    assert fb.live_sized_run(fcfg, data, [], {}, path=tmp_path / "yok.jsonl") is None


def test_scan_error_is_journaled_and_reraised(ucfg, tmp_path):
    bot, fake, _notes, clock = make_fbot(ucfg, tmp_path, fake=UniCcxt(TICKERS, META))

    def boom(now):
        raise requests.ConnectionError("Binance'e ulaşılamadı")
    bot.scan_and_enter = boom
    bot.next_scan_at = 0
    try:
        bot.tick()
        raised = False
    except requests.ConnectionError:
        raised = True                                                     # Ana döngü her zamanki gibi ele alır
    assert raised and journal(bot)[-1]["skip"].startswith("tarama hatası (ConnectionError: Binance'e ulaşılamadı")


# ====================================================================== sermaye artışı (canlı vadeli)
def test_live_futures_sizes_on_bot_capital_until_sermayeekle(fcfg, tmp_path):
    """Cüzdana para eklenip bota tanıtılmazsa pozisyon eski sermayeyle açılır (kill-switch eski sermayeye göre kalır,
    büyük pozisyon ilk dalgalanmada kill-switch'i tetiklerdi); /sermayeekle sonrası yeni sermayeyle."""
    from commands import Command
    from test_futures import FakeCcxt, signal
    fake = FakeCcxt(free=1500.0)
    bot, fake, notes, _clock = make_fbot(fcfg, tmp_path, live=True, fake=fake)
    assert bot.state.capital == 30.0
    assert any("bota ayrılmamış 1470.00" in m and "/sermayeekle 1470.00" in m for m in notes.messages)
    fake.calls.clear()
    bot.open_futures(signal(), bot.time_fn())
    market = [c for c in fake.calls if c[0] == "create_order"][0]
    assert market[4] == pytest.approx(int(30 * 0.95 * 2 / 100 * 1000) / 1000)    # 1.500 değil, 30 USDT ile
    bot.close_position(bot.state.positions["BTCUSDT"], ExitReason.TAKE_PROFIT)
    bot.commands.handle(Command("sermayeekle", ["1470"]))
    assert any("sermaye eklensin mi" in m and "675.00 USDT" in m for m in notes.messages)
    bot.commands.handle(Command("evet"))
    assert bot.state.start_capital == pytest.approx(1500.0) and bot.loss_limit == pytest.approx(1500 * 0.45)
    fake.calls.clear()
    bot.open_futures(signal(), bot.time_fn())
    market = [c for c in fake.calls if c[0] == "create_order"][0]
    assert market[4] == pytest.approx(min(1500.0, bot.state.capital) * 0.95 * 2 / 100, rel=0.01)


def test_wallet_note_less_than_capital_and_paper_unchanged(fcfg, tmp_path):
    from test_futures import FakeCcxt
    bot, fake, notes, _clock = make_fbot(fcfg, tmp_path, live=True, fake=FakeCcxt(free=10.0))
    assert any("botun sermayesinden" in m and "az" in m for m in notes.messages)
    assert bot._available_margin() == pytest.approx(10.0)                       # Cüzdandaki kadar
    assert bot._wallet_note(30.5) is None                                         # Küçük fark: uyarı yok
    (tmp_path / "p").mkdir()
    paper, _f, paper_notes, _c = make_fbot(fcfg, tmp_path / "p", fake=FakeCcxt(free=1500.0))
    assert paper._available_margin() == pytest.approx(30.0)                     # Test modu: sanal bakiye
    assert not any("bota ayrılmamış" in m for m in paper_notes.messages)


def test_sermayeekle_texts_name_futures_wallet(fcfg, tmp_path):
    from commands import Command
    from test_futures import FakeCcxt
    bot, fake, notes, _clock = make_fbot(fcfg, tmp_path, live=True, fake=FakeCcxt(free=100.0))
    bot.commands.handle(Command("sermayeekle", []))
    assert any("vadeli (USDⓈ-M) cüzdanınıza" in m for m in notes.messages)
    bot.commands.handle(Command("sermayeekle", ["500"]))                  # Cüzdanda yalnız 70 USDT ayrılmamış
    assert any("Vadeli (USDⓈ-M) cüzdanda bota ayrılmamış" in m and "USDⓈ-M Vadeli cüzdanına aktarın" in m
               for m in notes.messages)


def test_comparison_stops_where_backtest_data_ends(fcfg, tmp_path, monkeypatch):
    import numpy as np
    t0 = BASE_MS
    path = _sized_files(tmp_path, t0)                                   # Kayıt: t0, t0 + 1 mum, t0 + 2 mum
    seg = [fb.Segment(t0 - FUT_BAR_MS, t0 + 6 * FUT_BAR_MS, ("BTC", "ETH", "SOL"))]
    btc_t = np.array([t0 - FUT_BAR_MS, t0])                             # Son BTC mumu t0'da açılıyor: veri t0 + 1 mumda biter
    data = fb.FutData(t0 - FUT_BAR_MS, t0 + 6 * FUT_BAR_MS, seg, {}, ((), (), ()), (btc_t, np.ones(2)), {}, None, "5m")
    assert fb.data_cover_ms(data) == t0 + FUT_BAR_MS
    text = "\n".join(fb.live_comparison(fcfg, data, [], path=path))
    when = fb._when_local
    assert f"bot kaydı: {when(t0)} → {when(t0 + FUT_BAR_MS)})" in text
    assert f"⚠️ Backtest verisi {when(t0 + FUT_BAR_MS)}'de bitiyor" in text
    assert fb.data_gap_line(data).startswith(f"⚠️ Veri {when(t0 + FUT_BAR_MS)}'de bitiyor")
    seen = {}

    def fake_sim(p, d, sigs, win, kill_switch=False, start_ms=None, end_ms=None):
        seen.update(start=start_ms, end=end_ms)
        return fb.FutResult(p, [], [(t0, p.start_capital)], fb.Counter(), start_ms, end_ms)
    monkeypatch.setattr(fb, "simulate", fake_sim)
    fb.live_sized_run(fcfg, data, [], {}, path=path)
    assert seen == {"start": t0, "end": t0 + 2 * FUT_BAR_MS}            # Canlı büyüklükteki hesap da orada biter
    full_t = np.arange(t0 - FUT_BAR_MS, t0 + 6 * FUT_BAR_MS, FUT_BAR_MS)
    full = replace(data, btc_close=(full_t, np.ones(len(full_t))))
    assert fb.data_cover_ms(full) == full.end_ms and fb.data_gap_line(full) is None
    assert "⚠️ Backtest verisi" not in "\n".join(fb.live_comparison(fcfg, full, [], path=path))
    assert fb.data_cover_ms(replace(data, btc_close=(None, None))) == data.end_ms


def test_report_notes_days_filled_from_the_api(fcfg):
    data = fb.FutData(BASE_MS, BASE_MS + FUT_BAR_MS, [], {}, ((), (), ()), (None, None), {}, None, "5m")
    assert fb.archive_rest_note(data) is None
    data.archive = type("A", (), {"rest_days": {"2026-12-04", "2026-12-03"}})()
    note = fb.archive_rest_note(data)
    assert "(03.12.2026, 04.12.2026) Binance API'sinden alındı" in note


def test_live_only_coin_outside_backtest_universe_is_explained(fcfg, tmp_path, monkeypatch):
    t0 = BASE_MS
    path = _sized_files(tmp_path, t0)                                   # Canlı evren BTC, ETH, SOL; SOL canlıda açıldı
    seg = [fb.Segment(t0 - FUT_BAR_MS, t0 + 6 * FUT_BAR_MS, ("BTC", "ETH"))]   # Backtest evreninde SOL yok
    data = fb.FutData(t0 - FUT_BAR_MS, t0 + 6 * FUT_BAR_MS, seg, {}, ((), (), ()), (None, None), {}, None, "5m")

    def fake_sim(p, d, sigs, win, kill_switch=False, start_ms=None, end_ms=None):
        return fb.FutResult(p, [_trade("ETHUSDT", t0)], [(t0, p.start_capital)], fb.Counter(), start_ms, end_ms)
    monkeypatch.setattr(fb, "simulate", fake_sim)
    sized = fb.live_sized_run(fcfg, data, [], {}, path=path)
    text = "\n".join(fb.live_comparison(fcfg, data, [], path=path, sized=sized))
    assert "backtest evreni: 2 coin | canlıda olup backtestte olmayan: SOL" in text
    assert "Canlıda açılıp bu backtestte açılmayan: 1 (" in text
    assert "Bunlardan SOL o sırada backtest evreninde yoktu" in text
    inside = replace(data, segments=[fb.Segment(t0 - FUT_BAR_MS, t0 + 6 * FUT_BAR_MS, ("BTC", "ETH", "SOL"))])
    text = "\n".join(fb.live_comparison(fcfg, inside, [], path=path, sized=sized))
    assert "evreninde yoktu" not in text and "canlıda olup backtestte olmayan" not in text

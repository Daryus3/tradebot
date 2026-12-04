"""
Binance kaldıraç kademesi kontrolü (salt okuma: emir vermez, ayar ve kaldıraç değiştirmez).

    .venv/bin/python main.py --kaldirac-kontrol                   # 4.000 USDT'lik hesap, ayarlardaki kaldıraç
    .venv/bin/python main.py --kaldirac-kontrol --sermaye 10000   # başka bir hesap büyüklüğü

Binance her paritede pozisyon büyüklüğüne göre kaldıraç kademesi uygular: pozisyon büyüdükçe izin verilen en yüksek
kaldıraç düşer. Ayarlanan kaldıraca (ör. 14x) uymayan büyüklükte bir emir "-2027 Exceeded the maximum allowable position
at current leverage" hatasıyla reddedilir; canlı bot "Vadeli pozisyon açılamadı" yazar, Telegram'dan hata bildirir ve o
taramada sıradaki sinyallere geçmez. Kaldıraç coinin en yüksek kaldıracından büyükse kaldıraç hiç ayarlanamaz
("kaldıraç 14x yapılamadı"). Backtest bu kademeleri bilmez (geçmiş kademeler arşivde yok).

Kontrol, canlı evrendeki her coin için şunları gösterir:
  - coinin en yüksek kaldıracı,
  - ayarlanan kaldıraçta açılabilecek en büyük pozisyon (kademe tablosu Binance'te hesaba özel bir okuma isteği: API
    anahtarı gerekir, okuma izni yeter),
  - botun bu hesapta açacağı ilk pozisyon (dalga modunda en büyük pozisyon); derinliğe göre boy açıksa şu anki emir
    defteriyle sınırlanmış hâli (derin çöküş sınırı açıksa büyük olanı),
  - ilk pozisyonun kademeye sığdığı en yüksek bakiye (kâr yastığı açıksa yastıklı boyla).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from config import futures_slot_share

DEFAULT_CAPITAL = 4000.0
SUMMARY_SPAN = (-2, -1, 0, 1, 2)          # Özet satırında ayarlanan kaldıracın çevresi (ör. 14x → 12x … 16x)


def max_leverage(tiers: Sequence[dict]) -> int:
    """Kademe tablosundaki en yüksek kaldıraç (ilk kademe); tablo boşsa 0."""
    return int(max((float(t.get("maxLeverage") or 0) for t in tiers), default=0))


def notional_cap(tiers: Sequence[dict], leverage: int) -> float:
    """Bu kaldıraçta açılabilecek en büyük pozisyon (USDT). Pozisyon N, alt sınırı ≤ N < üst sınırı olan kademeye düşer
    ve o kademenin kaldıracını aşamaz; kademelerin kaldıracı büyüdükçe azalır. Yani izin verilen bölge, kaldıracı
    ≥ leverage olan kademelerin en büyük üst sınırına kadardır. Hiçbir kademe izin vermiyorsa 0."""
    return max((float(t.get("maxNotional") or 0) for t in tiers if float(t.get("maxLeverage") or 0) >= leverage),
               default=0.0)


def first_margin_share(cfg) -> float:
    """İlk pozisyonun (açık pozisyon yokken; dalga modunda en büyük pozisyon) teminatı / bakiye: kullanım × ilk pozisyon
    payı × açıksa V dönüşü büyütmesi (FUTURES_BOUNCE_BOOST_*; ilk pozisyona da uygulanır)."""
    share = cfg.futures_margin_usage_pct / 100 * futures_slot_share(cfg, 0)
    if float(getattr(cfg, "futures_bounce_boost_pct", 0) or 0) > 0:
        share *= max(1.0, float(cfg.futures_bounce_boost_size_pct) / 100)
    return share


def cushion_mult(cfg) -> float:
    """Kâr yastığı açıksa (FUTURES_CUSHION_X > 0) yastıklı boy çarpanı, değilse 1."""
    if float(getattr(cfg, "futures_cushion_x", 0) or 0) <= 0:
        return 1.0
    return max(1.0, float(getattr(cfg, "futures_cushion_size_pct", 100.0)) / 100)


def depth_cap_pct(cfg) -> float:
    """Derinliğe göre boy yüzdesi; derin çöküş sınırı (FUTURES_DEPTH_CAP_DEEP_PCT) daha büyükse o (en kötü durum)."""
    base = float(getattr(cfg, "futures_depth_cap_pct", 0) or 0)
    if base <= 0:
        return 0.0
    return max(base, float(getattr(cfg, "futures_depth_cap_deep_pct", 0) or 0))


@dataclass
class CoinCheck:
    symbol: str
    max_lev: int            # Coinin en yüksek kaldıracı
    cap: float              # Ayarlanan kaldıraçta en büyük pozisyon (USDT)
    first: float            # Bu bakiyede ilk pozisyon (USDT, derinlik sınırından önce)
    depth_cap: float        # Derinliğe göre boy sınırı (USDT; kapalı ya da okunamadıysa sonsuz)
    max_capital: float      # İlk pozisyonun kademeye sığdığı en yüksek bakiye (USDT; derinlik korursa sonsuz)

    @property
    def size(self) -> float:
        """Botun göndereceği ilk pozisyon: derinlik sınırıyla."""
        return min(self.first, self.depth_cap)

    @property
    def lev_ok(self) -> bool:
        return self.cap > 0

    @property
    def ok(self) -> bool:
        return self.lev_ok and self.size <= self.cap


def max_fitting_capital(cap: float, unit: float, cushion: float, threshold: float) -> float:
    """İlk pozisyonun (bakiye × unit; bakiye ≥ threshold iken × cushion) cap'e sığdığı en yüksek bakiye. Yastıksız boy
    eşikten önce sınıra varıyorsa o bakiye; varmıyorsa yastıklı boyla, ama eşikten aşağı değil (eşiğin hemen altında
    yastık yok, boy sığıyor)."""
    plain = cap / unit
    if cushion <= 1 or plain < threshold:
        return plain
    return max(threshold, cap / (unit * cushion))


def check_coin(cfg, symbol: str, tiers: Sequence[dict], capital: float, leverage: int,
               depth_cap: float = math.inf) -> CoinCheck:
    """capital: yeni başlayan hesabın bakiyesi (kâr yastığı bunun FUTURES_CUSHION_X katında başlar)."""
    share = first_margin_share(cfg)
    cap = notional_cap(tiers, leverage)
    first = capital * share * leverage
    if cap <= 0:
        max_cap = 0.0
    elif depth_cap <= cap:
        max_cap = math.inf                   # Derinlik sınırı pozisyonu her bakiyede kademenin altında tutar
    else:
        max_cap = max_fitting_capital(cap, share * leverage, cushion_mult(cfg),
                                      capital * float(getattr(cfg, "futures_cushion_x", 0) or 0))
    return CoinCheck(symbol, max_leverage(tiers), cap, first, depth_cap, max_cap)


def check_all(cfg, symbols: Iterable[str], tiers: Dict[str, Sequence[dict]], capital: float, leverage: int,
              depth_caps: Optional[Dict[str, float]] = None) -> List[CoinCheck]:
    depth_caps = depth_caps or {}
    return [check_coin(cfg, s, tiers.get(s) or [], capital, leverage, depth_caps.get(s, math.inf)) for s in symbols]


def _usdt(x: float) -> str:
    if not math.isfinite(x):
        return "sınırsız"
    if x >= 1e6:
        return f"{x / 1e6:.1f} M".replace(".", ",")
    return f"{x:,.0f}".replace(",", ".")


def _coin(symbol: str) -> str:
    return symbol.removesuffix("USDT")


def format_report(cfg, rows: List[CoinCheck], capital: float, leverage: int, source: str,
                  summary: Dict[int, List[str]]) -> List[str]:
    share = first_margin_share(cfg)
    depth = (f" (derinliğe göre boy: pozisyon ≤ ±%1 içindeki emirler × %{depth_cap_pct(cfg):g}, şu anki defterle)"
             if depth_cap_pct(cfg) > 0 else "")
    out = [(f"🧮 Binance kaldıraç kademeleri (salt okuma) — {len(rows)} coin ({source}), {_usdt(capital)} USDT'lik "
            f"hesap, {leverage}x"),
           (f"   İlk pozisyon: teminat = bakiye × %{share * 100:.1f}, × {leverage}x = "
            f"{_usdt(capital * share * leverage)} USDT{depth}"),
           (f"   {'Coin':<10} {'üst kaldıraç':>12} {f'{leverage}x en büyük':>14} {'ilk pozisyon':>13}  "
            "sığdığı en yüksek bakiye")]
    for r in rows:
        mark = "✅" if r.ok else "❌"
        if not r.lev_ok:
            note = f"{leverage}x ayarlanamaz"
        elif not r.ok:
            note = "reddedilir (-2027)"
        elif not math.isfinite(r.max_capital):
            note = "derinlik sınırı korur"
        else:
            note = f"{_usdt(r.max_capital)} USDT"
        out.append(f"{mark} {_coin(r.symbol):<10} {r.max_lev:>11}x {_usdt(r.cap):>14} {_usdt(r.size):>13}  {note}")
    bad = [r for r in rows if not r.ok]
    out.append(f"Sonuç ({leverage}x, {_usdt(capital)} USDT): " + (
        f"ilk pozisyon {len(rows)} coinin hepsinde kademeye sığıyor." if not bad else
        f"{len(bad)} / {len(rows)} coinde sığmıyor: {', '.join(_coin(r.symbol) for r in bad)}. Bu coinlerde giriş "
        "reddedilir (kaldıraç düşürülmeli)."))
    finite = [r.max_capital for r in rows if r.ok and math.isfinite(r.max_capital)]
    if finite:
        out.append(f"   Bakiye {_usdt(min(finite))} USDT'yi geçince ilk pozisyon en az bir coinde kademeyi aşar"
                   + (" (kâr yastığının büyüttüğü boyla)" if cushion_mult(cfg) > 1 else "") + ".")
    if summary:
        out.append("   Sığmayan coin sayısı: " + " | ".join(
            f"{lev}x {len(v)}" + (f" ({', '.join(_coin(s) for s in v[:4])}{' …' if len(v) > 4 else ''})" if v else "")
            for lev, v in sorted(summary.items())))
    out.append("   (Kademe tablosu Binance'ten şimdi okundu; Binance kademeleri zaman zaman değiştirir. Emir defteri "
               "anlık: çöküş anında daha ince olabilir.)")
    return out


def summary_by_leverage(cfg, symbols: Sequence[str], tiers: Dict[str, Sequence[dict]], capital: float,
                        leverage: int, depth_caps: Optional[Dict[str, float]] = None,
                        span: Sequence[int] = SUMMARY_SPAN, max_allowed: int = 125) -> Dict[int, List[str]]:
    """Ayarlanan kaldıracın çevresindeki her kaldıraçta ilk pozisyonu kademeye sığmayan coinler."""
    out: Dict[int, List[str]] = {}
    for d in span:
        lev = leverage + d
        if 1 <= lev <= max_allowed:
            out[lev] = [r.symbol for r in check_all(cfg, symbols, tiers, capital, lev, depth_caps) if not r.ok]
    return out


def fetch_depth_caps(book_depth: Callable[[str], Tuple[float, float, float, float]], symbols: Sequence[str],
                     pct: float) -> Tuple[Dict[str, float], List[str]]:
    """Derinliğe göre boy sınırı (USDT) her coin için: ±%1 içindeki alış ve satıştan küçüğünün pct'si. Okunamayan
    coinler sınırsız sayılır (canlı bot da öyle yapar) ve ayrıca döner."""
    caps: Dict[str, float] = {}
    failed: List[str] = []
    if pct <= 0:
        return caps, failed
    for s in symbols:
        try:
            depth = book_depth(s)
        except Exception:  # noqa: BLE001 - tek coinin defteri okunamadı: sınırsız say
            failed.append(s)
            continue
        caps[s] = pct / 100 * min(depth[2], depth[3])
    return caps, failed


def live_symbols(cfg, state, eligible: Callable[[], List[str]], volume_rank: Callable[[List[str]], List[str]],
                 coin_list: Callable[[], List[str]]) -> Tuple[List[str], str]:
    """Kontrol edilecek pariteler ve kaynağı: FUTURES_UNIVERSE=0 ise FUTURES_COINS listesi; değilse canlı botun kayıtlı
    sıralaması (durum dosyası), yoksa uygun paritelerin 24 saatlik hacim sıralaması."""
    if cfg.futures_universe <= 0:
        return [c + "USDT" for c in coin_list()], "FUTURES_COINS listesi"
    saved = list((getattr(state, "futures_ranking", None) or {}).get("symbols") or []) if state is not None else []
    if saved:
        symbols, source = saved[:cfg.futures_universe], "canlı botun evreni"
    else:
        symbols, source = volume_rank(eligible())[:cfg.futures_universe], "24 saatlik hacme göre en hacimliler"
    if getattr(cfg, "futures_universe_with_list", False):
        symbols += [c + "USDT" for c in coin_list() if c + "USDT" not in symbols]
    return symbols, source


def rank_by_volume(volumes: Dict[str, dict], symbols: Iterable[str]) -> List[str]:
    """Pariteleri 24 saatlik USDT hacmine göre sıralar (büyükten küçüğe; hacmi bilinmeyenler sona)."""
    return sorted(symbols, key=lambda s: -float((volumes.get(s) or {}).get("qv") or 0.0))


def run_check(cfg, capital: float = DEFAULT_CAPITAL, state=None, exchange=None, out: Callable[[str], None] = print,
              max_allowed: int = 125) -> int:
    """Kontrolü çalıştırır ve sonucu yazar; 0 = çalıştı (sığmayan coin olsa da), 1 = anahtar yok / okunamadı.
    exchange: hazır FuturesExchange (testler); verilmezse API anahtarıyla kurulur."""
    from config import futures_coin_list
    from futures_exchange import FuturesExchange, describe_error, make_ccxt

    if exchange is None and not cfg.has_binance_keys:
        out("❌ Kademe tablosu Binance'te hesaba özel bir okuma isteği: .env'de BINANCE_API_KEY / BINANCE_API_SECRET "
            "olmalı (okuma izni yeter; kontrol emir vermez).")
        return 1
    try:
        ex = exchange if exchange is not None else FuturesExchange(cfg, exchange=make_ccxt(cfg, with_keys=True))
        ex.load_markets()
        symbols, source = live_symbols(cfg, state, lambda: ex.eligible_symbols(cfg.futures_universe_min_age_days),
                                       lambda syms: rank_by_volume(ex.tickers_24h(), syms),
                                       lambda: futures_coin_list(cfg))
        missing = [s for s in symbols if not ex.has_market(s)]       # Kalkmış parite: CCXT tüm isteği reddeder
        symbols = [s for s in symbols if s not in missing]
        if not symbols:
            out("❌ Kontrol edilecek parite bulunamadı (FUTURES_COINS / FUTURES_UNIVERSE).")
            return 1
        tiers = ex.leverage_tiers(symbols)
    except Exception as exc:  # noqa: BLE001 - ağ, izin ya da IP hatası: açıklamasıyla yaz
        out(f"❌ Kademe tablosu okunamadı: {describe_error(exc)}")
        return 1
    caps, failed = fetch_depth_caps(ex.book_depth, symbols, depth_cap_pct(cfg))
    lev = int(cfg.futures_leverage)
    rows = check_all(cfg, symbols, tiers, capital, lev, caps)
    summary = summary_by_leverage(cfg, symbols, tiers, capital, lev, caps, max_allowed=max_allowed)
    for line in format_report(cfg, rows, capital, lev, source, summary):
        out(line)
    if missing:
        out(f"   Binance vadelide bulunamayan pariteler (atlandı): {', '.join(_coin(s) for s in missing)}")
    if failed:
        out(f"   Emir defteri okunamayan coinler (derinlik sınırı yok sayıldı): {', '.join(_coin(s) for s in failed)}")
    return 0

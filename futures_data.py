"""
Binance USDⓈ-M vadeli işlem geçmiş verisi (Binance'in herkese açık arşivi data.binance.vision).

Vadeli backtest (futures_backtest.py) 5 dakikalık mumları buradan alır: aylık zip dosyaları (bitmiş aylar) +
günlük zip dosyaları (içinde bulunulan ay). İndirilen her dosya önbelleğe (.npz) yazılır; ikinci çalıştırma
internetsiz ve hızlıdır. Arşiv Ocak 2020'de başlar (BTCUSDT vadeli Eylül 2019'da açıldı ama arşivde 2020'den
önceki ay yok).

Her mum: açılış zamanı (ms), açılış / en yüksek / en düşük / kapanış fiyatı, hacim (coin), USDT hacmi,
işlem sayısı ve "taker buy" hacmi (piyasa emriyle ALAN tarafın hacmi). Satan taraf = hacim - taker buy:
likidasyonlar piyasa emriyle kapatıldığı için zorla satış dalgaları burada görünür.

Arşiv bitmiş bir günün dosyasını ertesi gün, bazen öğleden sonra yayımlar. Henüz yayımlanmamış bitmiş gün aynı mumlarla
Binance'in herkese açık API'sinden (/fapi/v1/klines) tamamlanır (yavaşlatılmış; arşiv yayımlayınca onun dosyası kullanılır).
"""
from __future__ import annotations

import io
import json
import logging
import os
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np
import requests

DEFAULT_DATA_URL = "https://data.binance.vision"
FIELDS = ("t", "o", "h", "l", "c", "v", "qv", "n", "tb")
_USECOLS = (0, 1, 2, 3, 4, 5, 7, 8, 9)      # Binance kline CSV sütunları → FIELDS
FIRST_MONTH = (2020, 1)                     # Arşivdeki ilk aylık dosya
MISSING_GRACE_DAYS = 7                      # Biteli bu kadar gün olmuş bir ayın dosyası yoksa coin o ay işlemde değildir
DAY_MS = 86_400_000
INTERVAL_MS = {"1m": 60_000, "5m": 300_000, "15m": 900_000, "1h": 3_600_000, "4h": 14_400_000, "1d": DAY_MS}
REST_URL = "https://fapi.binance.com"       # Arşivde henüz olmayan bitmiş gün: aynı mumlar Binance'in API'sinden
REST_LIMIT = 1500                           # /fapi/v1/klines tek istekte en fazla mum
REST_SEC_PER_WEIGHT = 0.1                   # İstek ağırlığı başına bekleme: en fazla ~600 ağırlık / dk (Binance sınırı
                                            # 2.400 / dk; canlı bot aynı IP'yi kullanır, onun payı korunur)
REST_MAX_DAYS = 3                           # Yalnız son bu kadar günün eksik dosyası API'den (arşiv gecikmesi ~1 gün;
                                            # daha eski gün arşivde yoksa parite o gün işlem görmüyordu)

log = logging.getLogger(__name__)


def rest_weight(limit: int) -> int:
    """Binance /fapi/v1/klines isteğinin ağırlığı (limit parametresine göre)."""
    return 1 if limit < 100 else 2 if limit < 500 else 5 if limit <= 1000 else 10


def rest_rows(rows) -> Dict[str, np.ndarray]:
    """/fapi/v1/klines yanıtı (liste listesi; arşiv CSV'siyle aynı sütunlar) → sütun dizileri."""
    if not rows:
        return empty()
    data = np.array([[float(r[i]) for i in _USECOLS] for r in rows], dtype=np.float64)
    out = {k: data[:, i].copy() for i, k in enumerate(FIELDS)}
    out["t"] = np.array([int(r[0]) for r in rows], dtype=np.int64)
    return out


def _utc(ms: int) -> datetime:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc)


def empty() -> Dict[str, np.ndarray]:
    out = {k: np.zeros(0, dtype=np.float64) for k in FIELDS}
    out["t"] = np.zeros(0, dtype=np.int64)
    return out


def parse_csv(raw: bytes) -> Dict[str, np.ndarray]:
    """Binance kline CSV (başlıklı ya da başlıksız) → sütun dizileri."""
    text = raw.decode("utf-8", errors="replace").strip()
    if not text:
        return empty()
    if not text[0].isdigit():                       # 2022 sonrası dosyalarda başlık satırı var
        text = text.split("\n", 1)[1] if "\n" in text else ""
        if not text:
            return empty()
    data = np.loadtxt(io.StringIO(text), delimiter=",", usecols=_USECOLS, dtype=np.float64, ndmin=2)
    out = {k: data[:, i].copy() for i, k in enumerate(FIELDS)}
    t = data[:, 0].astype(np.int64)
    if len(t) and t[0] > 10 ** 14:                  # Mikro saniye ile yazılmış dosya
        t //= 1000
    out["t"] = t
    return out


DEPTH_LEVELS = 5                            # bookDepth: fiyatın ±%1 … ±%5 içindeki kümülatif emir tutarı


def empty_depth() -> Dict[str, np.ndarray]:
    return {"t": np.zeros(0, dtype=np.int64), "ask": np.zeros((0, DEPTH_LEVELS), dtype=np.float32),
            "bid": np.zeros((0, DEPTH_LEVELS), dtype=np.float32)}


def parse_book_depth(raw: bytes) -> Dict[str, np.ndarray]:
    """Binance bookDepth CSV'si (timestamp, percentage, depth, notional; ~30 sn'de bir anlık görüntü) → t (ms), ask
    (n×5: fiyatın +%1..5 içindeki kümülatif satış emirleri, USDT), bid (n×5: -%1..5 alış emirleri). Seviyesi eksik
    görüntüler atılır."""
    lines = raw.decode("utf-8", errors="replace").strip().splitlines()
    if lines and not lines[0][:1].isdigit():         # Başlık satırı
        lines = lines[1:]
    ts, pct, notional = [], [], []
    for line in lines:
        parts = line.split(",")
        if len(parts) >= 4:
            ts.append(parts[0].strip())
            pct.append(parts[1])
            notional.append(parts[3])
    if not ts:
        return empty_depth()
    try:
        t = (np.array(ts, dtype=np.int64) if ts[0].isdigit()
             else np.array(ts, dtype="datetime64[ms]").astype(np.int64))
        p = np.rint(np.array(pct, dtype=np.float64)).astype(np.int64)
        v = np.array(notional, dtype=np.float64)
    except ValueError:
        return empty_depth()
    uniq, inv = np.unique(t, return_inverse=True)
    ask = np.full((len(uniq), DEPTH_LEVELS), np.nan)
    bid = np.full((len(uniq), DEPTH_LEVELS), np.nan)
    for k in range(1, DEPTH_LEVELS + 1):
        up, down = p == k, p == -k
        ask[inv[up], k - 1] = v[up]
        bid[inv[down], k - 1] = v[down]
    ok = ~(np.isnan(ask).any(axis=1) | np.isnan(bid).any(axis=1))
    return {"t": uniq[ok], "ask": ask[ok].astype(np.float32), "bid": bid[ok].astype(np.float32)}


def concat(parts: List[Dict[str, np.ndarray]]) -> Dict[str, np.ndarray]:
    parts = [p for p in parts if len(p["t"])]
    if not parts:
        return empty()
    out = {k: np.concatenate([p[k] for p in parts]) for k in FIELDS}
    order = np.argsort(out["t"], kind="stable")
    t = out["t"][order]
    keep = np.ones(len(t), dtype=bool)
    keep[1:] = t[1:] != t[:-1]                      # Aynı mum iki dosyada varsa bir kez al
    return {k: v[order][keep] for k, v in out.items()}


def slice_range(arrs: Dict[str, np.ndarray], start_ms: int, end_ms: int) -> Dict[str, np.ndarray]:
    t = arrs["t"]
    i, j = np.searchsorted(t, start_ms, "left"), np.searchsorted(t, end_ms, "left")
    return {k: v[i:j] for k, v in arrs.items()}


def resample(arrs: Dict[str, np.ndarray], interval_ms: int, shift_ms: int = 0) -> Dict[str, np.ndarray]:
    """Küçük mumları büyük muma çevirir (örn. 5 dk → 1 saat). Yalnızca TAMAMLANMIŞ büyük mumlar döner:
    son grup eksikse atılır (canlıda henüz kapanmamış mum kullanılmasın). `shift_ms` > 0: büyük mumlar saat
    başına göre o kadar kaydırılır (ör. 1 dk → 5 dk, shift 2 dk: ...:02-:07, :07-:12 mumları); dakikalık taramada
    ara dakikalarda "o dakikada kapanan 5 dk mumlar" böyle üretilir (canlı bot ve backtest ortak)."""
    t = arrs["t"]
    if not len(t):
        return empty()
    step = int(t[1] - t[0]) if len(t) > 1 else interval_ms
    shift_ms = int(shift_ms) % interval_ms
    bucket = (t - shift_ms) // interval_ms
    starts = np.flatnonzero(np.r_[True, bucket[1:] != bucket[:-1]])
    ends = np.r_[starts[1:], len(t)]
    out = {"t": bucket[starts] * interval_ms + shift_ms,
           "o": arrs["o"][starts],
           "h": np.maximum.reduceat(arrs["h"], starts),
           "l": np.minimum.reduceat(arrs["l"], starts),
           "c": arrs["c"][ends - 1]}
    for k in ("v", "qv", "n", "tb"):
        out[k] = np.add.reduceat(arrs[k], starts)
    complete = (t[ends - 1] + step) >= (out["t"] + interval_ms)
    return {k: v[complete] for k, v in out.items()}


def with_bar(arrs: Dict[str, np.ndarray], t_open: int, close: float,
             forming: Optional[Dict[str, float]] = None) -> Dict[str, np.ndarray]:
    """Kapanmış mumların sonuna, borsada henüz kesinleşmemiş son mumu ekler: açılışı `t_open`, kapanışı `close` (o
    andaki son işlem fiyatı). Diğer alanlar `forming`den (yanıttaki süren mumun o ana kadarki değerleri) alınır; yoksa
    ya da başka bir muma aitse önceki kapanıştan düz, hacimsiz mum. Tepe / dip kapanışı kapsayacak şekilde genişletilir.
    Anlık taramada (FUTURES_SNAPSHOT_SCAN) canlı bot az önce kapanan mumu böyle tamamlar; kural yalnızca kapanışlara
    bağlıyken (config.futures_close_only) diğer alanlar kararı etkilemez."""
    close = float(close)
    row = dict(forming) if forming and int(forming.get("t", -1)) == int(t_open) else None
    if row is None:
        prev = float(arrs["c"][-1]) if len(arrs["c"]) else close
        row = {"o": prev, "h": prev, "l": prev, "v": 0.0, "qv": 0.0, "n": 0.0, "tb": 0.0}
    row["c"] = close
    row["h"] = max(float(row["h"]), close)
    row["l"] = min(float(row["l"]), close)
    out = {k: np.append(arrs[k], float(row[k])) for k in FIELDS if k != "t"}
    out["t"] = np.append(arrs["t"], np.int64(t_open)).astype(np.int64)
    return out


def split_history(arrs: Dict[str, np.ndarray], forming: Optional[Dict[str, float]], closed_ms: int,
                  bar_ms: int) -> Tuple[Dict[str, np.ndarray], Optional[Dict[str, float]]]:
    """Bir mum yanıtını, `closed_ms` anında kapanacak mumdan ÖNCEKİ (çoktan kesinleşmiş) mumlar ve o mumun o ana kadarki
    değerleri diye ayırır: (kesin mumlar, süren mum ya da None). Yanıt kapanıştan sonra okunduysa o mum (ve varsa
    yenisi) "kapanmış" satırlar arasında gelir; henüz kesinleşmemiş olabileceği için geçmişe alınmaz, süren mum olarak
    döner (anlık taramada kapanışı zaten o andaki son işlem fiyatıyla değiştirilir: with_bar)."""
    t = arrs["t"]
    n = int(np.searchsorted(t, closed_ms - 2 * bar_ms, side="right"))
    row = None
    if n < len(t) and int(t[n]) == closed_ms - bar_ms:
        row = {k: float(arrs[k][n]) for k in FIELDS if k != "t"}
        row["t"] = int(t[n])
    elif forming and int(forming.get("t", -1)) == closed_ms - bar_ms:
        row = forming
    return ({k: v[:n] for k, v in arrs.items()} if n < len(t) else arrs), row


def merge_tail(hist: Dict[str, np.ndarray], tail: Dict[str, np.ndarray], bar_ms: int,
               keep: int) -> Optional[Dict[str, np.ndarray]]:
    """Bellekteki kesinleşmiş mumlara yeni yanıtın (son birkaç mum) kesinleşmiş satırlarını ekler; en yeni `keep` mum
    döner. Ortak satırların kapanışı bellektekiyle aynı, yeni satırlar belleğin devamı ve kendi içinde kesintisiz
    olmalıdır; değilse None (tam geçmiş yeniden istenir)."""
    th, tn = hist["t"], tail["t"]
    if not len(th) or not len(tn):
        return None
    if (len(tn) > 1 and not np.all(np.diff(tn) == bar_ms)) or int(tn[0]) > int(th[-1]) + bar_ms:
        return None                                       # Yanıtta ya da bellek ile yanıt arasında eksik mum
    old = tn <= th[-1]
    if old.any():
        idx = np.searchsorted(th, tn[old])
        if np.any(idx >= len(th)) or np.any(th[np.minimum(idx, len(th) - 1)] != tn[old]) \
                or not np.allclose(hist["c"][idx], tail["c"][old], rtol=1e-9, atol=0.0):
            return None                                   # Aynı mum farklı görünüyor: belleğe güvenilmez
    if old.all():
        return {k: v[-keep:] for k, v in hist.items()}
    return {k: np.concatenate([hist[k], tail[k][~old]])[-keep:] for k in hist}


def history_mismatch(old: Dict[str, np.ndarray], new: Dict[str, np.ndarray]) -> int:
    """İki mum dizisinin ortak mumlarından kaçının kapanışı farklı (bellek, tam yenilemeyle karşılaştırılır)."""
    common, i_old, i_new = np.intersect1d(old["t"], new["t"], return_indices=True)
    if not len(common):
        return 0
    return int(np.sum(~np.isclose(old["c"][i_old], new["c"][i_new], rtol=1e-9, atol=0.0)))


class FuturesArchive:
    """data.binance.vision'dan vadeli mum indirir ve önbelleğe yazar."""

    def __init__(self, cache_dir, base_url: str = DEFAULT_DATA_URL, session: Optional[requests.Session] = None,
                 workers: int = 8, now_fn=time.time, timeout: float = 30.0, rest_url: Optional[str] = None):
        self.cache_dir = Path(cache_dir)
        self.base_url = base_url.rstrip("/")
        self.session = session or requests.Session()
        self.workers = max(1, workers)
        self.now_fn = now_fn
        self.timeout = timeout
        # Yayımlanmamış bitmiş günler için API (verilmezse yalnız Binance'in kendi arşiviyle; "" = kapalı)
        self.rest_url = (rest_url if rest_url is not None
                         else REST_URL if self.base_url == DEFAULT_DATA_URL else "").rstrip("/")
        self.rest_pace = REST_SEC_PER_WEIGHT
        self.rest_days: set = set()          # API'den tamamlanan günler (rapor notu için): {"2026-12-04", ...}
        self._rest_lock = threading.Lock()
        self._rest_next = 0.0
        self._rest_off = False
        self._rest_seen: Dict[Tuple[str, str, str], Dict[str, np.ndarray]] = {}   # Eksik / yarım sonuçlar (bu çalıştırma)

    # ---------------------------------------------------------------- dosya
    def _get(self, url: str) -> Optional[bytes]:
        """Dosyayı indirir; yoksa (404) None. Geçici hatalarda birkaç kez dener."""
        delay = 2.0
        for attempt in range(5):
            try:
                resp = self.session.get(url, timeout=self.timeout)
            except requests.RequestException:
                if attempt == 4:
                    raise
                time.sleep(delay)
                delay *= 2
                continue
            if resp.status_code == 404 or resp.status_code == 403 and b"NoSuchKey" in resp.content[:500]:
                return None
            if resp.status_code == 200:
                return resp.content
            if attempt == 4:
                resp.raise_for_status()
            time.sleep(delay)
            delay *= 2
        return None

    @staticmethod
    def _unzip(content: bytes) -> bytes:
        with zipfile.ZipFile(io.BytesIO(content)) as zf:
            return zf.read(zf.namelist()[0])

    def _cached(self, path: Path, url: str, missing_ok_forever: bool) -> Dict[str, np.ndarray]:
        if path.exists():
            with np.load(path) as data:
                return {k: data[k] for k in FIELDS}
        content = self._get(url)
        if content is None:
            if missing_ok_forever:            # Coin o tarihte listelenmemiş / kaldırılmış: tekrar sorma
                self._save(path, empty())
            return empty()
        arrs = parse_csv(self._unzip(content))
        self._save(path, arrs)
        return arrs

    @staticmethod
    def _save(path: Path, arrs: Dict[str, np.ndarray]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{path.name}.{os.getpid()}-{threading.get_ident()}.tmp.npz")   # Eşzamanlı yazımlar
        np.savez_compressed(tmp, **arrs)
        tmp.replace(path)

    def month(self, symbol: str, interval: str, year: int, month: int) -> Dict[str, np.ndarray]:
        name = f"{symbol}-{interval}-{year}-{month:02d}"
        url = f"{self.base_url}/data/futures/um/monthly/klines/{symbol}/{interval}/{name}.zip"
        nxt = datetime(year + (month == 12), month % 12 + 1, 1, tzinfo=timezone.utc)
        settled = self.now_fn() - nxt.timestamp() > MISSING_GRACE_DAYS * 86400
        return self._cached(self.cache_dir / symbol / interval / f"{name}.npz", url, settled)

    def day(self, symbol: str, interval: str, day: datetime) -> Dict[str, np.ndarray]:
        name = f"{symbol}-{interval}-{day:%Y-%m-%d}"
        url = f"{self.base_url}/data/futures/um/daily/klines/{symbol}/{interval}/{name}.zip"
        settled = self.now_fn() - (day.timestamp() + 86400) > MISSING_GRACE_DAYS * 86400
        path = self.cache_dir / symbol / interval / "daily" / f"{name}.npz"
        arrs = self._cached(path, url, settled)
        rest = path.with_name(f"{name}.rest.npz")
        if len(arrs["t"]):
            if rest.exists():                    # Arşiv yayımladı: API'den alınan geçici kopya silinir
                rest.unlink(missing_ok=True)
            return arrs
        if rest.exists():                        # API'den alınmış gün (arşiv hiç yayımlamasa da kullanılır)
            with np.load(rest) as data:
                self.rest_days.add(f"{day:%Y-%m-%d}")
                return {k: data[k] for k in FIELDS}
        if settled or self.now_fn() - (day.timestamp() + 86400) > REST_MAX_DAYS * 86400:
            return arrs
        return self._rest_day(symbol, interval, day, rest)

    def _rest_wait(self, weight: int) -> None:
        """API isteklerini ağırlıklarına göre aralıklandırır (iş parçacıkları arasında ortak)."""
        with self._rest_lock:
            now = time.monotonic()
            wait = self._rest_next - now
            self._rest_next = max(now, self._rest_next) + weight * self.rest_pace
        if wait > 0:
            time.sleep(wait)

    def _rest_day(self, symbol: str, interval: str, day: datetime, path: Path) -> Dict[str, np.ndarray]:
        """Arşivde henüz olmayan bitmiş gün: aynı mumlar Binance'in herkese açık API'sinden (/fapi/v1/klines). Tam gün
        önbelleğe ayrı dosya olarak yazılır; arşiv yayımlayınca onun dosyası kullanılır, bu kopya silinir. API kapalıysa,
        erişilemiyorsa (ör. bölge engeli 451) ya da parite o gün işlem görmediyse boş (eskisi gibi). Hız sınırı uyarısında
        (429 / 418) bu çalıştırmada API'ye bir daha gidilmez."""
        key = f"{day:%Y-%m-%d}"
        step = INTERVAL_MS.get(interval)
        if not self.rest_url or self._rest_off or step is None:
            return empty()
        seen = self._rest_seen.get((symbol, interval, key))
        if seen is not None:                     # Bu çalıştırmada denendi (yarım gün / parite yok): yeniden sorulmaz
            return seen
        arrs = self._rest_fetch(symbol, interval, day, step, key)
        if len(arrs["t"]) == DAY_MS // step:     # Tam gün: önbelleğe
            self._save(path, arrs)
        elif not self._rest_off:
            self._rest_seen[(symbol, interval, key)] = arrs
        return arrs

    def _rest_fetch(self, symbol: str, interval: str, day: datetime, step: int, key: str) -> Dict[str, np.ndarray]:
        start = int(day.timestamp() * 1000)
        end = start + DAY_MS
        rows: list = []
        t = start
        while t < end:
            limit = int(max(1, min(REST_LIMIT, (end - t) // step)))
            self._rest_wait(rest_weight(limit))
            url = (f"{self.rest_url}/fapi/v1/klines?symbol={symbol}&interval={interval}&startTime={t}"
                   f"&endTime={end - 1}&limit={limit}")
            try:
                resp = self.session.get(url, timeout=self.timeout)
            except requests.RequestException as exc:
                log.warning("%s %s %s mumları API'den alınamadı: %s", symbol, interval, key, exc)
                return empty()
            if resp.status_code in (418, 429):
                self._rest_off = True
                log.warning("Binance API hız sınırı (%s): arşivde olmayan günler bu çalıştırmada tamamlanmayacak",
                            resp.status_code)
                return empty()
            if resp.status_code != 200:
                return empty()
            try:
                got = json.loads(resp.content)
            except ValueError:
                return empty()
            if not isinstance(got, list) or not got:
                break
            rows.extend(got)
            last = int(got[-1][0])
            if len(got) < limit or last + step >= end:
                break
            t = last + step
        arrs = rest_rows([r for r in rows if start <= int(r[0]) < end])
        if len(arrs["t"]):
            self.rest_days.add(key)
        return arrs

    # ---------------------------------------------------------------- aralık
    def plan(self, start_ms: int, end_ms: int) -> List[Tuple[str, Tuple]]:
        """İndirilecek dosyalar: bitmiş aylar aylık, son (bitmemiş ya da henüz yayımlanmamış) ay günlük."""
        start = max(_utc(start_ms), datetime(*FIRST_MONTH, 1, tzinfo=timezone.utc))
        end = _utc(end_ms)
        now = _utc(int(self.now_fn() * 1000))
        jobs: List[Tuple[str, Tuple]] = []
        y, m = start.year, start.month
        while datetime(y, m, 1, tzinfo=timezone.utc) < end:
            nxt = datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=timezone.utc)
            if (now - nxt).days >= 2:          # Aylık dosya ay bittikten 1-2 gün sonra yayımlanır
                jobs.append(("month", (y, m)))
            else:
                d = max(datetime(y, m, 1, tzinfo=timezone.utc), start.replace(hour=0, minute=0, second=0,
                                                                              microsecond=0))
                while d < min(nxt, end) and d + timedelta(days=1) <= now:
                    jobs.append(("day", (d,)))
                    d += timedelta(days=1)
            y, m = nxt.year, nxt.month
        return jobs

    def spot_day(self, symbol: str, day: datetime) -> Dict[str, np.ndarray]:
        """Spot paritenin o günkü 1 dk mumları (FIELDS biçiminde; vadeli-spot farkı için, FUTURES_BASIS_SIZE_PCT). 2025'ten
        itibaren spot arşivi zamanı mikrosaniye yazar (parse_csv çevirir). Dosya yoksa boş (yayımlanması gereken bir günse
        bir daha sorulmaz)."""
        name = f"{symbol}-1m-{day:%Y-%m-%d}"
        url = f"{self.base_url}/data/spot/daily/klines/{symbol}/1m/{name}.zip"
        settled = self.now_fn() - (day.timestamp() + 86400) > MISSING_GRACE_DAYS * 86400
        return self._cached(self.cache_dir / "spot" / symbol / "1m" / f"{name}.npz", url, settled)

    def book_depth(self, symbol: str, day: datetime) -> Dict[str, np.ndarray]:
        """Günlük emir defteri derinliği (bookDepth, 2023'ten beri): parse_book_depth biçiminde; önbelleğe .npz yazılır.
        Dosya yoksa boş (yayımlanması gereken bir günse bir daha sorulmaz)."""
        name = f"{symbol}-bookDepth-{day:%Y-%m-%d}"
        path = self.cache_dir / symbol / "bookDepth" / f"{name}.npz"
        if path.exists():
            with np.load(path) as data:
                return {k: data[k] for k in ("t", "ask", "bid")}
        content = self._get(f"{self.base_url}/data/futures/um/daily/bookDepth/{symbol}/{name}.zip")
        if content is None:
            arrs = empty_depth()
            if self.now_fn() - (day.timestamp() + 86400) > MISSING_GRACE_DAYS * 86400:
                self._save(path, arrs)
            return arrs
        try:
            arrs = parse_book_depth(self._unzip(content))
        except (zipfile.BadZipFile, IndexError):
            arrs = empty_depth()
        self._save(path, arrs)
        return arrs

    def funding(self, symbol: str, start_ms: int, end_ms: int) -> Tuple[np.ndarray, np.ndarray]:
        """Fonlama oranları (8 saatte bir; long'lar pozitif oranda öder): (zaman ms, oran). Aylık dosyalardan; bitmemiş
        ay için dosya yoksa boş döner (çağıran varsayılan oranı kullanır)."""
        times, rates = [], []
        start = max(_utc(start_ms), datetime(*FIRST_MONTH, 1, tzinfo=timezone.utc))
        y, m = start.year, start.month
        while datetime(y, m, 1, tzinfo=timezone.utc) < _utc(end_ms):
            name = f"{symbol}-fundingRate-{y}-{m:02d}"
            path = self.cache_dir / symbol / "funding" / f"{name}.npz"
            nxt = datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=timezone.utc)
            if path.exists():
                with np.load(path) as data:
                    t, r = data["t"], data["r"]
            else:
                url = f"{self.base_url}/data/futures/um/monthly/fundingRate/{symbol}/{name}.zip"
                content = self._get(url)
                t = np.zeros(0, dtype=np.int64)
                r = np.zeros(0, dtype=np.float64)
                if content is not None:
                    lines = [ln for ln in self._unzip(content).decode().splitlines() if ln and ln[0].isdigit()]
                    if lines:
                        t = np.array([int(ln.split(",")[0]) for ln in lines], dtype=np.int64)
                        r = np.array([float(ln.split(",")[-1]) for ln in lines], dtype=np.float64)
                if content is not None or self.now_fn() - nxt.timestamp() > MISSING_GRACE_DAYS * 86400:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    tmp = path.with_name(f"{path.name}.{os.getpid()}-{threading.get_ident()}.tmp.npz")
                    np.savez_compressed(tmp, t=t, r=r)
                    tmp.replace(path)
            times.append(t)
            rates.append(r)
            y, m = nxt.year, nxt.month
        if not times:
            return np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.float64)
        t, r = np.concatenate(times), np.concatenate(rates)
        keep = (t >= start_ms) & (t < end_ms)
        return t[keep], r[keep]

    def klines(self, symbol: str, start_ms: int, end_ms: int, interval: str = "5m",
               progress: Optional[Callable[[str], None]] = None) -> Dict[str, np.ndarray]:
        jobs = self.plan(start_ms, end_ms)

        def run(job):
            kind, args = job
            if kind == "day":
                return self.day(symbol, interval, *args)
            arrs = self.month(symbol, interval, *args)
            y, m = args
            nxt = datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=timezone.utc)
            if not len(arrs["t"]) and self.now_fn() - nxt.timestamp() <= MISSING_GRACE_DAYS * 86400:
                # Aylık dosya henüz yayımlanmamış: aynı ayı günlük dosyalardan topla
                days, d = [], datetime(y, m, 1, tzinfo=timezone.utc)
                while d < nxt:
                    days.append(self.day(symbol, interval, d))
                    d += timedelta(days=1)
                arrs = concat(days)
            return arrs

        if progress:
            progress(f"{symbol} {interval}: {len(jobs)} dosya")
        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            parts = list(pool.map(run, jobs))
        return slice_range(concat(parts), start_ms, end_ms)

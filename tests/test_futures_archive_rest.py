"""Arşivde henüz olmayan bitmiş gün: aynı mumlar Binance API'sinden (futures_data.FuturesArchive.day). Gerçek ağ yok:
sahte oturum arşive 404, API'ye hazır yanıt verir."""
import io
import json
import zipfile
from datetime import datetime, timezone

import futures_data
from futures_data import DAY_MS, FuturesArchive, rest_weight

DAY = datetime(2026, 12, 4, tzinfo=timezone.utc)
D0 = int(DAY.timestamp() * 1000)
NEXT_MORNING = D0 / 1000 + 86400 + 8 * 3600          # 5 Aralık 08:00 UTC: 4 Aralık dosyası henüz yayımlanmamış


def api_rows(step, n, start=D0):
    """Binance /fapi/v1/klines biçimi (12 sütun)."""
    return [[start + i * step, "1.0", "2.0", "0.5", "1.5", "10", start + (i + 1) * step - 1, "15", 7, "4", "6", "0"]
            for i in range(n)]


def zipped_csv(name, step, n):
    head = "open_time,open,high,low,close,volume,close_time,quote_volume,count,taker_buy_volume,taker_buy_quote,ignore\n"
    body = "".join(f"{D0 + i * step},3,4,2,3.5,20,{D0 + (i + 1) * step - 1},30,9,8,12,0\n" for i in range(n))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(name.replace(".zip", ".csv"), head + body)
    return buf.getvalue()


class Session:
    """Arşiv dosyaları `files` (ad → içerik; yoksa 404); API yanıtı api(url) → liste, durum `status`."""

    def __init__(self, api=None, status=200, files=None):
        self.urls, self.api, self.status, self.files = [], api, status, files or {}

    def api_calls(self):
        return [u for u in self.urls if "/fapi/v1/klines" in u]

    def get(self, url, timeout=None):
        self.urls.append(url)
        if "/fapi/v1/klines" in url:
            body = json.dumps(self.api(url) if self.api else []).encode()
            return type("R", (), {"status_code": self.status, "content": body})()
        body = self.files.get(url.rsplit("/", 1)[1])
        return type("R", (), {"status_code": 200 if body is not None else 404, "content": body or b""})()


def archive(tmp_path, session, rest_url="https://api.test", now=NEXT_MORNING):
    arch = FuturesArchive(tmp_path, "https://example.test", session=session, now_fn=lambda: now, rest_url=rest_url)
    arch.rest_pace = 0.0                       # Testte bekleme yok
    return arch


def test_rest_weight_follows_binance_limits():
    assert [rest_weight(n) for n in (1, 99, 100, 499, 500, 1000, 1001, 1500)] == [1, 1, 2, 2, 5, 5, 10, 10]


def test_unpublished_day_comes_from_the_api_and_is_cached(tmp_path):
    session = Session(api=lambda url: api_rows(300_000, 288))
    arch = archive(tmp_path, session)
    got = arch.day("FILUSDT", "5m", DAY)
    assert len(got["t"]) == 288 and int(got["t"][0]) == D0 and int(got["t"][-1]) == D0 + 287 * 300_000
    assert got["c"][0] == 1.5 and got["qv"][0] == 15 and got["n"][0] == 7 and got["tb"][0] == 4
    (call,) = session.api_calls()
    assert call == (f"https://api.test/fapi/v1/klines?symbol=FILUSDT&interval=5m&startTime={D0}"
                    f"&endTime={D0 + DAY_MS - 1}&limit=288")
    assert arch.rest_days == {"2026-12-04"}
    assert (tmp_path / "FILUSDT" / "5m" / "daily" / "FILUSDT-5m-2026-12-04.rest.npz").exists()
    again = archive(tmp_path, session).day("FILUSDT", "5m", DAY)       # Yeni çalıştırma: arşive sorar, API'ye gitmez
    assert len(again["t"]) == 288 and len(session.api_calls()) == 1


def test_published_archive_file_replaces_the_api_copy(tmp_path):
    name = "FILUSDT-5m-2026-12-04.zip"
    session = Session(api=lambda url: api_rows(300_000, 288))
    archive(tmp_path, session).day("FILUSDT", "5m", DAY)
    session.files[name] = zipped_csv(name, 300_000, 288)                # Arşiv sonradan yayımladı
    got = archive(tmp_path, session).day("FILUSDT", "5m", DAY)
    assert got["c"][0] == 3.5 and len(session.api_calls()) == 1
    assert not (tmp_path / "FILUSDT" / "5m" / "daily" / "FILUSDT-5m-2026-12-04.rest.npz").exists()


def test_one_minute_day_needs_one_request(tmp_path):
    session = Session(api=lambda url: api_rows(60_000, 1440))
    got = archive(tmp_path, session).day("FILUSDT", "1m", DAY)
    assert len(got["t"]) == 1440 and len(session.api_calls()) == 1 and session.api_calls()[0].endswith("&limit=1440")


def test_api_is_not_used_for_other_archives_old_days_or_when_off(tmp_path):
    session = Session(api=lambda url: api_rows(300_000, 288))
    FuturesArchive(tmp_path, "https://example.test", session=session, now_fn=lambda: NEXT_MORNING).day(
        "FILUSDT", "5m", DAY)                                          # Başka arşiv adresi: API kapalı
    archive(tmp_path, session, rest_url="").day("FILUSDT", "5m", DAY)
    late = D0 / 1000 + (futures_data.REST_MAX_DAYS + 2) * 86400        # Eski gün: arşivde yoksa parite işlemde değildi
    archive(tmp_path, session, now=late).day("FILUSDT", "5m", DAY)
    assert session.api_calls() == []
    default = FuturesArchive(tmp_path, session=session)
    assert default.rest_url == futures_data.REST_URL


def test_rate_limit_stops_api_for_the_run(tmp_path):
    session = Session(api=lambda url: [], status=429)
    arch = archive(tmp_path, session)
    assert len(arch.day("FILUSDT", "5m", DAY)["t"]) == 0
    assert len(arch.day("ETHUSDT", "5m", DAY)["t"]) == 0
    assert len(session.api_calls()) == 1                               # İkinci pariteye hiç sorulmadı


def test_partial_day_is_returned_not_cached_and_not_asked_twice(tmp_path):
    session = Session(api=lambda url: api_rows(300_000, 100, start=D0 + 188 * 300_000))   # Gün ortasında listelendi
    arch = archive(tmp_path, session)
    assert len(arch.day("NEWUSDT", "5m", DAY)["t"]) == 100
    assert len(arch.day("NEWUSDT", "5m", DAY)["t"]) == 100
    assert len(session.api_calls()) == 1
    assert not (tmp_path / "NEWUSDT" / "5m" / "daily" / "NEWUSDT-5m-2026-12-04.rest.npz").exists()


def test_klines_range_includes_the_api_day(tmp_path):
    session = Session(api=lambda url: api_rows(300_000, 288))
    arch = archive(tmp_path, session)
    got = arch.klines("FILUSDT", D0 - DAY_MS, D0 + DAY_MS, "5m")       # 3 Aralık arşivde de yok ama 3 günden eski değil
    assert int(got["t"][-1]) == D0 + 287 * 300_000


def test_api_copy_is_kept_when_the_archive_never_publishes_the_day(tmp_path):
    session = Session(api=lambda url: api_rows(300_000, 288))
    archive(tmp_path, session).day("FILUSDT", "5m", DAY)
    week_later = D0 / 1000 + (futures_data.MISSING_GRACE_DAYS + 2) * 86400   # Arşivde yok, artık "kesin yok" sayılır
    arch = archive(tmp_path, session, now=week_later)
    got = arch.day("FILUSDT", "5m", DAY)
    assert len(got["t"]) == 288 and len(session.api_calls()) == 1 and arch.rest_days == {"2026-12-04"}

"""
Ayarlar modülü.

.env dosyasındaki değerleri okur, varsayılanları uygular ve tutarlılığını
kontrol eder. Botun tüm parametreleri tek bir `Config` nesnesinde toplanır.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, replace
from pathlib import Path
from typing import FrozenSet, List, Optional, Sequence, Tuple

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"

# Stabil coinler, fiat paralar ve altın gibi düşük oynaklıklı varlıklar
# "toparlanma" stratejisine uygun olmadığı için taramadan çıkarılır.
DEFAULT_EXCLUDED_ASSETS = frozenset({
    "USDC", "FDUSD", "TUSD", "BUSD", "DAI", "USDP", "PAX", "USDD", "UST", "USTC",
    "AEUR", "EURI", "EUR", "GBP", "AUD", "TRY", "BRL", "BIDR", "IDRT", "UAH",
    "ZAR", "RUB", "NGN", "PLN", "RON", "ARS", "JPY", "MXN", "COP", "CZK",
    "PAXG", "XUSD", "USD1", "BFUSD", "RLUSD", "USDE", "USDS", "PYUSD",
})


def parse_hhmm(text: str) -> Optional[int]:
    """'23:55' → gece yarısından itibaren dakika; hatalıysa None."""
    try:
        hh, mm = text.strip().split(":")
        h, m = int(hh), int(mm)
    except (ValueError, AttributeError):
        return None
    return h * 60 + m if 0 <= h < 24 and 0 <= m < 60 else None


def parse_time_range(text: str) -> Optional[Tuple[int, int]]:
    """'23:00-08:00' → (1380, 480); boş/hatalıysa None."""
    if not text or "-" not in text:
        return None
    start, end = (parse_hhmm(x) for x in text.split("-", 1))
    if start is None or end is None or start == end:
        return None
    return start, end


def in_time_range(minute_of_day: int, window: Optional[Tuple[int, int]]) -> bool:
    """Gece yarısını aşan aralıkları da (23:00-08:00) doğru değerlendirir."""
    if window is None:
        return False
    start, end = window
    if start < end:
        return start <= minute_of_day < end
    return minute_of_day >= start or minute_of_day < end


class ConfigError(Exception):
    """Ayar dosyasındaki hatalı/eksik değerler için."""


# Giriş stratejileri. İlk üçü 5 dakikalık mumlarla dakikalar-saatler süren işlemler içindir; swing stratejileri
# 1 saatlik mumlarla 1-5 gün süren işlemler içindir; mean_revert 1 saatlik mumlarla en hacimli coinlerde trend içi
# aşırı satımı alıp küçük hedefle (saatler-2 gün) satar; rsi_divergence aynı coinlerde pozitif RSI uyumsuzluğunu
# dönüş teyidiyle alır (aynı çıkış grubu); rotation günlük mumlarla haftalık momentum rotasyonudur (en güçlü birkaç
# coini tutar, her hafta yeniden dengeler; bkz. strategy.py ve rotation.py). intraday yalnızca en büyük coinlerde
# (INTRADAY_COINS) 5 dk mumlarla gün içi al-sat yapar; giriş taktiği INTRADAY_TACTIC ile seçilir.
STRATEGY_NAMES = ("rebound", "trend", "breakout", "intraday", "swing", "swing_pullback", "mean_revert",
                  "rsi_divergence", "rotation", "futures")
LONG_HORIZON_STRATEGIES = frozenset({"swing", "swing_pullback"})
MEAN_REVERSION_STRATEGIES = frozenset({"mean_revert", "rsi_divergence"})
ROTATION_STRATEGIES = frozenset({"rotation"})
INTRADAY_STRATEGIES = frozenset({"intraday"})
# Vadeli işlem scalping (Binance USDⓈ-M, kaldıraçlı long / short; ayrı motor: futures_trader.FuturesBot). Giriş: son
# kapanan 5 dk mumda likidasyon dalgası + hacim + RSI uyumsuzluğu + BTC 1 saatlik trendi aynı anda (bkz. strategy.py)
FUTURES_STRATEGIES = frozenset({"futures"})
# Vadeli giriş taktiği:
#   crash = çöküş dönüşü: son FUTURES_CRASH_HOURS saatte en az FUTURES_CRASH_DROP_PCT düşen coinde (likidasyon
#           şelalesi) 5 dk mum kapanışında long. 2020-2026 testinde seçim ve doğrulama döneminde kârlı (bkz. README).
#   liq4  = ilk sürüm: likidasyon dalgası + hacim + RSI uyumsuzluğu + BTC 1 saatlik trendi (long / short). Aynı testte
#           7 yılın 7'sinde zarar etti; yalnızca karşılaştırma için.
FUTURES_TACTICS = ("crash", "liq4")
# Çöküş teyidi (izleme modu): close = çöküş mumunun kapanışında hemen al (ilk sürüm) | volume = çöküşten sonraki
# FUTURES_CONFIRM_BARS mum içinde hacmi ortalamanın FUTURES_CONFIRM_VOLUME_RATIO katına çıkan mumda (kapitülasyon) |
# green = aynı süre içinde ilk yeşil (kapanışı açılışından yüksek) mumda | either = ikisinden hangisi önce gelirse
FUTURES_CONFIRMS = ("close", "volume", "green", "either")
FUTURES_MAX_CRASH_EXTRA = 6             # FUTURES_CRASH_EXTRA: en fazla 6 ek pencere
# Çöküş taktiğine VEYA ile eklenen giriş modülleri (Faz 3; hepsi varsayılan kapalı):
#   pump     = pompa dönüşü SHORT: son H saatte en az %X YÜKSELEN coinde 5 dk mum kapanışında short (FUTURES_PUMP_RULES)
#   bb       = Bollinger (20, FUTURES_BB_STD) + RSI(14): kapanış alt bandın altında ve RSI < FUTURES_BB_RSI_LOW → long,
#              üst bandın üstünde ve RSI > FUTURES_BB_RSI_HIGH → short (FUTURES_BB: off | both | long | short)
#   breakout = hacimli kırılım LONG: hacim önceki 20 mumun FUTURES_BREAKOUT_VOLUME_RATIO katından fazla ve kapanış son
#              FUTURES_BREAKOUT_HOURS saatin en yükseğinin üstünde
# Faz 4 (Kasım 2026; hepsi varsayılan kapalı, yalnızca LONG):
#   funding  = fonlama sıkışması: son ödenen fonlama oranı (8 saate oranlanmış) FUTURES_FUNDING_RATE_PCT veya altında
#              (ör. -0.10 = short'lar long'lara 8 saatte %0.10 ödüyor) VE FUTURES_FUNDING_RULES çöküşü (ör. 1:5)
#   pullback = trend içi düzeltme: son tamamlanan 1 saatlik kapanış 1 saatlik EMA(FUTURES_PULLBACK_EMA) üstünde ve
#              5 dk RSI(14) < FUTURES_PULLBACK_RSI
# Aynı anda birden çok sinyal varsa öncelik: çöküş > fonlama > pompa > düzeltme > kırılım > Bollinger (tek pozisyon).
FUTURES_BB_MODES = ("off", "both", "long", "short")
# Giriş emri: market = piyasa emri (taker) | limit = alışta en iyi alış (bid) fiyatının FUTURES_LIMIT_OFFSET_PCT
# altına post-only limit emir (maker); FUTURES_LIMIT_TTL_MIN dakikada dolmazsa iptal (fırsat kaçar)
FUTURES_ENTRY_ORDERS = ("market", "limit")
# Evren sıralaması: avg = son FUTURES_UNIVERSE_AVG_DAYS günün ortalama hacmi | daily = bir önceki UTC gününün USDT
# hacmi (her gün 00:00 UTC'de yenilenir: "son 24 saatte en çok hacim yapan N coin")
FUTURES_UNIVERSE_MODES = ("avg", "daily")
# Dalga modu (Kasım 2026, Faz 5 araştırması; varsayılan kapalı). "Genişlik" = taranan coinlerden son 1 saatte en az
# %3 düşenlerin sayısı (o 5 dk mumun kapanışında). Çöküş dönüşünün kârı piyasa geneli likidasyon dalgalarından geliyor:
# 8+ coin birlikte düşerken işlem başı ~+%0.46, tek coin düşerken ~%0. Buna göre:
#   FUTURES_MAX_POSITIONS = aynı anda en fazla bu kadar pozisyon (1 = eskisi gibi tek pozisyon); her pozisyonun teminatı
#       bakiyenin FUTURES_MARGIN_USAGE_PCT / FUTURES_MAX_POSITIONS'ı. 2. ve sonraki pozisyon yalnızca genişlik
#       FUTURES_EXTRA_BREADTH veya üstündeyken açılır.
#   FUTURES_ISOLATED_SIZE_PCT = genişlik FUTURES_ISOLATED_BREADTH'in altındaysa ("yalnız çöküş") pozisyon büyüklüğü (%);
#       100 = tam (kapalı), 50 = yarım.
# Üst sınır 6 (rapor 41: 6 pozisyon + 10x + fren boyu %35). Açık pozisyon başına her ~2 sn'de 2 Binance isteği gider;
# büyük hesap kuralıyla +2 ek yuva dahil en çok 8 pozisyonda istek ağırlığı dakikada ~1.500 (sınır 2.400).
FUTURES_MAX_POSITIONS_LIMIT = 6
# Telegram → 🌊 Dalga modu → Faz 5 seti (2020-2026, 1 dk): 2 pozisyon, 3x, ek pozisyon ≥8 coin, yalnız çöküş yarım.
# #2'nin giriş / çıkış ayarlarıyla birlikte kullanılır (onlar değişmez). Daha çok işlem ve kâr, ama daha yüksek risk
# (kötümser stop dolumunda Mayıs 2021'de eridi); ayrıntı README.
FUTURES_CASCADE_PRESET = {"FUTURES_MAX_POSITIONS": 2, "FUTURES_LEVERAGE": 3, "FUTURES_EXTRA_BREADTH": 8,
                          "FUTURES_ISOLATED_SIZE_PCT": 50, "FUTURES_ISOLATED_BREADTH": 2}
# Faz 6 (Kasım 2026; hepsi varsayılan kapalı, Faz 5 ayarları ve seti değişmez):
#   FUTURES_REENTRY_BREADTH = genişlik bu değer veya üstündeyken zarar sonrası bekleme (LOSS_COOLDOWN_MINUTES)
#       uygulanmaz: dalgada zarar kesen coine yeniden girilebilir (SYMBOL_COOLDOWN_MINUTES yine geçerli). 0 = kapalı.
#       Testte dalgada zarar sonrası yeniden girişler en kârlı işlemlerdi (12+ coin: işlem başı +%1.10, sıradan dalga
#       işlemi +%0.69); yalnız çöküşte ~%0 (orada bekleme sürer).
#   FUTURES_WAVE_RULES + FUTURES_WAVE_BREADTH = genişlik FUTURES_WAVE_BREADTH veya üstündeyken ek çöküş pencereleri
#       ("saat:%", ör. 1:5,4:8 = son 1 saatte %5 VEYA 4 saatte %8 düşüş de sinyal); boş = kapalı.
#   FUTURES_EXTRA_SIZE_PCT = dalga modunda ek pozisyonların (2., 3. ...) büyüklüğü, ilk pozisyonun yüzdesi olarak;
#       100 = hepsi eşit (Faz 5, eskisi gibi). Teminat ağırlıkları 1, x, x, ... (x = %/100): ilk pozisyon kullanılabilir
#       bakiyenin 1 / (1 + (N-1)·x)'i, her ek pozisyon x / (1 + (N-1)·x)'i. 3x ve (N-1)·x = 0.5 iken ilk pozisyon #2 ile
#       aynı büyüklükte (bakiyenin 1.9 katı) ve hepsi açıkken toplam Faz 5 kadar (2.85 katı).
# Telegram → 🌊 Dalga modu → ⭐ Faz 6 seti (2020-2026, 1 dk; #2'nin giriş / çıkışlarıyla): 4 pozisyon (ilk tam + 3 ek ×
# 1/6), 3x, dalgada yeniden giriş, dalga eşikleri. ⭐ Faz 6 tek pozisyon: aynı ekler tek pozisyonla. Ayrıntı README.
FUTURES_PHASE6_PRESET = {"FUTURES_MAX_POSITIONS": 4, "FUTURES_LEVERAGE": 3, "FUTURES_EXTRA_BREADTH": 8,
                         "FUTURES_ISOLATED_SIZE_PCT": 50, "FUTURES_ISOLATED_BREADTH": 2, "FUTURES_EXTRA_SIZE_PCT": 16.7,
                         "FUTURES_REENTRY_BREADTH": 3, "FUTURES_WAVE_RULES": "1:5,4:8", "FUTURES_WAVE_BREADTH": 12,
                         "LOSS_COOLDOWN_MINUTES": 240}
FUTURES_PHASE6_SINGLE_PRESET = {"FUTURES_MAX_POSITIONS": 1, "FUTURES_LEVERAGE": 2, "FUTURES_ISOLATED_SIZE_PCT": 50,
                                "FUTURES_ISOLATED_BREADTH": 2, "FUTURES_EXTRA_SIZE_PCT": 100,
                                "FUTURES_REENTRY_BREADTH": 3, "FUTURES_WAVE_RULES": "1:5,4:8",
                                "FUTURES_WAVE_BREADTH": 12, "LOSS_COOLDOWN_MINUTES": 240}
# Faz 6 eklerinin kapalı hâli (Faz 5 seti ve "dalga modunu kapat" bunları da yazar: Faz 5 tam olarak Faz 5 kalır)
FUTURES_PHASE6_OFF = {"FUTURES_EXTRA_SIZE_PCT": 100, "FUTURES_REENTRY_BREADTH": 0, "FUTURES_WAVE_RULES": ""}
# Faz 8 (Kasım 2026, rapor_14 araştırması; varsayılan kapalı, Faz 5 / Faz 6 ayarları ve setleri değişmez):
#   FUTURES_EXTRA_BE_TRIGGER_PCT = dalga modunda EK pozisyonların (başka pozisyon açıkken açılanlar) başabaş tetiği
#       (fiyat %); 0 = ana ayarla (BREAKEVEN_TRIGGER_PCT) aynı. Taban (BREAKEVEN_FLOOR_PCT) ortaktır.
#       Dalgada ek yuvalar hep doludur (sinyallerin çoğu "açık pozisyon vardı" diye atlanır): ek pozisyon küçük kârı
#       erken kilitleyip kapanınca yuvası hemen yeni bir sinyale geçer. İlk (büyük) pozisyonda aynı şey kârı düşürür:
#       o kapanınca yerine gelen sinyal küçük ek pozisyon olarak açılır. İlk test (1 dk mumlu eski motor) kârın da
#       arttığını gösterdi; DÜZELTME (rapor 15): o artış motorun iyimserliğiydi (1 dk mum, dar aralıkta fiyatın tabana
#       geri dönüşünü görmüyordu). Saniyelik veriyle düzeltilmiş testte (Faz 6 seti): yılda ~780 → ~925 işlem, yıllık
#       getiri aynı (+%270 / +%166 → +%246 / +%168), düşüş ve maliyet hassasiyeti daha yüksek. Çok çekilişli
#       testte kapatmak işlemi %15-20 düşürdü, getiriyi artırmadı: daha çok işlem için açık (0.4), dayanıklılık için kapalı.
FUTURES_PHASE8_BE_TRIGGER = 0.5
FUTURES_PHASE8_OFF = {"FUTURES_EXTRA_BE_TRIGGER_PCT": 0}
# Faz 9 (Kasım 2026, rapor 17 araştırması; varsayılan kapalı): pozisyona göre zaman stopu.
#   FUTURES_EXTRA_HOLD_MINUTES = dalga modunda EK pozisyonların (başka pozisyon açıkken açılanlar) zaman stopu (dk);
#       0 = MAX_HOLD_MINUTES ile aynı. Dalgada ek yuvalar hep doludur: ek pozisyon 45 yerine 30-35 dk'da kapanınca
#       yuvası yeni (taze) sinyale geçer.
#   FUTURES_WAVE_HOLD_MINUTES = İLK pozisyon, girişte genişlik (son 1 saatte %3+ düşen coin) ≥ FUTURES_WAVE_HOLD_BREADTH
#       ise bu kadar dakika tutulur; 0 = kapalı (MAX_HOLD_MINUTES). Piyasa geneli dalgada toparlanma daha uzun sürüyor;
#       yalnız çöküşte uzun tutmak ise zarar ettiriyor (bu yüzden genişlik şartı).
#   Test (2020-2026, 1 dk, 10 çekiliş; rapor 17 ayarı üstüne): ayrıntı README "Faz 9".
FUTURES_PHASE9_EXTRA_HOLD = 35
FUTURES_PHASE9_WAVE_HOLD = 60
FUTURES_PHASE9_OFF = {"FUTURES_EXTRA_HOLD_MINUTES": 0, "FUTURES_WAVE_HOLD_MINUTES": 0}
FUTURES_SIDES = ("both", "long", "short")
FUTURES_LIQ_SOURCES = ("proxy", "feed", "both")
FUTURES_TP_ORDERS = ("limit", "market")
FUTURES_MAX_LEVERAGE = 20
FUTURES_MAX_UNIVERSE = 150              # FUTURES_UNIVERSE: en hacimli en fazla 150 parite taranır
# Kasım 2023'te piyasa değeri en büyük 10 coin (stabil coinler, TON ve MATIC/POL hariç; vadeli testin son dönemi)
DEFAULT_FUTURES_COINS = "BTC,ETH,BNB,XRP,SOL,ADA,DOGE,TRX,LINK,DOT"
# Gün içi (intraday) giriş taktikleri; INTRADAY_TACTIC virgülle birden çoğunu alabilir (sıradaki ilk sinyal alınır):
#   vwap      : fiyat gün başından (UTC 00:00) beri oluşan VWAP'ın INTRADAY_BAND_STD standart sapma altına inip yeşil
#               mumla dönünce (ortalamaya dönüş; hedef alanı = VWAP'a kalan mesafe)
#   bollinger : önceki mum Bollinger alt bandının (20 mum, INTRADAY_BAND_STD) altında kapanıp son mum bandın içine
#               yeşil dönünce (hedef alanı = orta bant)
#   rsi2      : 2 periyotluk RSI INTRADAY_RSI2_MAX'ın altına inince (kısa süreli aşırı satım; hedef alanı = 5 mum ort.)
#   orb       : açılış aralığı kırılımı: gün başının ilk INTRADAY_ORB_MINUTES dakikasının zirvesi hacimle kırılınca
#   ema_cross : 5 dk EMA9, EMA21'i yukarı kesince (RSI 50-70, fiyat EMA21'den fazla uzaklaşmamış)
#   squeeze   : Bollinger bantları son 10 saatin en darına yakınken (sıkışma) üst bant hacimle kırılınca
#   donchian  : son INTRADAY_BREAKOUT_BARS mumun zirvesi hacimle kırılınca (taze kırılım)
#   pullback  : yükselen trendde (EMA50 > EMA200) EMA20'ye geri çekilip önceki mumun zirvesinin üstünde kapanınca
#   dip       : son 3 saatte ATR'nin en az 4 katı düşüş, RSI 30 altı, dönüş başlamış (düşüşün %15-60'ı geri alınmış)
INTRADAY_TACTICS = ("vwap", "bollinger", "rsi2", "orb", "ema_cross", "squeeze", "donchian", "pullback", "dip")
INTRADAY_BELOW_VWAP_TACTICS = frozenset({"vwap", "bollinger", "rsi2", "dip"})   # Düşüşte (ortalamanın altında) alanlar
# Dönem başında piyasa değeri en büyük 10 coin (stabil coinler ve BNB hariç; BNB komisyon için tutulur), Kasım 2023
DEFAULT_INTRADAY_COINS = "BTC,ETH,XRP,SOL,ADA,DOGE,TRX,LINK,DOT,LTC"
# Telegram bildirim modu: all = hepsi | closes = yalnızca pozisyon kapanışları | silent = yalnızca acil durumlar.
# Komut cevapları, hatalar ve kritik uyarılar (zarar kes, kill-switch...) her modda gelir.
NOTIFY_MODES = ("all", "closes", "silent")
# Akıllı pozisyon yönetimi modları: off = kapalı | ask = Telegram'dan sorar | auto = sormadan uygular
# (backtest yalnızca "auto"yu simüle edebilir; "ask" orada kapalı sayılır)
ACTION_MODES = ("off", "ask", "auto")
SIGNAL_APPROVAL_MODES = ("off", "volatile", "all")

# Uzun vadeli (swing) stratejiler için önerilen çıkış ayarları ve stratejiye özel giriş eşikleri (.env anahtarı →
# değer). 5 dk stratejilerine göre ayarlanmış çıkışlar (örn. 4 saatlik maks. süre, +%1 başabaş) swing işlemlerini
# daha başlamadan kapatır. Backtest'te .env'deki 5 dk stratejisinden --strateji ile swing'e geçilince bunlar kullanılır.
SWING_EXIT_PROFILE = {
    "TAKE_PROFIT_PCT": 12.0,
    "STOP_LOSS_PCT": 6.0,
    "TRAILING_ACTIVATION_PCT": 8.0,
    "TRAILING_FLOOR_PCT": 4.0,
    "MAX_HOLD_MINUTES": 7200,          # 5 gün
    "BREAKEVEN_TRIGGER_PCT": 5.0,
    "BREAKEVEN_FLOOR_PCT": 1.0,
    "MIN_SIGNAL_SCORE": 0.0,           # Puan ölçeği stratejiye özeldir: 5 dk stratejisi için seçilen eşik uymaz
    "MIN_ROOM_RATIO": 0.0,
    "MAX_24H_GAIN_PCT": 25.0,          # En az bu (5 dk trend/breakout taraması 12 / 6 önerebilir; kırılımları eler)
}
# Momentum rotasyonu: pozisyon sıralamadan düşünce veya BTC trend filtresiyle satılır; Kâr Al / izleyen stop /
# başabaş / maks. süre kullanılmaz. Zarar kes yalnızca felaket korumasıdır (haftalık dalgalanmada satmasın).
ROTATION_PROFILE = {
    "STOP_LOSS_PCT": 20.0,
    "BACKUP_STOP_PCT": 25.0,           # Binance'teki yedek stop, zarar kesin altında beklemeli
    "MIN_SIGNAL_SCORE": 0.0,
    "MIN_ROOM_RATIO": 0.0,
}
# Ortalamaya dönüş (mean_revert, rsi_divergence): küçük hedef + daha geniş zarar kes + süre sınırı. Kazanma oranı
# yüksek olur ama kâr ancak kazananlar kaybedenleri karşılıyorsa çıkar (backtest'te işlem başı sonuca bakın).
MEAN_REVERSION_PROFILE = {
    "TAKE_PROFIT_PCT": 1.5,
    "STOP_LOSS_PCT": 5.0,
    "TRAILING_ACTIVATION_PCT": 1.0,
    "TRAILING_FLOOR_PCT": 0.5,
    "MAX_HOLD_MINUTES": 2880,          # 2 gün: dönmeyen düşüşte beklenmez
    "BREAKEVEN_TRIGGER_PCT": 0.7,
    "BREAKEVEN_FLOOR_PCT": 0.2,
    "MIN_SIGNAL_SCORE": 0.0,
    "MIN_ROOM_RATIO": 0.0,
    "BACKUP_STOP_PCT": 8.0,
}
# Gün içi (intraday): büyük coinler 5 dk'da az oynar; küçük hedef, işlem gün içinde kapanır (6 saat). Değerler 9 yıllık
# testte (2017-2026, her dönem kendi başındaki ilk 10 coinle) varsayılan taktiğin (vwap) üç dönemde de en iyi çıkışı.
# Kâr Al / Zarar Kes net (komisyon düşülmüş) yüzdedir: +%1.2 için fiyat ~%1.4 yükselmelidir. Uyarı: o testte hiçbir
# taktik kâr etmedi (en iyisi vwap + trend filtresi, 9 yılda -%28); işlem başı maliyet (~%0.2) avantajdan büyük.
INTRADAY_PROFILE = {
    "TAKE_PROFIT_PCT": 1.2,
    "STOP_LOSS_PCT": 2.5,
    "TRAILING_ACTIVATION_PCT": 1.0,
    "TRAILING_FLOOR_PCT": 0.5,
    "MAX_HOLD_MINUTES": 360,
    "BREAKEVEN_TRIGGER_PCT": 0.6,
    "BREAKEVEN_FLOOR_PCT": 0.1,
    "MIN_SIGNAL_SCORE": 0.0,           # Puan ölçeği taktiğe özeldir
    "MIN_ROOM_RATIO": 0.0,
    "MAX_24H_GAIN_PCT": 25.0,          # 5 dk trend/breakout için daraltılmış üst sınır büyük coinleri eleyebilir
    "BACKUP_STOP_PCT": 12.0,
}
# Vadeli (çöküş dönüşü taktiği): Kâr Al / Zarar Kes / başabaş FİYAT hareketi yüzdesidir (net K/Z değil): 2x
# kaldıraçta fiyat +%6 = teminatın ~+%12'si. Başabaş: fiyat +%1.5'e gelince zarar kes girişin +%0.3 üstüne çekilir;
# zaman stopu 30 dk; zararla kapanan coine 4 saat (240 dk) tekrar girilmez. Değerler 2020-2023 (seçim dönemi) testinde
# seçildi, 2023-2026'da (doğrulama) aynen denendi. İzleyen stop vadeli motorda kullanılmaz (değerler yalnızca ayar
# doğrulaması için TP'nin altında tutulur).
FUTURES_PROFILE = {
    "TAKE_PROFIT_PCT": 6.0,
    "STOP_LOSS_PCT": 4.0,
    "TRAILING_ACTIVATION_PCT": 5.0,
    "TRAILING_FLOOR_PCT": 2.5,
    "MAX_HOLD_MINUTES": 30,
    "BREAKEVEN_TRIGGER_PCT": 1.5,
    "BREAKEVEN_FLOOR_PCT": 0.3,
    "MIN_SIGNAL_SCORE": 0.0,
    "MIN_ROOM_RATIO": 0.0,
    "MAX_24H_GAIN_PCT": 25.0,
    "BACKUP_STOP_PCT": 8.0,
    "LOSS_COOLDOWN_MINUTES": 240,
    # İşlem sayısı araştırması (Kasım 2026): kârla kapanan coine hemen tekrar girilebilir (çöküş sürüyorsa yeni sinyal
    # alınır), zarar serisi molası yok. 1 dk çıkışlarla iki dönemde de işlem sayısını ve getiriyi artırdı.
    "SYMBOL_COOLDOWN_MINUTES": 0,
    "LOSS_STREAK_LIMIT": 0,
}
# Vadeliden spot bir stratejiye dönülürken (o grubun saklanmış ayarı yoksa) bu iki risk ayarı spot varsayılanına döner
SPOT_RISK_DEFAULTS = {"SYMBOL_COOLDOWN_MINUTES": 30, "LOSS_STREAK_LIMIT": 3}
# Telegram → ⚙️ Ayarlar → ⭐ Önerilen: araştırmada iki dönemde de en iyi sonucu veren vadeli ayar seti (tek düğme)
FUTURES_RECOMMENDED = {
    "FUTURES_TACTIC": "crash", "FUTURES_CRASH_HOURS": 4, "FUTURES_CRASH_DROP_PCT": 10, "FUTURES_CRASH_LIQ": False,
    "FUTURES_LEVERAGE": 2, "FUTURES_MARGIN_USAGE_PCT": 95, "TAKE_PROFIT_PCT": 6, "STOP_LOSS_PCT": 4,
    "TRAILING_ACTIVATION_PCT": 5, "TRAILING_FLOOR_PCT": 2.5, "BREAKEVEN_ENABLED": True,
    "BREAKEVEN_TRIGGER_PCT": 1.5, "BREAKEVEN_FLOOR_PCT": 0.3, "MAX_HOLD_MINUTES": 30, "FUTURES_TRAILING": False,
    "LOSS_COOLDOWN_MINUTES": 240, "SYMBOL_COOLDOWN_MINUTES": 0, "LOSS_STREAK_LIMIT": 0, "FUTURES_UNIVERSE": 20,
    "FUTURES_UNIVERSE_WITH_LIST": True, "FUTURES_UNIVERSE_MIN_AGE_DAYS": 1095,
}
# Telegram → 🧭 Giriş sinyali → 🏆 Izgara #1 / #2: --izgara testinin (Kasım 2026; 2020-2026, seçim / doğrulama dönemi,
# 1 dk mumlarla doğrulandı) en iyi iki yapılandırması. Test ⭐ önerilen ayarların üzerine yapıldığı için set onları da
# içerir; yalnızca giriş kuralı ve çıkışlar farklıdır (onaydan sonra birlikte yazılır).
FUTURES_GRID_PRESETS = (
    {"icon": "🏆", "name": "4s %10 + 1s %6 + 12s %15 (yılda ~410 işlem)",
     "detail": "Çöküş: son 4 saatte %10 VEYA 1 saatte %6 VEYA 12 saatte %15. Çıkış: TP +8, SL -5, başabaş +1 → +0.3, "
               "45 dk. Test (2020-2026, 1 dk): yılda ~410 işlem (şimdiki ~195), kazanma %80 (şimdiki %70), toplam kâr "
               "+%38; yıllık getiri seçim döneminde +%721, doğrulamada +%146 (şimdiki +%385 / +%99); en büyük düşüş "
               "%66 / %54 (şimdiki %57 / %30). Zayıf yanı: 2022 ve 2023 yaklaşık başabaş / hafif zarar (-%1, -%11). "
               "Kasım 2026 testi: 12 saat penceresi doğrulamada kârı düşürdü (tek pozisyonda yıllık +%213 yerine "
               "+%146, Faz 6 setinde 3x'te +%352 yerine +%209); 🥈 #2 girişi önerilir.",
     "values": {**FUTURES_RECOMMENDED, "FUTURES_CRASH_EXTRA": "1:6,12:15", "FUTURES_CRASH_Z": 0,
                "FUTURES_CONFIRM": "close", "TAKE_PROFIT_PCT": 8, "STOP_LOSS_PCT": 5, "BREAKEVEN_ENABLED": True,
                "BREAKEVEN_TRIGGER_PCT": 1, "BREAKEVEN_FLOOR_PCT": 0.3, "MAX_HOLD_MINUTES": 45}},
    {"icon": "🥈", "name": "4s %10 + 1s %6 (dengeli, 7/7 yıl)",
     "detail": "Çöküş: son 4 saatte %10 VEYA 1 saatte %6. Çıkış: TP +8, SL -5, başabaş +1 → +0.3, 45 dk. Test: yılda "
               "~345 işlem, kazanma %81, toplam kâr +%37; yıllık getiri +%587 / +%213 (şimdiki +%385 / +%99), en "
               "büyük düşüş %52 / %39; 7 yılın 7'si kârlı ve kayma 3 katına çıksa da şimdiki ayardan iyi.",
     "values": {**FUTURES_RECOMMENDED, "FUTURES_CRASH_EXTRA": "1:6", "FUTURES_CRASH_Z": 0, "FUTURES_CONFIRM": "close",
                "TAKE_PROFIT_PCT": 8, "STOP_LOSS_PCT": 5, "BREAKEVEN_ENABLED": True, "BREAKEVEN_TRIGGER_PCT": 1,
                "BREAKEVEN_FLOOR_PCT": 0.3, "MAX_HOLD_MINUTES": 45}},
)
# Telegram'da vadeli taktik değişince (onaydan sonra) o taktiğin çıkışları da yüklenir: çöküş dönüşü saatlerce süren
# büyük toparlanmayı, 4'lü onay ise ilk sürümdeki %1-1.5'lik hızlı scalping hareketini hedefler.
FUTURES_TACTIC_EXITS = {
    "crash": {k: FUTURES_PROFILE[k] for k in ("TAKE_PROFIT_PCT", "STOP_LOSS_PCT", "TRAILING_ACTIVATION_PCT",
                                              "TRAILING_FLOOR_PCT", "MAX_HOLD_MINUTES", "BREAKEVEN_TRIGGER_PCT",
                                              "BREAKEVEN_FLOOR_PCT", "LOSS_COOLDOWN_MINUTES")},
    "liq4": {"TAKE_PROFIT_PCT": 1.2, "STOP_LOSS_PCT": 0.9, "TRAILING_ACTIVATION_PCT": 1.0, "TRAILING_FLOOR_PCT": 0.5,
             "MAX_HOLD_MINUTES": 60, "BREAKEVEN_TRIGGER_PCT": 0.5, "BREAKEVEN_FLOOR_PCT": 0.2,
             "LOSS_COOLDOWN_MINUTES": 0},
}
PROFILE_ATTRS = {
    "TAKE_PROFIT_PCT": "take_profit_pct", "STOP_LOSS_PCT": "stop_loss_pct",
    "TRAILING_ACTIVATION_PCT": "trailing_activation_pct", "TRAILING_FLOOR_PCT": "trailing_floor_pct",
    "MAX_HOLD_MINUTES": "max_hold_minutes", "BREAKEVEN_TRIGGER_PCT": "breakeven_trigger_pct",
    "BREAKEVEN_FLOOR_PCT": "breakeven_floor_pct", "MIN_SIGNAL_SCORE": "min_signal_score",
    "MIN_ROOM_RATIO": "min_room_ratio", "MAX_24H_GAIN_PCT": "max_24h_gain_pct",
    "BACKUP_STOP_PCT": "backup_stop_pct", "LOSS_COOLDOWN_MINUTES": "loss_cooldown_minutes",
    "SYMBOL_COOLDOWN_MINUTES": "symbol_cooldown_minutes", "LOSS_STREAK_LIMIT": "loss_streak_limit",
}
PROFILES = {"swing": SWING_EXIT_PROFILE, "mr": MEAN_REVERSION_PROFILE, "rotation": ROTATION_PROFILE,
            "intraday": INTRADAY_PROFILE, "futures": FUTURES_PROFILE}


def is_long_horizon(strategy: str) -> bool:
    """1 saatlik mumlarla günlerce tutulan (swing) bir strateji mi?"""
    return strategy in LONG_HORIZON_STRATEGIES


def is_mean_reversion(strategy: str) -> bool:
    """1 saatlik mumlarla en hacimli coinlerde düşüş sonrası dönüşü alan (ortalamaya dönüş / RSI uyumsuzluğu), küçük
    hedefli strateji mi?"""
    return strategy in MEAN_REVERSION_STRATEGIES


def is_rotation(strategy: str) -> bool:
    """Haftalık momentum rotasyonu mu? (sinyal + kâr al yerine sıralamaya göre tut / sat)"""
    return strategy in ROTATION_STRATEGIES


def is_intraday(strategy: str) -> bool:
    """Yalnızca en büyük coinlerde (INTRADAY_COINS) gün içi al-sat yapan strateji mi?"""
    return strategy in INTRADAY_STRATEGIES


def is_futures(strategy: str) -> bool:
    """Binance vadeli işlemlerde (USDⓈ-M) kaldıraçlı long / short scalping mi? (ayrı motor: FuturesBot)"""
    return strategy in FUTURES_STRATEGIES


def _coin_list(text: str, quote: str) -> Tuple[str, ...]:
    out: List[str] = []
    for raw in (text or "").replace(",", " ").split():
        coin = raw.upper()
        if len(coin) > len(quote) and coin.endswith(quote):
            coin = coin[: -len(quote)]
        if coin not in out:
            out.append(coin)
    return tuple(out)


def rotation_coin_list(cfg) -> Tuple[str, ...]:
    """ROTATION_COINS → ("BTC", "ETH"): büyük harf, tekrarsız; "BTCUSDT" yazıldıysa parite eki atılır. Boş = sınır yok
    (en hacimli ROTATION_UNIVERSE coin sıralanır)."""
    return _coin_list(getattr(cfg, "rotation_coins", ""), getattr(cfg, "quote_asset", "USDT").upper())


def intraday_coin_list(cfg) -> Tuple[str, ...]:
    """INTRADAY_COINS → ("BTC", "ETH", ...) (ROTATION_COINS ile aynı yazım). Boş = en hacimli INTRADAY_UNIVERSE coin."""
    return _coin_list(getattr(cfg, "intraday_coins", ""), getattr(cfg, "quote_asset", "USDT").upper())


def futures_coin_list(cfg) -> Tuple[str, ...]:
    """FUTURES_COINS → ("BTC", "ETH", ...) (ROTATION_COINS ile aynı yazım)."""
    return _coin_list(getattr(cfg, "futures_coins", ""), getattr(cfg, "quote_asset", "USDT").upper())


def parse_crash_rules(text: str) -> Tuple[Tuple[int, float], ...]:
    """FUTURES_CRASH_EXTRA "1:5, 12:15" → ((1, 5.0), (12, 15.0)): "saat:yüzde" çiftleri (saat 1-24, yüzde 2-50;
    "1s:%5", "1h:5%" ve Telegram düğmesindeki "1h5" de olur). Boş metin → (). Hatalı yazımda ValueError."""
    out: List[Tuple[int, float]] = []
    for raw in (text or "").replace(";", ",").split(","):
        tok = raw.strip().lower().replace(" ", "").replace("%", "")
        if not tok:
            continue
        if ":" not in tok and "h" in tok:              # Düğme verisinde ":" kullanılamaz: "1h5" = 1:5
            tok = tok.replace("h", ":", 1)
        if ":" not in tok:
            raise ValueError(f"'{raw.strip()}' saat:yüzde biçiminde değil (ör. 1:5)")
        h_txt, p_txt = tok.split(":", 1)
        for suffix in ("saat", "sa", "s", "h"):
            if h_txt.endswith(suffix):
                h_txt = h_txt[:-len(suffix)]
                break
        try:
            hours, pct = int(h_txt), float(p_txt.replace(",", "."))
        except ValueError:
            raise ValueError(f"'{raw.strip()}' okunamadı (ör. 1:5 = 1 saatte %5)") from None
        if not 1 <= hours <= 24 or not 2 <= pct <= 50:
            raise ValueError(f"'{raw.strip()}': saat 1-24, yüzde 2-50 arasında olmalı")
        out.append((hours, pct))
    return tuple(out)


def format_crash_rules(rules) -> str:
    """((1, 5.0), (12, 15.0)) → "1:5,12:15" (FUTURES_CRASH_EXTRA'nın kayıt biçimi)."""
    return ",".join(f"{h}:{p:g}" for h, p in rules)


def canonical_crash_extra(text: str) -> str:
    """FUTURES_CRASH_EXTRA yazımını tek biçime getirir ("1h:%5 ; 12:15" → "1:5,12:15"); hatalıysa olduğu gibi
    bırakır (doğrulama hatayı gösterir)."""
    try:
        return format_crash_rules(parse_crash_rules(text))
    except ValueError:
        return (text or "").strip()


def futures_crash_rules(cfg) -> Tuple[Tuple[int, float], ...]:
    """Çöküş kuralları (saat, %): ana kural FUTURES_CRASH_HOURS / FUTURES_CRASH_DROP_PCT + FUTURES_CRASH_EXTRA, saat
    sırasıyla. Herhangi biri sağlanınca çöküş sayılır (VEYA); aynı saat iki kez yazıldıysa küçük eşik geçerlidir.
    Hatalı ek pencere yazımı atlanır (ayar doğrulaması zaten uyarır)."""
    rules = {int(cfg.futures_crash_hours): float(cfg.futures_crash_drop_pct)}
    try:
        extra = parse_crash_rules(getattr(cfg, "futures_crash_extra", ""))
    except ValueError:
        extra = ()
    for hours, pct in extra:
        rules[hours] = min(pct, rules.get(hours, pct))
    return tuple(sorted(rules.items()))


def scan_log_path(folder, mode: str) -> Path:
    """Vadeli canlı tarama kaydı (FuturesBot yazar, vadeli backtest raporu karşılaştırır): mod başına bir dosya."""
    return Path(folder) / f"futures_scans_{mode}.jsonl"


def futures_equity_path(folder, mode: str) -> Path:
    """Vadeli botun bakiye kaydı (EquityLog; rapordaki canlı hesap büyüklüğünde backtest başlangıç bakiyesini buradan
    okur)."""
    return Path(folder) / f"equity_futures_{mode}.csv"


def futures_trades_path(folder, mode: str) -> Path:
    """Vadeli botun işlem kaydı (TradeLog; rapor canlı sonucunu buradan okur)."""
    return Path(folder) / f"trades_futures_{mode}.csv"


LONG_CRASH_WINDOW_H = 8                 # Bu saat ve üstü ek pencere "uzun" (ör. 12 saatte %15; rapor_13 testi)


def futures_long_windows(cfg) -> Tuple[Tuple[int, float], ...]:
    """FUTURES_CRASH_EXTRA'daki uzun ek pencereler (≥ LONG_CRASH_WINDOW_H saat), ör. ((12, 15.0),). Kasım 2026
    testinde (rapor_13) yalnız bu pencerenin bulduğu işlemler işlem başı ~%0 getirdi ve tam boy ilk pozisyonu
    kapattı; not ve backtest satırı bunları gösterir. Hatalı yazımda ()."""
    try:
        extra = parse_crash_rules(getattr(cfg, "futures_crash_extra", ""))
    except ValueError:
        return ()
    return tuple(r for r in extra if r[0] >= LONG_CRASH_WINDOW_H)


def futures_pump_rules(cfg) -> Tuple[Tuple[int, float], ...]:
    """Pompa (short) kuralları (saat, %): FUTURES_PUMP_RULES, saat sırasıyla; boş = modül kapalı. Aynı saat iki kez
    yazıldıysa küçük eşik geçerli (VEYA). Hatalı yazım boş sayılır (ayar doğrulaması uyarır)."""
    try:
        parsed = parse_crash_rules(getattr(cfg, "futures_pump_rules", ""))
    except ValueError:
        return ()
    rules: dict = {}
    for hours, pct in parsed:
        rules[hours] = min(pct, rules.get(hours, pct))
    return tuple(sorted(rules.items()))


def futures_funding_rules(cfg) -> Tuple[Tuple[int, float], ...]:
    """Fonlama modülünün çöküş kuralları (saat, %): FUTURES_FUNDING_RULES (VEYA; aynı saatte küçük eşik)."""
    try:
        parsed = parse_crash_rules(getattr(cfg, "futures_funding_rules", ""))
    except ValueError:
        return ()
    rules: dict = {}
    for hours, pct in parsed:
        rules[hours] = min(pct, rules.get(hours, pct))
    return tuple(sorted(rules.items()))


def futures_wave_rules(cfg) -> Tuple[Tuple[int, float], ...]:
    """Faz 6 dalga eşikleri (saat, %): FUTURES_WAVE_RULES, saat sırasıyla; boş / hatalı = kapalı. Yalnızca çöküş
    taktiğinde ve sabit yüzdelerle (FUTURES_CRASH_Z açıkken eşikler oynaklıktan gelir, dalga eşikleri kullanılmaz)."""
    if getattr(cfg, "futures_tactic", "crash") != "crash" or float(getattr(cfg, "futures_crash_z", 0.0) or 0.0) > 0:
        return ()
    try:
        parsed = parse_crash_rules(getattr(cfg, "futures_wave_rules", ""))
    except ValueError:
        return ()
    rules: dict = {}
    for hours, pct in parsed:
        rules[hours] = min(pct, rules.get(hours, pct))
    return tuple(sorted(rules.items()))


def futures_wave_cfg(cfg):
    """Dalga anındaki çöküş ayarı: ana kural + FUTURES_CRASH_EXTRA + FUTURES_WAVE_RULES (aynı saatte küçük eşik).
    Ana saatin eşiği de düşerse ana yüzde de düşer: sıralama puanı (şiddet × ana yüzde) düşüş derinliğini ölçmeye
    devam eder. Dalga eşikleri kapalıysa None. Canlı bot (FuturesScalpStrategy.evaluate) ve backtest (find_signals)
    aynı ayarı kullanır."""
    rules = futures_wave_rules(cfg)
    if not rules:
        return None
    try:
        base_extra = parse_crash_rules(getattr(cfg, "futures_crash_extra", ""))
    except ValueError:
        base_extra = ()
    main_h = int(cfg.futures_crash_hours)
    main_pct = min([float(cfg.futures_crash_drop_pct)] + [p for h, p in rules if h == main_h])
    return replace(cfg, futures_crash_drop_pct=main_pct,
                   futures_crash_extra=format_crash_rules(tuple(base_extra) + tuple(rules)))


def futures_breadth_on(cfg) -> bool:
    """Genişlik (son 1 saatte %3+ düşen coin sayısı) gerekiyor mu: dalga modu, yalnız çöküş küçültme (Faz 5) ya da
    dalgada yeniden giriş / dalga eşikleri (Faz 6)."""
    return (int(getattr(cfg, "futures_max_positions", 1)) > 1
            or float(getattr(cfg, "futures_isolated_size_pct", 100.0)) < 100
            or int(getattr(cfg, "futures_reentry_breadth", 0)) > 0 or bool(futures_wave_rules(cfg))
            or int(getattr(cfg, "futures_wave_hold_minutes", 0)) > 0)       # Faz 9: dalgada ilk pozisyon zaman stopu


def futures_be_trigger(cfg, n_open: int, metrics: Optional[dict] = None) -> float:
    """Yeni pozisyonun başabaş tetiği (fiyat %): ana ayar; Faz 8 açıksa (FUTURES_EXTRA_BE_TRIGGER_PCT > 0) ve pozisyon
    dalga modunda başka pozisyon açıkken açılıyorsa (ek pozisyon, n_open ≥ 1) o değer. Sıcak seride ek pozisyonda
    (girişte metrics["hot_be"], FUTURES_STREAK_HOT_BE_PCT) her durumda o değer. Canlı bot ve backtest ortak."""
    hot = metrics.get("hot_be") if metrics else None
    try:
        own = float(metrics.get("re_be", 0.0)) if metrics else 0.0
        if own > 0:
            return own                   # Başabaştan sonra yeniden giriş: kendi başabaş tetiği
        if hot is not None and float(hot) > 0 and n_open >= 1:
            return float(hot)
    except (TypeError, ValueError):
        pass
    extra = float(getattr(cfg, "futures_extra_be_trigger_pct", 0.0))
    if extra > 0 and n_open >= 1 and int(getattr(cfg, "futures_max_positions", 1)) > 1:
        return extra
    return float(cfg.breakeven_trigger_pct)


def futures_hold_minutes(cfg, n_open: int, breadth: Optional[int]) -> int:
    """Yeni pozisyonun zaman stopu (dk): ana ayar (MAX_HOLD_MINUTES); Faz 9 açıksa dalga modunda başka pozisyon açıkken
    açılan (ek, n_open ≥ 1) pozisyonda FUTURES_EXTRA_HOLD_MINUTES, ilk pozisyonda (n_open = 0) girişteki genişlik ≥
    FUTURES_WAVE_HOLD_BREADTH ise FUTURES_WAVE_HOLD_MINUTES. Canlı bot ve backtest ortak."""
    base = int(cfg.max_hold_minutes)
    if n_open >= 1:
        extra = int(getattr(cfg, "futures_extra_hold_minutes", 0))
        return extra if extra > 0 and int(getattr(cfg, "futures_max_positions", 1)) > 1 else base
    wave = int(getattr(cfg, "futures_wave_hold_minutes", 0))
    if wave > 0 and breadth is not None and int(breadth) >= int(getattr(cfg, "futures_wave_hold_breadth", 8)):
        return wave
    return base


def crash_ratio(metrics) -> float:
    """Çöküş sinyalinin düşüşü / çöküş eşiği (metrics["drop_pct"] / metrics["thr_pct"]; 1 = eşik zar zor geçildi).
    Çöküş dışı sinyal (ek modül) ya da ölçü yoksa NaN."""
    if not metrics or metrics.get("tactic", 1.0) != 1.0:
        return float("nan")
    try:
        drop, thr = float(metrics["drop_pct"]), float(metrics["thr_pct"])
    except (KeyError, TypeError, ValueError):
        return float("nan")
    if not thr > 0 or drop != drop:
        return float("nan")
    return drop / thr


def small_crash_tp_pct(x: float, small_tp: float, tp: float, metrics) -> float:
    """Küçük çöküşte Kâr Al (FUTURES_SMALL_TP_X / FUTURES_SMALL_TP_PCT; rapor 29 araştırması): çöküş sinyalinde düşüş
    (metrics["drop_pct"]) çöküş eşiğinin (metrics["thr_pct"]) x katından azsa, yani eşik zar zor geçildiyse (dönüş de
    genelde küçük olur), Kâr Al small_tp; değilse tp. x ≤ 0 (kapalı), çöküş dışı sinyal ya da ölçü yoksa tp. Canlı bot
    (FuturesBot._open_from_fill) ve backtest (futures_backtest.small_tp_params) ortak."""
    if x <= 0:
        return tp
    r = crash_ratio(metrics)
    return small_tp if r == r and r < x else tp


def extra_deep_factor(x: float, size_pct: float, n_open: int, metrics) -> float:
    """Derin ek pozisyon (FUTURES_EXTRA_DEEP_X / FUTURES_EXTRA_DEEP_SIZE_PCT; rapor 31 araştırması): dalga modunda başka
    pozisyon açıkken (n_open ≥ 1) gelen çöküş sinyalinin düşüşü çöküş eşiğinin x katı ya da fazlasıysa boy çarpanı
    size_pct / 100 (boştaki teminatla sınırlı); değilse 1. x ≤ 0 (kapalı), ilk pozisyon, çöküş dışı sinyal ya da ölçü yoksa
    1. Canlı bot (FuturesBot._entry_margin) ve backtest (futures_backtest.simulate_slots) ortak."""
    if x <= 0 or n_open < 1:
        return 1.0
    r = crash_ratio(metrics)
    return size_pct / 100 if r == r and r >= x else 1.0


def extra_depth_skip(x: float, n_open: int, metrics) -> bool:
    """Ek pozisyonda küçük çöküş (FUTURES_EXTRA_MIN_X; rapor 30 araştırması): dalga modunda başka pozisyon açıkken
    (n_open ≥ 1) gelen çöküş sinyalinin düşüşü çöküş eşiğinin x katından azsa True (girilmez; yuva daha derin çöküşe
    kalır). x ≤ 0 (kapalı), ilk pozisyon, çöküş dışı sinyal ya da ölçü yoksa False. Canlı bot (FuturesBot._scan_and_enter)
    ve backtest (futures_backtest.simulate_slots) ortak."""
    if x <= 0 or n_open < 1:
        return False
    r = crash_ratio(metrics)
    return r == r and r < x


def futures_streak_on(cfg) -> bool:
    """Seri kuralının bir parçası açık mı (FUTURES_STREAK_*: soğuk / sıcak boy, sıcak derin ek, sıcakta fren, sıcakta ek
    pozisyonun başabaş tetiği)."""
    return (float(getattr(cfg, "futures_streak_cold_size_pct", 100.0)) < 100
            or float(getattr(cfg, "futures_streak_hot_size_pct", 100.0)) > 100
            or float(getattr(cfg, "futures_streak_hot_deep_size_pct", 100.0)) > 100
            or float(getattr(cfg, "futures_streak_hot_deep_tp_pct", 0.0)) > 0
            or bool(getattr(cfg, "futures_streak_hot_brake", False))
            or float(getattr(cfg, "futures_streak_hot_be_pct", 0.0)) > 0)


def futures_tp_pct(cfg, metrics) -> float:
    """Yeni pozisyonun Kâr Al'ı (fiyat %): TAKE_PROFIT_PCT; sıcak seride derin ek pozisyonda (girişte
    metrics["hot_deep_tp"], FUTURES_STREAK_HOT_DEEP_TP_PCT) o Kâr Al; küçük çöküşte (FUTURES_SMALL_TP_X açıksa) her
    durumda FUTURES_SMALL_TP_PCT (bkz. small_crash_tp_pct; backtest: simulate_slots aynı sırayla). Başabaştan sonra
    yeniden girişte (metrics["re_tp"]) her durumda o Kâr Al."""
    base = float(cfg.take_profit_pct)
    hot = metrics.get("hot_deep_tp") if metrics else None
    try:
        own = float(metrics.get("re_tp", 0.0)) if metrics else 0.0
        if own > 0:
            return own                   # Başabaştan sonra yeniden giriş: kendi Kâr Al'ı (küçük çöküş kuralı yok)
        if hot is not None and float(hot) > 0:
            base = float(hot)
    except (TypeError, ValueError):
        pass
    return small_crash_tp_pct(float(getattr(cfg, "futures_small_tp_x", 0.0) or 0.0),
                              float(getattr(cfg, "futures_small_tp_pct", 5.0)), base, metrics)


# Başabaştan sonra yeniden giriş (FUTURES_BE_REENTRY_X; rapor 40 araştırması, 29 Kasım): ek pozisyon başabaş stopuyla
# kapanınca aynı coine hemen yeniden girilen pozisyonun çıkışları (canlı bot ve backtest ortak)
BE_REENTRY_TP_PCT = 5.0       # Kâr Al (fiyat %)
BE_REENTRY_SL_PCT = 5.0       # Zarar kes (fiyat %)
BE_REENTRY_HOLD_MIN = 120     # Zaman stopu (dk)
BE_REENTRY_BE_PCT = 2.0       # Kendi başabaş tetiği (fiyat %)
BE_REENTRY_FLOOR_PCT = 0.5    # Başabaşta stopun taşındığı yer (girişin üstünde, fiyat %)
# Pozisyona girişte yazılan, sinyale değil girişe ait notlar: yeniden girişte sinyalin ölçüleri bunlar atılarak kopyalanır
BE_REENTRY_DROP_KEYS = frozenset((
    "size_pct", "size_kind", "support_size_pct", "support_dist", "support_days", "streak_size_pct", "streak_n",
    "streak_avg", "slip_pct", "rounded_up", "recent_size_pct", "recent_min_pct", "quality_size_pct", "quality_cut_pct",
    "lag_ms", "hot_deep_tp", "hot_deep_size_pct", "hot_brake", "hot_be", "guard_size_pct", "guard_loss_pct",
    "fall7_size_pct", "fall7_exempt", "depth_cap", "depth_bid", "depth_ask", "deep_size_pct", "deep_ratio",
    "dd_size_pct", "dd_pct", "cushion_x", "cushion_size_pct", "brake_size_pct", "brake_pct", "bounce_size_pct",
    "bounce_calm", "bear_size_pct", "bear_days", "basis_size_pct", "be_trigger", "be_floor", "tp_pct", "sl_pct",
    "hold_min", "extra", "be_re", "re_tp", "re_sl", "re_hold", "re_be", "re_floor", "re_size_pct", "reentry",
    "depth_deep_pct"))


def be_reentry_ok(x: float, was_extra: bool, metrics, reentered: bool) -> bool:
    """Başabaşla kapanan pozisyondan sonra aynı coine yeniden girilir mi (FUTURES_BE_REENTRY_X): kural açık, pozisyon
    ek pozisyondu (başka pozisyon açıkken açılmıştı), kendisi bir yeniden giriş değildi ve çöküşün düşüşü eşiğin X katı ve
    üstündeydi. Dalgada başka pozisyonun hâlâ açık olması ayrıca bakılır. Canlı bot ve backtest ortak."""
    if x <= 0 or not was_extra or reentered:
        return False
    r = crash_ratio(metrics)
    return r == r and r >= x


def be_reentry_metrics(metrics, size_pct: float) -> dict:
    """Yeniden giriş sinyalinin ölçüleri: kapanan pozisyonun sinyal ölçüleri (girişe ait notlar atılır) + yeniden giriş
    işaretleri ve çıkışları (Kâr Al / zarar kes / zaman stopu / başabaş; bkz. BE_REENTRY_*)."""
    out = {k: v for k, v in (metrics or {}).items() if k not in BE_REENTRY_DROP_KEYS}
    out.update(be_re=1.0, re_tp=BE_REENTRY_TP_PCT, re_sl=BE_REENTRY_SL_PCT, re_hold=float(BE_REENTRY_HOLD_MIN),
               re_be=BE_REENTRY_BE_PCT, re_floor=BE_REENTRY_FLOOR_PCT)
    if size_pct < 100:
        out["re_size_pct"] = float(size_pct)
    return out


def futures_slot_share(cfg, n_open: int) -> float:
    """Yeni pozisyonun teminatı, kullanılabilir bakiyenin (bakiye × FUTURES_MARGIN_USAGE_PCT) kaçta kaçı: tek
    pozisyonda 1; dalga modunda ağırlıklar 1 (ilk pozisyon, açık pozisyon yokken) ve x = FUTURES_EXTRA_SIZE_PCT / 100
    (ek pozisyonlar), toplam 1 + (N - 1)·x'e bölünür. x = 1 (varsayılan) → her biri 1/N (Faz 5)."""
    slots = max(1, int(getattr(cfg, "futures_max_positions", 1)))
    if slots <= 1:
        return 1.0
    x = max(0.0, min(1.0, float(getattr(cfg, "futures_extra_size_pct", 100.0)) / 100))
    total = 1 + (slots - 1) * x
    return (1.0 if n_open <= 0 else x) / total


# Düşüşte küçültme (Kasım 2026, rapor 24 araştırması; varsayılan kapalı):
#   FUTURES_DD_SCALE_PCT = botun sermayesi (başlangıç + gerçekleşen K/Z) ulaştığı en yüksek seviyenin bu kadar % (ya da
#       daha fazla) altındayken yeni pozisyonlar FUTURES_DD_SCALE_SIZE_PCT büyüklükte açılır; sermaye eşiğin üstüne
#       dönünce yine tam boy. 0 = kapalı. Kaldıraç, zarar kes ve diğer çıkışlar değişmez; yalnızca teminat küçülür.
#       Zirve yalnızca kapanan işlemlerle güncellenir (açık pozisyonun anlık K/Z'si sayılmaz); /sermayeekle ile eklenen
#       para zirveye de eklenir (yatırılan para düşüşü gizlemez). Canlı bot zirveyi durum dosyasında saklar.
#   Test (2020-2026, 1 dk, rapor 24 ayarları 10x, 28.99 USDT; her ayın 1'inde başlayan 71 hesabın ilk 12 ayı): %30 / %60
#       ortanca 12 ay getirisini +%10.271'den +%9.976'ya indirdi; %90'ı aşan düşüş yaşayan hesap 49 → 0, bakiyesi 5 USDT
#       altına inen 21 → 0, en kötü yıl içi düşüş %98 → %85, kayma 4 katında hesap ayakta (kapalıyken 2021'de eridi).
#       Kötümser stop dolumunda (fitilin ortası) yine 1-2 USDT'ye iniyor. Ayrıntı: README "Düşüşte küçültme".
_ABL_ONES = ("dan", "den", "den", "ten", "ten", "ten", "dan", "den", "den", "dan")
_ABL_TENS = ("", "dan", "den", "dan", "tan", "den", "tan", "ten", "den", "dan")


def tr_from(n: int) -> str:
    """Sayıya Türkçe ayrılma eki (okunuşa göre -den / -dan / -ten / -tan): 2'den, 5'ten, 6'dan, 10'dan, 40'tan, 100'den."""
    n = int(n)
    m = abs(n)
    if m % 10 or m == 0:
        suffix = _ABL_ONES[m % 10]
    elif m % 100:
        suffix = _ABL_TENS[(m // 10) % 10]
    else:
        suffix = "dan" if m % 1_000_000 == 0 else "den"      # milyon / yüz, bin
    return f"{n}'{suffix}"


def tr_from_num(x: float) -> str:
    """tr_from'un ondalıklı sayılar için hâli; ek okunuşun son kelimesine uyar: 2 → "2'den", 2.4 → "2.4'ten",
    0.1 → "0.1'den", 2.25 → "2.25'ten"."""
    text = f"{float(x):g}"
    if "." not in text or "e" in text:
        return tr_from(int(round(float(x))))
    return f"{text}'{tr_from(int(text.split('.')[1])).split(chr(39))[1]}"


def dd_scale_factor(threshold_pct: float, size_pct: float, capital: float, peak: float) -> float:
    """Düşüşte küçültme çarpanı (canlı bot ve backtest aynı kural): sermaye zirvenin threshold_pct (%) ya da daha
    fazla altındaysa size_pct / 100, değilse 1. threshold_pct ≤ 0 (kapalı) ya da zirve bilinmiyorsa 1."""
    if threshold_pct <= 0 or peak <= 0:
        return 1.0
    return size_pct / 100 if (1 - capital / peak) * 100 >= threshold_pct - 1e-9 else 1.0


# 24 saat freni (rapor 22 araştırması, 23 Kasım; varsayılan kapalı):
#   FUTURES_DAY_BRAKE_PCT = botun sermayesi (başlangıç + gerçekleşen K/Z) son 24 saatteki en yüksek değerinin bu kadar %
#       (ya da daha fazla) altındayken yeni pozisyonlar FUTURES_DAY_BRAKE_SIZE_PCT büyüklükte açılır (0 = kapalı).
#       Düşüşte küçültmenin (tüm zamanların zirvesi) hızlı akrabası: aynı gün art arda gelen zararları (çöküş dalgası
#       derinleşirken) küçük boyla karşılar, sermaye son 24 saatin zirvesine yaklaşınca ya da 24 saat geçince kendiliğinden
#       tam boya döner. Yalnızca kapanan işlemler sayılır; ikisi birden açıksa çarpanlar çarpılır. Kaldıraç ve çıkışlar
#       değişmez. Kazancı tek başına değil, daha yüksek kaldıraçla birlikte verir (aynı düşüşte daha çok kâr).
#   Test (4.000 USDT, rapor 22 ayarı, 10 çekiliş, her ayın 1'inde başlayan 71 hesap; 12 ay ortanca / %60'ı aşan düşüş /
#       kill-switch): 6x frensiz +%1.426 / 8 / 0; 8x + %10 / %50 +%1.841 / 12 / 0; 7x + %10 / %50 +%1.605 / 2 / 0.
#       Canlı giriş dolumu +%0.084 iken 6x +%866 / 24 / 4, 8x + fren +%918 / 18 / 6. Ayrıntı: README "Rapor 22".
DAY_BRAKE_HOURS = 24


def window_peak(marks: Sequence[Tuple[float, float]], now: float, span: float, current: float) -> float:
    """Son `span` süresinin gerçekleşen sermaye zirvesi (canlı bot ve backtest aynı kural; zaman birimi marks ile aynı:
    canlıda saniye, backtestte ms). marks = [(zaman, sermaye)] zamana göre sıralı kapanış kayıtları: penceredeki kayıtlar,
    pencereden önceki son kayıt (pencere başındaki sermaye) ve şimdiki sermaye."""
    start = now - span
    peak = current
    for t, cap in reversed(marks):
        peak = max(peak, cap)
        if t < start:
            break
    return peak


def hot_brake_relief_ok(max_pct: float, capital: float, peak24: float) -> bool:
    """Sıcak seride fren muafiyeti (FUTURES_STREAK_HOT_BRAKE) bu düşüşte geçerli mi (FUTURES_STREAK_HOT_BRAKE_MAX_PCT;
    rapor 47 araştırması): sınır kapalıysa (≤ 0) ya da sermaye son 24 saatin zirvesinin max_pct'den az altındaysa True.
    Daha derin düşüşte sıcak seride de ek pozisyonlara 24 saat freni uygulanır. Canlı bot ve backtest ortak."""
    if max_pct <= 0 or peak24 <= 0:
        return True
    return (1 - capital / peak24) * 100 < max_pct


def futures_brake_factor(cfg, capital: float, peak24: float) -> float:
    """24 saat freni çarpanı: dd_scale_factor, FUTURES_DAY_BRAKE_PCT / FUTURES_DAY_BRAKE_SIZE_PCT ve son 24 saatin
    zirvesiyle."""
    return dd_scale_factor(float(getattr(cfg, "futures_day_brake_pct", 0.0) or 0.0),
                           float(getattr(cfg, "futures_day_brake_size_pct", 50.0)), capital, peak24)


# Derinliğe göre boy (Kasım 2026, likidite araştırması; varsayılan kapalı; README "Likidite tavanı"):
#   FUTURES_DEPTH_CAP_PCT = pozisyon tutarı, girişten hemen önce emir defterinde fiyatın ±%1 içindeki alış ve satış
#       emirlerinden küçük olanın bu yüzdesiyle sınırlı (0 = kapalı). Aynı anda birden çok coin sinyal verdiğinde,
#       pozisyon bu sınıra takılıyorsa sıra kapasitesi büyük olan coine geçer (takılmıyorsa eski sıra). Pozisyon 1.000
#       USDT'nin altındaysa defter okunmaz (gecikme eklenmez). Ölçülen derinlikle (2023-2026) şimdiki boyutlama hesap
#       büyüyünce kayma yüzünden eriyor; %10 + öncelik 1 milyon USDT'lik hesapta +1,06 milyon (yıllık ~275 bin).
#   FUTURES_BACKTEST_DEPTH = backtestte büyük pozisyonların emir defteri kayması (2023'ten itibaren Binance'in ölçülen
#       derinliği, öncesi hacimden tahmin; ilk çalıştırmada ~1 GB indirilir). false = eski hesap (kayma büyüklükten bağımsız).
#   FUTURES_DEPTH_CAP_DEEP_PCT = derin çöküşte derinlik sınırı (rapor 42 araştırması, 29 Kasım; 0 = kapalı):
#       çöküşün düşüşü eşiğin FUTURES_DEPTH_DEEP_X katı ve üstündeyse pozisyon ±%1 içindeki küçük tarafın bu yüzdesiyle
#       sınırlı (diğer sinyallerde FUTURES_DEPTH_CAP_PCT). Derin çöküşün işlem başı kazancı büyük, daha çok kaymayı göze
#       almaya değer. Kapasite önceliği (aynı taramadaki sinyallerin sırası) ana yüzdeyle karar verir. Ayrıntı README
#       "Rapor 42".
def depth_cap_pct_for(base_pct: float, deep_pct: float, deep_x: float, metrics) -> float:
    """Sinyalin derinlik sınırı yüzdesi (FUTURES_DEPTH_CAP_PCT / _DEEP_PCT / FUTURES_DEPTH_DEEP_X): derinliğe göre boy
    kapalıysa 0; derin çöküş kuralı açıkken çöküşün düşüşü eşiğin deep_x katı ve üstündeyse deep_pct, yoksa ana yüzde
    (ek modül sinyalinde oran yok: ana yüzde). Canlı bot ve backtest ortak."""
    if base_pct <= 0:
        return 0.0
    if deep_pct > 0:
        r = crash_ratio(metrics)
        if r == r and r >= deep_x:
            return float(deep_pct)
    return float(base_pct)


def futures_dd_factor(cfg, capital: float, peak: float) -> float:
    """dd_scale_factor, ayarlardaki FUTURES_DD_SCALE_PCT / FUTURES_DD_SCALE_SIZE_PCT ile."""
    return dd_scale_factor(float(getattr(cfg, "futures_dd_scale_pct", 0.0) or 0.0),
                           float(getattr(cfg, "futures_dd_scale_size_pct", 60.0)), capital, peak)


# Sermaye koruması (rapor 26 araştırması, 26 Kasım; varsayılan kapalı):
#   FUTURES_GUARD_PCT = botun sermayesi (başlangıç + gerçekleşen K/Z) bota verilen sermayenin (ilk sermaye +
#       /sermayeekle) bu kadar % (ya da daha fazla) altındayken, yani toplam zarar bu düzeye gelmişken yeni pozisyonlar
#       FUTURES_GUARD_SIZE_PCT büyüklükte açılır (0 = kapalı); zarar eşiğin altına inince tam boy. Kill-switch
#       (MAX_TOTAL_LOSS_PCT) ile aynı ölçü, ondan önce devreye girer: zarardaki hesabı küçük boyla kill-switch'ten uzak
#       tutar. Ölçü zirve değil başlangıç sermayesi olduğu için kârdaki (büyümüş) hesabı hiç etkilemez; düşüşte
#       küçültmeden (FUTURES_DD_SCALE_PCT) farkı bu. Yalnızca kapanan işlemler sayılır; kaldıraç ve çıkışlar değişmez.
def futures_guard_factor(cfg, capital: float, start: float) -> float:
    """Sermaye koruması çarpanı: dd_scale_factor, FUTURES_GUARD_PCT / FUTURES_GUARD_SIZE_PCT ve bota verilen sermayeyle
    (zirve yerine)."""
    return dd_scale_factor(float(getattr(cfg, "futures_guard_pct", 0.0) or 0.0),
                           float(getattr(cfg, "futures_guard_size_pct", 60.0)), capital, start)


# Kâr yastığı (rapor 26 araştırması, 26 Kasım; varsayılan kapalı): sermaye korumasının öbür ucu.
#   FUTURES_CUSHION_X = botun sermayesi bota verilen sermayenin bu katına (ya da üstüne) çıkınca yeni pozisyonlar
#       FUTURES_CUSHION_SIZE_PCT büyüklükte (> 100: daha büyük) açılır; sermaye bu katın altına inince eski boy (0 =
#       kapalı). Kâr, kill-switch'e karşı yastık olduğu için risk yalnızca kârdaki hesapta artar; yine de yastık açıkken
#       pozisyonlar o oranda büyüktür (8x'te %112.5 ≈ 9x). Boştaki teminatla sınırlıdır.
def cushion_factor(multiple: float, size_pct: float, capital: float, start: float) -> float:
    """Kâr yastığı çarpanı (canlı bot ve backtest aynı kural): sermaye başlangıcın `multiple` katı ya da üstündeyse
    size_pct / 100, değilse 1. multiple ≤ 0 (kapalı) ya da başlangıç bilinmiyorsa 1."""
    if multiple <= 0 or start <= 0:
        return 1.0
    return size_pct / 100 if capital >= start * multiple - 1e-9 else 1.0


def futures_cushion_factor(cfg, capital: float, start: float) -> float:
    """cushion_factor, ayarlardaki FUTURES_CUSHION_X / FUTURES_CUSHION_SIZE_PCT ile."""
    return cushion_factor(float(getattr(cfg, "futures_cushion_x", 0.0) or 0.0),
                          float(getattr(cfg, "futures_cushion_size_pct", 112.5)), capital, start)


MINUTE_SCAN_BAR_MS = 300_000            # Sinyal mumu (5 dk); dakikalık taramada ara dakikalar bunun kaydırılmışı
MINUTE_SCAN_STEP_MS = 60_000
MINUTE_SCAN_MAX_1M = 1500               # Binance tek istekte en fazla bu kadar 1 dk mum verir


def futures_close_only(cfg) -> bool:
    """Sinyal yalnızca mum KAPANIŞLARINA mı bağlı: sade çöküş taktiği (ek modül, likidasyon şartı, oynaklık eşiği ve
    hacim / dönüş onayı yok). Yalnızca bu durumda kesinleşmemiş bir mumun hacmi / ucu ya da kaydırılmış mumlar sonucu
    değiştiremez (hızlı girişteki sakin coin kuralı ve dakikalık tarama buna dayanır)."""
    return (getattr(cfg, "futures_tactic", "crash") == "crash" and not futures_modules(cfg)
            and not float(getattr(cfg, "futures_crash_z", 0.0) or 0.0)
            and getattr(cfg, "futures_confirm", "close") == "close" and not getattr(cfg, "futures_crash_liq", False))


MINUTE_SCAN_PAD_BARS = 40               # 5 dk mum: hacim ortalaması + pay (strategy.FUT_AVG_BARS + 20)
MINUTE_SCAN_MIN_BARS = 96               # Strateji en az 80 mum ister (strategy.FUT_MIN_BARS); pay ile


def futures_minute_limit(cfg) -> int:
    """Dakikalık taramada ara dakikalar için coin başına istenecek 1 dk mum sayısı: en uzun çöküş / dalga penceresini
    kapsayan kaydırılmış 5 dk mumlar × 5 (+ pay), Binance sınırı 1.500. 4 saatlik pencerede 485: istek ağırlığı 5 dk
    taramayla aynı (2)."""
    hours = [h for h, _p in futures_crash_rules(cfg)] + [h for h, _p in futures_wave_rules(cfg)]
    bars = max(max(hours) * 12 + MINUTE_SCAN_PAD_BARS, MINUTE_SCAN_MIN_BARS)
    return min(MINUTE_SCAN_MAX_1M, bars * 5 + 5)


def futures_scan_shifts(cfg) -> Tuple[int, ...]:
    """Dakikalık taramada (FUTURES_MINUTE_SCAN) 5 dk mum kapanışları DIŞINDA taranan dakikalar, ms olarak mum içi
    kayma: (60000, 120000, 180000, 240000). Kapalıysa ya da bu ayarla desteklenmiyorsa (). Destek şartları: sinyal
    yalnızca kapanışlara bağlı (futures_close_only), piyasa emriyle giriş ve en uzun çöküş penceresi 1.500 adet 1 dk
    muma sığıyor (≈ 24 saat). Canlı bot ve backtest aynı listeyi kullanır."""
    if not getattr(cfg, "futures_minute_scan", False) or not futures_close_only(cfg):
        return ()
    if getattr(cfg, "futures_entry_order", "market") != "market":
        return ()
    hours = [h for h, _p in futures_crash_rules(cfg)] + [h for h, _p in futures_wave_rules(cfg)]
    if (max(hours) * 12 + 1) * 5 + 5 > MINUTE_SCAN_MAX_1M:
        return ()
    return tuple(range(MINUTE_SCAN_STEP_MS, MINUTE_SCAN_BAR_MS, MINUTE_SCAN_STEP_MS))


def futures_snapshot_on(cfg) -> bool:
    """Anlık tarama (FUTURES_SNAPSHOT_SCAN) bu ayarlarla çalışır mı: hızlı giriş açık, sinyal yalnızca kapanışlara bağlı
    (futures_close_only: az önce kapanan mumun kapanışı yerine o andaki son işlem fiyatı kullanılabilir) ve piyasa
    emriyle giriş. Değilse bot hızlı girişin olağan yolunu (mumların kesinleşmesini bekleme) kullanır."""
    return (bool(getattr(cfg, "futures_snapshot_scan", False)) and bool(getattr(cfg, "futures_fast_entry", False))
            and futures_close_only(cfg) and getattr(cfg, "futures_entry_order", "market") == "market")


def futures_modules(cfg) -> Tuple[str, ...]:
    """Çöküş taktiğinde açık olan ek giriş modülleri (öncelik sırasıyla): funding, pump, pullback, breakout, bb."""
    if getattr(cfg, "futures_tactic", "crash") != "crash":
        return ()
    out = []
    if getattr(cfg, "futures_funding", False) and futures_funding_rules(cfg):
        out.append("funding")
    if futures_pump_rules(cfg):
        out.append("pump")
    if getattr(cfg, "futures_pullback", False):
        out.append("pullback")
    if getattr(cfg, "futures_breakout", False):
        out.append("breakout")
    if getattr(cfg, "futures_bb", "off") != "off":
        out.append("bb")
    return tuple(out)


def futures_liq_distance_pct(leverage: float, mmr_pct: float) -> float:
    """Yalıtılmış (isolated) teminatta likidasyona kalan yaklaşık FİYAT hareketi (%): 100/kaldıraç - bakım oranı.
    10x → ~%9.5, 20x → ~%4.5."""
    return 100.0 / max(1.0, leverage) - mmr_pct


def intraday_tactic_list(cfg) -> Tuple[str, ...]:
    """INTRADAY_TACTIC → ("vwap", "rsi2"): küçük harf, tekrarsız, yazıldığı sırayla (ilk sinyal veren alınır)."""
    out: List[str] = []
    for raw in (getattr(cfg, "intraday_tactic", "") or "").replace(",", " ").split():
        name = raw.strip().lower()
        if name and name not in out:
            out.append(name)
    return tuple(out)


def rotation_hold_count(cfg) -> int:
    """Rotasyonda aynı anda en fazla kaç coin tutulur: ROTATION_TOP_N; ROTATION_COINS verildiyse listedeki coin
    sayısından fazla olamaz (yalnızca BTC varken TOP_N=3, sermayenin üçte ikisini hep boşta bekletirdi)."""
    coins = rotation_coin_list(cfg)
    return min(cfg.rotation_top_n, len(coins)) if coins else cfg.rotation_top_n


def fee_from_coin(cfg) -> bool:
    """Alış komisyonu alınan coinden mi kesilir? BNB_FEES=true ise BNB'den ödenir: coin miktarı azalmaz, satışta LOT
    adımı yüzünden toz kalmaz; toz sınırı (MAX_DUST_PCT) gerekmez, küçük sermayeyle BTC / ETH de alınabilir."""
    return not getattr(cfg, "bnb_fees", False)


def divergence_trading(cfg) -> bool:
    """RSI_DIV_TRADE ana stratejinin yanında çalışıyor mu? (Rotasyonda ve rsi_divergence'ın kendisinde çalışmaz.)"""
    return (getattr(cfg, "rsi_div_trade", "off") != "off" and not is_rotation(cfg.strategy)
            and cfg.strategy != "rsi_divergence")


def strategy_family(strategy: str) -> str:
    """Aynı çıkış mantığını ve mum aralığını paylaşan strateji grubu: 'short' (5 dk), 'intraday' (5 dk, en büyük
    coinler, küçük hedef), 'swing' (1 saat, günler), 'mr' (1 saat, ortalamaya dönüş / RSI uyumsuzluğu), 'rotation'
    (günlük), 'futures' (vadeli işlemler, 5 dk, kaldıraçlı long / short)."""
    if is_futures(strategy):
        return "futures"
    if is_rotation(strategy):
        return "rotation"
    if is_intraday(strategy):
        return "intraday"
    if is_mean_reversion(strategy):
        return "mr"
    return "swing" if is_long_horizon(strategy) else "short"


def _env_str(name: str, default: str = "") -> str:
    value = os.getenv(name)
    return default if value is None else value.strip()


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw.strip().replace(",", "."))
    except ValueError as exc:
        raise ConfigError(f"{name} sayısal bir değer olmalı (girilen: {raw!r})") from exc


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(float(raw.strip()))
    except ValueError as exc:
        raise ConfigError(f"{name} tam sayı olmalı (girilen: {raw!r})") from exc


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on", "evet", "e"}


def _env_set(name: str) -> FrozenSet[str]:
    raw = _env_str(name)
    return frozenset(x.strip().upper() for x in raw.split(",") if x.strip())


@dataclass(frozen=True)
class Config:
    # --- API bilgileri ---
    binance_api_key: str
    binance_api_secret: str
    binance_base_url: str
    telegram_bot_token: str
    telegram_chat_id: str

    # --- Çalışma modu ---
    trading_mode: str  # "paper" (sanal bakiye) veya "live" (gerçek para)
    log_level: str

    # --- Sermaye ve risk ---
    quote_asset: str
    start_capital: float          # Botun yöneteceği sermaye (USDT)
    capital_usage_pct: float      # Sermayenin işleme girilecek yüzdesi
    max_open_positions: int       # Aynı anda en fazla kaç coin (bakiye yetmezse otomatik azalır)
    max_total_loss_pct: float     # Kill-switch: toplam zarar limiti (botun sermayesinin %'si)
    take_profit_pct: float        # Net kâr hedefi (%)
    stop_loss_pct: float          # Net zarar limiti (%)
    trailing_activation_pct: float  # İzleyen stop'un devreye girdiği net kâr (%)
    trailing_floor_pct: float     # İzleyen stop aktifken satış yapılacak net kâr (%)
    trailing_dynamic: bool        # True: taban = max(floor, zirve kârın yarısı)
    fee_rate: float               # İşlem başına komisyon oranı (0.001 = %0.1)
    max_hold_minutes: int         # 0 = kapalı. >0 ise bu süre dolunca pozisyon kapatılır
    min_notional_safety: float    # Stop-loss seviyesinde bile min. emir tutarının bu katı kalmalı
    max_dust_pct: float           # LOT adımı yüzünden satılamayacak "toz" kaybının üst sınırı (%)
    symbol_cooldown_minutes: int  # Bir coinden çıktıktan sonra tekrar girmeden önce bekleme

    # --- Zamanlama ---
    scan_interval_sec: int        # Piyasa tarama aralığı
    position_check_sec: int       # Açık pozisyon fiyat kontrol aralığı
    status_report_minutes: int    # Telegram durum raporu aralığı (0 = kapalı)

    # --- Strateji (düşüş sonrası toparlanma) ---
    min_quote_volume_24h: float
    min_24h_drop_pct: float
    max_24h_drop_pct: float
    min_24h_range_pct: float
    max_candidates: int
    kline_interval: str
    min_dip_pct: float
    min_retrace: float
    max_retrace: float
    rsi_period: int
    rsi_oversold: float
    rsi_entry_min: float
    rsi_entry_max: float
    min_volume_ratio: float
    btc_filter: bool
    btc_max_1h_drop_pct: float
    excluded_assets: FrozenSet[str]

    # ================= Ek özellikler (varsayılanlı) =================
    # 1) Binance'te yedek zarar-kes emri (bot ulaşılamazsa devreye girer)
    backup_stop_enabled: bool = True
    backup_stop_pct: float = 12.0          # Net zarar % (bot normalde STOP_LOSS_PCT'de kendisi satar)
    backup_stop_limit_gap_pct: float = 1.0  # STOP_LOSS_LIMIT gerekiyorsa limit fiyatın stop altındaki payı
    # 4) Başabaş koruması (isteğe bağlı)
    breakeven_enabled: bool = True
    breakeven_trigger_pct: float = 5.0     # Net kâr bu seviyeyi görünce koruma başlar
    breakeven_floor_pct: float = 0.3       # Sonra net kâr bu seviyeye inerse satılır
    # 5) BTC çökerken açık pozisyonlardan erken çıkış (isteğe bağlı)
    btc_crash_exit: bool = False
    btc_crash_drop_pct: float = 2.0        # BTC son X dakikadaki zirvesinden bu kadar düşerse
    btc_crash_window_min: int = 15
    # 6) Anlık fiyat akışı (WebSocket)
    use_websocket: bool = True
    binance_ws_url: str = "wss://stream.binance.com:9443/ws"
    ws_position_check_sec: float = 1.0     # Akış canlıyken pozisyon kontrol aralığı
    # 12) Kesinti uyarısı
    outage_alert_sec: int = 120            # Döngü bu kadar saniye durursa "bot çalışmadı" uyarısı
    # 13) İnternet kesintisi
    wait_for_network: bool = True          # Açılışta internet yoksa kapanmak yerine bekle
    telegram_queue_max: int = 300          # Gönderilemeyen mesaj kuyruğu üst sınırı
    # 16-20) Telegram komutları
    telegram_commands: bool = True
    command_pin: str = ""                  # Doluysa riskli komut onayı "/evet PIN" ister
    show_try: bool = True                  # Bakiyeyi TL karşılığıyla da göster
    # 21) Günlük / haftalık rapor
    daily_report_time: str = "23:55"       # "" = kapalı
    weekly_report: bool = True             # Pazar günü haftalık özet
    # 24) Sessiz saatler ("23:00-08:00", boş = kapalı)
    quiet_hours: str = ""
    # 28) Spread filtresi
    max_spread_pct: float = 0.3
    slippage_warn_pct: float = 0.5
    # 29) Tehlikeli coin filtresi
    delist_filter: bool = True
    min_listing_days: int = 14
    pump_filter_pct: float = 50.0          # Son PUMP_LOOKBACK_DAYS günde bu kadar yükselmişse ele
    pump_lookback_days: int = 3
    # 30) Sinyal kalitesi
    min_signal_score: float = 0.0          # 0 = kapalı
    # Hedef alanı: düşüş öncesi zirveye kalan alan ≥ Kâr Al için gereken hareket × bu oran (0 = kapalı)
    min_room_ratio: float = 0.0
    # Giriş stratejisi: rebound (düşenlerde dip) | trend (yükselen trendde geri çekilme) | breakout (kırılım)
    strategy: str = "rebound"
    min_24h_gain_pct: float = 2.0          # trend / breakout: son 24 saatte en az bu kadar yükselmiş
    max_24h_gain_pct: float = 25.0         # ...ama bundan fazla değil (aşırı pompalanmış coinler hariç)
    trend_pullback_min_pct: float = 1.0    # trend: zirveden geri çekilme en az
    trend_pullback_max_pct: float = 5.0    # trend: ...en fazla (daha derini trend bozulması sayılır)
    breakout_lookback_bars: int = 48       # breakout: kırılacak zirvenin bakıldığı mum sayısı (48 × 5 dk = 4 saat)
    breakout_volume_ratio: float = 2.0     # breakout: kırılım mumunun hacmi ortalamanın en az bu katı
    # Uzun vadeli stratejiler (1 saatlik mumlar, 1-5 gün)
    swing_lookback_hours: int = 72         # swing: kırılacak zirvenin bakıldığı süre / swing_pullback: zirve penceresi
    swing_volume_ratio: float = 1.5        # swing: kırılım mumunun hacmi son 24 saatin ortalamasının en az bu katı
    swing_pullback_min_pct: float = 4.0    # swing_pullback: zirveden geri çekilme en az
    swing_pullback_max_pct: float = 12.0   # swing_pullback: ...en fazla
    # Haftalık momentum rotasyonu (STRATEGY=rotation; günlük mumlar)
    rotation_top_n: int = 3                # Aynı anda tutulacak en güçlü coin sayısı (bakiye yetmezse azalır)
    rotation_lookback_days: int = 28       # Momentum: son kaç günün getirisine göre sıralanır
    rotation_days: int = 7                 # Kaç günde bir yeniden dengelenir
    rotation_btc_ma_days: int = 50         # BTC bu günlük ortalamanın altına inince her şey satılıp USDT'de beklenir (0 = kapalı)
    rotation_universe: int = 30            # Sıralamaya giren en hacimli coin sayısı
    rotation_coins: str = ""               # Yalnızca bu coinler (ör. "BTC,ETH": büyük coin trendi); boş = en hacimliler
    # Ortalamaya dönüş (STRATEGY=mean_revert; 1 saatlik mumlar)
    mr_band_std: float = 2.0               # Kapanış 20 saatlik ortalamanın en az bu kadar standart sapma altında olmalı
    mr_universe: int = 20                  # Yalnızca en hacimli bu kadar coin (büyük, likit coinler)
    # Gün içi al-sat (STRATEGY=intraday; 5 dk mumlar, yalnızca en büyük coinler)
    intraday_coins: str = DEFAULT_INTRADAY_COINS   # Boş = en hacimli INTRADAY_UNIVERSE coin
    intraday_universe: int = 10            # INTRADAY_COINS boşken taranacak en hacimli coin sayısı
    intraday_tactic: str = "vwap"          # Giriş taktiği (bkz. INTRADAY_TACTICS); virgülle birden çok
    intraday_band_std: float = 2.0         # vwap / bollinger: kaç standart sapma altı aşırı satım sayılır
    intraday_rsi2_max: float = 10.0        # rsi2: RSI(2) bunun altına inince
    intraday_orb_minutes: int = 60         # orb: gün başından (UTC 00:00) itibaren açılış aralığının süresi
    intraday_breakout_bars: int = 48       # donchian: kırılacak zirvenin bakıldığı mum sayısı (48 × 5 dk = 4 saat)
    intraday_volume_ratio: float = 1.5     # orb / squeeze / donchian: kırılım mumunun hacmi ortalamanın en az katı
    intraday_trend_filter: bool = True     # Yalnızca 5 dk EMA50 > EMA200 ve fiyat EMA200 üstündeyken al
    intraday_min_atr_pct: float = 0.1      # 5 dk ATR / fiyat (%) bundan düşükse alma (hedefe gidemeyecek kadar durgun)
    # Vadeli işlem scalping (STRATEGY=futures; Binance USDⓈ-M, 5 dk mumlar, kaldıraçlı long / short, isolated)
    futures_coins: str = DEFAULT_FUTURES_COINS   # İşlem yapılacak vadeli coinler (USDT pariteleri)
    futures_tactic: str = "crash"          # crash (çöküş dönüşü) | liq4 (4'lü onay, ilk sürüm)
    futures_crash_hours: int = 4           # crash: düşüşün ölçüldüğü süre (saat)
    futures_crash_drop_pct: float = 10.0   # crash: bu sürede en az bu kadar (%) düşmüş olmalı
    futures_crash_liq: bool = False        # crash: çöküş mumunda likidasyon dalgası da şart (daha az ama daha isabetli)
    # Dinamik çöküş (Kasım 2026; hepsi varsayılan kapalı, ana kural yukarıdaki iki ayardır):
    # FUTURES_CRASH_EXTRA: ana kurala VEYA ile eklenen pencereler "saat:%" (ör. "1:5,12:15" = son 1 saatte %5 ya da
    # son 12 saatte %15 düşüş de yeter; ana kural 4:10 ile mikro / standart / makro çöküş)
    futures_crash_extra: str = ""
    # FUTURES_CRASH_Z > 0: sabit yüzdeler yerine oynaklık eşiği. Her pencerede düşüş, coinin o süredeki olağan
    # hareketinin (pencereden önceki 24 saatin 5 dk getirilerinin standart sapması × √mum sayısı) en az Z katı olmalı
    # (ör. 3 = "son 4 saatte 3 standart sapma düştüyse"); yine de en az FUTURES_CRASH_Z_MIN_PCT (%) düşüş aranır.
    futures_crash_z: float = 0.0
    futures_crash_z_min_pct: float = 3.0
    # Teyit / izleme modu (bkz. FUTURES_CONFIRMS): çöküş görülünce FUTURES_CONFIRM_BARS mum (12 × 5 dk = 1 saat)
    # boyunca teyit beklenir; hacim zirvesi = mum hacmi önceki 20 mumun ortalamasının FUTURES_CONFIRM_VOLUME_RATIO katı
    futures_confirm: str = "close"
    futures_confirm_bars: int = 12
    futures_confirm_volume_ratio: float = 3.0
    # Ek giriş modülleri (Faz 3, bkz. FUTURES_BB_MODES üstündeki açıklama; hepsi varsayılan kapalı)
    futures_pump_rules: str = ""           # Pompa dönüşü SHORT, "saat:%" yükseliş (ör. 1:6,4:10,12:15); boş = kapalı
    futures_bb: str = "off"                # Bollinger + RSI: off | both | long | short
    futures_bb_std: float = 2.0            # Bant genişliği (standart sapma; 20 mumluk ortalama)
    futures_bb_rsi_low: float = 25.0       # Long: RSI(14) bunun altında
    futures_bb_rsi_high: float = 75.0      # Short: RSI(14) bunun üstünde
    futures_breakout: bool = False         # Hacimli kırılım LONG
    futures_breakout_volume_ratio: float = 3.0
    futures_breakout_hours: int = 4
    # Faz 4 (bkz. FUTURES_ENTRY_ORDERS üstündeki açıklama; hepsi varsayılan kapalı)
    futures_funding: bool = False          # Fonlama sıkışması LONG
    futures_funding_rate_pct: float = -0.10   # Son ödenen fonlama (8 saate oranlanmış, %) bu değer veya altında
    futures_funding_rules: str = "1:5"     # ...ve bu çöküşlerden biri ("saat:%"; 1:5 = son 1 saatte %5)
    futures_pullback: bool = False         # Trend içi düzeltme LONG
    futures_pullback_rsi: float = 25.0     # 5 dk RSI(14) bunun altında
    futures_pullback_ema: int = 200        # ...ve son 1 saatlik kapanış 1 saatlik EMA(bu)'nun üstünde
    futures_entry_order: str = "market"    # market | limit (maker; bkz. FUTURES_ENTRY_ORDERS)
    futures_limit_offset_pct: float = 0.05   # limit: alışta bid'in, satışta ask'ın bu kadar (%) gerisine
    futures_limit_ttl_min: int = 3         # limit: bu kadar dakikada dolmazsa iptal
    # Dalga modu (bkz. FUTURES_MAX_POSITIONS_LIMIT üstündeki açıklama; varsayılanlar = kapalı, eskisi gibi)
    futures_max_positions: int = 1         # Aynı anda en fazla pozisyon (her biri bakiyenin 1/N'i teminat)
    futures_extra_breadth: int = 8         # 2. ve sonraki pozisyon: son 1 saatte %3+ düşen coin sayısı en az bu kadar
    futures_isolated_size_pct: float = 100.0   # Yalnız çöküşte (genişlik < FUTURES_ISOLATED_BREADTH) pozisyon büyüklüğü %
    futures_isolated_breadth: int = 2      # Bundan az coin düşüyorsa çöküş "yalnız" sayılır
    # Çöküş sürüyor mu (rapor 14 araştırması): girişten önceki 15 dk'da fiyat FUTURES_RECENT_DROP_PCT'den az düştüyse
    # (çöküş durulmuş) pozisyon büyüklüğü FUTURES_RECENT_SIZE_PCT (%; 100 = kapalı, eskisi gibi)
    futures_recent_size_pct: float = 100.0
    futures_recent_drop_pct: float = 2.4
    # Vadeli-spot farkı (rapor 17 araştırması, 22 Kasım): girişte vadeli fiyat spotun FUTURES_BASIS_DEEP_PCT (%) değerinden
    # fazla altındaysa (zorla satış izi) pozisyon büyüklüğü FUTURES_BASIS_SIZE_PCT (%; 100 = kapalı, eskisi gibi)
    futures_basis_size_pct: float = 100.0
    futures_basis_deep_pct: float = 0.5
    # Sinyal kalitesi (rapor 18 araştırması, 22 Kasım): yedi ölçülü birleşik puan (strategy.quality_score) sinyallerin en
    # zayıf FUTURES_QUALITY_CUT_PCT yüzdesindeyse pozisyon büyüklüğü FUTURES_QUALITY_SIZE_PCT (%; 100 = kapalı, eskisi gibi)
    futures_quality_size_pct: float = 100.0
    futures_quality_cut_pct: float = 60.0
    # Büyük hesap kuralları (rapor 19 araştırması, 23 Kasım): gerçekleşen bakiye bu tutarı (USDT) aşınca kalite puanı en
    # güçlü %20'lik sinyaller 2 ek pozisyon açabilir, zayıf sinyale son fonlama ≤ 0 ise girilmez (0 = kapalı, eskisi gibi)
    futures_big_account_usdt: float = 0.0
    # En küçük emre yuvarlama (rapor 20 araştırması, 23 Kasım): kalite puanı en güçlü %40'taki sinyal Binance'in en küçük
    # emir tutarının altında kalırsa (küçük hesapta ek pozisyonlar, ETH'de 20 USDT) boşta teminat yetiyorsa o tutarla açılır
    futures_quality_roundup: bool = False
    # Faz 6 (bkz. FUTURES_PHASE6_PRESET üstündeki açıklama; varsayılanlar = kapalı, eskisi gibi)
    futures_extra_size_pct: float = 100.0  # Ek pozisyonların büyüklüğü, ilk pozisyonun %'si (100 = eşit, Faz 5)
    futures_reentry_breadth: int = 0       # Genişlik ≥ bu iken zarar sonrası bekleme atlanır (0 = kapalı)
    futures_wave_rules: str = ""           # Genişlik ≥ FUTURES_WAVE_BREADTH iken ek çöküş pencereleri ("saat:%")
    futures_wave_breadth: int = 12
    # Faz 8: ek pozisyonların başabaş tetiği (fiyat %; 0 = BREAKEVEN_TRIGGER_PCT ile aynı)
    futures_extra_be_trigger_pct: float = 0.0
    # Faz 9: pozisyona göre zaman stopu (dk; 0 = MAX_HOLD_MINUTES): ek pozisyonlar / dalgada (genişlik ≥ eşik) ilk pozisyon
    futures_extra_hold_minutes: int = 0
    futures_wave_hold_minutes: int = 0
    futures_wave_hold_breadth: int = 8
    # Düşüşte küçültme (bkz. dd_scale_factor üstündeki açıklama): sermaye zirvenin %X altındayken pozisyon boyu %Y
    futures_dd_scale_pct: float = 0.0      # Zirveden düşüş eşiği (%; 0 = kapalı)
    futures_dd_scale_size_pct: float = 60.0   # Eşik aşılınca yeni pozisyonların büyüklüğü (%)
    # 24 saat freni (bkz. window_peak üstündeki açıklama): sermaye son 24 saatin zirvesinin %X altındayken boy %Y
    futures_day_brake_pct: float = 0.0     # Son 24 saatin zirvesinden düşüş eşiği (%; 0 = kapalı)
    futures_day_brake_size_pct: float = 50.0  # Eşik aşılınca yeni pozisyonların büyüklüğü (%)
    # Ayı piyasası küçültmesi (strategy.bear_regime): BTC'nin dünkü kapanışı N günlük ortalamasının altındayken boy %X
    futures_bear_size_pct: float = 100.0   # Ayı piyasasında yeni pozisyonların büyüklüğü (%; 100 = kapalı)
    futures_bear_sma_days: int = 100       # Ortalama gün sayısı
    # V dönüşü (strategy.bounce_from_low_pct): fiyat son 15 dk'nın dibinden %X yukarıdaysa durulmuş küçültmesi yok (calm),
    # %Y yukarıdaysa boy %Z (boost)
    futures_bounce_calm_pct: float = 0.0       # 0 = kapalı
    futures_bounce_boost_pct: float = 0.0      # 0 = kapalı
    futures_bounce_boost_size_pct: float = 150.0
    # Küçük çöküşte Kâr Al (bkz. small_crash_tp_pct): çöküş düşüşü eşiğinin X katından azsa Kâr Al fiyat +%Y
    futures_small_tp_x: float = 0.0            # 0 = kapalı
    futures_small_tp_pct: float = 5.0
    # Ek pozisyonda küçük çöküş (bkz. extra_depth_skip): başka pozisyon açıkken düşüşü eşiğin X katından az olana girme
    futures_extra_min_x: float = 0.0           # 0 = kapalı
    # Derin ek pozisyon (bkz. extra_deep_factor): başka pozisyon açıkken düşüşü eşiğin X katı ve üstündeyse boy %Y
    futures_extra_deep_x: float = 0.0          # 0 = kapalı
    futures_extra_deep_size_pct: float = 150.0
    # Düşen bıçak (strategy.fall7_size_factor): coin son 7 günde %X'ten fazla düştüyse boy %Y
    futures_fall7_pct: float = 0.0             # 0 = kapalı
    futures_fall7_size_pct: float = 60.0
    # Sert çöküş muafiyeti: düşüş / eşik oranı X ve üstündeyse düşen bıçak küçültmesi uygulanmaz
    futures_fall7_exempt_x: float = 0.0        # 0 = kapalı
    # Piyasa düşüşü (strategy.fall7_btc_skip): BTC de son 7 günde %X'ten fazla düştüyse bıçak coininde hafif çöküşe girme
    futures_fall7_btc_pct: float = 0.0         # 0 = kapalı
    # BTC haftası genişletmesi (strategy.btc_first_skip): BTC haftası düşüşteyken ilk pozisyon için en az düşüş / eşik
    futures_fall7_btc_first_x: float = 0.0     # 0 = kapalı
    # Seri (strategy.streak_factor): son N kapanan işlemin ortalama neti < soğuk eşik → ek pozisyon boyu %Y; ≥ sıcak eşik →
    # %Z (boy 100 = o taraf kapalı)
    futures_streak_trades: int = 10
    futures_streak_cold_pct: float = -1.0
    futures_streak_cold_size_pct: float = 100.0
    futures_streak_hot_pct: float = 0.8
    futures_streak_hot_size_pct: float = 100.0
    # Sıcak seride derin ek pozisyon (düşüş ≥ eşik × FUTURES_EXTRA_DEEP_X): ek boy %X (100 = kapalı) ve Kâr Al %Y (0 = kapalı);
    # sıcak seride ek pozisyonlara 24 saat freni uygulanmaz (true)
    futures_streak_hot_deep_size_pct: float = 100.0
    futures_streak_hot_deep_tp_pct: float = 0.0
    futures_streak_hot_brake: bool = False
    # Sıcak seride fren muafiyeti yalnız sermaye son 24 saatin zirvesinin bu %'sinden az altındayken (0 = sınır yok)
    futures_streak_hot_brake_max_pct: float = 0.0
    # Sıcak seride ek pozisyonun başabaş tetiği (fiyat %; 0 = kapalı): ek pozisyon dalga dönerken daha geniş alanla izlenir
    futures_streak_hot_be_pct: float = 0.0
    # Başabaştan sonra yeniden giriş: ek pozisyon başabaş stopuyla kapanınca (çöküş düşüşü eşiğin X katı ve üstündeyse,
    # dalgada başka pozisyon açıkken) aynı coine hemen yeniden girilir (0 = kapalı); boyu normal ek pozisyonun %Y'si
    futures_be_reentry_x: float = 0.0
    futures_be_reentry_size_pct: float = 100.0
    # Sermaye koruması (bkz. futures_guard_factor): toplam zarar bota verilen sermayenin %X'i iken pozisyon boyu %Y
    futures_guard_pct: float = 0.0         # Başlangıç sermayesine göre zarar eşiği (%; 0 = kapalı)
    futures_guard_size_pct: float = 60.0   # Eşik aşılınca yeni pozisyonların büyüklüğü (%)
    # Kâr yastığı (bkz. cushion_factor): sermaye bota verilen sermayenin X katına çıkınca pozisyon boyu %Y (> 100)
    futures_cushion_x: float = 0.0         # Kaç kat (0 = kapalı)
    futures_cushion_size_pct: float = 112.5   # Yastık varken yeni pozisyonların büyüklüğü (%)
    # Destek bölgesi (strategy.support_low): fiyat coinin önceki N günlük dibinin en fazla %Z altındayken boy %X
    futures_support_size_pct: float = 100.0  # Destek bölgesinde yeni pozisyonların büyüklüğü (%; 100 = kapalı)
    futures_support_days: int = 30           # Dip için kaç günlük 1 saatlik mumlar
    futures_support_zone_pct: float = 5.0    # Dibin en fazla % kaç altı bölge sayılır
    # Derinliğe göre boy (bkz. futures_dd_factor üstündeki açıklama): ±%1 içindeki küçük tarafın yüzdesi (0 = kapalı)
    futures_depth_cap_pct: float = 0.0
    # Derin çöküşte derinlik sınırı (bkz. depth_cap_pct_for): düşüş ≥ eşik × X olan çöküşte %Y (0 = kapalı)
    futures_depth_cap_deep_pct: float = 0.0
    futures_depth_deep_x: float = 2.0
    futures_backtest_depth: bool = True    # Backtest: büyük pozisyonların emir defteri kayması (ölçülen derinlik)
    futures_leverage: int = 2             # Kaldıraç 1-20; her girişten hemen önce Binance'te ayarlanır
    futures_margin_usage_pct: float = 95.0  # Serbest bakiyenin teminata giden yüzdesi (bileşik; kalan pay komisyon için)
    futures_volume_ratio: float = 2.5      # Hacim onayı: sinyal mumu hacmi önceki 20 mumun ortalamasının en az bu katı
    futures_liq_source: str = "proxy"      # proxy (mumlardan, backtest ile aynı) | feed (canlı akış) | both (ikisi)
    futures_liq_ratio: float = 3.0         # Vekil: zorla satış / alış hacmi önceki 20 mumun ortalamasının en az katı
    futures_liq_min_usdt: float = 100_000.0  # feed / both: son 5 dk'da bu kadar USDT'lik likidasyon
    futures_div_oversold: float = 40.0     # Uyumsuzluk: önceki dipte RSI ≤ bu (tepede ≥ 100 - bu)
    futures_div_rise: float = 3.0          # ...yeni dipte RSI en az bu kadar puan yüksek (tepede düşük)
    futures_btc_trend: bool = True         # İşlem yönü BTC'nin 1 saatlik trendiyle aynı olmalı
    futures_sides: str = "both"            # both | long | short
    futures_tp_order: str = "limit"        # limit: Kâr Al Binance'te bekleyen limit emir (maker komisyon) | market
    futures_taker_fee: float = 0.0005      # Piyasa emri komisyonu (Binance vadeli VIP0: %0.05)
    futures_maker_fee: float = 0.0002      # Limit emir komisyonu (%0.02)
    futures_slippage_pct: float = 0.02     # Test modu / backtest: piyasa emirlerinde kayma (%)
    futures_mmr_pct: float = 0.5           # Bakım teminatı oranı (likidasyon fiyatı tahmini için, %)
    futures_exchange_stop: bool = True     # Girişten hemen sonra Binance'e STOP_MARKET; konamazsa pozisyon kapatılır
    # Hızlı giriş (varsayılan kapalı): tarama 5 dk mum kapanışından 3 yerine 1 sn sonra; mumlar tek dalgada paralel
    # istenir; teminat modu ve kaldıraç evrendeki coinlerde ÖNCEDEN ayarlanıp her taramadan hemen önce doğrulanır
    # (girişte 2 istek eksilir). Strateji kuralları ve pozisyon boyları değişmez. Ayrıntı: README "Canlı giriş gecikmesi".
    futures_fast_entry: bool = False
    futures_minute_scan: bool = False   # Her dakika tarama (ara dakikalarda 1 dk mumlardan kaydırılmış 5 dk mumlar)
    futures_snapshot_scan: bool = False  # Anlık tarama: mum kapanır kapanmaz anlık fiyatla (mumun kesinleşmesi beklenmez)
    # 0 = yalnızca FUTURES_COINS listesi; N = "en hacimli N köklü coin": en az FUTURES_UNIVERSE_MIN_AGE_DAYS gündür
    # listelenen kripto USDT süresiz paritelerinden son FUTURES_UNIVERSE_AVG_DAYS günün ortalama USDT hacmine göre ilk N
    # (stabil coin, endeks, hisse / emtia ve kaldırılması planlanan pariteler hariç; sıralama günde bir yenilenir).
    # Test (2020-2026): yaş filtresi olmadan her N'de hesap eridi; köklü ilk 10-20 kârlı, 40 ve üstü zayıf / zararlı.
    futures_universe: int = 0
    futures_universe_with_list: bool = True     # En hacimli N'e FUTURES_COINS listesi de eklenir (liste ∪ köklü N)
    futures_universe_min_age_days: int = 1095
    futures_universe_avg_days: int = 180
    futures_universe_mode: str = "avg"     # avg | daily (bir önceki UTC gününün hacmi, her gün yenilenir)
    # İzleyen stop: fiyat girişten +FUTURES_TRAILING_ACT_PCT gidince zarar kes, görülen en iyi fiyatın
    # FUTURES_TRAILING_GAP_PCT gerisine taşınır (yalnızca lehte yönde; Binance'teki stop emri de taşınır)
    futures_trailing: bool = False
    futures_trailing_act_pct: float = 3.0
    futures_trailing_gap_pct: float = 1.5
    futures_data_url: str = "https://data.binance.vision"   # Backtest geçmiş verisi (Binance'in herkese açık arşivi)
    signal_confirm_scans: int = 1          # 1 = kapalı (2 = sinyal art arda 2 taramada görülmeli)
    # 31) Oynaklık (ATR) filtresi — 5 dk ATR(14) / fiyat (%)
    min_atr_pct: float = 0.25
    max_atr_pct: float = 4.0
    # 33) Piyasa rejimi
    regime_filter: bool = True
    regime_skip_weak: bool = False         # true: piyasa ZAYIF iken hiç alım yapma (yalnızca sıkılaştırmak yerine)
    # 37) Ayrıntılı kayıt
    equity_log_minutes: int = 15           # 0 = kapalı
    # 38) BNB ile komisyon indirimi takibi: yalnızca izler ve uyarır (BNB ALMAZ, Binance ayarını değiştirmez)
    bnb_fee_check: bool = True             # false = komisyon/BNB kontrolü tamamen kapalı
    bnb_min_trades: int = 20               # BNB bundan az al-sat işlemine yetecekse uyar (0 = uyarma)
    bnb_fees: bool = False                 # Komisyon BNB ile ödeniyor: alınan coinden kesilmez, satışta toz kalmaz
    # 39) Telegram kontrol paneli (/menu) ve bildirim modu
    notify_mode: str = "all"               # all | closes | silent (bkz. NOTIFY_MODES)
    service_name: str = "tradebot.service"  # Menüdeki "Sunucu Reset" düğmesinin yeniden başlattığı systemd servisi
    ip_check_minutes: int = 10             # Sunucunun dış IP adresi bu aralıkla kontrol edilir, değişirse alarm (0 = kapalı)
    # Açılış bekleme modu (vadeli): Binance'e bağlanılamazsa (API anahtarı / IP / izin / ağ) kapanmak yerine Telegram açık
    # bekler ve bu aralıkla (dk) yeniden dener; /ip, /dene, /durum, /kapat çalışır (0 = eski davranış: kapanır)
    startup_retry_minutes: int = 2
    # 40) Ek giriş filtreleri (hepsi varsayılan kapalı; --tara-ab ile etkileri ölçülebilir)
    spread_filter: bool = True             # false: MAX_SPREAD_PCT kontrolü yapılmaz
    fakeout_filter: bool = False           # Son kapanmış mumun üst fitili gövdesinden uzunsa alma
    vwap_filter: bool = False              # Fiyat VWAP'ın (son VWAP_BARS mum) altındaysa alma
    vwap_bars: int = 48                    # 48 × 5 dk = 4 saat (1 saatlik stratejilerde 2 gün)
    overheat_filter: bool = False          # Son OVERHEAT_MINUTES dakikada dipten OVERHEAT_PCT'den fazla yükseldiyse alma
    overheat_pct: float = 10.0
    overheat_minutes: int = 60
    ob_wall_filter: bool = False           # Canlı: başabaş bandında (+OB_BAND_PCT) dev satış duvarı varsa alma
    ob_band_pct: float = 1.0
    ob_wall_ratio: float = 10.0            # Duvar = tek fiyat seviyesi, defterdeki ortanca seviyenin en az bu katı
    ob_imbalance_filter: bool = False      # Canlı: ±OB_BAND_PCT bandında satış emirleri alışların bu katıysa alma
    ob_imbalance_ratio: float = 5.0
    tape_filter: bool = False              # Canlı: son TAPE_SECONDS sn'deki piyasa alımlarının payı düşükse alma
    tape_seconds: int = 60
    tape_min_buy_ratio: float = 0.55
    # 41) Risk sigortaları (yeni alımları dondurur; açık pozisyonların takibi sürer)
    daily_loss_limit_pct: float = 0.0      # Günlük net zarar sermayenin bu %'sine ulaşınca gün sonuna kadar alım yok
    daily_profit_target_pct: float = 0.0   # Günlük net kâr bu %'ye ulaşınca gün sonuna kadar alım yok
    loss_streak_limit: int = 0             # Üst üste bu kadar zarar kes olursa LOSS_STREAK_PAUSE_HOURS alım yok
    loss_streak_pause_hours: float = 4.0
    coin_sl_limit: int = 3                 # Aynı coinde üst üste bu kadar zarar kes olursa 24 saat kara liste teklifi
    slippage_alert_pct: float = 0.3        # Son 10 alımın ortalama kayması bunu aşarsa uyar (0 = kapalı)
    # 42) Akıllı pozisyon yönetimi (hepsi varsayılan kapalı; --tara-ab ile "auto" halleri denenebilir)
    atr_targets: bool = False              # Kâr Al / Zarar Kes'i coinin 1 saatlik ATR'sine göre belirle
    atr_tp_mult: float = 3.0               # Kâr Al = ATR% × bu (ATR_TP_MIN_PCT…ATR_TP_MAX_PCT arası)
    atr_sl_mult: float = 2.0               # Zarar Kes = ATR% × bu (ATR_SL_MIN_PCT…STOP_LOSS_PCT arası: yalnızca daraltır)
    atr_tp_min_pct: float = 1.0
    atr_tp_max_pct: float = 15.0
    atr_sl_min_pct: float = 1.0
    tp_extend: bool = False                # Kâr Al'da momentum güçlüyse satma, zirveden TP_EXTEND_GAP_PCT izle
    tp_extend_gap_pct: float = 0.5
    dca_mode: str = "off"                  # Zarardaki pozisyona yedek akçeyle ekleme (ortalama düşürme)
    dca_trigger_pct: float = 5.0           # Net zarar bu yüzdeye inince
    pyramid_mode: str = "off"              # Kârdaki pozisyona yedek akçeyle ekleme
    pyramid_trigger_pct: float = 3.0       # Net kâr bu yüzdeye çıkınca (momentum da güçlü olmalı)
    time_exit_mode: str = "off"            # TIME_EXIT_MINUTES dolunca pozisyon yataysa "başabaşta satılsın mı?"
    time_exit_minutes: int = 180
    time_exit_band_pct: float = 0.5        # Net K/Z ±bu aralıktaysa "yatay"
    escape_mode: str = "off"               # Hacimli satış baskısında zarar kesi beklemeden çıkış
    escape_trigger_pct: float = 4.0        # Net zarar bu yüzdeye inmiş olmalı
    escape_volume_ratio: float = 1.5       # Son kırmızı mumun hacmi ortalamanın en az bu katı
    # 43) Akıllı giriş
    trailing_buy: bool = False             # Sinyalden sonra fiyat düştükçe bekle, dipten TRAILING_BUY_PCT dönünce al
    trailing_buy_pct: float = 0.3
    trailing_buy_minutes: int = 15         # Bu sürede dönüş olmazsa sinyal iptal
    signal_approval: str = "off"           # off | volatile (yalnızca oynak / likidasyonlu piyasada sor) | all
    approval_atr_pct: float = 3.0          # 1 saatlik ATR% bunu aşarsa "oynak"
    approval_liq_usdt: float = 100_000.0   # Son 5 dk'da coinde bu kadar long likidasyonu varsa "oynak"
    approval_timeout_sec: int = 120        # Onay bu sürede gelmezse alım yapılmaz
    liq_feed: bool = False                 # Binance vadeli işlemler likidasyon akışını dinle (WebSocket)
    liq_alert_usdt: float = 0.0            # Bir coinde 5 dk'da bu kadar long likidasyonu olursa bildir (0 = kapalı)
    rsi_div_alerts: bool = False           # En hacimli coinlerde 1 saatlik pozitif RSI uyumsuzluğu bildirimi
    rsi_div_scan_minutes: int = 60
    # Pozitif RSI uyumsuzluğuyla alım: STRATEGY=rsi_divergence (ana strateji), RSI_DIV_TRADE (ana stratejinin yanında)
    # ve RSI_DIV_FILTER (diğer stratejilere teyit). Uyumsuzluk eşikleri bildirim için de geçerlidir.
    rsi_div_oversold: float = 35.0         # İlk dipte RSI en fazla bu olmalı
    rsi_div_rise: float = 3.0              # İkinci (daha düşük) dipte RSI en az bu kadar yüksek olmalı
    rsi_div_universe: int = 30             # rsi_divergence / RSI_DIV_TRADE: yalnızca en hacimli bu kadar coin
    rsi_div_trend_filter: bool = False     # true: yalnızca fiyat 1 saatlik EMA200'ün (≈ 8 gün) üstündeyken al
    rsi_div_trade: str = "off"             # Ana stratejinin yanında uyumsuzluk + teyitle alım: off | ask | auto
    rsi_div_tp_pct: float = 0.0            # RSI_DIV_TRADE işlemlerinin Kâr Al'ı (0 = TAKE_PROFIT_PCT)
    rsi_div_sl_pct: float = 0.0            # ...ve Zarar Kes'i (0 = STOP_LOSS_PCT; ondan büyük olamaz)
    rsi_div_filter: bool = False           # Diğer stratejilere teyit: yakın zamanda pozitif uyumsuzluk yoksa alma
    # 45) Zararı azaltma (hepsi varsayılan kapalı; etkileri --tara-ab ile ölçülür)
    stale_exit_minutes: int = 0            # Takılan işlem: bu sürede net kâr hiç STALE_EXIT_PEAK_PCT'yi görmediyse sat
    stale_exit_peak_pct: float = 1.0       # (0 = kapalı; DCA ile eklenmiş pozisyona uygulanmaz)
    loss_cooldown_minutes: int = 0         # Zararla kapanan coine bu kadar dakika tekrar girme (0 = SYMBOL_COOLDOWN_MINUTES)
    prior_trend_filter: bool = False       # Coin son düşüşten önce yükselişte olmalı (1 gün önceki fiyat ≥ 7 gün önceki)
    sl_extend: bool = False                # Zarar kese gelindi ama dönüş işareti var: zarar kes bir kez genişletilir
    sl_extend_pct: float = 1.5             # ...bu kadar (net zarar %; ör. zarar kes -%4 → -%5.5)
    # 44) Araçlar
    pnl_board_sec: int = 5                 # /pano: canlı K/Z mesajı bu aralıkla güncellenir
    pnl_board_minutes: int = 30            # ...ve bu süre sonra kendiliğinden durur
    bnb_topup_usdt: float = 6.0            # BNB azalınca "şu kadar USDT'lik BNB alınsın mı?" (0 = sorma)
    # Eski sabit USDT kill-switch ayarı (MAX_TOTAL_LOSS_USDT). Yalnızca MAX_TOTAL_LOSS_PCT yazılmamışsa dolu.
    legacy_loss_usdt: Optional[float] = None
    # Ayar okunurken oluşan uyarılar (eski ayar adı, işe yaramayan değer...). Bot açılırken gösterilir.
    notes: Tuple[str, ...] = ()

    @property
    def quiet_window(self) -> Optional[Tuple[int, int]]:
        """Sessiz saatler (başlangıç, bitiş) gece yarısından itibaren dakika olarak; kapalıysa None."""
        return parse_time_range(self.quiet_hours)

    def loss_limit(self, base_capital: float, capital_added: float = 0.0) -> float:
        """Kill-switch'in USDT karşılığı: botun sermayesi × MAX_TOTAL_LOSS_PCT.

        `base_capital` botun yönettiği toplam sermayedir (başlangıç + /sermayeekle ile eklenenler,
        `capital_added` bunların sonradan eklenen kısmı). Hesaba para eklendikçe limit de aynı oranda büyür.

        Eski MAX_TOTAL_LOSS_USDT ayarı hâlâ kullanılıyorsa limit, ilk sermayede tam o USDT tutarıdır
        (koruma ne sıkılaşır ne gevşer); sonradan sermaye eklenirse aynı oranda büyür.
        """
        base = max(0.0, base_capital)
        if self.legacy_loss_usdt is not None:
            original = base - max(0.0, capital_added)
            return self.legacy_loss_usdt * base / original if original > 0 else self.legacy_loss_usdt
        return base * self.max_total_loss_pct / 100

    def loss_pct(self, base_capital: float, capital_added: float = 0.0) -> float:
        """Kill-switch limitinin sermayeye oranı (%) — mesajlarda göstermek için."""
        if base_capital <= 0:
            return self.max_total_loss_pct
        return self.loss_limit(base_capital, capital_added) / base_capital * 100

    @property
    def is_paper(self) -> bool:
        return self.trading_mode == "paper"

    @property
    def has_binance_keys(self) -> bool:
        return bool(self.binance_api_key and self.binance_api_secret)

    @property
    def has_telegram(self) -> bool:
        return bool(self.telegram_bot_token and self.telegram_chat_id)

    def validate(self) -> None:
        errors = []
        if self.trading_mode not in {"paper", "live"}:
            errors.append("TRADING_MODE 'paper' veya 'live' olmalı")
        if self.start_capital <= 0:
            errors.append("START_CAPITAL_USDT sıfırdan büyük olmalı")
        if not 1 <= self.max_open_positions <= 10:
            errors.append("MAX_OPEN_POSITIONS 1 ile 10 arasında olmalı")
        if not 0 < self.capital_usage_pct <= 100:
            errors.append("CAPITAL_USAGE_PCT 0-100 arasında olmalı")
        if self.legacy_loss_usdt is not None:
            if self.legacy_loss_usdt <= 0:
                errors.append("MAX_TOTAL_LOSS_USDT sıfırdan büyük olmalı (yeni ayar: MAX_TOTAL_LOSS_PCT)")
        elif not 0 < self.max_total_loss_pct < 100:
            errors.append("MAX_TOTAL_LOSS_PCT 0 ile 100 arasında olmalı (örn. 45 = sermayenin %45'i)")
        if not 0 < self.stop_loss_pct < 100:
            errors.append("STOP_LOSS_PCT 0-100 arasında olmalı")
        if self.take_profit_pct <= 0:
            errors.append("TAKE_PROFIT_PCT sıfırdan büyük olmalı")
        if not 0 <= self.trailing_floor_pct < self.trailing_activation_pct:
            errors.append("TRAILING_FLOOR_PCT, TRAILING_ACTIVATION_PCT'den küçük olmalı")
        # Vadeli motor izleyen stop ve spot yedek stopu kullanmaz (zarar kes Binance'te STOP_MARKET olarak bekler):
        # bu iki kural vadelide Kâr Al / Zarar Kes seçimini gereksiz yere kısıtlamasın
        if self.trailing_activation_pct >= self.take_profit_pct and not is_futures(self.strategy):
            errors.append("TRAILING_ACTIVATION_PCT, TAKE_PROFIT_PCT'den küçük olmalı")
        if not 0 <= self.fee_rate < 0.01:
            errors.append("FEE_RATE 0 ile 0.01 arasında olmalı (örn. 0.001 = %0.1)")
        if self.scan_interval_sec < 5:
            errors.append("SCAN_INTERVAL_SEC en az 5 olmalı")
        if self.position_check_sec < 1:
            errors.append("POSITION_CHECK_SEC en az 1 olmalı")
        if not 0 <= self.min_retrace < self.max_retrace <= 1:
            errors.append("MIN_RETRACE < MAX_RETRACE ve ikisi 0-1 arasında olmalı")
        if self.min_notional_safety < 1:
            errors.append("MIN_NOTIONAL_SAFETY en az 1.0 olmalı")
        if self.max_candidates < 1:
            errors.append("MAX_CANDIDATES en az 1 olmalı")
        if not 0 < self.backup_stop_pct < 100:
            errors.append("BACKUP_STOP_PCT 0-100 arasında olmalı")
        if self.backup_stop_enabled and self.backup_stop_pct <= self.stop_loss_pct and not is_futures(self.strategy):
            errors.append("BACKUP_STOP_PCT, STOP_LOSS_PCT'den büyük olmalı (yedek emir botun zarar kesinin altında beklemeli)")
        if self.breakeven_enabled and not 0 <= self.breakeven_floor_pct < self.breakeven_trigger_pct:
            errors.append("BREAKEVEN_FLOOR_PCT, BREAKEVEN_TRIGGER_PCT'den küçük olmalı")
        if self.min_room_ratio < 0:
            errors.append("MIN_ROOM_RATIO negatif olamaz (0 = kapalı)")
        if self.max_24h_drop_pct <= 0:
            errors.append("MAX_24H_DROP_PCT sıfırdan büyük olmalı")
        if self.strategy not in STRATEGY_NAMES:
            errors.append("STRATEGY şunlardan biri olmalı: " + ", ".join(STRATEGY_NAMES))
        if not 0 <= self.min_24h_gain_pct < self.max_24h_gain_pct:
            errors.append("MIN_24H_GAIN_PCT, MAX_24H_GAIN_PCT'den küçük olmalı (ikisi de 0 veya pozitif)")
        if not 0 < self.trend_pullback_min_pct < self.trend_pullback_max_pct:
            errors.append("TREND_PULLBACK_MIN_PCT, TREND_PULLBACK_MAX_PCT'den küçük ve sıfırdan büyük olmalı")
        if not 12 <= self.breakout_lookback_bars <= 200:
            errors.append("BREAKOUT_LOOKBACK_BARS 12 ile 200 arasında olmalı")
        if self.breakout_volume_ratio <= 0:
            errors.append("BREAKOUT_VOLUME_RATIO sıfırdan büyük olmalı")
        if not 24 <= self.swing_lookback_hours <= 240:
            errors.append("SWING_LOOKBACK_HOURS 24 ile 240 (10 gün) arasında olmalı")
        if self.swing_volume_ratio <= 0:
            errors.append("SWING_VOLUME_RATIO sıfırdan büyük olmalı")
        if not 0 < self.swing_pullback_min_pct < self.swing_pullback_max_pct < 50:
            errors.append("SWING_PULLBACK_MIN_PCT, SWING_PULLBACK_MAX_PCT'den küçük olmalı (ikisi de 0-50 arası)")
        if not 1 <= self.rotation_top_n <= 10:
            errors.append("ROTATION_TOP_N 1 ile 10 arasında olmalı")
        if not 7 <= self.rotation_lookback_days <= 180:
            errors.append("ROTATION_LOOKBACK_DAYS 7 ile 180 arasında olmalı")
        if not 1 <= self.rotation_days <= 30:
            errors.append("ROTATION_DAYS 1 ile 30 arasında olmalı")
        if not (self.rotation_btc_ma_days == 0 or 10 <= self.rotation_btc_ma_days <= 200):
            errors.append("ROTATION_BTC_MA_DAYS 0 (kapalı) veya 10 ile 200 arasında olmalı")
        if not self.rotation_top_n <= self.rotation_universe <= 200:
            errors.append("ROTATION_UNIVERSE, ROTATION_TOP_N'den küçük olmamalı (en fazla 200)")
        bad = [c for c in self.rotation_coins.replace(",", " ").split() if not c.isalnum()]
        if bad:
            errors.append("ROTATION_COINS virgülle ayrılmış coin adları olmalı (ör. BTC,ETH); hatalı: "
                          + ", ".join(bad))
        if not 0.5 <= self.mr_band_std <= 5:
            errors.append("MR_BAND_STD 0.5 ile 5 arasında olmalı (örn. 2 = ortalamanın 2 standart sapma altı)")
        if not 1 <= self.mr_universe <= 200:
            errors.append("MR_UNIVERSE 1 ile 200 arasında olmalı")
        bad = [c for c in self.intraday_coins.replace(",", " ").split() if not c.isalnum()]
        if bad:
            errors.append("INTRADAY_COINS virgülle ayrılmış coin adları olmalı (ör. BTC,ETH,XRP); hatalı: "
                          + ", ".join(bad))
        if not 1 <= self.intraday_universe <= 50:
            errors.append("INTRADAY_UNIVERSE 1 ile 50 arasında olmalı")
        tactics = intraday_tactic_list(self)
        unknown = [t for t in tactics if t not in INTRADAY_TACTICS]
        if not tactics or unknown:
            errors.append("INTRADAY_TACTIC şunlardan biri (veya virgülle birkaçı) olmalı: " + ", ".join(INTRADAY_TACTICS)
                          + (f" (hatalı: {', '.join(unknown)})" if unknown else ""))
        if not 0.5 <= self.intraday_band_std <= 5:
            errors.append("INTRADAY_BAND_STD 0.5 ile 5 arasında olmalı")
        if not 1 <= self.intraday_rsi2_max <= 50:
            errors.append("INTRADAY_RSI2_MAX 1 ile 50 arasında olmalı")
        if not 15 <= self.intraday_orb_minutes <= 240 or self.intraday_orb_minutes % 5:
            errors.append("INTRADAY_ORB_MINUTES 15 ile 240 arasında ve 5'in katı olmalı (5 dk mumlar)")
        if not 12 <= self.intraday_breakout_bars <= 288:
            errors.append("INTRADAY_BREAKOUT_BARS 12 ile 288 (24 saat) arasında olmalı")
        if self.intraday_volume_ratio <= 0:
            errors.append("INTRADAY_VOLUME_RATIO sıfırdan büyük olmalı")
        if not 0 <= self.intraday_min_atr_pct < self.max_atr_pct:
            errors.append("INTRADAY_MIN_ATR_PCT 0 veya pozitif ve MAX_ATR_PCT'den küçük olmalı")
        bad = [c for c in self.futures_coins.replace(",", " ").split() if not c.isalnum()]
        if bad or not self.futures_coins.strip():
            errors.append("FUTURES_COINS virgülle ayrılmış coin adları olmalı (ör. BTC,ETH,SOL)"
                          + (f"; hatalı: {', '.join(bad)}" if bad else ""))
        if not 1 <= self.futures_leverage <= FUTURES_MAX_LEVERAGE:
            errors.append(f"FUTURES_LEVERAGE 1 ile {FUTURES_MAX_LEVERAGE} arasında olmalı")
        if not 10 <= self.futures_margin_usage_pct <= 100:
            errors.append("FUTURES_MARGIN_USAGE_PCT 10 ile 100 arasında olmalı")
        if self.futures_volume_ratio <= 0 or self.futures_liq_ratio <= 0 or self.futures_liq_min_usdt < 0:
            errors.append("FUTURES_VOLUME_RATIO ve FUTURES_LIQ_RATIO sıfırdan büyük, FUTURES_LIQ_MIN_USDT negatif "
                          "olmamalı")
        if not 0 <= self.futures_universe <= FUTURES_MAX_UNIVERSE:
            errors.append(f"FUTURES_UNIVERSE 0 (FUTURES_COINS listesi) ile {FUTURES_MAX_UNIVERSE} arasında olmalı")
        if not 30 <= self.futures_universe_min_age_days <= 3650 or not 30 <= self.futures_universe_avg_days <= 365:
            errors.append("FUTURES_UNIVERSE_MIN_AGE_DAYS 30-3650, FUTURES_UNIVERSE_AVG_DAYS 30-365 gün olmalı")
        if not 0 < self.futures_trailing_act_pct <= 50 or not 0 < self.futures_trailing_gap_pct <= 20:
            errors.append("FUTURES_TRAILING_ACT_PCT 0-50, FUTURES_TRAILING_GAP_PCT 0-20 arasında olmalı (fiyat %)")
        if self.futures_tactic not in FUTURES_TACTICS:
            errors.append("FUTURES_TACTIC şunlardan biri olmalı: " + ", ".join(FUTURES_TACTICS))
        if not 1 <= self.futures_crash_hours <= 24 or not 2 <= self.futures_crash_drop_pct <= 50:
            errors.append("FUTURES_CRASH_HOURS 1-24, FUTURES_CRASH_DROP_PCT 2-50 arasında olmalı")
        try:
            extra = parse_crash_rules(self.futures_crash_extra)
            if len(extra) > FUTURES_MAX_CRASH_EXTRA:
                errors.append(f"FUTURES_CRASH_EXTRA en fazla {FUTURES_MAX_CRASH_EXTRA} pencere alabilir")
        except ValueError as exc:
            errors.append(f"FUTURES_CRASH_EXTRA hatalı: {exc}")
        if not (self.futures_crash_z == 0 or 1 <= self.futures_crash_z <= 10):
            errors.append("FUTURES_CRASH_Z 0 (kapalı) ya da 1-10 standart sapma olmalı")
        if not 0.5 <= self.futures_crash_z_min_pct <= 50:
            errors.append("FUTURES_CRASH_Z_MIN_PCT 0.5-50 arasında olmalı (%)")
        try:
            parse_crash_rules(self.futures_pump_rules)
        except ValueError as exc:
            errors.append(f"FUTURES_PUMP_RULES hatalı: {exc}")
        if self.futures_bb not in FUTURES_BB_MODES:
            errors.append("FUTURES_BB şunlardan biri olmalı: " + ", ".join(FUTURES_BB_MODES))
        if not 1 <= self.futures_bb_std <= 4 or not 5 <= self.futures_bb_rsi_low <= 50 \
                or not 50 <= self.futures_bb_rsi_high <= 95:
            errors.append("FUTURES_BB_STD 1-4, FUTURES_BB_RSI_LOW 5-50, FUTURES_BB_RSI_HIGH 50-95 arasında olmalı")
        if not 1 <= self.futures_breakout_volume_ratio <= 20 or not 1 <= self.futures_breakout_hours <= 24:
            errors.append("FUTURES_BREAKOUT_VOLUME_RATIO 1-20 kat, FUTURES_BREAKOUT_HOURS 1-24 saat olmalı")
        try:
            if not parse_crash_rules(self.futures_funding_rules) and self.futures_funding:
                errors.append("FUTURES_FUNDING_RULES boş olamaz (ör. 1:5 = son 1 saatte %5 çöküş)")
        except ValueError as exc:
            errors.append(f"FUTURES_FUNDING_RULES hatalı: {exc}")
        if not -2 <= self.futures_funding_rate_pct <= 0:
            errors.append("FUTURES_FUNDING_RATE_PCT -2 ile 0 arasında olmalı (%, 8 saatlik; ör. -0.10)")
        if not 5 <= self.futures_pullback_rsi <= 50 or not 20 <= self.futures_pullback_ema <= 500:
            errors.append("FUTURES_PULLBACK_RSI 5-50, FUTURES_PULLBACK_EMA 20-500 arasında olmalı")
        if self.futures_entry_order not in FUTURES_ENTRY_ORDERS:
            errors.append("FUTURES_ENTRY_ORDER şunlardan biri olmalı: " + ", ".join(FUTURES_ENTRY_ORDERS))
        if not 0 <= self.futures_limit_offset_pct <= 1 or not 1 <= self.futures_limit_ttl_min <= 15:
            errors.append("FUTURES_LIMIT_OFFSET_PCT 0-1 (%), FUTURES_LIMIT_TTL_MIN 1-15 dakika olmalı")
        if not 1 <= self.futures_max_positions <= FUTURES_MAX_POSITIONS_LIMIT:
            errors.append(f"FUTURES_MAX_POSITIONS 1-{FUTURES_MAX_POSITIONS_LIMIT} arasında olmalı")
        if not 1 <= self.futures_extra_breadth <= 100 or not 1 <= self.futures_isolated_breadth <= 100:
            errors.append("FUTURES_EXTRA_BREADTH ve FUTURES_ISOLATED_BREADTH 1-100 coin olmalı")
        if not 10 <= self.futures_isolated_size_pct <= 100:
            errors.append("FUTURES_ISOLATED_SIZE_PCT 10-100 arasında olmalı (%; 100 = tam büyüklük)")
        if not 10 <= self.futures_recent_size_pct <= 100 or not 0.1 <= self.futures_recent_drop_pct <= 20:
            errors.append("FUTURES_RECENT_SIZE_PCT 10-100 (%; 100 = kapalı), FUTURES_RECENT_DROP_PCT 0.1-20 (%) olmalı")
        if not 100 <= self.futures_basis_size_pct <= 200 or not 0.1 <= self.futures_basis_deep_pct <= 3:
            errors.append("FUTURES_BASIS_SIZE_PCT 100-200 (%; 100 = kapalı), FUTURES_BASIS_DEEP_PCT 0.1-3 (vadelinin "
                          "spota göre iskontosu, %) olmalı")
        if not (self.futures_big_account_usdt == 0 or 100 <= self.futures_big_account_usdt <= 100_000_000):
            errors.append("FUTURES_BIG_ACCOUNT_USDT 0 (kapalı) ya da 100 USDT ve üstü olmalı")
        if not 20 <= self.futures_quality_size_pct <= 100 or self.futures_quality_cut_pct not in (40, 60):
            errors.append("FUTURES_QUALITY_SIZE_PCT 20-100 (%; 100 = kapalı), FUTURES_QUALITY_CUT_PCT 40 ya da 60 (en "
                          "zayıf sinyallerin yüzdesi) olmalı")
        if not 5 <= self.futures_extra_size_pct <= 100:
            errors.append("FUTURES_EXTRA_SIZE_PCT 5-100 arasında olmalı (%; ilk pozisyona göre, 100 = eşit)")
        if not 0 <= self.futures_reentry_breadth <= 100 or not 1 <= self.futures_wave_breadth <= 100:
            errors.append("FUTURES_REENTRY_BREADTH 0-100 (0 = kapalı), FUTURES_WAVE_BREADTH 1-100 coin olmalı")
        try:
            parse_crash_rules(self.futures_wave_rules)
        except ValueError as exc:
            errors.append(f"FUTURES_WAVE_RULES hatalı: {exc}")
        if not 0 <= self.futures_extra_be_trigger_pct <= 10:
            errors.append("FUTURES_EXTRA_BE_TRIGGER_PCT 0-10 arasında olmalı (fiyat %; 0 = ana başabaş tetiğiyle aynı)")
        elif 0 < self.futures_extra_be_trigger_pct <= self.breakeven_floor_pct and is_futures(self.strategy):
            errors.append(f"FUTURES_EXTRA_BE_TRIGGER_PCT ({self.futures_extra_be_trigger_pct:g}) başabaş tabanından "
                          f"(BREAKEVEN_FLOOR_PCT={self.breakeven_floor_pct:g}) büyük olmalı")
        if not (self.futures_extra_hold_minutes == 0 or 5 <= self.futures_extra_hold_minutes <= 1440):
            errors.append("FUTURES_EXTRA_HOLD_MINUTES 0 (ana zaman stopuyla aynı) ya da 5-1440 dakika olmalı")
        if not (self.futures_wave_hold_minutes == 0 or 5 <= self.futures_wave_hold_minutes <= 1440):
            errors.append("FUTURES_WAVE_HOLD_MINUTES 0 (kapalı) ya da 5-1440 dakika olmalı")
        if not 1 <= self.futures_wave_hold_breadth <= 200:
            errors.append("FUTURES_WAVE_HOLD_BREADTH 1-200 arasında olmalı (son 1 saatte %3+ düşen coin sayısı)")
        if not 0 <= self.futures_dd_scale_pct <= 90:
            errors.append("FUTURES_DD_SCALE_PCT 0-90 arasında olmalı (sermayenin zirveden düşüşü %; 0 = kapalı)")
        if not 5 <= self.futures_dd_scale_size_pct <= 100:
            errors.append("FUTURES_DD_SCALE_SIZE_PCT 5-100 arasında olmalı (düşüşteki pozisyon büyüklüğü %; 100 = tam)")
        if not 0 <= self.futures_day_brake_pct <= 50:
            errors.append("FUTURES_DAY_BRAKE_PCT 0-50 arasında olmalı (sermayenin son 24 saatin zirvesinden düşüşü %; "
                          "0 = kapalı)")
        if not 10 <= self.futures_bear_size_pct <= 100:
            errors.append("FUTURES_BEAR_SIZE_PCT 10-100 arasında olmalı (ayı piyasasındaki pozisyon büyüklüğü %; 100 = "
                          "kapalı)")
        if not 20 <= self.futures_bear_sma_days <= 400:
            errors.append("FUTURES_BEAR_SMA_DAYS 20-400 arasında olmalı (BTC'nin kaç günlük ortalaması)")
        if not 0 <= self.futures_guard_pct <= 90:
            errors.append("FUTURES_GUARD_PCT 0-90 arasında olmalı (bota verilen sermayeye göre toplam zarar %; 0 = "
                          "kapalı)")
        if not 10 <= self.futures_support_size_pct <= 100:
            errors.append("FUTURES_SUPPORT_SIZE_PCT 10-100 arasında olmalı (destek bölgesindeki pozisyon büyüklüğü %; "
                          "100 = kapalı)")
        if not 3 <= self.futures_support_days <= 40:
            errors.append("FUTURES_SUPPORT_DAYS 3-40 arasında olmalı (dip için kaç günlük 1 saatlik mumlar)")
        if not 0.5 <= self.futures_support_zone_pct <= 20:
            errors.append("FUTURES_SUPPORT_ZONE_PCT 0.5-20 arasında olmalı (dibin en fazla % kaç altı)")
        if not (self.futures_bounce_calm_pct == 0 or 0.5 <= self.futures_bounce_calm_pct <= 20):
            errors.append("FUTURES_BOUNCE_CALM_PCT 0 (kapalı) ya da 0.5-20 olmalı (son 15 dk'nın dibinden % yukarıda)")
        if not (self.futures_bounce_boost_pct == 0 or 1 <= self.futures_bounce_boost_pct <= 30):
            errors.append("FUTURES_BOUNCE_BOOST_PCT 0 (kapalı) ya da 1-30 olmalı (son 15 dk'nın dibinden % yukarıda)")
        if not 100 <= self.futures_bounce_boost_size_pct <= 200:
            errors.append("FUTURES_BOUNCE_BOOST_SIZE_PCT 100-200 arasında olmalı (güçlü V dönüşündeki pozisyon büyüklüğü %)")
        if not (self.futures_small_tp_x == 0 or 1.05 <= self.futures_small_tp_x <= 10):
            errors.append("FUTURES_SMALL_TP_X 0 (kapalı) ya da 1.05-10 olmalı (çöküş düşüşü eşiğin kaç katından azsa "
                          "küçük çöküş)")
        if not 0.5 <= self.futures_small_tp_pct <= 50:
            errors.append("FUTURES_SMALL_TP_PCT 0.5-50 arasında olmalı (küçük çöküşte Kâr Al, fiyat %)")
        if not (self.futures_fall7_pct == 0 or 5 <= self.futures_fall7_pct <= 80):
            errors.append("FUTURES_FALL7_PCT 0 (kapalı) ya da 5-80 olmalı (coin son 7 günde % kaçtan fazla düştüyse)")
        if not 10 <= self.futures_fall7_size_pct <= 100:
            errors.append("FUTURES_FALL7_SIZE_PCT 10-100 arasında olmalı (düşen bıçakta pozisyon büyüklüğü %)")
        if not (self.futures_fall7_btc_first_x == 0 or 1.05 <= self.futures_fall7_btc_first_x <= 5):
            errors.append("FUTURES_FALL7_BTC_FIRST_X 0 (kapalı) ya da 1.05-5 olmalı (BTC haftası düşüşteyken ilk "
                          "pozisyonda en az düşüş / eşik oranı)")
        if not 3 <= self.futures_streak_trades <= 50:
            errors.append("FUTURES_STREAK_TRADES 3-50 arasında olmalı (seri: son kaç işlemin ortalamasına bakılır)")
        if not -10 <= self.futures_streak_cold_pct <= 0:
            errors.append("FUTURES_STREAK_COLD_PCT -10 ile 0 arasında olmalı (son işlemlerin ortalama neti %, soğuk seri)")
        if not 10 <= self.futures_streak_cold_size_pct <= 100:
            errors.append("FUTURES_STREAK_COLD_SIZE_PCT 10-100 arasında olmalı (soğuk seride ek pozisyon büyüklüğü %; "
                          "100 = kapalı)")
        if not 0 <= self.futures_streak_hot_pct <= 10:
            errors.append("FUTURES_STREAK_HOT_PCT 0-10 arasında olmalı (son işlemlerin ortalama neti %, sıcak seri)")
        if not 100 <= self.futures_streak_hot_deep_size_pct <= 200:
            errors.append("FUTURES_STREAK_HOT_DEEP_SIZE_PCT 100-200 arasında olmalı (sıcak seride derin ek pozisyonun ek "
                          "büyüklüğü %; 100 = kapalı)")
        if not (self.futures_streak_hot_deep_tp_pct == 0 or 1 <= self.futures_streak_hot_deep_tp_pct <= 30):
            errors.append("FUTURES_STREAK_HOT_DEEP_TP_PCT 0 (kapalı) ya da 1-30 olmalı (sıcak seride derin ek pozisyonun "
                          "Kâr Al'ı, fiyat %)")
        if not (self.futures_be_reentry_x == 0 or 1.0 <= self.futures_be_reentry_x <= 10):
            errors.append("FUTURES_BE_REENTRY_X 0 (kapalı) ya da 1-10 olmalı (başabaştan sonra yeniden giriş için en az "
                          "düşüş / eşik oranı)")
        if not 10 <= self.futures_be_reentry_size_pct <= 100:
            errors.append("FUTURES_BE_REENTRY_SIZE_PCT 10-100 arasında olmalı (yeniden girişin boyu, normal ek "
                          "pozisyonun %'si)")
        if not (self.futures_streak_hot_brake_max_pct == 0 or 1 <= self.futures_streak_hot_brake_max_pct <= 90):
            errors.append("FUTURES_STREAK_HOT_BRAKE_MAX_PCT 0 (sınır yok) ya da 1-90 olmalı (sıcak seride fren "
                          "muafiyeti yalnız son 24 saatin zirvesinden düşüş bu %'nin altındayken)")
        if not 0 <= self.futures_streak_hot_be_pct <= 10:
            errors.append("FUTURES_STREAK_HOT_BE_PCT 0 (kapalı) ile 10 arasında olmalı (sıcak seride ek pozisyonun "
                          "başabaş tetiği, fiyat %)")
        elif (0 < self.futures_streak_hot_be_pct <= self.breakeven_floor_pct and self.breakeven_enabled
              and is_futures(self.strategy)):
            errors.append(f"FUTURES_STREAK_HOT_BE_PCT ({self.futures_streak_hot_be_pct:g}) başabaş tabanından "
                          f"(BREAKEVEN_FLOOR_PCT={self.breakeven_floor_pct:g}) büyük olmalı")
        if not 100 <= self.futures_streak_hot_size_pct <= 200:
            errors.append("FUTURES_STREAK_HOT_SIZE_PCT 100-200 arasında olmalı (sıcak seride ek pozisyon büyüklüğü %; "
                          "100 = kapalı)")
        if not (self.futures_fall7_btc_pct == 0 or 2 <= self.futures_fall7_btc_pct <= 50):
            errors.append("FUTURES_FALL7_BTC_PCT 0 (kapalı) ya da 2-50 olmalı (BTC son 7 günde % kaçtan fazla düştüyse "
                          "düşen bıçak coininde hafif çöküşe girilmez)")
        if not (self.futures_fall7_exempt_x == 0 or 1.2 <= self.futures_fall7_exempt_x <= 10):
            errors.append("FUTURES_FALL7_EXEMPT_X 0 (kapalı) ya da 1.2-10 olmalı (düşüş / eşik oranı bu kat ve üstündeyse "
                          "düşen bıçak küçültmesi yok)")
        if not (self.futures_extra_deep_x == 0 or 1.5 <= self.futures_extra_deep_x <= 10):
            errors.append("FUTURES_EXTRA_DEEP_X 0 (kapalı) ya da 1.5-10 olmalı (ek pozisyonda derin çöküş: düşüş eşiğin en "
                          "az kaç katı)")
        if not 100 <= self.futures_extra_deep_size_pct <= 300:
            errors.append("FUTURES_EXTRA_DEEP_SIZE_PCT 100-300 arasında olmalı (derin ek pozisyonun büyüklüğü %)")
        if not (self.futures_extra_min_x == 0 or 1.05 <= self.futures_extra_min_x <= 5):
            errors.append("FUTURES_EXTRA_MIN_X 0 (kapalı) ya da 1.05-5 olmalı (ek pozisyonda çöküş düşüşü eşiğin en az "
                          "kaç katı)")
        if not (self.futures_cushion_x == 0 or 1.2 <= self.futures_cushion_x <= 20):
            errors.append("FUTURES_CUSHION_X 0 (kapalı) ya da 1.2-20 olmalı (bota verilen sermayenin kaç katı)")
        if not 100 <= self.futures_cushion_size_pct <= 150:
            errors.append("FUTURES_CUSHION_SIZE_PCT 100-150 arasında olmalı (kâr yastığındaki pozisyon büyüklüğü %)")
        if not 10 <= self.futures_guard_size_pct <= 100:
            errors.append("FUTURES_GUARD_SIZE_PCT 10-100 arasında olmalı (sermaye korumasındaki pozisyon büyüklüğü %; "
                          "100 = tam)")
        if not 10 <= self.futures_day_brake_size_pct <= 100:
            errors.append("FUTURES_DAY_BRAKE_SIZE_PCT 10-100 arasında olmalı (frendeki pozisyon büyüklüğü %; 100 = tam)")
        if not (self.futures_depth_cap_pct == 0 or 1 <= self.futures_depth_cap_pct <= 50):
            errors.append("FUTURES_DEPTH_CAP_PCT 0 (kapalı) ya da 1-50 olmalı (emir defterinde ±%1 içindeki küçük tarafın %'si)")
        if not (self.futures_depth_cap_deep_pct == 0 or 1 <= self.futures_depth_cap_deep_pct <= 50):
            errors.append("FUTURES_DEPTH_CAP_DEEP_PCT 0 (kapalı) ya da 1-50 olmalı (derin çöküşte emir defterinde ±%1 "
                          "içindeki küçük tarafın %'si)")
        if not 1.05 <= self.futures_depth_deep_x <= 10:
            errors.append("FUTURES_DEPTH_DEEP_X 1.05-10 arasında olmalı (derin çöküş: düşüş eşiğin en az kaç katı)")
        if self.futures_universe_mode not in FUTURES_UNIVERSE_MODES:
            errors.append("FUTURES_UNIVERSE_MODE şunlardan biri olmalı: " + ", ".join(FUTURES_UNIVERSE_MODES))
        if self.futures_confirm not in FUTURES_CONFIRMS:
            errors.append("FUTURES_CONFIRM şunlardan biri olmalı: " + ", ".join(FUTURES_CONFIRMS))
        if not 1 <= self.futures_confirm_bars <= 24 or not 1 <= self.futures_confirm_volume_ratio <= 20:
            errors.append("FUTURES_CONFIRM_BARS 1-24 mum, FUTURES_CONFIRM_VOLUME_RATIO 1-20 kat olmalı")
        if self.futures_liq_source not in FUTURES_LIQ_SOURCES:
            errors.append("FUTURES_LIQ_SOURCE şunlardan biri olmalı: " + ", ".join(FUTURES_LIQ_SOURCES))
        if self.futures_sides not in FUTURES_SIDES:
            errors.append("FUTURES_SIDES şunlardan biri olmalı: " + ", ".join(FUTURES_SIDES))
        if self.futures_tp_order not in FUTURES_TP_ORDERS:
            errors.append("FUTURES_TP_ORDER şunlardan biri olmalı: " + ", ".join(FUTURES_TP_ORDERS))
        if not 10 <= self.futures_div_oversold <= 50 or not 0 <= self.futures_div_rise <= 30:
            errors.append("FUTURES_DIV_OVERSOLD 10 ile 50, FUTURES_DIV_RISE 0 ile 30 arasında olmalı")
        if not (0 <= self.futures_taker_fee < 0.01 and 0 <= self.futures_maker_fee < 0.01
                and 0 <= self.futures_slippage_pct < 2 and 0 <= self.futures_mmr_pct < 5):
            errors.append("FUTURES_TAKER_FEE / FUTURES_MAKER_FEE 0-0.01, FUTURES_SLIPPAGE_PCT 0-2, FUTURES_MMR_PCT 0-5 "
                          "arasında olmalı")
        if is_futures(self.strategy):
            room = futures_liq_distance_pct(self.futures_leverage, self.futures_mmr_pct)
            if self.stop_loss_pct >= room - 0.5:
                errors.append(f"Vadeli: STOP_LOSS_PCT ({self.stop_loss_pct:g}) likidasyona kalan mesafeden "
                              f"({self.futures_leverage}x'te fiyat ~%{room:.1f}) en az 0.5 puan küçük olmalı: zarar kes "
                              f"likidasyondan önce çalışmalı. Kaldıracı düşürün veya zarar kesi daraltın.")
            if self.max_hold_minutes <= 0:
                errors.append("Vadeli: MAX_HOLD_MINUTES (zaman stopu) sıfırdan büyük olmalı (örn. 60)")
        if self.status_report_minutes < 0 or self.symbol_cooldown_minutes < 0 or self.max_hold_minutes < 0:
            errors.append("STATUS_REPORT_MINUTES, SYMBOL_COOLDOWN_MINUTES ve MAX_HOLD_MINUTES 0 veya pozitif olmalı")
        if self.signal_confirm_scans < 1:
            errors.append("SIGNAL_CONFIRM_SCANS en az 1 olmalı")
        if self.min_atr_pct >= self.max_atr_pct:
            errors.append("MIN_ATR_PCT, MAX_ATR_PCT'den küçük olmalı")
        if self.ws_position_check_sec <= 0:
            errors.append("WS_POSITION_CHECK_SEC sıfırdan büyük olmalı")
        if self.daily_report_time and parse_hhmm(self.daily_report_time) is None:
            errors.append("DAILY_REPORT_TIME SS:DD biçiminde olmalı (örn. 23:55) veya boş")
        if self.quiet_hours and parse_time_range(self.quiet_hours) is None:
            errors.append("QUIET_HOURS SS:DD-SS:DD biçiminde olmalı (örn. 23:00-08:00) veya boş")
        if self.bnb_min_trades < 0:
            errors.append("BNB_MIN_TRADES 0 veya daha büyük olmalı (0 = az BNB uyarısı kapalı)")
        if self.notify_mode not in NOTIFY_MODES:
            errors.append("NOTIFY_MODE şunlardan biri olmalı: " + ", ".join(NOTIFY_MODES))
        if not 0 <= self.startup_retry_minutes <= 60:
            errors.append("STARTUP_RETRY_MINUTES 0-60 arasında olmalı (açılışta bağlantı yoksa yeniden deneme aralığı, "
                          "dk; 0 = bekleme modu kapalı)")
        if self.ip_check_minutes < 0:
            errors.append("IP_CHECK_MINUTES 0 (kapalı) veya pozitif olmalı")
        if not 5 <= self.vwap_bars <= 500:
            errors.append("VWAP_BARS 5 ile 500 arasında olmalı")
        if self.overheat_pct <= 0 or self.overheat_minutes <= 0:
            errors.append("OVERHEAT_PCT ve OVERHEAT_MINUTES sıfırdan büyük olmalı")
        if not 0 < self.ob_band_pct <= 10:
            errors.append("OB_BAND_PCT 0-10 arasında olmalı")
        if self.ob_wall_ratio <= 1 or self.ob_imbalance_ratio <= 1:
            errors.append("OB_WALL_RATIO ve OB_IMBALANCE_RATIO 1'den büyük olmalı")
        if not 5 <= self.tape_seconds <= 600 or not 0 < self.tape_min_buy_ratio < 1:
            errors.append("TAPE_SECONDS 5-600 arasında, TAPE_MIN_BUY_RATIO 0 ile 1 arasında olmalı")
        if not 0 <= self.daily_loss_limit_pct < 100 or self.daily_profit_target_pct < 0:
            errors.append("DAILY_LOSS_LIMIT_PCT 0-100 arasında, DAILY_PROFIT_TARGET_PCT 0 veya pozitif olmalı")
        if self.loss_streak_limit < 0 or self.coin_sl_limit < 0 or self.loss_streak_pause_hours <= 0:
            errors.append("LOSS_STREAK_LIMIT ve COIN_SL_LIMIT 0 (kapalı) veya pozitif, LOSS_STREAK_PAUSE_HOURS "
                          "sıfırdan büyük olmalı")
        if self.slippage_alert_pct < 0:
            errors.append("SLIPPAGE_ALERT_PCT 0 (kapalı) veya pozitif olmalı")
        for name in ("dca_mode", "pyramid_mode", "time_exit_mode", "escape_mode"):
            if getattr(self, name) not in ACTION_MODES:
                errors.append(f"{name.upper()} şunlardan biri olmalı: " + ", ".join(ACTION_MODES))
        if self.signal_approval not in SIGNAL_APPROVAL_MODES:
            errors.append("SIGNAL_APPROVAL şunlardan biri olmalı: " + ", ".join(SIGNAL_APPROVAL_MODES))
        if not (0 < self.atr_tp_min_pct < self.atr_tp_max_pct and 0 < self.atr_sl_min_pct
                and self.atr_tp_mult > 0 and self.atr_sl_mult > 0):
            errors.append("ATR_TP_MIN_PCT < ATR_TP_MAX_PCT, ATR_SL_MIN_PCT ve ATR çarpanları sıfırdan büyük olmalı")
        if self.tp_extend_gap_pct <= 0:
            errors.append("TP_EXTEND_GAP_PCT sıfırdan büyük olmalı")
        # Tetik zarar kesten önce gelmeli (yalnızca özellik açıkken: kapalıyken eski ayarlar hata vermesin)
        if self.dca_mode != "off" and not 0 < self.dca_trigger_pct < self.stop_loss_pct:
            errors.append("DCA_TRIGGER_PCT sıfırdan büyük ve STOP_LOSS_PCT'den küçük olmalı")
        if self.escape_mode != "off" and not 0 < self.escape_trigger_pct < self.stop_loss_pct:
            errors.append("ESCAPE_TRIGGER_PCT sıfırdan büyük ve STOP_LOSS_PCT'den küçük olmalı")
        if self.escape_volume_ratio <= 0:
            errors.append("ESCAPE_VOLUME_RATIO sıfırdan büyük olmalı")
        if self.pyramid_trigger_pct <= 0 or self.time_exit_minutes <= 0 or self.time_exit_band_pct < 0:
            errors.append("PYRAMID_TRIGGER_PCT ve TIME_EXIT_MINUTES sıfırdan büyük, TIME_EXIT_BAND_PCT negatif "
                          "olmamalı")
        if not 0 < self.trailing_buy_pct < 10 or self.trailing_buy_minutes <= 0:
            errors.append("TRAILING_BUY_PCT 0-10 arasında, TRAILING_BUY_MINUTES sıfırdan büyük olmalı")
        if self.approval_atr_pct <= 0 or self.approval_liq_usdt < 0 or not 10 <= self.approval_timeout_sec <= 3600:
            errors.append("APPROVAL_ATR_PCT pozitif, APPROVAL_LIQ_USDT negatif olmayan, APPROVAL_TIMEOUT_SEC 10-3600 "
                          "arasında olmalı")
        if self.liq_alert_usdt < 0 or self.rsi_div_scan_minutes < 5:
            errors.append("LIQ_ALERT_USDT negatif olamaz, RSI_DIV_SCAN_MINUTES en az 5 olmalı")
        if not 10 <= self.rsi_div_oversold <= 50 or not 0 <= self.rsi_div_rise <= 30:
            errors.append("RSI_DIV_OVERSOLD 10 ile 50, RSI_DIV_RISE 0 ile 30 arasında olmalı")
        if not 1 <= self.rsi_div_universe <= 200:
            errors.append("RSI_DIV_UNIVERSE 1 ile 200 arasında olmalı")
        if self.rsi_div_trade not in ACTION_MODES:
            errors.append("RSI_DIV_TRADE şunlardan biri olmalı: " + ", ".join(ACTION_MODES))
        # Yalnızca özellik açıkken (kapalıyken eski ayarlar hata vermesin); zarar kes yalnızca daralabilir: pozisyon
        # boyutu ve Binance yedek stop'u STOP_LOSS_PCT'ye göre hesaplanır
        if self.rsi_div_trade != "off" and (self.rsi_div_tp_pct < 0
                                            or not 0 <= self.rsi_div_sl_pct <= self.stop_loss_pct):
            errors.append("RSI_DIV_TP_PCT negatif olamaz; RSI_DIV_SL_PCT 0 (= STOP_LOSS_PCT) ile STOP_LOSS_PCT "
                          "arasında olmalı")
        if self.stale_exit_minutes < 0 or not 0 < self.stale_exit_peak_pct <= 50 or self.loss_cooldown_minutes < 0:
            errors.append("STALE_EXIT_MINUTES ve LOSS_COOLDOWN_MINUTES 0 (kapalı) veya pozitif, STALE_EXIT_PEAK_PCT "
                          "0-50 arasında olmalı")
        if not 0 < self.sl_extend_pct <= 20:
            errors.append("SL_EXTEND_PCT 0-20 arasında olmalı (zarar kesin kaç puan genişletileceği)")
        elif (self.sl_extend and self.backup_stop_enabled and not is_rotation(self.strategy)
              and self.stop_loss_pct + self.sl_extend_pct >= self.backup_stop_pct):
            errors.append("STOP_LOSS_PCT + SL_EXTEND_PCT, BACKUP_STOP_PCT'den küçük olmalı (yoksa Binance'teki yedek "
                          "stop uzatılmış zarar kesten önce satar)")
        if self.pnl_board_sec < 3 or self.pnl_board_minutes <= 0:
            errors.append("PNL_BOARD_SEC en az 3, PNL_BOARD_MINUTES sıfırdan büyük olmalı")
        if self.bnb_topup_usdt < 0:
            errors.append("BNB_TOPUP_USDT 0 (kapalı) veya pozitif olmalı")
        if errors:
            raise ConfigError("Ayar hataları:\n  - " + "\n  - ".join(errors))


SETTINGS_FILE = "ayarlar.env"   # GitHub'daki ayarlar (gizli bilgi İÇERMEZ); aynı klasördeki .env bunları ezer


def load_config(env_file: Optional[str] = None, mode_override: Optional[str] = None) -> Config:
    """Ayarları okuyup doğrulanmış bir Config döndürür.

    Öncelik: ortam değişkenleri > .env (sunucuda; API anahtarı ve Telegram token'ı burada, GitHub'a yüklenmez) >
    aynı klasördeki ayarlar.env (GitHub'daki strateji / risk ayarları) > koddaki varsayılanlar.
    """
    env_path = Path(env_file) if env_file else BASE_DIR / ".env"
    for path in (env_path, env_path.parent / SETTINGS_FILE):
        if path.exists():
            load_dotenv(path, override=False)   # Önce yüklenen kazanır

    mode = (mode_override or _env_str("TRADING_MODE", "paper")).lower()
    loss_pct, legacy_usdt, notes = _loss_pct_setting(_env_float("START_CAPITAL_USDT", 11.0))

    cfg = Config(
        binance_api_key=_env_str("BINANCE_API_KEY"),
        binance_api_secret=_env_str("BINANCE_API_SECRET"),
        binance_base_url=_env_str("BINANCE_BASE_URL", "https://api.binance.com").rstrip("/"),
        telegram_bot_token=_env_str("TELEGRAM_BOT_TOKEN"),
        telegram_chat_id=_env_str("TELEGRAM_CHAT_ID"),
        trading_mode=mode,
        log_level=_env_str("LOG_LEVEL", "INFO").upper(),
        quote_asset=_env_str("QUOTE_ASSET", "USDT").upper(),
        start_capital=_env_float("START_CAPITAL_USDT", 11.0),
        capital_usage_pct=_env_float("CAPITAL_USAGE_PCT", 100.0),
        max_open_positions=_env_int("MAX_OPEN_POSITIONS", 3),
        max_total_loss_pct=loss_pct,
        legacy_loss_usdt=legacy_usdt,
        take_profit_pct=_env_float("TAKE_PROFIT_PCT", 15.0),
        stop_loss_pct=_env_float("STOP_LOSS_PCT", 10.0),
        trailing_activation_pct=_env_float("TRAILING_ACTIVATION_PCT", 10.0),
        trailing_floor_pct=_env_float("TRAILING_FLOOR_PCT", 5.0),
        trailing_dynamic=_env_bool("TRAILING_DYNAMIC", False),
        fee_rate=_env_float("FEE_RATE", 0.001),
        max_hold_minutes=_env_int("MAX_HOLD_MINUTES", 0),
        min_notional_safety=_env_float("MIN_NOTIONAL_SAFETY", 1.05),
        max_dust_pct=_env_float("MAX_DUST_PCT", 0.5),
        symbol_cooldown_minutes=_env_int("SYMBOL_COOLDOWN_MINUTES", 60),
        scan_interval_sec=_env_int("SCAN_INTERVAL_SEC", 30),
        position_check_sec=_env_int("POSITION_CHECK_SEC", 5),
        status_report_minutes=_env_int("STATUS_REPORT_MINUTES", 60),
        min_quote_volume_24h=_env_float("MIN_QUOTE_VOLUME_24H", 3_000_000),
        min_24h_drop_pct=_env_float("MIN_24H_DROP_PCT", 2.0),
        max_24h_drop_pct=_env_float("MAX_24H_DROP_PCT", 30.0),
        min_24h_range_pct=_env_float("MIN_24H_RANGE_PCT", 4.0),
        max_candidates=_env_int("MAX_CANDIDATES", 15),
        kline_interval=_env_str("KLINE_INTERVAL", "5m"),
        min_dip_pct=_env_float("MIN_DIP_PCT", 3.0),
        min_retrace=_env_float("MIN_RETRACE", 0.15),
        max_retrace=_env_float("MAX_RETRACE", 0.60),
        rsi_period=_env_int("RSI_PERIOD", 14),
        rsi_oversold=_env_float("RSI_OVERSOLD", 35.0),
        rsi_entry_min=_env_float("RSI_ENTRY_MIN", 40.0),
        rsi_entry_max=_env_float("RSI_ENTRY_MAX", 65.0),
        min_volume_ratio=_env_float("MIN_VOLUME_RATIO", 1.0),
        btc_filter=_env_bool("BTC_FILTER", True),
        btc_max_1h_drop_pct=_env_float("BTC_MAX_1H_DROP_PCT", 1.5),
        excluded_assets=DEFAULT_EXCLUDED_ASSETS | _env_set("EXCLUDED_ASSETS"),
        backup_stop_enabled=_env_bool("BACKUP_STOP_ENABLED", True),
        backup_stop_pct=_env_float("BACKUP_STOP_PCT", 12.0),
        backup_stop_limit_gap_pct=_env_float("BACKUP_STOP_LIMIT_GAP_PCT", 1.0),
        breakeven_enabled=_env_bool("BREAKEVEN_ENABLED", True),
        breakeven_trigger_pct=_env_float("BREAKEVEN_TRIGGER_PCT", 5.0),
        breakeven_floor_pct=_env_float("BREAKEVEN_FLOOR_PCT", 0.3),
        btc_crash_exit=_env_bool("BTC_CRASH_EXIT", False),
        btc_crash_drop_pct=_env_float("BTC_CRASH_DROP_PCT", 2.0),
        btc_crash_window_min=_env_int("BTC_CRASH_WINDOW_MIN", 15),
        use_websocket=_env_bool("USE_WEBSOCKET", True),
        binance_ws_url=_env_str("BINANCE_WS_URL", "wss://stream.binance.com:9443/ws"),
        ws_position_check_sec=_env_float("WS_POSITION_CHECK_SEC", 1.0),
        outage_alert_sec=_env_int("OUTAGE_ALERT_SEC", 120),
        wait_for_network=_env_bool("WAIT_FOR_NETWORK", True),
        telegram_queue_max=_env_int("TELEGRAM_QUEUE_MAX", 300),
        telegram_commands=_env_bool("TELEGRAM_COMMANDS", True),
        command_pin=_env_str("COMMAND_PIN"),
        show_try=_env_bool("SHOW_TRY", True),
        daily_report_time=_env_str("DAILY_REPORT_TIME", "23:55"),
        weekly_report=_env_bool("WEEKLY_REPORT", True),
        quiet_hours=_env_str("QUIET_HOURS"),
        max_spread_pct=_env_float("MAX_SPREAD_PCT", 0.3),
        slippage_warn_pct=_env_float("SLIPPAGE_WARN_PCT", 0.5),
        delist_filter=_env_bool("DELIST_FILTER", True),
        min_listing_days=_env_int("MIN_LISTING_DAYS", 14),
        pump_filter_pct=_env_float("PUMP_FILTER_PCT", 50.0),
        pump_lookback_days=_env_int("PUMP_LOOKBACK_DAYS", 3),
        min_signal_score=_env_float("MIN_SIGNAL_SCORE", 0.0),
        min_room_ratio=_env_float("MIN_ROOM_RATIO", 0.0),
        strategy=_env_str("STRATEGY", "rebound").lower(),
        min_24h_gain_pct=_env_float("MIN_24H_GAIN_PCT", 2.0),
        max_24h_gain_pct=_env_float("MAX_24H_GAIN_PCT", 25.0),
        trend_pullback_min_pct=_env_float("TREND_PULLBACK_MIN_PCT", 1.0),
        trend_pullback_max_pct=_env_float("TREND_PULLBACK_MAX_PCT", 5.0),
        breakout_lookback_bars=_env_int("BREAKOUT_LOOKBACK_BARS", 48),
        breakout_volume_ratio=_env_float("BREAKOUT_VOLUME_RATIO", 2.0),
        swing_lookback_hours=_env_int("SWING_LOOKBACK_HOURS", 72),
        swing_volume_ratio=_env_float("SWING_VOLUME_RATIO", 1.5),
        swing_pullback_min_pct=_env_float("SWING_PULLBACK_MIN_PCT", 4.0),
        swing_pullback_max_pct=_env_float("SWING_PULLBACK_MAX_PCT", 12.0),
        rotation_top_n=_env_int("ROTATION_TOP_N", 3),
        rotation_lookback_days=_env_int("ROTATION_LOOKBACK_DAYS", 28),
        rotation_days=_env_int("ROTATION_DAYS", 7),
        rotation_btc_ma_days=_env_int("ROTATION_BTC_MA_DAYS", 50),
        rotation_universe=_env_int("ROTATION_UNIVERSE", 30),
        rotation_coins=_env_str("ROTATION_COINS", ""),
        mr_band_std=_env_float("MR_BAND_STD", 2.0),
        mr_universe=_env_int("MR_UNIVERSE", 20),
        intraday_coins=_env_str("INTRADAY_COINS", DEFAULT_INTRADAY_COINS),
        intraday_universe=_env_int("INTRADAY_UNIVERSE", 10),
        intraday_tactic=_env_str("INTRADAY_TACTIC", "vwap").lower(),
        intraday_band_std=_env_float("INTRADAY_BAND_STD", 2.0),
        intraday_rsi2_max=_env_float("INTRADAY_RSI2_MAX", 10.0),
        intraday_orb_minutes=_env_int("INTRADAY_ORB_MINUTES", 60),
        intraday_breakout_bars=_env_int("INTRADAY_BREAKOUT_BARS", 48),
        intraday_volume_ratio=_env_float("INTRADAY_VOLUME_RATIO", 1.5),
        intraday_trend_filter=_env_bool("INTRADAY_TREND_FILTER", True),
        intraday_min_atr_pct=_env_float("INTRADAY_MIN_ATR_PCT", 0.1),
        futures_coins=_env_str("FUTURES_COINS", DEFAULT_FUTURES_COINS),
        futures_tactic=_env_str("FUTURES_TACTIC", "crash").lower(),
        futures_crash_hours=_env_int("FUTURES_CRASH_HOURS", 4),
        futures_crash_drop_pct=_env_float("FUTURES_CRASH_DROP_PCT", 10.0),
        futures_crash_liq=_env_bool("FUTURES_CRASH_LIQ", False),
        futures_crash_extra=canonical_crash_extra(_env_str("FUTURES_CRASH_EXTRA", "")),
        futures_crash_z=_env_float("FUTURES_CRASH_Z", 0.0),
        futures_crash_z_min_pct=_env_float("FUTURES_CRASH_Z_MIN_PCT", 3.0),
        futures_confirm=_env_str("FUTURES_CONFIRM", "close").lower(),
        futures_confirm_bars=_env_int("FUTURES_CONFIRM_BARS", 12),
        futures_confirm_volume_ratio=_env_float("FUTURES_CONFIRM_VOLUME_RATIO", 3.0),
        futures_pump_rules=canonical_crash_extra(_env_str("FUTURES_PUMP_RULES", "")),
        futures_bb=_env_str("FUTURES_BB", "off").lower(),
        futures_bb_std=_env_float("FUTURES_BB_STD", 2.0),
        futures_bb_rsi_low=_env_float("FUTURES_BB_RSI_LOW", 25.0),
        futures_bb_rsi_high=_env_float("FUTURES_BB_RSI_HIGH", 75.0),
        futures_breakout=_env_bool("FUTURES_BREAKOUT", False),
        futures_breakout_volume_ratio=_env_float("FUTURES_BREAKOUT_VOLUME_RATIO", 3.0),
        futures_breakout_hours=_env_int("FUTURES_BREAKOUT_HOURS", 4),
        futures_funding=_env_bool("FUTURES_FUNDING", False),
        futures_funding_rate_pct=_env_float("FUTURES_FUNDING_RATE_PCT", -0.10),
        futures_funding_rules=canonical_crash_extra(_env_str("FUTURES_FUNDING_RULES", "1:5")),
        futures_pullback=_env_bool("FUTURES_PULLBACK", False),
        futures_pullback_rsi=_env_float("FUTURES_PULLBACK_RSI", 25.0),
        futures_pullback_ema=_env_int("FUTURES_PULLBACK_EMA", 200),
        futures_entry_order=_env_str("FUTURES_ENTRY_ORDER", "market").lower(),
        futures_limit_offset_pct=_env_float("FUTURES_LIMIT_OFFSET_PCT", 0.05),
        futures_limit_ttl_min=_env_int("FUTURES_LIMIT_TTL_MIN", 3),
        futures_max_positions=_env_int("FUTURES_MAX_POSITIONS", 1),
        futures_extra_breadth=_env_int("FUTURES_EXTRA_BREADTH", 8),
        futures_isolated_size_pct=_env_float("FUTURES_ISOLATED_SIZE_PCT", 100.0),
        futures_isolated_breadth=_env_int("FUTURES_ISOLATED_BREADTH", 2),
        futures_recent_size_pct=_env_float("FUTURES_RECENT_SIZE_PCT", 100.0),
        futures_recent_drop_pct=_env_float("FUTURES_RECENT_DROP_PCT", 2.4),
        futures_basis_size_pct=_env_float("FUTURES_BASIS_SIZE_PCT", 100.0),
        futures_basis_deep_pct=_env_float("FUTURES_BASIS_DEEP_PCT", 0.5),
        futures_quality_size_pct=_env_float("FUTURES_QUALITY_SIZE_PCT", 100.0),
        futures_quality_cut_pct=_env_float("FUTURES_QUALITY_CUT_PCT", 60.0),
        futures_big_account_usdt=_env_float("FUTURES_BIG_ACCOUNT_USDT", 0.0),
        futures_quality_roundup=_env_bool("FUTURES_QUALITY_ROUNDUP", False),
        futures_extra_size_pct=_env_float("FUTURES_EXTRA_SIZE_PCT", 100.0),
        futures_reentry_breadth=_env_int("FUTURES_REENTRY_BREADTH", 0),
        futures_wave_rules=canonical_crash_extra(_env_str("FUTURES_WAVE_RULES", "")),
        futures_wave_breadth=_env_int("FUTURES_WAVE_BREADTH", 12),
        futures_extra_be_trigger_pct=_env_float("FUTURES_EXTRA_BE_TRIGGER_PCT", 0.0),
        futures_extra_hold_minutes=_env_int("FUTURES_EXTRA_HOLD_MINUTES", 0),
        futures_wave_hold_minutes=_env_int("FUTURES_WAVE_HOLD_MINUTES", 0),
        futures_wave_hold_breadth=_env_int("FUTURES_WAVE_HOLD_BREADTH", 8),
        futures_dd_scale_pct=_env_float("FUTURES_DD_SCALE_PCT", 0.0),
        futures_dd_scale_size_pct=_env_float("FUTURES_DD_SCALE_SIZE_PCT", 60.0),
        futures_day_brake_pct=_env_float("FUTURES_DAY_BRAKE_PCT", 0.0),
        futures_day_brake_size_pct=_env_float("FUTURES_DAY_BRAKE_SIZE_PCT", 50.0),
        futures_bear_size_pct=_env_float("FUTURES_BEAR_SIZE_PCT", 100.0),
        futures_bear_sma_days=_env_int("FUTURES_BEAR_SMA_DAYS", 100),
        futures_guard_pct=_env_float("FUTURES_GUARD_PCT", 0.0),
        futures_guard_size_pct=_env_float("FUTURES_GUARD_SIZE_PCT", 60.0),
        futures_bounce_calm_pct=_env_float("FUTURES_BOUNCE_CALM_PCT", 0.0),
        futures_bounce_boost_pct=_env_float("FUTURES_BOUNCE_BOOST_PCT", 0.0),
        futures_bounce_boost_size_pct=_env_float("FUTURES_BOUNCE_BOOST_SIZE_PCT", 150.0),
        futures_small_tp_x=_env_float("FUTURES_SMALL_TP_X", 0.0),
        futures_small_tp_pct=_env_float("FUTURES_SMALL_TP_PCT", 5.0),
        futures_extra_min_x=_env_float("FUTURES_EXTRA_MIN_X", 0.0),
        futures_extra_deep_x=_env_float("FUTURES_EXTRA_DEEP_X", 0.0),
        futures_fall7_pct=_env_float("FUTURES_FALL7_PCT", 0.0),
        futures_fall7_size_pct=_env_float("FUTURES_FALL7_SIZE_PCT", 60.0),
        futures_fall7_exempt_x=_env_float("FUTURES_FALL7_EXEMPT_X", 0.0),
        futures_fall7_btc_pct=_env_float("FUTURES_FALL7_BTC_PCT", 0.0),
        futures_fall7_btc_first_x=_env_float("FUTURES_FALL7_BTC_FIRST_X", 0.0),
        futures_streak_trades=_env_int("FUTURES_STREAK_TRADES", 10),
        futures_streak_cold_pct=_env_float("FUTURES_STREAK_COLD_PCT", -1.0),
        futures_streak_cold_size_pct=_env_float("FUTURES_STREAK_COLD_SIZE_PCT", 100.0),
        futures_streak_hot_pct=_env_float("FUTURES_STREAK_HOT_PCT", 0.8),
        futures_streak_hot_size_pct=_env_float("FUTURES_STREAK_HOT_SIZE_PCT", 100.0),
        futures_streak_hot_deep_size_pct=_env_float("FUTURES_STREAK_HOT_DEEP_SIZE_PCT", 100.0),
        futures_streak_hot_deep_tp_pct=_env_float("FUTURES_STREAK_HOT_DEEP_TP_PCT", 0.0),
        futures_streak_hot_brake=_env_bool("FUTURES_STREAK_HOT_BRAKE", False),
        futures_streak_hot_brake_max_pct=_env_float("FUTURES_STREAK_HOT_BRAKE_MAX_PCT", 0.0),
        futures_streak_hot_be_pct=_env_float("FUTURES_STREAK_HOT_BE_PCT", 0.0),
        futures_be_reentry_x=_env_float("FUTURES_BE_REENTRY_X", 0.0),
        futures_be_reentry_size_pct=_env_float("FUTURES_BE_REENTRY_SIZE_PCT", 100.0),
        futures_extra_deep_size_pct=_env_float("FUTURES_EXTRA_DEEP_SIZE_PCT", 150.0),
        futures_cushion_x=_env_float("FUTURES_CUSHION_X", 0.0),
        futures_cushion_size_pct=_env_float("FUTURES_CUSHION_SIZE_PCT", 112.5),
        futures_support_size_pct=_env_float("FUTURES_SUPPORT_SIZE_PCT", 100.0),
        futures_support_days=_env_int("FUTURES_SUPPORT_DAYS", 30),
        futures_support_zone_pct=_env_float("FUTURES_SUPPORT_ZONE_PCT", 5.0),
        futures_depth_cap_pct=_env_float("FUTURES_DEPTH_CAP_PCT", 0.0),
        futures_depth_cap_deep_pct=_env_float("FUTURES_DEPTH_CAP_DEEP_PCT", 0.0),
        futures_depth_deep_x=_env_float("FUTURES_DEPTH_DEEP_X", 2.0),
        futures_backtest_depth=_env_bool("FUTURES_BACKTEST_DEPTH", True),
        futures_leverage=_env_int("FUTURES_LEVERAGE", 2),
        futures_margin_usage_pct=_env_float("FUTURES_MARGIN_USAGE_PCT", 95.0),
        futures_volume_ratio=_env_float("FUTURES_VOLUME_RATIO", 2.5),
        futures_liq_source=_env_str("FUTURES_LIQ_SOURCE", "proxy").lower(),
        futures_liq_ratio=_env_float("FUTURES_LIQ_RATIO", 3.0),
        futures_liq_min_usdt=_env_float("FUTURES_LIQ_MIN_USDT", 100_000.0),
        futures_div_oversold=_env_float("FUTURES_DIV_OVERSOLD", 40.0),
        futures_div_rise=_env_float("FUTURES_DIV_RISE", 3.0),
        futures_btc_trend=_env_bool("FUTURES_BTC_TREND", True),
        futures_sides=_env_str("FUTURES_SIDES", "both").lower(),
        futures_tp_order=_env_str("FUTURES_TP_ORDER", "limit").lower(),
        futures_taker_fee=_env_float("FUTURES_TAKER_FEE", 0.0005),
        futures_maker_fee=_env_float("FUTURES_MAKER_FEE", 0.0002),
        futures_slippage_pct=_env_float("FUTURES_SLIPPAGE_PCT", 0.02),
        futures_mmr_pct=_env_float("FUTURES_MMR_PCT", 0.5),
        futures_exchange_stop=_env_bool("FUTURES_EXCHANGE_STOP", True),
        futures_fast_entry=_env_bool("FUTURES_FAST_ENTRY", False),
        futures_minute_scan=_env_bool("FUTURES_MINUTE_SCAN", False),
        futures_snapshot_scan=_env_bool("FUTURES_SNAPSHOT_SCAN", False),
        futures_universe=_env_int("FUTURES_UNIVERSE", 0),
        futures_universe_with_list=_env_bool("FUTURES_UNIVERSE_WITH_LIST", True),
        futures_universe_min_age_days=_env_int("FUTURES_UNIVERSE_MIN_AGE_DAYS", 1095),
        futures_universe_avg_days=_env_int("FUTURES_UNIVERSE_AVG_DAYS", 180),
        futures_universe_mode=_env_str("FUTURES_UNIVERSE_MODE", "avg").lower(),
        futures_trailing=_env_bool("FUTURES_TRAILING", False),
        futures_trailing_act_pct=_env_float("FUTURES_TRAILING_ACT_PCT", 3.0),
        futures_trailing_gap_pct=_env_float("FUTURES_TRAILING_GAP_PCT", 1.5),
        futures_data_url=_env_str("FUTURES_DATA_URL", "https://data.binance.vision"),
        signal_confirm_scans=_env_int("SIGNAL_CONFIRM_SCANS", 1),
        min_atr_pct=_env_float("MIN_ATR_PCT", 0.25),
        max_atr_pct=_env_float("MAX_ATR_PCT", 4.0),
        regime_filter=_env_bool("REGIME_FILTER", True),
        regime_skip_weak=_env_bool("REGIME_SKIP_WEAK", False),
        equity_log_minutes=_env_int("EQUITY_LOG_MINUTES", 15),
        bnb_fee_check=_env_bool("BNB_FEE_CHECK", True),
        bnb_min_trades=_env_int("BNB_MIN_TRADES", 20),
        bnb_fees=_env_bool("BNB_FEES", False),
        notify_mode=_env_str("NOTIFY_MODE", "all").lower(),
        service_name=_env_str("SERVICE_NAME", "tradebot.service"),
        ip_check_minutes=_env_int("IP_CHECK_MINUTES", 10),
        startup_retry_minutes=_env_int("STARTUP_RETRY_MINUTES", 2),
        spread_filter=_env_bool("SPREAD_FILTER", True),
        fakeout_filter=_env_bool("FAKEOUT_FILTER", False),
        vwap_filter=_env_bool("VWAP_FILTER", False),
        vwap_bars=_env_int("VWAP_BARS", 48),
        overheat_filter=_env_bool("OVERHEAT_FILTER", False),
        overheat_pct=_env_float("OVERHEAT_PCT", 10.0),
        overheat_minutes=_env_int("OVERHEAT_MINUTES", 60),
        ob_wall_filter=_env_bool("OB_WALL_FILTER", False),
        ob_band_pct=_env_float("OB_BAND_PCT", 1.0),
        ob_wall_ratio=_env_float("OB_WALL_RATIO", 10.0),
        ob_imbalance_filter=_env_bool("OB_IMBALANCE_FILTER", False),
        ob_imbalance_ratio=_env_float("OB_IMBALANCE_RATIO", 5.0),
        tape_filter=_env_bool("TAPE_FILTER", False),
        tape_seconds=_env_int("TAPE_SECONDS", 60),
        tape_min_buy_ratio=_env_float("TAPE_MIN_BUY_RATIO", 0.55),
        daily_loss_limit_pct=_env_float("DAILY_LOSS_LIMIT_PCT", 0.0),
        daily_profit_target_pct=_env_float("DAILY_PROFIT_TARGET_PCT", 0.0),
        loss_streak_limit=_env_int("LOSS_STREAK_LIMIT", 0),
        loss_streak_pause_hours=_env_float("LOSS_STREAK_PAUSE_HOURS", 4.0),
        coin_sl_limit=_env_int("COIN_SL_LIMIT", 3),
        slippage_alert_pct=_env_float("SLIPPAGE_ALERT_PCT", 0.3),
        atr_targets=_env_bool("ATR_TARGETS", False),
        atr_tp_mult=_env_float("ATR_TP_MULT", 3.0),
        atr_sl_mult=_env_float("ATR_SL_MULT", 2.0),
        atr_tp_min_pct=_env_float("ATR_TP_MIN_PCT", 1.0),
        atr_tp_max_pct=_env_float("ATR_TP_MAX_PCT", 15.0),
        atr_sl_min_pct=_env_float("ATR_SL_MIN_PCT", 1.0),
        tp_extend=_env_bool("TP_EXTEND", False),
        tp_extend_gap_pct=_env_float("TP_EXTEND_GAP_PCT", 0.5),
        dca_mode=_env_str("DCA_MODE", "off").lower(),
        dca_trigger_pct=_env_float("DCA_TRIGGER_PCT", 5.0),
        pyramid_mode=_env_str("PYRAMID_MODE", "off").lower(),
        pyramid_trigger_pct=_env_float("PYRAMID_TRIGGER_PCT", 3.0),
        time_exit_mode=_env_str("TIME_EXIT_MODE", "off").lower(),
        time_exit_minutes=_env_int("TIME_EXIT_MINUTES", 180),
        time_exit_band_pct=_env_float("TIME_EXIT_BAND_PCT", 0.5),
        escape_mode=_env_str("ESCAPE_MODE", "off").lower(),
        escape_trigger_pct=_env_float("ESCAPE_TRIGGER_PCT", 4.0),
        escape_volume_ratio=_env_float("ESCAPE_VOLUME_RATIO", 1.5),
        trailing_buy=_env_bool("TRAILING_BUY", False),
        trailing_buy_pct=_env_float("TRAILING_BUY_PCT", 0.3),
        trailing_buy_minutes=_env_int("TRAILING_BUY_MINUTES", 15),
        signal_approval=_env_str("SIGNAL_APPROVAL", "off").lower(),
        approval_atr_pct=_env_float("APPROVAL_ATR_PCT", 3.0),
        approval_liq_usdt=_env_float("APPROVAL_LIQ_USDT", 100_000.0),
        approval_timeout_sec=_env_int("APPROVAL_TIMEOUT_SEC", 120),
        liq_feed=_env_bool("LIQ_FEED", False),
        liq_alert_usdt=_env_float("LIQ_ALERT_USDT", 0.0),
        rsi_div_alerts=_env_bool("RSI_DIV_ALERTS", False),
        rsi_div_scan_minutes=_env_int("RSI_DIV_SCAN_MINUTES", 60),
        rsi_div_oversold=_env_float("RSI_DIV_OVERSOLD", 35.0),
        rsi_div_rise=_env_float("RSI_DIV_RISE", 3.0),
        rsi_div_universe=_env_int("RSI_DIV_UNIVERSE", 30),
        rsi_div_trend_filter=_env_bool("RSI_DIV_TREND_FILTER", False),
        rsi_div_trade=_env_str("RSI_DIV_TRADE", "off").lower(),
        rsi_div_tp_pct=_env_float("RSI_DIV_TP_PCT", 0.0),
        rsi_div_sl_pct=_env_float("RSI_DIV_SL_PCT", 0.0),
        rsi_div_filter=_env_bool("RSI_DIV_FILTER", False),
        stale_exit_minutes=_env_int("STALE_EXIT_MINUTES", 0),
        stale_exit_peak_pct=_env_float("STALE_EXIT_PEAK_PCT", 1.0),
        loss_cooldown_minutes=_env_int("LOSS_COOLDOWN_MINUTES", 0),
        prior_trend_filter=_env_bool("PRIOR_TREND_FILTER", False),
        sl_extend=_env_bool("SL_EXTEND", False),
        sl_extend_pct=_env_float("SL_EXTEND_PCT", 1.5),
        pnl_board_sec=_env_int("PNL_BOARD_SEC", 5),
        pnl_board_minutes=_env_int("PNL_BOARD_MINUTES", 30),
        bnb_topup_usdt=_env_float("BNB_TOPUP_USDT", 6.0),
    )
    cfg.validate()
    notes += _setting_notes(cfg)
    return replace(cfg, notes=tuple(notes)) if notes else cfg


DEFAULT_MAX_TOTAL_LOSS_PCT = 45.0  # 11 USDT sermayede ≈ 5 USDT


def _loss_pct_setting(start_capital: float) -> Tuple[float, Optional[float], List[str]]:
    """Kill-switch ayarını okur: (yüzde, eski USDT değeri veya None, uyarılar).

    - MAX_TOTAL_LOSS_PCT yazılıysa o geçerlidir (eski USDT satırı yok sayılır).
    - Yalnızca eski MAX_TOTAL_LOSS_USDT varsa o USDT tutarı aynen korunur (bkz. Config.loss_limit);
      yüzde değeri yalnızca sermaye bilinmeyen yerlerde (backtest, self-test) gösterim içindir.
    - Hiçbiri yoksa varsayılan %45.
    """
    notes: List[str] = []
    has_pct = (os.getenv("MAX_TOTAL_LOSS_PCT") or "").strip() != ""
    has_usdt = (os.getenv("MAX_TOTAL_LOSS_USDT") or "").strip() != ""
    if has_pct:
        if has_usdt:
            notes.append("MAX_TOTAL_LOSS_USDT artık kullanılmıyor (MAX_TOTAL_LOSS_PCT geçerli); "
                         ".env'den bu satırı silebilirsiniz.")
        return _env_float("MAX_TOTAL_LOSS_PCT", DEFAULT_MAX_TOTAL_LOSS_PCT), None, notes
    if has_usdt:
        usdt = _env_float("MAX_TOTAL_LOSS_USDT", 0.0)
        pct = round(usdt / start_capital * 100, 2) if start_capital > 0 else DEFAULT_MAX_TOTAL_LOSS_PCT
        notes.append(f"Eski ayar MAX_TOTAL_LOSS_USDT={usdt:g} kullanılıyor: kill-switch şimdilik sabit "
                     f"{usdt:g} USDT (sermaye eklenirse aynı oranda büyür). Yüzdeye geçmek için .env'de bu "
                     f"satırı silip MAX_TOTAL_LOSS_PCT=45 gibi bir değer yazın "
                     f"({start_capital:g} USDT'de {usdt:g} USDT ≈ %{pct:g}).")
        return pct, usdt, notes
    return DEFAULT_MAX_TOTAL_LOSS_PCT, None, notes


def _setting_notes(cfg: Config) -> List[str]:
    """Hata sayılmayan ama işe yaramayan ayar birleşimleri için uyarılar."""
    notes: List[str] = []
    from risk import breakeven_effective  # risk config'i içe aktarmaz; döngüsel bağımlılık yok
    if cfg.rsi_div_trade != "off" and (is_rotation(cfg.strategy) or cfg.strategy == "rsi_divergence"):
        why = ("rotasyon pozisyonları haftalık sıralamaya göre yönetir" if is_rotation(cfg.strategy)
               else "strateji zaten uyumsuzlukla alıyor")
        notes.append(f"RSI_DIV_TRADE={cfg.rsi_div_trade} ana stratejinin YANINDA uyumsuzluk alımı içindir; "
                     f"STRATEGY={cfg.strategy} iken etkisi yok ({why}).")
    if is_long_horizon(cfg.strategy):
        short = short_exit_settings(cfg)
        if short:
            notes.append(f"STRATEGY={cfg.strategy} 1 saatlik mumlarla 1-5 gün süren işlemler içindir ama çıkış "
                         f"ayarlarınız kısa vadeli: {', '.join(short)}. Bu ayarlar işlemleri hareket başlamadan "
                         f"kapatır. Önerilen: " + " ".join(
                             f"{k}={max(v, cfg.max_24h_gain_pct) if k == 'MAX_24H_GAIN_PCT' else v:g}"
                             for k, v in SWING_EXIT_PROFILE.items()))
        filters = short_entry_filters(cfg)
        if filters:
            notes.append(f"STRATEGY={cfg.strategy} ile şu giriş filtreleri sinyalleri gereksiz yere eleyebilir: "
                         f"{'; '.join(filters)}.")
    # Büyük Kâr Al (ör. turnuvadaki "trend" çıkışları: +%12 / 5 gün) uyarılmaz: iki ayrı 3 yıllık dönemde
    # ortalamaya dönüşte küçük hedeften iyi sonuç verdi. Süre sınırının hiç olmaması ise dönmeyen düşüşte bekletir.
    if is_mean_reversion(cfg.strategy) and cfg.max_hold_minutes <= 0:
        notes.append(f"STRATEGY={cfg.strategy} düşüş sonrası dönüşü saatler-günler içinde bekler; MAX_HOLD_MINUTES=0 "
                     "(süre sınırı yok) dönmeyen düşüşte pozisyonu süresiz tutar. Önerilen: " + " ".join(
                         f"{k}={v:g}" for k, v in MEAN_REVERSION_PROFILE.items()))
    if is_intraday(cfg.strategy):
        if cfg.max_hold_minutes <= 0 or cfg.max_hold_minutes > 1440:
            notes.append(f"STRATEGY=intraday gün içi al-sat içindir; MAX_HOLD_MINUTES={cfg.max_hold_minutes} işlemi "
                         f"günlerce tutabilir. Önerilen: MAX_HOLD_MINUTES={INTRADAY_PROFILE['MAX_HOLD_MINUTES']:g}")
        if cfg.take_profit_pct > 5 or cfg.stop_loss_pct > 5:
            notes.append(f"STRATEGY=intraday en büyük coinlerde işlem yapar; bunlar gün içinde nadiren %5 oynar "
                         f"(TAKE_PROFIT_PCT={cfg.take_profit_pct:g}, STOP_LOSS_PCT={cfg.stop_loss_pct:g}). Önerilen: "
                         + " ".join(f"{k}={v:g}" for k, v in INTRADAY_PROFILE.items()))
        below = [t for t in intraday_tactic_list(cfg) if t in INTRADAY_BELOW_VWAP_TACTICS]
        if cfg.vwap_filter and below:
            notes.append(f"VWAP_FILTER=true fiyat VWAP'ın altındayken alımı engeller; INTRADAY_TACTIC={','.join(below)} "
                         f"tam da düşüşte (VWAP altında) alır, bu yüzden çok az sinyal kalır. VWAP_FILTER=false önerilir.")
    if is_futures(cfg.strategy):
        # Yalnız etkisiz ya da birbiriyle çelişen ayarlar (bot.log'a yazılır; açılışta Telegram'a gönderilmez). Kuralların
        # açıklamaları ve test sonuçları README ile ayarlar.env'de.
        if cfg.futures_max_positions > 1 and cfg.futures_universe <= 0 and cfg.futures_tactic == "crash":
            notes.append("Dalga modu yalnızca FUTURES_COINS listesinde: genişlik eşikleri (≥8 coin) liste + en hacimli "
                         "20 köklü coin (~25 coin) için seçildi; 10 coinlik listede ek pozisyon çok seyrek açılır.")
        if cfg.futures_reentry_breadth > 0 and cfg.loss_cooldown_minutes <= cfg.symbol_cooldown_minutes:
            notes.append(f"FUTURES_REENTRY_BREADTH={cfg.futures_reentry_breadth}: LOSS_COOLDOWN_MINUTES="
                         f"{cfg.loss_cooldown_minutes} olduğu için zarar sonrası ayrı bir bekleme yok, bu ayar etkisiz.")
        if not futures_wave_rules(cfg) and (cfg.futures_wave_rules or "").strip():
            notes.append("FUTURES_WAVE_RULES yazılı ama kullanılmıyor: dalga eşikleri yalnızca çöküş taktiğinde ve sabit "
                         "yüzdelerle (FUTURES_CRASH_Z=0) çalışır.")
        xbe = cfg.futures_extra_be_trigger_pct
        if xbe > 0 and (cfg.futures_max_positions <= 1 or not cfg.breakeven_enabled):
            notes.append(f"FUTURES_EXTRA_BE_TRIGGER_PCT={xbe:g} (Faz 8) etkisiz: ek pozisyon yalnızca dalga modunda "
                         f"(FUTURES_MAX_POSITIONS > 1) açılır ve başabaş kalkanı açık olmalı.")
        elif xbe > 0 and xbe >= cfg.breakeven_trigger_pct:
            notes.append(f"FUTURES_EXTRA_BE_TRIGGER_PCT={xbe:g} ana başabaş tetiğinden (BREAKEVEN_TRIGGER_PCT="
                         f"{cfg.breakeven_trigger_pct:g}) küçük değil: ek pozisyonlar ilk pozisyondan önce korunmaz.")
        if cfg.futures_extra_hold_minutes > 0 and cfg.futures_max_positions <= 1:
            notes.append(f"FUTURES_EXTRA_HOLD_MINUTES={cfg.futures_extra_hold_minutes} (Faz 9) etkisiz: ek pozisyon "
                         f"yalnızca dalga modunda (FUTURES_MAX_POSITIONS > 1) açılır.")
        if cfg.futures_fall7_exempt_x > 0 and cfg.futures_fall7_pct <= 0:
            notes.append(f"FUTURES_FALL7_EXEMPT_X={cfg.futures_fall7_exempt_x:g} etkisiz: düşen bıçak kuralı kapalı "
                         f"(FUTURES_FALL7_PCT=0), küçültülen pozisyon yok.")
        if cfg.futures_fall7_btc_first_x > 0 and (cfg.futures_fall7_btc_pct <= 0 or cfg.futures_fall7_pct <= 0):
            notes.append(f"FUTURES_FALL7_BTC_FIRST_X={cfg.futures_fall7_btc_first_x:g} etkisiz: BTC haftası ölçüsü için "
                         f"düşen bıçak (FUTURES_FALL7_PCT) ve BTC eşiği (FUTURES_FALL7_BTC_PCT) açık olmalı.")
        streak_on = futures_streak_on(cfg)
        if streak_on and cfg.futures_max_positions <= 1:
            notes.append("FUTURES_STREAK_* (seri) etkisiz: yalnız ek pozisyonlara uygulanır, ek pozisyon dalga modunda "
                         "(FUTURES_MAX_POSITIONS > 1) açılır.")
        hot_deep = cfg.futures_streak_hot_deep_size_pct > 100 or cfg.futures_streak_hot_deep_tp_pct > 0
        if hot_deep and cfg.futures_extra_deep_x <= 0:
            notes.append("FUTURES_STREAK_HOT_DEEP_* etkisiz: derin ek pozisyon eşiği (FUTURES_EXTRA_DEEP_X) kapalı.")
        if cfg.futures_be_reentry_x > 0 and (cfg.futures_max_positions <= 1 or not cfg.breakeven_enabled
                                             or cfg.futures_entry_order != "market"):
            notes.append(f"FUTURES_BE_REENTRY_X={cfg.futures_be_reentry_x:g} etkisiz: yeniden giriş dalga modunda "
                         f"(FUTURES_MAX_POSITIONS > 1), başabaş açıkken ve piyasa emriyle girişte (FUTURES_ENTRY_ORDER="
                         f"market) çalışır.")
        if cfg.futures_depth_cap_deep_pct > 0 and cfg.futures_depth_cap_pct <= 0:
            notes.append(f"FUTURES_DEPTH_CAP_DEEP_PCT={cfg.futures_depth_cap_deep_pct:g} etkisiz: derinliğe göre boy "
                         f"kapalı (FUTURES_DEPTH_CAP_PCT=0).")
        if cfg.futures_streak_hot_brake_max_pct > 0 and (not cfg.futures_streak_hot_brake
                                                         or cfg.futures_day_brake_pct <= 0):
            notes.append(f"FUTURES_STREAK_HOT_BRAKE_MAX_PCT={cfg.futures_streak_hot_brake_max_pct:g} etkisiz: sıcak "
                         f"seride fren muafiyeti (FUTURES_STREAK_HOT_BRAKE) ve 24 saat freni (FUTURES_DAY_BRAKE_PCT) "
                         f"açık olmalı.")
        if cfg.futures_streak_hot_be_pct > 0 and not cfg.breakeven_enabled:
            notes.append(f"FUTURES_STREAK_HOT_BE_PCT={cfg.futures_streak_hot_be_pct:g} etkisiz: başabaş kapalı "
                         f"(BREAKEVEN_ENABLED=false).")
        if cfg.futures_fall7_btc_pct > 0 and (cfg.futures_fall7_pct <= 0 or cfg.futures_fall7_exempt_x <= 0):
            notes.append(f"FUTURES_FALL7_BTC_PCT={cfg.futures_fall7_btc_pct:g} etkisiz: düşen bıçak kuralı "
                         f"(FUTURES_FALL7_PCT) ve sert çöküş sınırı (FUTURES_FALL7_EXEMPT_X) açık olmalı.")
        if getattr(cfg, "futures_minute_scan", False) and not futures_scan_shifts(cfg):
            notes.append("FUTURES_MINUTE_SCAN=true ama bu ayarlarla kullanılamıyor, 5 dk'da bir taranır: dakikalık "
                         "tarama yalnızca sade çöküş taktiğinde (ek modül, likidasyon şartı, oynaklık eşiği ve onay "
                         "modu kapalı), piyasa emriyle girişte ve en uzun çöküş penceresi 24 saati aşmıyorken "
                         "çalışır.")
        if getattr(cfg, "futures_snapshot_scan", False) and not futures_snapshot_on(cfg):
            notes.append("FUTURES_SNAPSHOT_SCAN=true ama bu ayarlarla kullanılamıyor (olağan tarama yapılır): anlık "
                         "tarama hızlı giriş açıkken (FUTURES_FAST_ENTRY=true), sade çöküş taktiğinde (ek modül, "
                         "likidasyon şartı, oynaklık eşiği ve onay modu kapalı) ve piyasa emriyle girişte çalışır.")
    if is_rotation(cfg.strategy):
        if cfg.stop_loss_pct < 10:
            notes.append(f"STRATEGY=rotation coinleri haftalarca tutar; STOP_LOSS_PCT={cfg.stop_loss_pct:g} haftalık "
                         f"dalgalanmada bile satar. Rotasyonda zarar kes yalnızca felaket korumasıdır, önerilen: "
                         + " ".join(f"{k}={v:g}" for k, v in ROTATION_PROFILE.items()))
        if cfg.rotation_top_n > cfg.max_open_positions:
            notes.append(f"ROTATION_TOP_N={cfg.rotation_top_n} ama MAX_OPEN_POSITIONS={cfg.max_open_positions}: "
                         f"en fazla {cfg.max_open_positions} coin tutulur.")
        if rotation_hold_count(cfg) < cfg.rotation_top_n:
            notes.append(f"ROTATION_TOP_N={cfg.rotation_top_n} ama ROTATION_COINS'te {rotation_hold_count(cfg)} coin "
                         f"var: en fazla {rotation_hold_count(cfg)} coin tutulur, sermaye onlara bölünür.")
        return notes   # Kâr al / izleyen stop / başabaş rotasyonda kullanılmaz: onlarla ilgili uyarılar anlamsız
    if cfg.regime_skip_weak and not cfg.regime_filter:
        notes.append("REGIME_SKIP_WEAK=true yalnızca REGIME_FILTER=true iken çalışır; şu an etkisi yok.")
    if cfg.breakeven_enabled:
        if not breakeven_effective(cfg):
            first_exit = min(cfg.take_profit_pct, cfg.trailing_activation_pct)
            hint = round(first_exit / 2, 1)
            tip = (f" Örn. BREAKEVEN_TRIGGER_PCT={hint:g} yapın." if hint > cfg.breakeven_floor_pct else "")
            notes.append(f"Başabaş koruması açık ama BREAKEVEN_TRIGGER_PCT ({cfg.breakeven_trigger_pct:g}), "
                         f"izleyen stop / kâr al seviyesinden (+%{first_exit:g}) küçük olmadığı için hiç "
                         f"devreye girmez.{tip}")
    return notes


def short_exit_settings(cfg) -> List[str]:
    """Uzun vadeli strateji için fazla kısa vadeli görünen çıkış ayarları (boş liste = sorun yok)."""
    out: List[str] = []
    if 0 < cfg.max_hold_minutes < 1440:
        out.append(f"MAX_HOLD_MINUTES={cfg.max_hold_minutes} (1 günden kısa)")
    if cfg.take_profit_pct < 6:
        out.append(f"TAKE_PROFIT_PCT={cfg.take_profit_pct:g}")
    if cfg.trailing_activation_pct < 3:
        out.append(f"TRAILING_ACTIVATION_PCT={cfg.trailing_activation_pct:g}")
    if cfg.breakeven_enabled and cfg.breakeven_trigger_pct < 3:
        out.append(f"BREAKEVEN_TRIGGER_PCT={cfg.breakeven_trigger_pct:g}")
    return out


def short_entry_filters(cfg) -> List[str]:
    """Uzun vadeli stratejide sinyalleri gereksiz yere eleyen (çoğu zaman 5 dk stratejisinden kalmış) giriş filtreleri.

    Yalnızca kesin sorunlar: MIN_SIGNAL_SCORE gibi swing taramasının da önerebileceği değerler uyarılmaz.
    """
    out: List[str] = []
    if cfg.strategy == "swing_pullback" and cfg.min_room_ratio > 0:
        need = ((1 + cfg.take_profit_pct / 100) / (1 - cfg.fee_rate) ** 2 - 1) * 100   # strategy.required_move_pct
        max_room = cfg.swing_pullback_max_pct / (100 - cfg.swing_pullback_max_pct) * 100
        if cfg.min_room_ratio * need > max_room:
            out.append(f"MIN_ROOM_RATIO={cfg.min_room_ratio:g} (en derin geri çekilmede bile zirveye kalan alan "
                       f"~%{max_room:.1f}, gereken %{cfg.min_room_ratio * need:.1f}: swing_pullback hiç alım yapamaz)")
    if cfg.max_24h_gain_pct < 15:
        out.append(f"MAX_24H_GAIN_PCT={cfg.max_24h_gain_pct:g} (24 saatte bundan fazla yükselen coinler alınmaz; "
                   f"5 dk stratejisi için seçildiyse 25 yapın)")
    return out


def with_strategy(cfg: Config, strategy: str) -> Tuple[Config, bool]:
    """Backtest'te --strateji: stratejiyi değiştirir. (yeni ayarlar, çıkış profili uygulandı mı)

    .env'deki strateji başka bir gruptansa (5 dk / swing / rotasyon) .env'deki çıkış ayarları o gruba göredir; yeni
    grubun profili (SWING_EXIT_PROFILE / ROTATION_PROFILE) kullanılır. 5 dk grubunun profili yoktur. Aynı gruptan bir
    stratejiye geçilirse (çıkışlar ona göre ayarlanmış sayılır) yalnızca strateji değişir.
    """
    if strategy == cfg.strategy:
        return cfg, False
    changes = {"strategy": strategy}
    family = strategy_family(strategy)
    profile = family != strategy_family(cfg.strategy) and family in PROFILES
    if strategy_family(cfg.strategy) == "futures" and family != "futures":
        # Vadeli profilinin bekleme / seri sigortası değerleri spot stratejiye taşınmasın
        changes.update({PROFILE_ATTRS[k]: v for k, v in SPOT_RISK_DEFAULTS.items()
                        if k not in PROFILES.get(family, {})})
    if profile:
        # Profildeki türle (1.5 → float, 2880 → int): mevcut değerin türüne çevirmek 1.5'i 1'e kırpabilirdi
        changes.update({PROFILE_ATTRS[k]: v for k, v in PROFILES[family].items()})
        if family in ("swing", "mr"):
            # Üst sınır: .env'deki daha geniş değer korunur (yalnızca 5 dk için daraltılmışsa genişletilir; turnuva
            # da 1 saatlik stratejileri bu sınırla dener, normal backtest aynı sonucu versin)
            changes["max_24h_gain_pct"] = max(cfg.max_24h_gain_pct, SWING_EXIT_PROFILE["MAX_24H_GAIN_PCT"])
    return replace(cfg, **changes), profile

# 🤖 Kripto Para Al-Sat Botu (Binance Spot)

Ubuntu bir sunucuda (VPS) 7/24 çalışan, Python ile yazılmış bir Binance Spot al-sat botu. Düşmüş ama
toparlanmaya başlamış coinleri bulur, kısa vadeli işlemler açar, her şeyi Telegram'a bildirir ve Telegram'dan
komutla yönetilir. Test modunda (sanal bakiye) gerçek emir göndermez.

> ⚠️ **Risk uyarısı:** Kripto para alım-satımı yüksek risk içerir. Bu bot kâr garantisi vermez; kaybetmeyi göze
> alamayacağınız parayla kullanmayın. Önce mutlaka **test modunda** çalıştırın.

---

## 🚀 Kurulum

**[VPS_KURULUM.md](VPS_KURULUM.md)** sunucu kiralamaktan botun kendiliğinden yeniden başladığını denemeye kadar her
adımı, ekranda ne görmeniz gerektiğiyle birlikte anlatır. VPS veya GitHub'ı hiç kullanmamış biri için yazıldı.

Deneyimli kullanıcılar için özet (Ubuntu 22.04 / 24.04, sunucu ABD dışında olmalı — Binance ABD'yi engeller):
```bash
sudo apt update && sudo apt -y install python3 python3-venv git
sudo timedatectl set-timezone Europe/Istanbul
sudo useradd -m -s /bin/bash tradebot
sudo -iu tradebot git clone -b claude/crypto-trading-bot-larh4t https://github.com/Daryus3/tradebot.git
sudo -iu tradebot bash -c 'cd ~/tradebot && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt'
sudo -iu tradebot nano /home/tradebot/tradebot/.env    # Gizli bilgiler (aşağıda), Ctrl+O Enter Ctrl+X
sudo chmod 600 /home/tradebot/tradebot/.env
sudo -iu tradebot bash -c 'cd ~/tradebot && .venv/bin/python main.py --selftest'
sudo cp /home/tradebot/tradebot/deploy/tradebot.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now tradebot
```

---

## ⚙️ Ayarlar: iki dosya

| Dosya | İçinde ne var? | Nerede? |
|---|---|---|
| `ayarlar.env` | Strateji, risk ve filtre ayarlarının **tamamı**, açıklamalarıyla | GitHub'da (gizli bilgi **içermez**) |
| `.env` | API anahtarı ve Telegram bilgileri (4 satır) | **Yalnızca sunucuda**. GitHub'a hiç yüklenmez (`.gitignore`) |

Sunucudaki `.env`:
```
BINANCE_API_KEY=
BINANCE_API_SECRET=
TELEGRAM_BOT_TOKEN=BotFather'ın_verdiği_token
TELEGRAM_CHAT_ID=sizin_chat_id
```
Binance anahtarları yalnızca **canlı mod** için gerekir; test modunda boş kalır. Chat ID'nizi bilmiyorsanız
Telegram'da botunuza `/start` yazıp `python main.py --telegram-chat-id` çalıştırın.

**Öncelik:** `.env` > `ayarlar.env` > koddaki varsayılanlar. Bir ayarı sunucuda değiştirmek için o satırı `.env`'ye
ekleyin (örn. `MAX_OPEN_POSITIONS=3`) ve `sudo systemctl restart tradebot` çalıştırın. `ayarlar.env`'yi sunucuda
düzenlemeyin: güncelleme (`git pull`) sırasında çakışır.

---

## 🖥️ Sunucu komutları

**Servis** (bot arka planda; çökerse 15 sn sonra, sunucu yeniden başlarsa açılışta kendiliğinden başlar):

| Komut | Ne yapar? |
|---|---|
| `sudo systemctl status tradebot --no-pager` | Çalışıyor mu? |
| `sudo systemctl restart tradebot` | Yeniden başlat (ayar değişikliğinden sonra) |
| `sudo systemctl stop tradebot` / `start tradebot` | Durdur / başlat |
| `sudo journalctl -u tradebot -f` | Canlı log (Ctrl+C yalnızca izlemeyi bırakır) |
| `tail -f /home/tradebot/tradebot/logs/bot.log` | Botun kendi log dosyası |
| `grep '⚠️' /home/tradebot/tradebot/logs/bot.log \| tail -20` | Ayar notları (etkisiz / çelişen ayarlar): açılışta Telegram'a gönderilmez, yalnızca buraya yazılır |

Normal durdurma, Telegram `/kapat`, ayar hatası ve kill-switch'te bot yeniden **başlatılmaz**.

**Bot komutları** — sunucuda `sudo -iu tradebot`, `cd ~/tradebot`, `source .venv/bin/activate` sonrası:

| Komut | Ne yapar? |
|---|---|
| `python main.py --selftest` | Ayarlar, risk kuralları, Binance, Telegram ve anlık fiyat akışını test eder |
| `python main.py --istatistik` | Performans istatistikleri |
| `python main.py --kaldirac-kontrol` | Vadeli: Binance kaldıraç kademeleri — ayarlardaki kaldıraçta her coinde açılabilecek en büyük pozisyon, botun 4.000 USDT'lik hesaptaki ilk pozisyonuyla karşılaştırılır (salt okuma, emir vermez; `--sermaye 10000` ile başka bakiye) |
| `python main.py --backtest --gun 90` | Stratejiyi geçmiş verilerle dener (`--sermaye 32`, `--coin-sayisi 40`) |
| `python main.py --backtest --gun 90 --tara` | Aynı veriyle onlarca Kâr Al / Zarar Kes / süre ayarını karşılaştırır |
| `python main.py --backtest --gun 90 --tara-giris` | Giriş filtrelerini (piyasa rejimi, 24s düşüş, sinyal puanı, hedef alanı) karşılaştırır |
| `python main.py --backtest --gun 90 --tara-filtre` | rebound filtrelerini tek tek gevşetip işlem sayısına ve işlem başı sonuca etkisini gösterir |
| `python main.py --backtest --turnuva` | Ortalamaya dönüş / RSI uyumsuzluğu / swing / rotasyon stratejilerini farklı çıkış kurallarıyla aynı yılda dener, sıralar |
| `python main.py --backtest --strateji rsi_divergence` | Pozitif RSI uyumsuzluğu + dönüş teyidiyle alım stratejisini dener (1 saatlik mumlar, 365 gün) |
| `python main.py --backtest --deney --gun 540 --coin-sayisi 100` | **Zarar azaltma deneyi:** mevcut ayarlar, önerilen ayar listesi ve takılan işlem / zarardan sonra bekleme / önceki trend birleşimlerini **kill-switch açıkken** (canlıdaki gibi) aynı veriyle dener; en iyisi için `/ayar` satırlarını verir |
| `python main.py --backtest --strateji futures --izgara` | **Vadeli ızgara testi:** çöküş süresi × oranı × teyit + mikro/makro + σ eşiği (96 kural), en iyilerle çıkış denemeleri, 1 dk ve 3 kat kaymayla doğrulama; en iyi 2 yapılandırmanın ayarlarını verir (Ocak 2020'den bugüne, 10-30 dk) |
| `python main.py --backtest --strateji futures --modul-izgara` | **Vadeli modül ızgarası (Faz 3):** çöküş + pompa short / Bollinger + RSI / hacimli kırılım × en hacimli 20 / 120 / 150 coin, sabit çıkışlar, kayma ×3 ve 1 dk doğrulama (30-90 dk) |
| `python main.py --backtest --strateji futures --faz4-izgara` | **Vadeli Faz 4 ızgarası:** yalnızca long; çöküş + fonlama sıkışması / trend içi düzeltme × piyasa ve limit (maker) giriş × kayma ×1 / ×3, ayarlarınızdaki evren ve günlük en hacimli 30 (≥30 gün / ≥3 yıl); 1 dk doğrulama (30-120 dk) |
| `python main.py --backtest --gun 90 --strateji-karsilastir` | rebound / trend / breakout stratejilerini karşılaştırır |
| `python main.py --backtest --gun 90 --bitis 2026-07-01` | O tarihte biten (daha eski) bir dönemi dener: bulunan ayarı bağımsız dönemde doğrulamak için |
| `python main.py --telegram-chat-id` | Telegram chat ID'nizi bulur |
| `python main.py --mode paper --reset-state --yes` | Kayıtlı durumu sıfırlar (kill-switch kilidi dahil). **Önce servisi durdurun** |

⚠️ Servis çalışırken `python main.py`'yi (botun kendisini) ayrıca başlatmayın: iki bot aynı anda çalışır.
Self-test, backtest ve istatistik ise servisle birlikte çalıştırılabilir.

**Güncelleme:**
```bash
sudo systemctl stop tradebot
sudo -iu tradebot bash -c 'cd ~/tradebot && git pull && .venv/bin/pip install -r requirements.txt'
sudo systemctl start tradebot
```

**Canlı mod (gerçek para):** Binance'te yalnızca okuma + spot işlem izinli, **para çekme izni kapalı** ve
**yalnızca sunucunun IP adresinden** çalışan bir API anahtarı oluşturup `.env`'ye yazın.
`/etc/systemd/system/tradebot.service` içindeki `--mode paper`'ı `--mode live --yes` yapıp
`sudo systemctl daemon-reload && sudo systemctl restart tradebot` çalıştırın. USDT'niz Binance **Spot**
cüzdanında olmalıdır. Bot **binance.com** API'sini kullanır; Binance TR desteklenmez.

---

## ✨ Özellikler

**Kurallar** (değerler `ayarlar.env`'de): kâr al, zarar kes, izleyen stop ve başabaş **komisyon düşüldükten
sonraki net** kâra göre çalışır. Sermaye pozisyonlara eşit bölünür; her pozisyon zarar kesten sonra bile Binance'in
~5 USDT minimum emir tutarının üstünde kalacak şekilde pozisyon sayısı bakiyeye göre otomatik ayarlanır.
**Kill-switch:** toplam zarar sermayenin `MAX_TOTAL_LOSS_PCT` yüzdesine ulaşırsa bot her şeyi satar, kapanır ve
kilitli kalır (`--reset-state` ile açılır).

| Koruma | Ne yapar? |
|---|---|
| 🧷 Binance'te yedek zarar-kes | Her alımdan sonra Binance'e `BACKUP_STOP_PCT`'de bekleyen bir stop emri bırakır; bot ulaşılamazken de pozisyon korunur |
| 🔄 Hesap mutabakatı | Açılışta Binance ile karşılaştırır: bot kapalıyken stop çalıştıysa veya coini elle sattıysanız gerçek fiyatı kaydeder; sonucu belirsiz kalan emri bulup takibe alır |
| 📶 Kesinti dayanıklılığı | İnternet kesilirse Telegram mesajları kaybolmaz; açılışta internet yoksa bot bekler; uzun kesintide uyarır. Vadeli taramada tek tük coinin mum isteği ağ hatası verirse (zaman aşımı, bağlantı kopması) yalnızca o coin atlanır; hızlı girişte o coin bir kez daha istenir. En çok 2 coin atlanabilir; daha çok coinde hata ağ kesintisi sayılır. Binance'in istek sınırı (429 / 418) taramayı eskisi gibi durdurur |
| ⚡ Anlık fiyat akışı | Açık pozisyon ~1 sn'de bir kontrol edilir (WebSocket); bağlantı koparsa normal sorguya döner |
| ☣️ Tehlikeli coin filtresi | Delist takvimindeki, yeni listelenmiş ve son günlerde pompalanıp sönen coinleri eler |
| 🌡️ Piyasa rejimi | Genel çöküşte alım yapmaz; zayıf piyasada kurallar sıkılaşır ve en fazla 1 pozisyon açılır |
| ↔️ Spread / ATR / BTC filtresi | Alış-satış farkı geniş, çok sakin ya da aşırı oynak coinlere ve BTC sert düşerken alım yapmaz |
| 🪙 BNB komisyon takibi | Gerçek komisyon oranını ve BNB bakiyesini izler, `FEE_RATE` yanlışsa uyarır (BNB almaz) |
| 🔐 Gizli bilgi koruması | Token ve API anahtarları loglara ve mesajlara açık yazılmaz |
| 🌐 IP alarmı | Sunucunun dış IP'sini 10 dk'da bir kontrol eder (api.ipify.org); değişirse uyarır (Binance IP kısıtlaması) |
| 🧯 Risk sigortaları | Üst üste 3 zarar keste 4 saat, günlük zarar limitinde gün sonuna kadar yeni alım yapmaz; aynı coinde 3 zarar keste kara liste önerir; ortalama kayma artarsa uyarır; isterseniz zararla kapanan coine bir süre (`LOSS_COOLDOWN_MINUTES`) tekrar girmez; vadelide isterseniz sermaye zirvesinden %30 düşünce pozisyonları küçültür (`FUTURES_DD_SCALE_PCT`, düşüşte küçültme) |
| 🛡️ Ek giriş filtreleri | Sahte yükseliş (üst fitil), VWAP, aşırı ısınma, RSI uyumsuzluğu teyidi, önceki trend (düşüşten önce de düşen coini almaz); canlıda satış duvarı, emir defteri dengesizliği, tape teyidi (varsayılan kapalı, `/menu` → Filtreler) |
| 🧠 Akıllı yönetim | ATR'ye göre hedefler, Kâr Al'da hedef uzatma, DCA / piramit (yedek akçeyle), süre sorusu, erken kaçış, kademeli alım, sinyal onayı (varsayılan kapalı, `/menu` → Akıllı Yönetim) |

---

## 📱 Telegram komutları

Bot **yalnızca sizin sohbetinizden** (`TELEGRAM_CHAT_ID`) gelen komutları ve menü düğmelerini kabul eder.

### 🎛️ Kontrol paneli: `/menu`
`/menu` yazınca düğmeli bir panel açılır:

| Düğme | Ne yapar? |
|---|---|
| 📊 Durum · ⏸️ Durdur / ▶️ Devam | `/durum`, `/durdur`, `/devam` ile aynı |
| ⚙️ Ayarlar | Kâr Al, Zarar Kes, izleyen stop (±0.5) ve en fazla pozisyon (±1); **🔧 Çıkış ayrıntıları**: izleyen stop tabanı, maks. süre, başabaş kalkanı (aç / kapa, tetik, taban), Binance yedek stopu. Vadeli stratejide ayrı sayfa (aşağıda) |
| 💰 Sermaye (yedek akçe) | İlk giriş yüzdesi: %100 (kapalı) / %75 / %50 / %33 — kalan pay USDT olarak yedekte bekler |
| 🧭 Strateji | Hazır stratejiler arasında geçiş (onay ister, bot yeniden başlar; grubun çıkış ayarları yüklenir, eski grubunkiler saklanır) |
| 🔔 Bildirim | Tümü / Sadece Kapanışlar / Sessiz Mod (komut cevapları ve acil uyarılar her zaman gelir); durum raporu aralığı (kapalı / 1 / 4 / 12 saat), günlük özet saati, haftalık özet, sessiz saatler |
| 🛡️ Filtreler · 🧯 Risk / Kill-switch | Ek giriş filtreleri; **☠️ kill-switch limiti** (%10-60, ±5 puan), günlük zarar limiti ve kâr hedefi, zarar serisi sigortası ve bekleme süresi, her çıkıştan / zarardan sonra aynı coine bekleme, coin karnesi, kayma alarmı |
| 🧠 Akıllı Yönetim | Aşağıdaki tablodaki özellikleri açar / kapatır; DCA, piramit, süre ve kaçış için kapalı / sorarak / otomatik |
| 📈 Canlı Pano · 🧹 Toz → BNB | 5 sn'de bir güncellenen tek K/Z mesajı; küçük bakiyeleri BNB'ye çevirme (canlı mod) |
| 🧪 Backtest | Backtest'i Telegram'dan düğmelerle kurup başlatır, sonuçları (rapor, grafik, CSV) Telegram'a gönderir (aşağıda) |
| 🔎 Piyasayı Tara | En hacimli 40 coinde "dipte olup hacmi artan"ları listeler (bilgi amaçlı, alım yapmaz) |
| 📶 Gecikme · 📜 Son Loglar · 🌐 IP | Binance'e ms gecikme, son 15 log satırı, sunucunun dış IP'si |
| 🔄 Sunucu Reset | Bot servisini yeniden başlatır (onay ister; ayrıntı VPS_KURULUM.md) |
| ↩️ Son değişikliği geri al | Menüden / `/ayar` ile yapılan son ayar değişikliğini gösterir ve onaylanınca eski değeri geri yükler (aşağıda). Yalnızca geri alınacak değişiklik varken görünür; ayar sayfalarının altında da var |

**⚡ Vadeli stratejide ⚙️ Ayarlar:** kaldıraç (1x-20x hazır + ±1x), teminat (serbest bakiyenin %25 / 50 / 75 / 95'i)
ve alt sayfalar: **🧭 Giriş sinyali** (taktik; çöküş eşiği %6-15, ölçüm süresi 1-24 saat, ➕ ek pencereler (VEYA: 1 sa %5-7, 12 sa %15), 📐 oynaklık eşiği (σ), ✅ teyit (sadece kapanış / hacim zirvesi / ilk yeşil mum, izleme süresi), 🏆 / 🥈 ızgara testinin en iyi iki seti, likidasyon dalgası şartı;
4'lü onayda yön, hacim ve likidasyon eşikleri, ölçüm kaynağı, BTC trendi), **🎯 Çıkış ve emirler** (Kâr Al / Zarar Kes
hazır değerler + ±, zaman stopu 15 dk-4 saat, Kâr Al emri limit / piyasa, stop güvencesi), **🔒 Başabaş ve izleyen
stop** (başabaş tetiği +%1-5, tabanı +%0.1-3, ± adımlar; izleyen stop aç / kapa, başlangıç +%1-6, mesafe %0.5-3),
**🪙 Coinler** (16 büyük coini tek tek aç / kapa, 🔝 en hacimli 10-100 köklü coin, 📋 listeyi de ekle; varsayılan liste ∪ köklü 20 — aşağıdaki araştırmaya bakın),
**☠️ Kill-switch**, **⭐ Önerilen ayarlar** (araştırmada en iyi çıkan set, tek düğme + onay). Her sayfada seçili değer ✅ ile görünür; sayfalarda backtest sonuçlarının özeti yazar.

Menüden değiştirilen her ayar doğrulanır, hemen uygulanır ve sunucudaki `.env`'nin sonuna yazılır (bot yeniden
başlasa da kalır; `.env`, `ayarlar.env`'yi ezer). Diğer ayarlar için `/ayar ANAHTAR DEĞER` (örn. `/ayar tp 2.5`,
`/ayar DAILY_LOSS_LIMIT_PCT 3`, `/ayar kill 30`, `/ayar QUIET_HOURS 01:00-09:00`, giriş taramasının önerdiği
`/ayar MIN_ROOM_RATIO 0.5`). API anahtarları, mod ve sermaye Telegram'dan değiştirilemez. **Onay isteyenler:**
kill-switch'i gevşetmek (limiti büyütmek; sıkılaştırmak hemen uygulanır, şu anki toplam zararın altında bir limit hiç
seçilemez), vadelide stop güvencesini kapatmak ve vadeli taktiği değiştirmek (o taktiğin çıkış ayarları da yüklenir).

**Yanlışlıkla değiştirilen ayarı geri almak:** menüdeki **↩️ Son değişikliği geri al** düğmesi (ya da `/geri`) en son
ayar değişikliğini gösterir (hangi ayar, şimdiki → eski değer, ne zaman) ve ✅ ile onaylanınca eski değeri bota ve
`.env`'ye geri yazar. Art arda basınca daha eski değişikliklere gider (son 20 değişiklik saklanır; bot yeniden başlasa da
kalır). Hazır ayar setleri gibi birden çok ayarı birlikte değiştiren düğmeler tek seferde geri alınır. Kill-switch
korumaları geri almada da geçerli (gevşetmek onay ister, şu anki zararın altında kalan limit seçilemez). Strateji
değiştirme bu geçmişe girmez (stratejiyi geri seçince eski grubun ayarları zaten yüklenir).

| Komut | Ne yapar? |
|---|---|
| `/durum` · `/pozisyon` · `/bakiye` | Genel durum; pozisyonların K/Z, hedef ve stop fiyatları; bakiye (TL karşılığıyla) |
| `/islemler` · `/csv` · `/istatistik` | Son işlemler, işlem geçmişi dosyası, istatistikler |
| `/rapor gun` · `/rapor hafta` · `/rapor ay` | Dönem özeti |
| `/tarama` | "Neden alım yapmıyor?" — son tarama ve en sık eleme nedenleri |
| `/durdur` · `/devam` | Yeni alımları durdurur / devam ettirir (açık pozisyon takibi sürer) |
| `/sat ETH` · `/hepsinisat` | Pozisyonu hemen satar (onay ister) |
| `/kapat` | Botu güvenle kapatır (onay ister; servis yeniden başlatmaz) |
| `/sermayeekle 10` | Hesaba eklediğiniz parayı bota tanıtır (onay ister) |
| `/ayarlar` · `/ping` · `/yardim` | Ayarlar, "çalışıyor musun?", komut listesi |
| `/menu` · `/ayar tp 2.5` | Kontrol paneli; tek bir ayarı değiştirme |
| `/geri` | Son ayar değişikliğini geri alır (onay ister; menüdeki ↩️ düğmesiyle aynı) |
| `/piyasa` · `/gecikme` · `/loglar` · `/ip` | Piyasa taraması, ağ gecikmesi, son loglar, dış IP |
| `/sistem` (ya da `/sunucu`) | Sunucu durumu: RAM ve takas kullanımı, botun belleği, işlemci yükü, disk, açık kalma süresi, sıcaklık (menüde 🖥️ Sunucu Durumu). Sanal sunucularda (VPS) donanım sıcaklığı genelde görünmez; bot bunu yazar |
| `/pano` · `/toz` | Canlı K/Z panosu (aç / kapat); tozları BNB'ye çevir |
| `/backtest` | Backtest menüsü (düğmelerle ayarla, başlat, sonuçları al) |

Riskli komutlar 60 sn içinde `/evet` (veya ✅ düğmesi) onayı ister (`COMMAND_PIN` ayarlıysa düğme gösterilmez,
`/evet PIN` yazılır). Her gece günlük, pazar
günleri haftalık özet gelir.

### 🧪 Telegram'dan backtest (`/backtest` veya `/menu` → 🧪 Backtest)

Sunucuya bağlanmadan, düğmelerle:

| Düğme | Seçenekler |
|---|---|
| 📋 Tür | Normal backtest, çıkış taraması (`--tara`), giriş taraması, filtre gevşetme, A/B filtre testi, strateji karşılaştırma, strateji turnuvası, zarar azaltma deneyi, tüm taramalar birden, vadeli ızgara testi (`--izgara`), vadeli modül ızgarası (`--modul-izgara`), vadeli Faz 4 ızgarası (`--faz4-izgara`) |
| 🧭 Strateji | Botun stratejisi veya herhangi bir strateji (yalnızca bu test için) |
| 🗓️ Süre · 📅 Bitiş | 7 günden 3 yıla; bitiş bugün, N gün önce, **önceki dönem** ya da **iki dönem önce** (bulunan ayarları başka dönemlerde doğrulamak için; 3 yılda iki dönem önce = 2017-2020, 2018 düşüşü dahil) |
| 💼 Sermaye · 🪙 Coin | Ayardaki / botun güncel sermayesi veya 11-1000 USDT; en hacimli 10-100 coin |
| ⚙️ Test ayarları | Kâr Al, Zarar Kes, izleyen stop, başabaş, maks. süre, pozisyon sayısı, ilk giriş %, hedef alanı (`MIN_ROOM_RATIO`), 24s en fazla düşüş, en düşük sinyal puanı, filtreler, sigortalar, akıllı yönetim — **yalnızca bu test için**, botun ayarları değişmez (giriş taramasında bulunan birleşimi kill-switch açık normal backtest'le doğrulamak için) |
| 🎚️ Tarama değerleri | Çıkış taramasında denenecek Kâr Al / Zarar Kes / izleyen stop / süre / alan değerleri |
| ▶️ Başlat · ⏹ Durdur · 📄 Son sonuç | Çalıştırır (ilerleme mesajı güncellenir), durdurur, son sonucu tekrar gönderir |

Backtest botun içinde değil **ayrı bir süreçte, düşük öncelikle** çalışır: bot bu sırada pozisyonları izlemeye
devam eder, bellek yetmezse önce backtest kapanır. Aynı anda bir backtest çalışır; süre sınırı yoktur, saatler sürse de bitene kadar çalışır (menüden elle
durdurulabilir; bot yeniden başlatılırsa çalışan backtest de durur).
Sonuçta rapor Telegram'da eşit aralıklı yazıyla (tablolar düzgün görünür), tamamı `rapor.txt` dosyası olarak,
grafik resim, tablolar CSV olarak gelir; son 5 sonuç `data/backtest_runs/` klasöründe saklanır. Aynı şeyi komut
satırında yapmak için: `--ayar ANAHTAR=DEĞER` (örn. `--ayar TAKE_PROFIT_PCT=3 --ayar VWAP_FILTER=true`).

### 🧠 Akıllı yönetim (`/menu` → Akıllı Yönetim, hepsi varsayılan kapalı)

| Özellik | Ne yapar? | Backtest |
|---|---|---|
| 📏 ATR hedefleri | Kâr Al / Zarar Kes'i coinin 1 saatlik ATR'sine göre belirler (zarar kes yalnızca daralır) | ✅ |
| 🚀 Hedef uzatma | Kâr Al'da momentum güçlüyse satmaz, zirveden %0.5 geri dönünce satar | ✅ |
| 🛟 Zarar kes uzatma | Zarar kese gelindiğinde **dönüş işareti** varsa (pozitif RSI uyumsuzluğu ya da aşırı satımdan dönen RSI + yeşil mum + alıcı ağırlıklı hacim; hacimli satış baskısında asla) satmaz, zarar kesi **bir kez** `SL_EXTEND_PCT` (varsayılan 1.5 puan) genişletip dönüşü bekler; oraya da gelirse satar. Dönüş gelmezse zarar o kadar büyür: önce A/B testiyle bakın | ✅ (A/B satırı) |
| ➕ DCA | Net -%5'te pozisyonun yedek akçesiyle bir kez ekler (sorarak / otomatik) | ✅ otomatik |
| 🔺 Piramit | Net +%3 ve momentum güçlüyse yedekle ekler; sonra birleşik pozisyon zarara dönmeden satılır | ✅ otomatik |
| ⏳ Süre sorusu | 3 saat yatay kalan pozisyonda "başabaşta satılsın mı?" (Başabaşta sat / Hemen sat / Bekle) | ✅ otomatik |
| 🏃 Erken kaçış | Net -%4'te hacimli satış baskısı varsa zarar kesi beklemeden çıkış | ✅ otomatik |
| 🪜 Kademeli alım | Sinyalden sonra fiyat düştükçe bekler, dipten %0.3 dönünce alır | ✅ (mumlarla yaklaşık) |
| 🧊 Takılan işlem çıkışı | `STALE_EXIT_MINUTES` dakikada net kâr bir kez bile +%1'i görmediyse (toparlanma gelmedi) maks. süreyi beklemeden satar | ✅ (A/B: 60 / 120 / 240 dk) |
| 🔔 Sinyal onayı | Oynak piyasada (1s ATR yüksek / likidasyon dalgası) veya her sinyalde almadan önce sorar | — |
| 💥 Likidasyon · 📐 RSI uyumsuzluğu | Vadeli işlemler likidasyon dalgası ve pozitif RSI uyumsuzluğu bildirimleri (bilgi amaçlı) | — |
| 📐 Uyumsuzluk alımı | Ana stratejinin **yanında**, her saatlik mum kapanışından sonra en hacimli 30 coinde uyumsuzluk + dönüş teyidi görülünce alır (sorarak = "✅ Al" düğmesiyle, 15 dk; otomatik = sormadan). İsterseniz bu işlemlere ayrı Kâr Al / Zarar Kes: `RSI_DIV_TP_PCT`, `RSI_DIV_SL_PCT` | `--strateji rsi_divergence` (aynı kurallar) |
| 🪙 BNB takviyesi | BNB azalınca "6 USDT'lik BNB alınsın mı?" (bota ayrılmamış bakiyeden; Binance'in en küçük emri ~5 USDT) | — |

DCA ve piramit **yedek akçe** ister (`/menu` → Sermaye → ilk giriş %50 gibi). Sorular pozisyon başına bir kez
sorulur, 15 dk sonra geçersiz olur; `COMMAND_PIN` ayarlıysa düğme yetmez, `/evet PIN` istenir. "Otomatik" hallerin
geçmiş veriyle etkisini `--tara-ab` gösterir; "sorarak" hali geçmiş veriyle denenemez.

---

## 📈 Strateji

**`rebound` (varsayılan), her 30 saniyede bir:**
1. **Ön eleme:** Son 24 saatte düşmüş (`MIN_24H_DROP_PCT`…`MAX_24H_DROP_PCT`), yeterli hacmi ve oynaklığı olan
   USDT pariteleri; en çok düşen `MAX_CANDIDATES` tanesi incelenir.
2. **5 dk mumlarla analiz:** Son 3 saatte en az `MIN_DIP_PCT` düşüş; dip en az 10 dk önce oluşmuş ve düşüşün
   `MIN_RETRACE`…`MAX_RETRACE` kadarı geri alınmış; RSI dipte `RSI_OVERSOLD` altını görmüş, şimdi
   `RSI_ENTRY_MIN`…`RSI_ENTRY_MAX` arasında ve yükseliyor; fiyat EMA(9) üstünde, son mum yeşil, hacim artmış.
3. **Puanlama ve alım:** En iyi aday seçilir, spread uygunsa alınır.

**Diğer stratejiler** (`STRATEGY`; tarama, filtreler ve çıkış kuralları aynı):

| `STRATEGY` | Ne yapar? |
|---|---|
| `trend` | 24 saatte yükselmiş, 5 dk EMA50 > EMA200 coinde fiyat EMA20'ye geri çekilip yukarı dönünce alır |
| `breakout` | Yükselen trendde son 4 saatin zirvesi yüksek hacimle kırılınca alır |
| `intraday` | **Gün içi al-sat, yalnızca en büyük coinler:** `INTRADAY_COINS` (varsayılan Kasım 2023'ün ilk 10'u: BTC, ETH, XRP, SOL, ADA, DOGE, TRX, LINK, DOT, LTC; boşsa en hacimli `INTRADAY_UNIVERSE` coin), 5 dk mumlar. Giriş taktiği `INTRADAY_TACTIC`: `vwap` (gün başından beri oluşan VWAP'ın `INTRADAY_BAND_STD` standart sapma altından yeşil mumla dönüş), `bollinger` (alt banttan dönüş), `rsi2` (RSI(2) `INTRADAY_RSI2_MAX` altı), `orb` (gün başının ilk `INTRADAY_ORB_MINUTES` dakikasının zirvesi hacimle kırılınca), `ema_cross` (EMA 9/21 kesişimi), `squeeze` (bantlar daraldıktan sonra kırılım), `donchian` (son `INTRADAY_BREAKOUT_BARS` mumun zirvesi kırılınca), `pullback` (trendde EMA20'ye geri çekilme), `dip` (sert düşüş sonrası dönüş); virgülle birkaçı yazılabilir (ilk sinyal veren alınır). `INTRADAY_TREND_FILTER=true`: yalnızca 5 dk EMA50 > EMA200 iken. Çıkışlar küçük: TP 1.2, SL 2.5, izleyen stop 1 → 0.5, başabaş 0.6 → 0.1, en fazla 6 saat. Telegram'da `/ayar INTRADAY_TACTIC rsi2` gibi değişir. ⚠️ **9 yıllık testte (2017-2026, her dönem kendi başındaki ilk 10 coinle) hiçbir taktik kâr etmedi:** en iyisi `vwap` + trend filtresi 9 yılda −%28 (aynı sürede BTC al-tut ≈ +%990); sık işlem yapan taktikler −%97…−100. İşlem başına ortalama sonuç alış-satış maliyetine (komisyon + spread ≈ %0.2) eşit: komisyonsuz denendiğinde bile avantaj en fazla +%0.13 / işlem. Canlıda gerçek parayla kullanmayın; yalnızca test modunda deneyin |
| `swing` / `swing_pullback` | 1 saatlik mumlarla 1-5 günlük, %8-15'lik hareketler (çıkış ayarları da uzun vadeye göre olmalı: örn. TP 12, SL 6, süre 7200 dk) |
| `mean_revert` | **Ortalamaya dönüş:** yalnızca en hacimli `MR_UNIVERSE` (20) coinde, yükseliş trendindeki (1 saatlik EMA50 > EMA200) coinin saatlik kapanışı 20 saatlik ortalamanın `MR_BAND_STD` (2) standart sapma altına inince alır; küçük hedefle satar (önerilen: TP 1.5, SL 5, süre 2880 dk, izleyen stop 1 → 0.5, başabaş 0.7 → 0.2). Kazanma oranı yüksek olur; kâr, kayıpların kazançları silmemesine bağlıdır |
| `rsi_divergence` | **Pozitif RSI uyumsuzluğu:** en hacimli `RSI_DIV_UNIVERSE` (30) coinde fiyat daha düşük dip yaparken RSI daha yüksek dip yapınca (ilk dipte RSI ≤ `RSI_DIV_OVERSOLD`, ikinci dipte en az `RSI_DIV_RISE` puan yüksek) ve son saatlik mum dönüşü **teyit edince** (yeşil, dipten beri görülen en yüksek seviyenin üstünde, ortalamanın üstünde hacimle) alır. `RSI_DIV_TREND_FILTER=true`: yalnızca fiyat 1 saatlik EMA200'ün üstündeyken. Çıkışlar `mean_revert` ile aynı grup (küçük hedef, 2 gün) |
| `rotation` | Haftalık momentum rotasyonu: en hacimli 30 coinden son 4 haftanın en güçlü 3'ünü tutar, BTC 50 günlük ortalamasının altına inince USDT'ye geçer (`STOP_LOSS_PCT=20`, `BACKUP_STOP_PCT=25` önerilir) |
| `futures` | **Vadeli işlem, çöküş dönüşü (Binance USDⓈ-M, 2x):** 4 saatte %10 düşen coinde long, TP +%6 / SL −%4 / 30 dk; 2020-2026 testinde seçim ve doğrulama dönemlerinde kârlı, kazanma %70. Ayrıntılar aşağıda (⚡ Vadeli işlem) |
| `rotation` + `ROTATION_COINS` | **Büyük coin trendi:** yalnızca seçilen coinler. `ROTATION_COINS=BTC`, `ROTATION_TOP_N=1`: BTC'nin son 4 haftası artıda ve BTC 50 günlük ortalamasının üstündeyken BTC'yi tutar, değilse USDT'de bekler (haftada bir bakar; trend bozulunca ertesi gün satar). `ROTATION_COINS=BTC,ETH`: ikisinden güçlü olanı (`ROTATION_TOP_N=2`: ikisini birden). Yılda birkaç işlem yapar; amaç sık al-sat değil, büyük düşüşlerin dışında kalmak |

Gün içi taktiklerini aynı veriyle karşılaştırmak için `python main.py --backtest --strateji intraday --gun 365
--strateji-karsilastir` (her taktik aynı çıkışlarla) ya da `--tara-giris` (taktik × zayıf piyasada alım × hedef alanı).
9 yılı adil sınamak için her dönemi kendi başındaki 10 büyük coinle deneyin: Telegram'da 🧭 Strateji → `intraday`,
⚙️ Test ayarları → 🪙 Gün içi coinler → "10 büyük (Kas 2023 / Kas 2020 / Kas 2017)" ve 📅 Bitiş → bugün / önceki
dönem / iki dönem önce (3 yıl × 3).

`--strateji` yalnızca o backtest için geçerlidir; botun kullandığı strateji `STRATEGY` ayarıdır. Swing,
mean_revert ve rsi_divergence'ta backtest varsayılanı 365 gün, rotasyonda 3 yıldır (`--strateji swing
--strateji-karsilastir`, `--strateji mean_revert --strateji-karsilastir` = mean_revert / rsi_divergence,
`--strateji rotation`). Rotasyon sonucu her zaman "BTC'yi alıp tutmak"la kıyaslanır.

### ⚡ Vadeli işlem (`STRATEGY=futures`): çöküş dönüşü
Binance **USDⓈ-M vadeli** işlemlerde (CCXT, `defaultType: future`) kaldıraçlı işlem. Ayrı bir motor
(`futures_trader.FuturesBot`) çalışır ama Telegram menüleri, `/durum`, `/pano`, raporlar ve kill-switch aynıdır.

**Kurulum:** Binance'te USDT'yi Spot'tan *USDⓈ-M Vadeli* cüzdanına aktarın; API anahtarında **Enable Futures** izni
açık olsun (IP kısıtlaması: sunucunun IP'si). `.env`'de `STRATEGY=futures` (veya Telegram → 🧭 Strateji → Vadeli).
Önce test modunda (`TRADING_MODE=paper`) çalıştırın: piyasa verisi gerçek, emirler sanal. Kontrol:
`.venv/bin/python main.py --selftest` (CCXT bağlantısı, pozisyon modu, vadeli bakiye).

**Kaldıraç kademeleri.** Binance her coinde pozisyon büyüdükçe izin verilen kaldıracı düşürür. Ayarlanan kaldıraca
uymayan büyüklükteki emir reddedilir (`-2027 Exceeded the maximum allowable position at current leverage`; bot
"Vadeli pozisyon açılamadı" yazar ve o taramada sıradaki sinyallere geçmez). Backtest bu kademeleri bilmez. Kaldıracı ya
da sermayeyi büyütmeden önce: `.venv/bin/python main.py --kaldirac-kontrol` (API anahtarı gerekir, salt okuma). Her
coin için ayarlanan kaldıraçta en büyük pozisyon, botun ilk pozisyonu (dalga modunda en büyüğü; derinliğe göre boy
açıksa şu anki defterle sınırlı), ilk pozisyonun sığdığı en yüksek bakiye ve çevredeki kaldıraçlarda sığmayan coin
sayısı yazılır.

**Sermaye.** Bot yalnızca kendisine verilen sermayeyle işlem yapar: canlı modda pozisyonlar vadeli cüzdandaki serbest
bakiyeyle açılır ama botun sermayesini (başlangıç `START_CAPITAL_USDT` + K/Z + `/sermayeekle`) aşmaz; kill-switch de
bu sermayenin `MAX_TOTAL_LOSS_PCT`'si. Cüzdana para ekleyince Telegram'dan **`/sermayeekle <tutar>`** yazın (onay ister):
sermaye ve kill-switch limiti birlikte büyür. Tanıtılmayan para kullanılmaz (tanıtılmadan kullanılsaydı pozisyonlar
büyür ama kill-switch eski sermayeye göre kalır, bot ilk dalgalanmada kendini kilitlerdi). Açılışta cüzdan ile sermaye
belirgin farklıysa bot uyarır. Canlıya **ilk kez** geçerken (`state_futures_live.json` yokken) sermaye
`START_CAPITAL_USDT`'den alınır: önce bu değeri cüzdandaki tutara eşitleyin. Test modunda `/sermayeekle` sanal bakiyeye ekler.

**Taktik (`FUTURES_TACTIC=crash`, varsayılan): çöküş dönüşü.** `FUTURES_COINS`'teki (varsayılan Kasım 2023'ün ilk 10'u)
bir coin son `FUTURES_CRASH_HOURS` (4) saatte en az `FUTURES_CRASH_DROP_PCT` (%10) düştüyse (likidasyon şelalesi),
5 dk mum kapanışında **long** açılır; aynı anda birden çok coin çökerse en derin düşen alınır. Çıkışlar (fiyat %):
**Kâr Al +%6** (Binance'te limit emir), **Zarar Kes −%4** (Binance'te STOP_MARKET; konamazsa pozisyon hemen kapatılır),
**başabaş** fiyat +%1.5'e gelince stop girişin +%0.3 üstüne, **zaman stopu 30 dk**; zararla kapanan coine **4 saat**
(`LOSS_COOLDOWN_MINUTES=240`) tekrar girilmez. **Kaldıraç 2x** (`FUTURES_LEVERAGE`, Telegram'da 1x-20x düğmeleri;
3x üstü önerilmez). `FUTURES_CRASH_LIQ=true`: çöküş mumunda likidasyon dalgası da şart (kazanma %76-79, daha az işlem).
`FUTURES_TACTIC=liq4`: ilk 4'lü onay sürümü (likidasyon + hacim + RSI uyumsuzluğu + BTC trendi; aşağıda neden
bırakıldığı).

**İşlem altyapısı:** her girişten HEMEN önce `set_margin_mode('isolated')` + `set_leverage` (hızlı girişte önceden
ayarlanıp her taramadan önce doğrulanır, bkz. "Canlı giriş gecikmesi"); vadeli cüzdandaki serbest
bakiyenin `FUTURES_MARGIN_USAGE_PCT`'si (95) teminat × kaldıraç (bileşik); miktar / fiyat CCXT `amount_to_precision` /
`price_to_precision` ile; tutar Binance'in en küçük emir tutarının altındaysa işlem pas geçilir ve Telegram'a yazılır
(bot çökmez). Hesap tek yönlü (One-Way) olmalı: açılışta API'den teyit edilir. Telegram: pozisyonlarda `[LONG 2X]`
ve anlık ROE (`/pano`, `/durum`, `/pozisyon`); ⚙️ Ayarlar'da kaldıraç, teminat, taktik, eşikler, çıkışlar, coinler ve
kill-switch düğmeleri (yukarıda). Durum ve işlem kaydı
spot'tan ayrıdır: `data/state_futures_<mod>.json`, `data/trades_futures_<mod>.csv`.

**Nasıl bulundu (Kasım 2026 araştırması):** 15 coin, Ocak 2020 – Kasım 2026, 5 dk mumlar; ayarlar yalnızca
**seçim dönemi** (2020-01 → 2023-10) verisiyle seçildi, **doğrulama dönemi** (2023-11 → 2026-11, farklı coin listesi)
hiç kullanılmadan sonra sınandı.
- 5 dk – 1 saat ufkunda (scalping) 37 farklı sinyal ailesinden hiçbiri maliyeti (~%0.14 / işlem) aşmadı; ilk 4'lü onay
  sürümü (liq4) 7 yılın 7'sinde zarar etti. Short tarafında hiçbir ailede avantaj yok.
- Büyük çöküşlerden (4 saatte ≥ %7-10) sonra fiyat ortalama toparlanıyor: rastgele long girişler 24 saatte ≈ %0 net
  getirirken bu girişler her yıl ve coinlerin çoğunda pozitif; denenen 1.944 çıkış ayarının %97'sinden fazlası iki
  dönemde de kârlı.

| Kaldıraç | Seçim 2020-01 → 2023-10 | Doğrulama 2023-11 → 2026-11 |
|---|---|---|
| 1x | 30 → 189 USDT, yıllık +%62, en büyük düşüş %33 | 30 → 65 USDT, yıllık +%29, düşüş %12 |
| **2x** | **30 → 694 USDT, yıllık +%127, düşüş %56** | **30 → 127 USDT, yıllık +%61, düşüş %25** |
| 3x | 30 → 1.679 USDT, yıllık +%186, düşüş %72 | 30 → 225 USDT, yıllık +%95, düşüş %38 |

Kazanma oranı %70-71, 1 dk çıkışlar, maker / taker komisyonu, kayma, gerçek fonlama oranları, en küçük emir tutarı,
coin beklemeleri ve art arda zarar molası (canlıyla aynı kurallar) dahil; likidasyon yok. Tüm dönem (2x, tek hesap):
30 USDT → ~2.900 USDT; işlem başı sonuç 7 yılın 7'sinde pozitif. 10x'te aynı strateji Mart 2020'de hesabı eritti.
Stres testlerinde (5 kat kayma, 2 kat komisyon, 1-3 dk gecikmeli giriş, stopun fitilin yarısında dolması) kârlı kaldı.

⚠️ **Riskler:** en büyük düşüş COVID çöküşünde (Mart 2020) 2x'te %56: kill-switch (−%40) o gün botu durdururdu. Ani
çöküşlerde (ör. 10 Ekim 2025) zarar kes emri stop fiyatının çok ötesinde dolabilir, borsa gecikebilir; listedeki bir
coin tamamen çökerse (LUNA, FTT gibi; test listelerinde yoktu) art arda kayıp yaşanır. Geçmiş sonuç gelecek garantisi
değildir: önce test modunda izleyin, küçük tutarla başlayın.

**Backtest:** `python main.py --backtest --strateji futures --tum-donem` (Telegram: 🧪 Backtest → Strateji: Vadeli →
Süre: Tüm dönem). Veri Binance'in herkese açık arşivinden indirilir. Rapor: (A) 30 USDT ile tek hesap, (B) her yıl
yeniden başlama, (C) sabit pozisyonla stratejinin kendisi; yıllara göre kazanma oranı, maks. düşüş, kayıp serisi,
likidasyon riski, kaldıraç / TP-SL duyarlılığı, tek kural değişince; grafik Telegram'a gelir.

**Son günün verisi.** Arşiv bitmiş bir günün dosyasını ertesi gün yayımlar, bazen öğleden sonra. Örnek: 5 Aralık
sabahki raporlarda 4 Aralık yoktu, o gecenin çöküşü backtestte hiç görünmedi. Böyle bir gün artık aynı mumlarla Binance'in
herkese açık API'sinden (`/fapi/v1/klines`) tamamlanır:

- Yalnız son 3 gün için yapılır; istekler yavaşlatılmıştır (en fazla ~600 ağırlık / dk, canlı botun payı korunur).
- API'den gelen gün önbelleğe ayrı dosya olarak yazılır; arşiv yayımlayınca onun dosyası kullanılır.
- Rapor sonunda hangi günlerin API'den alındığı yazar.
- Veri yine de eksik kalırsa rapor başında "⚠️ Veri ... bitiyor" uyarısı çıkar; canlı bot karşılaştırması verinin bittiği
  yerde kesilir.

#### Daha çok coin, izleyen stop, başabaş (Kasım 2026 araştırması)
Aynı kurallar (2x, Kâr Al %6, Zarar Kes %4, başabaş +1.5 → +0.3, 30 dk, 30 USDT), Binance arşivindeki **913 USDT
süresiz paritesinin tamamı** (sonradan kaldırılanlar dahil; stabil coin, endeks ve 2026'da açılan hisse / emtia
vadelileri hariç). Her ay, bir önceki aya kadarki hacme göre evren seçildi (geleceği görmeden); ayarlar seçim
döneminde (2020-01 → 2023-10) seçildi, doğrulama döneminde (2023-11 → 2026-10) sınandı.

| Coinler | Seçim dönemi | Doğrulama dönemi |
|---|---|---|
| **Sabit liste (varsayılan, 10 büyük coin)** | +%110/yıl, düşüş %56 | **+%62/yıl, düşüş %25** |
| Son ayın en hacimli 10 / 20 / 40 / 60 / 80'i | +%226 … +%697/yıl | **hepsinde hesap eridi** (30 USDT → 7 USDT ya da sıfır) |
| En az 3 yıllık, 6 ay ort. hacim: ilk 10 | +%262/yıl, düşüş %55 | +%55/yıl, düşüş %28 |
| … ilk 20 | +%200/yıl, düşüş %59 | +%81/yıl, düşüş %33 |
| … ilk 40 | +%224/yıl | +%11/yıl, düşüş %78 |
| … ilk 60 / 80 | +%247/yıl | −%8 / −%42/yıl |

Ham hacim sıralaması 2024-2026'da yeni çıkan hype / meme coinleri (TRUMP, FARTCOIN, WIF, 1000PEPE, RIVER, MYX ...)
öne çıkarıyor: bunların çöküşleri toparlanmadı. Bu yüzden `FUTURES_UNIVERSE=N` "en hacimli N **köklü** coin"dir: en az
`FUTURES_UNIVERSE_MIN_AGE_DAYS` (1095 gün = 3 yıl) gündür listelenen kripto paritelerden son `FUTURES_UNIVERSE_AVG_DAYS`
(180) günün ortalama USDT hacmine göre ilk N (canlıda sıralama günde bir yenilenir; çöküş taktiğinde her taramada tek
istekle 24 saatlik özet alınır, yalnızca tepesinden yeterince düşmüş coinlerin mumları istenir; kaldırılması planlanan
ve 30 günden yeni pariteler alınmaz). Telegram: ⚙️ Ayarlar → 🪙 Coinler → 📋 Liste / 🔝 10 · 20 · 40 · 60 · 80 · 100,
🎂 en az 1-4 yıl. Backtest aynı kuralı geçmişe uygular (ilk çalıştırmada ~22 bin küçük aylık hacim dosyası iner).
Canlı sıralama durum dosyasında saklanır (yeniden başlatmada hemen hazır); birkaç paritenin hacmi alınamazsa onlar atlanır,
sıralama hiç alınamazsa önceki sıralama, o da yoksa geçici olarak köklü paritelerin 24 saatlik hacmi kullanılır, 10 dk
sonra yeniden denenir ve Telegram'dan uyarılır (yalnız listeye düşen bot, backtestin liste dışı coinlerde açtığı
işlemleri kaçırır). `/tarama` taranan evreni ("🪙 Evren: 22 coin (en hacimli 20 + liste): BTC, ETH, ...") gösterir.

**Canlı bot karşılaştırması.** Vadeli bot her 5 dk mum için `data/futures_scans_<mod>.jsonl` dosyasına bir satır yazar
(taranan / analiz edilen coinler, genişlik, sinyaller ve sonuçları, beklemedeki coinler ya da taramanın neden yapılmadığı:
durdurulmuş, kill-switch, dondurulmuş, boş yer yok, gecikme; 30 gün tutulur). Vadeli backtest raporu bu kayıtla örtüşen
dönemde backtestin her işlemini canlı botun aynı mumdaki kaydıyla karşılaştırır ("🔍 CANLI BOT KARŞILAŞTIRMASI"): canlı da
açtı mı, açmadıysa neden (kayıt yok = bot kapalıydı, taranmadı, coin canlı evrende yoktu, coin beklemedeydi, sinyal
çıkmadı, sinyal vardı ama boş yer yoktu / minimum emir / hata). Telegram'dan 🧪 Backtest → 7 gün ile kontrol edilir.
Aynı bölüm canlı botun **ölçtüğü giriş gecikmesini** de gösterir (bkz. "Canlı giriş gecikmesi: ölçüm ve hızlı giriş").

Bölüm ayrıca **canlı hesap büyüklüğünde bir backtest hesabı** kurar ("👤 Canlı hesap büyüklüğünde backtest"). Gerekçe:
A hesabı 2020'den beri büyüdüğü için büyük hesap kuralları ve derinlik sınırıyla çalışır, küçük canlı hesabın girdiği
sinyalleri atlayabilir. Bu hesap kayıt aralığının başındaki gerçekleşen bakiyeyle (`data/equity_futures_<mod>.csv`)
başlar; ayarlar aynı, kill-switch açık. Gösterdikleri:

- aralıktaki işlem sayısı ve toplam kâr/zarar, yanında canlı botunki (`data/trades_futures_<mod>.csv`);
- işlemlerinden hangilerini canlının da açtığı, açmadıysa nedeni;
- canlıda açılıp bu backtestte açılmayan pozisyonlar. Coin o sırada backtest evreninde yoksa ayrıca yazılır: backtest
  evreni ay başındaki hacim sıralamasıyla kurulur, canlı evren her gün yenilenir. Evren satırı da iki yönü gösterir
  ("backtestte olup canlıda olmayan", "canlıda olup backtestte olmayan").

Kayıt başındaki açık pozisyonlar ve son işlemlerin serisi bilinmediği için hesap sıfırdan başlar; ilk saatlerde küçük farklar
olabilir. Bakiye kaydı yoksa bu kısım çıkmaz. Karşılaştırma, backtest verisinin gerçekte bittiği yerde (BTC'nin son
mumu) kesilir. Son günün mumları alınamadıysa bölüm bunu "⚠️ Backtest verisi ... bitiyor" satırıyla yazar; o saatlerde
"canlıda açılıp backtestte açılmayan" pozisyon listelenmez (bkz. "Son günün verisi").

- **İzleyen stop** (`FUTURES_TRAILING`, varsayılan kapalı; fiyat +`FUTURES_TRAILING_ACT_PCT` gidince zarar kes en iyi
  fiyatın `FUTURES_TRAILING_GAP_PCT` gerisine çekilir, Binance'teki stop emri de taşınır): seçim döneminde çoğu ayarda
  sonucu iyileştirdi ama doğrulama döneminde iyileştirmedi (sabit listede mevcut çıkışlara eklenince +%62 → +%27-48/yıl;
  köklü ilk 20'de tüm 7 ayar daha kötü). Bu stratejide getiriyi sabit Kâr Al'ın 30 dk içinde yakaladığı ilk sıçrama
  sağlıyor; izleyen stop gürültüde erken çıkarıyor.
- **Başabaş** (Telegram'da tetik +%5'e, taban +%3'e kadar): +1.5 → +0.3 en düşük düşüşü verdi (%25). Tetik +4 / +5
  getiri kazandırmadı (+%41-62/yıl), düşüşü %39'a çıkardı; köklü ilk 20'de getiriyi +%1-10/yıla indirdi.
- Zaman stopu 60 / 120 dk (izleyensiz): doğrulama döneminde +%51 / +%54/yıl (30 dk: +%62).

#### İşlem sayısını artırmak (Kasım 2026 araştırması, varsayılanlar buna göre)
Aynı veri ve dönemler; önce 5 dk çıkışlarla ~150 senaryo tarandı, finalistler 1 dk çıkışlarla doğrulandı. Önceki
varsayılanla en büyük kayıp "fırsat kaçırma"ydı: tüm dönemde 17.885 sinyal mumunun 11.861'i açık pozisyon, 3.797'si
coin beklemesi, 1.138'i zarar serisi molası yüzünden atlanıyordu.

| Ayar | 2020-01 → 2023-10 | 2023-11 → 2026-10 |
|---|---|---|
| Önceki (liste, coin bekleme 30 dk, zarar sonrası 240 dk, 3 zarar kes → 4 sa mola) | 161 işlem/yıl, +%123/yıl, düşüş %56 | 53 işlem/yıl, +%62/yıl, düşüş %25 |
| **Yeni: liste ∪ köklü 20, kârdan sonra beklemesiz, zarar sonrası 240 dk, mola yok** | **242/yıl, +%379/yıl, düşüş %57** | **137/yıl, +%99/yıl, düşüş %30** |
| Yeni + "1 saatte ≥%6" ek kuralı (eklenmedi) | 366/yıl, +%189/yıl, düşüş %74 | 235/yıl, +%182/yıl, düşüş %38 |
| Yeni + aynı anda 2 pozisyon (eklenmedi) | 333/yıl, +%277/yıl, düşüş %81 | 184/yıl, +%147/yıl, düşüş %45 |

Yıl yıl (her yıl 30 USDT ile): yeni ayarlar 7/7 yıl kârlı (2020 +%190, 2021 +%4.157, 2022 +%114, 2023 +%117,
2024 +%229, 2025 +%46, 2026 +%13); önceki ayarlar 2020'de −%11'di. Tüm dönem tek hesap: 30 → ~101.000 USDT (önceki
~2.800), 1.337 işlem (önceki 778); kill-switch hiç tetiklenmedi. Stres: 5 kat kayma +%38/yıl (önceki +%40), 2 kat
komisyon +%54/yıl; stopların fitilin yarısında dolduğu kötümser varsayımda −%1/yıl (önceki −%5).

Denenip **alınmayanlar**: aynı anda birden çok pozisyon (bakiye bölünerek: işlem ↑ ama getiri ↓; tam büyüklükte:
düşüş %80'e çıktı), daha düşük eşik (4 sa ≥ %7-9: seçim döneminde kâr düştü), 8 / 12 / 24 saatlik pencereler (zayıf),
1 saatlik ek kural (≥ %6 doğrulamada iyi ama ≥ %7 iki dönemde de kötü: tutarsız), likidasyon şartıyla daha düşük eşik,
daha kısa zaman stopu (kâr ↓), köklü 30 ve üstü (doğrulamada bozuldu), short / pompa sönmesi (çoğu ayarda zarar).

Canlı bota uygulamak için: Telegram → ⚙️ Ayarlar → **⭐ Önerilen ayarlar** (onay ister; bekleme, mola, evren ve
çıkışları birlikte yazar). Bekleme ve mola değerleri vadeli profilindedir: spot bir stratejiye dönünce spot
varsayılanları (30 dk, 3 zarar kes) geri gelir.

#### Dinamik çöküş kuralları ve ızgara testi (`--izgara`, Kasım 2026)
Mevcut ana kural (`FUTURES_CRASH_HOURS` / `FUTURES_CRASH_DROP_PCT`) aynen duruyor; aşağıdakiler ona **eklenir** ve
hepsi varsayılan kapalıdır (açılmadıkça bot eskisi gibi çalışır). Canlı bot ve backtest aynı fonksiyonları kullanır
(`strategy.crash_state` / `crash_entries`). Telegram: ⚙️ Ayarlar → 🧭 Giriş sinyali.

| Ayar | Ne yapar |
|---|---|
| `FUTURES_CRASH_EXTRA` | Ana kurala **VEYA** ile eklenen pencereler `saat:%`, ör. `1:5,12:15` = mikro (1 saatte %5) / standart (ana kural, 4 saatte %10) / makro (12 saatte %15) çöküş: herhangi biri yeter |
| `FUTURES_CRASH_Z` (+ `_MIN_PCT`) | Sabit yüzdeler yerine **oynaklık eşiği**: düşüş, coinin o süredeki olağan hareketinin (pencereden önceki 24 saatin 5 dk getirilerinin standart sapması × √mum sayısı) en az Z katı olmalı ("son 4 saatte 3 standart sapma"); en az `FUTURES_CRASH_Z_MIN_PCT` (%3) düşüş de aranır |
| `FUTURES_CONFIRM` (+ `_BARS`, `_VOLUME_RATIO`) | **İzleme modu / kapitülasyon teyidi**: `close` = çöküş mumunun kapanışında hemen al (önceki davranış); `volume` = çöküşten sonraki `FUTURES_CONFIRM_BARS` (12 = 1 saat) mum içinde hacmi önceki 20 mumun 3 katı olan mumda; `green` = ilk yeşil mumda; `either` = hangisi önce gelirse |

**Izgara testi:** `python main.py --backtest --strateji futures --izgara` (Telegram: 🧪 Backtest → Tür: Vadeli ızgara
testi). 1) 96 giriş kuralı: düşüş süreleri [1, 2, 4, 8 saat] × oranları [%5, 8, 10, 15] × teyit [sadece kapanış, hacim
zirvesi, ilk yeşil mum] + mikro/standart/makro × 4 teyit + oynaklık eşiği [1, 2, 4, 8 saat] × [2.5, 3, 4σ] × 3 teyit +
ana kurala eklenen pencereler; 2) en iyi giriş kurallarıyla 48 çıkış (TP / SL / başabaş / zaman stopu); 3) adaylar
1 dk mumlarla ve 3 kat kaymayla doğrulanır, en iyi 2 yapılandırma ayar satırlarıyla raporlanır (10-30 dk). Veri:
2020-01 → 2026-11, liste ∪ köklü 20, 2x, 30 USDT; seçim dönemi 2020-01 → 2023-10, doğrulama 2023-11 → 2026-11.

Bulgular (önce 5 dk mumlarla, sonra 1 dk ile doğrulandı):
- **"İlk yeşil mum" teyidi her pencerede kârı düşürdü** (ör. 4 sa %10: işlem başı +%0.46 → +%0.05; düşüş durup ilk
  yeşil mum geldiğinde dönüşün çoğu kaçmış oluyor). **Hacim zirvesi** işlem başı sonucu artırdı ama işlemi %60-90
  azalttı (4 sa %10: 189 → 73/yıl): hedefin tersi.
- **Oynaklık (σ) eşiği** aynı işlem sayısında sabit yüzdeden kötü (1 sa 4σ: 316/yıl, işlem başı +%0.12; 1 sa %5:
  365/yıl, +%0.19). Likidasyon şelaleleri kaldıraç seviyelerine bağlı sabit yüzdelerde tetikleniyor, σ'da değil.
- Tek pencerede eşiği düşürmek işlemi çok artırıyor ama işlem başı sonucu sıfıra indiriyor (4 sa %5: 1.104/yıl,
  −%0.04; 8 sa %8: 649/yıl, +%0.04). Mikro/standart/makro VEYA mevcut çıkışlarla yılda 479 işlem ama kazanma %65.
- **Asıl kazanç çıkışlarda:** ek 1 saatlik pencerenin sinyalleri, başabaşın +1 → +0.3'e, SL'nin 5'e, TP'nin 8'e ve
  zaman stopunun 45-60 dk'ya çekilmesiyle kârlı hâle geliyor. Başabaş tabanı +0.2 daha da iyi görünüyor ama maliyete
  (komisyon + kayma ≈ %0.14) çok yakın: kayma 3-5 katına çıkınca bu küçük kazançlar zarara dönüyor (kazanma %85 → %20).

| 1 dk çıkışlarla | İşlem/yıl (seçim / doğr.) | Kazanma | Toplam (sabit poz.) | Yıllık getiri seçim / doğr. | Maks. düşüş seçim / doğr. | Kârlı yıl | Kayma ×3: yıllık |
|---|---|---|---|---|---|---|---|
| Mevcut (4 sa %10, TP 6 / SL 4 / BE 1.5 → 0.3 / 30 dk) | 195 (241 / 137) | %70.0 | +%526 | +%385 / +%99 | %57 / %30 | 7/7 | +%216 / +%73 |
| **🏆 #1: + 1 sa %6 + 12 sa %15**, TP 8 / SL 5 / BE 1 → 0.3 / 45 dk | **410 (489 / 308)** | %79.7 | +%726 | +%721 / +%146 | %66 / %54 | 5/7 | +%220 / +%62 |
| **🥈 #2: + 1 sa %6**, TP 8 / SL 5 / BE 1 → 0.3 / 45 dk | **343 (411 / 257)** | %81.2 | +%719 | +%587 / +%213 | %52 / %39 | 7/7 | +%236 / +%100 |
| En çok işlem (kırılgan): + 1 sa %5 + 12 sa %15, TP 8 / SL 5 / BE 0.7 → 0.2 / 45 dk | 608 (721 / 464) | %83.8 | +%603 | +%394 / +%108 | %76 / %63 | 6/7 | +%94 / +%2 |

Yıl yıl (her yıl 30 USDT ile, tek hesap): mevcut 2020 +%190, 2021 +%4.157, 2022 +%114, 2023 +%117, 2024 +%229, 2025
+%46, 2026 +%13; **#1** +%2.789, +%7.285, **−%1, −%11**, +%444, +%511, +%73; **#2** +%840, +%7.290, +%44, +%9, +%545,
+%642, +%66. #1 yılda 400 işlem hedefini tutturuyor ama durgun 2022-2023'te kazanamadı; **#2 her yıl kârlı ve maliyet
artışına daha dayanıklı** (önerilen). Kazanma oranının yükselmesi büyük ölçüde başabaş stopuyla küçük kârla kapanan
işlemlerden (çıkışların ~%60'ı): işlem başı net sonuç #2'de +%0.31 (mevcut +%0.39), ama işlem sayısı arttığı için toplam
kâr daha yüksek. Kâr korunarak ulaşılabilen en yüksek işlem sayısı sağlam ayarlarda 1.8-2.1 kat (yılda 343-410); 3-4
kat yalnızca maliyet varsayımına çok duyarlı ayarlarla mümkün oldu. `--izgara` komutu bu iki yapılandırmayı kendiliğinden
bulur (aynı veriyle aynı sonuç).

Uygulamak için: Telegram → 🧭 Giriş sinyali → **🏆 Izgara #1** ya da **🥈 Izgara #2** (onay ister; testteki evren ve
bekleme ayarlarını da yazar) ya da `.env`'de `FUTURES_CRASH_EXTRA=1:6` + `TAKE_PROFIT_PCT=8 STOP_LOSS_PCT=5
BREAKEVEN_TRIGGER_PCT=1 BREAKEVEN_FLOOR_PCT=0.3 MAX_HOLD_MINUTES=45` (#2; #1 için `FUTURES_CRASH_EXTRA=1:6,12:15`).
Önce test modunda (paper) izleyin.

#### Faz 3: ek giriş modülleri ve geniş evren (`--modul-izgara`, Kasım 2026)
Çöküş kuralına **VEYA** ile eklenebilen üç modül; hepsi varsayılan kapalı (Telegram: 🧭 Giriş sinyali → 🧩 Ek
modüller). Tek pozisyon kuralı aynen geçerli; aynı anda birden çok sinyal varsa öncelik çöküş > pompa > kırılım >
Bollinger. Canlı bot ve backtest aynı fonksiyonları kullanır; Bollinger / kırılım açıkken her coinin mumları her 5
dakikada (çok coinde paralel) istenir, pompa açıkken 24 saatlik dibinin yeterince üstündeki coinler de taranır.

| Ayar | Ne yapar |
|---|---|
| `FUTURES_PUMP_RULES` | **Pompa dönüşü SHORT:** son H saatte en az %X YÜKSELEN coinde 5 dk mum kapanışında short, ör. `1:6,4:10,12:15` |
| `FUTURES_BB` (+ `_STD`, `_RSI_LOW`, `_RSI_HIGH`) | **Bollinger (20, 2) + RSI(14):** kapanış alt bandın altında ve RSI < 25 → long; üst bandın üstünde ve RSI > 75 → short (`off` / `both` / `long` / `short`) |
| `FUTURES_BREAKOUT` (+ `_VOLUME_RATIO`, `_HOURS`) | **Hacimli kırılım LONG:** hacim önceki 20 mumun 3 katından fazla ve kapanış son 4 saatin zirvesinin üstünde |
| `FUTURES_UNIVERSE` | Telegram'da artık 120 / 150 seçenekleri de var (en fazla 150) |

**Test:** `python main.py --backtest --strateji futures --modul-izgara` (Telegram: 🧪 Backtest → Tür: Vadeli modül
ızgarası). Çıkışlar sabit: TP 8 / SL 5 / başabaş +1 → +0.3 / 45 dk (🥈 #2), 2x, 30 USDT; 2020-01 → 2026-11; önce 5 dk
mumlarla tarama, sonra 1 dk ile doğrulama ve 3 kat kayma. Not: 3 yıllık yaş kuralıyla 2020-2022'de yalnızca ~11 köklü
coin vardı; 120-150 coinlik evren ancak 2024'ten itibaren oluşuyor.

| Liste ∪ köklü 20 coin | İşlem/yıl | Kazanma | İşlem başı | Yıllık getiri seçim / doğr. | Maks. düşüş | Kayma ×3 |
|---|---|---|---|---|---|---|
| Çöküş #2 (mevcut en iyi, 1 dk) | 343 | %81.2 | +%0.31 | +%587 / +%213 | %52 / %39 | +%236 / +%100 |
| Çöküş + pompa short (1 dk) | **1.008** | %74.1 | +%0.03 | −%32 / −%23 | %96 / %90 | eridi |
| Yalnız pompa short (1 dk) | 739 | %71.4 | −%0.11 | eridi | %98 / %95 | eridi |
| Yalnız Bollinger + RSI, long + short (5 dk) | 3.844 | %51.5 | −%0.13 | eridi | %92 / %91 | eridi |
| Yalnız hacimli kırılım (5 dk) | 3.477 | %41.0 | −%0.12 | eridi | %92 / %95 | eridi |
| HEPSİ: çöküş + pompa + Bollinger + kırılım (5 dk) | 5.520 | %47.6 | −%0.09 | eridi | %95 / %92 | eridi |
| HEPSİ, 1 dk ile yalnızca 2025 | 5.395 | %42.9 | −%0.13 | 2025'te tek hesap −%91 | %91 | −%91 |

Yıl yıl (her yıl 30 USDT ile, 1 dk): çöküş #2 2020 +%840, 2021 +%7.290, 2022 +%44, 2023 +%9, 2024 +%545, 2025 +%642,
2026 +%66 (7/7); **çöküş + pompa** +%89, +%40, −%66, −%61, −%26, +%148, −%67 (3/7, tek hesap 30 → 3 USDT); yalnız
pompa short 7 yılın 6'sında zararda (2021 −%92, 2023 −%85, 2024 −%85).

| Çöküş #2, evren genişliği | İşlem/yıl (2024-26) | İşlem başı (2024-26) | Doğrulama yıllık | Kayma ×3 doğr. |
|---|---|---|---|---|
| 20 köklü + liste (1 dk) | 343 (257) | +%0.29 | +%213 | +%100 |
| 30 (1 dk) | 397 (368) | +%0.12 | +%64 | −%4 |
| 40 (1 dk) | 458 (506) | +%0.03 | −%19 (2024 −%52) | eridi |
| 60 (5 dk) | 590 (812) | +%0.03 | −%28 | eridi |
| 120 (5 dk) | 973 (1.682) | −%0.02 | eridi | eridi |
| 150 (1 dk) | 1.118 (1.974) | −%0.07 | eridi (2024 −%92, 2025 −%92, 2026 −%91) | eridi |

Sonuç: **yılda 1.000+ işleme kârla ve kayma stresini geçerek ulaşan birleşim yok.** İşlem sayısı kolayca artıyor
(pompa ekleyince 1.008, 150 coinde 1.118, hepsi birlikte 5.000-8.000/yıl) ama işlem başı net sonuç maliyetin
(komisyon + kayma ≈ %0.14) altına iniyor. Modüller kendi tipik çıkışlarıyla da (TP 0.6-3, SL 0.6-2, 30-240 dk; 7 çıkış
× 4 modül) denendi: 28 birleşimin 28'i zararda. Pompa short'ta kazanma oranı %70-79 olsa da sürmekte olan pompalar
zarar kes'e gidiyor; Bollinger ve kırılımın 5 dk hareketi maliyeti karşılamıyor (önceki araştırmadaki 37 sinyal
ailesiyle aynı sonuç). Çöküş long'unun avantajı likidasyon zincirinin zorla satışından geliyor; bunun simetriği
pompalarda yok, geniş evrende de küçük / yeni coinlerin çöküşleri toparlanmıyor. Öneri: 🥈 #2 (liste ∪ köklü 20).

#### Faz 4: limit (maker) giriş, fonlama sıkışması, trend içi düzeltme, günlük hacim evreni (`--faz4-izgara`)
Dört yeni yapı; hepsi varsayılan kapalı, mevcut ayarlar değişmedi. Canlı bot ve backtest aynı fonksiyonları kullanır.

| Ayar | Ne yapar |
|---|---|
| `FUTURES_ENTRY_ORDER=limit` (+ `FUTURES_LIMIT_OFFSET_PCT`, `FUTURES_LIMIT_TTL_MIN`) | **Limit (maker) giriş:** sinyalde piyasa emri yerine en iyi alış (bid) fiyatının %0.05 altına **post-only** (GTX) limit emir; 3 dk içinde dolmazsa iptal (fırsat kaçar). Kısmen dolarsa dolan kadarı pozisyon olur; bot kapanırken (Ctrl+C / `systemctl stop`) bekleyen emir iptal edilir. Telegram: 🎯 Çıkışlar ve Emirler |
| `FUTURES_FUNDING=true` (+ `_RATE_PCT`, `_RULES`) | **Fonlama sıkışması LONG:** son ödenen fonlama oranı (8 saate oranlanmış; 4 / 1 saatte bir ödenen coinlerde ×2 / ×8) −%0.10 veya altında VE son 1 saatte %5 çöküş. Canlıda oranlar yalnızca çöküş şartını sağlayan coinler için istenir. Telegram: 🧩 Ek modüller |
| `FUTURES_PULLBACK=true` (+ `_RSI`, `_EMA`) | **Trend içi düzeltme LONG:** son tamamlanan 1 saatlik kapanış 1 saatlik EMA(200) üstünde VE 5 dk RSI(14) < 25. Canlıda 1 saatlik mumlar coin başına saatte bir istenir. Telegram: 🧩 Ek modüller |
| `FUTURES_UNIVERSE_MODE=daily` | **Günlük hacim havuzu:** her gün 00:00 UTC'de bir önceki günün USDT hacmine göre en hacimli N coin (`FUTURES_UNIVERSE=30`, yaş için `FUTURES_UNIVERSE_MIN_AGE_DAYS`; Telegram'da ≥30 gün seçeneği). Telegram: 🪙 Coinler |

Öncelik (aynı anda birden çok sinyal): çöküş > fonlama > pompa > düzeltme > kırılım > Bollinger.

**Test:** `python main.py --backtest --strateji futures --faz4-izgara` (Telegram: 🧪 Backtest → Tür: Vadeli Faz 4
ızgarası). Yalnızca long; çıkışlar sabit: TP 8 / SL 5 / başabaş +1 → +0.3 / 45 dk (🥈 #2), 2x, 30 USDT; 2020-01 →
2026-11; 5 dk mumlarla tarama, öne çıkanlar 1 dk mumlarla doğrulandı; kayma ×1 ve ×3. Komisyon Binance VIP0: piyasa
(taker) %0.05, limit (maker) %0.02 (normal hesapta maker iadesi / sıfır komisyon yok). Limit emir modeli: referans
sinyal anındaki fiyat, 3 dk içinde fiyat limitin %0.02 ötesine geçerse limit fiyattan dolar (yalnızca dokunması yetmez:
kuyrukta önümüzdeki emirler önce dolar), geçmezse işlem yok.

**1) Limit (maker) giriş, çöküş #2, liste ∪ köklü 20 (1 dk):**

| Giriş | İşlem/yıl | Kazanma | İşlem başı | Yıllık seçim / doğr. | Maks. düşüş | Kayma ×3: işlem başı, yıllık |
|---|---|---|---|---|---|---|
| Piyasa emri (şimdiki) | 343 | %81.2 | **+%0.31** | +%587 / +%213 | %52 / %39 | +%0.22, +%236 / +%100 |
| Limit bid −%0.02 | 315 | %78.6 | +%0.21 | +%149 / +%111 | %80 / %43 | +%0.18, +%98 / +%77 |
| Limit bid −%0.05 (önerilen deneme) | 307 | %78.6 | +%0.23 | +%234 / +%105 | %82 / %44 | +%0.20, +%158 / +%73 |
| Limit bid −%0.10 | 298 | %78.6 | +%0.22 | +%201 / +%73 | %69 / %47 | +%0.18, +%131 / +%47 |
| Limit −%0.05, dolmazsa piyasa emri | 322 | %77.8 | +%0.21 | +%190 / +%86 | %82 / %58 | +%0.16, +%105 / +%47 |
| Limit −%0.05, maker komisyonu %0 olsaydı | 307 | %78.6 | +%0.26 | +%286 / +%124 | %80 / %43 | +%0.22, +%195 / +%89 |

Limit emir maliyeti gerçekten düşürüyor: işlem başı komisyon %0.099 → %0.069 ve girişte kayma yok; kayma 3 katına
çıkınca piyasa emrinde işlem başı −%0.09 kaybedilirken limitte yalnızca −%0.04 (yalnızca çıkış kayıyor). Ama emirlerin
%11'i (−%0.10'da %16) dolmuyor ve **dolmayanlar en iyi işlemler:** aynı sinyaller piyasa emriyle ortalama **+%1.06**
kazanıyordu (%93'ü kârlı; çöküşten anında sıçrayanlar), dolanlar ise +%0.22 (düşüşü sürenler). Bu "ters seçim"
tasarruftan büyük: işlem başı +%0.31 → +%0.23, yıllık getiri yaklaşık yarıya iniyor; kayma 3 katına çıksa bile piyasa
emri önde. Dolmayınca piyasa emriyle girmek (yedek) de kötü: sıçramayı geç ve pahalı yakalıyor.

**2) Fonlama sıkışması ve trend içi düzeltme, liste ∪ köklü 20 (1 dk):**

| Kural | İşlem/yıl | Kazanma | İşlem başı | Yıllık seçim / doğr. | Maks. düşüş | Kayma ×3 | Kârlı yıl |
|---|---|---|---|---|---|---|---|
| Çöküş #2 (şimdiki) | 343 | %81.2 | +%0.31 | +%587 / +%213 | %52 / %39 | +%0.22 | 7/7 |
| Çöküş + fonlama (−%0.10, 1 sa %5) | 347 | %81.2 | +%0.30 | +%555 / +%232 | %55 / %46 | +%0.21 | 6/7 |
| Yalnız fonlama (−%0.05, 1 sa %5) | 44 | %82.9 | +%0.16 | +%9 / +%7 | %47 / %43 | +%0.02 | 4/7 |
| Çöküş + düzeltme (EMA200, RSI < 25) | **1.242** | %56.3 | −%0.01 | +%40 / eridi | %99 / %91 | −%0.09 | 2/7 |
| Yalnız düzeltme (RSI < 20) | 384 | %51.6 | −%0.01 | +%22 / −%49 | %89 / %92 | −%0.09 | 4/7 |

Fonlama: büyük coinlerde 8 saatlik fonlama nadiren −%0.10'un altına iner (ETH 2023-2024'te en düşük −%0.02); iner ve
aynı anda 1 saatte %5 çöküş olursa da bu genellikle zaten çöküş kuralına (1 saatte %6 / 4 saatte %10) giriyor: modül
yılda yalnızca ~4 işlem ekledi, sonuç neredeyse aynı (2023 +%9 → −%8). Tek başına seyrek (yılda ~45) ve 3 kat kaymada
başabaş. Düzeltme: işlem sayısını 343'ten **1.242'ye** çıkarıyor ama 5 dk RSI < 25 dipleri yükseliş trendinde de çoğu
zaman sürüyor (kazanma %56); çöküş + düzeltme yıl yıl 2020 +%131, 2021 +%6.969, 2022 −%92, 2023 −%81, 2024 −%58,
2025 −%66, 2026 −%91 (tek hesap 30 → 3 USDT).

**3) Günlük "en hacimli 30" havuzu (yaş filtresi olmadan ve ≥3 yıl):**

| Evren, kural | İşlem/yıl | Kazanma | İşlem başı | Yıllık seçim / doğr. | Maks. düşüş | Kârlı yıl |
|---|---|---|---|---|---|---|
| Liste ∪ köklü 20 (aylık, 6 ay ort. hacim), çöküş #2 (1 dk) | 343 | %81.2 | +%0.31 | +%587 / +%213 | %52 / %39 | 7/7 |
| Günlük 30, ≥3 yıl, çöküş #2 (1 dk) | 731 | %77.7 | +%0.05 | +%405 / eridi | %69 / %95 | 4/7 |
| Günlük 30, ≥3 yıl, çöküş + fonlama (1 dk) | 780 | %77.3 | +%0.07 | +%459 / eridi | %69 / %94 | 3/7 |
| Günlük 30, ≥3 yıl, çöküş + düzeltme (1 dk) | 1.787 | %59.9 | −%0.05 | +%5 / eridi | %99 / %92 | 1/7 |
| Günlük 30, ≥30 gün, çöküş #2 (1 dk) | **3.699** | %77.8 | −%0.03 | +%1.620 / eridi | %77 / %92 | 2/7 |
| Günlük 30, ≥30 gün, çöküş #2, limit giriş (1 dk) | 3.379 | %75.9 | −%0.10 | +%60 / eridi | %100 / %94 | 2/7 |
| Günlük 30, ≥30 gün, çöküş + düzeltme (1 dk) | **4.937** | %70.9 | −%0.06 | eridi / eridi | %100 / %92 | 2/7 |
| Günlük 30, ≥30 gün, yalnız fonlama −%0.05 (1 dk) | 1.364 | %77.6 | −%0.04 | −%4 / eridi | %92 / %92 | 2/7 |
| Günlük 30, ≥30 gün, yalnız düzeltme RSI < 20 (1 dk) | 908 | %64.7 | +%0.02 | +%211 / eridi | %92 / %93 | 2/7 |

Günlük 30 coin, ≥3 yıllık olanlarla bile yıl yıl: 2020 +%135, 2021 +%15.549, 2022 +%5, 2023 +%10, **2024 −%88, 2025
−%66, 2026 −%91**. Yaş filtresi olmadan çöküş #2 yılda 3.699 işlem yapıyor: 2021 boğasında hype coinlerle tek yılda
+%460.000 (!), sonra 2022 −%92, 2023 −%67, 2024 −%91, 2025 −%91, 2026 −%92. Yaş filtresi olmadan 7 yılda **627 farklı coin** günün ilk 30'una giriyor (FARTCOIN, PNUT, AIXBT,
USUAL, PUMP...): dünün hacim patlaması çoğu zaman bir hype / yeni listeleme dalgası; bu coinlerin çöküşleri
toparlanmıyor. "Hacim varsa kalite vardır" varsayımı tutmadı: 6 aylık ortalama hacim + 3 yıl yaş (şimdiki ayar)
hype'ı eliyor, günlük hacim eleyemiyor.

Sonuç: **dört yapıdan hiçbiri #2'yi geçemedi.** Limit emir maliyeti %0.05 düşürse de en iyi sıçramaları kaçırıyor;
fonlama sinyali çöküşle örtüşüyor; düzeltme ve günlük havuz işlem sayısını 1.000-6.000'e çıkarıyor ama işlem başı
sonuç maliyetin altına iniyor. Öneri: 🥈 #2 (liste ∪ köklü 20, piyasa emri), yeni modüller kapalı; denemek isterseniz
yalnızca test modunda (paper).

#### Faz 5: dalga modu — kârı azaltmadan daha çok işlem (Kasım 2026)
**Bulgu:** tek pozisyon kuralı yüzünden #2 sinyallerin çoğunu atıyor. Her coini kendi başına sayınca yılda ~1.500
işlem fırsatı var, #2 bunların ~%20'sini alabiliyor; atlananların %91'i "başka coinde açık pozisyon var" yüzünden ve
alınanlar kadar kârlı (ortalama +%0.32, kazanma %80). Kâr piyasa geneli likidasyon dalgalarında toplanıyor:

| Son 1 saatte %3+ düşen coin (genişlik) | Bağımsız işlem | Ortalama | Seçim dönemi | Doğrulama dönemi |
|---|---|---|---|---|
| 0-1 (yalnız çöküş) | 2.400 | −%0.08 | −%0.13 | −%0.02 |
| 2-7 | 1.418 | +%0.25 | +%0.20 | +%0.41 |
| 8+ (piyasa geneli dalga) | 6.559 | +%0.46 | +%0.45 | +%0.49 |

Buna göre iki ayar eklendi (varsayılan kapalı; Telegram: 🧭 Giriş sinyali → 🌊 Dalga modu, ⭐ Faz 5 seti tek dokunuş):

| Ayar | Ne yapar |
|---|---|
| `FUTURES_MAX_POSITIONS` (+ `FUTURES_EXTRA_BREADTH`) | Aynı anda en fazla N pozisyon (farklı coinler); her pozisyonun teminatı bakiyenin `FUTURES_MARGIN_USAGE_PCT / N`'i. İlk pozisyon her sinyalde, sonrakiler yalnızca genişlik ≥ `FUTURES_EXTRA_BREADTH` (8) iken açılır. Bot pozisyon açıkken de her 5 dk'da tarar. |
| `FUTURES_ISOLATED_SIZE_PCT` (+ `FUTURES_ISOLATED_BREADTH`) | Genişlik `FUTURES_ISOLATED_BREADTH`'in (2) altındaysa (yalnız çöküş) pozisyon bu büyüklükte (%; 50 = yarım). |

Genişlik canlı botta her taramada taranan tüm coinlerden (beklemedeki ve açık pozisyondaki coinler dahil), backtestte
o tarihteki evrenin tüm coinlerinden aynı kuralla ölçülür. Rapor: genişliğe göre işlem başı döküm ve "🌊 Dalga modu" /
"Tek pozisyon" karşılaştırma satırları (`python main.py --backtest --strateji futures --tum-donem`).

Sonuç (liste ∪ köklü 20, 🥈 #2 girişi ve çıkışları, 30 USDT, 2020-2026, 1 dk):

| Ayar | İşlem/yıl | Kazanma | İşlem başı | Yıllık seçim / doğr. | Maks. düşüş | Kayma ×3: yıllık | Kötümser stop: 30 USDT → |
|---|---|---|---|---|---|---|---|
| #2 (tek pozisyon, 2x) | 343 | %81.2 | +%0.31 | +%587 / +%212 | %52 / %39 | +%236 / +%100 | 374 USDT |
| #2 + yalnız çöküş %50 | 343 | %81.2 | +%0.31 | +%571 / +%212 | **%46 / %34** | +%282 / +%127 | **699 USDT** |
| **Faz 5 seti: 2 pozisyon, 3x, ek ≥8, yalnız çöküş %50** | **449** | **%81.7** | **+%0.34** | **+%690 / +%233** | %71 / %42 | **+%322 / +%134** | **Mayıs 2021'de eridi** |
| Aynı set 2x | 449 | %81.7 | +%0.34 | +%350 / +%136 | %55 / %30 | +%194 / +%86 | 57 USDT |
| Aynı set 4x | 449 | %81.7 | +%0.34 | +%1.122 / +%346 | %82 / %54 | — | — |

Yıl yıl (her yıl 30 USDT ile): Faz 5 seti 2020 +%547, 2021 +%14.005, 2022 +%50, 2023 +%91, 2024 +%278, 2025 +%499,
2026 +%106 (#2: +%840, +%7.290, +%44, +%9, +%545, +%642, +%66). İkinci pozisyonda açılan 1.059 işlem ortalama +%0.42.
Bedeli: en büyük düşüş 12-13 Mart 2020'de %71 (iki pozisyon birlikte zarar kesti; #2'de %52) ve "kötümser stop
dolumu" stresinde (zarar kes, stopun ötesindeki fitilin yarısından dolarsa) 19-20 Mayıs 2021'de hesap eridi; #2
erimedi. "Yalnız çöküş %50" ise her senaryoda #2'ye eşit ya da daha iyi (daha az düşüş), ama işlem sayısını artırmaz.
Denenen ve elenenler: sermayeyi N'e bölüp aynı kaldıraçla çok pozisyon (5 pozisyon: yılda 688 işlem ama yıllık getiri
+%90 / +%40), dalga şartı olmadan aynı büyüklükte 2-3 pozisyon (düşüş %84-93), zarardan sonra beklemeyi kaldırmak
(yılda 444 işlem ama doğrulamada düşüş %67, 3 zararlı yıl), dalgada çöküş eşiğini düşürmek (işlem başı en iyi hâlde
#2 düzeyinde, getiri artmıyor), ilk pozisyon kârdayken ikinciyi açmak (düşüş azalıyor ama ek işlemlerin çoğu kayboluyor).

#### Faz 6: dalgada yeniden giriş, dalga eşikleri, küçük ek pozisyonlar (Kasım 2026)
Faz 5'in üzerine (Faz 5 ayarları ve ⭐ Faz 5 seti değişmedi) üç bulgu:

1. **Dalgada zarar sonrası yeniden giriş en kârlı işlem.** Piyasa geneli çöküşte zarar kesen coin genelde düşmeye devam
   edip daha derinden dönüyor; 240 dk zarar sonrası bekleme bu ikinci girişi kaçırıyordu. Beklemesiz koşuda (#2 + yalnız
   çöküş %50, sabit tutar) zarardan sonraki 240 dk içinde açılan işlemler:

   | Son 1 saatte %3+ düşen coin | Sıradan işlem | Zarar sonrası yeniden giriş |
   |---|---|---|
   | 0-1 (yalnız çöküş) | 613 işlem, +%0.04 | 632 işlem, +%0.02 |
   | 2-7 | 490 işlem, +%0.23 | 231 işlem, +%0.17 |
   | 8-11 | 259 işlem, +%0.23 | 96 işlem, +%0.61 |
   | 12+ | 515 işlem, +%0.69 | 207 işlem, +%1.10 |

   Bekleme yalnız çöküşte doğru, dalgada zarar ettiriyor. Kural: genişlik ≥ 3 iken bekleme atlanır (2-12 arası her eşik
   iyileştirdi); bekleme süresi bitene kadar coine yalnızca dalgada girilir (araya kârlı bir yeniden giriş girse de).
2. **Dalga eşikleri.** 12+ coin düşerken 1 saatte %5 veya 4 saatte %8 düşüş de sinyal. Faz 5'te tek başına getiriyi
   artırmamıştı; yeniden girişle birlikte işlem sayısını da getiriyi de artırıyor (erken girip stop olan coine dipte
   tekrar girilebiliyor).
3. **Küçük ek pozisyonlar.** Faz 5'te iki pozisyon eşit: işlemlerin çoğu tek pozisyon olduğundan dalga dışında da ilk
   pozisyon #2'nin %75'i kadardı. Faz 6'da ilk pozisyon #2 boyunda (3x, bakiyenin %63.3'ü teminat = bakiyenin 1.9 katı),
   dalgada açılan 3 ek pozisyonun her biri bunun 1/6'sı; hepsi açıkken toplam bakiyenin 2.85 katı (Faz 5 kadar).

| Ayar | Ne yapar |
|---|---|
| `FUTURES_REENTRY_BREADTH` | Genişlik bu değer veya üstündeyken zarar sonrası bekleme (`LOSS_COOLDOWN_MINUTES`) atlanır; `SYMBOL_COOLDOWN_MINUTES` ve kara liste (coin karnesi) yine geçerli. 0 = kapalı. |
| `FUTURES_WAVE_RULES` + `FUTURES_WAVE_BREADTH` | Genişlik ≥ `FUTURES_WAVE_BREADTH` (12) iken ek çöküş pencereleri ("saat:%", `1:5,4:8`); ana kuralın sinyal vermediği coinlerde denenir, sıralamada derinliğe göre ana kural sinyallerinin arkasında kalır. Boş = kapalı. |
| `FUTURES_EXTRA_SIZE_PCT` | Dalga modunda ek pozisyonların büyüklüğü, ilk pozisyonun yüzdesi (100 = eşit, Faz 5). Teminat ağırlıkları 1, x, x, ...: ilk pozisyon kullanılabilir bakiyenin 1 / (1 + (N-1)·x)'i. |

Telegram: 🧭 Giriş sinyali → 🌊 Dalga modu → **⭐ Faz 6 seti** (4 pozisyon, 3x, ek %16.7, yeniden giriş ≥3, dalga
eşikleri 1:5,4:8 ≥12, yalnız çöküş %50, zarar sonrası bekleme 240 dk) ya da **⭐ Faz 6 tek pozisyon** (aynı ekler tek
pozisyonla, 2x). ⭐ Faz 5 seti Faz 6 eklerini kapatır (Faz 5 tam olarak Faz 5 kalır); "⛔ Dalga modunu kapat" hepsini
kapatır. Backtest raporunda genişlik dökümüne "dalgada yeniden giriş" ve "dalga eşiği sinyali" satırları, karşılaştırmaya
Faz 6 setleri ve eklerin tek tek kapatılması eklendi.

Sonuç (liste ∪ köklü 20, 🥈 #2 girişi ve çıkışları, 30 USDT, 2020-2026, 1 dk; motorla doğrulandı):

| Ayar | İşlem/yıl | Kazanma | İşlem başı | Yıllık seçim / doğr. | Maks. düşüş | Kayma ×3: yıllık | Kötümser stop: 30 USDT → |
|---|---|---|---|---|---|---|---|
| #2 (tek pozisyon, 2x) | 343 | %81.2 | +%0.31 | +%587 / +%212 | %52 / %39 | +%236 / +%100 | 374 USDT |
| Faz 5 seti | 449 | %81.7 | +%0.34 | +%690 / +%233 | %71 / %42 | +%322 / +%134 | Mayıs 2021'de eridi |
| **Faz 6 tek pozisyon** | **388** | %81.1 | **+%0.36** | **+%1.103 / +%356** | %50 / %45 | **+%517 / +%206** | **4.628 USDT** |
| **Faz 6 seti** | **782** | %81.7 | **+%0.36** | **+%1.001 / +%353** | **%53 / %38** | **+%385 / +%224** | **647 USDT** |

Yıl yıl (her yıl 30 USDT ile): Faz 6 seti 2020 +%1.673, 2021 +%10.495, 2022 +%157, 2023 +%84, 2024 +%588, 2025 +%642,
2026 +%123 (#2: +%840, +%7.290, +%44, +%9, +%545, +%642, +%66): 7 yılın 7'sinde #2'den iyi ya da eşit. Faz 6 setinde ek
pozisyonlar yılda ~477 işlem, işlem başı +%0.38 (seçim +%0.41, doğrulama +%0.32); dalgada yeniden giriş yılda ~200
işlem, +%0.56; dalga eşiği sinyalleri yılda ~140 işlem, +%0.17. En kötü gün 12 Mart 2020: -%37 (#2: -%43). Komşu
ayarlar da (ek pozisyon kapısı 5-12, yeniden giriş eşiği 2-8, dalga eşiği genişliği 10-15 ya da kapalı, ek boyu %12-20,
3 ya da 5 pozisyon) iki dönemde de #2'den kârlı çıktı. Kötümser stop dolumu ve 3 kat kayma **birlikte** olursa her ayar
para kaybediyor: 30 USDT ile Faz 6 seti 29 USDT'de bitiyor (#2 ve Faz 5 eriyor), 300 USDT ile #2 44, Faz 5 17, Faz 6
seti 52 USDT. 40'tan fazla ayar denendi ve iki dönemin sonucuna da bakıldı; seçim yanlılığı olabilir, önce test modunda
(paper) izleyin.
Denenen ve elenenler: ek coinleri (köklü 40) yalnızca dalgada taramak (doğrulama getirisi +%212 → +%176..+%224, kötümser
stop 699 → 219..407 USDT), piyasa geneli pompada short (işlem başı ~%0; 3 kat kaymada getiriyi düşürdü), beklemeyi
yalnızca zarar kesten sonra uygulamak (işlem arttı ama kâr ve stres sonucu düştü), zarar kes %3 / %4 / %6, zaman stopu
30 / 60 dk, kâr al %6 (kâr düştü), 4x kaldıraçla büyük ek pozisyonlar (daha kârlı ama kötümser stopta 485 / 142 USDT).

#### Rapor 13 (Kasım 2026): 12 saat penceresi, kaldıraç, ek pozisyon kapısı
Bir kullanıcı raporu (Faz 6 seti + 🏆 Izgara #1 girişi `1:6,12:15` + 5x, Kâr Al piyasa emri, BNB komisyon indirimi,
33.3 USDT) motorla birebir yeniden üretildi (5.824 işlem, işlem başı +%0.320, tek hesap 8.756.340 USDT) ve ~200 ayar
seçim (2023-11 öncesi) / doğrulama (sonrası) dönemi, 3 kat kayma ve kötümser stop dolumuyla denendi.

1. **12 saat penceresi kârı düşürüyor.** Yalnız bu pencerenin bulduğu işlemler yılda ~100, kazanma %72, işlem başı
   -%0.04 (diğerleri +%0.37); 691 işlemin 483'ü tam boy ilk pozisyon olarak açılıp daha iyi sinyallerin yerini aldı.
   Kapalıyken 7 yılın 6'sında getiri daha yüksek (yalnız 2020'de açık olan önde). Aynı sonuç tek pozisyonda da var
   (🥈 #2 doğrulamada +%213, 🏆 #1 +%146). Komşu kurallar da (4 saat %8 / %9 / %11 / %12, 1 saat %5 / %5.5 / %6.5 /
   %7, ek pencereler 2:8, 8:12, 8:14, 12:12, 12:18, 24:20) `1:6` + 4 saat %10'dan kötü ya da aynı çıktı.
2. **Kaldıraç kâr / risk ayarı.** 12 saat penceresi kapalı Faz 6 setinde doğrulama dönemi yıllık getirisi 2x +%199,
   3x +%368, 4x +%593, 5x +%862, 6x +%1.153; en büyük düşüş (seçim / doğrulama) %37 / %27, %53 / %38, %66 / %48,
   %80 / %57, %87 / %64; kötümser stopta 33 USDT → 633, 781, 543, 134 USDT, 6x'te Mayıs 2021'de eridi.
3. **Ek pozisyon kapısı ≥10 coin** (`FUTURES_EXTRA_BREADTH=10`, 8 yerine): 3x / 4x / 5x'te iki dönemde de getiri biraz
   daha yüksek, en büyük düşüş ~9 puan daha az, yılda ~%4 daha az işlem; kötümser stopta 4x-5x'te daha kötü. Ek
   pozisyonları küçültmek (%7.5-12.5) doğrulamada getiriyi artırıp seçim döneminde düşürdü (ilk pozisyon büyüyor):
   sağlam değil.
4. **Kâr Al limit emir** (`FUTURES_TP_ORDER=limit`): işlem başı +%0.002, kötümser stopta biraz daha iyi.

| Ayar (33.3 USDT, BNB indirimi) | İşlem/yıl | İşlem başı | Yıllık seçim / doğr. | Son 12 ay | Maks. düşüş | Kayma ×3: doğr. | Kötümser stop: 33 USDT → |
|---|---|---|---|---|---|---|---|
| Rapordaki (5x, 1:6 + 12:15, TP piyasa) | 850 | +%0.320 | +%1.947 / +%417 | +%268 | %77 / %72 | +%192 | 32 USDT |
| 5x, 12 saat kapalı, TP limit | 781 | +%0.372 | +%1.925 / +%870 | +%376 | %80 / %57 | +%454 | 145 USDT |
| **+ ek kapısı ≥10** | 752 | +%0.382 | **+%1.953 / +%884** | **+%378** | %70 / %54 | +%464 | 108 USDT |
| 4x, 12 saat kapalı, TP limit | 781 | +%0.372 | +%1.672 / +%597 | +%272 | %66 / %48 | +%346 | 871 USDT |
| **+ ek kapısı ≥10** | 752 | +%0.382 | +%1.722 / +%606 | +%274 | **%57 / %45** | +%352 | 467 USDT |
| 3x (Faz 6 seti) + ek kapısı ≥10 | 752 | +%0.382 | +%1.169 / +%374 | +%182 | %44 / %36 | +%243 | 851 USDT |

Elenenler (aynı sette): kâr al %6-15, zarar kes %4-7, başabaş +%0.5-3 (0.5 yılda ~1.000 işlem ama doğrulamada aynı
getiri, kaymaya daha duyarlı), zaman stopu 30-180 dk (60 dk: işlem başı yüksek ama getiri düşük), izleyen stop, limit
giriş (yılda ~500 işlem, getiri üçte birin altına iner), 2 / 3 / 5 / 6 / 8 pozisyon (3 pozisyon doğrulamada daha kârlı
ama 4x-5x'te düşüş %80+), yalnız çöküş %10-100 ve eşik 1-4 coin, yeniden giriş eşiği 0 / 2 / 5 / 8, zarar sonrası bekleme 0-720 dk, coin
beklemesi 30-60 dk (kâr yarıya ya da daha aşağı iner), teminat %90, dalga eşiklerinin komşuları (≥8-20 coin; 1:4,4:7 doğrulamada
yüksek ama 5x kötümser stopta eridi). Yüzlerce ayar denendiği için seçim yanlılığı olabilir; önce test modunda izleyin.
Backtest raporu uzun pencere varsa "12 sa %15 penceresi kapalı" satırını gösterir.

#### Faz 8: ek pozisyonlarda erken başabaş (Kasım 2026, rapor 14)
> ⚠️ **Düzeltme (rapor 15):** bu bölümdeki kâr artışı backtest motorunun iyimserliğinden geliyordu. Saniyelik veriyle
> düzeltilmiş testte Faz 8 işlem sayısını artırıyor ama kârı artırmıyor (aşağıdaki "Saniyelik veriyle gerçekçilik
> düzeltmesi" bölümüne bakın). Öneri: kapalı. Bölüm, ne denendiği görülsün diye olduğu gibi bırakıldı.

Soru yine "kârı azaltmadan daha çok işlem" idi; başlangıç ayarı Faz 6 seti + 5x, giriş `1:6` + 4 saat %10, ek kapısı
≥10 (rapor 14: 5.155 işlem, tek hesap 9.435.019 USDT; motorla birebir üretildi). ~150 ayar seçim / doğrulama dönemi,
3 ve 5 kat kayma, kötümser stop dolumu ve bileşiksiz (sabit boy) yıllık getiriyle denendi.

**Tıkanan yer yuvalar.** 33.399 sinyal mumundan 5.155'i işleme dönüşüyor; 14.803'ü "açık pozisyon vardı" diye
atlanıyor (dalgada 4 yuva hep dolu). Daha çok yuva açmak işe yaramadı: aynı boylarla 6 yuva (6x) yılda 945 işlem ama
yıllık getiri +%1.942 / +%875 → +%1.762 / +%612, en büyük düşüş %71 → %87 (aynı dalgadaki pozisyonlar birlikte zarar
kesiyor); ek boyunu küçülterek 5-8 yuva da kârı düşürdü.

**İşe yarayan: ek pozisyonlar yuvayı daha çabuk boşaltsın.** `FUTURES_EXTRA_BE_TRIGGER_PCT=0.5`: dalga modunda başka
pozisyon açıkken açılan (ek) pozisyonların başabaş kalkanı fiyat +%0.5'te devreye girer (stop yine girişin
+`BREAKEVEN_FLOOR_PCT` üstüne); ilk pozisyon ana ayarda (+%1) kalır. Ek pozisyon küçük kârını kilitleyip kapanınca
yuvası hemen yeni sinyale geçer: ek pozisyon sayısı 3.038 → 3.760 (zarar kesle bitenler %11 → %6), defter daha sık
boşaldığı için ilk (büyük) pozisyon sayısı da 2.117 → 2.257. İlk pozisyonda aynı ayar doğrulama döneminde kârı
düşürdü (o kapanınca yerine gelen sinyal küçük ek pozisyon olarak açılıyor), bu yüzden yalnızca eklere uygulanır.
Tetik 0.75 → 0.6 → 0.5 → 0.4 indikçe işlem de getiri de düzenli arttı (tek bir şanslı değer değil).

| Ayar (33.3 USDT, BNB indirimi) | İşlem/yıl | Yıllık seçim / doğr. | Maks. düşüş | Kayma ×3: yıllık | Kötümser stop: 33 USDT → | Son 12 ay |
|---|---|---|---|---|---|---|
| Rapor 14 (5x) | 752 | +%1.942 / +%875 | %71 / %54 | +%1.059 / +%454 | 105 USDT | +%353 |
| **+ Faz 8 (5x)** | **877** | **+%2.102 / +%1.152** | %66 / %59 | **+%1.358 / +%543** | **431 USDT** | +%307 |
| 4x | 752 | +%1.706 / +%600 | %57 / %45 | +%813 / +%346 | 427 USDT | +%257 |
| **4x + Faz 8** | **877** | **+%1.830 / +%758** | %53 / %51 | **+%1.032 / +%417** | **1.039 USDT** | +%231 |
| 3x | 752 | +%1.147 / +%371 | %44 / %36 | +%508 / +%239 | 790 USDT | +%173 |
| **3x + Faz 8** | **877** | **+%1.364 / +%462** | %42 / %40 | **+%642 / +%277** | **1.322 USDT** | +%160 |
| ⭐ Faz 6 seti (3x, kapı 8, 30 USDT, BNB yok) | 781 | +%1.001 / +%351 | %53 / %38 | +%385 / +%223 | 647 USDT | +%164 |
| **⭐ Faz 6 seti + Faz 8** | **915** | **+%1.098 / +%426** | %53 / %46 | **+%470 / +%262** | **757 USDT** | +%150 |

Rapor 14 ayarında tek hesap 9.435.019 → 11.183.255 USDT (6.014 işlem), en kötü gün (sabit boy) -%54 → -%37. Yıl yıl
(her yıl 33.3 USDT ile): 2020 +%7.881 → +%9.708, 2021 +%152.436 → +%258.238, 2022 +%205 → +%252, 2023 +%161 → +%131,
2024 +%1.786 → +%2.514, 2025 +%1.977 → +%3.708, 2026 +%244 → +%217.

**Zayıf yanları (dürüst tablo).** (1) Kazanç büyük dalga yıllarından geliyor; sakin yıllarda (2023, 2026; Faz 6 setinde
2022 de) %5-19 geride. Son 12 ayda bileşiksiz getiri aynı (+%188 / +%187, işlem 381 → 470) ama bileşik getiri +%353 →
+%307 ve en büyük düşüş %46 → %59: fark tek günden (5 Haziran 2026: defter daha sık boşaldığı için aynı düşen coine
bir kez daha büyük pozisyonla girilip zarar kesildi). (2) 5 kat kaymada doğrulama dönemi getirisi biraz geride (+%204 →
+%170), tek hesap yine önde. (3) Tetik ile stop arası dar (%0.2). Canlı bot stopu taşırken fiyat stopun gerisine
düşmüşse (Binance -2021) beklemeden piyasa emriyle çıkar; ek pozisyonların başabaş çıkışları ortalama %0.1 kötü dolsa
da kapalı hâlinden kârlı (+%523 / +%315'e karşı +%498 / +%306 bileşiksiz yıllık getiri), %0.2'de doğrulamada değil.

Telegram: 🧭 Giriş sinyali → 🌊 Dalga modu → 🔒 **ek başabaş: +%0.5** (ana ayar / 0.5 / 0.6 / 0.75; yalnızca dalga
modunda ve başabaş açıkken görünür). ⭐ Faz 5 / ⭐ Faz 6 setleri ve "dalga modunu kapat" Faz 8'i kapatır (setler
olduğu gibi kalır). Backtest raporunda "Ek pozisyonlarda başabaş +%0.5 (Faz 8)" satırı (açıksa kapalı hâli) çıkar.

Denenen ve elenenler: daha çok yuva (yukarıda); başabaşı her pozisyonda erkene almak (yılda ~1.000 işlem, seçim
döneminde çok iyi ama doğrulamada -%8, 3 kat kaymada -%39); kâra geçmiş pozisyonu 10-30 dk sonra kapatmak (+%1'i görmüş
pozisyonun 20. dakikadan sonra kalan beklentisi ~%0 ölçüldü ama tam simülasyonda doğrulama getirisi %9-37 düştü);
zarardaki pozisyonu erken kapatmak (zarardakinin kalan beklentisi 30. dakikada hâlâ +%0.2: kâr düştü); yuvalar doluyken
eski pozisyonu kapatıp yeni sinyale geçmek (işlem +%2-10, kâr aynı ya da düşük); dalga eşiği genişliği ≥10 (işlem +%6,
kâr aynı ama 2022 zayıf; Faz 8 ile birlikte 5 kat kaymada tek hesap yarıya iniyor); dalga eşikleri 1:4,4:7 /
1:4.5,4:7.5 (işlem +%6-10, doğrulamada iyi, seçimde kötü; 1:4,4:7 5x kötümser stopta eridi); 2 saat %8 penceresi (7
yılın 4'ünde geride); aynı coinde üst üste 2-3 zarardan sonra dalgada yeniden girişi kesmek (5 Haziran 2026'yı
düzeltiyor ama 2025'te kârı %20-30 düşürüyor: tek güne göre ayar; 1 zararda kesmek kârı yarıya indiriyor). ~150 ayar denendi; seçim yanlılığı olabilir, önce test modunda izleyin.

#### Saniyelik veriyle gerçekçilik düzeltmesi (Kasım 2026, rapor 15)
Soru yine "kârı azaltmadan daha çok işlem" idi (başlangıç: rapor 15, Faz 8 açık, 5x; 6.017 işlem, tek hesap 10.647.290
USDT, motorla birebir üretildi). Bu kez adaylar yalnız 1 dk mumlarla değil, Binance'in **saniyelik işlem verisiyle**
(aggTrades) de sınandı ve asıl bulgu backtestin kendisiyle ilgili çıktı.

**Ne yapıldı.** Örnek 920 coin-gün (2020-2026 her yıldan; 2.563 işlem) için işlem verisi indirildi ve canlı botun çıkış
mantığı birebir oynatıldı: 2 saniyede bir son fiyat yoklaması, başabaş tetiklenince stopun tabana taşınması (fiyat tabanı
geçmişse piyasa emriyle çıkış), borsada duran zarar kes, zaman stopu. Ayrıca 380 coin-günlük ikinci bir örnekte (1.043
işlem) aynı şey tick düzeyinde yapıldı.

**Bulgu 1: mum içi başabaş.** 1 dk mumun içindeki sıra bilinmez. Eski motor yükselen mumda "dip → tepe → kapanış"
varsayıyordu: başabaş o mumda tetiklenir ve kapanış tabanın üstündeyse işlem sürüyor sayılıyordu. Gerçekte fiyat tetiğe
değdikten sonra aynı dakikada çoğu zaman tabana geri dönüyor ve stop çalışıyor; tetik ile taban ne kadar yakınsa o kadar
sık. İşlem başına ortalama brüt hareket (%; aynı işlemler, aynı giriş):

| Başabaş (tetik → taban) | Eski motor | Canlı (saniyelik) | Düzeltilmiş motor |
|---|---|---|---|
| Ek pozisyonlar, +%1 → +%0.3 | +0.49 | +0.39 | +0.43 |
| Ek pozisyonlar, +%0.5 → +%0.3 (Faz 8) | +0.47 | +0.30 | +0.32 |
| Ek pozisyonlar, +%0.4 → +%0.3 | +0.46 | +0.25 | +0.23 |
| İlk pozisyonlar, +%1 → +%0.3 | +0.44 | +0.42 | +0.39 |
| İlk pozisyonlar, +%0.5 → +%0.3 | +0.46 | +0.33 | +0.28 |

Eski motorda işlem başı kazanç başabaş tetiğinden neredeyse bağımsız görünüyordu (+0.46 ile +0.49 arası); bu yüzden dar
tetik "bedava" daha çok işlem gibi çıkıyordu. Gerçekte tetik daraldıkça işlem başı kazanç düşüyor.

**Düzeltme.** `futures_backtest.be_retouch_prob`: başabaşın tetiklendiği mumda mumun dibi tabanın altında, kapanışı
üstündeyse fiyatın tetikten sonra tabana dönmüş olma olasılığı `1 / (1 + 45 · x)`, `x = (tetik − taban) · (kapanış −
taban) / mum_aralığı²`. Çekiliş işlem başına sabittir (coin + giriş zamanı), sonuçlar çalıştırmadan çalıştırmaya
değişmez. Katsayı örneğin yarısıyla ayarlandı, diğer yarısında ve tick düzeyindeki ikinci örnekte doğrulandı: 13 başabaş
ayarı × 2 zarar kes × ilk / ek pozisyonlarda fark çoğunda ±%0.04, en kötüsünde %0.06 (eski motorda +%0.22'ye kadar).

**Bulgu 2: giriş gecikmesi.** Backtest sinyal mumundan sonraki mumun açılışından girer; canlı bot mum kapandıktan ~5 sn
sonra emir verebilir. Çöküş mumunun kapanışından sonra fiyat ortalama 3 sn'de %0.04, 5 sn'de %0.05, 10 sn'de %0.08
yükseliyor (2.563 işlem, ± %0.01). Piyasa emriyle girişlere `ENTRY_LAG_PCT = 0.05` eklendi (limit girişte yok).

**Sonuç: rakamlar küçüldü.** Kullanıcının ayarı (5x, Faz 6 ekleri, 28.93 USDT, BNB ile komisyon), 2020-2026:

| | Eski motor (rapor 15) | Düzeltilmiş, Faz 8 açık | Düzeltilmiş, Faz 8 kapalı |
|---|---|---|---|
| İşlem / yıl | 877 | 888 | 753 |
| İşlem başı net | +%0.36 | +%0.17 | +%0.24 |
| Yıllık getiri (seçim / doğrulama) | +%2.124 / +%1.033 | +%463 / +%313 | +%599 / +%293 |
| En büyük düşüş | %66 / %59 | %87 / %74 | %84 / %63 |
| Tek hesap (2020 →) | 10.6 milyon | 1.23 milyon | 1.87 milyon |
| Kayma 3 kat | +%1.393 / +%483 | +%120 / +%68 | +%170 / +%134 |
| Kayma 5 kat: 28.93 USDT → | 310.032 | 11 (zarar) | 42 |
| Kötümser stop dolumu | 261 USDT | eridi (Mayıs 2021) | eridi (Mayıs 2021) |
| Mayıs 2021 haftası (17-25) | −%21 | −%77 | −%69 |

Her yıl yeniden başlansa (Faz 8 açık): +%332, +%6.406, +%86, +%46, +%525, +%963, +%62 (7 yılın 7'si kârlı); yıl içi en
büyük düşüşler %87, %86, %54, %49, %74, %52, %52. Kaldıraca göre (Faz 8 kapalı): 3x +%347 / +%174, düşüş %62 / %42; 2x
+%205 / +%108, düşüş %45 / %29. Hazır setler (30 USDT, TP limit): Faz 6 seti 3x +%270 / +%166, düşüş %66 / %45 (eski:
+%1.001 / +%353, %53 / %38); Faz 6 tek pozisyon 2x +%379 / +%159, %59 / %45; #2 tek pozisyon 2x +%193 / +%90, %72 / %60.

**Faz 8 için düzeltme.** Faz 8 (ek pozisyonlarda başabaş +%0.5) işlem sayısını %18 artırıyor ama kârı artırmıyor: sabit
boyda yıllık getiri aynı (+%332 / +%217 ve +%333 / +%212), bileşikte seçim döneminde düşük, doğrulamada biraz yüksek;
düşüş doğrulamada %63 → %74, maliyet stresinde belirgin kötü. Öneri: kapalı (`FUTURES_EXTRA_BE_TRIGGER_PCT=0`).

**"Daha çok işlem" adayları (hepsi elendi).** ~200 ayar denendi; eski motorla umut verenler de ayakta kalmadı:
- Ek pozisyonlarda zarar kes −%3 (eski motorda işlem +%5, kâr iki dönemde de yüksekti): düzeltilmiş motorda seçim
  döneminde düşük (+%424), düşüş %93. Eski motordaki kazancı da yuvalar çabuk boşalınca büyük ilk pozisyonun çöküş
  sürerken daha sık açılmasından geliyordu (orada bile Mayıs 2021 haftası −%21 yerine −%51).
- Büyük yuvanın yeniden dolması (ilk pozisyon kapanınca, ekler açıkken gelen sinyal yine büyük açılır) ve bununla 5-6
  yuva (işlem +%13-33): eski motorda bile kâr yalnız seçim döneminde yüksek, en kötü gün −%37'den −%55/−%60'a, düşüş
  %64-72'ye çıkıyor.
- Ek başabaş +%0.4, taban +%0.4, daha çok yuva (5-8), ek kapısı ≥8, dalga eşiği genişliği ≥10, 2 saat %8 penceresi, 4
  saat eşiği %8-9, 1 saat eşiği %5-5.5, zarar sonrası beklemeyi kısaltmak / kaldırmak, eklere kısa zaman stopu ya da
  düşük kâr al, eklere izleyen stop, son 15-120 dakikada zarar kes olduysa ilk pozisyonu küçültmek: ya bir dönemde kârı
  düşürüyor ya da maliyet stresine dayanmıyor.
- Genel desen: bu stratejide işlem sayısı dalgadaki yuva sayısıyla sınırlı; eklenen her işlem ortalamanın altında
  kazandırıyor ve en kötü günleri büyütüyor.

**Raporda.** Başlıkta "Gerçekçilik payları" satırı; 🧪 "Tek kural değişince" tablosunun sonunda "Eski (iyimser) hesap"
satırı (payları kapatır; Kasım 2026 öncesi raporlarla karşılaştırmak için). Ayar notları ve Telegram açıklamaları
düzeltilmiş rakamlarla güncellendi; README'nin Faz 3-8 bölümlerindeki tablolar eski motorla üretilmiştir ve iyimserdir
(sıralamalar çoğunlukla aynı, düzeyler 2-4 kat yüksek). Ayrıca düzeltildi: Faz 8 açıkken "Başabaş +%5 → +%2" satırı ek
tetiği (+%0.5) tabanın (+%2) altında bıraktığı için hayali kâr gösteriyordu; ek tetik tabandan büyük değilse artık ana
tetik kullanılır.

**Sınırlar.** Düzeltme ortalamaları tutturur, tek tek işlemleri değil; örnekte ek pozisyonlarda ~%0.02-0.04 iyimser,
ilk pozisyonlarda ~%0.03-0.06 kötümser kaldı. Giriş gecikmesi 5 sn varsayar; sunucu yavaşsa pay daha büyüktür. Emir
defteri derinliği (büyük bakiyede kayma) hâlâ modellenmiyor. Geçmiş sonuç gelecek garantisi değildir.

#### Canlı giriş gecikmesi: ölçüm ve hızlı giriş (Kasım 2026)
Backtest girişi mum kapanışından sayar; canlı bot mumu kapandıktan sonra tarar ve emri birkaç saniye sonra verir. Çöküş
mumunun kapanışından sonra fiyat ortalama şu kadar yükseliyor (rapor 15'in saniyelik verisi, 2.563 işlem, ± %0.01):

| Mum kapanışından sonra | 1 sn | 2 sn | 3 sn | 5 sn | 8 sn | 10 sn | 15 sn |
|---|---|---|---|---|---|---|---|
| Fiyat (ortalama) | +%0.015 | +%0.023 | +%0.039 | +%0.050 | +%0.074 | +%0.081 | +%0.101 |

Backtest 5 sn (`ENTRY_LAG_PCT = 0.05`) varsayar. İşlem başı net kazanç +%0.17-0.24 olduğundan her saniye önemlidir.

**Gecikme nereden geliyor (eski yol).** Koddan ve CCXT'nin ağ olmadan ölçülen beklemelerinden; ağın payı sunucunun
Binance'e uzaklığına bağlıdır (her istek bir gidiş-dönüş) ve yalnızca canlıda ölçülür:

| Adım | İstek | Not |
|---|---|---|
| Döngünün uyanması | - | Tarama anı uykunun ortasına denk gelirse 1 sn'ye, açık pozisyon varken 2 sn'ye kadar geç |
| Bekleme (`SCAN_DELAY_SEC`) | - | 3 sn |
| Açık pozisyonların kontrolü | pozisyon başına 2 | Yalnızca pozisyon açıkken (ek pozisyonlar), taramadan önce |
| 24 saatlik ön eleme | 1 | CCXT bu ağır istekten önce, son 2 sn'de başka istek atıldıysa 2 sn'ye kadar bekler (ölçüldü: 2.0 sn) |
| Mumlar (24 coin) | 24 | 6 işçi = 4 dalga; CCXT dalga başına 100 ms bekletir (ölçüldü: 0.4 sn) |
| Teminat modu + kaldıraç | 2 | Her girişte, sıralı |
| Bakiye, fiyat, emir | 3 | CCXT fiyat isteğinden önce 100, emirden önce 200 ms'ye kadar bekletir |

Yani ilk pozisyonda 3 sn + yaklaşık 10 sıralı gidiş-dönüş; pozisyon açıkken (dalgadaki ek pozisyonlar) üstüne 2 sn'ye
varan uyku, pozisyon kontrolü ve 2 sn'lik CCXT beklemesi biner.

**Ölçüm (her zaman açık, davranışı değiştirmez).** Her taramada aşamaların mum kapanışından kaç ms sonra bittiği ve
açılan her pozisyonda emrin gönderildiği an, yanıtın geldiği an, Binance'in emri işlediği an (yanıttaki `updateTime`:
borsa saati, sunucunun saatinden bağımsız) ve dolum fiyatının sinyal mumunun kapanışına göre farkı kaydedilir:
- `data/futures_scans_<mod>.jsonl`: `"ms": [tarama başladı, mumlar alındı, sinyaller hazır]`, `"f": {"SOL": {"o": emir
  gönderildi, "r": yanıt geldi, "x": Binance'in işlem zamanı, "p": kapanışa göre dolum farkı %}}`, `"kt"` (mumlar kaç
  denemede alındı), `"co"` (Binance saati − sunucu saati, ms), `"fast": 1` (hızlı giriş açıktı).
- Telegram: pozisyon açılış mesajında "⚡ Giriş gecikmesi: mum kapanışından 2.1 sn sonra doldu; kapanış fiyatından
  %0.031 pahalıya alındı"; `/tarama` ve 🎯 Çıkışlar ve Emirler sayfasında son taramanın zamanlaması.
- Backtest raporu, 🔍 CANLI BOT KARŞILAŞTIRMASI: "Tarama zamanlaması (… ortanca): başlangıç → mumlar alındı → sinyaller
  hazır" ve "Giriş gecikmesi (mum kapanışı → dolum): ortalama / ortanca / en uzun | dolum, kapanış fiyatına göre ortalama
  +%… (backtest varsayımı +%0.07: gecikme %0.05 + kayma)". Hızlı giriş açık ve kapalı dönemler ayrı satırlarda.

**Hızlı giriş (`FUTURES_FAST_ENTRY=true`; varsayılan kapalı; Telegram → 🎯 Çıkışlar ve Emirler → ⚡ Hızlı giriş).**
Sinyal kuralları, pozisyon boyları ve çıkışlar aynıdır; yalnızca emir daha erken gider:
- **Tarama mum kapanışından 1 sn sonra başlar** (3 yerine) ve döngü tam o anda uyanır. Güvence: yanıtta az önce kapanan
  mumun ardından **yeni (süren) mum da görünmelidir**; bu, Binance'in o mumu kapattığını gösterir. Yeni mumu görünmeyen
  **her** coin 0.25 sn arayla yeniden istenir (yalnızca o coinler); en geç eski tarama anında (kapanış + 3 sn) eski
  davranışa dönülür: az önce kapanan mum yanıttaysa yeterlidir. En kötü durum eski zamanlamadır.
- **Mumlar tek dalgada**: 24 işçi, CCXT beklemesi olmadan (bağlantı havuzu 32'ye büyütüldü). İstek ağırlığı tarama başına
  ~24 coin × 2 = 48; Binance'in sınırı dakikada 2.400. Küçük evrende (≤ 40 coin) 24 saatlik ön eleme yapılmaz: birkaç mum
  isteği kazandırırken taramanın başına 2 sn'ye varan bekleme ekliyordu; yalnızca sinyal veremeyecek coinleri atladığı
  için sinyaller ve genişlik değişmez.
- **Ön hazırlık (taramadan 2.5 sn önce, mum kapanmadan)**: paralel hafif isteklerle bağlantılar açılır (mum istekleri TLS
  el sıkışması beklemez; aynı yanıtlardan Binance ile saat farkı ölçülür, 750 ms'yi aşarsa günlüğe uyarı yazılır) ve
  Binance'ten **parite ayarları okunur** (tek istek): teminat modu ISOLATED ve kaldıracı ayardakiyle aynı olan coinler
  "hazır" sayılır.
- **Teminat modu + kaldıraç önceden**: taramalar arasında, hazır olmayan coinler azar azar ayarlanır (adım başına 2
  coin, taramaya 20 sn kala durur, açık pozisyonlu coine dokunulmaz). Sinyal anında coin az önce doğrulanmışsa bu iki
  istek atlanır; doğrulanmamışsa (elle değiştirilmiş, okunamamış, doğrulama 30 sn'den eski, kaldıraç ayarı değişmiş)
  eski yol çalışır: girişten hemen önce ayarlanır. Bot yalnızca Binance'ten okuduğuna güvenir, kendi ayarladığını da
  oradan teyit eder.
- **Girişte CCXT beklemesi yok**: bakiye → fiyat → emir (3 istek) arka arkaya gider.

Kalan yol: mumların kesinleşmesi (aşağıdaki ölçüme göre kapanıştan ~1-2.5 sn sonra) + bakiye, fiyat, emir (3
gidiş-dönüş). Açık pozisyon varken pozisyon kontrolü yine taramadan önce yapılır (sıra değişmedi: kill-switch ve güncel
pozisyon durumu önce gelir); ne kadar sürdüğü kayıttaki `"ms"` alanının ilk değerinden görülür. Bu kalan yolun
üç parçasını da (mumların kesinleşmesi, bakiye + emir defteri istekleri, pozisyon kontrolünün taramadan önce gelmesi)
kaldıran ayar: **anlık tarama** (`FUTURES_SNAPSHOT_SCAN`, varsayılan kapalı; aşağıda "Rapor 20 araştırması, ikinci tur").

**Mum sınırı ölçümü (11 Kasım 2026).** Binance'in spot herkese açık veri ucunda (`data-api.binance.vision`; vadeli API
geliştirme ortamından erişilemiyor) 22 coin, 3 mum sınırı, 632 yanıt:

| | Ortanca | En geç (3 sınır) | Kapanıştan 1 sn sonra |
|---|---|---|---|
| Kapanan mum son hâlini aldı | +0.3 sn | +1.9 / +2.5 / +2.3 sn | 22 coinin 18-20'sinde |
| Yanıtta yeni mum göründü | +1.0 - +1.5 sn | +2.0 / +2.5 / +2.4 sn | 22 coinin 5-12'sinde |

Yeni mumun göründüğü hiçbir yanıtta kapanan mum eksik değildi (0 / 632): kural tutuyor. Ama kapanan mum ETH, SOL, BNB
gibi likit coinlerde bile 2-2.5 sn'ye kadar değişebiliyor; bu yüzden "coinlerin bir kısmında yeni mum göründüyse
gecikenleri kabul et" kısayolu (ilk sürümde vardı) kesinleşmemiş mumu taramaya sokabiliyordu ve kaldırıldı. Sonuç: hızlı
girişte tarama 1 sn'de başlar ama mumlar pratikte ~2-2.5 sn'de tamamlanır (eski yol: 3 sn + ön eleme + 4 dalga). Vadeli
uç farklı davranabilir; sunucudaki kayıtta `"ms"` (mumlar ne zaman alındı) ve `"kt"` (kaç deneme) bunu gösterir.

**Kullanım.** Önce kapalıyken birkaç gün çalıştırıp raporda / Telegram'da gecikmeyi görün, sonra açıp aynı satırlarla
karşılaştırın. Açıkken dikkat: taranan coinlerin **hepsinde** teminat modu ISOLATED ve kaldıraç `FUTURES_LEVERAGE` olarak
önceden ayarlanır (kapalıyken yalnızca girilen coinde ayarlanırdı); aynı hesapta bu coinlerde elle farklı kaldıraçla işlem
yapıyorsanız ayarınız değişir. Test modunda hesap ayarı yoktur; tarama zamanlaması ve mumlar aynı şekilde hızlanır.

**Sınırlar.** Hızlı yol sahte borsa ve sahte saatle test edildi (istek sırası, yeni mum kontrolü, doğrulama, geri dönüş
yolları; `tests/test_futures_fast_entry.py`); gerçek Binance'te yalnızca spot veri ucunun mum davranışı ölçüldü
(yukarıda). Vadeli API'ye karşı (parite ayarları ucu, emir yanıtındaki işlem zamanı, kazanılan süre) ölçüm sunucunuzda
yapılır. Backtestteki
`ENTRY_LAG_PCT` (5 sn = %0.05) değiştirilmedi: canlı ölçümler birikince yeniden ayarlanabilir; o zamana kadar backtest
hızlı girişe göre biraz kötümser kalır. Emir defteri derinliği (büyük bakiyede kayma) modellenmiyor.

**İlk canlı ölçüm (rapor 18, 9-12 Kasım 2026, gerçek vadeli hesap).** Hızlı giriş kapalıyken sinyaller mum kapanışından
ortanca 6.1 sn sonra hazırdı (backtestin varsaydığı 5 sn'den de geç); açıkken 103 taramada ortanca 3.8 sn (tarama 1.0
sn'de başladı, mumlar 3.7 sn'de alındı; sunucu saati ile Binance arası fark ortanca 185 ms). 103 taramanın 61'inde en az
bir coinin yeni mumu ilk yanıtta görünmediği için mumlar yeniden istendi ve tarama eski tarama anına (3 sn) kadar bekledi.
Bu taramaların neredeyse tamamı sakin piyasadaydı (aralıkta yalnızca 3 sinyal var): sakin piyasada az işlem gören coinde
yeni mumun ilk işlemi saniyeler sonra gelir; dalgada her coin saniyede birçok kez işlem gördüğü için bekleme kısalır.
Asıl ölçü pozisyon açıldığında yazılan "Giriş gecikmesi" satırıdır; bu aralıkta canlı bot pozisyon açmadığı için henüz
yok. (Aralıktaki sinyallerin ikisi 10 Kasım 15:40-15:45 UTC'de, hesap o an Çoklu Varlık modunda olduğu için `-4168` ile
reddedildi; bot aynı gün 16:02 UTC'deki güncellemeyle bu modu kendisi Tek Varlık'a alır oldu ve hesap o zamandan beri Tek
Varlık modunda. Sonrasında yeni sinyal gelmedi.)

**Sakin coin kuralı (12 Kasım 2026; bu ölçümün sonucu).** Yukarıdaki beklemeyi kaldırır. Yeni mumu henüz görünmeyen bir
coinin az önce kapanan mumu kesinleşmemiş olabilir; ama o coinin düşüşü hiçbir çöküş / dalga eşiğine 1 puandan, 1
saatlik düşüşü de genişlik eşiğine (%3) 0.5 puandan yakın değilse kapanışı biraz oynasa bile taramanın sonucu (sinyaller
ve genişlik) değişemez. Böyle coinler artık beklenmez; eşiğe yakın ya da eşiğin üstündeki coinler (sinyal adayları dahil)
eskisi gibi kendi yeni mumunu bekler. Tarama kaydına beklenmeyen coin sayısı yazılır (`kq`), rapordaki zamanlama satırı
"N taramada sakin coinlerin yeni mumu beklenmedi" der. Sinyal yalnızca kapanışlara bağlı değilse (ek modül, likidasyon
şartı, oynaklık eşiği, onay modu) kural uygulanmaz. Beklenen etki: sinyalli taramalarda mumların alınması 3.7 sn yerine
aday coinin yeni mumunun göründüğü ana (spot ölçümünde ortanca 1-1.5 sn) iner; kazanç canlıda "Giriş gecikmesi"
satırından ölçülecek. Tek sınırı: sınırın son bir saniyesinde eşiğe 1 puandan uzak bir coin o bir saniyede eşiği aşarsa
canlı bot o (en zayıf, eşiği kıl payı geçen) sinyali kaçırabilir; tersine yanlış sinyal üretemez.

#### Rapor 17 araştırması: kârı ve işlem sayısını birlikte artıran ayar var mı? (Kasım 2026)
Baz: rapor 17'nin ayarı (5x, 4 pozisyon, Faz 6 ekleri, ek kapısı ≥10, Faz 8 açık, 28.93 USDT), düzeltilmiş motor,
2020-01 → 2026-11, 1 dk çıkışlar; motorla birebir üretildi (1.234.021,97 USDT, 6.071 işlem). ~330 ayar denendi.

**Önce bir uyarı: tek raporun son bakiyesi şansa çok bağlı.** Düzeltilmiş motor, başabaşın tetiklendiği dakikada fiyatın
tabana dönüp dönmediğini bir olasılıkla çeker. 5x ve bileşik hesapta birkaç işlemin çekilişi sonucu katlarca oynatıyor:
aynı ayar 10 farklı çekilişle 275.539 ile 2.309.818 USDT arasında bitti (ortanca 1.352.814; rapordaki 1.234.022 bunlardan
biri). Bu yüzden adaylar tek raporla değil **10-12 çekilişin ortancasıyla** ve "kaç çekilişte bazdan iyi" sayısıyla
karşılaştırıldı. Rapora da eklendi: 💰 A) bölümündeki **"Çekiliş duyarlılığı"** satırı aynı ayarın 10 çekilişteki en
düşük / ortanca / en yüksek son bakiyesini yazar; iki rapor arasındaki fark bu aralığın içindeyse şans olabilir.

**Komşu değerlerde aynı yönü veren dört etki** (hepsi mevcut ayarlar):
- **İlk pozisyonun başabaş tetiği** (`BREAKEVEN_TRIGGER_PCT`; ekler `FUTURES_EXTRA_BE_TRIGGER_PCT` ile ayrı): yükseldikçe
  kâr artar, işlem azalır. 1.1-1.5 arasında sabit boy getiri seçim döneminde +%5-21, doğrulamada 0 ile +%5; işlem −%1-6.
  0.8'in altı doğrulamada çöker (0.75: −%17). Zayıf yanı: sakin yıllarda (2023, 2026) geride kalır.
- **Ek pozisyon tetiği 0.5 → 0.4**: işlem +%5, kâr aynı. 0.35 çöker (−%12).
- **Yalnız çöküş büyüklüğü 50 → 25** (`FUTURES_ISOLATED_SIZE_PCT`): işlem aynı; bu işlemlerin kazancı sıfıra yakın olduğu için
  küçülmeleri oynaklığı azaltır. Seçim döneminde bileşik getiri +%19, doğrulamada aynı, son 24 ayda biraz geride.
- **Dalga eşiklerinin genişliği 12 → 10** (`FUTURES_WAVE_BREADTH`): işlem +%7, tek başına kârı değiştirmez; ≥9 ve altı
  doğrulamada zayıflar.

**Adaylar** (çekilişlerin ortancası; seçim / doğrulama dönemi; "iyi" = bazdan iyi çıkan çekiliş sayısı):

| | Baz (rapor 17) | Faz 8 kapalı | A: 1.1 / 0.4 / %25 | B: 1.25 / 0.4 / %25 | C: B + dalga ≥10 |
|---|---|---|---|---|---|
| İşlem / yıl | 888 | 753 | 924 | 906 | 976 |
| Sabit boy yıllık getiri | +%332 / +%212 | +%346 / +%205 | +%352 / +%215 | +%382 / +%224 | +%375 / +%230 |
| ...bazdan iyi (10 çekilişte) | - | 8 / 3 | 10 / 9 | 10 / 10 | 10 / 10 |
| Bileşik yıllık getiri | +%493 / +%301 | +%691 / +%273 | +%655 / +%334 | +%853 / +%358 | +%819 / +%392 |
| ...bazdan iyi (10 çekilişte) | - | 10 / 3 | 10 / 10 | 10 / 10 | 10 / 10 |
| En büyük düşüş | %85 / %67 | %85 / %58 | %87 / %63 | %88 / %65 | %87 / %62 |
| Kayma 3 kat (bileşik) | +%123 / +%75 | +%175 / +%129 | +%132 / +%106 | +%224 / +%129 | +%176 / +%140 |
| Kayma 5 kat (bileşik) | −%0 / −%28 | +%33 / +%10 | +%6 / −%10 | +%28 / −%7 | −%9 / −%3 |
| Kötümser stop (5x) | eridi | eridi | eridi | eridi | eridi |
| Son 12 ay | +%81 | +%95 | +%85 | +%36 | +%35 |
| Son 24 ay | +%4.110 | +%2.590 | +%4.406 | +%5.526 | +%9.143 |
| Geride kaldığı yıllar | - | 2021, 2025 | 2022, 2025 | 2023, 2026 | 2022, 2023, 2026 |
| Tek rapor (kendi çekilişi) | 1.234.022 | 1.871.004 | 2.955.907 | 3.438.960 | 3.367.292 |
| ...10 çekilişte | 0.28-2.31 M | 0.55-2.86 M | 1.30-2.76 M | 2.43-3.70 M | 1.88-3.55 M |

Sütun başlıkları: ilk pozisyonun başabaş tetiği / ek pozisyon tetiği / yalnız çöküş büyüklüğü. Ayar satırları:
- A: `BREAKEVEN_TRIGGER_PCT=1.1`, `FUTURES_EXTRA_BE_TRIGGER_PCT=0.4`, `FUTURES_ISOLATED_SIZE_PCT=25`
- B: aynısı, `BREAKEVEN_TRIGGER_PCT=1.25`
- C: B + `FUTURES_WAVE_BREADTH=10`

**Yorum.** Üç aday da bazdan hem daha çok işlem yapıyor hem de iki dönemde, çekilişlerin neredeyse hepsinde daha çok
kazanıyor; 3 kat kaymada da önde. Ama kazanç küçük ve kesin değil: haftalık bloklarla önyüklemede (bootstrap) farkın
%5-95 aralığı sıfırı içeriyor (B için seçim −14..+111, doğrulama −18..+63 puan / yıl), **hiçbiri her yıl bazdan iyi
değil** ve B ile C son 12 ayda tüm çekilişlerde geride (+%35 / +%81). Yani "her testi geçen" bir ayar yine yok; A küçük ama
son dönemde de geride kalmayan adım, C uzun dönemde en çok işlem ve kârı veren ama sakin piyasada geride kalan seçenek.
Faz 8'i kapatmak (önceki öneri) seçim döneminde ve maliyet stresinde iyi, doğrulamada çekilişlerin çoğunda bazın gerisinde
ve işlem sayısını %15 düşürüyor. Düşüş ve en kötü gün hiçbir adayda azalmıyor: 5x'te kötümser stop dolumu hepsini
eritiyor; B 3x'te erimiyor (bileşik +%455 / +%198, düşüş %69 / %42). **İkinci tur (aşağıda, Faz 9) bu adayların yerini
aldı:** A'nın üstüne iki yeni kural ekleyen set hepsinden iyi çıktı.

**Denenip elenenler** (baza göre işlem / sabit boy getiri, seçim / doğrulama):
- Daha çok yuva (5, 6, 8; eklerin toplamı sabit): işlem +%16 / +%29 / +%53, getiri −%14 ile −%31. Dalgada sonradan gelen
  sinyaller belirgin kötü.
- Ek kapısı ≥8: işlem +%6 / +%1, getiri −%9 / 0. Zaman stopu 30 dk: +%4 / +%5, getiri +%2 / −%30. Eklere 15-20 dk zaman
  stopu: +%6-12, getiri −%1 ile −%17.
- Zarar kes 6-7 (Kâr Al 8-12 ile): seçimde +%12-21, doğrulamada −%17-25. Eklerde zarar kes 3: düşüş %93.
- Başabaş tabanı 0.4: getiri −%2 / −%21. Dalgada yeniden giriş ≥1-2: işlem +%1-8 ama doğrulamada bileşik getiri +%313 →
  +%274-281. Zarar beklemesi 60-120 dk: işlem +%2-6, doğrulama getirisi −%9-12. Her işlemden sonra bekleme: çöküyor.
- Düşük genişlikte hiç girmemek: işlem −%3-16, doğrulama getirisi −%13-22 (küçültmek yetiyor, atlamak zararlı).
- Ana eşik %9: işlem +%5, getiri −%6-12; %11 ve 1 sa %6.5-7: ikisi de düşüyor. 1 sa %5.5: işlem +%7 / +%4, getiri +%5 /
  −%3 (B ile birlikte en kötü gün −%80). 8 sa %13: doğrulamada −%21-24.
- B üstüne daha düşük dalga eşikleri (1:4.5,4:7.5): işlem +%10, getiri aynı ama 2023, 2025 ve 2026'da geride; dalga ≥10
  ile birlikte bileşik getiri +%598 / +%241'e düşüyor.
- Güçlü dalgada pozisyonu büyütmek: getiri +%14-18 ama düşüş %74 → %78-79 (örtülü kaldıraç).

**Hızlı giriş burada da en büyük kaldıraç.** Aynı bazda giriş gecikmesi payı %0.05 (5 sn) yerine %0.039 (3 sn) olursa
sabit boy getiri +%6 / +%9, %0.023 (2 sn) olursa +%12 / +%16 artıyor, işlem sayısı değişmiyor. Bu, canlıda ölçülen
gecikme düşerse geçerlidir (bkz. "Canlı giriş gecikmesi").

**Sınırlar.** Seçim yanlılığı: ~330 denemenin en iyileri raporlandı; adaylar tek tek gerekçesi olan etkilerin birleşimi
olsa da gerçek kazanç buradakinden küçük olabilir. Ek tetiği 0.4 ile taban 0.3 arası %0.1'dir: stop konana kadar fiyat
geri dönerse bot piyasa emriyle çıkar; motor bu ayarda saniyelik veriye göre hafif kötümser kalibre edildi (+%0.23 /
+%0.25) ama canlıda dolum daha kötü olabilir. Geçmiş sonuç gelecek garantisi değildir.

#### Faz 9: pozisyona göre zaman stopu (Kasım 2026, rapor 17 araştırmasının ikinci turu)
İkinci turda ~225 ayar daha denendi (toplam ~550), bu kez baştan 6-10 çekilişle ve son 12 ay ayrıca izlenerek. Mevcut
ayarlarla yeni bir kazanç çıkmadı; komşu değerlerde tutarlı çıkan iki **yeni kural** eklendi (ikisi de varsayılan kapalı;
Telegram → 🧭 Giriş sinyali → 🌊 Dalga modu):

- **Dalgada açılan ilk pozisyon daha uzun tutulur** (`FUTURES_WAVE_HOLD_MINUTES=60`, `FUTURES_WAVE_HOLD_BREADTH=8`):
  girişte son 1 saatte en az 8 coin %3+ düşüyorsa ilk (büyük) pozisyonun zaman stopu 45 yerine 60 dk. Piyasa geneli
  dalgada toparlanma daha uzun sürüyor; yalnız çöküşte uzun tutmak ise zarar ettiriyor (genişlik şartı bu yüzden).
- **Ek pozisyonlar daha erken kapatılır** (`FUTURES_EXTRA_HOLD_MINUTES=35`): dalgada ek yuvalar hep dolu; ek pozisyon 45
  yerine 35 dk'da kapanınca yuvası yeni sinyale geçer.

10 çekilişin ortancası (seçim / doğrulama dönemi; "iyi" = bazdan iyi çıkan çekiliş sayısı):

| | Baz (rapor 17) | Yalnız dalga kuralı | F: A + iki kural |
|---|---|---|---|
| İşlem / yıl | 888 | 883 | 929 |
| Sabit boy yıllık getiri | +%332 / +%212 | +%341 / +%222 | +%379 / +%236 |
| ...bazdan iyi (10 çekilişte) | - | 10 / 10 | 10 / 10 |
| Bileşik yıllık getiri | +%493 / +%301 | +%580 / +%339 | +%875 / +%412 |
| ...bazdan iyi (10 çekilişte) | - | 10 / 10 | 10 / 10 |
| En büyük düşüş | %85 / %67 | %85 / %68 | %87 / %68 |
| Kayma 3 kat (bileşik) | +%123 / +%75 | +%141 / +%88 | +%224 / +%147 |
| Kayma 5 kat (bileşik) | −%0 / −%28 | +%2 / −%21 | +%42 / −%9 |
| Kötümser stop (5x) | eridi | eridi | eridi |
| Son 12 ay | +%81 | +%120 | +%152 |
| Son 24 ay | +%4.110 | +%5.708 | +%6.252 |
| Geride kaldığı yıllar | - | yok (2023 eşit) | 2025 (+%582 / +%975) |
| Önyükleme: fark > 0 olasılığı (seçim / doğrulama / tümü) | - | 0.85 / 0.82 / 0.92 | 0.95 / 0.85 / 0.98 |
| Tek rapor (kendi çekilişi) | 1.234.022 | 1.820.651 | 3.871.663 |
| ...10 çekilişte | 0.28-2.31 M | 1.06-2.80 M | 2.32-3.89 M |

Ayar satırları (rapor 17 ayarının üstüne):
- Yalnız dalga kuralı: `FUTURES_WAVE_HOLD_MINUTES=60`
- F: `FUTURES_WAVE_HOLD_MINUTES=60`, `FUTURES_EXTRA_HOLD_MINUTES=35`, `BREAKEVEN_TRIGGER_PCT=1.1`,
  `FUTURES_EXTRA_BE_TRIGGER_PCT=0.4`, `FUTURES_ISOLATED_SIZE_PCT=25`

**Yorum.** Yalnız dalga kuralı işlem sayısını değiştirmeden kârı artırıyor ve bu araştırmada hiçbir yılda geride kalmayan
tek değişiklik. F hem işlemi (+%5) hem kârı artırıyor: iki dönemde de 10 çekilişin 10'unda bazdan iyi, 3 ve 5 kat kaymada
da önde, son 12 ve 24 ayda da; farkın tüm dönemde sıfırdan büyük olma olasılığı %98. Zayıf yanı 2025 (tüm çekilişlerde
geride) ve düşüşün azalmaması. Aynı set 4x'te bazın 5x'inden geri kalmıyor (bileşik +%676 / +%315; seçimde 10, doğrulamada
6 çekilişte bazın 5x'inden iyi), düşüş %79 / %58, ama kötümser stop 10 çekilişin 8'inde yine eritiyor. 3x'te bileşik
+%457 / +%217, düşüş %67 / %47 ve kötümser stopta erimiyor (bazın 3x'i: +%314 / +%176).

**Komşu değerler** (6 çekiliş). Dalga kuralı (baz üstünde): 60 dk iki dönemde de tüm çekilişlerde iyi; 65-70 dk
doğrulamada iyi, seçimde eşit ya da biraz geride; 50-55 dk doğrulamada geride; 75-120 dk seçimde geride. Genişlik eşiği
5-12 aynı sonucu veriyor, ≥3 doğrulamada kötü; genişlik şartı olmadan (her ilk pozisyon 60 dk) daha kötü. Ek zaman stopu
(A üstünde): 27-35 dk tüm çekilişlerde iyi, 25 dk kötü, 38-42 dk etkisiz. Baz üstünde tek başına etkisi küçük (son 12
ayda geride); ek pozisyon başabaşı 0.4 ile birlikte işe yarıyor.

**İkinci turda elenenler.** Limit (maker) giriş (işlem −%40, doğrulamada getiri düşük), zarar serisi molası (işlem
−%7-28, getiri iki dönemde de düşük), izleyen stop (seçimde iyi, doğrulamada kötü), tüm pozisyonlarda zaman stopu 30-90 dk,
zarar kes 4-6, dalgada yeniden giriş ≥1-2, ek kapısı ≥8 (seçimde kötü), 5 yuva, yalnız çöküş eşiği 3-4, genişliğe göre
başabaş tetiği (son 12 ayda kötü) ya da Kâr Al (etkisiz). Başabaş tabanı: 0.25 biraz iyi görünüyor ama komşuları tutarsız
(0.2 seçimde iyi, doğrulamada kararsız; 0.35-0.4 kötü) ve son 12 ayda geride; alınmadı. Nötr kalanlar: ek kapısı ≥9
(seçimde işlem +%3, kâr aynı), Kâr Al'ı limit emirle almak (çok küçük artı). Ek pozisyon boyunu küçültmek (%16.7 → %10)
sabit boy getiriyi artırıyor ama işlem sayısını değiştirmiyor ve düşüşü büyütüyor (para ilk pozisyona yığılıyor): bu bir
risk ayarı, iyileştirme değil.

Coin evreni de değişmemeli (6 çekiliş, doğrulama dönemi sabit boy getiri; baz +%217): en hacimli 15 +%88, 25 +%146,
30 +%107, 2 yıllık yaş sınırı +%155, 90 gün ortalama +%165. 25-30 coin doğrulamada işlem sayısını %19-38 artırıyor ama
getiriyi üçte bir ile yarı arasında düşürüyor. Listesiz en hacimli 20 doğrulamada eşit (+%213) ama seçimde çok kötü
(+%332 → +%224, işlem −%22).

**Canlıda.** Süre pozisyon açılırken belirlenir ve pozisyona yazılır; açılış mesajında "Zaman stopu: 60 dk (Faz 9; ana
ayar 45 dk)" görünür, açık pozisyon ayar sonradan değişse de kendi süresiyle kapanır. Dalga kuralı tek pozisyon modunda da
çalışır (genişlik ölçümünü açar). Backtest raporunda başlıkta "Faz 9: …", 🧪 tabloda açıkken "Faz 9 kapalı", kapalıyken
iki deneme satırı yer alır. Canlı bot ve backtest aynı kuralı kullanır (`config.futures_hold_minutes`).

**Sınırlar.** Seçim yanlılığı: ~550 denemenin en iyileri. Süreler 5 dk'lık tarama adımına duyarlı (ek pozisyonda 25 dk
kötü, 27-35 dk iyi): bu kadar keskin bir geçişin bir kısmı geçmişe özgü olabilir. Düşüş azalmıyor; 5x'te kötümser stop
dolumu her ayarı eritiyor. Geçmiş sonuç gelecek garantisi değildir.

#### Rapor 18 araştırması: üçüncü tur (Kasım 2026) — F setini geçen kural çıkmadı
Rapor 18 (F seti uygulanmış) üstünde ~110 kural / ayar daha denendi (toplam ~660). Bu turda ayar değerleri değil **yeni
kural aileleri** sınandı. Hiçbiri kabul ölçütünü (seçim ve doğrulama döneminde ayrı ayrı iyi ya da eşit, kayma stresinde
kötüleşmeme) geçemedi; **yeni ayar eklenmedi, öneri F setidir.** Rakamlar sabit boy yıllık getiri, seçim / doğrulama;
F: +%379 / +%236, yılda 929 işlem (6 çekiliş; 30-45 dk'lık dalga eşiği satırı 10 çekiliş).

| Fikir | Sonuç | Neden elendi |
|---|---|---|
| **Ana yuva yeniden dolsun**: büyük pozisyon kapanınca (ekler açıkken) sıradaki sinyal yine büyük boyla açılsın | +%412 / +%212; son 12 ay +%152 → +%33; düşüş %69 → %78 | Seçimde iyi, doğrulamada 6 çekilişin 6'sında kötü. Dalganın ilk sinyali özel; sonradan gelenler büyük boyu taşımıyor |
| **Daha çok yuva** (5 / 6 / 8; ek toplamı sabit) | İşlem +%16 / +%30 / +%54; getiri +%323 / +%196, +%307 / +%187, +%304 / +%191 | İşlem artıyor, kâr düşüyor (yeniden dolan ana yuvayla birlikte de: +%400 / +%206) |
| **Taze dip**: büyük pozisyon yalnızca sinyal mumu son 4 saatin dibini gördüyse | Tek tek sinyallerde çok güçlü (taze: işlem başı +%0.38 / +%0.29, 7 yılın 7'sinde artı; dip 3+ mum önceyse −%0.08 / +%0.18) ama yuva simülasyonunda bayatı atlamak +%293 / +%158, küçültmek +%250-322 / +%136-195 | Şimdiki kuralın seçtiği ilk pozisyonlar (dalgada işlem başı +%0.35-0.6) taze / bayat ayrımından daha iyi bir seçim yapıyor |
| **Büyük pozisyona eleme**: dalga eşiği sinyali, düşük puan, BTC son 5 dk'da yükseliyor, yeşil mum ilk pozisyon olamasın | +%316-369 / +%114-204 | Hepsi iki dönemde de kötü |
| **Eş zamanlı sinyallerin sırası**: düşüş yüzdesi, taze dip önce, satış hacmi, 1 sa / 4 sa kuralı önce | +%245-402 / +%135-231 | Hiçbiri iki dönemde birden iyi değil (taze dip önce: seçimde +%402, doğrulamada +%224). Ters sıra +%92 / +%96: şimdiki sıra (eşiğini en çok aşan önce) çok önemli, değiştirilmemeli |
| **15 / 30 dk'lık çöküş kuralı** (ana kural olarak: 15 dk %3-5, 30 dk %4-5.5) | İşlem +%3 ile +%34; getiri +%279-391 / +%172-213 | Doğrulamada hepsi kötü |
| **30-45 dk'lık dalga eşiği** (yalnızca ≥12 coin düşerken; en iyisi 30 dk %3.5) | İşlem +%5 (seçim +%2.5, doğrulama +%10); +%403 / +%235; bileşik +%1.159 / +%391 (F: +%875 / +%412); son 12 ay +%170 | Eklenen işlemlerin kendi kazancı sıfır (dalga eşiği işlemleri işlem başı +%0.036 → %0.000); 3 kat kaymada doğrulama +%147 → +%103; 2022, 2025 ve son 24 ayda geride; önyüklemede doğrulama farkının artı olma olasılığı %49. Komşular (%3.25, %3.75, 45 dk %4) daha zayıf |
| **Pozisyona göre Kâr Al / Zarar Kes** (eklerde Kâr Al 3-6, Zarar Kes 3-4; ilkte Kâr Al 10-12, Zarar Kes 4 / 6) | +%366-394 / +%204-242 | Etkisiz ya da karışık (eklerde Zarar Kes 3: doğrulamada iyi, seçimde bileşik getiri kötü, düşüş %87 → %90) |

**Faz 8 (ek pozisyon başabaşı) notu düzeltildi.** Eski "Öneri: kapalı" notu F setiyle çelişiyordu. F setinde Faz 8'i
kapatmak işlem sayısını %19-22 düşürdü, getiriyi değiştirmedi (+%379 / +%236 → +%376 / +%226), son 12 ayı +%152'den
+%36'ya indirdi; 0.5 yerine 0.4 son 12 ayda 6 çekilişin 6'sında iyi. Notlar buna göre güncellendi: daha çok işlem için
açık (0.4), maliyete dayanıklılık için kapalı.

**Ek denemeler (aynı gün, ~25 kural daha; toplam ~690).**
- **Dalga başında büyük pozisyonu aynı mumdaki en güçlü 2-3 sinyale bölmek** (toplam büyüklük aynı): 2'ye bölünce
  +%303-328 / +%188-206, 3'e bölünce +%276-282 / +%164-169; düşüş azalmıyor (%86 / %65). İkinci en güçlü sinyal birinciden
  belirgin kötü: bölmek kârı düşürüyor.
- **Kâr Al'ı limit emirle koymak** (`FUTURES_TP_ORDER=limit`): modelde 10 çekilişin 10'unda, her yıl ve iki dönemde F'den
  iyi ama fark çok küçük (+%379.4 / +%235.6 → +%382.6 / +%236.5; bileşik +%875 / +%412 → +%902 / +%416). Kazanç yalnızca
  Kâr Al'la kapanan işlemlerin (6.340 işlemin 161'i, %2.5) komisyon ve kayma farkından (işlem başı +%0.05) geliyor ve
  motor "fiyat dokundu = emir doldu" varsayıyor. Gerçekte fiyat hedefe dokunup dönerse limit emir dolmayabilir; 100
  dokunuştan 1'inden fazlası dolmazsa kazanç silinir. Bu yüzden önerilmiyor (zararsız, ama kâr beklenmemeli).
- **Ek kapısı ≥9**: işlem +%2 (yılda 929 → 950), doğrulamada 10 çekilişin 10'unda F'nin gerisinde. Kâr Al %7 / %9: kötü.
- Başka giriş modülleri (pompa short, Bollinger + RSI, kırılım, fonlama sıkışması, trend içi düzeltme) Faz 3-4'te
  denenmişti: 28 birleşimin 28'i zararda; yeniden denenmedi.

**Sonuç.** Backtestte bu stratejinin ayar ve kural uzayı büyük ölçüde tüketildi: işlem sayısını artıran her şey ya kârı
düşürüyor ya da sıfır kazançlı işlem ekliyor (komisyon ve risk artar, kâr artmaz). ~690 denemeden sonra aynı 7 yıllık
veride bulunacak yeni bir "iyileşme" büyük olasılıkla rastlantı olur. Kalan gerçek kazanç ayarlarda değil girişin
hızında: bu yüzden hızlı girişe sakin coin kuralı eklendi (bkz. "Canlı giriş gecikmesi"). (Güncelleme: bir sonraki tur
ayarların dışında kalan bir boyut buldu, tarama sıklığı; bkz. "Rapor 19 araştırması".)

#### Rapor 19 araştırması: her dakika tarama ve ızgara testi (Kasım 2026)
Beşinci turda ~100 kural / ölçüm daha denendi (toplam ~790) ve iki önemli sonuç çıktı: (1) giriş anı her şeydir, (2) şimdiki
raporlar ayarların denendiği 5 dakikalık ızgaraya göre iyimserdir. Bunlardan **`FUTURES_MINUTE_SCAN`** (her dakika
tarama; varsayılan kapalı) doğdu. Rakamlar sabit boy (bileşiksiz) yıllık getiri, seçim / doğrulama dönemi.

**1) Giriş anı.** Girişi yalnızca 1 dakika geciktirmek getiriyi +%379 / +%236'dan +%101 / +%50'ye indiriyor (2 dk:
+%108 / +%68). "Teyit bekle" türü her kural kötü: ilk yükselen 1 dk mumu beklemek +%103-144 / +%57-61, bir önceki 1 dk
mumun tepesi aşılınca girmek +%41-134 / +%32-68, yeni dip yapmayan ilk 1 dk mumda girmek +%63-70 / +%72-77. Toparlanma
çöküş mumunun kapanışını izleyen ilk dakikada başlıyor; bot ne kadar erken girerse o kadar iyi.

**2) Izgara testi: aynı strateji, 1-4 dakika kaydırılmış 5 dk mumlarla.** Bot kuralı :00, :05, :10... kapanışlarında
değerlendirir ve bütün ayarlar bu ızgaranın ürettiği işlem dizisi üstünde seçildi. Kural kapanıştan kapanışa düşüş
olduğu için 1 dk mumlarla başka bir ızgarada (:01, :06, :11...) da birebir uygulanabilir; piyasa aynı, işlem dizisi
farklıdır. F setiyle (5x; kaydırılmışlar 6, bugünkü 10 çekilişin ortancası):

| 5 dk ızgarası | İşlem / yıl | İşlem başı net | Sabit boy | Bileşik | En büyük düşüş | Son 12 ay | Kayma 3 kat (bileşik) |
|---|---|---|---|---|---|---|---|
| Saatle hizalı (bugünkü bot) | 929 | +%0.144 | +%391 / +%235 | +%939 / +%409 | %88 / %68 | +%147 | +%243 / +%144 |
| 1 dk kaydırılmış | 896 | +%0.021 | +%205 / +%63 | +%72 / eridi | %96 / %95 | −%9 | −%26 / eridi |
| 2 dk kaydırılmış | 913 | +%0.101 | +%343 / +%89 | +%657 / +%3 | %83 / %93 | +%21 | +%194 / eridi |
| 3 dk kaydırılmış | 908 | +%0.097 | +%322 / +%128 | +%429 / +%70 | %77 / %93 | −%4 | +%154 / −%20 |
| 4 dk kaydırılmış | 914 | +%0.116 | +%325 / +%140 | +%470 / +%110 | %78 / %88 | −%14 | +%117 / +%8 |

Farkın iki kaynağı var. Küçük olanı gerçek: sinyaller tek tek (yuva etkisi olmadan) ölçüldüğünde saatle hizalı
kapanışlardaki sinyal biraz daha iyi (işlem başı +%0.096 / +%0.177; diğer dakikalarda +%0.054 / +%0.141), çünkü piyasanın
geri kalanı da 5 dk kapanışlarında işlem yapıyor. Büyük olanı ise **seçim yanlılığı**: ~790 deneme ve önceki fazların
hepsi aynı işlem dizisine bakılarak seçildi; kaydırılmış ızgaralar ayarların hiç görmediği dizilerdir. **Sonuç: rapordaki
rakamlar iyimser uçtur.** Gerçekte beklenmesi gereken, bugünkü ızgara ile kaydırılmışlar arasında bir yerdir (kabaca
yarısı) ve 5x kaldıraçta görülmemiş dizilerde hesabın erime riski gerçektir (dört kaydırılmış ızgaranın birinde
doğrulama döneminde eridi; 3 kat kaymada ikisinde). Dalga eşiği sinyalleri (`FUTURES_WAVE_RULES`) kaydırılmış
ızgaralarda işlem başı −%0.05 ile −%0.12: bu ızgaraya uydurulmuş görünüyor.

**3) Tarama sıklığı.** Aynı kural 1 dk mumlarla farklı aralıklarda değerlendirildi; her aralık tüm faz kaymalarıyla
ölçülüp ortancası alındı (3 çekiliş):

| Tarama aralığı | 1 dk | 2 dk | 3 dk | 4 dk | 5 dk | 7 dk | 10 dk | 15 dk |
|---|---|---|---|---|---|---|---|---|
| İşlem / yıl (seçim / doğrulama) | 2.015 / 1.227 | 1.604 / 1.012 | 1.358 / 885 | 1.188 / 790 | 1.070 / 707 | 881 / 610 | 716 / 496 | 555 / 401 |
| Sabit boy yıllık getiri | +%526 / +%276 | +%433 / +%171 | +%397 / +%139 | +%354 / +%113 | +%319 / +%122 | +%253 / +%94 | +%182 / +%86 | +%91 / +%69 |

İlişki düzgün: ne kadar sık tarama, o kadar çok işlem ve o kadar çok kâr. Her dakika taramanın faz seçeneği olmadığı
için sonucu ızgara şansına bağlı değildir.

**4) Her dakika tarama, tam protokol** (10 çekilişin ortancası; "iyi" = bugünkü 5 dk botundan iyi çıkan çekiliş):

| | F, 5 dk (bugünkü) | F, her dakika | Baz (rapor 17), 5 dk | Baz, her dakika |
|---|---|---|---|---|
| İşlem / yıl | 929 | 1.662 (+%79) | 889 | 1.474 (+%66) |
| İşlem başı net | +%0.144 | +%0.149 | +%0.167 | +%0.201 |
| Sabit boy yıllık getiri | +%391 / +%235 | +%536 / +%278 (iyi 10 / 9) | +%344 / +%211 | +%452 / +%272 |
| Bileşik yıllık getiri | +%939 / +%409 | +%1.954 / +%423 (iyi 10 / 5) | +%569 / +%297 | +%1.475 / +%442 |
| En büyük düşüş | %88 / %68 | %87 / %77 | %86 / %67 | %85 / %73 |
| En kötü gün | −%72 | −%56 | −%71 | −%60 |
| Kayma 3 kat (bileşik) | +%243 / +%144 | +%526 / +%56 | +%139 / +%74 | +%248 / +%102 |
| Kayma 5 kat (bileşik) | +%63 / −%10 | +%90 / −%22 | %0 / −%29 | +%19 / −%15 |
| Kötümser stop (5x) | eridi | eridi | eridi | eridi |
| Son 12 ay | +%147 | +%112 (iyi 4) | +%75 | +%166 |
| Son 24 ay | +%6.130 | +%3.467 (iyi 2) | +%3.981 | +%3.710 |
| 2020 … 2026 | +781 +46.958 +84 +40 +1.093 +568 +102 | +6.829 +134.192 +46 +477 +265 +998 +79 | +732 +9.710 +39 +33 +576 +942 +33 | +2.852 +92.866 −25 +308 +352 +1.369 +91 |
| Tek rapor (kendi çekilişi) | 3.871.663 | 7.530.160 | 1.234.022 | - |

Önyükleme (haftalık blok), F her dakika − F 5 dk: farkın artı olma olasılığı seçimde 0.89, doğrulamada 0.74, tüm dönemde
0.92. **Değerlendirme:** işlem sayısı %66-79 artıyor, işlem başı net aynı kalıyor, sabit boy getiri iki dönemde de
artıyor; kaydırılmış ızgaralara (gerçekçi beklenti) göre fark çok büyük. Zayıf yanları: doğrulamada bileşik getiri eşit
(çekilişlerin yarısında iyi), en büyük düşüş %68 → %77, işlem çok olduğu için maliyete daha duyarlı (3 kat kaymada
doğrulama +%144 → +%56), 2022 ve 2024'te geride, son 12 ve 24 ayda geride. Yani bugünkü (iyimser) rapora göre "her
testi geçen" bir iyileşme değil; ızgara şansından bağımsız ve iki kat işlem yapan sağlam bir seçenek.

**Melezler ve uyarlamalar** (6 çekiliş): büyük pozisyonu yalnızca 5 dk kapanışına bırakıp ekleri her dakika taramak
kötü (+%286 / +%144). Her dakika taramada ek başabaşı 0.5 (`FUTURES_EXTRA_BE_TRIGGER_PCT=0.5`): işlem +%66 / +%45,
+%530 / +%278, düşüş %80 / %70, 3 kat kaymada doğrulama +%148 (5 dk ile eşit), son 12 ay +%164; dalga eşikleri kapalı
(`FUTURES_WAVE_RULES=`): +%550 / +%305, 3 kat kaymada +%168, işlem +%71 / +%26. İkisi de bu yolda seçildiği için aynı
yanlılığı taşır; karar verirken tabloya değil yöne bakın.

**Bu turda elenenler.** Süreye bağlı zarar kesme (girişten 10-40 dk sonra stopu −%1 / −%2 / −%3 / −%4'e çekmek): −%1 ve
−%2 doğrulamada kötü, 30 dk'da −%3 etkisiz (+%380 / +%238). Oynaklığa (ATR) göre zarar kes: seçimde +%412-419,
doğrulamada +%182-211 (kötü); Kâr Al = 4-5×ATR karışık; başabaş tetiği = 0.6×ATR [1.1-2.0]: +%453 / +%245, son 12 ayda
kararsız (ilk başabaşı yükseltmenin başka bir biçimi). Eş zamanlı sinyalleri oynaklığa, son 5 dk düşüşüne ya da 24 saatlik
tepeye uzaklığa göre sıralamak: hepsi kötü. Ana yuvayı yalnızca yeniden giriş sinyaliyle doldurmak: +%404-415 / +%219-231.

**`FUTURES_MINUTE_SCAN=true` nasıl çalışır** (Telegram → 🎯 Çıkışlar ve Emirler → ⏱️ Her dakika tara). 5 dk kapanışlarında
hiçbir şey değişmez. Aradaki dakikalarda bot coin başına 485 adet 1 dk mum ister (istek ağırlığı 5 dk taramayla aynı),
bunlardan "o dakikada kapanan" 5 dk mumları üretir (`futures_data.resample`, kaydırmalı) ve **aynı** strateji
fonksiyonlarından geçirir; genişlik de o dakika için sayılır. Backtest aynı fonksiyonu tüm geçmişe uygular
(`find_signals`), 5 dk sınırındaki sinyaller iki modda birebir aynıdır. Hızlı girişle birlikte çalışır (ara dakikada yeni
1 dk mum kontrolü ve sakin coin kuralı aynen). Yalnızca sinyal kapanışlara bağlıyken (sade çöküş taktiği: ek modül,
likidasyon şartı, oynaklık eşiği ve onay modu kapalı), piyasa emriyle girişte ve en uzun pencere 24 saati aşmıyorken
etkindir; değilse bot 5 dk'da bir taramaya devam eder ve bunu `/tarama`'da söyler.

**Backtestte.** İlk çalıştırma evrenin 1 dk mumlarını indirir (~2 GB disk) ve rapor birkaç kat uzun sürer (4 çekirdekli
makinede ~7 dk); en yüksek bellek ~2 GB. Küçük sunucuda backtest yerine yukarıdaki rakamlara bakın; canlı botun bellek
ve istek yükü artmaz. Raporda başlıkta "⏱️ Her dakika tarama", sinyal hunisinde "ara dakika sinyali", 🧪 tabloda "5 dk'da
bir tarama (dakikalık tarama kapalı)" satırı yer alır; yeni sinyal gerektiren satırlar (çöküş eşiği vb.) süre kısalsın
diye 5 dk taramayla hesaplanır ve "· 5 dk taramayla" diye işaretlenir.

**Sınırlar.** Giriş gecikmesi payı ara dakikalarda da 5 sn (%0.05) varsayıldı; ara dakikalar için ayrıca ölçülmedi.
Canlı yol sahte borsayla test edildi (`tests/test_futures_minute_scan.py`: ara dakikada dip, backtestle aynı sinyal,
sınırda eski davranış, hızlı giriş); gerçek Binance'te ilk kez sizin sunucunuzda çalışacak. İşlem sayısı iki katına
çıktığı için komisyon da iki katına çıkar: kayma varsayımı tutmazsa kazanç daha çabuk erir. Önce test modunda deneyin.

#### Rapor 20 araştırması: dakikalık taramada ayarlar, izleyen stopun saniyelik veriyle sınanması (Kasım 2026)
Dakikalık tarama (`FUTURES_MINUTE_SCAN`) açıkken ~110 ayar / kural yeniden denendi (toplam ~900). Üç sonuç:

**1) İzleyen stop: backtest iyimser, gerçekte zararlı.** Dakikalık taramada rapordaki "İzleyen stop +%3 / %1.5" satırı
çok iyi görünür (rapor 20: +%4.9e+07, tabanda +%2.6e+07) ve çok çekilişli testte 7 komşu ayarın 7'si tabandan iyi çıktı
(ör. +2/1: bileşiksiz getiri +%526 / +%276 → +%728 / +%390). Canlı bot izleyen stopu 2 saniyede bir fiyat yoklayarak
uygular; 1 dk mumda dakika içi geri çekilme görünmez. Bu yüzden 300 coin-gün (150 seçim + 150 doğrulama dönemi), 1.935
işlem için Binance'in saniyelik işlem kayıtları (aggTrades) indirildi ve canlı mantık birebir oynatıldı (2 sn yoklama,
stop taşıma gecikmesi 0.5 sn, borsadaki stop en sık 10 sn'de bir taşınır, geri çekilmede piyasa emriyle çıkış). Aynı
işlemlerde izleyen stoplu − izleyen stopsuz çıkış getirisi (%; ortalama ± standart hata):

| İzleyen stop | İlk pozisyon (757 işlem) | Ek pozisyon (1.178 işlem) | Motorun (1 dk) gösterdiği: ilk / ek |
|---|---|---|---|
| +3 / 1 | −0.060 ± 0.042 | −0.092 ± 0.033 | +0.038 / +0.181 |
| +2 / 1 | −0.104 ± 0.049 | −0.115 ± 0.037 | +0.034 / +0.263 |
| +3 / 1.5 | −0.045 ± 0.039 | −0.091 ± 0.031 | +0.031 / +0.157 |
| +2 / 0.75 | −0.072 ± 0.049 | −0.131 ± 0.038 | +0.058 / +0.288 |
| +4 / 2 | −0.035 ± 0.030 | −0.056 ± 0.026 | +0.012 / +0.098 |
| +1.5 / 0.75 | −0.068 ± 0.052 | −0.123 ± 0.040 | +0.088 / +0.343 |

İzleyen stop altı ayarın altısında işlem başı getiriyi düşürüyor; izleyen stopla kapanan işlemler, bırakılsaydı ilk
pozisyonda %0.15-0.48, eklerde %0.55-0.83 daha iyi kapanacaktı (çöküş dönüşlerinde fiyat dakika içinde sık sık geri
çekilip devam ediyor). Motorda en kötümser dakika içi sıra varsayımı (her mumda önce tepe, sonra dip) iyimserliği
azaltıyor ama gidermiyor. İzleyen stop olmadan aynı oynatma motorla uyumlu (fark: ilk −0.038 ± 0.081, ek −0.003 ±
0.087), yani motorun başabaş modeli dakikalık girişlerde de geçerli. **Sonuç: izleyen stop önerilmez**;
Telegram ipucu ve rapor satırı artık bunu söylüyor, izleyen stop açıkken rapor başlığına uyarı düşüyor.

**2) Giriş gecikmesinin maliyeti (aynı saniyelik veri, 2.001 giriş).** Sinyal dakikasının kapanışından sonra fiyat
ortalama 1 sn'de +%0.023, 2 sn'de +%0.053, 3 sn'de +%0.040, 5 sn'de +%0.066 (± 0.016), 10 sn'de +%0.080, 30 sn'de
+%0.142 yukarıda. 5 dk sınırındaki girişlerle (5 sn'de +%0.068) ara dakikalardaki girişler (+%0.065) aynı: motorun ara
dakikalar için de kullandığı %0.05 varsayımı ölçümle uyumlu (biraz düşük).

**3) Dakikalık taramada dalga eşikleri kapatılmalı.** 10 çekilişin ortancası; "iyi" = dakikalık tarama tabanından (F seti)
iyi çıkan çekiliş, seçim / doğrulama:

| | Taban (F, her dakika) | Dalga eşikleri kapalı | Ek kapısı 12 | Başabaş tabanı 0.2 | Dalga kapalı + taban 0.2 | Faz 8 kapalı |
|---|---|---|---|---|---|---|
| İşlem / yıl | 1.662 | 1.436 | 1.528 | 1.537 | 1.323 | 1.073 |
| İşlem başı net | +%0.149 | +%0.187 | +%0.163 | +%0.207 | +%0.252 | +%0.336 |
| Sabit boy yıllık getiri | +%536 / +%278 | +%550 / +%305 (9 / 10) | +%561 / +%289 (10 / 9) | +%567 / +%281 (9 / 8) | +%572 / +%310 (10 / 10) | +%511 / +%301 (4 / 10) |
| Bileşik yıllık getiri | +%1.954 / +%423 | +%2.071 / +%661 (10 / 10) | +%1.986 / +%481 (6 / 9) | +%2.270 / +%448 (10 / 7) | +%2.348 / +%708 (10 / 10) | +%2.159 / +%680 (10 / 10) |
| En büyük düşüş | %87 / %77 | %84 / %72 | %83 / %76 | %72 / %76 | %70 / %72 | %79 / %66 |
| Kayma 3 kat (bileşik) | +%526 / +%56 | +%574 / +%168 | +%659 / +%68 | +%772 / +%81 | +%965 / +%177 | +%769 / +%226 |
| Kayma 5 kat (bileşik) | +%90 / −%22 | +%147 / +%33 | +%84 / −%24 | +%135 / −%12 | +%194 / +%70 | +%116 / +%30 |
| Son 12 ay | +%112 | +%79 (iyi 2) | +%132 (iyi 8) | +%107 (iyi 4) | +%77 (iyi 4) | +%216 (iyi 8) |
| Son 24 ay | +%3.467 | +%6.222 (iyi 10) | +%4.301 (iyi 8) | +%4.111 (iyi 7) | +%8.566 (iyi 10) | +%5.275 (iyi 7) |
| Geride kaldığı yıllar | - | 2023, 2026 | yok | 2023 | 2023, 2026 | 2020, 2022, 2023 |

Bu kez adaylar yalnızca seçim / doğrulama ayrımıyla değil **başka tarama ızgaralarında** da sınandı (2 dk'da bir × 2
faz, 3 dk'da bir × 3 faz ve 1 dk: altı ayrı işlem dizisi; kaç ızgarada kendi tabanından iyi):

| | Seçim | Doğrulama | Kayma 3 kat (doğrulama) | Son 12 ay |
|---|---|---|---|---|
| Dalga eşikleri kapalı | 6 / 6 | 5 / 6 | 6 / 6 | 5 / 6 |
| Dalga kapalı + başabaş tabanı 0.2 | 5 / 6 | 6 / 6 | 5 / 6 | 6 / 6 |
| Dalga kapalı + ek kapısı 12 | 5 / 6 | 6 / 6 | 6 / 6 | 5 / 6 |
| Başabaş tabanı 0.2 | 6 / 6 | 5 / 6 | 4 / 6 | 2 / 6 |
| Ek kapısı 12 | 5 / 6 | 5 / 6 | 4 / 6 | 1 / 6 |
| Ek başabaş 0.5 / 0.6, Faz 8 kapalı | 4 / 6 | 3 / 6 | 3-5 / 6 | 2-5 / 6 |

Dalga eşiği sinyalleri (son 1 saatte ≥12 coin düşerken 1 sa %5 / 4 sa %8) önceki ızgaraya uydurulmuş çıktı: kaydırılmış
ızgaralarda işlem başı −%0.05 ile −%0.12, dakikalık taramada −%0.03 (rapor 20). Kapatmak her ızgarada kârı ve maliyete
dayanıklılığı artırıyor; bedeli %14 daha az işlem (yılda 1.436; eski 5 dk botunun 929'una göre hâlâ +%55) ve bu ızgarada
son 12 ayın geride kalması (diğer beş ızgarada önde). **Öneri (dakikalık tarama açıkken): `FUTURES_WAVE_RULES=` (boş;
Telegram → 🧭 Giriş sinyali → 🌊 Dalga modu → "Dalga eşikleri: kapalı").** Başabaş tabanını 0.2'ye indirmek ek küçük bir
kazanç: saniyelik veride eklerde +%0.058 ± 0.027 (motor +%0.091 diyor, biraz iyimser), ilk pozisyonda etkisiz.

**Bu turda etkisiz ya da tutarsız çıkanlar** (dakikalık taramada, 3 çekiliş): Kâr Al 5-12, Zarar Kes 4-6, ilk başabaş
0.9-1.5, zaman stopu 30 / 60, dalgada ilk pozisyon 45-90 dk, ek zaman stopu 25-45, 3 / 5 yuva, ek boyu %10 / %25,
dalgada yeniden giriş ≥2-8, zarar beklemesi 120 / 480 dk, yalnız çöküş %10 / %50, ek kapısı 8 / 15.

#### Rapor 20 araştırması, ikinci tur: yeni kural çıkmadı; kalan kaldıraç giriş hızı → anlık tarama (Kasım 2026)
Taban: F seti + dakikalık tarama + dalga eşikleri kapalı (yılda seçimde 1.829 / doğrulamada 945 işlem, bileşiksiz yıllık
getiri +%558 / +%305, bileşik +%2.126 / +%687, en büyük düşüş %79 / %72, 3 kat kaymada +%645 / +%173; 3 çekilişin
ortancası). Bunun üstünde ~50 kural / ayar daha denendi (toplam ~950).

**1) İşlem sayısını artıran her kural kârı ya da dayanıklılığı düşürdü.** İşlem / yıl, bileşiksiz ve bileşik yıllık getiri
seçim / doğrulama:

| Değişiklik | İşlem / yıl | Bileşiksiz | Bileşik | Düşüş | 3 kat kayma | Son 12 ay |
|---|---|---|---|---|---|---|
| Taban | 1.829 / 945 | +%558 / +%305 | +%2.126 / +%687 | %79 / %72 | +%645 / +%173 | +%81 |
| 1 saat eşiği %6 → %5.5 | 2.015 / 1.078 | +%534 / +%215 | +%1.888 / +%217 | %84 / %88 | +%336 / +%25 | −%8 |
| 1 saat eşiği %6 → %5 | 2.259 / 1.305 | +%456 / +%201 | +%1.049 / +%149 | %89 / %97 | +%60 / −%0 | −%17 |
| 4 saat eşiği %10 → %9 | 1.927 / 1.017 | +%503 / +%295 | +%1.897 / +%584 | %87 / %75 | +%282 / +%92 | +%17 |
| + 30 dk'da %4 kuralı | 2.320 / 1.318 | +%461 / +%232 | +%1.413 / +%223 | %86 / %95 | +%138 / −%23 | +%20 |
| + 15 dk'da %4 kuralı | 2.061 / 1.123 | +%555 / +%271 | +%2.057 / +%382 | %77 / %93 | +%546 / +%63 | +%155 |
| + 5 dk'da %2.5 kuralı | 2.211 / 1.245 | +%566 / +%290 | +%1.907 / +%489 | %84 / %90 | +%450 / +%43 | −%3 |
| + 2 saatte %8 / 8 saatte %13 / 12 saatte %15 | 1.899-1.921 / 983-1.026 | +%535-546 / +%276-292 | +%1.934-1.979 / +%498-575 | %77-88 / %72-73 | +%475-653 / +%77-182 | +%12-83 |
| En hacimli 25 coin (20 yerine) | 1.837 / 1.071 | +%568 / +%302 | +%2.147 / +%650 | %79 / %70 | doğr. +%102 | +%59 |
| En hacimli 30 coin | 1.841 / 1.229 | +%571 / +%275 | +%2.154 / +%362 | %79 / %79 | doğr. +%40 | +%87 |

Eşikleri düşürmek ve kısa pencereler işlem sayısını %5-58 artırıyor ama eklenen işlemlerin getirisi maliyeti
karşılamıyor (işlem başı net +%0.187 → +%0.10-0.17); daha çok coin doğrulamada %13-30 fazla işlem getiriyor, kâr aynı ya da
düşük, maliyete dayanıklılık belirgin kötü. Eşikleri yükseltmek (1 sa %6.5-7, 4 sa %11-12) işlemi azaltıyor, getiri
karışık. Ek boyu, ek kapısı, yeniden giriş ve başabaş komşuları önceki turdaki gibi: "dalga eşikleri kapalı"nın üstüne
başabaş tabanı 0.2 (+%560 / +%323, bileşik +%2.356 / +%813, 3 kat kaymada +%984 / +%222, işlem −%6-9) ve ek kapısı 12
(+%569 / +%323) küçük, isteğe bağlı kazançlar; işlem sayısını artıran yok.

**2) Asıl kaldıraç giriş hızı.** Aynı tabanda yalnızca giriş gecikmesi payı değiştirildi (backtest 5 sn = %0.05 varsayar;
saniyelik veride fiyat mum kapanışından sonra 1 sn'de +%0.015-0.023, 3 sn'de +%0.04, 5 sn'de +%0.05-0.066 yukarıda):

| Giriş payı (yaklaşık dolum anı) | İşlem / yıl | Bileşiksiz | Bileşik | 3 kat kayma | Son 12 ay | İşlem başı net |
|---|---|---|---|---|---|---|
| %0.065 (≈5 sn; ikinci ölçüm) | 1.813 / 931 | +%532 / +%251 | +%1.965 / +%391 | +%523 / +%145 | +%70 | +%0.171 |
| %0.05 (≈5 sn; backtest varsayımı) | 1.829 / 945 | +%558 / +%305 | +%2.126 / +%687 | +%645 / +%173 | +%81 | +%0.187 |
| %0.04 (≈3 sn) | 1.837 / 950 | +%601 / +%317 | +%2.285 / +%796 | +%783 / +%189 | +%83 | +%0.197 |
| %0.03 (1-2 sn) | 1.843 / 956 | +%586 / +%318 | +%2.196 / +%791 | +%1.240 / +%218 | +%89 | +%0.203 |
| %0.02 (≈1 sn) | 1.855 / 960 | +%598 / +%345 | +%2.237 / +%1.070 | +%1.474 / +%382 | +%94 | +%0.213 |
| %0.01 (1 sn'nin altı; ölçülmedi) | 1.864 / 965 | +%607 / +%382 | +%2.353 / +%1.555 | +%1.618 / +%429 | +%176 | +%0.219 |

Daha erken giriş hem kârı hem (az da olsa, %1-2) işlem sayısını artırıyor, maliyete dayanıklılığı da (3 kat kaymada
doğrulama +%173 → +%382); hiçbir kural değişikliği bunu vermedi. Dalga eşikleri açıkken (raporlardaki ayar) %0.05 → %0.03:
+%526 / +%276 → +%561 / +%297, bileşik +%1.929 / +%419 → +%2.058 / +%540. Raporda artık bu kıyas satırı var:
"Giriş 1 sn'de dolsaydı (gecikme payı %0.05 → %0.02; anlık taramanın hedefi)".

**3) Süre nereye gidiyordu (hızlı giriş açıkken).**
- Binance az önce kapanan mumu mum ucunda 0.3-2.5 sn sonra kesinleştirir; bot bunu bekler (tarama 1 sn'de başlar,
  sinyal adayı coinin yeni mumu görünene kadar yeniden ister).
- Sinyalden sonra emirden önce iki istek daha: serbest bakiye ve emir defteri.
- Açık pozisyon varken (ek pozisyonlar: rapor 20'de işlemlerin %77'si) tarama, pozisyon kontrolünün arkasında bekler:
  pozisyon başına iki sıralı istek + CCXT'nin istekler arası beklemesi (istek ağırlığı × 50 ms; pozisyon sorgusunda ~0.25 sn).

**Ölçüm (12 Kasım 2026):** mum ucunun tersine **toplu fiyat ucu (`ticker/price`) gecikmesiz**. Binance spot herkese açık
veri ucunda 3 dakika sınırı, 8 coin, 624 örnek: fiyat her örnekte günceldi (o ana kadarki son işlem fiyatı; bayat örnek
0) ve sınırdan 0-0.5 sn sonra istenen fiyat, sonradan kesinleşen 1 dk mum kapanışıyla 27 örneğin 21'inde birebir aynı,
kalanında en çok %0.008 farklıydı (aradaki işlemler). Vadeli API geliştirme ortamından erişilemiyor (bölge engeli);
vadelide ölçümü bot sunucunuzda kendisi yapar (aşağıda).

**4) Anlık tarama (`FUTURES_SNAPSHOT_SCAN=true`; varsayılan kapalı; Telegram → 🎯 Çıkışlar ve Emirler → 🚀 Anlık tarama).**
Hızlı giriş açıkken, sade çöküş kuralında (sinyal yalnızca kapanışlara bağlı) ve piyasa emriyle girişte çalışır. Kural,
eşikler, pozisyon boyları ve çıkışlar aynıdır:
- **Kapanıştan ~2 sn önce:** bağlantılar ısıtılır, teminat modu / kaldıraç doğrulanır, serbest bakiye okunur ve taranan
  coinlerin geçmiş mumları (süren mumla birlikte) alınır. Bu mumlar çoktan kesinleşmiştir.
- **Kapanıştan ~0.15 sn sonra (Binance saatiyle):** tek istekle tüm paritelerin son işlem fiyatı okunur; az önce kapanan
  mumun kapanışı olarak o fiyat kullanılır (`futures_data.with_bar`), ara dakikalarda 1 dk mumlar her zamanki gibi
  kaydırılmış 5 dk mumlara çevrilir ve aynı strateji fonksiyonu çalışır.
- **Emir hemen gider:** bakiye az önce okunmuştur, miktar sinyal fiyatından hesaplanır (emir defteri istenmez). Aynı
  taramadaki ikinci girişte bakiyeden ilk pozisyonun teminatı ve komisyonu düşülür; emir "teminat yetersiz" ile dönerse
  eski yoldaki gibi küçültülüp yeniden denenir.
- **Açık pozisyon varken tarama pozisyon kontrolünü beklemez:** ön hazırlıktan taramanın bitimine kadar (~2-3 sn) kontrol
  ertelenir, taramadan hemen sonra yapılır. Bu sürede zarar kes / Kâr Al emirleri Binance'te durur; eski yolda da tarama
  boyunca (1.5-2.5 sn) kontrol yapılmıyordu.
- **Kendi kendini doğrular:** her anlık taramadan sonra, kesinleşen mumlar gelince bot anlık fiyatın mum kapanışından ne
  kadar saptığına ve kesin mumlarla aynı sinyallerin çıkıp çıkmadığına bakar; sonuç tarama kaydına (`"sv"`) ve rapora
  yazılır: "Anlık tarama doğrulaması (N tarama …): fark ortalama %…, en çok %… | kesinleşmiş mumlarla aynı sinyaller: M / N".
  Coinlerin ortanca farkı %0.3'ü aşarsa (bozuk / bayat veri) anlık tarama 1 saat kullanılmaz ve Telegram'a uyarı gelir.
- **Geri dönüş:** fiyat isteği başarısızsa, en yeni fiyat kapanıştan 0.3 sn'den fazla önceye aitse (bayat veri / saat
  farkı), tarama 0.45 sn'den fazla geciktiyse, geçmiş mumlar hazırlanamadıysa ya da ikiden çok coinin verisi eksikse o
  tarama olağan hızlı yoldan yapılır (mumlar kapanıştan 1 sn sonra istenir); nedeni kayıtta (`"sx"`), `/tarama`'da ve
  raporda görünür. En kötü durum bugünkü zamanlamadır. 40'tan çok coinlik (ön elemeli) evrende desteklenmez.

Sahte borsayla ölçüm (istek başına 20 ms; `tests/test_futures_snapshot_scan.py`): mum kapanışından emrin yanıtına olağan
hızlı yolda 1.14 sn (ek pozisyonda 1.17 sn), anlık taramada 0.18 sn; iki yol aynı coini, aynı miktarla açıyor. Gerçek
sunucuda kazanç istek süresine bağlıdır (her istek bir gidiş-dönüş); istek başına ~0.3 sn varsayımıyla tahmin: ~3-4.5 sn
yerine ~0.6-0.8 sn. Gerçek değer rapordaki "Giriş gecikmesi (anlık tarama …)" satırında görünür.

**Sınırlar (dürüstçe).** (a) Anlık tarama gerçek vadeli API'ye karşı yalnızca sunucunuzda çalışır; burada sahte borsa ve
spot veri ucuyla sınandı. Bu yüzden varsayılan kapalıdır ve kendi doğrulamasını raporlar; açtıktan sonraki ilk raporda
"Anlık tarama doğrulaması" ve "Giriş gecikmesi (anlık tarama …)" satırlarına bakın. (b) Sinyal, mum kapanışı yerine ~0.2-0.5
sn sonraki fiyatla değerlendirilir: eşiği kıl payı geçen / geçemeyen sinyallerde canlı bot ile backtest ayrışabilir
(doğrulama satırı kaç taramada ayrıştığını gösterir). (c) Backtestin varsayılan gecikme payı (%0.05) değiştirilmedi;
canlı "Giriş gecikmesi" ölçümleri birikince yeniden ayarlanır, o zamana kadar rapordaki ana rakamlar anlık taramaya göre
kötümser kalır. (d) Hız kazancı, emir defteri derinliğini değiştirmez: büyük bakiyede kayma modellenmiyor.

#### Rapor 21 araştırması (Kasım 2026): Kâr Al %6 doğrulandı, dakikadan sık tarama elendi, giriş anının saniyelik ölçümü
Taban: rapor 21'in ayarı (F seti + dakikalık tarama + dalga eşikleri kapalı + Kâr Al %6 piyasa emriyle): yılda seçimde
1.882 / doğrulamada 960 işlem, bileşiksiz yıllık getiri +%553 / +%304, bileşik +%2.158 / +%704, en büyük düşüş %83 / %71,
3 kat kaymada +%811 / +%141, son 12 ay +%83 (3 çekilişin ortancası). ~35 komşu ayar ve üç saniyelik-veri çalışması.

**1) Komşu ayarlar** (seçim / doğrulama; "ızgara" = 1 dk, 2 dk × 2 faz, 3 dk × 3 faz tarama ızgaralarının kaçında tabandan
iyi: bileşiksiz seçim / doğrulama, bileşik seçim / doğrulama):

| Ayar | İşlem / yıl | Bileşiksiz | Bileşik | 3 kat kayma | Son 12 ay | Izgara (6 üzerinden) |
|---|---|---|---|---|---|---|
| Taban (Kâr Al %6 piyasa) | 1.882 / 960 | +%553 / +%304 | +%2.158 / +%704 | +%811 / +%141 | +%83 | - |
| Kâr Al %8 (önceki ayar) | 1.829 / 945 | +%558 / +%305 | +%2.126 / +%687 | +%645 / +%173 | +%81 | 4 / 2, 3 / 0 |
| Kâr Al %5 | 1.912 / 990 | +%542 / +%310 | +%2.065 / +%785 | +%523 / +%143 | +%136 | 1 / 4, 2 / 4 |
| Kâr Al %3 | 2.035 / 1.038 | +%462 / +%286 | +%1.669 / +%660 | +%316 / +%164 | +%251 | - |
| Kâr Al %6 limit emirle | 1.882 / 960 | +%561 / +%307 | +%2.194 / +%727 | +%918 / +%153 | +%84 | 6 / 6, 6 / 6 |
| Başabaş tabanı 0.25 | 1.801 / 944 | +%572 / +%325 | +%2.242 / +%875 | +%866 / +%211 | +%105 | 4 / 5, 3 / 5 |
| Başabaş tabanı 0.2 | 1.738 / 916 | +%581 / +%327 | +%2.431 / +%888 | +%1.055 / +%169 | +%117 | 5 / 4, 5 / 3 |
| Ek kapısı 12 | 1.637 / 940 | +%586 / +%312 | +%2.151 / +%767 | +%934 / +%156 | +%75 | 5 / 5, 4 / 4 |
| Ek kapısı 8 | 1.997 / 973 | +%533 / +%307 | +%2.063 / +%738 | +%726 / +%152 | +%84 | 0 / 2, 1 / 2 |
| Ek kapısı 5 | 2.104 / 1.014 | +%516 / +%303 | +%1.876 / +%725 | +%555 / +%166 | +%54 | - |
| Giriş payı %0.02 (anlık tarama hedefi) | 1.918 / 980 | +%609 / +%360 | +%2.353 / +%1.274 | +%1.477 / +%345 | +%96 | 6 / 6, 6 / 6 |

- **Kâr Al %6 (kullanıcının seçimi) %8'den kötü değil:** aradaki fark çekiliş gürültüsü içinde; işlem sayısı %2-3 fazla,
  doğrulamada bileşik getiri altı ızgaranın altısında %6 lehine. Kâr Al %5-10 arası birbirinden ayırt edilemiyor; daha
  düşük Kâr Al (3-4) işlem sayısını %5-8 artırıp son 12 ayı iyileştiriyor ama tüm dönemde getiriyi düşürüyor.
- **Kâr Al'ı limit emirle koymak** (`FUTURES_TP_ORDER=limit`) her ızgarada biraz iyi (+%1-3): Kâr Al ile kapanan işlemlerde
  (%6) komisyon %0.045 yerine %0.018 ve kayma yok. Modelin iyimserliği: fiyat hedefe değdiği an doldu sayılır; gerçekte
  tam değip dönen fiyatta limit dolmayabilir, piyasa emri ise sıçramada hedefin üstünden de dolabilir. Küçük, isteğe bağlı.
- Başabaş tabanı 0.2-0.25 ve ek kapısı 12 önceki turlardaki gibi: kâr ve dayanıklılık biraz artıyor, işlem %2-13 azalıyor,
  ızgaralarda çoğunlukla ama her zaman değil. İşlem sayısını artıran ayarlar (ek kapısı 3-8, Zarar Kes 4, ek başabaş 0.35)
  yine kârı düşürdü.
- **Giriş hızı ızgaradan bağımsız:** giriş payı %0.05 → %0.02 altı ızgaranın altısında, her ölçüde iyi.

**2) Dakikadan sık tarama: elendi (saniyelik veri).** Tarama aralığı kısaldıkça işlem ve kâr artıyordu (15 dk → 1 dk);
aynı yön 1 dakikanın altında sürüyor mu? Kural (1 saatte %6 / 4 saatte %10) saniyelik işlem kayıtlarıyla Δ saniyede bir
değerlendirildi; 300 coin-gün (150 seçim + 150 doğrulama), giriş tarama anından 0.6 sn sonra, çıkış canlı botun mantığıyla
saniyelik oynatıldı. Tek coin görünümü (yuva rekabeti ve pozisyon boyu yok; coin boşaldıkça yeniden girer, bu yüzden
mutlak düzeyler portföyle karşılaştırılamaz, **farklara** bakılır). İlk pozisyon kurallarıyla:

| Tarama aralığı | 60 sn | 30 sn | 20 sn | 15 sn | 10 sn | 5 sn | 2 sn |
|---|---|---|---|---|---|---|---|
| İşlem | 1.918 | 2.135 | 2.265 | 2.322 | 2.450 | 2.670 | 2.914 |
| İşlem başı net | +%0.030 | −%0.026 | −%0.050 | −%0.076 | −%0.090 | −%0.129 | −%0.092 |
| Coin-gün toplamı, 60 sn'ye göre | - | −0.38 ± 0.21 | −0.57 ± 0.30 | −0.78 ± 0.26 | −0.93 ± 0.39 | −1.34 ± 0.36 | −1.08 ± 0.48 |
| Dakika sınırı dışındaki girişlerin ortalaması | - | −%0.174 | −%0.134 | −%0.126 | −%0.154 | −%0.198 | −%0.137 |

Ek pozisyon kurallarıyla da aynı (30 sn: −1.15 ± 0.26; 10 sn: −1.65 ± 0.38), iki dönemde de. İşlem sayısı %11-52 artıyor
ama eklenen (dakika sınırı dışındaki) girişler zarar ediyor. "Eşik aşıldıktan k saniye sonra, kural hâlâ sağlanıyorsa
gir" de denendi (k = 0-120): dokuz gecikmenin dokuzu dakika sınırında girmekten kötü (ilk pozisyon kurallarında −0.27 ile
−0.96, ek kurallarında −0.19 ile −1.32). **Kazanç dakika kapanışına bağlı** (piyasanın geri kalanı da mum kapanışlarında
işlem yapıyor); kapanışlar arasında "düşen bıçağı" yakalamak kârlı değil.

**3) Dakika kapanışına göre giriş anı (aynı veri).** Kural kapanıştan φ saniye önce / sonra değerlendirilip emir L ms
sonra dolduruldu; fark, anlık taramaya (φ = 0, L = 600 ms) göre coin-gün toplamı:

| Giriş | İlk pozisyon kuralları | Ek pozisyon kuralları |
|---|---|---|
| Kapanıştan 5 / 3 / 2 / 1 sn önce | +0.22 ± 0.26 / −0.05 ± 0.27 / −0.13 ± 0.25 / +0.10 ± 0.16 | +0.29 ± 0.32 / +0.20 ± 0.25 / −0.16 ± 0.30 / +0.24 ± 0.20 |
| Kapanışta, emir 0.1 sn'de | +0.07 ± 0.12 | +0.13 ± 0.21 |
| Kapanışta, emir 0.6 sn'de (anlık tarama) | 0 | 0 |
| Kapanışta, emir 1.5 sn'de | −0.01 ± 0.15 | +0.15 ± 0.20 |
| Kapanışta, emir 2.5 sn'de (eski hızlı yol) | −0.18 ± 0.21 | −0.23 ± 0.28 |
| Kapanışta, emir 4 sn'de | −0.16 ± 0.22 | −0.36 ± 0.26 |
| Kapanıştan 5 / 10 sn sonra tarama | −0.50 ± 0.23 / −0.68 ± 0.29 | −0.32 ± 0.28 / −0.42 ± 0.29 |
| Kapanıştan 20 / 30 / 45 sn sonra tarama | −0.67 ± 0.28 / −1.00 ± 0.36 / −0.48 ± 0.31 | −0.74 ± 0.28 / −1.35 ± 0.36 / −0.67 ± 0.30 |

Kapanışı izleyen ilk ~1.5 saniye içindeki girişler birbirine denk; 2.5-4 sn'de işlem başı ~%0.03 (doğrulama örneğinde
%0.08-0.11) kaybediliyor, 5 sn ve sonrası belirgin kötü. Kapanıştan birkaç saniye önce girmenin ölçülebilir bir farkı
yok. Anlık taramanın (emir ~0.6 sn'de) eski hızlı yola (~2.5 sn + istekler) göre kazancı bu ölçümle de uyumlu; daha da
hızlanmanın (ör. 0.1 sn) ek kazancı ölçüm gürültüsü içinde.

**4) Rapor.** Canlı bot karşılaştırmasındaki zamanlama, giriş gecikmesi ve "Anlık tarama doğrulaması" satırları artık
tarama kaydının tamamından hesaplanır. Backtest verisi bitmiş günde kalır (işlem karşılaştırması oraya kadar), kayıt ise
şu ana kadar sürer; önceden güncellemeden / ayar değişikliğinden sonraki saatler ancak ertesi günün raporunda
görünüyordu (rapor 21'de anlık tarama açıktı ama satırları yoktu).

**Sonuç.** İşlem sayısını kârla birlikte artıran yeni bir kural / ayar yok; tarama sıklığının sınırı 1 dakika (mum
kapanışı). Şimdiki ayar (rapor 21) yerinde. Sıradaki bilgi canlıdan gelecek: anlık taramanın ölçülen giriş gecikmesi ve
doğrulaması; ona göre backtestin gecikme payı (%0.05) yeniden ayarlanacak.

#### Anlık tarama: ilk canlı ölçüm ve geçmiş mum belleği (rapor 22, Kasım 2026)
**Canlı ölçüm (gerçek vadeli hesap, 13 Kasım 2026).** Anlık tarama açıkken 852 tarama (ortanca, mum kapanışından sonra):

| Yol | Tarama başladı | Veri alındı | Sinyaller hazır |
|---|---|---|---|
| Hızlı giriş kapalı (eski yol) | 3.0 sn | 6.1 sn | 6.1 sn |
| Hızlı giriş açık (sakin coin kuralıyla; 1.478 tarama) | 1.0 sn | 2.0 sn | 2.0 sn |
| **Anlık tarama (852 tarama)** | 0.15 sn | 0.41 sn | **0.42 sn** |

Botun kendi doğrulaması (850 tarama, sonradan kesinleşen mumlarla): anlık fiyat ile mum kapanışı arasındaki fark ortalama
%0.006, en çok %0.300; kesinleşmiş mumlarla aynı sinyaller 850 / 850. **Sınırı:** bu aralıkta piyasa sakindi, hiç sinyal
çıkmadı; yani anlık taramanın yanlış sinyal üretmediği görüldü, sinyal çıkan taramalardaki uyum ve gerçek dolum gecikmesi
("Giriş gecikmesi (anlık tarama …)" satırı) ilk çöküşte ölçülecek. Rapor artık doğrulama satırında sinyal çıkan tarama
sayısını ayrıca yazar. Backtestin giriş varsayımı (5 sn = %0.05) o ölçüme kadar değiştirilmedi; emir sinyalden sonra tek
istekle gittiği için dolumun ~0.6 sn olması beklenir (rapordaki "Giriş 1 sn'de dolsaydı" satırı).

**46 taramada (%5) anlık fiyat kullanılamadı** ("geçmiş mumlar N / 24 coinde hazır"; o taramalar olağan hızlı yoldan
yapıldı, yanlış işlem riski yoktu). Neden: ön hazırlık her dakika coin başına 485 mum (24 coinde sıkıştırılmamış
~1.5 MB; ölçülen süre ~1 sn) istiyordu; bu, mum kapanışına sarkınca (sunucu meşgulken, ör. aynı makinede backtest çalışırken) yanıtlar kapanıştan sonra
okunuyor, az önce kapanan mum "kapanmış" satırlar arasında geliyor ve bot temkinli davranıp anlık taramayı o mum için
kurmuyordu. İki düzeltme:
- **Geç okunan yanıt anlık taramayı düşürmez.** Kapanıştan önceki mumlar ne zaman okunursa okunsun kesindir; az önce
  kapanan mum geçmişe alınmaz, "süren mum" sayılır (kapanışı zaten anlık fiyatla değiştirilir).
- **Geçmiş mumlar bellekte tutulur.** Her ön hazırlıkta coin başına yalnızca son 6 mum istenir ve belleğe eklenir (485
  yerine: istek başına ~80 kat, 30 dakikalık tam yenilemelerle birlikte toplamda ~20 kat az veri; tek gidiş-dönüş). Ekleme ancak yeni mumlar belleğin kesintisiz devamıysa ve ortak mumlar
  aynıysa yapılır; değilse (bot bir süre taramadıysa, ayar değiştiyse) o coinin tam geçmişi yeniden istenir. Her coinin
  tam geçmişi ayrıca 30 dakikada bir yeniden istenip bellekle karşılaştırılır (coinler zamana yayılır); fark çıkarsa
  bellek yenilenir ve Telegram'a uyarı gelir (kesinleşmiş mumlar değişmediği için çıkmaması gerekir). Asıl önemi: çöküş
  anlarında Binance yavaşlar; hafif ön hazırlık, anlık taramanın tam o anlarda devrede kalmasını sağlar.

`/tarama` ve 🎯 Çıkışlar ve Emirler sayfası anlık taramada "mumlar" yerine "anlık fiyatlar … sn'de alındı" der; raporda
kullanılamama nedenleri sayılardan arındırılıp gruplanır.

#### Backtestin giriş varsayımı canlı ölçümle ayarlandı (Kasım 2026)
Anlık taramayla açılan ilk 3 gerçek girişte dolum mum kapanışından **0.6 sn** sonra, kapanış fiyatına göre %0.000, +%0.111
ve −%0.043 (ortalama +%0.023, kayma dahil). Saniyelik işlem verisinde fiyat kapanıştan 1 sn sonra ortalama +%0.015-0.023
yukarıda; iki ölçüm uyumlu. Backtest artık giriş gecikmesi payını botun giriş yoluna göre alır (`entry_lag_for`):

| Giriş yolu | Dolum (canlı ölçüm) | Gecikme payı | Kayma dahil toplam |
|---|---|---|---|
| Hızlı giriş kapalı | ~5-6 sn | %0.05 (değişmedi) | +%0.07 |
| Hızlı giriş açık | ~2.5-3 sn (sinyaller 2.0 sn'de hazır) | %0.04 | +%0.06 |
| Anlık tarama | 0.6 sn | %0.02 | +%0.04 |

Üç giriş az (standart hata ~%0.05); pay ölçülen ortalamadan (%0.023) biraz kötümser seçildi ve saniyelik veriyle
destekleniyor. Rapor 22 ayarında bunun etkisi rapordaki eski "Giriş 1 sn'de dolsaydı" satırıydı: son bakiye +%4.7e+07 →
+%5.5e+07, işlem 9.750 → 9.928, işlem başı +%0.222 → +%0.241. Anlık tarama açıkken rapor artık "Giriş ~5 sn'de
dolsaydı" satırıyla eski hesabı gösterir; canlı karşılaştırmadaki "backtest varsayımı" da giriş yoluna göre yazılır.
Girişler biriktikçe rapordaki "Giriş gecikmesi (anlık tarama: …)" ortalaması payı denetler.

#### Zarar kesin mark fiyatıyla tetiklenmesi: elendi (rapor 22 araştırması, Kasım 2026)
Zarar kes emri bugün **son işlem fiyatıyla** tetiklenir (`workingType=CONTRACT_PRICE`). Rapor 22'de zarar kesle kapanan
işlemler (%8.3, ortalama −%5.0) toplam net kârın yaklaşık iki katı kadar kaybettiriyor ve bir kısmı vadeli piyasaya özgü
likidasyon fitilleri: 19 Mayıs 2021'de SOL'un dakika dibi son fiyatta 34.00, **mark fiyatında** (borsalar arası endeks +
fonlama payı) 38.96. Binance stop emirlerini mark fiyatıyla da tetikleyebilir (`MARK_PRICE`); fitiller stopu vurmaz.
Evrenin tüm coinleri için 2020-2026 mark fiyatı 1 dk mumları indirildi (64 coin, kapsama %99.8) ve motor mark
tetiklemesiyle yeniden çalıştırıldı. Tetiklenen emir piyasa emri olduğu için dolum son işlem fiyatındandır; dakikanın
hangi anında olduğu bilinmediğinden dört varsayım denendi. Rapor 22 ayarı, 3 çekilişin ortancası, seçim / doğrulama:

| Zarar kes tetiklemesi | İşlem / yıl | Bileşiksiz | Bileşik | En büyük düşüş | Zarar kesle kapanan |
|---|---|---|---|---|---|
| Son fiyat (bugünkü; dolum stop fiyatından) | 1.801 / 944 | +%572 / +%325 | +%2.242 / +%875 | %77 / %71 | 811 işlem, ort. −%5.0 |
| Mark; dolum stop fiyatından (aynı iyimser varsayım) | 1.721 / 926 | +%833 / +%378 | +%2.883 / +%1.710 | %66 / %66 | 652 |
| Mark; dolum dakika kapanışından | 1.721 / 926 | +%695 / +%232 | +%2.504 / **eridi** | %74 / %100 | 652, ort. −%6.2 |
| Mark; dolum kapanış ile dip arası | 1.721 / 926 | +%638 / +%186 | +%2.204 / eridi | %84 / %100 | 652 |
| Mark; dolum dakikanın dibinden | 1.721 / 926 | +%577 / +%140 | +%1.764 / eridi | %91 / %100 | 652, ort. −%7.1 |
| Mark −%5 + son fiyatla emniyet stopu −%6 / −%8 / −%12 | 1.747-1.721 / 930-927 | +%597 / +%294 … +%632 / +%256 | +%2.244 / +%575 … +%2.295 / +%266 | %81-84 / %77-90 | - |
| Yalnız son fiyat, stop −%6 / −%7 / −%8 | 1.698-1.586 / 920-873 | +%590 / +%294 … +%614 / +%319 | +%2.205 / +%573 … +%2.408 / +%779 | %73-80 / %77-84 | - |

Mark tetiklemesi zarar kesle kapanan işlemlerin ~%20'sini (fitilde vurulup sonra dönenler) kurtarıyor; iyimser dolum
varsayımıyla kâr çok artıyor. Ama **gerçek, piyasa geneli çöküşlerde mark fiyatı geride kalıyor**: vadeli fiyat önden
düşerken endeks (spot) sonra geliyor, stop geç tetikleniyor ve dolum son fiyattan çok aşağıda oluyor. 10 Ekim 2025
21:18-21:20 UTC'de CRV, DOT, ADA, OP işlemleri −%18 ile −%35 arasında kapandı; gerçekçi her dolum varsayımında doğrulama
döneminde hesap eridi. Son fiyatla emniyet stopu eklemek (−%6-12) erimeyi önlüyor ama doğrulamada tabandan kötü; daha
geniş son fiyat stopu (−%6-8) seçimde iyi, doğrulamada kötü. **Sonuç: zarar kes son fiyatla tetiklenmeye devam eder.**
(Uyarı: tabanın kendi stop dolumu da iyimser; rapordaki "Kötümser stop dolumu" satırında 5x hesap erir. Bu risk iki
tetiklemede de var ve bu karşılaştırmayla çözülmüyor.)

#### Sakin günler için ayrı strateji var mı? (Kasım 2026)
Ana bot yalnızca çöküşlerde işlem açar; son ana çöküşten 24 saatten uzun süre geçmiş "sakin" zaman yıllara göre %62-83
(2026: %78). Bu sürede açılabilecek stratejiler botun kendi modül fonksiyonlarıyla ve **yalnızca sakin dönemde** (son 24
saatte evrenin hiçbir coininde 1 sa %6 / 4 sa %10 düşüş yok; nedensel) sınandı: Bollinger + RSI (2 / 2.5σ, RSI 25/75 ve
20/80, iki yön ve yalnız long), hacimli kırılım (3x / 5x hacim, 4 / 12 saat zirve), trend içi düzeltme (EMA200, RSI 25 /
20), pompa short (1 sa %3 / %4, 4 sa %6) ve ana kuralın küçük eşikli türevi "mini çöküş" (1 sa %2.5 / 3 / 4, 4 sa %5 / 7).
21 küme × 18 çıkış (Kâr Al 0.8 / 1.5 / 3, Zarar Kes 0.8 / 1.5 / 3, 60 / 240 dk) = 378 deneme; 3 yuva, her biri bakiyenin
1/3'ü × 3x, sabit boy; 1 dk çıkışlar, komisyon %0.045, kayma %0.02, giriş gecikmesi payı %0.05.

**Sonuç: 378 denemenin hiçbiri hem seçim hem doğrulama döneminde kârlı değil**; her kümenin en iyi çıkışı da 2026'da ve son
6 ayda zararda. Her kümenin en iyi çıkışı (doğrulama dönemine göre; yıllık getiri bileşiksiz, seçim / doğrulama):

| Strateji | En iyi çıkış | İşlem / yıl | İşlem başı net | Yıllık getiri | 2026 | Kârlı ay (doğrulama) |
|---|---|---|---|---|---|---|
| Mini çöküş 4 sa %7 (long) | KA 3, ZK 3, 60 dk | 81 | +%0.04 (seçim +%0.23, doğr. −%0.16) | +%17 / −%15 | −%23 | 15 / 36 |
| Mini çöküş 1 sa %4 (long) | KA 1.5, ZK 3, 60 dk | 254 | −%0.09 | −%21 / −%23 | −%22 | 13 / 36 |
| Mini çöküş 4 sa %5 (long) | KA 3, ZK 3, 240 dk | 365 | −%0.07 | −%17 / −%40 | −%84 | 15 / 36 |
| Mini çöküş 1 sa %3 (long) | KA 3, ZK 3, 60 dk | 732 | −%0.11 | −%77 / −%76 | −%99 | 15 / 36 |
| Düzeltme EMA200, RSI 20 | KA 0.8, ZK 3, 60 dk | 456 | −%0.18 | −%57 / −%108 | −%132 | 8 / 36 |
| Pompa short 1 sa %4 | KA 1.5, ZK 3, 240 dk | 758 | −%0.19 | −%153 / −%124 | −%134 | 9 / 36 |
| Bollinger 2.5σ RSI 20/80 (yalnız long) | KA 1.5, ZK 3, 60 dk | 691 | −%0.21 | −%126 / −%173 | −%286 | 6 / 36 |
| Hacimli kırılım 5x, 4 sa | KA 3, ZK 3, 240 dk | 2.062 | −%0.17 | −%347 / −%334 | −%285 | 6 / 36 |
| Bollinger 2σ RSI 25/75 (iki yön) | KA 1.5, ZK 3, 240 dk | 3.820 | −%0.19 | −%709 / −%753 | −%772 | 1 / 36 |

(−%100'ün altı: hesap o süre dolmadan erir.) Denetimler: sakinlik 6 saate indirildiğinde, başabaş kalkanı eklendiğinde ve
mini çöküş ana botun çıkışlarıyla (KA 6, ZK 5, başabaş 1.1 → 0.25, 45 dk) denendiğinde de hepsi zararda. **İdeal uygulamada**
(her emir maker komisyonuyla %0.018, kayma ve gecikme sıfır; gerçekte ulaşılamaz) Bollinger, kırılım, düzeltme ve pompa
short yine zararda (işlem başı −%0.01 ile −%0.10: brüt avantaj yok); yalnızca mini çöküş küçük bir artıya geçiyor (+%0.02 ile
+%0.06; yıllık +%11 ile +%39), bu da gerçekçi maliyetin (~%0.18) çok altında. Sakin piyasada fiyat hareketleri gürültü;
ana stratejinin kazancı likidasyon zincirlerinden geliyor ve sakin dönemde o yok. **Öneri: sakin günlerde işlem açmamak**
(sermaye korunur); bot çöküş geldiğinde zaten kendiliğinden girer.

#### Rapor 23 araştırması: kaldıraç 10x ve ölçülen giriş maliyetiyle yeniden sınanan ayarlar (Kasım 2026)
Taban: rapor 23 ayarı 5x'te (dakikalık tarama, dalga eşikleri kapalı, KA 6 piyasa, başabaş tabanı 0.25), giriş gecikmesi
payı canlı ölçümle %0.02. 3 çekilişin ortancası, seçim / doğrulama.

**1) Kaldıraç 10x önerilmez.** Kaldıraç işlem sayısını değiştirmez; yalnızca kazancı ve kaybı büyütür:

| Kaldıraç | Bileşik yıllık getiri | En büyük düşüş | Kayma 3 kat (bileşik) | Son 12 ay |
|---|---|---|---|---|
| 3x | +%1.936 / +%497 | %60 / %51 | +%834 / +%270 | +%71 |
| **5x** | +%2.470 / +%1.234 | %72 / %71 | +%1.672 / +%505 | +%116 |
| 7x | +%2.594 / +%2.480 | %87 / %84 | +%1.782 / +%614 | +%133 |
| 10x | +%2.560 / +%3.009 | **%96 / %96** | +%690 / +%370 | +%102 |

10x'te doğrulama döneminin bileşik getirisi büyüyor ama hesap iki dönemde de zirvesinin %96'sını kaybediyor, 3 kat
kaymada 5x'ten kötü. Rapor 23 (10x) bunu doğruluyor: 2021 başında başlayan hesap 23 Şubat'ta eriyor (yıllar kârlı 6/7;
5x'te 7/7), yıllık en büyük düşüşler %77-96, kayma 5 kat ve kötümser stop satırlarında hesap 13 Mart 2020'de eriyor,
son bakiye 5x'e göre yalnızca %18 fazla. 10x'te likidasyon fiyatı girişin %9.5 altında: zarar kes stopu çöküşte 4.5
puandan fazla kayarsa pozisyonun teminatının tamamı gider.

**2) Ucuzlayan girişle kıl payı elenen ayarlar yeniden denendi** (27 aday). Çoğu yine elendi: ek kapısı 5-8, ek başabaş
0.3-0.35, KA 4-5, zarar beklemesi 0-120 dk, 5-6 yuva, dalga eşikleri, 1 sa %5.5, +5 / +15 dk pencereleri işlem sayısını
%1-30 artırıyor ama doğrulama kârını ya da maliyete dayanıklılığı düşürüyor. Öne çıkan: **zarar kesi %5'ten %4.5-4.75'e
çekmek**. Altı tarama ızgarasında (1 dk, 2 dk × 2 faz, 3 dk × 3 faz), kaç ızgarada tabandan iyi (bileşiksiz seçim /
doğrulama, bileşik seçim / doğrulama, kayma 3 kat doğrulama, son 12 ay):

| Zarar kes | Bileşiksiz (1 dk ızgarası) | Bileşik (1 dk ızgarası) | İşlem / yıl (ızgaraların ortancası) | İyi ızgara |
|---|---|---|---|---|
| %5 (bugünkü) | +%615 / +%356 | +%2.470 / +%1.234 | 1.356 / 717 | - |
| %4.75 | +%639 / +%381 | +%2.489 / +%1.677 | 1.371 / 721 | 4/6, 6/6, 4/6, 6/6, 5/6, 3/6 |
| %4.5 | +%632 / +%382 | +%2.451 / +%1.728 | 1.383 / 729 | 3/6, 6/6, 2/6, 6/6, 5/6, 4/6 |
| %4.25 | +%616 / +%375 | +%2.397 / +%1.673 | 1.399 / 733 | 4/6, 5/6, 3/6, 5/6, 4/6, 5/6 |
| %4 | +%581 / +%348 | +%2.268 / +%1.281 | - | (1 dk ızgarasında kötü) |

%4.25-4.75 arası doğrulamada her ızgarada iyi, seçimde eşit ya da biraz iyi; işlem %1-3 artıyor. En tutarlısı %4.75
(seçimde 6 ızgaranın 4'ünde iyi, kalan ikisinde fark %0.5'ten az). Kazanç küçük ama komşu değerler aynı yönde. Zarar
kesle kapanan bir işlem, %4.75'e geldiğinde çoğunlukla %5'e de gidiyor; erken çıkmak kaybı küçültüp yuvayı da erken
boşaltıyor. Ayrıca 4 sa %9.5 eşiğiyle birleşimi (işlem +%4-6, doğrulamada en yüksek) seçimde 6 ızgaranın 5-6'sında kötü:
önerilmez. **Öneri: `STOP_LOSS_PCT=4.75`, `FUTURES_LEVERAGE=5`.** (Seçim yanlılığı uyarısı: ~1.500 deneme aynı veride.)

#### Rapor 24 araştırması: yeni tabanın (Zarar Kes %4.75) çevresi (Kasım 2026)
Taban: rapor 24 ayarı 5x'te (ZK 4.75, giriş payı %0.02, KA 6 piyasa, başabaş tabanı 0.25): yılda 1.875 / 963 işlem,
bileşiksiz +%639 / +%381, bileşik +%2.489 / +%1.677, düşüş %74 / %69. Rapor 24'te ZK 4.75 beklendiği gibi çıktı: işlem
9.932 → 10.065, çekiliş ortancası son bakiye 15.2 → 16.4 milyon USDT (10x). 30 komşu ayar (3 çekiliş):
- **Kâr Al limit emirle** (`FUTURES_TP_ORDER=limit`): +%648 / +%385, bileşik +%2.511 / +%1.735, 3 kat kaymada
  +%1.743 / +%691; 3 çekilişin 3'ünde her ölçüde iyi (önceki turda 6 ızgaranın 6'sında). İşlem sayısı aynı; kazanç
  yalnızca komisyondan (Kâr Al'la kapanan %6.5 işlemde %0.045 yerine %0.018, kaymasız).
- İşlem sayısını artıranlar yine iki dönemde birden iyi değil: başabaş tabanı 0.3 (işlem +%4 / +%2; seçimde kötü,
  doğrulamada iyi), ek başabaş 0.35 (+%6; bileşik getiri düşük), ek kapısı 8 (+%7 / +%1; nötr), KA 5 (+%2; kötü),
  zarar beklemesi yok (+%6 / +%15; doğrulamada kötü), 4 sa %9.5 (+%3; seçimde kötü).
- Nötr / tutarsız: ilk başabaş 1.0 / 1.25, zaman stopu 40 / 50, ek zaman stopu 30 / 40, dalgada ilk 50 / 70 dk, KA 7 / 8,
  yalnız çöküş %10 / %50, yeniden giriş ≥2 / ≥5. Ek boyu %12.5 (ilk pozisyon büyür) bileşiksizde iyi, son 12 ayda geride.

Sonuç: bu kural ailesinde işlem sayısı piyasadaki çöküş sayısıyla sınırlı; eklenen her işlem türü (daha düşük eşik, daha
geniş kapı, daha çok yuva, beklemesiz yeniden giriş) ortalamanın altında kalıyor. Canlı denetim: anlık taramanın sinyalli
taramaları da (4 yuva, ek kapısı 10 ayarında) sonradan doğrulanır ve sayılır (`tests/test_futures_snapshot_scan.py`).

#### 10x kaldıraç: tarihli derin analiz (Kasım 2026)
Rapor 24 ayarı (ZK 4.75, giriş payı %0.02), 28.99 USDT, aynı sinyal ve çıkışlar; yalnız kaldıraç değişir.

- **Her yıl 1 Ocak'ta başlayan hesabın yıl içindeki en büyük düşüşü** (5x / 10x): 2020 %55 / %82 (10 Mayıs), 2021 %67 /
  **%98.5** (23 Şubat: 67 → 1.01 USDT), 2022 %56 / %84 (8 Kasım), 2023 %67 / %92 (10 Haziran), 2024 %67 / %95 (12 Kasım),
  2025 %69 / %93 (10 Ekim), 2026 %64 / %90 (5 Haziran). 2026 yıl sonu: 5x +%41, 10x +%24. 2021'de 10x hesabın 1.01
  USDT'den dönebilmesi, Binance'in 5 USDT'lik en küçük emri 10x'te 1 USDT bakiyeyle de açılabildiği (1.01 × %63.3 × 10
  = 6.4 USDT) ve hemen ardından Mayıs 2021'in gelmesi sayesinde.
- **En kötü günler** (10x / 5x gün içi en dip): 11.01.2021 −%92 / −%63, 10.10.2025 −%93 / −%69, 19.05.2021 −%91 / −%63,
  23.02.2021 −%84 / −%46, 05.06.2026 −%82 / −%54, 10.05.2020 −%82 / −%52, 05.03.2024 −%81 / −%50.
- **Her ayın 1'inde başlayan 71 hesap, 12 ay içinde:** %80'i aşan düşüş 5x'te 0, 10x'te 71; %90'ı aşan 0 / 49; bakiye 5
  USDT'nin altına inen 0 / 21. 12 ay sonunda 10x'in 5x'ten az bakiyeyle bittiği başlangıç 14 / 71 (Ekim 2021-Kasım 2022
  ve Mart-Haziran 2024). Ortanca 12 ay getirisi +%2.482 / +%9.346.
- **Canlı botun kill-switch'i** (toplam zarar başlangıç sermayesinin %45'i; ayarlar.env'de %40) uygulanınca bot 12 ay
  içinde 3x'te 2, 5x'te 20, 10x'te **47** başlangıçta (ortanca 39. gün) durur; 1 Ocak başlangıçlı yıllarda 10x 2021 (4
  Ocak), 2023 (22 Mart), 2025 (3 Şubat), 2026 (5 Haziran) yıllarında durur, 5x 2023 ve 2026'da, 3x hiç. Rapordaki yıl
  tabloları kill-switch'i uygulamaz.
- **Zarar kes kayarsa:** 847 zarar kes işleminin 70'inde stop dakikasında fiyat girişin %9.5'ten fazla altına sarktı
  (10x'te stop o dibe kayarsa likidasyon), %19.5'ten fazla (5x likidasyonu) 7'sinde: 10.10.2025 (DOT −%37, CRV −%36),
  19.05.2021 (XLM −%25, BCH −%22), 05.03.2024 (TRB −%18), 03.01.2024 (STORJ −%17), 12.04.2024 (FIL −%16), 22.08.2026 (WLD
  −%16), 07.09.2021 (ETC −%16).
- **Stres:** kayma %0.08'de 10x hesap 23.02.2021'de, %0.10'da 01.02.2021'de erir; 5x %0.10'da da ayakta. Kötümser stop
  dolumunda 10x 12.03.2020'de, 5x 20.05.2021'de erir; 3x ayakta (15 USDT).

Sonuç: 10x backtestin bileşik getirisini büyütür ama yıl içinde %82-98.5 düşüşleri, kill-switch'le kalıcı durmaları ve
küçük uygulama sürtünmelerinde erimeyi neredeyse kesinleştirir. Öneri 5x (daha güvenlisi 3x).

#### Düşüşte küçültme: 10x'te hesabın hızla sıfırlanmasını önlemek (Kasım 2026)
Rapor 24 ayarı (10x, ZK 4.75, giriş payı %0.02), 28.99 USDT, aynı sinyal ve çıkışlar; 26 yöntem tek koşuda. Her ayın
1'inde başlayan 71 hesabın ilk 12 ayı (365 gün; önceki bölümdeki +%9.346 360. günde ölçülmüştü) ve tek hesabın seçim
(2020-01 → 2023-10) / doğrulama (2023-11 → 2026-11) dönemlerindeki yıllık bileşik getirisi. Sıra ortanca 12 ay getirisine
göre; ⚠️ = en az bir hesapta %90'ı aşan düşüş ya da kayma 4 katında erime. Sütunlardaki sayılar 71 hesaptan kaçında
yaşandığı.

| # | Seçenek | Ortanca 12 ay | Yıllık (seçim / doğr.) | %90+ düşüş | 5 USDT altı | Kill-switch | 12 ay sonunda zararda | En kötü yıl içi düşüş | Kayma ×4 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | ⚠️ 10x (eski ayar) | +%10.271 | +%2.815 / +%4.029 | 49 | 21 | 47 | 3 | %98 (2021) | eridi 23.02.2021 |
| 2 | **zirveden %30 düşünce %60 boy** | +%9.976 | +%2.644 / +%4.012 | 0 | 0 | 34 | 6 | %85 (2021) | 3,5 milyon |
| 3 | ⚠️ en fazla 2 pozisyon | +%9.004 | +%2.315 / +%3.710 | 66 | 32 | 54 | 12 | %99 (2020) | eridi 13.03.2020 |
| 4 | zirveden %30 düşünce yarı boy | +%7.638 | +%2.615 / +%4.027 | 0 | 0 | 32 | 6 | %80 (2021) | 3,4 milyon |
| 5 | zirveden %35 düşünce yarı boy | +%7.325 | +%2.635 / +%3.900 | 0 | 0 | 33 | 4 | %82 (2021) | 908.358 |
| 6 | teminat %75 (`FUTURES_MARGIN_USAGE_PCT=71`) | +%6.954 | +%2.742 / +%3.800 | 0 | 2 | 38 | 3 | %88 (2021) | 3,1 milyon |
| 7 | ⚠️ zarar kes %3.5 | +%6.536 | +%2.679 / +%3.932 | 22 | 11 | 50 | 12 | %93 (2021) | 5.558 |
| 8 | zirveden %25 düşünce yarı boy | +%5.460 | +%2.633 / +%3.673 | 0 | 0 | 35 | 5 | %78 (2021) | 1,5 milyon |
| 9 | ⚠️ ek pozisyon boyu %8 | +%5.384 | +%2.827 / +%3.724 | 50 | 29 | 46 | 8 | %99 (2021) | eridi 22.02.2021 |
| 10 | %50'de yarı, %75'te çeyrek boy | +%4.897 | +%2.640 / +%3.506 | 0 | 0 | 39 | 8 | %85 (2021) | 712.871 |
| 11 | %30'da yarı, %60'ta çeyrek boy | +%4.814 | +%2.624 / +%3.357 | 0 | 0 | 29 | 5 | %75 (2021) | 260.236 |
| 12 | zirveden %20 düşünce yarı boy | +%4.652 | +%2.623 / +%2.946 | 0 | 0 | 34 | 4 | %78 (2025) | 3,4 milyon |
| 13 | zirveden %30 düşünce %40 boy | +%4.435 | +%2.340 / +%3.657 | 0 | 0 | 30 | 6 | %77 (2021) | 2,8 milyon |
| 14 | ⚠️ bakiye 3 katına çıkınca kârın yarısı kenara | +%4.124 | +%2.454 / +%1.885 | 52 | 28 | 39 | 3 | %98 (2021) | eridi 23.02.2021 |
| 15 | ⚠️ zarar kes %4 | +%4.044 | +%2.672 / +%3.608 | 39 | 15 | 49 | 8 | %94 (2021) | 1.141 |
| 16 | teminat %60 (`FUTURES_MARGIN_USAGE_PCT=57`) | +%4.011 | +%2.672 / +%3.048 | 0 | 0 | 32 | 3 | %76 (2021) | 3,8 milyon |
| 17 | 7x + zirveden %30 düşünce yarı boy | +%3.993 | +%2.402 / +%2.928 | 0 | 0 | 14 | 3 | %68 (2021) | 2,2 milyon |
| 18 | zirveden %40 düşünce yarı boy | +%3.939 | +%2.658 / +%3.609 | 0 | 0 | 37 | 4 | %82 (2021) | 1,9 milyon |
| 19 | ⚠️ bakiye 2 katına çıkınca kârın yarısı kenara | +%3.290 | +%2.364 / +%1.497 | 52 | 28 | 32 | 3 | %98 (2021) | eridi 01.02.2021 |
| 20 | ⚠️ günlük zarar %50'de o gün dur | +%2.646 | +%2.151 / +%1.666 | 34 | 13 | 39 | 9 | %95 (2021) | 55 |
| 21 | 5x (kıyas) | +%2.482 | +%2.620 / +%1.939 | 0 | 0 | 20 | 2 | %69 (2025) | 3,5 milyon |
| 22 | %30'da yarı boy + 2 katında kârın yarısı kenara | +%2.480 | +%1.964 / +%1.398 | 0 | 0 | 30 | 5 | %83 (2021) | 122.454 |
| 23 | ⚠️ günlük zarar %30'da o gün dur | +%1.747 | +%741 / +%2.312 | 11 | 2 | 32 | 4 | %93 (2020) | eridi 24.05.2021 |
| 24 | ⚠️ zirveden %50 düşünce 24 saat mola | +%1.241 | +%2.120 / +%861 | 31 | 11 | 34 | 7 | %96 (2021) | 173 |
| 25 | ⚠️ 3 zarar kes üst üste → 24 saat mola | +%676 | +%1.539 / +%322 | 38 | 15 | 42 | 16 | %95 (2021) | 8 |
| 26 | ⚠️ 2 zarar kes üst üste → 6 saat mola | +%574 | +%492 / +%664 | 33 | 24 | 40 | 8 | %99 (2021) | eridi 20.05.2021 |

Kayma ×4 sütunu tek hesabın 2020'den bugüne son bakiyesi (USDT). "Kârın yarısı kenara" satırlarında getiri kenara alınan
parayla birlikte. Teminatı yarıya indirmek 5x ile birebir aynı sonucu verdi.

- **Eklenen kural (2. sıra): `FUTURES_DD_SCALE_PCT=30`, `FUTURES_DD_SCALE_SIZE_PCT=60`** (varsayılan kapalı; Telegram →
  🧯 Risk sigortaları → 📉 Zirve −%30, 📏 Boy %60). Botun sermayesi (başlangıç + gerçekleşen K/Z) ulaştığı en yüksek
  seviyenin %30 ya da daha fazla altındayken yeni pozisyonların teminatı %60'a iner; sermaye eşiğin üstüne dönünce tam
  boy. Kaldıraç, zarar kes ve diğer çıkışlar değişmez. Eski ayarın kârının %97'sini koruyor, doğrulama döneminde
  neredeyse aynı (+%4.012 / +%4.029); 71 hesabın hiçbirinde %90'ı aşan düşüş ya da 5 USDT altı yok, kayma 4 katında hesap
  ayakta. Bedeli: 12 ay sonunda zararda biten hesap 3 → 6, seçim döneminde yıllık +%2.815 → +%2.644. Tek hesapta
  (2020 → bugün) 10.053 işlemin 2.461'i küçük boyla açıldı.
- **Zirve:** yalnızca kapanan işlemlerle güncellenir (açık pozisyonun anlık K/Z'si sayılmaz), durum dosyasında saklanır
  (yeniden başlatmada kalır) ve ilk kurulumda o anki sermayeyle başlar (kurulumdan önceki zirve bilinmez). `/sermayeekle`
  ile eklenen para zirveye de eklenir: yatırılan para düşüşü gizlemez. Risk sigortaları sayfası kayıtlı zirveyi, şu anki
  düşüşü ve sıradaki pozisyonun boyunu gösterir; pozisyon mesajında "Düşüşte küçültme" notu çıkar.
- **Backtest aynı kuralı kullanır** (`simulate` / `simulate_slots`): rapor başlığında "📉 Düşüşte küçültme" satırı ve A'da
  küçük boyla açılan işlem sayısı. Sabit tutarlı C senaryosunda uygulanmaz. Küçültülmüş boy bile Binance'in en küçük
  emrinin (5 USDT) altına inerse hesap erimiş sayılır (bakiye artık büyüyemez). Depodaki motor araştırmanın sonuçlarını
  birebir verdi (ortanca 12 ay, iki dönemin yıllık getirisi, 71 hesabın sayıları, kayma ×4).
- **Okurken dikkat:** ortanca 12 ay getirisi gürültülü bir ölçü (komşular: %35'te yarı boy +%7.325, %40'ta +%3.939);
  2. ile 4. sıra arasındaki fark kesin değil ve 26 seçeneğin en iyisini aynı geçmişte seçmek sonucu olduğundan iyi
  gösterir. Sağlam olan: düşüşte küçültmenin denenen bütün türleri (eşik %20-40, boy %40-60) %90'ı aşan düşüşü ve 5 USDT
  altını sıfırladı, kayma 4 katında ayakta kaldı.
- **Sınırlar:** zarar kes çöküşte fitilin ortasından dolarsa (kötümser stop) hepsi eriyor (küçültme açıkken hesap
  13.03.2020'de 1-2 USDT'ye iniyor, ayakta kalan yalnızca 3x ve altı). Kill-switch (`MAX_TOTAL_LOSS_PCT`) 71 hesabın
  34'ünde ilk 12 ayda botu durduruyor (eski ayarda 47); bot durursa backtestteki toparlanma yaşanmaz.
- **İşe yaramayanlar:** günlük zarar limiti, zarar serisi molası ve zirveden düşüşte mola getiriyi çok düşürüp büyük
  düşüşleri önlemedi; kâr çekme kenara alınan parayı korur ama bottaki bakiye yine %90'ın üstünde düşer; en fazla 2
  pozisyon ve küçük ek pozisyonlar riski artırdı.

#### Likidite tavanı: ölçülen emir defteri derinliğiyle kapasite (Kasım 2026)
Backtest, bileşik büyümeyi pozisyon başına sabit 1.000.000 USDT tavanla sınırlar ve kaymayı pozisyon büyüklüğünden
bağımsız (%0.02) sayar. Gerçekte büyük bir piyasa emri emir defterini tüketir. Bu bölüm, rapor 6 ayarıyla (10x, ZK
%4.75, düşüşte küçültme 30 / 60) 2023-2026 işlemlerinde bunun etkisini ölçülen veriyle sınar.

- **Veri:** Binance'in herkese açık arşivindeki emir defteri derinliği (bookDepth; ~30 sn'de bir, fiyatın ±%1 … ±%5
  içindeki toplam emir tutarı, 2023-01-02'den beri), sinyal olan 1.477 coin-gün.
- **Kayma modeli:** piyasa emri, defterdeki emirleri sırayla tüketir. Emirler %0 → %1 arasında düzgün dağılmış, sonraki
  seviyeler arasında doğrusal kabul edilir; %5'in ötesine taşan kısım %5'ten dolar. Giriş (satış emirleri) ve çıkış
  (alış emirleri) ayrı ölçülür; anlık görüntülerin ±2 dk ortancası alınır. Boy ve öncelik kararları yalnızca girişten
  önceki 2 dk'nın defteriyle verilir (sızıntı yok). Modelin belirsizliği için kayma ×0.5 ve ×2 ile de denendi.
- **Girişteki derinlik** (fiyatın %1 yukarısına kadar satış emirleri): ortanca 694 bin USDT, işlemlerin %25'inde 287
  binin, %10'unda 108 binin altında. ETH ~20 milyon, SOL ~7 milyon, XRP / DOGE ~5 milyon; çoğu altcoin 0.1-1 milyon.
- **Stratejinin işlem başı neti** küçük boyda +%0.27. Her işlem sabit büyüklükte açılsaydı: 10 bin USDT'de +%0.07,
  25 binde başa baş, 50 binde zarar. Kapasite sorunu "birkaç milyon dolarda" değil, pozisyon onlarca bin USDT'yi
  geçince başlıyor.
- **Şimdiki boyutlama** (bakiyenin %95'i, 10x, tavan 1 milyon) ölçülen kaymayla ölçeklenmiyor: 1.000 USDT'den
  başlayan hesap 2023-2026'yı 1.768 USDT ile bitiriyor, 1 milyon USDT'lik hesap ~4 bin USDT'ye iniyor. Kaymanın %38'i tek
  günde (10 Ekim 2025 çöküşü; CRV'de alış tarafı %5 içinde boştu), kalanı sığ coinlerde (REEF, TRB, STORJ). Kayma
  modelin yarısı olsa bile hesap 20-40 bin USDT'de takılıyor.

Çözüm adayları (2023-01-02 → 2026-11-11, ölçülen kaymayla; son bakiye, USDT):

| Boyutlama | 28,99'dan | 10 bin'den | 1 milyondan: kâr | 1 milyon: yıllık kâr (2023 / 24 / 25 / 26) | 1 milyon: düşüş | Kayma ×2'de 1 milyondan kâr |
|---|---|---|---|---|---|---|
| Şimdiki backtest (1 milyon tavan, kaymasız; gerçekçi değil) | 2,13 milyon | 5,83 milyon | +8,98 milyon | +1,61 / +2,58 / +3,79 / +0,99 milyon | %31 | — |
| Şimdiki boyutlama, ölçülen kaymayla | 1.612 | 1.968 | −996 bin (4.200 kaldı) | −952 / −24 / −21 / +1 bin | %100 | −1 milyon (45 kaldı) |
| Küçük tarafın %10'u (öncelik yok) | 77 bin | 135 bin | +612 bin | +34 / +155 / +373 / +51 bin | %17 | — |
| **Küçük tarafın %10'u + kapasite önceliği** | 216 bin | 881 bin | +1,06 milyon | +91 / +300 / +427 / +241 bin | %22 | +457 bin |
| Küçük tarafın %7,5'i + kapasite önceliği | 186 bin | 787 bin | +974 bin | +74 / +283 / +391 / +226 bin | %18 | +571 bin |
| Getiriye göre en iyi boy + kapasite önceliği | 203 bin | 880 bin | +1,14 milyon | +119 / +307 / +450 / +267 bin | %30 | +155 bin |
| %10 + öncelik, 3x kaldıraç | 6 bin | 256 bin | +1,06 milyon | +106 / +228 / +512 / +215 bin | %13 | — |

- **"Küçük tarafın %X'i":** pozisyon tutarı, girişten önceki 2 dk'da fiyatın ±%1 içindeki alış ve satış emirlerinden
  küçük olanın %X'iyle sınırlı. **Kapasite önceliği:** aynı anda birden çok coin sinyal verdiğinde, pozisyon bu sınıra
  takılıyorsa sıra kapasitesi büyük olan coine geçer; takılmıyorsa eski sıra (puan) korunur.
- Komşu oranlar tutarlı: %5-12,5 her kayma varsayımında kârlı; %15-20 kötümser kaymada bozuluyor. Doğrulama döneminde
  (2023-11 →) 1 milyondan %10 + öncelik +1,06 milyon (düşüş %21).
- **8 ya da 12 pozisyon** (ek pozisyon ≥5 coin) kârı artırmadı: sermayeyi bölüp sığ coinlere işlem ekliyor.
- **Tavan:** bu coin evreni ve stratejiyle kapasite ~250-300 bin USDT/yıl. 1 milyon ile 10 milyon USDT'lik hesap aynı
  kârı yapıyor (+1,06 milyon). Bu düzeyin üstündeki sermaye kâr getirmez (çekilebilir ya da başka yerde kullanılabilir).
  Bu noktada kaldıraç 3x'e indirilirse kâr aynı kalır, düşüş %22'den %13'e iner.
- Sınanamayanlar: emri saniyelere bölmek (tik verisi yok), büyük boyda limit (maker) giriş (Faz 4'te dolmayan emirler en
  kârlı işlemlerdi), evrene daha derin coinler eklemek (veri gerekir).
- **Botta (Kasım 2026):** `FUTURES_DEPTH_CAP_PCT` (varsayılan 0 = kapalı; ilk önerilen 10, rapor 28'de 12.5, rapor
  42'de 20; Telegram → 🧯 Risk sigortaları → 🧱 Defter %20). Canlı bot, pozisyon 1.000 USDT'yi geçecekse girişten hemen
  önce emir defterini okur (500 seviye, ~0.1 sn) ve tutarı ±%1 içindeki küçük tarafın bu yüzdesiyle sınırlar. Aynı taramada birden çok sinyal varsa ve sıradaki pozisyon
  sınıra takılıyorsa kapasitesi büyük olan coini seçer. Defter okunamazsa sınır uygulanmaz (eski davranış). Hesap
  küçükken hiçbir şey değişmez: sınır tipik olarak 10-70 bin USDT'lik pozisyonda başlar.
- **Tam rapor** (2020-2026, rapor 6 ayarı, 2023 öncesinde derinlik hacimden tahmin): kayma hesaba katılınca 28,99 USDT
  17,5 milyon değil 4.281 USDT'de bitiyor (A'da toplam kayma 3,67 milyon USDT, en büyük düşüş %99,9). Derinliğe göre boy
  %10 + kapasite önceliğiyle ~1,9 milyon USDT (+%6,6 milyon, 7/7 kârlı yıl). Şimdiki boyutlamada kayma hesaba katılınca
  en iyi kaldıraç 2x (A +%220 bin, en büyük düşüş %70); 10x +%14.669. Rapor (1 dk tarama, 68 tek kural satırı) ilk
  seferde derinlik dosyalarıyla ~12,5 dk sürdü (1.603 coin-gün, ~1,5 dk indirme, önbellek ~170 MB).
- **Backtestte:** `FUTURES_BACKTEST_DEPTH=true` (varsayılan; Telegram → 📚 Backtestte emir defteri kayması) büyük
  pozisyonların kaymasını hesaba katar. 2023'ten itibaren Binance'in ölçülen derinliğini kullanır (günlük bookDepth
  dosyaları, sinyal günleri için; ilk çalıştırmada ~1 GB indirilir, sonra `data/futures_cache/<COİN>/bookDepth`
  önbelleğinden okunur). 2023 öncesinde ve eksik günlerde derinlik coinin 7 günlük ortalama günlük hacminden tahmin
  edilir (yıllara göre ölçülen derinlik / hacim oranları, %1..5 ortanca şekli). Derinliğe göre boy açıkken aynı kural
  ve kapasite önceliği backtestte de uygulanır. Rapor başlığında 📚 (toplam kayma) ve 📏 (sınıra takılan işlem) satırları
  çıkar. "Tek kural değişince" bölümünde derinliğe göre boyun %10 / %15 / %20 / %25 çevresi (kapalıysa %20 + kapasite
  önceliği) vardır.

#### Gerçekçi modelde kaldıraç: düşüşü azaltıp kârı korumak (rapor 10, Kasım 2026)
Rapor 10 ayarı (başabaş tabanı +%0.15, derinliğe göre boy %10, düşüşte küçültme 30 / 60, emir defteri kayması açık,
kill-switch %60), 2020-2026. Raporun A sütunu kill-switch'i uygulamaz; aşağıda kill-switch botu gerçekten durdurur.

| Kaldıraç | 4.000 USDT'den A (kill-switch'le) | A'da en büyük düşüş | 71 başlangıç, 12 ay sonra ortanca | Zararda biten başlangıç | 28,99 USDT'den ortanca (zararda) |
|---|---|---|---|---|---|
| 10x | 1.569 (12.03.2020'de durur; durmasa 4,08 milyon) | %75 | +%420 | 23 | +%643 (24) |
| 8x | 2,68 milyon | %76 | +%679 | 14 | +%1.092 (18) |
| **6x** | **3,39 milyon** | %66 | **+%823** | 5 | +%1.035 (9) |
| **5x** | 2,97 milyon | %58 | +%660 | 4 | **+%1.043** (5) |
| 4x | 3,04 milyon | %46 | +%558 | 3 | +%695 (4) |
| 3x | 2,39 milyon | %46 | +%343 | 2 | +%441 (3) |

- Kayma ve derinlik sınırı hesaba katılınca, kaldıraç 5-6x'in üstünde kârı artırmıyor. Yalnızca düşüşü ve kill-switch
  riskini artırıyor. 10x'te A'nın 4,08 milyonu gerçekleşmez: bot 12 Mart 2020'de durur. 71 başlangıcın 23'ünde de
  durur. Öneri 5-6x: 10x'e göre hem daha çok gerçekleşebilir kâr hem daha az düşüş.
- Başabaş tabanı +%0.15, +%0.25'ten iyi çıktı (6x: 3,39 / 2,84 milyon; 4x: 3,04 / 1,96 milyon; 4.000 USDT).
- Eski hesap (kayma ve derinlik sınırı yok) aynı ayarla 24,2 milyon gösteriyordu: ulaşılamaz bir rakam.
- Raporun kaldıraç tablosu artık kill-switch'in A'yı hangi gün durduracağını ("kill-switch yok" ya da tarih) gösterir.

#### Rapor 11: kârı artıran birleşim (4.000 USDT, 5x, Kasım 2026)
Rapor 11 ayarı: 5x, Faz 9, başabaş tabanı +%0.15, derinliğe göre boy %10, düşüşte küçültme 30 / 60, emir defteri kayması
açık. Raporun tek kural tablosunda şans payını aşan tek iyileşme "ek pozisyon zaman stopu 45 dk" (▲) idi; öteki artılar
çekiliş aralığındaydı. Tek tek iyi görünen ayarlar birleşince toplanmayabilir, bu yüzden birleşimler ayrıca ölçüldü.
Ölçüm: mum içi başabaşın 10 çekilişinin ortancası; seçim 2020-01 → 2023-10, doğrulama 2023-11 → 2026-11; her ayın 1'inde
başlayan 71 hesapta kill-switch uygulanır.

| Ayar | A son bakiye | A düşüş | Yıllık seçim / doğrulama | Doğrulamada kayma ×3 | Son 12 ay | 71 hesap, 12 ay sonra ortanca (zararda) | Şimdikinden iyi çekiliş (seçim / doğr. / 71 hesap) |
|---|---|---|---|---|---|---|---|
| Şimdiki (rapor 11) | 2,76 milyon | %56 | +%363 / +%214 | +%82 | +%172 | +%524 (3) | — |
| Ek pozisyon 45 dk + küçültme boyu %75 | 2,98 milyon | %57 | +%380 / +%286 | +%88 | +%240 | +%670 (2) | 8 / 10 / 10 |
| **+ Kâr Al limit (önerilen)** | 2,95 milyon | %56 | +%381 / +%298 | +%98 | +%267 | +%714 (2) | 8 / 9 / 10 |
| + küçültme eşiği %40 | 3,14 milyon | %58 | +%391 / +%313 | +%104 | +%239 | +%760 (2) | 10 / 10 / 10 |
| Ek pozisyon 45 dk + Kâr Al limit + küçültme boyu %90 (neredeyse kapalı) | 3,33 milyon | %58 | +%401 / +%338 | +%116 | +%270 | +%738 (3) | 10 / 10 / 10 |

- Önerilen birleşim: `FUTURES_EXTRA_HOLD_MINUTES=45`, `FUTURES_DD_SCALE_SIZE_PCT=75`, `FUTURES_TP_ORDER=limit`. Düşüş
  aynı, her ölçü iyi. Stres testleri 3 çekilişin ortancası. Tüm dönemde kayma ×3: 733 bin → 1,51 milyon. Komisyon ×2:
  1,20 → 1,47 milyon. B'de her yıl şimdikinden iyi (2023: +%96 → +%184; 2026: +%72 → +%172). Kötümser stop dolumunda
  (fitilin yarısı) şimdiki ayar da birleşimler de eriyor; bu risk değişmiyor.
- Eşik %40 biraz daha kâr verir; düşüş yaklaşık 2 puan artar, son 12 ay biraz düşük. Küçültme boyu %90 maliyete
  dayanıksız: kayma ×3'te 956 bin (düşüş %80), komisyon ×2'de 810 bin. 71 hesabın biri de yarıdan fazlasını kaybetti.
- Komşular tutarlı (birleşim içinde, 5 çekiliş): ek pozisyon 40 / 55 dk ve küçültme eşiği 35 / 45 / 50 de şimdikinden
  iyi.
- Kâr Al limit'in katkısı küçük. Modelin bu varsayımı iyimser: hedefe değen fiyat doldu sayılır.
- Denenip eklenmeyenler (5 çekiliş; şimdiki: +%368 / +%234, son 12 ay +%168, 71 hesap +%561):
  - Zaman stopu 60 / 120 dk: son 12 ay kötü.
  - Zarar Kes %5.25: doğrulamada +%153.
  - Kâr Al %7, ek pozisyon boyu %25: 71 hesapta kötü (+%551 / +%517).
  - Zarar sonrası 8 saat bekleme: son 12 ay +%92, 71 hesap +%515.
  - Yeniden giriş ≥5 ve derinlik %7.5: son 12 ay +%68 / +%115.
  - En fazla 3 / 2 pozisyon: düşüş %63 / %68.
  - 6x: düşüş %62; 71 hesabın 3'ü yarıdan fazlasını kaybetti.
  - Düşüşte küçültme tamamen kapalı: düşüş %64; 71 hesabın 6'sı yarıdan fazlasını kaybetti.

#### Rapor 12: düşüşü artırmadan kâr (4.000 USDT, 5x, Kasım 2026)
Rapor 12 ayarı: rapor 11 + ek pozisyon 45 dk, Kâr Al limit, düşüşte küçültme 40 / 75. Raporun tek kural tablosunda şans
payını aşan iyileşme yoktu. 38 komşu ayar 5 çekilişle ölçüldü; hiçbiri düşüşü artırmadan kârı her ölçüde artırmadı.
Sonra düşüşün kaynağına bakıldı. Aşağıda ilk pozisyonların (hiç pozisyon yokken açılan, bakiyenin %63'ü × 5x) işlem
başı neti girişteki genişliğe göre verilmiştir (sabit tutar, 3 çekiliş):

| İlk pozisyon açılırken düşen coin | Seçim (2020-01 → 2023-10) | Doğrulama (2023-11 → 2026-11) |
|---|---|---|
| 0-1 (yalnız çöküş, %25 boy) | −%0.03 | +%0.08 |
| 2-4 (tam boy) | +%0.24 | +%0.18 |
| 5-7 | +%0.44 | +%0.65 |
| 8+ | +%0.63 | +%0.62 |

2-4 coin düşerken açılan ilk pozisyonlar tam boyla açılıp riskin büyüğünü taşıyor ama az kazandırıyor; iki dönemde de
aynı tablo var. Mevcut ayarlarla çözüm: `FUTURES_ISOLATED_BREADTH=5` ve `FUTURES_ISOLATED_SIZE_PCT=50`. Böylece 5'ten az
coin düşerken açılan ilk pozisyon yarım boyda açılır. Sonuçlar 10 çekilişin ortancası:

| Ayar | A son bakiye | A düşüş | Yıllık seçim / doğrulama | Doğrulamada kayma ×3 | Son 12 ay | 71 hesap: 12 ay ortanca | 71 hesap: %60'ı aşan düşüş | Şimdikinden iyi çekiliş (seçim / doğr. / 71 hesap) |
|---|---|---|---|---|---|---|---|---|
| Şimdiki (rapor 12) | 3,14 milyon | %57.7 | +%391 / +%313 | +%104 | +%239 | +%760 | 16 | — |
| **<5 coin, %50 (önerilen)** | 3,31 milyon | %55.7 | +%396 / +%352 | +%137 | +%252 | +%827 | 10 | 9 / 9 / 9 |
| <5 coin, %40 | 2,96 milyon | %56.1 | +%374 / +%330 | +%138 | +%250 | +%835 | 10 | 7 / 7 / 7 |
| <5 coin, %60 | 3,18 milyon | %55.6 | +%391 / +%341 | +%132 | +%228 | +%785 | 12 | 5 / 7 / 6 |

- Komşular (5 çekiliş): <4 coin %40 seçimde kötü (+%389 / şimdiki +%416). <6 coin %40'ta kâr şimdikiyle aynı, düşüş
  %49. Eşik 5 en iyisi; düşüş 4-6 arasında tutarlı biçimde azalıyor.
- Stres (10 çekiliş): kayma ×2: 2,41 → 2,54 milyon. Kayma ×3: 1,45 → 1,52 milyon. Komisyon ×2: 1,47 → 1,52 milyon.
  Kill-switch hiçbir çekilişte durdurmadı. Kötümser stop dolumunda ikisi de eriyor.
- B (her yıl 1 Ocak'tan, 10 çekiliş): getiri 4 yılda yüksek, 3 yılda düşük (2020 −%3, 2021 −%19, 2026 +%169 → +%121).
  Yıl içi düşüş 6 yılda aynı ya da düşük (2026: %46 → %39), 2021'de yüksek (%60 → %65).
- Denenip elenenler:
  - Açılan düşüş payını 6x ile kâra çevirmek: A düşüşü %52-60 kalıyor ama 71 hesapta %60'ı aşan düşüş 16 → 33-34.
  - Dalgada yeniden girişleri büyütmek (×1.5 / ×2): işlem başı en kârlı grup bunlar ama aynı dalgada toplanıyorlar;
    düşüş %70-75.
  - 5+ coinde ilk pozisyonu büyütmek (×1.15 / ×1.3): düşüş %59-63.
  - Kısa hafızalı düşüşte küçültme (1-7 günlük zirve): kâr %10-20 düşük.
  - Önerilenle birlikte küçültme boyu %85: 71 hesap +%889 ama kayma ×3'te düşüş %79.
  - Tekil ayarlar: başabaş tabanı 0.05-0.20, başabaş tetiği 1.0 / 1.2, ek başabaş 0.35 / 0.5, zaman stopları, Kâr Al
    5.5-7, Zarar Kes 4.5 / 5, ek kapısı 9-12, yeniden giriş 2 / 4, ek boyu, 5 pozisyon, derinlik 7.5 / 12.5, küçültme eşiği
    ve boyu, zarar sonrası bekleme 2-8 saat. Hiçbiri iki dönemde, 71 hesapta ve düşüşte birlikte iyi değil.
- Rapor artık "İlk pozisyonlar genişliğe göre" satırını ve "Yalnız çöküş eşiği <N coin" tek kural satırlarını gösterir.

#### Rapor 13: kâr araması (4.000 USDT, Kasım 2026)
Rapor 13 ayarı: rapor 12 + yalnız çöküş <5 coin %50. Raporun kaldıraç tablosunda 6x'in düşüşü %48'e inmiş görünüyordu
(eskiden %66). Rapor ayrıca 0-1 coin düşerken açılan ilk pozisyonların işlem başı ~%0 getirdiğini gösteriyordu. Bu iki
fikir 10 çekilişle ölçüldü:

| Ayar | A son bakiye | A düşüş | Yıllık seçim / doğrulama | Son 12 ay | 71 hesap: 12 ay ortanca | 71 hesap: %60'ı aşan düşüş | 71 hesap: kill-switch |
|---|---|---|---|---|---|---|---|
| Şimdiki (rapor 13, 5x) | 3,31 milyon | %55.7 | +%396 / +%352 | +%252 | +%827 | 10 | 0 |
| 6x | 3,30 milyon | %58.5 | +%395 / +%382 | +%200 | +%1.016 | 35 | 5 |
| 7x | 3,28 milyon | %68.4 | +%406 / +%393 | +%296 | +%984 | 54 | 8 |
| İki kademe (0-1 coin %25, 2-4 coin %50) | 3,34 milyon | %48.6 | +%402 / +%335 | +%244 | +%805 | 10 | 1 |
| İki kademe + 6x | 3,61 milyon | %52.0 | +%417 / +%386 | +%276 | +%962 | 30 | 6 |
| 6x + düşüşte küçültme 30 / 60 | 2,89 milyon | %59.3 | +%367 / +%356 | +%174 | +%777 | 14 | 2 |

- Daha çok kâr yalnızca daha büyük pozisyonla geliyor. 6x, 71 hesabın 12 ay ortancasını %16-23 artırıyor. Bedeli: %60'ı
  aşan düşüş yaşayan hesap 10'dan 30-35'e, kill-switch'in botu durdurduğu hesap 0'dan 5-6'ya çıkıyor. A'nın tek yoldaki
  düşüşü (%52-58) bu riski göstermiyor; 71 hesaba bakmak gerekiyor.
- İki kademeli boy A'nın düşüşünü %56'dan %49'a indiriyor ama kârı artırmıyor. Düşüşte küçültmeyle 6x'i dengelemek
  kârı geri alıyor.
- Önceki turlarda evren (15-30 coin), çöküş eşikleri, kısa pencereler, çıkışlar ve boy ayarları da denendi; düşüşü
  artırmadan kâr artıran bir ayar kalmadı. Şimdiki ayar kâr ile düşüş arasındaki en iyi dengede.

#### Backtest ne kadar gerçekçi? Stop dolumunun saniyelik ölçümü (Kasım 2026)
Backtest en kötü durumu değil, en olası sonucu hedefler. En kötü durumlar ayrı stres satırlarında: kayma 2 / 3 / 5 kat,
komisyon 2 kat, kötümser stop dolumu. Saniyelik veriyle ölçülüp motora eklenenler:

- **Giriş:** Mum kapanışından sonraki fiyat artışı sayılıyor. Anlık taramada pay %0.02 kayma üstüne; canlıda ölçülen
  dolum kapanışa göre +%0.022 (kayma dahil). Backtest +%0.04 saydığı için girişte biraz kötümser.
- **Başabaş:** Tetiğin görüldüğü dakikada fiyatın tabana dönme olasılığı.
- **Emir defteri:** Büyük pozisyonun defteri tüketmesi (ölçülen derinlik) ve derinliğe göre boy.
- **Stop dolumu (yeni).** Canlıda zarar kes ve başabaş stopu Binance'te STOP_MARKET emri olarak bekler. Rapor 13
  ayarının 300 coin-günlük saniyelik verideki çıkışları oynatıldı (179 zarar kes, ~1.010 başabaş). Emrin dolumuna en
  yakın ölçüler: stopu tetikleyen işlemden hemen sonraki işlem ve sonraki 50 ms'nin ortancası. Bunlar %0.02 kaymanın
  üstüne başabaşta +%0.015 / +%0.019 (± %0.012), zarar keste −%0.018 / +%0.044 (± %0.02-0.05) gösterdi. Motor artık stop
  dolumlarına %0.015 ekliyor (`STOP_SLIP_PCT`). Sıradan çıkışta fark yok: ortanca dolum stoptan ~%0.01 aşağıda. Fark ani
  çöküşlerden geliyor (%99'luk dilim %0.7-0.8).
- **Limit Kâr Al:** 152-153 çıkışın hepsinde fiyat hedefin ötesinde işlem gördü; emrin dolmama riski görülmedi.
- **"Kötümser stop dolumu (fitilin yarısı)" satırı en kötü durumdur.** Ölçülen dolum, mumun stop ötesindeki fitilinin
  ~%2-3'ü kadar aşağıda; o satır %50 varsayar.

Stop payının şimdiki ayara etkisi (10 çekiliş, 4.000 USDT):

| Stop payı | A son bakiye | A düşüş | Yıllık seçim / doğrulama | 71 hesap: 12 ay ortanca | 71 hesap: %60'ı aşan düşüş | 71 hesap: kill-switch |
|---|---|---|---|---|---|---|
| Yok (eski hesap) | 3,31 milyon | %55.7 | +%396 / +%352 | +%827 | 10 | 0 |
| **%0.015 (ölçülen, yeni varsayılan)** | 2,89 milyon | %56.7 | +%382 / +%322 | +%709 | 14 | 2 |
| %0.03 (üst tahmin) | 2,63 milyon | %58.4 | +%360 / +%317 | +%605 | 16 | 4 |

Pay küçük görünse de stoplar işlemlerin ~%78'ini kapatıyor ve hesap 5x ile bileşik büyüyor; bu yüzden etkisi belirgin.
Backtestin hâlâ saymadıkları:

- **İyimser yanlar:**
  - Her sinyalin açıldığı varsayılır; emir hatası, bağlantı kopması ve bakım sayılmaz. Canlı karşılaştırma bölümü
    kaçanları gösterir.
  - Test evreninde tamamen çöken bir coin (LUNA, FTT gibi) yok.
  - Ayarlar aynı 2020-2026 verisinde seçildi. Seçim / doğrulama ayrımı ve çok çekiliş bunu azaltır ama yok etmez;
    gelecekte sonuç daha düşük olabilir.
  - Tek tük ani çöküşte stop çok daha kötü dolabilir. Bu ortalama payın içinde, ama tek bir olay hesabı derinden etkiler.
- **Kötümser yanlar:** Giriş payı (canlı ölçüm daha iyi) ve fonlama (çöküş sonrası fonlama genelde longların lehine).

Gerçekçi motorla zararı azaltan / kârı artıran adaylar (rapor 13 ayarı, 10 çekiliş; kill-switch 3 çekilişin ortancası):

| Ayar | 71 hesap: 12 ay ortanca | 71 hesap: %60'ı aşan düşüş | 71 hesap: kill-switch | A düşüş | Yıllık seçim / doğrulama |
|---|---|---|---|---|---|
| Şimdiki (5x) | +%709 | 14 | 2 | %56.7 | +%382 / +%322 |
| 4x | +%525 | 4 | 0 | %49.4 | +%376 / +%291 |
| 6x | +%857 | 38 | 7 | %60.1 | +%387 / +%352 |
| İki kademe (0-1 coin %25, 2-4 coin %50) | +%744 | 13 | 1 | %57.1 | +%383 / +%311 |
| Düşüşte küçültme 30 / 60 | +%602 | 11 | 0 | %58.7 | +%351 / +%235 |
| Zarar Kes 4.25 | +%722 | 12 | 0 | %55.3 | +%387 / +%297 |
| Zarar Kes 4.0 / 4.5 | +%575 / +%682 | 14 / 14 | 3 / 3 | %51.1 / %57.9 | +%380 / +%312 · +%376 / +%308 |

- Zarar Kes 4.25'in iyi görünmesi şans: komşuları 4.0 ve 4.5 hem daha az kâr hem daha çok kill-switch gösterdi.
- İki kademeli boy küçük bir artı gösteriyor ama doğrulamada geride ve çekilişlerin yarısında iyi; yeni kod gerektirdiği
  için alınmadı.
- Zararı belirgin azaltan tek ayar 4x: %60'ı aşan düşüş 14'ten 4'e, kill-switch 2'den 0'a iniyor; bedeli kârın %26'sı.
  Kârı belirgin artıran tek ayar 6x: %21 daha çok kâr, ama kill-switch 7 hesapta devreye giriyor.

#### Rapor 14 araştırması: çöküş sürüyor mu? (Kasım 2026)
Rapor 14 ayarı rapor 13'le aynı (5x, yalnız çöküş <5 coin %50, gerçekçi motor: stop payı %0.015). Bu kez ayarların
çevresi yerine her işlemin girişteki piyasa durumuna bakıldı. Ölçüler: coinin son 1 / 5 / 15 / 60 / 240 dakikadaki ve
1 / 3 / 7 gündeki getirisi, son 1 saatin dibinden dönüşü, son 5 dk'lık aralığı, 24 saatlik tepeye uzaklığı, BTC'nin son
5 dk - 1 gün getirisi, genişliğin son 15-60 dk'daki değişimi ve 4 saatlik zirvesine uzaklığı, coinin son 6 / 24 saatteki
sinyal sayısı, saat ve gün. İşlemler her ölçüye göre beşe bölündü; seçim ve doğrulama döneminde ayrı ayrı işlem başı net
karşılaştırıldı (sabit tutar, 3 çekiliş).

En güçlü ve en tutarlı ayrım **girişten önceki 15 dakikadaki düşüş**. Çöküş hâlâ sürüyorsa (likidasyonlar devam ediyor,
fiyat aşırı aşağı itiliyor) dönüş sert oluyor. Çöküş durulduysa (4 saatlik düşüş eşiği hâlâ sağlanıyor ama son 15 dk
yatay) dönüş büyük ölçüde gelmiş ya da fiyat yavaş yavaş eriyor:

| Son 15 dk'daki düşüş | Tüm işlemler: seçim / doğrulama | İlk pozisyonlar: seçim / doğrulama |
|---|---|---|
| %1'den az (yükselenler dahil) | +%0.06 / %0.00 | −%0.07 / −%0.02 |
| %1-2.4 | +%0.08 / +%0.04 | +%0.18 / %0.00 |
| %2.4-4 | +%0.11 / +%0.02 | +%0.11 / +%0.22 |
| %4-6 | +%0.33 / +%0.33 | +%0.59 / +%0.48 |
| %6+ | +%0.58 / +%0.89 (Kâr Al %17-19) | +%0.88 / +%0.95 (Kâr Al %22-23) |

İşlemlerin ~%38'i son 15 dk'da %2.4'ten az düşerken açılıyor. Yıl yıl işlem başı net (durulmuş / öbürleri): 2020 +%0.01 /
+%0.42 · 2021 +%0.08 / +%0.39 · 2022 +%0.17 / +%0.24 · 2023 −%0.04 / +%0.53 · 2024 −%0.06 / +%0.44 · 2025 +%0.08 /
+%0.56 · 2026 +%0.16 / +%0.31. Yedi yılın yedisinde aynı yön. Benzer ama daha zayıf ayrımlar: son 5 dk'lık aralık, son
5 dk'lık getiri, BTC'nin son 15 dk'lık düşüşü (hepsi "çöküş şu an sürüyor mu" sorusunun başka biçimleri).

Bu işlemleri hiç açmamak (süzgeç) mı, küçük açmak (boy) mı daha iyi? 10 çekilişin ortancası (4.000 USDT, 5x):

| Ayar | A son bakiye | A düşüş | Yıllık seçim / doğrulama | Doğrulamada kayma ×3 | Son 12 ay | 71 hesap: 12 ay ortanca | 71 hesap: %60'ı aşan düşüş | Kill-switch'in durdurduğu hesap (10 çekilişte en çok) |
|---|---|---|---|---|---|---|---|---|
| Şimdiki (rapor 14) | 2,89 milyon | %56.7 | +%382 / +%322 | +%124 | +%202 | +%709 | 14 | 4 (4 çekilişte) |
| Süzgeç: son 15 dk < %1 ise girme | 3,37 milyon | %52.4 | +%415 / +%300 | +%112 | +%158 | +%712 | 8 | 1 |
| Süzgeç: son 15 dk < %2.4 ise girme | 3,92 milyon | %53.8 | +%434 / +%366 | +%156 | +%218 | +%677 | 6 | 6 (7 çekilişte) |
| **Boy: son 15 dk < %2.4 ise %50** | 3,26 milyon | **%45.8** | +%398 / +%350 | +%156 | +%258 | **+%794** | **4** | 1 (1 çekilişte) |
| Boy: son 15 dk < %2.4 ise %33 | 3,36 milyon | %43.2 | +%404 / +%368 | +%176 | +%288 | +%816 | 5 | 0 |
| Boy: son 15 dk < %2.4 ise %65 | 3,24 milyon | %47.3 | +%397 / +%351 | +%149 | +%251 | +%774 | 7 | 3 |

Süzgeç kârı A'da büyütüyor ama 71 hesapta kazandırmıyor ve kill-switch riskini artırıyor: durulmuş işlemlerin ortalaması
~%0 olsa da içlerinde büyük kazananlar da var. Küçük boy ise her ölçüde iyi: çekilişlerin 8-10'unda iki dönemde de
şimdikinden kârlı, A'nın düşüşü 9-13 puan düşük. %33-50 boyda 71 hesabın hiçbirinde 12 ay içinde %70'i aşan düşüş yok
(şimdi 10 çekilişin 8'inde var); en kötü 12 ay düşüşünün ortancası %79 → %65-66.

Komşular tutarlı (10 çekiliş; 71 hesabın 12 ay ortancası, %60'ı aşan düşüş yaşayan hesap). Boy %50: pencere 10 dk /
eşik %2 → +%805, 4; 20 dk / %2.8 → +%832, 8; 30 dk / %3.4 → +%817, 10; 15 dk / %2 → +%784, 7; 15 dk / %3 → +%782, 5. Boy
%33: eşik %2 → +%826, 6; %3 → +%790, 4. Boy %25 → +%808, 5. Yalnız ilk pozisyonda uygulamak (+%797, 8) ve yalnız çöküşü
tam boya döndürmek (+%791, 12; A düşüşü %57) daha zayıf.

Açılan düşüş payını kaldıraçla kâra çevirmek (10 çekiliş; kill-switch sütunu: çekiliş başına en çok durdurulan hesap ve
bunun olduğu çekiliş sayısı):

| Ayar | A düşüş | Yıllık seçim / doğrulama | 71 hesap: 12 ay ortanca | 71 hesap: %60'ı aşan düşüş | Kill-switch | En kötü 12 ay düşüşü (ortanca) |
|---|---|---|---|---|---|---|
| Şimdiki (5x, kural yok) | %56.7 | +%382 / +%322 | +%709 | 14 | 4 (4 çekilişte) | %79 |
| Kural %50 + 5x | %45.8 | +%398 / +%350 | +%794 | 4 | 1 (1 çekilişte) | %66 |
| Kural %33 + 5x | %43.2 | +%404 / +%368 | +%816 | 5 | yok | %65 |
| Kural %50 + 6x | %47.5 | +%402 / +%398 | +%989 | 22 | 5 (4 çekilişte) | %71 |
| Kural %33 + 6x | %47.4 | +%412 / +%402 | +%964 | 18 | 5 (5 çekilişte) | %70 |
| **Kural %33 + 6x + düşüşte küçültme 30 / 60** | %44.9 | +%408 / +%391 | **+%927** | **8** | 1 (4 çekilişte) | %66 |
| Kural %50 + 6x + düşüşte küçültme 30 / 60 | %46.3 | +%399 / +%400 | +%907 | 9 | 3 (4 çekilişte) | %70 |
| Kural %50 + 7x | %51.6 | +%411 / +%426 | +%1.050 | 37 | 9 (10 çekilişte) | %76 |

- Kural + 5x: kâr %12-15 artıyor, düşüşün her ölçüsü belirgin azalıyor. En temkinli seçenek.
- Kural %33 + 6x + düşüşte küçültme 30 / 60 (`FUTURES_DD_SCALE_PCT=30`, `FUTURES_DD_SCALE_SIZE_PCT=60`): kâr ~%31
  artıyor, düşüşün her ölçüsü yine bugünkünden düşük. Çekilişlerin 9-10'unda iki dönemde ve 71 hesapta şimdikinden iyi.
- Kural + 6x (küçültme 40 / 75): kâr ~%36-40 artıyor ama %60'ı aşan düşüş yaşayan hesap 14 → 18-22. 7x riski belirgin
  büyütüyor.
- Önerilen birleşimin komşuları (10 çekiliş; 12 ay ortanca, %60'ı aşan düşüş): küçültme 25 / 60 → +%894, 6; 35 / 60 →
  +%938, 10; 30 / 50 → +%908, 6; 30 / 70 → +%1.030, 10; eşik %2 → +%943, 8; eşik %3 → +%820, 6. Hepsi şimdikinden hem
  kârlı hem az düşüşlü. Kural olmadan 6x + küçültme 30 / 60: +%681, 16, A düşüşü %58.5 (şimdikinden kötü): farkı kural
  yaratıyor.

Stres (3 çekilişin ortancası; A'nın son bakiyesi, parantezde en büyük düşüş):

| Ayar | Kayma ×2 | Kayma ×3 | Komisyon ×2 | Kötümser stop | B: yıl yıl getiri (yıl içi düşüş) |
|---|---|---|---|---|---|
| Şimdiki | 2,25 milyon (%59) | 1,13 milyon (%74) | 1,29 milyon (%76) | 18 USDT | 2020 +%1.391 (%56) · 2021 +%19.505 (%69) · 2022 +%185 (%57) · 2023 +%266 (%50) · 2024 +%1.211 (%50) · 2025 +%683 (%56) · 2026 +%148 (%38) |
| Kural %50 + 5x | 2,61 milyon (%51) | 1,91 milyon (%61) | 1,60 milyon (%64) | 242 USDT | 2020 +%2.839 (%54) · 2021 +%22.116 (%61) · 2022 +%314 (%46) · 2023 +%294 (%51) · 2024 +%1.223 (%42) · 2025 +%661 (%55) · 2026 +%149 (%35) |
| Kural %33 + 5x | 2,61 milyon (%49) | 2,08 milyon (%50) | 1,64 milyon (%65) | 677 USDT | 2020 +%3.130 (%44) · 2021 +%24.110 (%58) · 2022 +%250 (%49) · 2023 +%299 (%51) · 2024 +%1.231 (%41) · 2025 +%669 (%54) · 2026 +%150 (%35) |
| Kural %33 + 6x + küçültme 30 / 60 | 2,56 milyon (%55) | 1,65 milyon (%67) | 1,64 milyon (%69) | 966 USDT | 2020 +%3.017 (%48) · 2021 +%20.439 (%63) · 2022 +%343 (%41) · 2023 +%327 (%50) · 2024 +%2.099 (%44) · 2025 +%983 (%55) · 2026 +%143 (%40) |

Kural maliyete dayanıklılığı da artırıyor: kayma 3 katında şimdiki ayarın düşüşü %74, kuralla %50-67. Kötümser stop
dolumunda (en kötü durum) hepsi yine ağır zarar ediyor, ama şimdiki gibi 18 USDT'ye inmiyor. Kill-switch'le A (tüm
dönem) hiçbir çekilişte durmadı.

**Ayarlar** (varsayılan kapalı; Telegram → 🧭 Giriş sinyali → 🌊 Dalga modu → ⏱️ Durulmuş çöküş):

| Ayar | Ne yapar |
|---|---|
| `FUTURES_RECENT_SIZE_PCT` | Girişten önceki 15 dk'da fiyat `FUTURES_RECENT_DROP_PCT`'den az düştüyse (çöküş durulmuş) pozisyon bu büyüklükte (%; 100 = kapalı). Yalnız çöküş ve düşüşte küçültme çarpanlarıyla çarpılır. |
| `FUTURES_RECENT_DROP_PCT` | Tam boy için gereken en az düşüş (%; varsayılan 2.4). |

Ölçü 5 dk mumların kapanışından alınır (dakikalık taramada o dakikada kapanan 5 dk mumlar; anlık taramada son fiyat):
canlı bot ve backtest aynı fonksiyonu kullanır (`strategy.recent_drop_pct`, sinyal ölçüsü `drop15`). Pozisyon mesajında
"Son 15 dk −%x" yazar; kural uygulanınca "Çöküş durulmuş (...): pozisyon %50" eklenir. Rapor: başlıkta kural, A
bölümünde "Girişten önceki 15 dk'daki düşüşe göre" satırı ve tek kural tablosunda boy / eşik satırları.

Uyarılar: Bu ayrım bütün geçmişe (iki döneme de) bakılarak bulundu; doğrulama dönemi bu yüzden tam bağımsız değil. Etki
yedi yılın yedisinde aynı yönde, mantığı açık ve tek bir eşiğe bağlı, komşular da tutarlı; yine de geleceği garanti
etmez. Önce test modunda deneyin.

#### Rapor 15: başabaş çıkışları ve canlı giriş maliyeti (Kasım 2026)
Rapor 15 ayarı: rapor 14 + kural %33 + 6x + düşüşte küçültme 30 / 60. Canlıda başabaşla kapanan işlemler çok az
kazandırıyor (ör. FIL 0.49280 → 0.49340, +%0.12 fiyat; teminata göre +%0.36). Bu bilinçli: başabaş bir kâr çıkışı
değil. Sabit tutarlı backtestte (C, 9.097 işlem) çıkış nedenlerine göre net (komisyon ve kayma dahil):

| Çıkış | İşlem | Fiyat hareketi (ort.) | Komisyon | Net (ort.) | Toplam net kârın payı |
|---|---|---|---|---|---|
| Başabaş | 6.340 (%70) | +%0.114 | %0.092 | +%0.022 | %3 |
| Zaman stopu | 1.263 | +%1.636 | %0.098 | +%1.537 | %84 |
| Kâr Al | 705 | +%6.000 | %0.073 | +%5.926 | %143 |
| Zarar Kes | 789 | −%4.783 | %0.096 | −%4.880 | −%130 |

Başabaşla kapanan 6.340 işlem başabaş olmasaydı (aynı işlem, yuva etkisi olmadan): %25'i zarar kesle (−%4.9), %59'u
zaman stopuyla, %16'sı Kâr Al'la kapanırdı. Tek tek ortalamaları daha yüksek olurdu (işlem başı +%0.30), ama pozisyonlar
çok daha uzun açık kalır: yuvalar dolu kaldığı için sonraki sinyaller açılamaz ve aynı anda zarar kese giden pozisyonlar
düşüşü büyütür. Başabaşın değeri kendi kârı değil: riski kesip yuvayı yeni sinyale açması.

Başabaş ayarları yeni ayarla yeniden sınandı (10 çekiliş, 4.000 USDT):

| Başabaş | A son bakiye | A düşüş | Yıllık seçim / doğrulama | 71 hesap: 12 ay ortanca | 71 hesap: %60'ı aşan düşüş | İşlem (C) | İşlem başı net (C) |
|---|---|---|---|---|---|---|---|
| **Şimdiki: tetik +%1.1, taban +%0.15** | 3,32 milyon | %44.9 | +%408 / +%391 | **+%927** | 8 | 9.158 | +%0.259 |
| Taban +%0.10 | 3,48 milyon | %49.4 | +%408 / +%435 | +%889 | 6 | 8.554 | +%0.288 |
| Taban +%0.20 | 3,09 milyon | %46.8 | +%397 / +%358 | +%798 | 15 | 9.486 | +%0.240 |
| Taban +%0.25 | 2,46 milyon | %56.9 | +%359 / +%364 | +%753 | 20 | 9.812 | +%0.209 |
| Tetik +%0.9 | 3,18 milyon | %45.8 | +%396 / +%361 | +%796 | 8 | 9.454 | +%0.249 |
| Tetik +%1.3 | 3,24 milyon | %48.6 | +%389 / +%378 | +%855 | 14 | 8.979 | +%0.262 |
| Tetik +%1.5 | 2,66 milyon | %65.8 | +%345 / +%317 | +%835 | 20 | 8.811 | +%0.261 |
| Tetik +%2 | 2,84 milyon | %50.4 | +%379 / +%299 | +%653 | 22 | 8.564 | +%0.271 |
| Taban girişin %0.5 altında | 4,18 milyon | %49.7 | +%420 / +%442 | +%812 | 6 | 6.894 | +%0.422 |
| Taban girişin %1 altında | 4,15 milyon | %47.8 | +%416 / +%393 | +%723 | 9 | 6.145 | +%0.468 |
| Başabaş kapalı | 2,10 milyon | %64.4 | +%261 / +%297 | +%478 | 23 | 4.213 | +%0.528 |

- Tabanı yükseltmek (başabaş çıkışından daha çok almak) kârı düşürüyor ve düşüşü artırıyor: stop fiyata yaklaşınca olağan
  dalgalanmada daha çok işlem erken kapanıyor.
- Tabanı girişin altına indirmek A'yı büyütüyor ama 71 hesabın 12 ay ortancasını 10 çekilişin 10'unda düşürüyor.
- Başabaşı kapatmak kârı yarıya indiriyor; kill-switch 10 çekilişin hepsinde en az bir hesabı durduruyor.
- Şimdiki ayar (tetik +%1.1, taban +%0.15) en iyisi; değişiklik önerilmiyor.

**Asıl maliyet kalemi giriş dolumu.** Canlıda ölçülen 9 anlık tarama girişi kapanış fiyatına göre: ortalama +%0.084,
ortanca +%0.061, en kötü +%0.456; en kötüsü olmadan ortalama +%0.037. Backtest +%0.04 sayıyor (gecikme %0.02 + kayma
%0.02). Giriş maliyetinin etkisi (rapor 15 ayarı, 10 çekiliş):

| Giriş maliyeti (kapanışa göre) | 71 hesap: 12 ay ortanca | 71 hesap: %60'ı aşan düşüş | Yıllık seçim / doğrulama | Kill-switch (10 çekilişte) |
|---|---|---|---|---|
| +%0.04 (backtest varsayımı) | +%927 | 8 | +%408 / +%391 | 4 çekilişte, en çok 1 hesap |
| +%0.06 | +%763 | 8 | +%397 / +%341 | 5 çekilişte, en çok 3 |
| +%0.084 (canlı ortalama) | +%615 | 16 | +%357 / +%307 | 8 çekilişte, en çok 7 |

Her +%0.02'lik giriş maliyeti 71 hesabın ortancasını ~%15-18 düşürüyor. 9 giriş karar vermek için az: tek bir kötü
dolum ortalamayı ikiye katlıyor. Rapor artık canlı giriş satırında ortanca ve en kötü dolumu da gösteriyor. En az 5
giriş ölçülünce "Maliyet ve gerçekçilik" grubunda "Canlı giriş dolumuyla" satırı çıkıyor: backtest, canlı ortalama
dolumun gerektirdiği gecikme payıyla yeniden hesaplanıyor. Giriş maliyeti birkaç hafta sonra da +%0.06'nın üstünde
kalırsa, kötü dolumları sınırlayan bir giriş emri (fiyat tavanlı) araştırılmalı.

**Kaldıraç yeniden (rapor 15 sonrası, 10 çekiliş; kural %33 + düşüşte küçültme 30 / 60).** Raporun kaldıraç tablosu tek
çekilişe dayanıyor ve A'nın son bakiyesi derinliğe göre boy yüzünden 4x-19x arasında hep aynı bantta (+%78.000-94.000;
6x'in çekiliş aralığı 2,95-3,82 milyon bu bandı kapsıyor). Tek yoldaki düşüş de şansa bağlı (9x %50.6, 8x %64.8). Bugün
4.000 USDT ile başlayan biri için doğru ölçü her ayın 1'inde başlayan 71 hesap:

| Kaldıraç | A son bakiye | 71 hesap: 12 ay ortanca | %60'ı aşan düşüş | Kill-switch (çekiliş / en çok / toplam) | En kötü 12 ay düşüşü | 71 hesabın en kötü %10'u | 12 ay sonra zararda |
|---|---|---|---|---|---|---|---|
| 5x | 3,22 milyon | +%754 | 0 | 0 / 10 | %59 | +%169 | 2 |
| **6x (şimdiki)** | 3,32 milyon | **+%927** | 8 | 4 / 1 / 4 | %66 | +%199 | 2 |
| 7x | 3,31 milyon | +%1.068 | 14 | 4 / 4 / 13 | %73 | +%226 | 2 |
| 8x | 3,26 milyon | +%1.072 | 34 | 10 / 8 / 45 | %77 | +%64 | 6 |
| 9x | 3,32 milyon | +%1.002 | 49 | 10 / 12 / 92 | %80 | −%61 | 11 |
| 10x | 3,18 milyon | +%1.114 | 56 | 10 / 17 / 115 | %84 | −%61 | 12 |
| 9x + küçültme 20 / 50 | 3,19 milyon | +%1.259 | 32 | 10 / 8 / 43 | %74 | +%40 | 6 |

- 9x ortanca getiriyi 6x'e göre yalnızca ~%8 artırıyor ama 71 başlangıcın 49'unda %60'ı aşan düşüş var, kill-switch her
  çekilişte devreye giriyor (çekiliş başına ortalama ~9 hesap), en kötü %10'luk dilim kill-switch'le −%61'de bitiyor.
  Neden: ilk pozisyon bakiyenin %63'ü teminat; 9x'te tek bir zarar kes bakiyenin ~%28'ini götürür (6x'te ~%18), art arda
  3-4 zarar kes kill-switch'e yeter.
- 7x en fazla düşünülebilecek adım: ortanca +%15, ama %60'ı aşan düşüş 8 → 14, kill-switch toplamı 4 → 13. 8x ve üstü
  önerilmiyor.

#### Rapor 17 (22 Kasım) araştırması: daha çok kâr ve işlem için yeni yol var mı? Açık pozisyon (OI) verisi (Kasım 2026)
Baz: rapor 17'nin ayarı (6x, 4.000 USDT, dakikalık + anlık tarama, kural %33, düşüşte küçültme 30 / 60), 2020-01 →
2026-11, seçim / doğrulama dönemi 2023-11'de ayrılır.

**Canlıda kaçan işlemler.** 9-22 Kasım'da backtest 9 işlem açtı, canlı bot 4. Kaçanlar: 2'si hesabın Çoklu Varlık modunda
olması (-4168; bot artık hesabı kendiliğinden Tek Varlık moduna alıp yeniden deniyor), 1'i o sırada dakikalık taramanın
kapalı olması, 1'i coin beklemesi (canlı ile backtestin durumu farklıydı), 1'i minimum emir tutarı (ETH; Binance ETH'de en
az 20, BTC'de 100 USDT ister). İlk üç neden artık olmamalı. İşlem sayısının asıl belirleyicisi piyasa: C'de 2026'da 412
işlem var (2021'de 3.509), bunların %58'i üç ayda (Şubat, Haziran, Ekim). Sakin günler için ayrı strateji araştırmasında
378 denemenin hepsi zararda çıkmıştı (bkz. "Sakin günler için ayrı strateji var mı?").

**Yeni veri: açık pozisyon (OI).** Binance'in 5 dk "metrics" arşivi (Eylül 2020'den beri; açık pozisyon, genel ve üst
trader long/short oranı, taker alış / satış hacim oranı) 8.535 coin-gün için indirildi. Fikir: çöküşte açık pozisyon hızla
eriyorsa düşüş zorla kapanan pozisyonlardan (likidasyon) geliyordur, dönüş güçlü olur; böylece eşiği altındaki çöküşler
de alınabilir. Ölçüm her zaman girişten önceki son 5 dk ölçümüyle (canlıda kesin elde olan) yapıldı.

1) Botun açtığı işlemlerde (C, sabit tutar; OI ölçümü olan 3.625 işlem) girişteki OI değişimi sonucu öngörmüyor (işlem başı
   net, işlem sayısı):

   | Son 1 saatte OI değişimi | Seçim | Doğrulama |
   |---|---|---|
   | −%10'dan çok | +%0.32 (76) | −%0.37 (36) |
   | −%10 … −%6 | +%0.19 (157) | +%0.38 (163) |
   | −%6 … −%4 | −%0.24 (110) | +%0.31 (212) |
   | −%4 … −%2 | +%0.36 (155) | +%0.38 (453) |
   | −%2 … 0 | +%0.34 (243) | +%0.19 (741) |
   | 0 … +%2 | +%0.21 (207) | +%0.13 (454) |
   | +%2'den çok | −%0.04 (158) | +%0.22 (460) |

   15, 30 ve 240 dk'lık pencerelerde de kovalar iki dönemde düzensiz.
2) Eşik altı çöküşleri OI şartıyla eklemek (4 sa %7 | 1 sa %4 sinyalleri, yalnızca girişten önce OI yeterince düştüyse;
   eklenenler eşzamanlı ana kural sinyallerinin arkasında sıralanır; 4 çekiliş):

   | Ek sinyal | Eklenen işlem (C) | Eklenenlerin işlem başı neti | 71 hesap: 12 ay ortanca | %60'ı aşan düşüş | Kill-switch |
   |---|---|---|---|---|---|
   | Şimdiki (ek yok) | - | - | +%1.020 | 10 | 0 |
   | Eşik altı, OI şartı yok | 9.872 | −%0.06 | +%106 | 36 | 7 |
   | OI 60 dk'da −%10'dan çok | 72 | −%0.06 | +%977 | 10 | 0 |
   | OI 240 dk'da −%10'dan çok | 226 | +%0.01 | +%971 | 8 | 0 |
   | OI 30 dk'da −%6'dan çok | 160 | −%0.14 | +%896 | 16 | 2 |
   | OI 15 dk'da −%6'dan çok | 86 | −%0.22 | +%922 | 14 | 1 |
   | OI 60 dk'da −%6'dan çok | 322 | −%0.21 | +%936 | 16 | 1 |
   | OI 240 dk'da −%6'dan çok | 731 | −%0.12 | +%826 | 8 | 0 |

3) Diğer ölçüler. Genel long/short hesap oranı son 1 saatte %10'dan çok artmışken (kalabalık dibi alırken) açılan ek
   pozisyonlar biraz zayıf (iki çekilişte seçim −%0.12 / −%0.19, doğrulama +%0.12 / +%0.08; ölçümlü tüm işlemlerin
   ortalaması seçimde +%0.18, doğrulamada +%0.23), ama ara kovalar düzensiz ve fark işlem başı ~%0.1-0.2: kural yapılacak
   kadar sağlam değil. Taker oranı ve üst trader oranı düzensiz. Günün saatine (4 saatlik dilimler) ve hafta içi / sonuna
   göre her kova iki dönemde de kârlı: elenecek saat ya da gün yok.

Tek tek işlemler de yanıltıcı: her coin her çıkıştan sonra hemen yeniden girse şimdiki kuralın işlemleri bile ortalama
−%0.15'te kalıyor. Kâr botun seçiciliğinden geliyor (dalgada önce en derin çöküş, ek pozisyon yalnızca dalgada, zarardan
sonra bekleme); bu yüzden her aday yuva simülasyonuyla ölçüldü.

**İşlem sayısını artıran mevcut ayarlar** (şimdiki sinyallerle, 10 çekilişin ortancası):

| Ayar | Tek hesap işlem | 71 hesap: 12 ay ortanca | %60'ı aşan düşüş | Yıllık getiri seçim / doğr. | Kayma ×3 doğr. | Son 12 ay | C: işlem başı |
|---|---|---|---|---|---|---|---|
| **Şimdiki (en fazla 4 pozisyon)** | 8.572 | **+%940** | 8 | +%412 / +%391 | +%237 | +%288 | +%0.235 |
| En fazla 5 pozisyon (ilk pozisyon bakiyenin %57'si) | 9.940 (+%16) | +%851 | 4 | +%397 / +%394 | +%263 | +%216 | +%0.225 |
| En fazla 6 pozisyon | 11.164 (+%30) | +%785 | 2 | +%392 / +%383 | +%198 | +%284 | +%0.215 |
| Ek pozisyon kapısı ≥8 coin | 8.962 (+%5) | +%931 | 6 | +%410 / +%397 | +%260 | +%254 | +%0.221 |
| Zaman stopu 60 dk | 8.531 | +%899 | 8 | +%413 / +%402 | +%247 | +%224 | +%0.236 |
| Ek pozisyon başabaşı +%0.6 | 7.368 (−%14) | +%824 | 6 | +%416 / +%408 | +%210 | +%135 | +%0.280 |
| Ek pozisyon ilkinin %25'i | 8.564 | +%855 | 7 | +%402 / +%407 | +%285 | +%217 | +%0.231 |

**Sonuç: yeni ayar eklenmedi.** OI ve pozisyonlanma verisi, fiyattan türetilen mevcut kuralların bildiğinden fazlasını
söylemiyor; eşik altı çöküşler OI şartıyla da kâr getirmiyor. İşlem sayısını artıran her ayar 12 aylık ortanca getiriyi
düşürüyor (önceki ~900 denemeyle aynı sonuç). Tek gerçek ödünleşim 5 pozisyon: işlem %16 artıyor, %60'ı aşan düşüş yaşayan
hesap 8'den 4'e iniyor, uzun dönem yıllık getiri aynı, ama ortanca 12 ay getirisi ~%9 düşük ve son 12 ay geride; daha sık ve
daha sakin işlem isteyen için bir seçenek (`FUTURES_MAX_POSITIONS=5`), kâr için değil. Kârı ölçülebilir biçimde etkileyen
kalan kalem canlı giriş dolumu: rapordaki "Canlı giriş dolumuyla" satırı (9 girişte ortalama +%0.084) A'yı +%86.497'den
+%64.728'e indiriyor; tek bir kötü dolum ortalamayı ikiye katladığı için girişler biriktikçe izlenmeli.

#### Rapor 17 araştırması, ikinci tur: yeni yapılar (Kasım 2026)
Aynı baz. Bu turda ayar değerleri ya da giriş kuralları değil, pozisyonun yaşam döngüsüne dokunan yeni yapılar denendi.
Önce botun açtığı işlemler (C, sabit tutar) üzerinde eleme yapıldı, umut veren her fikir yuva simülasyonunda ölçüldü
(araştırma kancalı motor, kanca kapalıyken resmi motorla birebir aynı; 10 çekiliş, 71 aylık başlangıç). Rakamlar 71
hesabın 12 ay ortancası (şimdiki: +%940) ve %60'ı aşan düşüş yaşayan hesap sayısı (şimdiki: 8).

| Fikir | Ön eleme (işlem başı net) | Yuva simülasyonu | Sonuç |
|---|---|---|---|
| **Dalgada ters işlem:** zarar kes dolunca o coinde short | 36 çıkış ayarının hepsi zararda (−%0.03 … −%0.18; doğrulamada −%0.19 … −%0.30) | - | Elendi: zarar kesten sonra fiyat genelde dönüyor (zarar sonrası yeniden girişler +%0.58) |
| **Kademeli ikinci alım:** ana pozisyon açıkken fiyat girişin %2-4 altına inerse aynı coine limit alış | +%0.49 … +%0.86 (iki dönemde de) | Önce +%947 … +%1.030; aynı dakikada dolan emirler sayılınca +%167 … +%297, kill-switch 12-23 hesap | Elendi (aşağıdaki not) |
| Kademe, aynı pozisyona ekleme (ortalama girişe göre çıkış) | - | +%834 … +%919, son 12 ay +%47 … +%110 | Elendi |
| **Çöküş şiddetine göre Kâr Al:** düşüş eşiğin 1.7 katını aşınca Kâr Al %8 / %10 | +%0.68 → +%0.72 / +%0.78 (o işlemlerde) | +%830 / +%859, kill-switch 1-2 | Elendi: uzun kalan pozisyonlar yuvaları tıkıyor |
| **Kâr Al sonrası devam:** çöküş şartı bitmiş olsa da hemen yeniden long | +%0.10 (seçim +%0.18 / doğrulama −%0.14) | - | Elendi. Şart sürerken bot zaten yeniden giriyor ve bu girişler +%1.1 kazanıyor |
| **Kazananı büyütme:** ek pozisyon girişinin +%1-2 üstüne çıkınca (başabaş devredeyken) o pozisyona ekleme, ana pozisyonla birlikte kapanır | Ek pozisyonda +%0.26 … +%0.35; ana pozisyonda −%0.15 … +%0.03 | Önce +%1.000 … +%1.152 (10 çekilişin 10'unda iyi); gerçekçi mum içi sırayla +%941 … +%984 (5-6 / 10), seçim dönemi yıllık getirisi +%412 → +%371 … +%408, düşüş arttı | Eklenmedi: kazanç gürültü içinde |

**Aynı dakikada dolan emirler.** İki fikir ilk ölçümde sağlam göründü, ama ikisi de ana pozisyonun kapandığı dakikadaki
dolumları dışarıda bırakıyordu. Kademeli alımda fiyat seviyeyi delip aynı dakikada ana pozisyonun zarar kesine kadar
inince limit emir de dolar; bu "düşen bıçak" dolumları (719 işlem) ortalama −%0.23 kaybetti (üçte biri zarar keste),
ana pozisyon açıkken dolanlar (455) +%1.09 kazandı. Canlıda hangisinin olacağı önceden bilinemez, ikisi de dolar.
Kazananı büyütmede fiyat aynı dakikada önce tetiğe çıkıp sonra başabaş tabanına düşerse ekleme yapılır ve zararla kapanır;
bunları sayınca (düşen mumda önce tepe, sonra stop; yükselen mumda stop tetikten önce) eklemelerin işlem başı neti
+%0.3'ten +%0.12'ye indi. Bu tür kurallarda dakika içi sıra her zaman hesaba katılmalı.

**Sonuç: yeni ayar eklenmedi.** Bu tur ve ilk tur (açık pozisyon verisi) dahil ~1.000 denemeden sonra bu stratejinin
işlem sayısı piyasaya bağlı kalıyor: çöküş yoksa işlem yok, sakin dönemde kârlı başka bir yol bulunamadı. Kârı ölçülebilir
biçimde artırabilecek kalan kalemler canlıda kaçan işlemler ve giriş dolumu.

#### Küçük hesap: 24 USDT ile aynı ayarlar (Kasım 2026)
Canlı hesap ~24 USDT. Bu bakiyede ilk pozisyon ~91 USDT (bakiyenin %63'ü teminat × 6x), ek pozisyonlar ~15 USDT; Binance'in
en küçük emir tutarı BTC'de 100, ETH'de 20, diğerlerinde 5 USDT olduğu için BTC hiç, ETH ek pozisyon olarak açılamıyor;
"yalnız çöküş %50" ve "durulmuş çöküş %33" küçültmeleri de pozisyonu 5 USDT'nin altına indirebiliyor. Backtest bunu modelliyor
(atlanan sinyal: "minimum emir tutarının altında"). 10 çekiliş, her ayın 1'inde o bakiyeyle başlayan 71 hesap:

| Bakiye, ayar | 12 ay ortanca | %60'ı aşan düşüş | Kill-switch | 12 ay sonra zararda | En küçük tutar yüzünden atlanan (7 yıl) |
|---|---|---|---|---|---|
| 4.000 USDT, şimdiki (4 pozisyon, 6x) | +%940 | 8 | 0 | 2 | 18 |
| **24 USDT, şimdiki** | +%1.345 | 20 | 4 | 6 | 554 |
| 24 USDT, en küçük tutara yuvarla (hesaplananın en çok 1.5 / 3 katı / sınırsız) | +%1.297 / +%1.298 / +%1.298 | 22 | 4 | 7 | 108 / 78 / 21 |
| 24 USDT, 4 pozisyon 5x | +%893 | 12 | 2 | 4 | 425 |
| 24 USDT, 4 pozisyon 7x | +%1.930 | 26 | 7 | 9 | 186 |
| 24 USDT, 2 pozisyon 6x | +%2.221 | 29 | 6 | 8 | 48 |
| 24 USDT, 2 pozisyon 5x | +%1.240 | 22 | 4 | 6 | 54 |
| 24 USDT, 2 pozisyon 4x | +%952 | 12 | 2 | 4 | 60 |
| 24 USDT, tek pozisyon 6x | +%2.006 | 56 | 14 | 16 | 33 |
| 100 USDT, şimdiki / 2 pozisyon 6x | +%1.427 / +%2.224 | 20 / 30 | 5 / 6 | 8 / 7 | 64 / 24 |
| 4.000 USDT, 2 pozisyon 6x / 5x | +%1.382 / +%958 | 18 / 6 | 3 / 0 | 5 / 2 | 18 / 18 |

- **En küçük tutara yuvarlamak işe yaramıyor.** Atlanan işlemler çoğunlukla botun zaten küçülttüğü zayıf sinyaller (yalnız
  çöküş, durulmuş çöküş); onları büyütmek sonucu biraz kötüleştiriyor. Ek ayar eklenmedi.
- **Küçük hesap aynı kaldıraçta daha riskli.** 4.000 USDT'de hesap büyüyünce emir defteri kayması ve derinliğe göre boy büyük
  pozisyonları törpülüyor; 24 USDT'de bu törpü yok. Şimdiki ayar 24 USDT'de daha çok kazandırıyor ama %60'ı aşan düşüş
  yaşayan hesap 8 yerine 20, kill-switch 0 yerine 4. 4.000 USDT'deki risk düzeyi 24 USDT'de 5x ile elde ediliyor.
- **Pozisyon sayısı bir kaldıraç düğmesi.** 2 pozisyon ilk pozisyonu büyütüyor (bakiyenin %81'i teminat): 2 pozisyon 6x ile 4
  pozisyon 7x aynı yerde, 2 pozisyon 5x ile 4 pozisyon 6x aynı yerde. Şimdikini hem getiride hem riskte geçen bir ayar yok;
  daha çok kâr ancak daha çok riskle geliyor.

#### Rapor 17 araştırması, üçüncü tur: vadeli-spot farkı (Kasım 2026)
Likidasyon zincirinde zorla satış vadeli piyasada olur: vadeli fiyat spotun altına düşer, arbitrajcılar onu geri çeker.
Bu fark (`vadeli / spot − 1`) şimdiye kadar hiç kullanılmamıştı. Binance spot 1 dk arşivi (giriş anı: sinyal mumunun
kapanışı, iki piyasada aynı dakikanın açılışı) botun 7 yıldaki işlemleriyle (C, sabit tutar, 8.861 işlem) karşılaştırıldı:

| Girişte vadeli / spot farkı | Seçim (2020-01 → 2023-10) | Doğrulama (2023-11 → 2026-11) |
|---|---|---|
| −%0.5'ten derin | +%0.89 (1.035 işlem) | +%1.59 (102) |
| −%0.5 … −%0.3 | +%0.29 (436) | +%1.16 (69) |
| −%0.3 … −%0.05 | +%0.04 … +%0.28 | +%0.09 … +%0.34 |
| −%0.05 ve üstü | +%0.03 … +%0.13 | +%0.01 … +%0.20 |
| Tüm işlemler | +%0.25 | +%0.24 |

Fark −%0.3'ten derin olan işlemler 7 yılın 7'sinde öbürlerinden çok kârlı (2020 +%0.38, 2021 +%1.08, 2022 +%0.67, 2023
+%0.80, 2024 +%1.53, 2025 +%1.12, 2026 +%1.70); Mayıs 2021 çıkarılınca −%0.5'ten derinde yine +%0.77 (900 işlem), kâr 108
güne ve çok sayıda coine yayılıyor. Bu fırsatlar seyreliyor (2024'te 72, 2026'da 17 işlem): piyasa verimlileşiyor.
Saniyelik işlem verisiyle (350 derin farklı işlem) fiyat ilk 0.6 sn'de neredeyse kıpırdamıyor (+%0.008), toparlanma 1-5
sn'de başlıyor (+%0.07 → +%0.19): botun anlık taramayla 0.6 sn'lik girişi farkı yakalıyor.

Yuva simülasyonu (10 çekiliş, 71 aylık başlangıç, 4.000 USDT):

| Kural | 71 hesap: 12 ay ortanca | %60'ı aşan düşüş | Kill-switch | A son bakiye / düşüş | Seçim / doğr. yıllık | Kayma ×3 doğr. |
|---|---|---|---|---|---|---|
| Şimdiki | +%940 | 8 | 0 | 3,32 M / %44.8 | +%412 / +%391 | +%237 |
| **Fark −%0.5'ten derinse boy %130** (10 çekilişin 9'unda iyi) | **+%1.034** | **8** | **0** | 3,47 M / %44.8 | +%418 / +%409 | +%305 |
| −%0.4, %130 / −%0.3, %130 / −%0.6, %130 | +%1.086 / +%1.097 / +%1.034 | 10 / 11 / 10 | 1 / 1 / 0 | | | |
| −%0.5, %150 / −%0.4, %150 / −%0.3, %150 | +%1.077 / +%1.149 / +%1.105 | 12 / 12 / 14 | 1 / 1 / 2 | | | |
| −%0.5, %200 | +%1.073 | 18 | 4 | | | |
| Fark −%0.05'ten sığsa boy %50 | +%769 | 0 | 0 | 3,31 M / %44.2 | +%408 / +%325 | +%232 |
| Derinse %150 + sığsa %50 / %70 | +%835 / +%921 | 4 / 6 | 0 | | | |
| Eşik altı çöküş (4 sa %7 \| 1 sa %4), yalnız fark −%0.5 / −%0.3'ten derinse | +%904 / +%896 | 8 | 0 | | | |

24 USDT'de (canlı bakiye): şimdiki +%1.345 (%60'ı aşan düşüş 20, kill-switch 4); −%0.5 / %130 +%1.480 (25 / 6, 10
çekilişin 10'unda iyi); −%0.4 / %150 +%1.038 (41 / 10): küçük hesapta emir defteri freni olmadığı için büyütme riski
daha çok artırıyor.

- **Eklenen ayar:** `FUTURES_BASIS_SIZE_PCT` (varsayılan 100 = kapalı; önerilen 130) ve `FUTURES_BASIS_DEEP_PCT` (0.5):
  girişte vadeli fiyat spotun eşikten fazla altındaysa pozisyon o büyüklükte (boştaki teminatla sınırlı; tek pozisyon
  modunda etkisiz). Telegram: 🌊 Dalga modu → ⚖️ Vadeli-spot farkı. Canlı bot spot fiyatlarını anlık taramada vadeli
  fiyatlarla aynı anda ayrı bir istekle alır (giriş gecikmesi artmaz); öbür tarama yollarında sinyal çıkınca ister.
  Spot fiyatı alınamazsa boy değişmez. 1000'li vadeliler spotta 1000'siz eşlenir (1000PEPE ↔ PEPE × 1000).
- **Elenenler:** farksız işlemleri küçültmek (derin düşüşü sıfırlıyor ama 12 ay ortancasını %18 düşürüyor), eşik altı
  çöküşleri fark derinse almak (eklenen işlemler +%0.10-0.14, ortancayı düşürüyor), boyu 2 katına çıkarmak.
- **Sınırlar:** fark son yıllarda seyrek; ölçü 1 dk açılışlarından, canlıda son işlem fiyatlarından. Önce test modunda deneyin.

#### Rapor 18 (22 Kasım) araştırması: yeni ölçüler, seçim sırası, gerçek giriş maliyeti (Kasım 2026)
Baz: rapor 18'in ayarı (rapor 17 + vadeli-spot farkı %130 / %0.5), 4.000 USDT, 10 çekiliş, her ayın 1'inde başlayan 71
hesap. **Sonuç: yeni kural eklenmedi**; şimdiki ayar, denenen her şeyden iyi ya da aynı riskte onlara eşit.

**Yeni ölçüler (C, 8.960 işlem).** Girişten önceki 1 dk mumlardan (piyasa emriyle alışların payı, son 1 / 3 / 5 dk
getirisi, hacim ve işlem sayısı sıçraması, mumun aralıktaki yeri, 1 / 4 saatlik tepeye ve dibe uzaklık, ortalama işlem
büyüklüğü), spot mumlardan (spot / vadeli hacim, spot alış payı), emir defterinden (2023+: alış / satış derinliği oranı)
ve saat / günden. En güçlüsü **son 15 dk'da piyasa emriyle alışların hacimdeki payı** (düşükse satıcılar baskın: zorla
satış izi, vadeli-spot farkının akrabası):

| Son 15 dk'da piyasa alış payı | İşlem başı net: seçim (2020-01 → 2023-10) | Doğrulama (2023-11 → 2026-11) |
|---|---|---|
| ≤ 0.38 | +%0.47 (1.054 işlem) | +%0.80 (284) |
| 0.38 - 0.42 | +%0.33 (1.110) | +%0.49 (488) |
| 0.42 - 0.47 | +%0.23 (2.165) | +%0.07 (1.034) |
| 0.47 - 0.50 | +%0.11 (1.261) | +%0.12 (458) |
| > 0.50 | +%0.10 (837) | −%0.10 (269) |

Ayrım 7 yılın 7'sinde aynı yönde ve 15 dk düşüşü ile vadeli-spot farkı sabitken de sürüyor (tam boy, fark > −%0.5: alt
üçte bir +%0.25 / +%0.54, üst üçte bir +%0.04 / +%0.20). Son 5 dk'da %4+ düşüş (+%0.76 / +%1.14) ve hacim sıçraması da
güçlü ama büyük ölçüde 15 dk düşüşüyle (rapor 14) örtüşüyor; emir defteri oranı, mum şekli, saat ve gün tutarsız.

**Boy kuralı olarak (tam protokol):**

| Kural | 71 hesap: 12 ay ortanca | %60'ı aşan düşüş | Kill-switch |
|---|---|---|---|
| Şimdiki (teminat %95) | +%1.034 | 8 | 0 |
| Alış payı ≤ 0.40 → boy ×1.3 (yalnız tam boy, fark derinse ek yok) | +%1.189 (10 çekilişin 10'unda iyi) | 15 | 3 |
| Aynısı, teminat %80 / %85 / %88 / %90 | +%1.001 / +%1.069 / +%1.190 / +%1.156 | 2 / 10 / 11 / 14 | 0 / 0 / 0 / 1 |
| Kıyas, kuralsız: teminat %88 / %100, tüm boy ×1.1 / ×1.15 | +%931 / +%1.097 / +%1.111 / +%1.184 | 5 / 9 / 12 / 18 | 0 / 1 / 2 / 4 |
| 24 USDT: şimdiki / alış ≤ 0.40 ×1.3 / tüm boy ×1.3 | +%1.480 / +%2.016 / +%2.027 | 25 / 33 / 39 | 6 / 6 / 10 |
| Son 5 dk ≥ %4 → ×1.3 / ≥ %2.6 → ×1.3 | +%1.056 / +%1.142 | 14 / 20 | 2 / 3 |
| Fark derinse Kâr Al +%10 | +%951 | 9 | 2 |

Kural kârı artırıyor ama düşüşü de neredeyse aynı oranda: aynı riskte düz büyütmeden yalnızca %0-8 iyi ve bu fark
çekilişler arasında oynuyor (teminat %85'te kuralsızla aynı). 24 USDT'de minimum emir tutarı yüzünden sonuçlar sıçramalı
(tüm boy ×1.15 ortancayı düşürüp düşüşü 25 → 42'ye çıkarıyor). Ek risk karşılığı kâr, kaldıraç / teminatla da alınabiliyor;
bu yüzden ayar olarak eklenmedi.

**Seçim sırası (aynı dakikada birden çok sinyal; sinyallerin %82'si böyle gelir).** Şimdiki sıra (çöküş şiddeti) +%1.034,
rastgele sıra +%411: seçim kârın büyük kısmını belirliyor. Alış payına göre +%570, vadeli-spot farkına göre +%857, 15 dk
düşüşüne göre +%894, son 5 dk düşüşüne göre +%1.071 (10 çekilişin 5'inde iyi), şiddet × alış payı / fark / 5 dk karışımları
+%963 … +%1.074. Şimdiki sıra korunuyor.

**Rapor 18'in tek-kural satırları (A'da şimdikinden yüksek görünenler) 71 hesapta:** ek pozisyon başabaşı +%0.6 → +%871
(%60'ı aşan düşüş 14), zaman stopu 120 dk → +%881, zarardan sonra bekleme 8 saat → +%1.044 (10), durulmuşsa boy %50 →
+%1.036 (10), durulmuş eşiği %3 → +%918, düşüşte küçültme kapalı → +%1.139 ama düşüş 33 / kill-switch 6, küçültme eşiği
%40 → +%1.035 (14), ek pozisyon ilkinin %8 / %25 / %33'ü → +%1.086 (24) / +%965 / +%867. Tek çekilişli A farkı şanstı;
şimdiki ayarlar en iyisi.

**Gerçek giriş maliyeti (aggTrades: alıcı / satıcı başlatan işlem ayrımıyla; 350 coin-gün, 40 coin, 3.435 işlem, BTC /
ETH hariç).** Piyasa alış emrinin dolumu = mum kapanışından 0.6 sn sonraki ilk alıcı başlatan işlem:

- **Backtest varsayımı doğru:** dolum kapanışa göre ortalama +%0.043 (ortanca +%0.018); backtest +%0.04 sayıyor. Yıl yıl
  2020 +%0.101, 2021 +%0.024, 2022 +%0.010, 2023 +%0.007, 2024 +%0.023, 2025 +%0.016, 2026 +%0.055; fark derinken
  +%0.109 (çöküş sertken alış-satış aralığı geniş). Canlıdaki 9 girişin +%0.084'ü 2026 ortalamasına yakın; örnek az.
- **Bekleyen (maker) alış emri alış tarafında:** 1-3 sn'de işlemlerin %62-73'ünde doluyor (altına işlem düşerse), ama
  dolanlar zayıf işlemler (+%0.06), dolmayanlar güçlüler (+%0.17-0.23). Dolmazsa piyasa emriyle girmek işlem başı
  +%0.03 (seçim +%0.04, doğrulama ~0); dolmazsa vazgeçmek ~0. Karmaşıklığına değmiyor.
- **Fiyat tavanı zararlı:** dolum kapanışın %0.1-0.5 üstündeyse girmemek işlem başı −%0.02 … −%0.06; pahalı dolan işlemler
  en iyileri (+%0.5 … +%1.7: dönüş başlamış).

Rapordaki "+1.0e+05%" gösterimi kaldırıldı: büyük yüzdeler artık tam sayı ("+100512%"), satırlar karşılaştırılabiliyor.

**İkinci tur: yapı ve çıkış fikirleri (aynı protokol; 12 ay ortanca / %60'ı aşan düşüş / kill-switch; şimdiki +%1.034 /
8 / 0).** Yine kural eklenmedi:

| Fikir | Sonuç | Neden elendi |
|---|---|---|
| Yavaş çöküş (en güçlü pencere 4 saat; işlem başı +%0.18 / +%0.01, 1 saatlikler +%0.27 / +%0.29): boy %50 / %33 | +%900 / +%849, düşüş 4 / 4 | Kâr ve risk birlikte düşüyor: kuralsız teminat %88 ile aynı (+%931, 5) |
| Yavaş çöküşte ek pozisyon açma / hiç girme | +%966 (7) / +%754 (4) | Aynı eğri üstünde ya da kötü |
| Ek pozisyonlarda Kâr Al +%8 / +%10 | +%1.026 (10, 2) / +%1.057 (11, 1) | Fark yok, düşüş artıyor |
| Son 10 işlem zararda → boy ×0.7 / kârda → ×1.3 | +%879 (4) / +%1.085 (19, 1) | Teminatı azaltıp artırmakla aynı |
| Küçük boylu (durulmuş / yalnız çöküş) pozisyon ilk pozisyonun yerini ve ek pozisyon kapısını kilitlemesin | +%860 (35, 8); 24 USDT +%956 (42, 8) | Açık riski büyütüyor: küçük pozisyonun yuvayı tutması koruyucu |
| Çöküş öncesi oynaklığa göre başabaş (sakin / orta coinlerde tetik +%2, işlem başı +0.13 / +0.32 puan) | +%686 … +%921, düşüş 14-18 | Uzun kalan pozisyonlar yuvaları tutuyor |
| Saat (2 saatlik dilimler), sinyal yaşı (çöküş kaç dakikadır sürüyor), 30 günlük eğilim | — | İki dönemde tutarsız |
| Vadeli-spot farkının son 5 dk'da açılması (en hızlı beşlik +%0.71 / +%1.37, 7 yılın 7'si) | — | Büyük ölçüde farkın kendisi; şimdiki %130 kuralı bunu zaten alıyor |

İşlem başı "ya şöyle çıksaydı" denemeleri (yuva etkisi olmadan) uzun tutmayı hep iyi gösteriyor; tam sistemde ise
pozisyonlar yuvaları kilitleyip zarar keslerini üst üste bindirdiği için hep kaybettiriyor (rapor 15'teki başabaş bulgusuyla
aynı).

**Fitil avcısı (yeni strateji fikri, eklenmedi).** Her coinde bir önceki dakika kapanışının %d altına bekleyen alış emri:
dakika içinde iğne atıp aynı dakikada geri dönen fiyatı (kapanışta sinyal çıkmaz) yakalar. 1 dk mumlarla, coin başına tek
pozisyon, felaket zarar kesi ve Kâr Al / süre çıkışıyla (kaldıraçsız, net): %8 altı + Kâr Al +%10 + zarar kes −%15 + 60
dk → olay başı +%2.8 / +%2.7 (yılda ~38 olay), %10 altı → +%3.6 / +%2.9 (~22 olay); yıllar 6/7 artı ama 2025 −%4 … −%7
(10 Ekim 2025'te iğneler %50'ye indi), zarar kesi olmadan 60 dk içinde en kötü %10'luk dilim −%23 … −%40. Eksikleri:
bekleyen emirler borsada teminat ayırttığı için ana stratejiyle çakışıyor (24 USDT'de 20 coine emir koymak teminatın
çoğunu bağlar), dakika içi sıra bilinmiyor (saniyelik veriyle sınanmalı), ani çöküşte stop çok kötü dolabilir.

#### Rapor 18 araştırması, üçüncü tur: birleşik kalite puanı ve hibritler (Kasım 2026)
Tek tek ölçüler boyu büyütüp küçültmekte zayıf kaldı; birleşince güçlü bir ayırıcı oluyor. **Kalite puanı:** yedi ölçünün
her biri 2020-01 → 2023-10 çöküş sinyallerine göre yüzdelik sıraya çevrilir, işaretlenir (yüksek = iyi) ve ortalaması
alınır: çöküş şiddeti (sinyal puanı), vadeli-spot farkı, son 15 dk piyasa alış payı, son 5 ve 15 dk düşüş, hacim oranı,
satış hacmi oranı. İşaretler, tablolar ve kesimler yalnız seçim döneminden; doğrulama dönemi hiç kullanılmadı.

| Puan beşliği (2020-2023 sinyallerine göre) | İşlem başı: seçim (2020-01 → 2023-10) | Doğrulama (2023-11 → 2026-11) |
|---|---|---|
| 1 (en zayıf) | −%0.21 (341 işlem) | −%0.23 (202) |
| 2 | +%0.03 (503) | +%0.07 (268) |
| 3 | +%0.06 (948) | −%0.12 (354) |
| 4 | +%0.16 (1.606) | +%0.08 (609) |
| 5 (en güçlü) | +%0.44 (3.029) | +%0.54 (1.100); 7 yılın 7'sinde +%0.40 … +%0.64 |

Alt üç beşlik (en zayıf %60) ortalamada +%0.00 / −%0.08, üst iki +%0.34 / +%0.38. Tam protokol (10 çekiliş, 71 aylık
başlangıç; 12 ay ortanca / %60'ı aşan düşüş / kill-switch):

| Kural | 4.000 USDT | 24 USDT |
|---|---|---|
| Şimdiki | +%1.034 / 8 / 0 | +%1.480 / 25 / 6 |
| **En zayıf %60 → boy %60** | **+%1.097 / 7 / 0** (10 çekilişin 9'unda iyi) | **+%1.554 / 25 / 6** (8'inde iyi) |
| En zayıf %60 → boy %50 / %40 | +%1.110 / 8 / 0 · +%1.082 / 8 / 0 | +%1.549 / 26 / 6 |
| En zayıf %40 → boy %50 / en zayıf %80 → boy %70 | +%1.077 / 8 / 0 · +%967 / 8 / 0 | |
| 9 ölçülü (+ fark değişimi, çöküş öncesi oynaklık) / 5 ölçülü puan, en zayıf %60 → %50 | +%1.081 / 8 / 0 · +%1.028 / 6 / 0 | +%1.463 / 26 / 6 (9 ölçü) |
| Zayıflara hiç girmeme (en zayıf %60 / %40 / %20) | +%1.068 / 13 · +%943 / 8 · +%975 / 8 | |
| Yalnız puan (eski üç boy kuralı kapalı) | +%1.087 / 36 / 4 | |
| Puana göre sıra (şiddet yerine) | +%792 / 6 / 0 | |

Zayıf işlemleri küçültmek riski azaltıp yuvaları ve teminatı güçlülere bırakıyor; hiç girmemek ise ilk pozisyon yerini
güçlülere açıp toplam riski büyütüyor. Resmi motorla (sinyaller yeniden üretildi) iki çekilişte A: 3,84 → 4,07 milyon
(düşüş %42.0 → %40.5) ve 3,24 → 3,47 milyon.

**Hibritler (puan ×0.5-0.6 ile birlikte; 4.000 USDT):**

| Hibrit | 12 ay ortanca / %60+ düşüş / kill-switch | Sonuç |
|---|---|---|
| + vadeli-spot farkı %150 | +%1.132 / 10 / 0 | Düşüş artıyor |
| + en güçlü beşlik ×1.15 | +%1.193 / 15 / 2 | Kaldıraç gibi |
| + yavaş çöküş ×0.5 / + son 10 işlem zararda ×0.7 | +%999 / 4 · +%922 / 1 | Risk ve kâr birlikte düşüyor |
| + son 10 işlem ×0.7 + 8x | +%1.578 / 16 / 2 | Düşüş iki katı |
| + 7x + düşüşte küçültme 20 / 50 | +%1.136 / 6 / 0 | |
| + 7x + küçültme 20 / 50 + aynı dakikada önce son 5 dk'da en çok düşen | +%1.338 / 9 / 1 | Kırılgan: küçültme 25 / 50 → +%1.045, 20 / 60 → +%1.114 (17), 30 / 60 → +%1.052 (20); 24 USDT +%1.324 / 14 / 5 |
| + fitil avcısı (%8 / %10, boy ×0.25-0.5, boşken / her yuvada) | +%797 … +%952 | Fitil dolumu çöküşün başında ilk pozisyon yerini kapıyor; kapmasa da kötü |
| Kural yokken 7x + küçültme 20 / 50 (+ sıra) | +%1.022 / 10 · +%1.024 / 10 | Kazanç puandan geliyor |
| + aynı dakikada önce son 5 / 10 dk'da en çok düşen (6x) | +%1.160 / 6 / 0 · +%1.135 / 7 / 0 (10 çekilişin 7-8'inde iyi) | Eklenmedi: kural yokken etkisiz (+%1.071), 15 dk'ya göre sıra kötü (+%894); 24 USDT +%1.670 / 16 / 5 ama en kötü çeyrek +%314 → +%234 |

- **Eklenen ayar:** `FUTURES_QUALITY_SIZE_PCT` (varsayılan 100 = kapalı; önerilen 60) ve `FUTURES_QUALITY_CUT_PCT` (60;
  40 seçilebilir). Telegram: 🌊 Dalga modu → 🧮 Kalite puanı. Puan canlı botta ve backtestte aynı fonksiyonla (strategy.
  quality_score) ve aynı sabit tablolarla hesaplanır; yeni ölçüler (son 5 dk düşüş, son 15 dk piyasa alış payı) zaten
  çekilen 5 dk mumlardan gelir, vadeli-spot farkı için spot fiyatı alınır (alınamazsa o ölçü orta sayılır).
- **Sınırlar:** kazanç küçük (+%5-7) ama düşüşü artırmıyor; puan 2020-2023'e göre ayarlı, piyasa değişirse zayıflayabilir.

#### Rapor 19 araştırması: kalite puanını yapıya bağlamak, fonlama oranı, büyük hesap kuralları (Kasım 2026)
Baz: rapor 19'un ayarı (vadeli-spot farkı %130 + kalite puanı %60 / %60), 10 çekiliş, 71 aylık başlangıç (12 ay ortanca /
%60'ı aşan düşüş / kill-switch). 4.000 USDT'de şimdiki +%1.097 / 7 / 0, 24 USDT'de +%1.554 / 25 / 6.

| Hibrit (kalite puanı + …) | 4.000 USDT | 24 USDT |
|---|---|---|
| Ek pozisyon kapısı: en güçlü %40 için ≥8 coin (şimdi ≥10) | +%1.092 / 4 / 0 | |
| En güçlülerde zarar sonrası bekleme yok | +%765 … +%938 / 17-20 | |
| Zayıfta hızlı çıkış (zaman stopu 25 dk / başabaş +%0.8), güçlüde uzun (zaman stopu ×1.5) | +%1.072 / +%1.001 / +%893 | |
| 5. pozisyon yalnız en güçlü %20 | +%1.116 / 7 / 0 (8/10) | |
| **5. ve 6. pozisyon yalnız en güçlü %20** | **+%1.317 / 8 / 0 (9/10)**, işlem +%17 | +%1.474 / 23 / 7 (kötü) |
| **Zayıf sinyal + son fonlama ≤ 0 → girme** | **+%1.194 / 6 / 0 (10/10)** | +%1.285 / 26 / 6 (kötü) |
| Fonlamadan bağımsız (her sinyal) fonlama ≤ 0 → girme | +%675 | |

**Fonlama oranı:** girişten önceki son ödenmiş fonlama (Binance arşivi). Negatif ya da düşük fonlamada (açıklar kalabalık:
likidasyon zinciri değil, düşüş trendi) dönüşler zayıf; kalite puanı zayıf ve fonlama düşükken işlem başı iki dönemde de
eksi (−%0.06 / −%0.06). Tek başına süzgeç olarak kötü, kalite puanıyla birlikte iyi.

**Neden hesap büyüklüğüne bağlı:** 4.000 USDT'de pozisyonlar hesap büyüdükçe emir defteri derinliğiyle sınırlanır
(`FUTURES_DEPTH_CAP_PCT`) ve teminatın bir kısmı boşta kalır: ek yuvalar onu en güçlü sinyallere verir, zayıf sinyali
atlamak yuvayı güçlüye bırakır. 24 USDT'de sınır yok; ek yuva yalnızca toplam riski büyütür. Bu yüzden iki kural
gerçekleşen bakiye eşiğiyle açılır:

| Büyük hesap kuralları (ikisi birden) | 4.000 USDT | 24 USDT: 12 ay / yıllık getiri seçim / doğrulama / A |
|---|---|---|
| Kapalı | +%1.097 / 7 / 0 | +%1.554 / 25 · +%1.785 / +%1.069 · 3,00 milyon |
| Bakiye ≥2.000 / ≥5.000 / ≥10.000 USDT | +%1.349 / 10 / 1 · **+%1.423 / 8 / 0** · +%1.389 / 10 / 0 (hepsi 10/10) | ≥2.000: +%1.554 / 22 · +%1.902 / +%1.210 · 3,59 milyon |
| ≥5.000: yalnız ek yuva / yalnız fonlama / +1 yuva / ek yuva en güçlü %40'a | +%1.278 · +%1.199 · +%1.219 · +%1.255 | |

24 USDT ile başlayan hesap ilk yıl eşiğe ulaşmaz (12 ay ortancası değişmez); büyüdükçe kurallar devreye girer ve çok
yıllık getiriyi artırır.

- **Eklenen ayar:** `FUTURES_BIG_ACCOUNT_USDT` (varsayılan 0 = kapalı; önerilen 5000). Telegram: 🌊 Dalga modu → 🏦 Büyük
  hesap. Canlıda: dört yuva doluyken de taranır ama yalnız en güçlü %20'lik sinyal ek yuvaya girer (en fazla 2 ek
  pozisyon, boştaki teminatla sınırlı); zayıf sinyalde son ödenmiş fonlama Binance'ten istenir (alınamazsa girilir).
  Backtest fonlama oranlarını aylık arşivden okur (ilk çalıştırmada indirilir). Tek pozisyon modunda etkisiz.
- **Sınırlar:** kazanç büyük hesapta; 24 USDT'de ancak hesap 5.000 USDT'yi geçince etkili olur.

#### Rapor 20 araştırması: büyük hesapta kapasite, ağırlıklı puan, en küçük emre yuvarlama, durgunluk çıkışı (Kasım 2026)
Baz: rapor 20'nin ayarı (fark %130 + kalite %60 + büyük hesap ≥5.000), 10 çekiliş, 71 aylık başlangıç (12 ay ortanca /
%60'ı aşan düşüş / kill-switch). 4.000 USDT'de şimdiki +%1.423 / 8 / 0 (A 4,13 milyon); 24 USDT'de +%1.554 / 20 / 6.

| Fikir | 4.000 USDT | 24 USDT | Sonuç |
|---|---|---|---|
| Büyük hesapta en güçlü %20'ye derinlik payı %15 / %20 (şimdi %10) | +%1.372 / +%1.381, düşüş 8 (A 4,56 / 4,73 milyon) | A 3,53 → 4,06 milyon | A büyüyor, 12 ay ortancası aynı; eklenmedi (var olan `FUTURES_DEPTH_CAP_PCT` ile denenebilir) |
| Herkese derinlik payı %12.5 | +%1.310 | | |
| Bakiye ≥20.000 / ≥50.000'de güçlüye +4 yuva | +%1.303 / +%1.314 | | Kötü |
| Büyük hesapta güçlü ek pozisyon ×2 boy | +%1.513 ama düşüş 19 | | Risk |
| Büyük hesapta zayıfları küçültmemek | +%1.399 | | |
| Ağırlıklı kalite puanı (şiddet 0.31, fark 0.22, 5 dk 0.21, 15 dk 0.18 …) | +%1.058 / 10 / 1 | +%1.336 | İşlem başı ayrım keskin ama eşikler kayınca sistem bozuluyor |
| Coin hafızası (son 5 / 10 işlemin ortalaması) | | | U biçimli: iki uç da iyi (oynaklık), işe yaramaz |
| Çöküşün hızlanması (son 5 dk / son 15 dk) | | | 2020-2023'te tutarsız |
| Durgunluk çıkışı: M dk'da +%X görmediyse çık (10-20 dk, %0.3-0.8; yalnız ilk / ek) | +%917 … +%1.306 | +%1.088 / +%1.527 | Kötü |
| **Güçlü sinyalde en küçük emre yuvarlama** (en güçlü %40 / %20) | +%1.426 (etkisiz) | **+%1.653 / 20 / 5** (9/10) · +%1.622 (8/10) | **Eklendi** |

**En küçük emre yuvarlama:** küçük hesapta ek pozisyonlar ve küçültülmüş pozisyonlar Binance'in en küçük emir tutarının
(çoğu coinde 5, ETH'de 20 USDT) altında kalıp pas geçiliyor (canlıda 20 Kasım'daki ETH sinyali böyle kaçtı). Önceki
araştırmada herkesi en küçük tutara yuvarlamak sonucu biraz kötüleştirmişti, çünkü atlananlar çoğunlukla zaten
küçültülmüş zayıf sinyallerdi. Yalnız kalite puanı en güçlü %40'taki sinyalleri yuvarlamak 24 USDT'de 12 ay ortancasını
+%1.554 → +%1.653 yapıyor (10 çekilişin 9'unda iyi), %60'ı aşan düşüş aynı (20), kill-switch 6 → 5. 4.000 USDT'de en
küçük tutar nadiren sınırladığı için etkisiz.

- **Eklenen ayar:** `FUTURES_QUALITY_ROUNDUP` (varsayılan false; küçük hesapta önerilen true). Telegram: 🌊 Dalga modu →
  🔼 Güçlü sinyalde en küçük emre yuvarla. Canlıda miktar en küçük tutarın %5 üstüne çıkarılır (yuvarlama ve fiyat
  oynaması payı); boşta teminat yetmezse eskisi gibi pas geçilir; pozisyon mesajında "en küçük emir tutarına yuvarlandı"
  yazar. Backtest başlığında yuvarlanan işlem sayısı ve "tek kural değişince" satırı.

#### Rapor 22 araştırması: kısmi Kâr Al, koşucu, zaman stopunu uzatma ve 24 saat freni (Kasım 2026)
Baz: rapor 22'nin ayarı (fark %130 + kalite %60 + büyük hesap ≥5.000 + güçlü sinyalde yuvarlama), 10 çekiliş, her ayın
1'inde başlayan 71 hesap (12 ay ortanca / %60'ı aşan düşüş / kill-switch). 4.000 USDT'de şimdiki +%1.426 / 8 / 0, 24
USDT'de +%1.653 / 20 / 5. Bu turda daha önce hiç denenmemiş yapılar sınandı: pozisyonun bir kısmını erken ya da geç
kapatmak, Kâr Al'dan sonra devam etmek, çıkış emrinin türü, yuva ve bekleme kuralları, kısa süreli zarar freni.

| Fikir (4.000 USDT, 6x) | 12 ay ortanca / %60+ düşüş / kill | Sonuç |
|---|---|---|
| Kâr Al'dan sonra aynı fiyattan short (dönüşün sönmesine) | İşlem başı −%0.5 … −%1.9 (48 çıkış ayarının hepsi, iki dönemde de) | Elendi: Kâr Al'dan 2 saat sonra fiyat ortanca %3.2 daha yukarıda |
| Kısmi Kâr Al: pozisyonun %33-50'si +%2-4'te, kalanı Kâr Al 6-8 | +%1.035 … +%1.204 | Kötü |
| Koşucu: Kâr Al'da %20-50 kalır (başabaş stopu, hedef +%10-25, +60-120 dk); yuvayı tutarak / tutmadan | +%1.142 … +%1.424 / +%1.209 … +%1.359 | Kötü (aşağıdaki not) |
| Zaman stopunda limit (maker) emirle çıkış, dolmazsa 1-2 dk sonra piyasa | +%1.261 / +%1.337 | Kötü: dolmayanlar fiyatın düştüğü işlemler |
| Dalgada yeniden girişi büyütmek ×1.3 / ×1.6 | +%1.423 / 12 · +%1.507 / 30 | Kaldıraç gibi |
| Son yuvayı zayıf sinyale kapatmak | +%1.295 | Kötü |
| Zarar sonrası bekleme yalnız zarar kesten sonra (başabaştaki küçük eksi saymaz) | +%1.254 | Kötü: o bekleme de koruyor |
| Kaliteye göre zarar kes (zayıf %4, güçlü %5.5) / Kâr Al (zayıf %5, güçlü %8) | +%1.061 / +%1.130 | Kötü |
| Zaman stopunda +%3'teyse stop +%2'ye, 15-90 dk daha tut | +%1.507 … +%1.581 (9/10); komşular (tetik 2.5 / 4, stop 1.5-3) +%1.241 … +%1.541; 24 USDT 30 / 60 dk +%1.916 / +%1.632 | Eklenmedi (aşağıdaki not) |
| **24 saat freni** (aşağıda) | | **Eklendi** |

**Koşucu.** İşlem başı ön elemede çok iyi görünüyordu: Kâr Al'a değen işlemlerde pozisyonun bir kısmını başabaş stopuyla
+%15 hedefe bırakmak, Kâr Al işlemi başına +%1.3 ek getiri (seçim +%0.9 / doğrulama +%2.4, 7 yılın 7'sinde artı). Tam
sistemde ise koşucu yuvayı, coini ve teminatı tuttuğu için işlem sayısı %3-11 düştü; aynı coindeki yeniden girişler
(çöküş sürerken en kârlı işlemler) kaçtı. Yuva saymayan biçimi de kötü.

**Zaman stopunu uzatma** dört ayrı ölçümde (4.000 / 24 USDT, freni olan / olmayan) artı çıktı, ama yalnız "+%3'te stop
+%2" hücresinde; tetiği ya da stopu yarım puan oynatınca kazanç dağılıyor. Yapısı (fiyat +%3'teyken stopu 1 puan alta
çekmek) saniyelik veride zararlı çıkan izleyen stopa ("+3 / 1": 1 dk mumda +%0.04, saniyelik oynatmada −%0.06) çok
benzediği için 1 dk motorun iyimserliği olabilir. Eklenmedi.

**24 saat freni (yeni).** Zararlar gün içinde kümeleniyor: çöküş dalgası derinleşirken birkaç pozisyon art arda zarar
kesiyor (en kötü günler −%41 … −%65). Düşüşte küçültme (tüm zamanların zirvesi) bunu ancak %30 kayıptan sonra ve
haftalarca süren bir küçülmeyle karşılıyor. Fren son 24 saatin (kapanışlardaki) zirvesine bakıyor: sermaye ondan %X
aşağıdaysa yeni pozisyonlar %Y boy; sermaye toparlanınca ya da zarar 24 saatten eskiyince tam boy (bir sonraki dalga tam
boyla başlar).

**4.000 USDT'de (esas ölçü; 10 çekiliş, her ayın 1'inde başlayan 71 hesap: 12 ay ortanca / %60'ı aşan düşüş /
kill-switch, parantezde 10 çekilişin kaçında şimdikinden iyi; alt çeyrek = 71 hesabın 12 ay getirisinin alt çeyreği):**

| Kaldıraç ve fren (eşik %10) | Fren yok | Fren → %40 | Fren → %50 | Fren → %60 | Fren → %70 |
|---|---|---|---|---|---|
| 5x | +%1.029 / 2 / 0 | | | | |
| **6x (şimdiki)** | **+%1.426 / 8 / 0**, alt çeyrek +%490 | | +%1.062 / 0 / 0 | | +%1.205 / 0 / 0 |
| 7x | +%1.692 / 24 / 2 | +%1.468 / 0 / 0 | **+%1.605 / 2 / 0** (7/10) | +%1.637 / 10 / 0 | +%1.642 / 12 / 0 |
| 8x | +%1.971 / 40 / 8, alt çeyrek +%198 | +%1.694 / 9 / 0 | **+%1.841 / 12 / 0** (10/10), alt çeyrek +%617 | +%2.004 / 19 / 2 | +%1.941 / 21 / 2 |
| 9x | +%1.949 / 46 / 13, alt çeyrek +%76 | +%1.913 / 16 / 2 | +%1.921 / 20 / 2 | | |

Komşular (4.000 USDT): 8x + fren → %50 eşik %8 / %12 / %15 +%1.743 / 9 / 1 · +%1.742 / 14 / 0 · +%1.744 / 14 / 0
(9/10); pencere 12 / 48 saat +%1.920 / 14 / 0 · +%1.706 / 13 / 0 (10/10); 7x + fren → %50 eşik %8 / %12 / %15
+%1.481 · +%1.477 · +%1.471 (düşüş 2); 6x'te hafif frenler (→ %70-80, eşik %10-20) +%1.109 … +%1.246, düşüş 0-6.

- **Aynı kaldıraçta fren bir güvenlik ayarıdır:** %60'ı aşan düşüş yaşayan hesap 6x'te 8 → 0, 7x'te 24 → 0-12, 8x'te
  40 → 9-21, kill-switch 8 → 0-2; bedeli 12 ay ortancasının %15-26'sı (6x: +%1.426 → +%1.062 … +%1.246).
- **Kâr, daha yüksek kaldıraçla birlikte gelir.** Aynı düşüş düzeyinde frenli eğri düz kaldıraçtan ~%20 yukarıda: %60+
  düşüş ~12 hesapta düz kaldıraç ~+%1.490, 8x + fren +%1.841; ~2 hesapta 5x +%1.029, 7x + fren +%1.605. 8x + fren
  %10 → %50 şimdikine göre: 12 ay ortancası +%29, %60+ düşüş 8 → 12, kill-switch 0, alt çeyrek +%490 → +%617, kayma 3
  katında doğrulama +%321 → +%348, son 12 ay +%252 → +%447. 7x + aynı fren: +%13, düşüş 8 → 2.
- **En iyi boy 4.000 USDT'de %50** (24 USDT'de %70-80 idi): büyük hesapta emir defteri pozisyonları zaten sınırladığı için
  daha güçlü fren gerekiyor. Varsayılan boy bu yüzden %50.
- **Maliyet stresi** (canlı giriş dolumu +%0.084, 9 canlı girişin ortalaması; aggTrades'in 3.435 işlemlik ölçümü +%0.043
  ve backtest varsayımı +%0.04): 6x frensiz +%866 / 24 / 4, 8x + fren +%918 / 18 / 6, 7x + fren +%687 / 10 / 3, 5x
  frensiz +%644 / 14 / 2. Pahalı dolumda da aynı düşüşte frenli eğri yukarıda, ama şimdiki 6x'i kârda geçen yalnız 8x +
  fren (+%6); düşüş üstünlüğü kalıcı.
- **En kötü durum** (kötümser stop dolumu, fitilin yarısı; tek çekiliş): bütün ayarlarda hesaplar çöküyor; fren burada
  da yardım ediyor (12 ay ortancası 6x frensiz −%60, 7x + fren %10 → %60 −%6, 8x + fren −%52; kill-switch 36 → 24-33).
- **Bedeli:** 2020 başında başlayan tek hesap (A) frenle daha düşük biter (8x + fren: 4,14 → 3,64 milyon; 2020-2023
  dönemi yıllık getirisi +%456 → +%428, 2023-2026 +%466 → +%483): 2020-2021'in büyük dönüşleri zarardan hemen sonra
  geldiğinde fren onları küçük boyla karşılar. 8x'te likidasyon girişin ~%12 altında (6x'te %16.2).
- **A neden düşüyor (rapor 23, 8x + fren: A 4,52 → 3,39 milyon):** kaldıraç değil (8x frensiz A +%113.415, 6x
  frensiz +%113.023: hesap milyonlara çıkınca emir defteri pozisyonu sınırlıyor, kaldıraç A'yı değiştirmiyor). Fark
  tamamen 2021'in ilk yarısında açılıyor (0. çekiliş: Aralık 2020'de frenli hesap önde, 88 bin / 74 bin; Haziran 2021'de
  geride, 2,08 / 2,88 milyon). A'da fren yalnız 2020-2021'de çalışıyor (2.194 işlem); sonra hesap o kadar büyük ki
  bir günde %10 düşmüyor, fren bir daha devreye girmiyor ve aradaki fark kapanmıyor. Frenle küçülen işlemler o iki yılın
  en iyi işlemleri: zarar kümesinden hemen sonraki dalga girişleri, işlem başı +%0.44-0.48 (diğerleri +%0.06-0.12).
  B'de (1 Ocak'ta başlayan hesap) 8x + fren 2022-2026'nın beşinde de önde (rapor 22 → 23: 2022 +%134 → +%208, 2023
  +%350 → +%711, 2024 +%4.491 → +%4.985, 2025 +%1.830 → +%2.937, 2026 +%165 → +%231), ama bu her yılın tek bir
  başlangıç tarihi.
- **Piyasa dönemine göre** (71 aylık başlangıç başlangıç yılına göre gruplu; 10 çekiliş; 12 ay ortanca / %60'ı aşan
  düşüş / zararla biten hesap):

  | Ayar | 2020 başlangıçları (12) | 2021 (12) | 2022 (12) | 2023-2025 (35) |
  |---|---|---|---|---|
  | 6x, fren yok (eski) | +%45.826 / 0 / 0 | +%1.681 / 4 / 0 | +%74 / 1.5 / 2 | +%1.307 / 0 / 0 |
  | 8x, fren yok | +%47.133 / 6 / 0 | +%1.909 / 12 / 1 | +%26 / 7 / 5 | +%1.969 / 15 / 3 |
  | **8x + fren %10 / %50** | +%26.968 / 3 / 0 | +%1.570 / 3 / 0 | +%25 / 4 / 3 | **+%1.970 / 1 / 0** |
  | 7x + fren %10 / %50 | +%22.527 / 0 / 0 | +%1.271 / 0.5 / 0 | +%31 / 0 / 3.5 | +%1.644 / 0 / 0 |
  | 8x + fren %10 / %70 | +%36.535 / 4 / 0 | +%2.042 / 6 / 0 | +%39 / 6 / 3 | +%2.058 / 5 / 1 |

  Çöküşlerin ardından dönüşün geldiği olağan yıllarda (2023-2025) 8x + fren, 8x frensizle aynı kârı çok daha az düşüşle
  veriyor; eski 6x'e göre +%51. Geride kaldığı iki dönem var: 2020-2021'in pandemi çöküşü ve ardından gelen aşırı
  yükseliş (fren zarar kümesinden sonraki büyük dönüşleri yarım boyla alıyor) ve 2022'nin aylarca süren ayı piyasası
  (LUNA, FTX: yüksek kaldıraç zararı büyütüyor, fren bunu yalnız kısmen azaltıyor; 2022'de her ayar zayıf, en iyisi
  eski 6x). A, 2021'in olağanüstü ilk yarısının ölçüsü; bugün başlayan hesap için 71 hesap ve bu dönem tablosu daha iyi
  ölçü.
- **Raporda:** fren kapalıyken kaldıraç tablosunun sonunda "6x / 7x / 8x + 24 sa fren" satırları çıkar (tek çekiliş;
  araştırmada 0. çekiliş +%1.045 / 0 / 0, +%1.816 / 9 / 1, +%2.410 / 14 / 3; aynı çekilişte 6x frensiz +%1.581 / 15 / 2,
  rapor 22 ile aynı). Tek çekilişin %60+ düşüş sayısı oynaktır (6x frensiz 10 çekilişte 1-15).
- **24 USDT'de** (küçük hesap): 6x frensiz +%1.653 / 20 / 5; 8x + fren %10 → %50 +%1.910 / 19 / 4, → %60 +%2.095 /
  20 / 5; 7x + fren → %70 +%1.791 / 15 / 4.
- **Eklenen ayar:** `FUTURES_DAY_BRAKE_PCT` (varsayılan 0 = kapalı; önerilen 10) ve `FUTURES_DAY_BRAKE_SIZE_PCT`
  (varsayılan 50). Telegram: 🧯 Risk sigortaları → 🚦 24 saat freni (sayfada son 24 saatin zirvesi, şu anki düşüş ve
  sıradaki pozisyonun boyu yazar). Canlı bot her kapanışta sermayeyi durum dosyasına kaydeder (24 saatten eski
  kayıtlardan yalnızca en yenisi tutulur); /sermayeekle ile eklenen para kayıtlara da eklenir; pozisyon mesajında "24
  saat freni: … pozisyon %50 boy" yazar. Backtest aynı kuralı kullanır (resmi motor araştırma sonuçlarını birebir verdi);
  rapor başlığında 🚦 satırı, kaldıraç tablosunda fren satırları, tek kural tablosunda kapalı / eşik / boy satırları.
  Fren kaldıracı değiştirmez: önerilen kullanım `FUTURES_LEVERAGE=8` ile (daha az düşüş için 7).

#### Rapor 25 araştırması: freni inceltmek, ayı piyasası küçültmesi, yeni tabanda yeniden ayar (Kasım 2026)
Taban: rapor 25'in ayarı (8x + 24 saat freni %10 / %50, fark %130, kalite %60, büyük hesap ≥5.000, yuvarlama), **4.000
USDT**, 10 çekiliş, her ayın 1'inde başlayan 71 hesap (12 ay ortanca / %60'ı aşan düşüş / kill-switch / 12 ay sonunda
zararda biten). Şimdiki: +%1.841 / 12 / 0 / 3.

| Fikir | Sonuç | Karar |
|---|---|---|
| Frenden muafiyet: en güçlü %20 / %40, dalgada yeniden giriş | +%1.918 … +%2.002, düşüş 31-40, kill 6-9 | Kötü: frenin koruması kalkıyor |
| Fren yalnız ilk / yalnız ek pozisyonda | +%1.882 / 20 / 1 · +%1.736 / 28 / 6 | Kötü |
| İki kademeli fren (%10 → 70, %20 → 40 · %7 → 75, %15 → 45) | +%1.631 / +%1.665, düşüş 12 | Kötü |
| Oynaklığa göre boy (risk eşitleme, 0.6-1.4) | +%2.060 / 22 / 10, zararla biten 12 | Kötü |
| Yeni tabanda: zaman stopu 60 dk / ek 25 dk / en fazla 3 pozisyon / durulmuş < %3 | +%1.586 … +%1.856 | Kötü |
| Vadeli-spot boyu %150 / düşüşte küçültme kapalı | +%2.056 / 17 / 2 · +%2.092 / 27 / 3 | Kâr ve düşüş birlikte artıyor |
| Piyasa rejimine göre fren boyu (boğa %60-70, ayı %40) | +%2.025 … +%2.098, düşüş 18-21 | Kötü |
| **Ayı piyasası küçültmesi** (aşağıda) | | **Eklendi** |

**Ayı piyasası küçültmesi (yeni).** Önceki dönem tablosunda yeni ayar yalnız 2020-2021 coşkusunda ve 2022 ayısında
geride kalıyordu. Ayı dönemlerinde çöküş dönüşleri zayıf. Kural: BTC'nin girişten önceki günkü kapanışı N günlük
ortalamasının altındaysa yeni pozisyonlar küçük boy. Bir önceki günün kapanışı kullanılır (gün içinde bilinmeyen değer
yok). Sinyallerin %24'ü BTC 200 günlük ortalamanın altındayken geliyor.

| Ayar (8x + 24 saat freni) | 12 ay ortanca / %60+ / kill / zararda | 2020 / 2021 / 2022 / 2023-25 başlangıçları | Pahalı canlı dolum (+%0.084) |
|---|---|---|---|
| Şimdiki (düşüşte küçültme %30) | +%1.841 / 12 / 0 / 3 | +%26.968 / +%1.570 / +%25 / +%1.970 | +%918 / 18 / 5.5 / 9 |
| + ayı100 ×0.75 (küçültme %30) | +%1.653 / 3 / 0 / 3 | | |
| **+ ayı100 ×0.75, küçültme %40** | +%1.822 / **2.5** / 0 / 2 | +%27.119 / +%1.372 / +%71 / +%1.851 | +%899 / 14 / **3** / 7 |
| + ayı50 ×0.75, küçültme %40 | +%1.814 / 2 / 0 / 2 | | |
| **+ ayı100 ×0.75, küçültme kapalı (H1)** | **+%1.921** / 7.5 / 0 / 2 (7/10) | +%35.678 / +%1.640 / +%99 / +%2.000 | +%1.111 / 20 / 9 / 12 |
| H1, ayı50 / ayı150 / ayı200 | +%1.910 / 7.5 · +%1.845 / 19 · (200: kötü) | | |
| H1, ×0.65 / ×0.85 / ×0.5 | +%1.788 / 3.5 · +%1.946 / 15 · +%1.634 / 3 | | |
| H1 + vadeli-spot boyu %150 (H2) | +%2.013 / 11 / 1 / 2.5 (8/10) | +%38.039 / +%1.828 / +%100 / +%2.178 | +%1.218 / 23.5 / 9 / 12 |

- **Ne yapıyor:** sağlam bir risk azaltıcı. Kâr ve düşüş üzerindeki etkisi, eski "düşüşte küçültme"yle birlikte nasıl
  kullanıldığına bağlı: düşüşte küçültme %40'ta kalırsa kâr aynı, %60'ı aşan düşüş yaşayan hesap 12 → 2.5. Pahalı canlı
  dolumda da kill-switch 5.5 → 3. Düşüşte küçültme kapatılırsa (H1) kâr +%4, düşüş 12 → 7.5 ve dört dönemin dördünde
  şimdikinden iyi. Ama pahalı dolumda kill-switch 5.5 → 9, çünkü o koruma kalkıyor.
- 50 ve 100 günlük ortalama çalışıyor, 150-200 çalışmıyor. ×0.65-0.85 arası düzgün bir kâr / risk geçişi var. Doğrulama
  döneminde yıllık getiri +%483 → +%497 (küçültme %40) / +%504 (H1); 3 kat kaymada doğrulama +%348 → +%343 (küçültme %40,
  aynı) / +%377 (H1). Resmi motor araştırmayı birebir verdi; sinyallerin ayı işaretleri de araştırmayla aynı.
- **Eklenen ayar:** `FUTURES_BEAR_SIZE_PCT` (varsayılan 100 = kapalı; önerilen 75) ve `FUTURES_BEAR_SMA_DAYS` (100).
  Telegram: 🧯 Risk sigortaları → 🐻 (sayfada son ölçülen BTC rejimi yazar). Canlı bot BTC'nin günlük mumlarını günde
  bir kez Binance'ten alır; alınamazsa 10 dk sonra yeniden dener, o sürede boy değişmez. Pozisyon mesajında "Ayı piyasası
  (BTC 100 günlük ortalamasının altında): pozisyon %75 boy" yazar. Backtest BTC günlük kapanışlarını 5 dk arşivinden
  çıkarır (`attach_regime`). Rapor başlığında 🐻 satırı, tek kural tablosunda kapalı / boy / gün satırları ve kapalıyken
  "+ düşüşte küçültme kapalı" birleşimi.
- **Öneri:** sakin seçenek `FUTURES_BEAR_SIZE_PCT=75` + `FUTURES_DD_SCALE_PCT=40` (kâr aynı, büyük düşüş çok az). Kâr
  için `FUTURES_BEAR_SIZE_PCT=75` + `FUTURES_DD_SCALE_PCT=0` (H1).

#### Rapor 26 araştırması: sermaye koruması, destek bölgesi, kâr yastığı ve elenen bağlam ölçüleri (Kasım 2026)
Taban: rapor 26'nın ayarı (H1: 8x + 24 saat freni %10 / %50 + ayı piyasası %75, düşüşte küçültme kapalı; fark %130,
kalite %60, büyük hesap 5.000, yuvarlama), **4.000 USDT**, 10 çekiliş, her ayın 1'inde başlayan 71 hesap (12 ay ortanca /
%60'ı aşan düşüş / kill-switch / 12 ay sonunda zararda biten / alt çeyrek). Şimdiki: +%1.921 / 7.5 / 0 / 2 / +%580.

**Rapordaki "kill-switch 9" neden araştırmada 0?** Rapor tek çekiliş gösterir (0. çekiliş); araştırma tablosu 10
çekilişin ortancasıdır. H1'in 10 çekilişindeki kill-switch sayıları: 9, 2, 0, 2, 0, 0, 0, 2, 0, 0 (ortanca 0, ortalama
1.5). 0. çekilişte 2022-07 → 2023-03 arasında başlayan 9 hesap, henüz büyümemişken Haziran 2023 düşüşüne yakalanıyor.
Ortanca bu kuyruğu gizliyordu; bu turdan itibaren kill-switch için ortalama ve en kötü çekiliş de yazılıyor.

Bu turda yeni bağlam ölçüleri denendi: girişte BTC'nin kendi hareketi (son 5 / 15 / 60 / 240 dk), dalganın yönü
(genişliğin 15-60 dk önceki değeri), coinin önceki 1 / 7 / 30 günlük dibine uzaklığı. Ayrıca bakiyenin başlangıç
sermayesine göre konumu ve piyasa rejimine göre çıkış denendi.

| Fikir | Sonuç | Karar |
|---|---|---|
| BTC 15 dk'da yatayken (±%0.5; coin tek başına çöküyor) boy ×0.45-0.75 | İşlem başı güçlü ayrım (yatay +%0.02, diğerleri +%0.31; 7 yılın 7'sinde), ama 12 ay ortanca +%1.622 … +%1.865 | Elendi: zayıf ama kârlı işlemler, sakin dönemde küçültmek kârı düşürüyor |
| İlk pozisyonda genişlik artmıyorsa boy ×0.6-0.7 | +%1.754 … +%1.899 | Elendi |
| Dip kırılımı (7 günlük dibin %10+ altı; işlem başı +%1.0) → boy ×1.3 / ×1.6 | +%2.024 / 17 / 2 · +%1.873 / 25.5 / 11 | Kaldıraç gibi (risk birlikte artıyor) |
| Kâr yastığı tek başına: bakiye başlangıcın 2 katını geçince boy ×1.125 | +%2.150 / 12.5 / 0 (en kötü çekilişte 9) | Kaldıraç gibi; koruma + destekle birlikte eklendi (aşağıda) |
| Ayıda Kâr Al %5 (komşular %4.5 / %5.5) | +%1.993 (+%1.965 / +%1.894) | Küçük, komşularda tutarsız |
| Ayıda zaman stopu 30 dk / ayıda en fazla 3 pozisyon / kademeli ayı (50 ve 100 günlük) | +%1.446 / +%1.763 / +%1.805 | Kötü |
| **Sermaye koruması** (aşağıda) | | **Eklendi** |
| **Destek bölgesi** (aşağıda) | | **Eklendi** |
| **Kâr yastığı + koruma + destek (hibrit)** (aşağıda) | | **Eklendi** |

**Sermaye koruması (yeni).** H1'de düşüşte küçültme kapalı; büyümemiş hesap büyük bir düşüşte kill-switch'e kadar
inebiliyor. Kural: sermaye bota verilen sermayenin (ilk sermaye + /sermayeekle) %X altındayken (toplam zarar) yeni
pozisyonlar %Y boy. Ölçü zirve değil başlangıç olduğu için kârdaki hesabı hiç etkilemez.

| Koruma (toplam zarar → boy) | 12 ay ortanca / %60+ / zararda / alt çeyrek | Kill-switch: ortanca / ortalama / en kötü çekiliş |
|---|---|---|
| Yok (şimdiki) | +%1.921 / 7.5 / 2 / +%580 | 0 / 1.5 / 9 |
| **%30 → %60** | **+%1.935** / 6.5 / 2 / +%620 | **0 / 0.0 / 0** |
| %25 → %50 · %25 → %70 · %35 → %60 | +%1.837 · +%1.886 · +%1.912 | 0 / 0 / 0 · 0 / 0.2 / 1 · 0 / 0.2 / 2 |
| %30 → %50 · %30 → %70 · %40 → %50 | +%1.883 · +%1.916 · +%1.918 (alt çeyrek +%683) | 0 / 0 / 0 · 0 / 0.1 / 1 · 0 / 0 / 0 |

**Destek bölgesi (yeni).** İşlem başı ön elemede (C, sabit tutar) fiyatın coinin önceki 7 / 30 günlük dibine göre
yeri güçlü bir ayırıcı: dibin %10'dan çok altındaysa (kapitülasyon) +%1.0 (iki dönemde de, yeterli işlem olan 6 yılın
6'sında); dibin hemen altındaysa (dip yeni kırılıyor) ~0 ya da eksi (7 gün, 0-%2 altı: seçim −%0.17 / doğrulama
−%0.05; 7 yılın 6'sında eksi). Kural: fiyat önceki N günlük dibin altında ama en fazla %Z altındaysa boy %X. Dip =
sinyalden en az 1 saat önce kapanmış, son N gün içinde açılmış 1 saatlik mumların en düşüğü (çöküşün kendisi sayılmaz;
canlı bot aynı mumları Binance'ten saatte bir alır).

| Destek bölgesi | 12 ay ortanca / %60+ / zararda / alt çeyrek | Kill-switch (ort. / en kötü) | 3 kat kaymada doğrulama |
|---|---|---|---|
| Yok (şimdiki) | +%1.921 / 7.5 / 2 / +%580 | 1.5 / 9 | +%377 |
| **30 gün, dibin 0-%5 altı → %60** | **+%2.004 / 4.5 / 0.5 / +%733** (9/10) | 0.3 / 2 | +%406 |
| 0-%3 · 0-%8 altı (%60) | +%1.994 / 5.5 · +%1.996 / 6 | 0.3 / 2 · 0.2 / 2 | |
| %45 · %75 boy (0-%5) | +%2.001 / 3.5 / 0 · +%1.936 / 7.5 / 2 | 0.2 / 2 · 0.5 / 2 | +%425 · +%399 |
| 14 gün · 7 gün (0-%3, %50) | +%1.935 / 1.5 · +%1.918 / 2.5 | 0.3 / 2 · 0.8 / 5 | |

**Birlikte (H3 = koruma %30 / %60 + destek 30 gün / %5 / %60) ve maliyet stresi.** Resmi motor araştırmayı birebir
verdi (ölçüler de resmi `attach_support` ile %99.4 aynı bölge).

| Ayar | Normal maliyet: 12 ay ortanca / %60+ / kill (ort. / en kötü) / zararda / alt çeyrek | Canlıda ölçülen pahalı dolum (+%0.084) |
|---|---|---|
| Şimdiki (H1) | +%1.921 / 7.5 / 1.5 / 9 / 2 / +%580 | +%1.111 / 20 / **kill ortanca 9** / zararda 12 |
| **H3** | +%1.938 / **4.0 / 0 / 0 / 0** / +%765 | **+%1.281 / 13.5 / kill ortanca 0 (en kötü 3)** / zararda 4 |
| **H3 + kâr yastığı** (2 katında %112.5) | **+%2.195** / 9.0 / 0 / 0 / 0.5 / +%656 (10/10) | **+%1.515 / 21 / kill ortanca 0 (en kötü 3)** / zararda 4 |
| H3 + 9x | +%2.224 / 10.5 / 0.2 / 1 / 1.5 / +%748 (10/10) | +%1.422 / 28 / kill 4 / 7 |
| H3 + fark %150 | +%2.044 / 7.5 / 0.1 / 1 / 0 / +%700 | |
| H3 + ayıda Kâr Al %5 · + yastık | +%2.085 / 4.5 / 0 / 0 · +%2.325 / 8.5 / 0 / 0 | +%1.350 · +%1.513 (yastığa bir şey katmıyor) |

Kâr yastığının komşuları (H3 ile; 12 ay ortanca / %60+ / zararda, kill-switch hepsinde 0): 1.5 katında +%2.259 / 11 /
1.5, 3 katında +%2.146 / 7.5 / 0, 2 katında %125 boy +%2.357 / 13 / 1. 3 kat kaymada (0. çekiliş) 71 hesabın ortancası:
şimdiki +%961 (kill 9), H3 +%1.201 (kill 1), H3 + 9x +%1.584 (kill 5).

En kötü durum (kötümser stop dolumu, fitilin yarısı; 0. çekiliş): şimdiki 71 hesabın ortancası −%60, kill-switch 44;
H3 −%21, kill-switch 26; H3 + 9x −%60, 42.

- **Ne kazandırıyor:** H3 normal maliyette aynı kârı çok daha az riskle veriyor: kill-switch 10 çekilişin hepsinde 0,
  zararla biten hesap 0, alt çeyrek +%580 → +%765. Asıl fark canlıdaki gerçek dolum maliyetinde: şimdiki ayar orada 71
  hesabın 9'unda kill-switch'e takılıyor, H3'te ortanca 0 ve 12 ay ortancası +%15 yüksek.
- **Kâr için hibrit (H3 + kâr yastığı):** H3'ün kazandırdığı risk payı kâra çevriliyor. Yastık pozisyonu yalnız hesap
  bota verilen sermayenin 2 katına çıkınca büyütüyor; kâr kill-switch'e karşı yastık olduğu için kill-switch yine 0.
  Normal maliyette 12 ay ortancası +%14 (+%1.921 → +%2.195). Pahalı canlı dolumda +%36 (+%1.111 → +%1.515), kill-switch
  9 → 0. %60'ı aşan düşüş normal maliyette 7.5 → 9, pahalı dolumda 20 → 21 (aynı).
- **Düz 9x** de kâr getiriyor (normal maliyette +%16), ama pahalı dolumda kill-switch 4 ve kötümser stopta koruma
  kayboluyor; yastık aynı kârı daha güvenli veriyor. Önerilen kaldıraç 8x.
- **Eklenen ayarlar:** `FUTURES_GUARD_PCT` (varsayılan 0 = kapalı; önerilen 30) ve `FUTURES_GUARD_SIZE_PCT` (60);
  `FUTURES_SUPPORT_SIZE_PCT` (varsayılan 100 = kapalı; önerilen 60), `FUTURES_SUPPORT_DAYS` (30),
  `FUTURES_SUPPORT_ZONE_PCT` (5); `FUTURES_CUSHION_X` (varsayılan 0 = kapalı; önerilen 2) ve `FUTURES_CUSHION_SIZE_PCT`
  (112.5). Telegram: 🧯 Risk sigortaları → 📐, 🛡️ ve 🛏️ (sayfada bota verilen sermayeye göre şu anki toplam zarar /
  kaç kat olduğu ve 1 saatlik mumları alınan coin sayısı yazar). Canlı bot 1 saatlik mumları taramalar arasında saatte bir
  alır; alınamazsa boy değişmez. Pozisyon mesajında "Destek bölgesi: …" / "Sermaye koruması: …" / "Kâr yastığı: …"
  satırı. Backtest: `attach_support` (dipler 5 dk arşivden), rapor başlığında 📐 / 🛡️ / 🛏️ satırları, tek kural
  tablosunda çevre satırları, kaldıraç tablosunda "koruma yok / + koruma" satırı. Resmi motor üç kuralda da araştırmayı
  birebir verdi.
- **Öneri:** sakin seçenek H3 (`FUTURES_GUARD_PCT=30`, `FUTURES_SUPPORT_SIZE_PCT=60`): kâr aynı, risk belirgin az. Kâr için
  H3 + `FUTURES_CUSHION_X=2`. Kaldıraç 8x kalsın.

#### Rapor 27 araştırması: V dönüşü ve yeni tabanda elenen fikirler (Kasım 2026)
Taban: rapor 27'nin ayarı (H4 = rapor 26 ayarı + sermaye koruması %30 / %60 + destek bölgesi 30 gün / %5 / %60 + kâr
yastığı 2 kat / %112.5), **4.000 USDT**, 10 çekiliş, her ayın 1'inde başlayan 71 hesap (12 ay ortanca / %60'ı aşan düşüş /
kill-switch / 12 ay sonunda zararda biten / alt çeyrek). Şimdiki: +%2.195 / 9 / 0 (10 çekilişin hepsinde) / 0.5 / +%656.

| Fikir | Sonuç | Karar |
|---|---|---|
| Son büyük dalgadan geçen süre (birikmiş kaldıraç), BTC 30 günlük oynaklık rejimi, ETH / BTC (altcoin sezonu), aynı coinde tekrarlanan çöküş | İşlem başı kovalar iki dönemde tutarsız | Elendi |
| Yapısal zarar kes (son 15 dk'nın dibine göre) | Dibe uzaklık zarar kesleri öngörmüyor (ortanca %0.96 / %0.89) | Elendi |
| Dip kırılımına (30 g dibin %10+ altı) +2 ek yuva, ek pozisyon kapısından muaf | +%2.312 / 10 / 0; V + ayı ×0.85 ile pahalı dolumda kill-switch 4 | Elendi |
| Ayı küçültmesi ×0.85 (koruma varken gevşetmek) | +%2.347 / 10 / 0; V ile +%2.634, pahalı dolumda kill-switch 3 | Elendi (pahalı dolumda risk) |
| Fren 10 / 70 · fren 15 / 50 | +%2.350 / 18 · +%2.037 / 12.5 | Kâr ve düşüş birlikte · kötü |
| 7x + yastık ×1.25 · 7x + kademeli yastık · yastık yalnız ayı dışında | +%2.112 · +%2.130 · +%2.085 | Kötü |
| BTC yatayken Kâr Al %4.5 | +%2.265 | Küçük |
| **V dönüşü** (aşağıda) | | **Eklendi** |

**V dönüşü (yeni).** İşlem başı ön elemede fiyatın son 15 dakikanın en düşüğünden uzaklığı güçlü bir ayırıcı: %5+
yukarıdaysa +%0.57 (seçim) / +%0.55 (doğrulama), 7 yılın 7'sinde artı. Bu işlemlerin bir kısmı "çöküş durulmuş"
sayılıp %33 boyla açılıyordu (son 15 dk'daki düşüş %2.4'ten az: fiyat 15 dk önceki yerine dönmüş). Ama durulmuşların
hepsi aynı değil: dibe yakın olanlar ~%0 kazandırıyor (seçim −%0.07 / doğrulama −%0.04), %4-6 dönmüş olanlar +%0.37 /
+%0.88, %6+ dönmüş olanlar +%0.70 / +%0.32 (son dakikalarda sert satış ve hızlı toparlanma). Kural: fiyat son 15 dk'nın
dibinden %X yukarıdaysa durulmuş sayılmaz; %Y yukarıdaysa pozisyon büyük boy.

| Ayar | Normal maliyet: 12 ay ortanca / %60+ / kill / zararda / alt çeyrek | Pahalı canlı dolum (+%0.084) |
|---|---|---|
| Şimdiki (H4) | +%2.195 / 9 / 0 / 0.5 / +%656 | +%1.515 / 21 / 0 (en kötü 3) / 4 / +%405 |
| Yalnız muafiyet %3 · %4 | +%2.315 / 8 · +%2.258 / 8.5 | |
| Yalnız büyütme (%8+ → %125 · %150) | +%2.322 / 8 · +%2.426 / 7.5 / 0 / 0 / +%845 | · +%1.590 / 22.5 / 0 / 4.5 |
| Muafiyet %3 + %8+ → %125 | +%2.405 / 9.5 / 0 / 0.5 / +%767 (10/10) | +%1.544 / 22.5 / 0 / 4 / +%460 |
| **Muafiyet %3 + %8+ → %150** | **+%2.531 / 8 / 0 / 0 / +%911** (10/10) | **+%1.561 / 21.5 / 0 (en kötü 3) / 4 / +%481** |
| Komşular (muafiyet %4; eşik %6 / %10; ×2) | +%2.449 … +%2.538 (9-10/10) | +%1.545 |

Seçim / doğrulama yıllık getirisi +%437 / +%524 → +%454 / +%533; 3 kat kaymada doğrulama +%424 → +%428. Resmi motor
araştırmayı birebir verdi.

**Stres (0. çekiliş):** 3 kat kaymada 71 hesabın ortancası +%1.325 → +%1.647 (kill-switch 1 → 1). **Kötümser stop
dolumunda (fitilin yarısı; en kötü durum) ise V dönüşü riski artırıyor:** kill-switch 71 hesabın 23'ünden 40'ına
(muafiyet %3 + %125: 34; yalnız muafiyet %4: 26). V dönüşü işlemleri en oynak anlarda açılıyor; stoplar çok kötü
dolarsa büyük pozisyon daha çok kaybettirir. Kaldıracı 9x yapmaya benzer bir kâr / kuyruk riski değiş tokuşu, farkı
olağan senaryolarda düşüşü artırmaması.

- **Eklenen ayarlar:** `FUTURES_BOUNCE_CALM_PCT` (varsayılan 0 = kapalı; önerilen 3), `FUTURES_BOUNCE_BOOST_PCT`
  (varsayılan 0 = kapalı; önerilen 8) ve `FUTURES_BOUNCE_BOOST_SIZE_PCT` (150; daha az kuyruk riski için 125).
  Telegram: 🌊 Dalga modu → ↩️ / 🚀. Ölçü botun zaten aldığı mumlardan (son 3 adet 5 dk mum, dakikalık taramada kaydırılmış
  mumlar) hesaplanır; giriş gecikmesi artmaz. Pozisyon mesajında "V dönüşü: …" satırı. Backtest başlığında ↩️ satırı,
  tek kural tablosunda çevre satırları.
- **Öneri:** kâr için 3 / 8 / 150. Pahalı canlı dolumda kazanç küçük (+%3) ve en kötü durumda risk artıyor; daha temkinli
  isteyen boyu 125 yapabilir ya da yalnız muafiyeti açabilir (`FUTURES_BOUNCE_CALM_PCT=4`).

#### Rapor 28 araştırması: yeni tabanda denenen fikirler ve derinlik payı (Kasım 2026)
Taban: rapor 28'in ayarı (H5 = rapor 27 ayarı + V dönüşü 3 / 8 / 150), **4.000 USDT**, 10 çekiliş, her ayın 1'inde
başlayan 71 hesap (12 ay ortanca / %60'ı aşan düşüş / kill-switch / zararda biten / alt çeyrek). Şimdiki: +%2.531 / 8 / 0
(10 çekilişin hepsinde) / 0 / +%911. **Yeni kural eklenmedi; var olan bir ayarın yeni değeri önerildi.**

| Fikir | Sonuç | Karar |
|---|---|---|
| Aynı dakikadaki sinyallerde önce güçlü V dönüşü (≥%8 / ≥%3) | +%2.417 / +%2.399 | Kötü |
| V işlemlerinde Kâr Al %8 · başabaş +%2 | +%2.560 · +%2.672 (2020 başlangıçları +%48.498 → +%35.469, zararla biten 0 → 2) | Etkisiz · karışık |
| Tek başına çöküş (0-1 coin) %25 boy | +%2.426 | Kötü |
| Dalgada ilk pozisyon ×1.2 · kademeli yastık (5 katında ×1.25) | +%2.809 / 16.5 / kill 1 · +%2.706 / 11 | Kaldıraç gibi |
| Sermaye korumasına 2. kademe (zarar %45 → ek ×0.5) | Fark yok | Etkisiz |
| Piyasa geneli V dönüşü: 2 / 4 / 8+ coin son 15 dk dibinden %3+ dönmüşken boy ×1.25-1.5; BTC %2+ dönmüşken ×1.5 | İşlem başı güçlü (4+ coin: +%0.69 / +%0.29, coin henüz dönmemişken), ama 12 ay ortanca +%2.341 … +%2.472, düşüş 10.5-17 | Elendi: büyük dalgada riski üst üste yığıyor |
| Fonlama oranı (piyasa geneli, BTC, coinin kendisi) | Kovalar iki dönemde tutarsız | Elendi |
| Kâr Al %7 · zaman stopu 60 dk · zarardan sonra 8 saat · durulmuş < %3 | +%2.389 · +%2.606 · +%2.410 · +%2.168 | Kötü / gürültü |
| Ek pozisyon ilkinin %25 / %33.3 / %100'ü · en fazla 3 pozisyon | +%2.368 / +%2.043 / +%1.207 · +%2.559 / 17 | Kötü |
| **Derinlik payı %12.5** (şimdi %10) | | **Önerildi** |

**Derinlik payı (`FUTURES_DEPTH_CAP_PCT`).** 8x'te pozisyonlar büyük; hesap büyüyünce işlemlerin çoğu emir defteri
sınırına takılıyor (rapor 28'de A'nın %66'sı). Sınırı biraz gevşetmek büyümüş hesaplarda kârı artırıyor; daha büyük
pozisyon emir defterinde daha çok kayma demek, bu yüzden %15-20 maliyet stresinde geriliyor.

| Derinlik payı | Normal maliyet: 12 ay ortanca / %60+ / kill / zararda / alt çeyrek | Pahalı canlı dolum | 3 kat kayma (0. çekiliş) |
|---|---|---|---|
| %10 (şimdiki) | +%2.531 / 8 / 0 / 0 / +%911 | +%1.561 / 21.5 / 0 (en kötü 3) / 4 | +%1.647 |
| %11 | +%2.592 / 10 / 0 / 0 / +%829 | | |
| **%12.5** | **+%2.689 / 9 / 0 / 0 / +%858** (9/10) | **+%1.745 / 25.5 / 0 (en kötü 3) / 3.5** | **+%1.764** |
| %15 | +%2.829 / 10 / 0 / 0 / +%951 | +%1.662 / 26.5 / 0 / 4 | +%1.469 |
| %20 | +%2.821 / 12 / 0 / 0 / +%828 (A 4,10 → 3,91 milyon) | | |

Seçim / doğrulama yıllık getirisi +%454 / +%533 → +%461 / +%555; kötümser stop dolumunda kill-switch 40 → 38. Öneri:
`FUTURES_DEPTH_CAP_PCT=12.5` (var olan ayar; Telegram: 🧯 Risk sigortaları → 🧱).

#### Rapor 29 araştırması: küçük çöküşte Kâr Al ve elenen fikirler (Kasım 2026)
Taban: rapor 29'un ayarı (H6 = rapor 28 ayarı + derinlik payı %12.5), **4.000 USDT**, 10 çekiliş, her ayın 1'inde
başlayan 71 hesap (12 ay ortanca / %60'ı aşan düşüş / kill-switch / zararda biten / alt çeyrek). Şimdiki: +%2.689 / 9 / 0
(10 çekilişin hepsinde) / 0 / +%858. Canlı dolum ölçüsü güncellendi: canlıda giriş, sinyal mumunun kapanışına göre
ortalama +%0.064 (önceki raporlarda +%0.084); pahalı dolum stresi buna göre (giriş gecikmesi payı %0.044).

| Fikir | Sonuç | Karar |
|---|---|---|
| BTC short ile korunma (pozisyonun %25'i kadar) | İşlem başı ortalama +%0.246 → +%0.178; en kötü günler daha kötü | Elendi (ön eleme) |
| Aynı coinde 24 saatte 2-3 zarar kesten sonra girmemek | O işlemler en iyiler arasında | Elendi (ön eleme) |
| Çöküşten önceki gün hacim patlaması · coin hacim sınıfı · cuma · fonlama saati | Kovalar dönemler arasında tutarsız | Elendi (ön eleme) |
| Kâr Al'dan sonra aynı coine bekleme | Kâr Al sonrası yeniden girişler güçlü | Elendi (ön eleme) |
| 24 saat freni devredeyken yalnız güçlü / zayıf olmayan / güçlü ya da V dönüşü sinyale girmek | +%2.659 … +%2.703 | Etkisiz |
| Zaman stopundan sonra aynı coine 30-120 dk bekleme (hepsi ya da yalnız zararlılar) | +%2.566 … +%2.664 | Kötü |
| Faz 8 kapalı · ek pozisyon başabaşı +%0.5 | +%1.960 · +%2.718 / 14.5 | Kötü · gürültü |
| Kalite puanı boyu %40 (şimdi %60) | +%3.018 ama 10 çekilişin yalnız 5'inde şimdikinden iyi | Gürültü |
| Vadeli-spot boyu %150 (şimdi %130) | +%2.926 / 13, bir çekilişte kill-switch | Kaldıraç gibi |
| Kâr Al %6.5 · zarar kes %4.5 | +%2.695 · +%2.701 | Etkisiz |
| Herkese Kâr Al %5 · %5.5 | +%2.862 / 12.5 · +%2.821 / 9.5; 2020 başlangıçları +%51.035 → +%47.980 / +%45.691 | Karışık |
| Küçük çöküşte %5 + büyük çöküşte (düşüş ≥ eşik ×3) %7 | +%2.727 | Kötü (büyük çöküşte %6 doğru) |
| **Küçük çöküşte (düşüş < eşik ×1.5) Kâr Al %5** | **+%2.946 / 9.5 / 0 / 0 / +%1.019** | **Eklendi (varsayılan kapalı), önerildi** |

**Küçük çöküşte Kâr Al (`FUTURES_SMALL_TP_X`, `FUTURES_SMALL_TP_PCT`).** Çöküşün düşüşü çöküş eşiğine (ör. 4 saatte %10)
ne kadar yakınsa dönüş de genelde o kadar küçük: eşiği zar zor geçen çöküşlerde (düşüş / eşik < 1.5; sinyallerin ~%73'ü,
ortanca oran 1.24) fiyat %6'lık hedefe daha seyrek ulaşıyor. Bu işlemlerde hedefi %5'e çekip büyük çöküşlerde %6'yı
korumak 12 ay ortancasını yükseltiyor. Herkese %5 de kârı artırıyor ama büyük çöküşlerin bol olduğu 2020'de
kaybettiriyor ve %60'ı aşan düşüşü artırıyor; büyük çöküşte hedefi %7'ye çıkarmak da kötü. Kâr Al girişte Binance'e bu
fiyatla konur (açık pozisyonun emri değişmez); ek modül sinyallerinde (pompa, fonlama ...) uygulanmaz.

| Ayar | 12 ay ortanca / %60+ / kill / zararda / alt çeyrek | İyi çekiliş | A (milyon) | Seçim / doğrulama · 3 kat kayma |
|---|---|---|---|---|
| Şimdiki (herkese %6) | +%2.689 / 9 / 0 / 0 / +%858 | – | 4,34 | +%461 / +%555 · +%427 |
| Herkese %5 | +%2.862 / 12.5 / 0 / 0 / +%989 | 9/10 | 4,40 | +%462 / +%549 · +%400 |
| Herkese %5.5 | +%2.821 / 9.5 / 0 / 0 / +%1.088 | 7/10 | 4,30 | +%455 / +%559 · +%426 |
| ×1.25, %4.5 | +%2.861 / 10 / 0 / 0 / +%950 | 6/10 | 4,57 | +%473 / +%565 · +%446 |
| ×1.25, %5 | +%2.803 / 10.5 / 0 / 0 / +%974 | 8/10 | 4,45 | +%469 / +%562 · +%454 |
| ×1.5, %4.5 | +%2.771 / 10 / 0 / 0 / +%966 | 5/10 | 4,59 | +%474 / +%544 · +%445 |
| **×1.5, %5** | **+%2.946 / 9.5 / 0 / 0 / +%1.019** | **7/10** | **4,48** | **+%471 / +%558 · +%445** |
| ×1.5, %5.5 | +%2.811 / 9 / 0 / 0 / +%903 | 7/10 | 4,39 | +%464 / +%556 · +%437 |
| ×1.75, %5 | +%2.832 / 10 / 0 / 0 / +%970 | 6/10 | 4,57 | +%472 / +%557 · +%450 |
| ×2, %5 | +%2.970 / 11 / 0 / 0 / +%1.000 | 6/10 | 4,49 | +%471 / +%562 · +%437 |

| Stres | Şimdiki | ×1.5, %5 |
|---|---|---|
| Canlıda ölçülen giriş dolumu (10 çekiliş) | +%2.093 / 17 / kill en kötü 1 / 2 / +%602 | +%2.247 / 17 / en kötü 1 / 2 / +%546 |
| 3 kat kayma (0. çekiliş, 71 hesap) | +%1.764, %60+ 27, kill 1, A 2,15 milyon | +%1.777, %60+ 21, kill 1, A 2,39 milyon |
| Canlı dolum + 3 kat kayma (0. çekiliş) | +%1.594, %60+ 26, kill 5, A 2,11 milyon | +%1.541, %60+ 23, kill 4, A 2,20 milyon |
| Kötümser stop dolumu (0. çekiliş) | hesap eriyor (kill 38) | eriyor (kill 37) |

Okuma:
- Komşu ayarların hepsi (×1.25-2, %4.5-5.5) şimdikinden iyi (+%82 … +%281); A, seçim / doğrulama ve 3 kat kaymalı
  doğrulama da her birinde iyi. Kazanç (+%5-10) gürültüye yakın büyüklükte ama yönü tutarlı.
- Canlıda ölçülen dolumda 12 ay ortancası +%7, alt çeyrek biraz düşük; canlı dolum + 3 kat kaymada ortanca −%3 ama düşüş
  ve kill-switch daha az.
- Resmi motor araştırma kancasıyla kuruşu kuruşuna aynı (0. çekilişte A 4.900.161,59 USDT; işlemlerin %65'i küçük
  çöküş).
- **Eklenen ayarlar:** `FUTURES_SMALL_TP_X` (varsayılan 0 = kapalı; önerilen 1.5) ve `FUTURES_SMALL_TP_PCT` (5).
  Telegram: 🎯 Çıkış ve emirler → 🎯. Ölçü sinyalin kendi düşüşü ve eşiği (ek istek yok, giriş gecikmesi artmaz).
  Pozisyon mesajında Kâr Al satırı "küçük çöküş" notuyla; backtest başlığında 🎯 satırı, tek kural tablosunda çevre
  satırları.
- **Öneri:** `FUTURES_SMALL_TP_X=1.5`, `FUTURES_SMALL_TP_PCT=5`.

#### Rapor 30 araştırması: ek pozisyonda küçük çöküş ve elenen çıkış fikirleri (Kasım 2026)
Taban: rapor 30'un ayarı (H7 = rapor 29 ayarı + küçük çöküşte Kâr Al ×1.5 / %5), **4.000 USDT**, 10 çekiliş, her ayın
1'inde başlayan 71 hesap (12 ay ortanca / %60'ı aşan düşüş / kill-switch / zararda biten / alt çeyrek). Şimdiki: +%2.946 /
9.5 / 0 / 0 / +%1.019; canlıda ölçülen giriş dolumunda (+%0.064) +%2.247 / 17 / en kötü çekilişte 1 / 2 / +%546.

**Bulgu: çöküşün eşiği ne kadar aştığı (düşüş / eşik) işlem başı kârı güçlü ayırıyor**, iki dönemde de aynı yönde (C:
sabit tutarlı işlemler, 0. çekiliş):

| Düşüş / eşik | İşlem | İşlem başı net (2020-23 / 2024-26) | Zarar kes / Kâr Al payı |
|---|---|---|---|
| 1 - 1.1 | 2.990 | +%0.058 (+0.038 / +0.092) | %8 / %4 |
| 1.1 - 1.25 | 1.813 | −%0.010 (−0.001 / −0.034) | %9 / %5 |
| 1.25 - 1.5 | 1.466 | +%0.164 (+0.114 / +0.317) | %8 / %8 |
| 1.5 - 2 | 1.604 | +%0.286 (+0.214 / +0.532) | %8 / %8 |
| 2 - 3 | 1.315 | +%0.337 (+0.300 / +0.569) | %11 / %14 |
| 3+ | 935 | +%1.245 (+1.277 / +1.047) | %13 / %32 |

Kalite puanından bağımsız (en güçlü %20'de bile oran < 1.25 olan işlemler +%0.05-0.13). Dalgadaki ek pozisyonlarda oran
< 1.25 olan 3.080 işlem tam %0 kazandırıyor (+%0.014 / −%0.026) ve yuvaları dolduruyor; aynı dalgada sonra gelen derin
çöküşlere yer kalmıyor.

| Fikir | Sonuç | Karar |
|---|---|---|
| Zamanla düşen Kâr Al (20 dk sonra %4; ön elemede 15-30 dk, %2-4) | +%2.975 / 11 | Etkisiz |
| BTC girişten sonra %1-2.5 düşünce çıkmak | Ön eleme: işlem başı +%0.243 → +%0.193 … +%0.243 | Kötü: dönüşleri kesiyor |
| V dönüşünde yakın Kâr Al (%4-5) · ek pozisyonda yakın Kâr Al (%4-5) | Ön eleme: C toplamı +%2.460 → +%2.421 … +%2.458 · +%2.240 … +%2.399 | Kötü |
| Küçük çöküşte zaman stopu 30 dk | +%1.955 / 14 (ön elemede +%4 görünüyordu) | Kötü |
| Küçük çöküşte başabaş +%1.5 | +%1.974 / 14.5 | Kötü: pozisyonlar yuvaları tutuyor |
| Çöküş büyüklüğüne göre zarar kes (%4-4.25 / %5.25-5.5), büyük çöküşte geç başabaş, kapanışa göre zarar kes | Ön eleme: etkisiz ya da kötü | Elendi |
| Zayıf + küçük çöküşe hiç girmemek (ilk pozisyon dahil) | +%2.795 / 23.5 / kill 2 | Kötü: küçük boylu pozisyon yuvayı tutarak koruyor |
| Küçük çöküşte boy ×0.5 · küçük ×0.6 + derin ×1.2 | +%2.221 / 4 · +%2.530 / 7 | Kaldıraç düşürmekten verimsiz |
| Derin çöküşte (≥ eşik ×3) boy ×1.25 | +%3.125 / 12; canlıda +%2.263 / 20.5 / kill 2 | Kaldıraç gibi |
| Zarar sonrası beklemede derin sinyale yeniden giriş · dalga kapısını derin sinyale açmak | +%2.651 / 20.5 · +%2.894 | Kötü · etkisiz |
| **Ek pozisyonda küçük çöküşe girmemek (`FUTURES_EXTRA_MIN_X`)** | | **Eklendi (varsayılan kapalı), önerildi: 1.35** |

**Ek pozisyonda küçük çöküş.** Dalga modunda başka pozisyon açıkken gelen çöküş sinyalinin düşüşü eşiğin X katından
azsa ek pozisyon açılmaz; ilk pozisyon ve ek modül sinyalleri etkilenmez. Eşik taraması (çekiliş çekiliş aynı çekilişteki
tabanla karşılaştırma: ortancası iyi çekiliş, ortanca farkı, alt çeyreği iyi çekiliş, %60'ı aşan düşüş farkı):

| Eşik | Normal maliyet: 12 ay ortanca / %60+ / zararda / alt çeyrek | Eşleştirmeli | Canlı dolum: 12 ay ortanca / %60+ / zararda / alt çeyrek | Eşleştirmeli |
|---|---|---|---|---|
| Şimdiki (kapalı) | +%2.946 / 9.5 / 0 / +%1.019 | – | +%2.247 / 17 / 2 / +%546 | – |
| 1.1 | +%3.163 / 9.5 / 0 / +%1.242 | 9/10, +%259, 9/10, +3.5 | +%2.143 / 14.5 / 0 / +%749 | 6/10, +%82, 9/10, −1.5 |
| 1.2 | +%3.255 / 10.5 / 1 / +%1.203 | 9/10, +%297, 8/10, +2.0 | +%2.398 / 15 / 2 / +%816 | 10/10, +%530, 8/10, +3.0 |
| 1.25 | +%3.153 / 11.5 / 2 / +%1.181 | 9/10, +%236, 8/10, +3.0 | +%2.265 / 14.5 / 2 / +%820 | 8/10, +%237, 9/10, +1.5 |
| 1.3 | +%3.294 / 12.5 / 2 / +%1.179 | 8/10, +%227, 9/10, +3.5 | +%2.514 / 14 / 2 / +%841 | 9/10, +%402, 10/10, −1.0 |
| **1.35** | **+%3.255 / 9.5 / 2 / +%1.219** | **10/10, +%461, 10/10, +1.0** | **+%2.476 / 15 / 2 / +%961** | **9/10, +%424, 10/10, −2.0** |
| 1.5 | +%3.510 / 11.5 / 2 / +%1.341 | 10/10, +%519, 9/10, +3.5 | +%2.521 / 17.5 / 5 / +%888 | 10/10, +%477, 9/10, +2.5 |

| Stres (0. çekiliş, 71 hesap) | Şimdiki | 1.35 |
|---|---|---|
| 3 kat kayma | +%1.777, alt çeyrek +%336, %60+ 21, kill 1, A 2,39 milyon | +%2.639, +%711, 24, kill 0, A 3,49 milyon |
| Canlı dolum + 3 kat kayma | +%1.541, +%324, zararda 8, %60+ 23, kill 4 | +%2.534, +%399, zararda 8, %60+ 27, kill 5 |
| Kötümser stop dolumu (en kötü durum) | ortanca −%60, zararda 48, kill 37 | ortanca +%23, zararda 31, kill 23 |

Okuma:
- Denenen her eşik (1.1-1.5) iki maliyette de ortancayı ve alt çeyreği çoğu çekilişte iyileştiriyor; kural biraz risk de
  ekliyor (aynı çekilişte %60+ düşüş yaşayan hesap 71'de 1-3.5 fazla; kaldıraç 8x → 9x: +%241 için +9 hesap ve 2
  kill-switch). 1.35 bu dengede en iyisi; 1.5 canlı dolumda zararla biten hesabı 2 → 5 yapıyor.
- 2022 (ayı) başlangıçlarında 12 ay ortancası düşüyor (+%169 → +%88; canlı dolumda +%122 → +%58); 2020 ve 2023-25
  başlangıçlarında artıyor (2023-25: +%3.041 → +%3.689, canlı dolumda +%2.171 → +%2.581).
- Seçim / doğrulama yıllık getirisi +%471 / +%558 → +%514 / +%548 (doğrulama hafif geride; büyük A hesabında derinlik sınırı
  belirleyici).
- Resmi motor araştırma kancasıyla birebir aynı (iki maliyette, 10 çekilişin hepsinde).
- **Eklenen ayar:** `FUTURES_EXTRA_MIN_X` (varsayılan 0 = kapalı; önerilen 1.35). Telegram: 🌊 Dalga modu → 🧩. Ölçü
  sinyalin kendi düşüşü ve eşiği (ek istek yok, giriş gecikmesi artmaz). Canlı tarama kaydında atlanan sinyal "ek pozisyon:
  küçük çöküş" nedeniyle görünür; backtest başlığında 🧩 satırı (atlanan sinyal sayısı), tek kural tablosunda çevre satırları.
- **Öneri:** `FUTURES_EXTRA_MIN_X=1.35`.

#### Rapor 31 araştırması: derin ek pozisyon ve yeni tabanda yeniden ayar (Kasım 2026)
Taban: rapor 31'in ayarı (H8 = rapor 30 ayarı + `FUTURES_EXTRA_MIN_X=1.35`), **4.000 USDT**, 10 çekiliş, her ayın 1'inde
başlayan 71 hesap (12 ay ortanca / %60'ı aşan düşüş / zararda biten / alt çeyrek). Şimdiki: +%3.255 / 9.5 / 2 / +%1.219,
kill-switch 0; canlıda ölçülen giriş dolumunda (son ölçüm +%0.067 → gecikme payı %0.047) +%2.508 / 14.5 / 2 / +%950.
"Eşleştirmeli": aynı çekilişteki tabanla karşılaştırma (ortancası iyi çekiliş, ortanca farkı, alt çeyreği iyi çekiliş,
%60'ı aşan düşüş farkı).

Ek pozisyon kuralı ek pozisyonları değiştirdi (artık yalnız derin çöküşler: işlem başı +%0.258 → +%0.425), bu yüzden ek
pozisyona bağlı ayarlar yeniden sınandı. Raporun A sütunu bunların birçoğunu ▲ gösteriyor ama 71 hesapta hepsi kötü:

| Fikir | Eşleştirmeli | Karar |
|---|---|---|
| Ek pozisyon ilkinin %25 / %33.3 / %50'si / eşit (şimdi %16.7) | 0/10, −%432 · −%627 · −%1.583 · −%2.181 (A 5,7-6,0 milyon) | Kötü |
| Ek pozisyon kapısı ≥8 / ≥6 coin (şimdi ≥10) | 3/10 −%40 · 4/10 −%43 | Etkisiz |
| En fazla 5 pozisyon · ana Kâr Al %7 · ek pozisyon eşiği ×1.5 | −%316 · −%270 · −%112 | Kötü / etkisiz |
| Derin ek pozisyonda (≥ eşik ×2) başabaş +%1.1 · zaman stopu 60 dk · Kâr Al %7 | −%381 · ±0 · −%20 | Kötü / etkisiz |
| İlk pozisyonu orana göre boylamak (küçükte ×0.75 · derinde ×1.15) | −%231 (düşüş −2) · −%10 | Kaldıraç düşürmek gibi / etkisiz |
| Dalgada ilk pozisyona da derinlik şartı (girme · ×0.5 · yalnız ≥15 coin) | −%1.989 · −%706 · −%1.422 | Çok kötü: ilk pozisyon dalgada zamanlama için şart |
| Derin sinyale (≥ eşik ×2 / ×3) ek yuva | +%25 / −%42 | Etkisiz |
| Girişte 1 dk yeşil mum teyidi (hepsi · yalnız zayıf) | 12 ay ortancası +%3.255 → +%76 · −%294 | Çok kötü: kâr anında girişten geliyor |
| **Derin ek pozisyonda büyük boy (`FUTURES_EXTRA_DEEP_X`)** | | **Eklendi (varsayılan kapalı)** |

**Derin ek pozisyon.** Düşüşü eşiğin 3 katını geçen ek pozisyonlar işlem başı +%1.3 kazandırıyor (ortalamanın ~4 katı);
bunları büyütmek kârı artırıyor ama riski de (kaldıraca benzer, ondan verimli: tek çekilişte 8x → 9x +%594 kâr için 18
hesap daha %60+ düşüş veriyor).

| Derin ek pozisyon | Normal maliyet: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli | Canlı dolum: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli |
|---|---|---|---|---|
| Kapalı (şimdiki) | +%3.255 / 9.5 / +%1.219 | – | +%2.508 / 14.5 / +%950 | – |
| ≥ ×2, %125 | +%3.349 / 11 / +%1.365 | 8/10, +%81, 9/10, +1.0 | | |
| ≥ ×2, %200 | +%3.513 / 16 / +%1.486 | 10/10, +%269, 10/10, +6.5 | +%2.713 / 19.5 / +%1.121 | 9/10, +%327, 8/10, +5.5 |
| ≥ ×2.5, %200 | +%3.733 / 16 / +%1.342 | 10/10, +%366, 7/10, +5.0 | +%2.618 / 20 / +%1.129 | 9/10, +%270, 7/10, +5.5 |
| **≥ ×3, %150** | **+%3.578 / 10 / +%1.331** | **7/10, +%313, 8/10, +1.0** | **+%2.651 / 16 / +%1.039** | **10/10, +%132, 7/10, +2.0** |
| ≥ ×3, %200 | +%3.833 / 14 / +%1.278 | 9/10, +%417, 7/10, +4.0 | +%2.780 / 18 / +%1.023 | 10/10, +%237, 7/10, +4.5 |
| ≥ ×3, %250 | +%3.816 / 13.5 / +%1.447 | 10/10, +%425, 6/10, +4.0 | | |

| Stres (0. çekiliş, 71 hesap) | Şimdiki | ≥ ×3, %150 | ≥ ×3, %200 |
|---|---|---|---|
| 3 kat kayma | +%2.639, alt çeyrek +%711, %60+ 24, kill 0 | +%2.727, +%885, 23, kill 0 | +%2.858, +%981, 30, kill 0 |
| Canlı dolum + 3 kat kayma | +%2.528, +%399, %60+ 27, kill 5 | +%2.455, +%637, 29, kill 3 | +%2.481, +%632, 33, kill 3 |
| Kötümser stop dolumu (en kötü durum) | ortanca +%23, zararda 31, kill 23 | −%20, 38, kill 31 | −%31, 44, kill 31 |

Okuma:
- Her varyant ortancayı çoğu çekilişte artırıyor, kill-switch normal ve canlı maliyette hiç çalışmıyor; bedeli %60'ı aşan
  düşüşte (çekiliş başına +1 … +6.5 hesap) ve en kötü stop senaryosunda (kill-switch 23 → 31). Derin çöküş işlemleri en
  oynak anlarda açılıyor (V dönüşü büyütmesindeki değiş tokuşun aynısı).
- 2021-2022 başlangıçlarında ek pozisyon kuralının bıraktığı açığı kapatıyor (≥ ×3 %200: 2021 +%2.503 → +%3.340, 2022
  +%88 → +%133).
- Resmi motor araştırma kancasıyla birebir aynı (0. ve 3. çekilişte A kuruşu kuruşuna aynı).
- **Eklenen ayarlar:** `FUTURES_EXTRA_DEEP_X` (varsayılan 0 = kapalı; önerilen 3) ve `FUTURES_EXTRA_DEEP_SIZE_PCT` (150;
  daha çok kâr ve risk için 200). Telegram: 🌊 Dalga modu → 🔱 / 📏. Pozisyon mesajında "Derin ek pozisyon: …" satırı;
  backtest başlığında 🔱 satırı, tek kural tablosunda çevre satırları.
- **Öneri:** kâr için `FUTURES_EXTRA_DEEP_X=3`, `FUTURES_EXTRA_DEEP_SIZE_PCT=150` (ölçülü). Risk istemeyen kapalı
  bırakabilir.

#### Rapor 32 araştırması: çöküş eşiği her dakika taramada, kalite × oran hibritleri (Kasım 2026)
Taban: rapor 32'nin ayarı (H9 = rapor 31 ayarı + `FUTURES_EXTRA_DEEP_X=3`, `FUTURES_EXTRA_DEEP_SIZE_PCT=150`), **4.000
USDT**, 10 çekiliş, her ayın 1'inde başlayan 71 hesap. Şimdiki: 12 ay ortanca +%3.578, %60'ı aşan düşüş 10, zararda 2,
alt çeyrek +%1.331, kill-switch 0; canlıda ölçülen giriş dolumunda +%2.651 / 16 / 2 / +%1.039. **Yeni kural eklenmedi.**

**Çöküş eşiği (raporun "Ek pencere 1 sa %7 · 5 dk taramayla" satırı üç rapor üst üste ▲ gösterdi).** O satır 5 dk
taramayla hesaplanıyor. Burada sinyaller her dakika taramayla, yeni eşikle baştan üretildi (önbellekte olmayan sinyallerin
vadeli-spot farkı ve destek dibi botun kendi fonksiyonlarıyla tamamlandı):

| Çöküş kuralı | Sinyal | Normal maliyet: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli | Canlı dolum: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli |
|---|---|---|---|---|---|
| 1 sa %5.5 \| 4 sa %10 | 154.821 | +%2.239 / 22.5 / +%826 | 0/10, −%1.248 | +%1.871 / 27.5 / +%325 | 0/10, −%787 |
| **1 sa %6 \| 4 sa %10 (şimdiki)** | 136.930 | **+%3.578 / 10 / +%1.331** | – | **+%2.651 / 16 / +%1.039** | – |
| 1 sa %6.5 \| 4 sa %10 | 124.949 | +%2.514 / 8 / +%934 | 0/10, −%995 | +%1.970 / 10.5 / +%703 | 0/10, −%697 |
| 1 sa %7 \| 4 sa %10 | 116.798 | +%1.312 / 13.5 / +%422 | 0/10, −%2.284 | +%1.025 / 15 / +%288 | 0/10, −%1.630 |
| 1 sa %7.5 \| 4 sa %10 | 111.069 | +%1.206 / 17 / +%552 | 0/10, −%2.272 | +%1.021 / 22 / +%430 | 0/10, −%1.548 |
| 1 sa %6 \| 4 sa %9 | 169.351 | +%3.214 / 9 / +%1.291 | 1/10, −%210 | +%2.292 / 17.5 / +%925 | 2/10, −%302 |

Şimdiki kural her dakika taramada iki yönde de en iyisi. Eşiği yükseltmek en çok son yılları vuruyor (1 sa %7: 2023-25
başlangıçlarında +%3.807 → +%1.143): sakin piyasada sinyal azalınca yuvalar boş kalıyor. Raporun "· 5 dk taramayla"
satırları eşik değişikliği için yanıltıcı; rapordaki o tablonun notu artık bunu söylüyor.

**Kalite puanı × çöküş oranı.** Zayıf kaliteli ama derin çöküşler güçlü kazandırıyor (en zayıf %60'ta oran ≥ 3: işlem
başı +%0.77) ama %60 boyla açılıyor; güçlü ama sığ çöküşler zayıf (+%0.05-0.13) ama tam boy. İkisi de denendi:

| Fikir | Normal maliyet (eşleştirmeli) | Canlı dolum | Karar |
|---|---|---|---|
| Kalite küçültmesi derin (≥ eşik ×1.25 / ×1.5 / ×1.75 / ×2) çöküşte yok | ortanca 2-5/10 (−%52 … +%28), alt çeyrek 9-10/10 (+%189 … +%208), düşüş aynı | ×1.5: +%11, alt çeyrek +%39, düşüş +2 · ×1.25: +%79, +%74, +1.5 | Elendi: canlıda kazanç küçük, düşüş artıyor |
| Güçlü ama sığ çöküşü küçültmek (×0.8 · ×0.7) | −%446 · −%635 | | Kötü (pozitif beklentili işlemi küçültmek) |
| Durulmuş küçültmesi derin çöküşte yok | −%46 | | Etkisiz |
| V dönüşü büyütmesi yalnız ≥ eşik ×1.5'te | ±0 | | Etkisiz |
| Kalite muafiyeti + güçlü-sığ ×0.8 · + durulmuş muafiyeti | −%341 · −%30 | | Kötü / etkisiz |
| Aynı dakikadaki sinyallerde derin çöküşe öncelik | | | Zaten öyle (sıralama puanı = düşüş / eşik × ana yüzde) |

#### Rapor 33 araştırması: düşen bıçak + derin ek pozisyon hibriti, emir defteri ve piyasa geneli çıkış (Kasım 2026)
Taban: H9 (rapor 32 ayarı), **4.000 USDT**, 10 çekiliş, her ayın 1'inde başlayan 71 hesap. Şimdiki: 12 ay ortanca +%3.578,
%60'ı aşan düşüş 10, zararda 2, alt çeyrek +%1.331, kill-switch 0; canlıda ölçülen giriş dolumunda +%2.651 / 16 / 2 / +%1.039.
"Eşleştirmeli": aynı çekilişteki tabanla karşılaştırma (ortancası iyi çekiliş, ortanca farkı, alt çeyreği iyi çekiliş,
%60'ı aşan düşüş farkı).

**Yeni ölçüler (işlem başı net, C; 2020-23 / 2024-26):**

| Ölçü | Kova | İşlem başı net |
|---|---|---|
| Coinin dünkü kapanışı / 50 günlük ortalama | %30'dan fazla altında (958 işlem) | +%0.067 (+0.056 / +0.173) |
| | %0-30 altında · üstünde | +%0.26-0.31 · +%0.43-0.57 |
| Coinin son 7 günlük getirisi | %20'den fazla düşmüş (1.737 işlem) | +%0.198 (+0.198 / +0.200) |
| | diğerleri | +%0.28 … +%0.61 |
| Emir defteri (±%2 alış / satış, 2023+ ölçülen) | < 1 · ≥ 1 | ~+%0.16 · ~+%0.39 |

| Fikir | Sonuç | Karar |
|---|---|---|
| Piyasa geneli sıçramada (≥3-8 coin dipten %3-5+ dönmüş) kârdaki pozisyonu kapatmak | Ön eleme: C toplamı +%2.672 → +%2.272 … +%2.612; Kâr Al'a gidecek işlemleri kesiyor | Kötü |
| Başabaş tetiklenince Kâr Al'ı %3-4'e indirmek | Ön eleme: +%2.059 / +%2.426 | Kötü |
| Düşen bıçağı (50 günlük ortalamanın %30+ altı) küçültmek ×0.5 / ×0.7 · hiç girmemek | −%124 / −%26 · −%252 | Kötü / etkisiz |
| Yükselen coini (50 günlük ortalamanın %15+ üstü) ×1.2 | +%302 ama alt çeyrek 2/10, düşüş +5 | Kaldıraç gibi |
| Emir defteri dengesizliğine göre boy (±%2: < 1 ×0.7, ≥ 1.33 ×1.2) | +%424 (8/10; 2022 ortası sonrası başlangıçlarda 10/10), canlı dolumda +%305 | **Uygulanamıyor** (aşağıda) |
| **Düşen bıçak (son 7 günde %15+) ×0.6 + derin ek pozisyon %200 (hibrit)** | | **Eklendi (`FUTURES_FALL7_*`, varsayılan kapalı), önerildi** |

**Emir defteri neden eklenmedi:** backtestteki ölçü Binance arşivindeki tam defterden hesaplanmış yüzde düzeyleri (±%1-5).
Canlı bot defteri 500 seviye okuyor (Binance en fazla 1.000 veriyor); BTC, 1000PEPE gibi ince fiyat adımlı coinlerde bu
seviyeler ±%2'yi, hatta ±%1'i kapsamıyor. Canlıda aynı ölçü üretilemiyor; canlıya yakın ±%1'lik ölçü de işe yaramadı
(−%224). Bulgu not edildi (gelecekte tam defter akışıyla denenebilir).

**Düşen bıçak + derin ek pozisyon (hibrit).** Son haftada sert düşmüş coinleri küçültmek tek başına riski azaltıyor ama
kârı artırmıyor; derin ek pozisyonu %200'e büyütmek kârı artırıyor ama riski de. İkisi birlikte risk aynı kalırken kâr
artıyor:

| Ayar | Normal maliyet: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli | Canlı dolum: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli |
|---|---|---|---|---|
| Şimdiki (H9) | +%3.578 / 10 / +%1.331 | – | +%2.651 / 16 / +%1.039 | – |
| Düşen bıçak (7 günde %15+) ×0.6 tek başına | +%3.735 / 8 / +%1.445 | 6/10, +%24, 9/10, −1.5 | | |
| Düşen bıçak (7 günde %20+) ×0.5 tek başına | +%3.672 / 8 / +%1.363 | 5/10, −%11, 7/10, −3.0 | +%2.649 / 16 / +%1.118 | 5/10, +%26, 9/10, −0.5 |
| Derin ek pozisyon %200 tek başına | +%3.833 / 14 / +%1.278 | 7/10, +%103, 4/10, +1.5 | +%2.780 / 18 / +%1.023 | 9/10, +%138, 6/10, +3.0 |
| **7 günde %15+ ×0.6 + derin ek %200** | **+%3.860 / 12.5 / +%1.402** | **9/10, +%366, 8/10, 0.0** | **+%2.982 / 17 / +%1.091** | **10/10, +%379, 8/10, +0.5** |
| 7 günde %20+ ×0.5 + derin ek %200 | +%3.782 / 11.5 / +%1.331 | 6/10, +%229, 6/10, +0.5 | +%2.709 / 18 / +%1.100 | 8/10, +%280, 8/10, +2.0 |
| 7 günde %20+ ×0.6 + derin ek %200 | +%3.820 / 12.5 / +%1.320 | 8/10, +%86, 7/10, +0.5 | | |
| 7 günde %20+ ×0.5 + derin ek %175 | +%3.815 / 10 / +%1.335 | 7/10, +%78, 7/10, −1.0 | +%2.723 / 15 / +%1.126 | 7/10, +%126, 8/10, −1.0 |
| 7 günde %25+ ×0.5 + derin ek %200 | +%3.804 / 12.5 / +%1.334 | 8/10, +%92, 6/10, +1.0 | | |

| Stres (0. çekiliş, 71 hesap) | Şimdiki | Hibrit (%15 / ×0.6 + %200) |
|---|---|---|
| 3 kat kayma | +%2.727, alt çeyrek +%885, zararda 6, kill 0 | +%2.870, +%1.179, zararda 3, kill 0 |
| Canlı dolum + 3 kat kayma | +%2.455, +%637, %60+ 29, kill 3 | +%2.547, +%692, 28, kill 2 |
| Kötümser stop dolumu (en kötü durum) | ortanca −%20, zararda 38, kill 31 | +%31, 33, kill 29 |

Okuma:
- Komşuların hepsi şimdikinden iyi (ortanca 6-10/10, alt çeyrek 6-8/10), düşüş çekiliş başına −1 … +1, kill-switch hiçbir
  çekilişte yok. En iyisi seçildiği için kazanç biraz iyimser olabilir; en kötü komşu bile +%78 / +%126.
- Resmi motor araştırma kancasıyla birebir aynı (botun `attach_fall7`'si araştırmadaki 7 günlük getiriyle 136.196 sinyalde
  sıfır farkla, 0. ve 3. çekilişte A kuruşu kuruşuna aynı).
- **Eklenen ayarlar:** `FUTURES_FALL7_PCT` (varsayılan 0 = kapalı; önerilen 15) ve `FUTURES_FALL7_SIZE_PCT` (60). Telegram:
  🧯 Risk sigortaları → 🔪 / 📏. Canlı bot coinlerin günlük mumlarını taramalar arasında günde bir alır; pozisyon mesajında
  "Düşen bıçak: …" satırı; backtest başlığında 🔪 satırı, tek kural tablosunda çevre satırları.
- **Öneri:** `FUTURES_FALL7_PCT=15`, `FUTURES_FALL7_SIZE_PCT=60` ve `FUTURES_EXTRA_DEEP_SIZE_PCT=200` (var olan ayar).
- Risk sigortaları sayfası her şey açıkken Telegram sınırını aşıp kesiliyordu; açıklamalar artık sığdığı kadar ekleniyor.

#### Rapor 34 araştırması: düşen bıçakta sert çöküş muafiyeti + BTC haftası kuralı (Kasım 2026)
Taban: H10 (rapor 33 ayarı: düşen bıçak %15 / ×0.6 + derin ek pozisyon %200), **4.000 USDT**, 10 çekiliş, her ayın 1'inde
başlayan 71 hesap. Şimdiki: 12 ay ortanca +%3.860, %60'ı aşan düşüş 12.5, zararda 2, alt çeyrek +%1.402, kill-switch 0;
canlıda ölçülen giriş dolumunda +%2.982 / 17 / 2 / +%1.091. "Eşleştirmeli": aynı çekilişteki tabanla karşılaştırma
(ortancası iyi çekiliş, ortanca farkı, alt çeyreği iyi çekiliş, %60'ı aşan düşüş farkı).

**Ön eleme (H10 işlemleri, 0. çekiliş, işlem başı net; 2020-23 / 2024-26; 1. çekiliş aynı yönde).** Son 7 günde %15+
düşmüş coinlerde zayıflık her çöküşte değil:

| Düşen bıçak coininde | Kova | İşlem başı net |
|---|---|---|
| İlk pozisyon | düşüş / eşik < 1.35 (436 işlem) | −%0.11 (−0.14 / −0.05) |
| Ek pozisyon | düşüş / eşik 1.35-2 (968) · 2-3 (500) · ≥3 (372) | −%0.03 · +%0.23 · **+%1.11** (iki dönemde de) |
| İlk pozisyon, BTC de 7 günde %10+ düşmüş | 342 işlem | **−%0.15 (−0.10 / −0.42)**; 2021, 2022, 2024, 2026'da eksi |
| İlk pozisyon, BTC düşmemiş | 208 işlem | +%0.08 … +%0.32 |
| Ek pozisyon, düşüş / eşik ≥2, BTC 7 günde %10+ düşmüş | 608 işlem | +%0.73 |
| (Karşılaştırma) bıçak olmayan coinde ilk pozisyon, BTC düşmüş | 151 işlem | +%0.49 |

Yani son haftası kötü coinde hafif çöküş (eşiği az geçen) zararlı, özellikle piyasanın tamamı düşerken; sert çöküş ise en
iyi işlemler arasında ve rapor 33'ün ×0.6 küçültmesi onları da küçültüyordu.

| Fikir | 12 ay ortanca (eşleştirmeli) | Karar |
|---|---|---|
| Düşen bıçakta ilk pozisyona hiç girmemek | +%3.510 (0/10, −%392; düşüş +6.5) | Kötü: dalganın ilk (en derin) çöküşünü kaçırıyor |
| Düşen bıçakta ilk pozisyon ×0.3 · oran kademeleri (<2 ×0.4 … ≥3 ×1) | −%36 · +%127 (alt çeyrek 4/10) | Kötü / zayıf |
| Pompa sonrası çöküş (7 günde +%60) ×0.6 | −%85 | Kötü |
| BTC haftası düşüşteyken bıçak coininde ilk pozisyona girmemek (her çöküş) | −%58 … −%172 | Kötü |
| Muafiyetle birlikte bıçak eşiği %12 / %20 · derin ek %175 · bıçak boyu %50 / %70 | −%278 / −%73 · −%33 · +%41 / +%18 | Şimdiki (%15, %200, %60) doğru |
| BTC şartı olmadan bıçak coininde hafif çöküşe girmemek | +%14 (5/10), alt çeyrek 4/10 | Etkisiz: BTC şartı gerekli |
| BTC düşüşteyken bıçak olmayan ek pozisyon ×1.25 | kurala ek kazanç yok | Elendi |
| **Sert çöküş muafiyeti: düşüş ≥ eşik ×2 ise bıçak küçültmesi yok** | **+%4.032 (8/10, +%78), alt çeyrek 7/10** | **Eklendi (`FUTURES_FALL7_EXEMPT_X`)** |
| **+ BTC 7 günde %10+ düştüyse bıçak coininde hafif çöküşe (oran <2) girmemek** | **+%4.346 (10/10, +%673), alt çeyrek 8/10** | **Eklendi (`FUTURES_FALL7_BTC_PCT`), önerildi** |

| Ayar | Normal maliyet: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli | Canlı dolum: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli |
|---|---|---|---|---|
| Şimdiki (H10) | +%3.860 / 12.5 / +%1.402 | – | +%2.982 / 17 / +%1.091 | – |
| Muafiyet ×2 | +%4.032 / 12.5 / +%1.424 | 8/10, +%78, 7/10, 0.0 | +%3.042 / 15 / +%1.152 | 7/10, +%50, 3/10, 0.0 |
| Muafiyet ×1.75 · ×2.25 · ×2.5 · ×3 | +%4.015 · +%4.067 · +%4.076 · +%4.113 | 7-9/10, +%51 … +%132 | | |
| **Muafiyet ×2 + BTC %10** | **+%4.346 / 14 / +%1.416** | **10/10, +%673, 8/10, +1.5** | **+%3.234 / 17 / +%1.211** | **10/10, +%297, 8/10, 0.0** |
| Muafiyet ×2 + BTC %10, yalnız ilk pozisyon | +%4.086 / 14 / +%1.480 | 10/10, +%221, 10/10, +1.0 | | |
| Muafiyet ×2 + BTC %5 · %15 | +%4.341 · +%4.080 | 9/10, +%578 · 8/10, +%170 | | |
| Muafiyet ×2 + BTC %10, hafif çöküşte girmek yerine ×0.5 | +%4.118 / 12 / +%1.444 | 10/10, +%325, 7/10, 0.0 | | |
| Muafiyet ×3 + BTC %10 | +%4.218 / 13.5 / +%1.468 | 10/10, +%500, 5/10, +1.0 | | |
| Muafiyet ×2 + BTC %10, hafif sınırı 1.5 | +%4.126 / 14 / +%1.346 | 9/10, +%406, 3/10, +2.0 | | |
| Muafiyet ×2 + BTC %10 + bıçak boyu %50 | +%4.499 / 14.5 / +%1.428 | 9/10, +%716, 9/10, +2.0 | | |
| Muafiyet ×2.5 + BTC %10 | +%4.126 / 14.5 / +%1.438 | 9/10, +%340, 6/10, +1.5 | | |
| Muafiyet ×2 + BTC %10 + derin ek %175 | +%4.196 / 13 / +%1.407 | 10/10, +%440, 7/10, 0.0 | +%3.282 / 14 / +%1.127 | 8/10, +%185, 7/10, −1.0 |
| Muafiyet ×2 + BTC %10 + derin ek %150 | +%4.130 / 12.5 / +%1.618 | 9/10, +%410, 8/10, 0.0 | +%3.050 / 14 / +%1.177 | 7/10, +%75, 7/10, −1.0 |

Dönemlere göre (12 ay ortanca, başlangıç yılı) muafiyet + BTC %10: 2020 +%77.589 → +%88.234, 2021 +%3.227 → +%3.875,
2022 +%131 → +%170, 2023-25 +%3.912 → +%4.451; A (tüm dönem) 5,86 → 6,45 M; seçim / doğrulama CAGR +%528 / +%555 → +%544 /
+%571.

| Stres (0. çekiliş, 71 hesap) | Şimdiki (H10) | Muafiyet ×2 | Muafiyet ×2 + BTC %10 | + derin ek %175 | + derin ek %150 |
|---|---|---|---|---|---|
| 3 kat kayma | +%2.870, alt çeyrek +%1.179, zararda 3, %60+ 25, kill 0 | +%2.875, +%1.104, 3, 23, 0 | +%3.158, +%1.483, 2, 26, 0 | +%3.096, +%1.359, 2, 28, 0 | +%3.013, +%1.240, 3, 18, 0 |
| Canlı dolum + 3 kat kayma | +%2.547, +%692, zararda 7, %60+ 28, kill 2 | +%2.603, +%658, 7, 31, 2 | +%2.977, +%875, 7, 32, 3 | +%2.915, +%799, 7, 28, 3 | +%2.809, +%850, 7, 27, 3 |
| Kötümser stop dolumu (en kötü durum) | ortanca +%31, alt çeyrek −%60, zararda 33, kill 29 | −%4, −%61, 36, 30 | −%12, −%61, 37, 30 | −%4, −%61, 37, 30 | +%15, −%61, 34, 29 |

Okuma:
- Komşuların hepsi şimdikinden iyi (BTC %5-15, muafiyet ×2-3: ortanca 8-10/10). En iyisi seçildiği için kazanç biraz
  iyimser olabilir; en zayıf komşu bile +%170.
- BTC kuralı yalnız sert çöküş sınırıyla anlamlı: aynı ×2 sınırı hem muafiyet hem "hafif çöküş" için en iyisi (sınır 1.5
  alt çeyreği bozuyor). Bu yüzden BTC kuralı `FUTURES_FALL7_EXEMPT_X`'i kullanır; muafiyet kapalıyken çalışmaz.
- %60'ı aşan düşüş normal maliyette çekiliş başına +1.5, canlı dolumda değişmiyor (17 → 17). Stres testinde kâr ve alt
  çeyrek gerçekçi maliyetlerde belirgin iyi (3 kat kayma +%288, canlı dolum + kayma +%430), ama kuyruk biraz kalınlaşıyor:
  canlı dolum + kaymada %60+ 28 → 32, kill-switch 2 → 3; kötümser stop dolumunda ortanca +%31 → −%12, kill-switch 29 → 30
  (sert çöküşte tam boy: en oynak anlarda daha büyük pozisyon). Derin ek pozisyonu %175'e indirmek kuyruğu toparlıyor:
  normal +%440 (10/10), canlı dolum +%185 (8/10) ve %60+ 17 → 14; stres testinde canlı dolum + kaymada %60+ şimdikiyle aynı
  (28). %150 en temkinlisi (alt çeyrek +%1.618) ama canlı dolumda kazancın çoğunu kaybediyor (+%75).
- Resmi motor araştırma kancasıyla birebir aynı (muafiyet 10 çekilişin hepsinde, BTC kuralı 0. ve 3. çekilişte A kuruşu
  kuruşuna aynı; botun `attach_fall7`'si BTC'nin 7 günlük getirisini araştırmayla aynı kuralla hesaplar).
- **Eklenen ayarlar:** `FUTURES_FALL7_EXEMPT_X` (varsayılan 0 = kapalı; önerilen 2) ve `FUTURES_FALL7_BTC_PCT`
  (varsayılan 0 = kapalı; önerilen 10). Telegram: 🧯 Risk sigortaları → 💥 / 🌧️ (düşen bıçak açıkken). Canlı bot BTC'nin
  günlük mumlarını da diğer coinlerle birlikte günde bir alır; atlanan sinyal tarama kaydına "düşen bıçak: BTC de düşüşte,
  hafif çöküş" diye yazılır; muaf pozisyonun mesajında "Düşen bıçak: … ama çöküş sert …, tam boy" satırı; backtest
  başlığında 🔪 satırı muafiyeti ve atlanan sinyal sayısını gösterir, tek kural tablosunda çevre satırları var.
- **Öneri:** `FUTURES_FALL7_EXEMPT_X=2` ve `FUTURES_FALL7_BTC_PCT=10` (rapor 33'ün `FUTURES_FALL7_PCT=15`,
  `FUTURES_FALL7_SIZE_PCT=60`, `FUTURES_EXTRA_DEEP_SIZE_PCT=200` ayarlarıyla birlikte). Kuyruk riskini şimdiki düzeyde
  tutmak isteyen ayrıca `FUTURES_EXTRA_DEEP_SIZE_PCT=175` yapabilir (kâr artışı yaklaşık üçte bir az).
- Açılışta Telegram'a ayar notu gönderilmez (eskiden kalan bilgilendirme notları silindi); etkisiz / çelişen ayar uyarıları
  yalnızca `logs/bot.log`'a yazılır.

#### Rapor 35 araştırması: seri (son işlemlere göre ek pozisyon) + BTC haftasında ilk pozisyon şartı (Kasım 2026)
Taban: H11 (rapor 34 ayarı: düşen bıçakta sert çöküş muafiyeti ×2 + BTC haftası kuralı %10), **4.000 USDT**, 10 çekiliş,
her ayın 1'inde başlayan 71 hesap. Şimdiki: 12 ay ortanca +%4.346, %60'ı aşan düşüş 14, zararda 2, alt çeyrek +%1.416,
kill-switch 0; canlıda ölçülen giriş dolumunda +%3.234 / 17 / 2 / +%1.211. "Eşleştirmeli": aynı çekilişteki tabanla
karşılaştırma (ortancası iyi çekiliş, ortanca farkı, alt çeyreği iyi çekiliş, %60'ı aşan düşüş farkı).

**Ön eleme (H11 işlemleri, 0. çekiliş, işlem başı net; 2020-23 / 2024-26; 1. çekiliş aynı yönde):**

| Ölçü | Kova | İşlem başı net |
|---|---|---|
| Ek pozisyon: stratejinin son 10 kapanan işleminin ortalaması | < −%1 (567 işlem) | +%0.04 (+0.06 / −0.03) |
| | −%1 … −%0.3 · −%0.3 … +%0.2 · +%0.2 … +%0.8 | +%0.32 · +%0.39 · +%0.49 |
| | ≥ +%0.8 (960 işlem) | **+%1.00 (+0.99 / +1.04)** |
| İlk pozisyon: aynı ölçü | sıralı değil | +%0.18 … +%0.31 (soğuk kovada 57 işlem +%1.06) |
| BTC 7 günde %10+ düşmüş, bıçak olmayan coinde ilk pozisyon, düşüş / eşik < 1.35 | 153 işlem | −%0.14 (−0.23 / +0.13); 2021, 2022, 2024, 2026'da eksi |
| Ayı piyasasında (BTC < 100 günlük ortalama) düşüş / eşik 2-3 · ≥3 | 392 · 343 işlem | +%0.62 · +%1.45 (ayı dışında +%0.34 · +%1.08) |
| Destek bölgesinde düşüş / eşik < 1.35 | 120 işlem | −%0.40 |

Ek pozisyonlar dalganın içinde açılıyor; dalgada önceki pozisyonlar kazandıysa piyasa dönüyor ve yeni ek pozisyonlar da
dönüyor; zarar kesler sürüyorsa çöküş derinleşiyor ve ek pozisyon ~%0 kazandırıyor.

| Fikir | 12 ay ortanca (eşleştirmeli) | Karar |
|---|---|---|
| Seri soğukken (son 10 < −%1) ek pozisyona hiç girmemek | +%3.866 (1/10, −%265); %60+ 14 → 6.5 | Kötü: kâr düşüyor |
| Son 2 saatte kapananlara göre ek pozisyona girmemek | −%143 | Kötü |
| Ayı küçültmesi düşüş ≥ eşik ×2 / ×3 olan çöküşte yok | +%126 (düşüş +5) · +%6 | Kaldıraç gibi / etkisiz |
| Tüm küçültmelerden (ayı, destek, kalite, durulmuş, yalnız çöküş, bıçak) muaf: oran ≥3 | +%26 (alt çeyrek 7/10) | Etkisiz |
| Destek bölgesinde hafif çöküşe girmemek · derin ek büyütmesi yalnız 1 saatlik pencerede | −%120 · ±0 | Kötü / etkisiz |
| **Seri: son işlemlerin ortalamasına göre ek pozisyon boyu (soğukta ×0.5, sıcakta ×1.25-1.5)** | | **Eklendi (`FUTURES_STREAK_*`)** |
| **BTC haftasında her coinde ilk pozisyon için düşüş ≥ eşik ×1.35** | +%4.630 (9/10, +%163), zararda 2 → 1.5 | **Eklendi (`FUTURES_FALL7_BTC_FIRST_X`)** |

| Ayar | Normal maliyet: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli | Canlı dolum: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli |
|---|---|---|---|---|
| Şimdiki (H11) | +%4.346 / 14 / +%1.416 | – | +%3.234 / 17 / +%1.211 | – |
| Seri son 10: soğuk ×0.5 · sıcak ×1.25 | +%4.674 / 9.5 / +%1.687 | 9/10, +%207, 8/10, −4.5 | +%3.490 / 12 / +%1.393 | 10/10, +%292, 10/10, −6.0 |
| Seri son 10, soğuk eşik −%0.5 · soğuk ×0.35 · sıcak eşik +%0.5 · sıcak ×1.5 | +%4.648 … +%4.716 / 4.5-9 | 9-10/10, +%236 … +%422 | | |
| Seri son 20 · son 7 · son 3 | +%4.621 · +%4.738 · +%4.915 / 4-6 | 8-10/10, +%251 … +%571 | | |
| Seri son 5: soğuk ×0.5 · sıcak ×1.25 | +%4.894 / 5 / +%1.770 | 10/10, +%442, 9/10, −7.5 | +%3.821 / 10.5 / +%1.409 | 10/10, +%435, 9/10, −7.5 |
| Seri son 5, soğuk eşik −%0.5 | +%5.021 / 3 / +%1.782 | 10/10, +%475, 9/10, −10.0 | | |
| Seri son 5, sıcak ×1.5 | +%4.910 / 6 / +%1.745 | 10/10, +%556, 8/10, −6.5 | | |
| Seri son 5 + BTC ilk ×1.35 | +%5.002 / 5 / +%1.763 | 10/10, +%492, 9/10, −8.0 | +%3.904 / 10 / +%1.476 | 10/10, +%554, 7/10, −7.5 |
| Seri son 5 (×0.5 / ×1.5) + BTC ilk ×1.35 | +%5.061 / 5 / +%1.854 | 10/10, +%624, 10/10, −8.0 | +%4.040 / 8.5 / +%1.528 | 10/10, +%745, 7/10, −9.0 |
| Resmi motor, aynı ayar (sıcak ×1.5) | +%5.034 / 4 / +%1.735 | 10/10, +%690, 9/10, −7.0 | +%4.093 / 8 / +%1.412 | 10/10, +%792, 6/10, −10.0 |
| **Resmi motor: seri son 5 (×0.5 / ×1.25) + BTC ilk ×1.35** | **+%5.030 / 4 / +%1.815**, zararda 2 → 0 | **10/10, +%465, 10/10, −9.0** | **+%4.111 / 6.5 / +%1.496** | **10/10, +%747, 7/10, −11.5** |
| (Bilgi) Seri son 10 + BTC ilk ×1.35 + 9x | +%5.204 / 14 / +%2.461 | 10/10, +%923, 10/10, 0.0 | +%4.095 / 17.5 / +%1.741, bir çekilişte kill-switch 3 | 10/10, +%824, 8/10, +1.5 |

| Stres (0. çekiliş, 71 hesap; resmi motor) | Şimdiki (H11) | Seri son 5 (×0.5 / ×1.25) + BTC ilk ×1.35 | Aynısı, sıcak ×1.5 |
|---|---|---|---|
| 3 kat kayma | +%3.158, alt çeyrek +%1.483, zararda 2, %60+ 26, kill 0 | +%4.375, +%1.598, 2, 14, 0 | +%4.668, +%1.594, 2, 14, 0 |
| Canlı dolum + 3 kat kayma | +%2.977, +%875, zararda 7, %60+ 32, kill 3 | +%4.280, +%1.266, 2, 23, 0 | +%4.241, +%1.319, 2, 22, 0 |
| Kötümser stop dolumu (en kötü durum) | ortanca −%12, alt çeyrek −%61, zararda 37, kill 30 | +%194, −%6, 20, 15 | +%191, −%28, 20, 17 |

Okuma:
- Denenen her seri varyantı (son 3-20 işlem, eşik −%0.5 / −%1 / +%0.5 / +%0.8, boy ×0.35-0.5 / ×1.25-1.5) iki maliyette de
  ortancayı 8-10 çekilişte, alt çeyreği 8-10 çekilişte iyileştiriyor ve %60'ı aşan düşüşü çekiliş başına 4-10 hesap
  azaltıyor: kâr artarken risk düşüyor. Soğuk tarafın bedeli yok (o ek pozisyonlar zaten ~%0), sıcak taraf kârı artırıyor.
- 2020, 2021, 2022 ve 2023-25 başlangıçlarının hepsinde daha iyi (resmi motor, ×1.25: 2020 +%88.234 → +%96.765, 2021
  +%3.875 → +%6.095, 2022 +%170 → +%280, 2023-25 +%4.451 → +%4.973).
- Stres testinin her senaryosunda da iyi: canlı dolum + 3 kat kaymada kill-switch 3 → 0, kötümser stop dolumunda (en kötü
  durum) 30 → 15. Sıcak ×1.5 kârı neredeyse aynı tutup riski biraz artırıyor; bu yüzden ×1.25 önerildi.
- Riski düşürdüğü için kaldıraç da artırılabilir görünüyor (9x: normal maliyette düşüş şimdikiyle aynı, ortanca +%923) ama
  canlı dolumda bir çekilişte kill-switch 3 kez çalıştı; önerilmiyor, kaldıraç sizin kararınız.
- Resmi motor kapanan işlemin netini emir defteri kayması dahil (canlıdaki gibi) sayar; araştırma kancası kaymadan önceki
  neti kullanıyordu, bu yüzden rakamlar çok az farklı (son 5, ×0.5 / ×1.25: araştırma +%4.894, resmi +%4.921). BTC ilk
  pozisyon kuralı resmi motorda araştırmayla birebir.
- **Eklenen ayarlar:** `FUTURES_STREAK_TRADES` (10), `FUTURES_STREAK_COLD_PCT` (−1), `FUTURES_STREAK_COLD_SIZE_PCT` (100 =
  kapalı), `FUTURES_STREAK_HOT_PCT` (0.8), `FUTURES_STREAK_HOT_SIZE_PCT` (100 = kapalı); `FUTURES_FALL7_BTC_FIRST_X` (0 =
  kapalı). Telegram: 🌊 Dalga modu → 🧊 / 🔥 (sayfada "şu an" ortalaması da yazar), 🧯 Risk sigortaları → 🥇. Canlı bot
  kapanan her vadeli işlemin netini durum dosyasına yazar; pozisyon mesajında "Seri: son 5 işlemin ortalaması …" satırı,
  atlanan sinyal tarama kaydında "BTC haftası düşüşte: ilk pozisyonda hafif çöküş"; backtest başlığında 🔥 satırı, 🔪 satırında
  atlanan ilk pozisyon sayısı, tek kural tablosunda çevre satırları.
- **Öneri:** `FUTURES_STREAK_TRADES=5`, `FUTURES_STREAK_COLD_PCT=-1`, `FUTURES_STREAK_COLD_SIZE_PCT=50`,
  `FUTURES_STREAK_HOT_PCT=0.8`, `FUTURES_STREAK_HOT_SIZE_PCT=125`, `FUTURES_FALL7_BTC_FIRST_X=1.35`.
- ⚠️ **Rapor 46 düzeltmesi:** bu bölümdeki ve rapor 45'e kadarki seri rakamları hatalı motorla ölçüldü (sinyal
  dakikasında kapanan, canlıda henüz bilinmeyen işlemler de sayılıyordu). Düzeltilmiş motorda soğuk taraf kazandırmıyor:
  önerilen `FUTURES_STREAK_COLD_SIZE_PCT=100`. Bkz. "Rapor 46".

#### Rapor 36 araştırması: seriyi fren ve derin ek pozisyonla birleştirmek (Kasım 2026)
Taban: H12 (rapor 35 ayarı: seri son 5, soğuk −%1 ×0.5 / sıcak +%0.8 ×1.25 + BTC haftasında ilk pozisyon ×1.35),
**4.000 USDT**, 10 çekiliş, her ayın 1'inde başlayan 71 hesap. Şimdiki: 12 ay ortanca +%5.030, %60'ı aşan düşüş 4, zararda
0, alt çeyrek +%1.815, kill-switch 0; canlıda ölçülen giriş dolumunda +%4.111 / 6.5 / 1.5 / +%1.496. "Eşleştirmeli": aynı
çekilişteki tabanla karşılaştırma (ortancası iyi çekiliş, ortanca farkı, alt çeyreği iyi çekiliş, %60'ı aşan düşüş farkı).

**Ön eleme (H12 işlemleri, 0. çekiliş, işlem başı net; son 5 kapanan işlemin ortalamasına göre):**

| Seri | İlk pozisyon | Ek pozisyon | Dalgada yeniden giriş | Ek pozisyon, düşüş ≥ eşik ×3 |
|---|---|---|---|---|
| Soğuk (< −%1) | +%0.12 (115) | **−%0.95** (493; zarar kes %30) | −%0.56 (335) | −%1.61 (86) |
| Orta | +%0.22 (1.016) | +%0.29 (2.601) | +%0.23 (1.663) | +%0.18 (306) |
| Sıcak (≥ +%0.8) | +%0.42 (1.018) | **+%1.33** (1.345) | +%1.41 (1.035) | **+%2.67** (416; Kâr Al %51) |

Piyasa genelinin gölge işlemleriyle (her sinyalin tek başına sonucu, son 30-60 dk) ölçülen seri bu ayrımı yapmıyor:
botun kendi seçtiği (dalganın en derin) işlemlerinin sonucu daha iyi bir dalga göstergesi.

| Fikir | 12 ay ortanca (eşleştirmeli) | Karar |
|---|---|---|
| Soğuk seride ek pozisyona hiç girmemek (soğukluk 30-120 dk'da sona erse de) | −%330 … −%604; düşüş +3 | Kötü: küçük boylu pozisyon yuvayı tutup sonraki kötü girişleri de engelliyor (rapor 30'daki gibi) |
| Soğuk seride dalgada yeniden girişi kapatmak | −%1.573 (süre sınırıyla −%1.546) | Çok kötü |
| Soğuk seride ek pozisyonda zarar kes %3-3.5 · Kâr Al %4 · zaman stopu 20 dk | −%61 … +%45 | Etkisiz / kötü |
| Soğuk seride short (long yerine; aynı çıkışlar · Kâr Al / zarar kes %3 · %4) | +%155 (5/10, alt çeyrek 3/10) · +%52 · −%567 | Etkisiz / kötü |
| Sıcak seride ilk pozisyon ×1.2 · Kâr Al %7 · zaman stopu 90 dk | +%281 (alt çeyrek 1/10, düşüş +3) · −%63 · −%75 | Kaldıraç gibi / kötü |
| Soğuk seride ilk pozisyon ×0.5 | −%245 | Kötü |
| Sıcak seride +1 / +2 ek yuva · dalga kapısı ≥8 coin · ek pozisyonda oran ≥1.2 | +%106 · +%176 · −%38 · +%229 (alt çeyrek 1-5/10) | Zayıf |
| 24 saat freni kapalı · fren boyu %70 · ek pozisyon %25 · en fazla 5 pozisyon · 9x | +%457 (düşüş +24) · +%332 (+11.5) · −%603 · −%65 · +%608 (+7; canlı kill 2) | Riskli / kötü |
| **Sıcak seride ek pozisyona 24 saat freni yok** | +%5.255 (10/10, +%293), düşüş +2.5; canlı +%111 (9/10) | Hibritin parçası |
| **Sıcak seride derin ek pozisyon ×1.2 ve Kâr Al %8** | +%5.214 (8/10, +%252), alt çeyrek 8/10; canlı +%67 | Hibritin parçası |
| **Soğuk seride ek pozisyon %25 (şimdi %50)** | +%5.244 (9/10, +%155) | Hibritin parçası |
| **Üçü birlikte (hibrit)** | **+%5.632 (10/10, +%692)** | **Eklendi, önerildi** |

| Ayar | Normal maliyet: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli | Canlı dolum: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli |
|---|---|---|---|---|
| Şimdiki (H12) | +%5.030 / 4 / +%1.815 | – | +%4.111 / 6.5 / +%1.496 | – |
| Fren sıcak ek + sıcak derin ×1.2 / Kâr Al %8 | +%5.519 / 5 / +%2.373 | 10/10, +%590, 9/10, +1.0 | +%4.287 / 8.5 / +%1.894 | 9/10, +%231, 9/10, +1.0 |
| **Hibrit: + soğuk ek %25 (resmi motor)** | **+%5.632 / 4 / +%2.352** | **10/10, +%692, 9/10, −0.5** | **+%4.396 / 9 / +%1.691**, zararda 1.5 → 0.5 | **9/10, +%357, 9/10, +1.0** |
| Hibrit, Kâr Al %7 · %9 | +%5.414 · +%5.209 | 10/10, +%529 · 9/10, +%439 | | |
| Hibrit, derin ×1.1 · ×1.3 | +%5.466 · +%5.684 | 10/10, +%624 · +%719 | | |
| Hibrit, soğuk %35 · derin eşik ×2.5 | +%5.689 · +%5.646 | 10/10, +%690 · +%726 | | |

| Stres (0. çekiliş, 71 hesap) | Şimdiki (H12) | Hibrit |
|---|---|---|
| 3 kat kayma | +%4.375, alt çeyrek +%1.598, zararda 2, %60+ 14, kill 0 | +%4.786, +%1.721, 1, 19, 0 |
| Canlı dolum + 3 kat kayma | +%4.280, +%1.266, zararda 2, %60+ 23, kill 0 | +%4.742, +%1.347, 2, 23, 0 |
| Kötümser stop dolumu (en kötü durum) | ortanca +%194, alt çeyrek −%6, zararda 20, kill 15 | +%463, +%35, 15, 10 |

Okuma:
- Komşuların hepsi şimdikinden iyi (Kâr Al %7-9, derin boy ×1.1-1.3, soğuk boy %25-35, derin eşik ×2.5-3: ortanca 9-10/10,
  alt çeyrek 8-10/10). 2020, 2021, 2022 ve 2023-25 başlangıçlarının hepsinde daha iyi (2021: +%6.095 → +%6.545).
- Canlı dolumda kazanç daha küçük (+%357) ama 10 çekilişin 9'unda var; %60'ı aşan düşüş çekiliş başına +1. Stres testinde
  en kötü durumda kill-switch 15 → 10; 3 kat kaymada %60+ 14 → 19.
- Resmi motor araştırma kancasıyla aynı ortancayı veriyor (+%5.632 / canlı +%4.396); tek tek hesaplarda küçük farklar var
  (resmi motor sıcaklığı kapanan işlemin emir defteri kayması dahil netinden ölçer, canlıdaki gibi).
- **Eklenen ayarlar:** `FUTURES_STREAK_HOT_DEEP_SIZE_PCT` (100 = kapalı), `FUTURES_STREAK_HOT_DEEP_TP_PCT` (0 = kapalı),
  `FUTURES_STREAK_HOT_BRAKE` (false). "Derin" = düşüş ≥ eşik × `FUTURES_EXTRA_DEEP_X`; "sıcak" = son işlemlerin ortalaması
  ≥ `FUTURES_STREAK_HOT_PCT`. Telegram: 🌊 Dalga modu → 💎 / 🎯 / 🚦. Pozisyon mesajında "Sıcak seri + derin çöküş: …" ve
  "Sıcak seri: 24 saat freni …" satırları; backtest başlığındaki 🔥 satırında sayıları, tek kural tablosunda çevre satırları.
- **Öneri:** `FUTURES_STREAK_COLD_SIZE_PCT=25`, `FUTURES_STREAK_HOT_DEEP_SIZE_PCT=120`, `FUTURES_STREAK_HOT_DEEP_TP_PCT=8`,
  `FUTURES_STREAK_HOT_BRAKE=true`.
- ⚠️ **Rapor 46 düzeltmesi:** soğuk taraf ve fren muafiyeti hatalı motorla seçildi. Düzeltilmiş motorda önerilen
  `FUTURES_STREAK_COLD_SIZE_PCT=100` ve `FUTURES_STREAK_HOT_BRAKE=false`; sıcak derin ek pozisyon (120 / Kâr Al 8) hâlâ
  kazandırıyor. Bkz. "Rapor 46".

#### Rapor 37 araştırması: seri kademeleri, kapasite ve ilk pozisyon (Kasım 2026)
Taban: H13 (rapor 36 ayarı: seri + sıcak derin ek ×1.2 / Kâr Al %8 + sıcakta ek pozisyona fren yok + soğuk ek %25),
**4.000 USDT**, 10 çekiliş, her ayın 1'inde başlayan 71 hesap. Şimdiki: 12 ay ortanca +%5.632, %60'ı aşan düşüş 4,
alt çeyrek +%2.352, kill-switch 0; canlıda ölçülen giriş dolumunda +%4.396 / 9 / +%1.691. **Yeni kural eklenmedi.**

Sunucudaki rapor (rapor 10, tek çekiliş) H13'ü H12'ye göre 12 ay ortancası +%6.169 → +%6.246, %60'ı aşan düşüş 4 → 8
gösteriyor; araştırmada da canlı dolumda düşüş biraz artıyordu (rapor 36: 6.5 → 9).

**Ön eleme (H13 işlemleri, 0. çekiliş, işlem başı net):**

| Ölçü | Kova | İşlem başı net |
|---|---|---|
| Ek pozisyon: son 5 işlemin ortalaması | < −%2 (147) · −%2 … −%1 (335) | **−%2.35** (zarar kes %54) · −%0.27 |
| | −%1 … 0 · 0 … +%0.8 | +%0.23 · +%0.35 |
| | +%0.8 … +%2 · +%2 … +%3.5 · ≥ +%3.5 (240) | +%0.85 · +%1.22 · **+%3.03** (Kâr Al %42) |
| Sıcak seride ek pozisyon: dalganın ilk pozisyonundan beri | 0-15 dk (940) · 15-30 dk · 30-60 dk | **+%1.65** · +%0.63 · +%0.71 |
| Sıcak seri yeni mi başladı (önceki işlemde sıcak değildi) | evet (242) · hayır (1.099) | +%1.34 · +%1.35 (fark yok) |

| Fikir | 12 ay ortanca (eşleştirmeli) | Karar |
|---|---|---|
| Çok sıcak seride (≥ +%2 / ≥ +%3.5) ek pozisyon ×1.5 / ×2 · ikisi kademeli | +%5 · −%47 · −%56 | Etkisiz: mevcut sıcak kural farkı zaten topluyor |
| Çok soğuk seride (< −%2) ek pozisyon ×0.1 | +%3 | Etkisiz |
| Sıcak seride dalganın ilk 15 dk'sındaki ek pozisyon ×1.25 | +%101 (6/10) | Zayıf |
| Çok sıcak seride ilk pozisyon ×1.2 · sıcak seri + BTC haftası düşüşte ek ×1.2 | +%40 · ±0 | Etkisiz |
| Büyük hesapta (≥20.000 / 50.000 / 100.000 USDT) her sinyale +2 / +3 yuva | −%273 · −%188 · −%151 | Kötü |
| Yalnız çöküşte (0-1 coin) hafif ilk pozisyona girmemek · ≤4 coinde ×0.5 | −%168 · −%171 | Kötü |
| Dalgada (≥10 coin) ilk pozisyon ×1.2 | +%113, düşüş +4.5, bir çekilişte kill-switch | Kaldıraç gibi |
| **Sıcak seride derin ek pozisyonda derinlik payı %20 / %25 / %30 (şimdi %12.5)** | **+%178 (9/10) / +%83 (10/10) / +%93**; A 6,96 → 7,45-7,85 milyon | Karışık (aşağıda) |

**Derinlik payı.** A'da işlemlerin %74'ü emir defteri sınırına takılıyor: hesap büyüdükçe darboğaz boy değil kapasite. En
iyi işlemlerde (sıcak seri + derin çöküş) sınırı gevşetmek normal maliyette 12 ay ortancasını, A'yı ve seçim / doğrulama
yıllık getirisini artırıyor (kayma maliyeti büyüyen pozisyona göre sayılıyor), ama canlıda ölçülen dolumda 12 ay ortancası
artmıyor (%20: +%4.349, 10 çekilişin 3'ünde iyi; %25: +%4.390). Bu yüzden eklenmedi.

**Düşüşü azaltmak isteyenler için:** `FUTURES_STREAK_HOT_BRAKE=false` (sıcak seride ek pozisyonlara da fren). %60'ı aşan
düşüş çekiliş başına 1.5 hesap azalıyor; bedeli 12 ay ortancasında normal maliyette −%233 (+%5.632 → +%5.260), canlıda
−%263 (+%4.396 → +%4.123).

#### Rapor 38 araştırması: seriye göre başabaş (Kasım 2026)
Taban: H13 (rapor 36 ayarı; rapor 37 kural eklemedi), **4.000 USDT**, 10 çekiliş, her ayın 1'inde başlayan 71 hesap.
Şimdiki: 12 ay ortanca +%5.632, %60'ı aşan düşüş 4, alt çeyrek +%2.352, kill-switch 0; canlıda ölçülen giriş dolumunda
+%4.396 / 9 / +%1.691. Bu turda seri (son işlemlerin sonucu) çıkış kurallarıyla birleştirildi (şimdiye dek yalnız boyu ve
freni değiştiriyordu) ve iki yeni ölçü denendi.

**Ön eleme (H13 işlemleri, 0. ve 1. çekiliş):**

| Fikir | Ölçü | Karar |
|---|---|---|
| Canlı seri: ek pozisyon açılırken açık pozisyonların anlık kâr / zararı | Ek pozisyonun işlem başı neti açık pozisyonların ortalamasına göre: −%4 … −%2 → +%0.71 / +%0.74, −%1 … 0 → +%0.33 / +%0.32, 0 … +%1 → +%0.60 / +%0.77, ≥ +%2 → +%0.48 / +%0.44 | Elendi: U biçimli, seriye ek bilgi vermiyor |
| Ortak çıkış: bir pozisyon kapanınca açık diğerlerini piyasa emriyle kapatmak | Etkilenen pozisyon başına fiyat farkı: Kâr Al'dan sonra −%1.34 / −%1.31, zarar kesten sonra −%0.28 / −%0.02, başabaştan sonra −%0.56 / −%0.63 | Elendi |
| Ortak çıkış: diğerlerinin stopunu girişe çekmek | −%0.03 … −%0.06 | Elendi |

| Fikir | 12 ay ortanca (eşleştirmeli) | Karar |
|---|---|---|
| **Sıcak seride ek pozisyonun başabaşı +%0.6 / +%0.7 / +%0.8 / +%0.9 / +%1.0 (şimdi +%0.4)** | 8/10 +%110 · 8/10 +%131 · **8/10 +%466 (alt çeyrek 9/10)** · 8/10 +%274 · 8/10 +%236 | **Eklendi (+%0.8)** |
| Aynı kural yalnız hafif ek (düşüş < eşik ×3) · yalnız derin ek pozisyonda | 9/10 +%270 · 4/10 −%36 | Kazanç hafif ek pozisyonlardan |
| Soğuk seride ek başabaşı +%0.25 · orta seride +%0.6 · sıcakta ilk pozisyon +%1.5 | 5/10 +%14 · 6/10 +%90 · 0/10 −%340 | Etkisiz / kötü |
| Sıcak ek: başabaş tabanı +%0.3 (şimdi +%0.15) · Kâr Al %7 | 0/10 −%825 · 4/10 −%51 | Kötü |
| +%0.8 ile birlikte: taban 0 · zaman stopu 60 dk · zarar kes %6 / %4 · derin Kâr Al %10 | 8/10 +%283 · 7/10 +%157 · 8/10 +%409 (düşüş +3) / 6/10 +%293 · 8/10 +%249 | Daha iyi değil |
| +%0.8, sıcak eşiği +%1.2 / +%0.5 (şimdi +%0.8) | 7/10 +%454 / 8/10 +%416 | Komşular iyi |
| Derin ek pozisyonda (seriye bakmadan) başabaş +%0.8 | 6/10 +%65 | Zayıf |
| Ek başabaşı coinin oynaklığına göre (sakin %0.3, oynak %0.6) · sıcakta oynaklığa göre %0.6-1.0 | 0/10 −%300 · 7/10 +%279 | Kötü / zayıf |
| Oynak coinde Kâr Al %7, sakinde %5 · yalnız oynakta %7 | 3/10 −%74 · 5/10 +%3 | Etkisiz |
| +%0.8 ile birlikte sıcak ek boy %150 · soğuk ek %35 · sıcak derin ×1.3 | 9/10 +%385 (düşüş +3) · 8/10 +%347 · 9/10 +%381 | Mevcut ayarlar yerinde |

| Ayar | Normal maliyet: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli | Canlı dolum: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli |
|---|---|---|---|---|
| Şimdiki (H13) | +%5.632 / 4 / +%2.352 | – | +%4.396 / 9 / +%1.691 | – |
| **H13 + sıcak ek başabaşı +%0.8 (resmi motor)** | **+%5.711 / 4 / +%2.638** | **8/10, +%466, alt çeyrek 9/10, %60+ +1** | **+%4.375 / 7.5 / +%2.394**, zararda 0.5 → 0 | **8/10, +%231, alt çeyrek 10/10 (+%743), %60+ ±0** |
| +%0.7 · +%0.9 | +%5.799 · +%5.806 | 8/10 +%131 · 8/10 +%274 | +%4.458 · +%4.535 | 8/10 +%117 (10/10) · 7/10 +%211 (9/10) |

| Stres (0. çekiliş, 71 hesap) | Şimdiki (H13) | + sıcak ek başabaşı +%0.8 |
|---|---|---|
| Kötümser stop dolumu (en kötü durum) | ortanca +%631, alt çeyrek +%52, zararda 15, %60+ 52, kill 10 | +%806, +%41, 15, 51, 10 |
| 3 kat kayma | +%4.786, +%1.721, zararda 1, %60+ 19, kill 0 | +%4.816, +%1.746, 2, 21, 0 |
| Canlı dolum + 3 kat kayma | +%4.742, +%1.347, zararda 2, %60+ 23, kill 0 | +%4.448, +%1.411, 2, 27, 0 |

Okuma:
- **Neden işliyor:** dalga dönerken (sıcak seri) hafif ek pozisyonlar +%0.4'te başabaşa geçip tabanda (+%0.15) kapanıyor,
  fiyat sonra Kâr Al'a gidiyordu. Tetik +%0.8 olunca bu erken çıkışlar azalıyor. Tabanı yükseltmek (+%0.3) çok kötü: sıcak
  seride ek pozisyon daha az değil daha çok alan istiyor. Derin ek pozisyonlarda (Kâr Al zaten %8) fayda yok.
- A (2020'de başlayan tek hesap) 10 çekilişin hepsinde daha büyük (normal 6,96 → 7,27 milyon; canlı 6,13 → 6,52); seçim /
  doğrulama yıllık getirisi +562 / +577 → +568 / +589; 3 kat kaymada +506 → +528.
- Canlı dolumda 12 ay ortancası yerinde kalıyor (+%4.396 → +%4.375; eşleştirmeli 10 çekilişin 8'inde iyi, +%231), alt
  çeyrek ise 10 çekilişin hepsinde iyi (+%1.691 → +%2.394): kazanç en çok kötü başlangıçlarda. %60'ı aşan düşüş canlıda
  9 → 7.5, normal maliyette çekiliş başına +1.
- Stres testinde kötümser stopta ortanca +%631 → +%806 (kill-switch 10 → 10); 3 kat kaymada aynı. Canlı dolum + 3 kat
  kaymadaki gerileme 0. çekilişe özgü: canlı dolumda kuralın geride kaldığı iki çekilişten biri (−%324; diğer sekizinde iyi).
- Resmi motor araştırma kancasıyla aynı sonucu veriyor (+%5.711 / canlı +%4.375).
- **Eklenen ayar:** `FUTURES_STREAK_HOT_BE_PCT` (0 = kapalı). "Sıcak" = son işlemlerin ortalaması ≥
  `FUTURES_STREAK_HOT_PCT`; ilk pozisyona ve soğuk / orta seriye uygulanmaz; başabaş kapalıysa etkisiz. Telegram: 🌊 Dalga
  modu → 🔓. Pozisyon mesajında "Sıcak seri: başabaş tetiği +%0.8 …" satırı ve başabaş kalkanı fiyatı; backtest başlığındaki
  🔥 satırında sayısı, tek kural tablosunda çevre satırları (+%0.6 / +%1.0 / kapalı). Aynı sürümde: sıcak seride derin ek
  pozisyonun Kâr Al'ı (%8) pozisyon mesajında artık "küçük çöküş" diye değil "sıcak seri + derin çöküş" diye yazılıyor.
- **Öneri:** `FUTURES_STREAK_HOT_BE_PCT=0.8`.

#### Rapor 39 araştırması: rapordaki ▲ satırları, kuralların yeniden denetimi, yeni birleşimler (Kasım 2026)
Taban: H14 (rapor 38 ayarı: H13 + sıcak seride ek pozisyonun başabaşı +%0.8), **4.000 USDT**, 10 çekiliş, her ayın 1'inde
başlayan 71 hesap. Şimdiki: 12 ay ortanca +%5.711, %60'ı aşan düşüş 4, alt çeyrek +%2.638, kill-switch 0; canlıda ölçülen
giriş dolumunda +%4.375 / 7.5 / +%2.394. **Yeni kural eklenmedi.**

Sunucudaki rapor (rapor 12, tek çekiliş): A 7,42 milyon, 71 hesabın 12 ay ortancası +%6.898, %60'ı aşan düşüş 8,
kill-switch 0. "Sıcak seride ek pozisyon başabaşı normal" satırı ▼ (+%185.302 → +%172.335): rapor 38 kuralı raporda da
çalışıyor.

**Rapordaki ▲ satırları 71 hesapla (rapordaki tek kural tablosu yalnız A'ya, tek çekilişe bakar):**

| Ayar | A'da | 12 ay ortanca (eşleştirmeli) | Karar |
|---|---|---|---|
| Zarar Kes %5.25 (şimdi %4.75) | ▲ +%191.044 | 5/10, −%13; alt çeyrek 3/10 | Değişiklik yok |
| Düşen bıçak: 7 günde %25 (şimdi %15) | ▲ +%190.776 | 0/10, −%506 | Kötü |
| Soğuk seride ek boy %75 · soğuk taraf kapalı | ▲ +%190.812 · +%190.709 | 0/10 −%134 (%60+ +3) · 1/10 −%274 (%60+ +5.5) | Kötü |
| Ek pozisyonlar ilkiyle eşit | ▲ +%194.394 | 0/10, −%3.018 (%60+ +9.5) | Çok kötü |

A 2020'de başlayıp 2021'de emir defteri sınırına ulaşan tek bir hesap: pozisyonu büyüten değişiklikler orada ▲ görünüyor,
bugün başlayan hesaplar için (71 hesap) ise kötü. Karar için 71 hesabın sonuçları esas alınmalı.

**Kurallar seriyle birlikte hâlâ gerekli mi? (tek tek kapatınca, eşleştirmeli):**

| Kapatılan kural | 12 ay ortanca | Karar |
|---|---|---|
| Ayı piyasası küçültmesi | 10/10 +%349, ama %60'ı aşan düşüş 4 → 13 ve bir çekilişte kill-switch | Kaldıraç gibi; kalsın |
| Destek bölgesi · kalite küçültmesi · vadeli-spot büyütmesi | 0/10 −%255 · 4/10 −%81 · 0/10 −%289 | Kalsın |
| Durulmuş küçültmesi · yalnız çöküş küçültmesi | 1/10 −%416 · 5/10 +%8 (%60+ +3.5) | Kalsın |
| 24 saat freni | 3/10 −%159, %60+ +17.5 | Kalsın |

**Ön eleme (H14 işlemleri, 0. ve 1. çekiliş):**

| Fikir | Ölçü | Karar |
|---|---|---|
| Kademeli giriş: pozisyonun %30-50'si girişin %1-3 altına konan limit emirle | İşlem başı −%0.03 … −%0.09: en kârlı işlemler fiyat girişin altına inmeden dönüyor, onlar küçük boyla kalıyor | Elendi |
| Yuva değiştirme: yuvalar doluyken gelen derin çöküş (oran ≥ 3) için en kötü / en eski açık pozisyonu kapatmak | 290 fırsat; değer ortalama +%0.04 … +%0.24, 2020-23'te eksi | Elendi |
| Sıcak seride küçültmeye takılan işlemler | Ek pozisyon: ayı ×0.75 → +%1.74 / +%1.98 (küçültülmeyenler +%1.90 / +%1.74), durulmuş +%0.30 / +%0.03, kalite +%0.56 / +%0.65; ilk pozisyon: ayı +%0.69 / +%0.60 (küçültülmeyenler +%0.85) | Ayı küçültmesi sıcak seride gereksiz görünüyor → aşağıda denendi |
| Sıcak serinin tazeliği (son kapanan işlemden beri geçen süre) | 1 günden eski sıcak seri de iyi (+%2.43 / +%2.19, az işlem) | Süre sınırı gerekmez |

**Denenen birleşimler (eşleştirmeli):**

| Fikir | 12 ay ortanca | Karar |
|---|---|---|
| Sıcak seride ilk pozisyona ayı küçültmesi yok | 9/10 +%127, alt çeyrek 9/10, %60+ ±0; canlı dolumda 7/10 +%106, %60+ +1; stres (0. çekiliş): kötümser stopta ortanca +%806 → +%637, kill-switch 10 → 13; canlı dolum + 3 kat kaymada +%4.448 → +%4.741 ama bir hesapta kill-switch | Eklenmedi: kazanç küçük, kötü durumda risk artıyor |
| Sıcak seride ayı yok (ilk + ek) · sıcak eşiği +%1.2 / +%0.5 · küçültmenin yarısı | 9/10 +%120 (canlı 8/10 +%111, %60+ +2) · 6/10 +%76 · 9/10 +%174 (%60+ +1) · 7/10 +%90 | Aynı nedenle eklenmedi |
| Ayı küçültmesi yalnız ilk pozisyona · sıcak ve orta seride ek pozisyona yok | 4/10 −%16 · 3/10 −%21 | Etkisiz |
| Sıcak seride ek pozisyona kalite / destek küçültmesi yok · ayı + kalite + destek yok | 2/10 −%62 · 4/10 −%20 · 4/10 −%6 | Kötü / etkisiz |
| Sıcak seride ilk pozisyona da 24 saat freni yok (ayı küçültmesi kaldırılarak da) | 3/10 −%159 · 2/10 −%78 | Kötü |
| Derin ilk pozisyonda (oran ≥ 3) Kâr Al %8 / %7 · yalnız dalgada %8 | 5/10 −%133 / 5/10 +%49 · 5/10 −%22 | Etkisiz |
| Dalgada ilk pozisyon (genişlik ≥ 8) başabaşı +%1.5 / +%0.8 (şimdi +%1.1) | 0/10 −%1.135 · 2/10 −%587 | Kötü |

Sonuç: H14 ayarları yerinde. Bu yapıda kalan iyileştirmeler küçük (ortancada %2 civarı) ve kötü senaryoda risk
getiriyor.

#### Rapor 40 araştırması: başabaştan sonra yeniden giriş (Kasım 2026)
Taban: H14 (rapor 38 ayarı), **4.000 USDT**, 10 çekiliş, her ayın 1'inde başlayan 71 hesap. Şimdiki: 12 ay ortanca
+%5.711, %60'ı aşan düşüş 4, alt çeyrek +%2.638, kill-switch 0; canlıda ölçülen giriş dolumunda +%4.375 / 7.5 / +%2.394.
Bu turda pozisyon kapandıktan sonra fiyatın ne yaptığına bakıldı.

**Ön eleme (H14 işlemleri, sabit tutar; kapanıştan sonraki mumun açılışında aynı coine yeni işlem, 1 dk mumlarla):**

| Kapanış → yeni işlem | En iyi ayar | İşlem başı net (2020-23 / 2024-26) | Karar |
|---|---|---|---|
| Kâr Al'dan sonra short (dönüşün geri çekilmesi) | Kâr Al %2, zarar kes %2 | −%0.40 (bütün ayarlar eksi) | Elendi: dönüş sürüyor |
| Kâr Al'dan sonra long | Kâr Al %5, zarar kes %5, 120 dk | +%0.46 (+%0.24 / +%1.28) | Zayıf |
| **Başabaştan sonra long** | Kâr Al %5, zarar kes %5, 120 dk | **+%0.66** (+%0.71 / +%0.48), kazanan %60, 3.765 işlem | Denendi |
| Zaman stopundan / zarar kesten sonra long | | +%0.08 / +%0.53 (2024-26'da +%0.03) | Zayıf |
| Uzun tutulan ikinci kol (girişten 24 saat) | | Coin 24 saatte ortanca +%5.35 (dalgada +%6.94), ama 24 saatte en kötü ortanca −%6.5, 2022'de eksi | Denenmedi: dalgada ana stratejiyle teminat için yarışır |

Başabaştan sonra long, kırılımlar (iki çekiliş): ek pozisyonda **+%0.90 / +%0.91**, ilk pozisyonda ~0; genişlik ≥ 10'da
+%0.85, < 5'te −%0.50; o an 3+ başka pozisyon açıkken +%1.11 / +%1.37, hiç yokken ~0; başabaş 3 dk içinde olduysa +%0.80;
düşüş / eşik < 1.5 olan çöküşte +%0.28, ≥ 1.5'te +%0.88-1.02.

**Tam protokol (normal maliyet, eşleştirmeli; yeniden giriş yalnız ek pozisyondan sonra ve dalgada başka pozisyon açıkken):**

| Yeniden giriş | 12 ay ortanca | Karar |
|---|---|---|
| Bütün ek pozisyonlar, Kâr Al %5 / zarar kes %5 / 120 dk | 3/10 −%330, alt çeyrek 9/10, %60+ +3 | Yuvaları tutup daha iyi sinyalleri kaçırıyor |
| Aynı, Kâr Al %8 · %6 / zarar kes %4.75 · 60 dk · yarım boy | 2/10 · 1/10 · 4/10 · 2/10 | Kötü |
| Yalnız oran ≥ 1.5 · kendi başabaşıyla (+%2 → +%0.5) | 7/10 +%351 (alt çeyrek 10/10) · 7/10 +%226 | İyi |
| **Oran ≥ 1.5 + kendi başabaşı (+%2 → +%0.5)** | **9/10 +%332, alt çeyrek 8/10, %60+ +0.5** | **Eklendi** |
| Aynı, yarım boy | 8/10 +%317, alt çeyrek 7/10, %60+ ±0 | **Önerilen** |
| Aynı, oran ≥ 2 · başabaş +%1.5 → +%0.3 · Kâr Al %6 / zarar kes %4.75 · 90 dk | 8/10 +%356 · 7/10 +%172 · 9/10 +%509 · 9/10 +%377 | Komşular iyi |
| Yeniden giriş yuva saymasın | 9/10 +%236 ama %60+ +6 (başabaşsız +11) | Riskli |

| Ayar (resmi motor) | Normal maliyet: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli | Canlı dolum: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli |
|---|---|---|---|---|
| Şimdiki (H14) | +%5.711 / 4 / +%2.638 | – | +%4.375 / 7.5 / +%2.394 | – |
| Yeniden giriş, oran ≥ 1.5, tam boy | +%6.143 / 6 / +%2.728 | 9/10, +%332, alt çeyrek 8/10, %60+ +0.5 | +%5.059 / 7.5 / +%2.624 | 8/10, +%365, alt çeyrek 8/10, %60+ +1.5 |
| **Yeniden giriş, oran ≥ 1.5, boy %50** | **+%6.237 / 4 / +%2.769** | **8/10, +%317, alt çeyrek 7/10, %60+ ±0** | **+%5.069 / 7 / +%2.564** | **9/10, +%361, alt çeyrek 7/10, %60+ ±0** |

| Stres (0. çekiliş, 71 hesap) | Şimdiki (H14) | Yeniden giriş, tam boy | Yeniden giriş, boy %50 |
|---|---|---|---|
| Kötümser stop dolumu (en kötü durum) | ortanca +%806, alt çeyrek +%41, zararda 15, %60+ 51, kill 10 | +%1.128, +%92, 14, 49, 11 | +%836, +%96, 15, 49, 8 |
| 3 kat kayma | +%4.816, +%1.746, zararda 2, %60+ 21, kill 0 | +%5.248, +%2.288, 1, 19, 0 | +%5.110, +%1.375, 2, 16, 0 |
| Canlı dolum + 3 kat kayma | +%4.448, +%1.411, zararda 2, %60+ 27, kill 0 | +%5.020, +%1.408, 2, 26, 0 | +%5.151, +%1.822, 2, 27, 0 |

Okuma:
- **Neden işliyor:** dalga sürerken ek pozisyonların çoğu fiyat dibe yeniden dokunduğu için başabaşta (+%0.15) kapanıyor;
  fiyat çoğunlukla sonra dönüyor. Yeniden giriş bu ikinci ayağı yakalıyor, kendi başabaşı dönüş olmazsa kaybı sınırlıyor.
  İlk pozisyonda, tek başına çöküşte ve hafif çöküşte (oran < 1.5) bu etki yok.
- Kazanç her dönemde var (normal, tam boy: 2021 +%6.872 → +%8.144, 2022 +%328 → +%504, 2023-25 +%5.656 → +%6.005); A 7,27
  → 7,73 milyon; seçim / doğrulama yıllık getirisi +568 / +589 → +580 / +606; 3 kat kaymada +528 → +548.
- Boy %50, ortancada tam boyla aynı kazancı veriyor ama %60'ı aşan düşüşü artırmıyor ve kötümser stopta kill-switch'i
  10'dan 8'e indiriyor (3 kat kaymada alt çeyrek daha düşük). Bu yüzden öneri %50.
- Resmi motor araştırma kancasıyla birebir aynı sonucu veriyor.
- **Eklenen ayarlar:** `FUTURES_BE_REENTRY_X` (0 = kapalı; düşüş / eşik en az bu kadar olan çöküşte), `FUTURES_BE_REENTRY_SIZE_PCT`
  (yeniden girişin boyu, normal ek pozisyonun %'si). Yeniden girişin çıkışları sabit: Kâr Al %5, zarar kes %5, başabaş +%2 →
  +%0.5, zaman stopu 120 dk. Telegram: 🌊 Dalga modu → ♻️ / 📐. Canlıda başabaş stopu Binance'te dolunca (ya da bot başabaşta
  kapatınca) aynı coine hemen piyasa emriyle girilir; zarar sonrası bekleme uygulanmaz, kill-switch / durdurma / dondurma ve
  yuva kuralları uygulanır; yalnız piyasa emriyle girişte (`FUTURES_ENTRY_ORDER=market`) çalışır. Yeniden giriş de başabaşla
  kapanırsa bir daha girilmez. Pozisyon mesajında "Başabaştan sonra yeniden giriş: …" satırı; backtest başlığında ♻️ satırı
  (sayısı ve işlem başı neti), tek kural tablosunda çevre satırları.
- **Öneri:** `FUTURES_BE_REENTRY_X=1.5`, `FUTURES_BE_REENTRY_SIZE_PCT=50`.

#### Rapor 41 araştırması: yeniden girişin uzantıları ve riski yaymak (Kasım 2026)
Taban: H15 (rapor 40 ayarı: H14 + başabaştan sonra yeniden giriş 1.5 / %50), **4.000 USDT**, 10 çekiliş, her ayın 1'inde
başlayan 71 hesap. Şimdiki: 12 ay ortanca +%6.237, %60'ı aşan düşüş 4, alt çeyrek +%2.769, kill-switch 0; canlıda ölçülen
giriş dolumunda +%5.069 / 7 / +%2.564.

Sunucudaki rapor (rapor 13, tek çekiliş): A'da 725 yeniden giriş, işlem başı net +%0.43; "yeniden giriş kapalı" satırı ▼
(+%194.127 → +%185.302). 71 hesabın 12 ay ortancası +%6.898 → +%6.787: raporun gösterdiği 0. çekiliş, kuralın ortancayı
düşürdüğü iki çekilişten biri (−%133); 10 çekilişin 8'inde ortanca, hepsinde A daha iyi.

**Ön eleme (H15 işlemleri; kapanıştan sonra aynı coine yeniden long, yeniden girişin çıkışlarıyla):** Kâr Al'dan sonra
+%0.09 / −%0.04 (2020-23'te eksi), zaman stopundan sonra ~0, ilk pozisyonun başabaşından sonra ~0; ek pozisyonun zarar
kesinden sonra (dalgada, oran ≥ 1.5) +%0.42 / +%0.59, yeniden girişin kendi başabaşından sonra +%0.57 / +%0.70, oran < 1.5
olan ek pozisyonun başabaşından sonra +%0.55 / +%0.61, sıcak seride yeniden giriş +%1.10 / +%1.20.

| Fikir | 12 ay ortanca (eşleştirmeli) | Karar |
|---|---|---|
| Yeniden giriş oran ≥ 1.25 (ek pozisyonlar zaten ≥ 1.35) | 2/10 −%185 | Kötü |
| Yeniden giriş zinciri 2 · zarar kesten sonra da · ikisi + oran 1.25 | 5/10 ±0 · 6/10 +%37 (alt çeyrek 3/10) · 2/10 −%475 | Etkisiz / kötü |
| Sıcak seride yeniden giriş tam boy · ×1.5 | 8/10 +%127 (canlı 9/10 +%73) · 8/10 +%104 | Küçük; eklenmedi |
| Büyük coinlerde (BTC, ETH, BNB, SOL, XRP, ADA, DOGE, LTC) düşük eşik (1 saatte %4) | Gölge işlem başı −%0.04 (olağan eşikte +%0.09) | Elendi |
| Vadeli-spot farkı derin işlemde başabaş +%0.8 / +%1.5 · Kâr Al %7 / %8 · 60 dk | 0-4/10 | Kötü |
| Ek pozisyon ilkinin %25'i · %20'si | 0/10 −%620 · 3/10 −%170 | Kötü |

**Riski yaymak: pozisyon sayısı + kaldıraç + 24 saat freni (eşleştirmeli; ilk pozisyonun büyüklüğü ×kaldıraç neredeyse
sabit kalır: 6 pozisyonda bakiyenin %51.8'i × 10x ≈ 4 pozisyonda %63.3 × 8x):**

| Ayar | Normal maliyet: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli | Canlı dolum: 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli |
|---|---|---|---|---|
| Şimdiki (H15: 4 pozisyon, 8x, fren boyu %50) | +%6.237 / 4 / +%2.769 | – | +%5.069 / 7 / +%2.564 | – |
| 9x | +%7.116 / 11.5 / +%2.894 | 10/10 +%798, %60+ +6.5 | +%5.526 / 16.5 / +%2.620 | 10/10 +%494, %60+ +8.5, zararda +1 |
| 5 pozisyon (8x) · 5 pozisyon + 9x | +%5.783 / 1.5 · +%6.750 / 8 | 0/10 −%574 · 10/10 +%368, %60+ +2.5 | · +%5.330 / 8.5 | · 9/10 +%525, %60+ +1 |
| 5 pozisyon + 9x + fren boyu %35 | +%6.638 / 2 / +%3.028 | 9/10 +%412, %60+ −2.5 | +%5.400 / 4 / +%2.639 | 9/10 +%575, %60+ −4.5 |
| 6 pozisyon + 9x · + fren boyu %35 | +%6.562 / 3 · +%6.496 / 0 | 9/10 +%231 · 8/10 +%96 | +%5.339 / 4 · +%5.100 / 0.5 | 9/10 +%181 · 7/10 +%203 |
| **6 pozisyon + 10x + fren boyu %35** | **+%7.228 / 2 / +%3.107** | **10/10 +%995, alt çeyrek 10/10, %60+ −3** | **+%5.894 / 3 / +%2.899** | **10/10 +%964, alt çeyrek 10/10, %60+ −4.5** |
| 6 pozisyon + 10x + fren boyu %25 · 7 pozisyon + 10x + fren %35 | | | +%5.573 / 1 · +%5.472 / 4 | 10/10 +%805 · 9/10 +%528 |
| 5 pozisyon + 10x + fren %35 · 6 pozisyon + 11x + fren %35 | +%7.224 / 6 · | 10/10 +%1.176, %60+ +2 · | +%5.723 / 7.5 · +%6.200 / 10.5 | 10/10 +%951 · 10/10 +%1.321, %60+ +2 |
| 6 pozisyon + 10x (fren %50) · 5 pozisyon + 10x | +%7.101 / 12.5 · +%7.173 / 13.5 | %60+ +6 · %60+ +10.5, kill | | |

| Stres (0. çekiliş, 71 hesap) | Şimdiki (H15) | 6 poz + 10x + fren %35 | 5 poz + 9x + fren %35 | 6 poz + 9x + fren %35 |
|---|---|---|---|---|
| Kötümser stop dolumu (en kötü durum) | ortanca +%836, alt çeyrek +%96, zararda 15, %60+ 49, kill 8 | +%1.155, +%153, 13, 41, **11** | +%933, +%114, 10, 43, 7 | +%1.170, +%195, 10, 35, 5 |
| 3 kat kayma | +%5.110, +%1.375, zararda 2, %60+ 16, kill 0 | +%5.972, +%2.444, 0, 11, 0 | +%5.470, +%1.911, 2, 6, 0 | +%5.408, +%2.353, 1, 4, 0 |
| Canlı dolum + 3 kat kayma | +%5.151, +%1.822, zararda 2, %60+ 27, kill 0 | +%6.277, +%2.459, 2, 18, 0 | +%6.035, +%1.954, 2, 13, 0 | +%5.456, +%1.355, 2, 12, 0 |

Okuma:
- Tek başına kaldıracı artırmak düşüşü büyütüyor (9x: %60+ 4 → 11.5). Pozisyon sayısını artırıp freni sıkılaştırınca aynı
  kaldıraçla düşüş azalıyor: ilk pozisyonun teminat × kaldıraç büyüklüğü neredeyse aynı kalıyor, dalgada daha çok ek
  pozisyon açılıyor, bakiye 24 saatin zirvesinin %10 altına inince yeni pozisyonlar %35 boy.
- **6 pozisyon + 10x + fren boyu %35:** normal maliyette ve canlı dolumda 10 çekilişin 10'unda iyi (+%995 / +%964), alt
  çeyrek 10/10 iyi, %60'ı aşan düşüş 4 → 2 / 7 → 3; A 7,69 → 8,58 milyon; seçim / doğrulama yıllık +578 / +603 → +599 /
  +617; her dönem iyi (2021 +%8.019 → +%9.186, 2022 +%466 → +%571, 2023-25 +%6.293 → +%7.061). Komşular (fren %25, 7
  pozisyon, 5 pozisyon + 10x) 9-10/10. **Bedeli:** 10x'te likidasyon fiyatın ~%9.5 ters gitmesinde (8x'te ~%12); stop
  dolumunun çok kötü olduğu en kötü senaryoda kill-switch 8 → 11.
- Daha temkinli seçenek: **5 pozisyon + 9x + fren boyu %35** (9/10 +%412 / canlı 9/10 +%575, düşüş azalıyor, en kötü
  senaryoda kill-switch 8 → 7).
- **Değişiklik:** `FUTURES_MAX_POSITIONS` üst sınırı 5 → 6 (açık pozisyon başına Binance istek yükü yüzünden daha
  yükseği açılmadı); Telegram 🌊 Dalga modu satırında 5 ve 6 seçenekleri. Yeni kural yok; mevcut ayarların birleşimi.
- **Öneri:** `FUTURES_MAX_POSITIONS=6`, `FUTURES_LEVERAGE=10`, `FUTURES_DAY_BRAKE_SIZE_PCT=35`.

#### Rapor 42 araştırması: derinlik sınırı, ikinci dilim ve derin çöküş sınırı (Kasım 2026)
Taban: H16 (rapor 41 önerisi: H15 + 6 pozisyon + 10x + 24 saat freni boyu %35, derinlik sınırı %12.5), **4.000 USDT**,
10 çekiliş, her ayın 1'inde başlayan 71 hesap. Şimdiki: 12 ay ortanca +%7.228, %60'ı aşan düşüş 2, alt çeyrek +%3.107,
kill-switch 0; canlıda ölçülen giriş dolumunda +%5.894 / 3 / +%2.899.

**Raporun ▲ satırları (rapor 14, tek başlangıç A) 71 hesapta (eşleştirmeli: 12 ay ortanca / alt çeyrek):**

| Satır | 12 ay ortanca | Alt çeyrek | Karar |
|---|---|---|---|
| Ek pozisyon ≥8 coin düşerken | 8/10 +%64 | 8/10 +%36 | Küçük |
| Ek pozisyon ilkinin %25'i | 0/10 −%982 | 3/10 | Kötü |
| Sıcak derin ekte Kâr Al %9 | 6/10 +%21 | 4/10 | Etkisiz |
| Yeniden giriş boyu %100 | 5/10 +%42 | 7/10 (%60+ 2 → 6) | Kötü |
| Zaman stopu 120 dk · başabaş tetiği +%0.8 · zarardan sonra 8 saat | 2/10 · 0/10 · 3/10 | 5/10 · 4/10 · 3/10 | Kötü |

Diğer yeni fikirler (eşleştirmeli): büyük dalgada (≥20 / ≥15 coin) ek pozisyonun zaman stopu 75 / 60 dk 8/10 +%114 /
+%195 (alt çeyrek 5/10 / 2/10); ek pozisyon kapısını son işlemlerin serisine göre değiştirmek (sıcakta ≥8, soğukta ≥12
coin vb.) 7-8/10 +%51 … +%102. Hepsi küçük; eklenmedi.

**Yeni yöntem: ikinci dilim.** A'daki işlemlerin %74'ü derinlik sınırına takılıyor (rapor 14: 4.990 / 6.792): hesap
büyüyünce darboğaz kapasite. Fikir: sınıra takılan pozisyona 1 dk sonra (sonraki 1 dk mumun açılışında, pozisyon hâlâ
açıksa) ikinci bir piyasa emriyle eklemek; eklenen kısım aynı pozisyon (Kâr Al / zarar kes / başabaş ilk girişe göre).
Kayma birleşik tutara girişteki defterle hesaplandı (ihtiyatlı). Ön elemede (A, 2 çekiliş, aynı çıkışla) ikinci dilimin
işlem başı neti +%0.38 / +%0.41 (2020-23 ve 2024-26 aynı); ek pozisyonda +%0.47, ilk pozisyonda +%0.27, yalnız çöküşte
(genişlik < 5) yalnız +%0.10-0.14, düşüş / eşik ≥ 3'te +%1.2-1.4.

| İkinci dilim | Normal maliyet (eşleştirmeli) | Canlı dolum (canlı tabana göre) |
|---|---|---|
| Tam (ilk dilim kadar) | 9/10 +%702, alt çeyrek 9/10, %60+ 2 → 4 | 8/10 +%287, %60+ 3 → 5 |
| Tam, girişte +%0.08 ek maliyet | 9/10 +%251 | 4/10 −%191 |
| Yarım | 9/10 +%604 (+%0.08 ek maliyetle 10/10 +%445) | 9/10 +%308, %60+ değişmedi |
| Yalnız ek pozisyonda · yalnız ilk pozisyonda | 8/10 +%226 · 10/10 +%331 | |

**Kontrol: derinlik sınırını büyütmek.** İkinci dilim pozisyonu sınırın 1.5-2 katına çıkarıyor; aynı şey sınırı
büyütmekle de oluyor ve daha iyi sonuç veriyor:

| Derinlik sınırı | 12 ay ortanca / %60+ / alt çeyrek | Eşleştirmeli | Canlı dolum | Eşleştirmeli (canlı) |
|---|---|---|---|---|
| %12.5 (şimdiki) | +%7.228 / 2 / +%3.107 | – | +%5.894 / 3 / +%2.899 | – |
| %15 | +%8.127 / 2 / +%3.515 | 10/10 +%811, alt çeyrek 10/10 | | |
| **%20** | **+%8.987 / 2.5 / +%4.404** | **10/10 +%1.837, alt çeyrek 10/10** | **+%7.237 / 3 / +%3.655** | **10/10 +%1.278, alt çeyrek 10/10** |
| %25 | +%9.198 / 1.5 / +%4.613 | 10/10 +%2.069, alt çeyrek 9/10 | +%7.411 / 2.5 / +%3.713 | 10/10 +%1.381, alt çeyrek 7/10 |
| %30 | +%9.485 / 2 / +%4.531 | %20'ye göre 9/10 +%555, alt çeyrek 5/10 | | |
| %15 + yarım ikinci dilim · %20 + yarım ikinci dilim | +%8.375 / 3.5 · +%8.850 / 3 | 10/10 +%937 · %20'ye göre 4/10 −%58 | | |

| Stres | %12.5 | %20 | %25 |
|---|---|---|---|
| Emir defteri kayması ×1.5 (10 çekiliş; ortanca / %60+ / alt çeyrek) | +%6.795 / 3 / +%3.038 | +%7.513 / 3 / +%3.735 (10/10 +%719, alt çeyrek 9/10) | +%7.570 / 3.5 / +%3.170 (10/10 +%772, alt çeyrek 6/10) |
| Emir defteri kayması ×2 | +%5.933 / 4.5 / +%2.802 | +%6.082 / 3 / +%2.961 (8/10 +%233, alt çeyrek 6/10) | |
| Kötümser stop dolumu (0. çekiliş; ortanca / alt çeyrek / zararda / %60+ / kill) | +%1.155 / +%153 / 13 / 41 / 11 | +%974 / +%206 / 11 / 48 / 9 | +%676 / +%139 / 8 / 51 / 6 |
| 3 kat kayma | +%5.972 / +%2.444 / 0 / 11 / 0 | +%7.032 / +%2.409 / 0 / 4 / 0 | +%7.419 / +%2.598 / 0 / 4 / 0 |
| Canlı dolum + 3 kat kayma | +%6.277 / +%2.459 / 2 / 18 / 0 | +%7.171 / +%2.439 / 2 / 18 / 0 | +%7.239 / +%2.352 / 2 / 16 / 0 |

Okuma:
- Rapor 28'de (8x, 4 pozisyon) %15-20 maliyet stresinde geriliyordu. Şimdiki ayarlarla hesap çok daha hızlı büyüyor ve
  sınır işlemlerin çoğunda bağlıyor: **%20** normal maliyette, canlı dolumda, emir defteri kayması 1.5 katında ve 3 kat
  kaymada daha iyi; kayma 2 katında da 8/10. Her dönem iyi: 2020 +%136.788 → +%157.755, 2021 +%9.186 → +%10.897, 2022
  +%571 → +%578, 2023-25 (ölçülen derinlik dönemi) +%7.061 → +%8.809; A 8,58 → 10,06 milyon.
- **Bedeli:** pozisyon büyüdükçe emir defterinde daha çok kayma; kötümser stop dolumunda (en kötü senaryo) ortanca +%1.155
  → +%974 (alt çeyrek +%153 → +%206, kill-switch 11 → 9). Canlıda giriş kaymasını pozisyon mesajındaki "kapanış
  fiyatından %x pahalıya" satırından izleyin.
- %25-30 ortancada biraz daha iyi ama alt çeyrek ve kayma stresinde zayıflıyor.
- **İkinci dilim:** %20'nin yanında katkısı yok (ortanca 4/10, %60+ +2); canlı botta ikinci emir ve Kâr Al emrinin
  yenilenmesi gerektirdiği için eklenmedi.

**Hibrit: sinyale göre derinlik sınırı (derin çöküşte daha büyük sınır).** Ön elemede ikinci dilimin işlem başı neti
çöküş derinleştikçe büyüyordu (düşüş / eşik < 1.5: +%0.22, 1.5-3: +%0.46, ≥ 3: +%1.3): derin çöküşte daha çok kaymayı
göze almaya değer. Taban %20, derin çöküşte daha büyük sınır (eşleştirmeli, %20'ye göre; kayma stresleri kendi
tabanlarına göre):

| Kural | Normal maliyet | Canlı dolum | Emir defteri kayması ×1.5 | Kayma ×2 |
|---|---|---|---|---|
| Düşüş ≥ eşik ×1.5'te %30 (işlemlerin ~%60'ı) | 10/10 +%986, alt çeyrek 8/10, %60+ 2.5 → 4.5 | 9/10 +%450 | 7/10 +%249 | 4/10, alt çeyrek 0/10 |
| **Düşüş ≥ eşik ×2'de %30** (~%39'u) | **10/10 +%971, alt çeyrek 8/10, %60+ 2.5 → 4** | **10/10 +%556** | **9/10 +%432** | 5/10 +%109, alt çeyrek 3/10, %60+ +2 |
| Düşüş ≥ eşik ×2'de %25 · ×3'te %30 · ×1.5'te %25 | 10/10 +%449 · 10/10 +%426 · 10/10 +%584 | | | ×3: 5/10 |
| Ek pozisyonda %30 · genişlik ≥10'da %30 | 10/10 +%803 (alt çeyrek 6/10) · 10/10 +%706 | | | |
| (Kıyas) Düz %30 | 9/10 +%555, alt çeyrek 5/10 | | | |

- Derin çöküşe büyük sınır, düz büyük sınırdan iyi (+%971 / +%555): sığ çöküşte kayma kazancı yiyor. Bedeli: %60'ı aşan
  düşüş 2.5 → 4 ve kazanç kayma modeline bağlı (kayma 2 katında yok). Resmi motor araştırma kancasıyla birebir aynı
  (A, 2 çekiliş × 2 eşik).
- **Eklenen ayar (varsayılan kapalı):** `FUTURES_DEPTH_CAP_DEEP_PCT` (0 = kapalı) ve `FUTURES_DEPTH_DEEP_X` (varsayılan
  2): çöküşün düşüşü eşiğin X katı ve üstündeyse derinliğe göre boy bu yüzdeyle; aynı taramadaki sinyallerin sırası ana
  yüzdeyle. Canlı bot girişten hemen önce aynı kuralı uygular (pozisyon notunda "derin çöküş: %30"). Telegram → 🧯 Risk
  sigortaları → 🕳️ / 📐; rapor başlığında 🕳️ satırı ve "tek kural" satırları (kapalıysa %30 / ×2, açıksa çevresi).
- **Önerilmedi (isteğe bağlı):** önce %20 ile canlıdaki giriş kaymasını izleyin; ölçülen kayma backtestin varsayımına
  yakın kalırsa `FUTURES_DEPTH_CAP_DEEP_PCT=30` eklenebilir.
- **Yeni tabanda (H17 = H16 + derinlik %20) raporun diğer ▲ satırları** (eşleştirmeli, 12 ay ortanca / alt çeyrek /
  %60+): ek pozisyon ≥8 coin 7/10 +%138 / 6/10 / aynı (küçük); TP %6 / SL %5.25 6/10 +%72 / 4/10; yalnız çöküş boyu %25
  1/10 −%299; 24 saat freni boyu %70 4/10, %60+ 2.5 → 19.5; teminat kullanımı %71 0/10 −%3.525 (%60+ 0); ek pozisyon
  ilkinin %33'ü 0/10, %60+ +5.5; ek pozisyonlar eşit 0/10 −%4.698. Hepsi tek başlangıçta (A) ▲, 71 hesapta değil.
- **Değişiklik:** Telegram 🧱 satırında %15 / %20 / %25 seçenekleri (%7.5 çıkarıldı); raporun "tek kural" satırları
  %10 / %15 / %20 / %25 (derinliğe göre boy kapalıysa %20 + kapasite önceliği); yeni isteğe bağlı derin çöküş sınırı.
- **Öneri:** `FUTURES_DEPTH_CAP_PCT=20`.

#### Rapor 43 araştırması: ek pozisyon kapısı ve elenen yeni fikirler (Kasım 2026)
Taban: H17 (rapor 42 önerisi: H16 + derinlik sınırı %20; sunucudaki rapor bu ayarla), **4.000 USDT**, 10 çekiliş, her
ayın 1'inde başlayan 71 hesap. Şimdiki: 12 ay ortanca +%8.987, %60'ı aşan düşüş 2.5, alt çeyrek +%4.404; canlıda ölçülen
giriş dolumunda (+%0.067: sunucudaki raporun 11 canlı girişinin ortalamasıyla aynı) +%7.237 / 3 / +%3.655. Sunucudaki
rapor (tek çekiliş): A 10,16 milyon, 71 hesap ortancası +%9.815, %60+ 2, kill-switch 0.

**Elenen yeni fikirler (eşleştirmeli, H17'ye göre: 12 ay ortanca / alt çeyrek / %60'ı aşan düşüş):**

| Fikir | 12 ay ortanca | Alt çeyrek | %60+ |
|---|---|---|---|
| Büyük hesapta (bakiye ≥20 bin) ek pozisyon ×2 — boştaki teminatı kullanmak | 9/10 +%645 | 7/10 | 2.5 → 10.5 |
| Aynı, bakiye ≥100 bin: ×2 · ×3 | 6/10 +%60 · 6/10 +%92 | 2/10 · 4/10 | +1 · +3.5 |
| Büyük hesapta 4 ek yuva (8 yerine en fazla 10 pozisyon) · ek yuva en güçlü %40'a · ikisi | 7/10 +%139 · 5/10 +%7 · 8/10 +%191 | 5/10 · 6/10 · 4/10 | +5 · 0 · +5 |
| Derin çöküşte (düşüş ≥ eşik ×2) Kâr Al %7 · zaman stopu 90 dk · ilk pozisyon başabaşı +%1.5 | 3/10 −%227 · 6/10 +%67 · 2/10 −%188 | 1/10 · 3/10 · 1/10 | |
| Büyük dalgada (≥20 coin) ilk pozisyon Kâr Al %7 | 4/10 −%69 | 3/10 | |
| Büyük dalgada (≥20 coin) ek pozisyon ×1.5 · ×2 | 6/10 +%176 · 7/10 +%113 | 6/10 · 6/10 | +6.5 · +9.5 |
| Büyük yuvayı yalnız çöküşe kaptırmamak (açık pozisyonların hepsi yalnız çöküşteyse dalga sinyali ilk boyla) | 4/10 ±0 | 6/10 | +1 |
| Zayıf ek pozisyon (düşüş < eşik ×1.5) yalnız ≥15 coinde | 2/10 −%58 | 3/10 | −1.5 |
| Yalnız çöküşte düşüş < eşik ×1.25 · ×2 ise girmemek | 4/10 −%442 · 4/10 −%74 | 1/10 · 1/10 | |
| İlk pozisyonda seri: soğukta %60 · sıcakta %115 | 4/10 −%58 · 8/10 +%234 | 2/10 · 3/10 | −1 · +2.5 |
| Orta dalgada (8-9 coin) yalnız derin çöküşe ek pozisyon (≥ eşik ×1.5 / ×2) | 8/10 +%159 · 5/10 +%47 | 6/10 · 6/10 | |

Ön elemeler (sabit tutar, 2 çekiliş): günün saati ve haftanın günü işlem başı netini değiştirmiyor ya da fark dönemden
döneme tersine dönüyor (03-06 UTC: 2020-23 +%0.27, 2024-26 +%0.92; hafta sonu farkı 2024 sonrası yok); hiçbir dilim eksi
değil, kural yok. Yalnız çöküşte açılan ilk pozisyon (genişlik 0-2) işlem başı yalnız +%0.04-0.06, ama bu işlemleri atlamak
ya da küçültmek 12 ay ortancasını düşürüyor (yukarıdaki satırlar; rapor 42'de boy %25 1/10).

**Ek pozisyon kapısı ≥8 coin** (`FUTURES_EXTRA_BREADTH=8`; rapor Faz 6'da küçük hesap ve 3-5x için 10 önerilmişti,
sunucudaki raporda ▲):

| | Normal maliyet | Canlı dolum | Emir defteri kayması ×1.5 | Kayma ×2 |
|---|---|---|---|---|
| Ek ≥8 coin (eşleştirmeli) | 7/10 +%138, alt çeyrek 6/10, %60+ 2.5 → 2 | 7/10 +%120, %60+ aynı | 10/10 +%270 | 10/10 +%187, alt çeyrek 4/10 |
| Derin çöküş sınırı %25 (×2) + ek ≥8 | 9/10 +%648, alt çeyrek 9/10, %60+ +1 | 10/10 +%517, alt çeyrek 7/10 | | 9/10 +%231, alt çeyrek 3/10, %60+ +1.5 |
| Derin çöküş sınırı %30 (×2) + ek ≥8 | 10/10 +%1.101, alt çeyrek 9/10, %60+ 2.5 → 3 | 10/10 +%930, %60+ aynı | 10/10 +%669, alt çeyrek 8/10 | 7/10 +%348, alt çeyrek 3/10, %60+ +2 |

| Stres (0. çekiliş; ortanca / alt çeyrek / zararda / %60+ / kill) | H17 | Ek ≥8 | Derin %25 + ek ≥8 | Derin %30 + ek ≥8 |
|---|---|---|---|---|
| Kötümser stop dolumu | +%974 / +%206 / 11 / 48 / 9 | +%980 / +%277 / 10 / 47 / 7 | +%1.017 / +%233 / 10 / 47 / 7 | +%839 / +%258 / 11 / 47 / 9 |
| 3 kat kayma | +%7.032 / +%2.409 / 0 / 4 / 0 | +%7.371 / +%2.578 / 0 / 1 / 0 | +%7.778 / +%2.487 / 0 / 1 / 0 | +%8.585 / +%2.401 / 0 / 1 / 0 |
| Canlı dolum + 3 kat kayma | +%7.171 / +%2.439 / 2 / 18 / 0 | +%7.352 / +%2.473 / 2 / 13 / 0 | +%7.796 / +%2.316 / 2 / 13 / 0 | +%8.320 / +%2.315 / 2 / 13 / 0 |

- **Ek ≥8 coin** küçük ama her koşulda tutarlı: ortanca 10 çekilişin 7-10'unda daha iyi, düşüş artmıyor; stres
  senaryolarının hepsinde şimdikinden iyi (kötümser stopta kill-switch 9 → 7, 3 kat kaymada %60+ 4 → 1).
- **Derin çöküş sınırı** (rapor 42, isteğe bağlı) ek ≥8 ile birlikte en çok kârı veriyor; tek başına düşüşü artırıyordu,
  ek ≥8 ile canlı dolumda %60+ artmıyor. Ama emir defteri kayması 2 katında alt çeyrek kötüleşiyor (3/10) ve %60+
  1.5-2 artıyor: kazanç kayma modelinin doğruluğuna bağlı. Resmi motor (`FUTURES_DEPTH_CAP_DEEP_PCT`) araştırma
  kancasıyla 710 hesap-çekilişte birebir aynı.
- **Kod değişikliği yok.** **Öneri:** `FUTURES_EXTRA_BREADTH=8`. İsteğe bağlı (daha agresif): hesap derinlik sınırına
  takılacak büyüklüğe gelip canlı giriş kayması backtestin varsayımına yakın kalırsa `FUTURES_DEPTH_CAP_DEEP_PCT=25`.

**Hangisi: yalnız ek ≥8, yalnız derin %25, ikisi birden?** (eşleştirmeli, H17'ye göre; 12 ay ortanca, parantezde %60'ı
aşan düşüş H17 → seçenek)

| Senaryo | Yalnız ek ≥8 | Yalnız derin %25 (×2) | İkisi birden |
|---|---|---|---|
| Normal maliyet | 7/10 +%138 (2.5 → 2) | 10/10 +%449 (2.5 → 2) | 9/10 +%648 (2.5 → 3) |
| Canlı dolum | 7/10 +%120 (3 → 3) | 10/10 +%388 (3 → 3.5) | 10/10 +%517 (3 → 3.5) |
| Emir defteri kayması ×1.5 | 10/10 +%270 (3 → 3) | 7/10 +%323 (3 → 3.5) | 10/10 +%579 (3 → 3) |
| Emir defteri kayması ×2 | 10/10 +%187, alt çeyrek 4/10 (3 → 3) | 5/10 +%55, alt çeyrek 2/10 (3 → 4) | 9/10 +%231, alt çeyrek 3/10 (3 → 4.5) |
| Kötümser stop (0. çekiliş; ortanca / alt çeyrek / kill) | +%980 / +%277 / 7 (H17: +%974 / +%206 / 9) | +%974 / +%116 / 9 | +%1.017 / +%233 / 7 |
| Canlı dolum + 3 kat kayma (%60+) | 13 (H17: 18) | 19 | 13 |

- İkisi birden, yalnız ek ≥8'e göre: ortanca normalde 8/10 +%404, canlıda 10/10 +%441, kayma ×1.5'te 8/10 +%301, kayma
  ×2'de 4/10 −%21 (%60+ +0.5 … +1.5). İkisi birden, yalnız derin %25'e göre: her senaryoda 8-9/10 daha iyi, risk aynı ya
  da az: derin %25 tek başına açılmamalı.
- Derin çöküş sınırı yalnız sınıra takılan pozisyonu etkiler. A'da (H17 + ek ≥8, 0. çekiliş) girişteki bakiyeye göre
  sınıra takılan işlem: 10 bin USDT altında %6.8 (derin çöküşte %0.5), 10-30 bin %15 (%14), 30-100 bin %46 (%26.5), 100
  bin üstü %76 (%24). Bakiye ~10 bin USDT'nin altındayken derin %25 neredeyse hiçbir şeyi değiştirmez.

#### Rapor 44 araştırması: yalnız çöküş çıkışları, dalga tazeliği, toplam tavan (Kasım 2026)
Taban: H18 (rapor 43 önerisi: H17 + ek pozisyon kapısı ≥8 coin; sunucudaki rapor bu ayarla), **4.000 USDT**, 10 çekiliş,
her ayın 1'inde başlayan 71 hesap. Şimdiki: 12 ay ortanca +%9.104, %60'ı aşan düşüş 2, alt çeyrek +%4.455; canlıda
ölçülen giriş dolumunda +%7.238 / 3 / +%3.626. Sunucudaki rapor (tek çekiliş): A 10,66 milyon, 71 hesap ortancası
+%10.262, %60+ 1, kill-switch 0; raporun ▲ satırları derinlik %25 ve derin çöküş sınırı (rapor 42-43'te sınandı).

**Ön elemeler (sabit tutar, 2 çekiliş, 2020-23 / 2024-26):**
- **Dalga tazeliği** (önceki dalgadan, yani genişliği ≥10 olan sinyalden, en az 6 saat önce, bu yana geçen süre): ek
  pozisyonun işlem başı neti 3 günden uzun sakinlikten sonra +%0.62-0.79, 1-3 gün içindeki artçı dalgada +%0.33-0.36
  (iki dönemde de aynı yön). İlk pozisyon 7 günden uzun sakinlikten sonra zayıf (+%0.18-0.21).
- **Son fonlama oranı:** düzenli bir ilişki yok. **BTC 7 günlük getirisi:** ilk pozisyon BTC'nin yükseldiği haftalarda
  daha zayıf (+%0.22, BTC %10+ düşmüşken +%0.45-0.49).

**Sınanan kurallar (eşleştirmeli, H18'e göre: 12 ay ortanca / alt çeyrek / %60+):**

| Fikir | 12 ay ortanca | Alt çeyrek | %60+ |
|---|---|---|---|
| Yalnız çöküşte Kâr Al %4 · %3 | 3/10 −%64 · 3/10 −%57 | 2/10 · 1/10 | |
| Yalnız çöküşte zaman stopu 30 dk · başabaş +%0.7 · Kâr Al %4 + 30 dk | 2/10 · 0/10 −%535 · 2/10 | 4/10 · 1/10 · 1/10 | |
| Derin çöküşte (≥ eşik ×2) zarar kes %6 | 5/10 +%112 | 3/10 | 2 → 6.5 |
| Sığ çöküşte (< eşik ×1.25) zarar kes %4 | 0/10 −%797 | 0/10 | |
| Taze dalgada (≥72 sa) ek pozisyon ×1.5 · çok taze (≥168 sa) ×2 | 6/10 +%176 · 3/10 | 6/10 · 5/10 | 2 → 10 · 2 → 12.5 |
| Artçı dalgada (24-72 sa) ek pozisyon ×0.6 | 4/10 ±0 | 6/10 | aynı |
| Uzun sakinlikte (≥168 sa) ilk pozisyon ×0.6 | 0/10 −%550 | 0/10 | |
| Toplam açık pozisyon tavanı bakiyenin ×6 · ×8 katı | 0/10 −%2.488 · 0/10 −%877 | 0/10 · 1/10 | +0.5 · +1.5 |
| Tavan ×7 + 11x · tavan ×8 + 12x | 0/10 · 9/10 +%164 | 0/10 · 3/10 | +2 · 2 → 12 |
| (Kıyas) 11x, tavansız | 10/10 +%934 | 7/10 | 2 → 5.5 |

- Taze dalganın işlem başı kazancı yüksek ama en büyük çöküşler (Mart 2020 gibi) tam da uzun sakinlikten sonra geliyor:
  bu dalgalarda ek pozisyonu büyütmek düşüşü katlıyor. Yalnız çöküş işlemlerine özel çıkışlar, derinliğe göre zarar kes
  ve toplam tavan da kötü. Kaldıraç (11x) bilinen kâr / düşüş takası (rapor 41).
- **Kod değişikliği ve yeni öneri yok.** Mevcut isteğe bağlı seçenek aynı: derin çöküş sınırı
  (`FUTURES_DEPTH_CAP_DEEP_PCT=25`, rapor 43'te ek ≥8 ile: canlı dolumda 10/10 +%441, kayma 2 katında 4/10).

#### Rapor 45 araştırması: coin sicili (geleceğe bakma tuzağı) ve elenen yeni fikirler (Aralık 2026)
Taban: H19 (rapor 44 + derin çöküş sınırı %25, ×2; sunucudaki rapor_5 bu ayarla: 10x, derinlik sınırı %20, ek ≥8),
**4.000 USDT**, 10 çekiliş, her ayın 1'inde başlayan 71 hesap. Şimdiki: 12 ay ortanca +%9.450, %60'ı aşan düşüş 3, alt
çeyrek +%4.632; canlıda ölçülen giriş dolumunda +%7.853 / 3.5 / +%3.997. Sunucudaki rapor (tek çekiliş): 71 hesap
ortancası +%10.586, %60+ 2, kill-switch 0.

**Raporun ▲ satırları** yalnız "· 5 dk taramayla" satırları: çöküş eşiği %8 **ve** %12, ek pencere 1 sa %5 **ve** %7.
Eşiği hem düşürmek hem yükseltmek ▲ görünüyor; çünkü kıyas satırı ("5 dk'da bir tarama", A +%108.627) tek çekilişte düşük
kalmış. Dört satırın hepsi de şimdiki ayarın (her dakika tarama, A +%282.955) çok altında. Her dakika taramada eşik
değişikliği rapor 32'de sınandı (4 sa %9 bile 1/10, −%210); yeniden sınanmadı.

**Elenen yeni fikirler:**

| Fikir | Sonuç | Karar |
|---|---|---|
| Büyük dalgada (≥8 / 12 / 20 coin düşerken) BTC ya da ETH long'u: derinliğe göre boyun boşta bıraktığı teminatı derin defterli coinde kullanmak (ön eleme, 60 çıkış ayarı) | En iyi çıkış ayarında bile işlem başı −%0.09 … +%0.22 (51-430 dalga); +%0.2'ler yalnız 51 dalgalık ≥20 coin grubunda ve iki dönemde tutarsız | Elendi |
| Teminat boştayken (≥%50 / ≥%30) ya da bakiye ≥30 bin iken ek pozisyon kapısı 3-7 coine iner | 7-8/10 +%57 … +%62, alt çeyrek 0-2/10 | Etkisiz |
| Son 30 günde çökmemiş coinde ek pozisyon ×1.5 (ön elemede +%0.79-0.86, diğer ekler +%0.49) | 7/10 +%114, alt çeyrek 3/10 | Zayıf |
| Başabaştan sonra yeniden giriş yalnız ≥3 / ≥4 pozisyon açıkken (ön elemede 2-3 pozisyonlu dalgada yeniden giriş −%0.2 … −%0.4, 6-8 pozisyonda +%0.9 … +%1.7) | 7/10 +%165, alt çeyrek 2/10 · 5/10 +%97 | Etkisiz |

**Coin sicili: geleceğe bakma tuzağı.** Fikir: her coinin daha önce kapanan işlemlerinin işlem başı neti (az işlemde genel
ortalamaya doğru büzülmüş); kötü dönen coinde ek pozisyonu küçültmek, iyi dönende büyütmek. İlk ön elemede ek
pozisyonlarda çok düzenli görünüyordu ve 71 hesapta zayıf ×0.5 + iyi ×1.25 8/10 +%342, %60+ 3 → 1 verdi; kural bot,
backtest ve Telegram için baştan sona yazıldı. Testler bir hatayı yakaladı: sicil "çıkış ≤ sinyal anı" ile
hesaplanıyordu. Çıkış zamanı çıkış mumunun açılışı olduğu için giriş dakikasında kapanan işlem (referans işlemlerin %31'i:
1.576 başabaş, 354 zarar kes, 287 Kâr Al) kendi sonucunu kendi siciline taşıyordu. "Çıkış < sinyal anı" ile (aynı referans,
3. çekiliş, ek pozisyonlar, sabit tutar):

| Sicil dilimi | Hatalı tanım | Düzeltilmiş tanım |
|---|---|---|
| < +%0.2 (zayıf) | +%0.33 | +%0.56 |
| +%0.2 … 0.45 | +%0.51 | +%0.54 |
| +%0.45 … 0.7 | +%0.83 | +%0.73 |
| ≥ +%0.7 (en iyi) | +%0.77 | +%0.47 |

- Düzeltilmiş tanımla 71 hesapta (eşleştirmeli): zayıf %50 + iyi %125 7/10 +%288 (canlı dolum 7/10, emir defteri
  kayması ×1.5 5/10, ×2 8/10), zayıf %50 + iyi %150 9/10 +%516, komşular 7-9/10 +%166 … +%434 (alt çeyrek 2-6/10);
  başka çekilişin işlemlerinden hesaplanan sicille 7/10 +%107 / +%202.
- Bu küçük farkın arkasında işlem başı bir avantaj yok (yukarıdaki dilimler düzensiz) ve büyütme tarafı en kötü
  senaryoda riski artırıyor: kötümser stop dolumunda (0. çekiliş, 71 hesap) kill-switch 7 → 10 (%125) / 16 (%150), alt
  çeyrek +%233 → +%92 / −%5.
- **Kural eklenmedi** (yazılan kod geri alındı). Ders: işlem sonucundan üretilen her ölçü yalnız sinyalden önce kapanmış
  işlemlerle (çıkış < sinyal anı) hesaplanmalı; giriş dakikasında kapanan işlem çok.
- **Kod değişikliği ve yeni öneri yok.** Şimdiki ayarlar (H19) aynen kalıyor.

**Önerilen iki yürütme değişikliği (sınandı, eklenmedi).** Rakamlar sunucunun rapor_5'inden (canlı tarama kaydı) ve
saniyelik işlem verisi olan 300 coin-gündeki 1.365 girişten (H19, sabit tutar):
- **WebSocket fiyat akışı (@kline_1m / @bookTicker):** Anlık tarama fiyatları kapanıştan 0.43 sn sonra alıyor, sinyaller
  0.44 sn'de hazır, dolum ortanca 0.6 sn. "Anlık fiyat kullanılamadı" denen 652 tarama atlanmadı, olağan hızlı yoldan
  1-2 sn geç tarandı. Bunların 424'ünün nedeni botun döngüsünün geç kalması ("tarama geç başladı"), 215'inin eksik geçmiş
  mumlar. 26.113 taramada 72 tarama hatası var. Sinyal yalnız 9 / 23.825 taramada çıkıyor, bu yüzden bu ikisinin sinyale
  beklenen etkisi ~0. API ağırlığı sınırın çok altında. WebSocket ~0.2 sn kazandırır, ama kapanıştan 0.4 / 0.6 / 1.0 sn
  sonra fiyat ortanca tam kapanışta (+%0.000; ortalama −%0.02 … +%0.01): fiyat kazancı yok. Bedeli canlı botta yeni
  bağlantı / yeniden bağlanma / kaçan mesaj riski. Mevcut anlık tarama doğrulanmış (23.825 / 23.825 taramada aynı
  sinyaller, fiyat farkı ortalama %0.005). Eklenmedi.
- **IOC limit giriş (en iyi satış + %0.05 tavan):** Tavanı aşan giriş dolmaz ya da küçük dolar. Kapanışın %0.05 / 0.10 /
  0.15 / 0.25 üstü tavanla girişlerin %29 / 19 / 13 / 7'si dolmazdı. Bunlar en güçlü anlık dönüşler: işlem başı +%0.64
  (diğerleri +%0.20), Kâr Al payı %21 (diğerleri %14). Bu işlemler pahalı dolum düşülse de kârlı; dolmasalar örneklemdeki
  toplam kâr %35 / 26 / 14 / 10 düşerdi (iki dönemde de). Yalnız çok geniş tavan (≥ +%0.3-0.5; girişlerin %3-6'sı) aşırı
  pahalı dolumu önleyip örneklemde kârı artırıyor gibi. Ama bu birkaç düzine girişe (çoğu 2020-21) ve kaba bir dolum
  modeline dayanıyor. Canlıdaki +%0.067 (11 giriş; varsayım +%0.04) da çoğunlukla fark / kayma, kapanıştan sonraki sıçrama
  değil. Eklenmedi.

#### Rapor 46 araştırması: seri kuralında geleceğe bakma düzeltildi, ayarlar yeniden seçildi (Aralık 2026)
Taban: H19 (sunucudaki rapor_6 bu ayarla), **4.000 USDT**, 10 çekiliş, her ayın 1'inde başlayan 71 hesap. "%60+" = 12 ay
içinde %60'ı aşan düşüş yaşayan hesap sayısı (71 hesapta, çekiliş ortancası); "eşli" = aynı çekilişte tabana göre daha
iyi olan çekiliş sayısı (fark ortancası).

**Hata.** Seri kuralları (`FUTURES_STREAK_*`) son 5 kapanan işlemin ortalamasına bakar. Backtest motoru bu ortalamaya
sinyal dakikasında kapanan işlemleri de katıyordu ("çıkış ≤ sinyal anı"). Çıkış zamanı çıkış mumunun açılışıdır, yani
bu işlemler sinyal anında henüz kapanmamıştı. İşlemlerin %31'i giriş dakikasında kapanıyor. Çöküş dakikasında aynı anda
açılan pozisyonların ilk dakikadaki sonucu, aynı dakikanın sonraki ek pozisyonlarının boyunu belirliyordu: ek
pozisyonların %28'inde seri durumu (soğuk / orta / sıcak) bu yüzden farklıydı. Canlı bot bu hatayı yapmadı, yalnız
gerçekten kapanmış işlemleri sayıyor. Yani **canlıdaki risk raporların gösterdiğinden yüksekti.** Rapor 45'teki coin
sicili tuzağının aynısı; o ders resmi kurala uygulanmamıştı.

**Düzeltme.** Motor artık yalnız sinyalden önce kapanan işlemleri sayıyor ("çıkış < sinyal anı", `streak_avg_at`;
`tests/test_futures_streak.py`). Canlı botta değişiklik yok. Sunucudaki rapor bu sürümle daha düşük çıkar; fark
hatadan geliyor, botun davranışından değil. Rapor 35-45'teki seri rakamları eski motorla ölçüldü.

| H19 | 12 ay ortanca | %60+ | Alt çeyrek |
|---|---|---|---|
| Eski motor (rapor_6'daki gibi) | +%9.450 | 3 | +%4.632 |
| Düzeltilmiş motor | +%7.483 | 16.5 | +%3.181 |
| Düzeltilmiş motor, canlıda ölçülen dolum | +%5.834 | 17.5 | +%2.376 |
| Seri kuralları kapalı (düzeltilmiş) | +%6.287 | 11 | +%2.356 |

**Seri kuralının parçaları (düzeltilmiş motor, H19'a göre).** Soğuk taraf artık kazandırmıyor; sıcak taraf (ek boy, derin
ek, başabaş) kazandırıyor; sıcak seride fren muafiyeti büyük düşüşü ikiye katlıyor.

| Değişiklik | 12 ay ortanca | %60+ | Alt çeyrek | Eşli: ortanca | Eşli: alt çeyrek |
|---|---|---|---|---|---|
| H19 (düzeltilmiş) | +%7.483 | 16.5 | +%3.181 | – | – |
| Soğuk taraf kapalı | +%7.477 | 16 | +%3.945 | 4/10 (−43) | 9/10 (+774) |
| Sıcak fren muafiyeti kapalı | +%6.945 | 8.5 | +%2.657 | 0/10 (−515) | 2/10 (−655) |
| Sıcak başabaş kapalı | +%7.103 | 17.5 | +%3.184 | 2/10 (−582) | 5/10 (+2) |
| Sıcak derin ek kapalı | +%6.941 | 15 | +%2.730 | 1/10 (−826) | 3/10 (−152) |
| Sıcak ek boyu %100 | +%7.164 | 15.5 | +%3.226 | 2/10 (−295) | 5/10 (+15) |
| Soğuk −2 / %25 · −0.5 / %50 · son 3 işlem | +%7.329 · +%7.473 · +%6.874 | 17 · 16.5 · 20.5 | | 4 · 2 · 1/10 | |
| Kaldıraç 9x · 8x | +%6.236 · +%5.254 | 14 · 10 | | 0/10 (−1.164 · −2.382) | |
| 5 pozisyon | +%7.990 | 17.5 | +%3.064 | 7/10 (+476) | 4/10 (−198) |
| 24 saat freni %10 / %25 · %7 / %35 | +%7.095 · +%7.245 | 17.5 · 16.5 | | 4 · 2/10 | 0 · 7/10 |
| Düşüşte küçültme 30 / 60 · 40 / 50 | +%6.478 · +%7.049 | 9 · 11.5 | | 1 · 1/10 | |

**Canlıda bilinebilen yeni "soğuk dalga" ölçüleri (yeni fikirler, hepsi elendi).** Hatalı motordaki kazanç aynı
dakikanın sonuçlarından geliyordu; bunların canlıda bilinebilen vekilleri denendi:

| Fikir | Sonuç | Karar |
|---|---|---|
| Açık pozisyonların anlık K/Z'si (sinyalden önce açılmış olanlar; ortalama < −%2 / −%3 ya da en kötüsü < −%4 → ek ×0.5; ortalama ≥ +%1 → ek ×1.25) | 0-7/10, fark −236 … +62; %60+ değişmedi | Gürültü |
| Ek pozisyonu 1 dk ertele (aynı dakikada açılanların ilk dakikası görülsün) | 0/10 −2.878, %60+ 16.5 → 25 | Çok kötü: sıçrama çoğunlukla ilk dakikada |
| Aynı dakikada en fazla 4 pozisyon | 1/10 −403, %60+ 13.5 | Kötü |
| Aynı dakikadaki sinyal sayısı < 12 → ek ×0.5 · ≥ 12 → ek ×1.25 | 4/10 −193 · 9/10 +231 ama %60+ 21 | Kaldıraçtan pahalı risk |
| Ek pozisyon kapısı 10 / 12 coin | 2-3/10 | Kötü |
| Son 15 dk'da kapanan işlemler < −%1 → ek ×0.25 ("dalga soğuğu") | 0/10 −1.256, %60+ 5 | Riski azaltıyor, pahalı |
| Son 60 dk'nın zirvesinden %5 düşüş → ek ×0.5 ("kısa fren") | 2/10 −1.061, %60+ 1 | Riski azaltıyor, pahalı |

**Birleşimler.** A = soğuk taraf kapalı + sıcak fren muafiyeti kapalı. Düşüşte küçültme (`FUTURES_DD_SCALE_*`: sermaye
zirvesinin %40 altında yeni pozisyonlar %50 boy) düzeltilmiş motorda en ucuz risk freni; açtığı risk payı kaldıraçla kâra
çevriliyor:

| Aday | 12 ay ortanca | %60+ | Alt çeyrek | Eşli: ortanca | Eşli: alt çeyrek |
|---|---|---|---|---|---|
| H19 (düzeltilmiş) | +%7.483 | 16.5 | +%3.181 | – | – |
| A | +%7.238 | 9 | +%3.225 | 2/10 (−216) | 4/10 (−102) |
| A + küçültme 40 / 50 | +%6.712 | 1 | +%2.309 | 1/10 (−895) | 2/10 (−1.026) |
| A + küçültme 40 / 50 + 11x | +%7.391 | 4.5 | +%2.578 | 3/10 (−140) | 2/10 (−748) |
| A + küçültme 40 / 50 + 12x | +%8.345 | 7.5 | +%2.737 | 8/10 (+655) | 4/10 (−119) |
| A + küçültme 40 / 50 + 13x · 14x | +%8.253 · +%8.473 | 13.5 · 21 | | 7 · 9/10 | 3 · 4/10 |
| **Güvenli:** A + küçültme 40 / 50 + 12x + fren %7 | +%8.499 | **6** | +%2.981 | 8/10 (+575) | 5/10 (−242) |
| Soğuk kapalı + küçültme 40 / 50 + 12x | +%8.896 | 15 | +%3.497 | 10/10 (+1.494) | 5/10 (−18) |
| **Dengeli:** soğuk kapalı + küçültme 40 / 50 + 12x + fren %7 | **+%8.919** | 12 | **+%3.899** | **10/10 (+1.587)** | **7/10 (+558)** |
| Soğuk kapalı + küçültme 30 / 50 + 12x · 30 / 50 + 13x | +%8.242 · +%8.958 | 11.5 · 16 | | 9 · 10/10 | 5 · 5/10 |
| A + küçültme 40 / 50 + 12x + fren %7 / %50 | +%8.480 | 22 | | 9/10 | |

"Fren %7" = 24 saat freni %7 / %35 (şimdiki %10 / %35). Fren boyunu %35'ten %50'ye çıkarmak büyük düşüşü 6'dan 22'ye
çıkarıyor; kaldıraç 12x'ten 13-14x'e çıkınca da büyük düşüş hızla artıyor.

**Stres testleri** (eşli: aynı stresteki H19'a göre; sert stresler 0. çekilişte, kill-switch açık):

| Stres | H19 | Güvenli | Dengeli |
|---|---|---|---|
| Canlıda ölçülen dolum: ortanca (eşli) | +%5.834 | +%5.724 (7/10, +123) | **+%7.306 (10/10, +1.376)** |
| … %60+ · alt çeyrek | 17.5 · +%2.376 | **6** · +%1.929 | 14 · +%2.700 |
| Emir defteri kayması ×1.5: ortanca (eşli) | +%5.857 | +%6.332 (8/10, +707) | **+%7.317 (10/10, +1.316)** |
| … %60+ · alt çeyrek | 18 · +%2.502 | **6** · +%2.440 | 15.5 · +%3.119 |
| Kayma ×2: ortanca (eşli) | +%4.972 | +%5.181 (7/10, +301) | **+%5.780 (10/10, +1.138)** |
| … %60+ · alt çeyrek | 21 · +%2.249 | **10** · +%1.879 | 19.5 · +%2.234 |
| Kötümser stop: ortanca · zararda · kill-switch | +%30 · 35 · 29 | **+%171 · 23 · 13** | +%40 · 32 · 24 |
| 3 kat kayma: ortanca · %60+ | +%5.840 · 21 | +%6.128 · **4** | **+%6.994** · 16 |
| Canlı dolum + 3 kat kayma: ortanca · %60+ | +%5.324 · 32 | +%6.087 · **9** | **+%6.871** · 21 |

Dengeli her streste H19'dan kârlı (10/10) ve büyük düşüşü biraz azaltıyor; güvenli büyük düşüşü üçte bire indiriyor, en
kötü stop dolumunda kill-switch'i yarıya indiriyor, kârı H19 kadar ya da biraz fazla. Resmi motor iki adayda da araştırma
motoruyla birebir aynı sonucu veriyor (2 çekiliş, tam dönem).

**Öneri (H20 = dengeli):** `FUTURES_STREAK_COLD_SIZE_PCT=100`, `FUTURES_DD_SCALE_PCT=40`, `FUTURES_DD_SCALE_SIZE_PCT=50`,
`FUTURES_LEVERAGE=12`, `FUTURES_DAY_BRAKE_PCT=7` (diğerleri H19 gibi). Büyük düşüşü daha da azaltmak isteyenler için ek
olarak `FUTURES_STREAK_HOT_BRAKE=false` (güvenli). Telegram: 24 saat freni sayfasına %7 seçeneği eklendi.

**Doğrulanamayan:** Binance'te bazı coinlerin üst kaldıracı (ya da o pozisyon büyüklüğündeki kaldıraç sınırı) 12x'in
altında olabilir. Backtest bunu bilmiyor; canlı bot o coinde kaldıracı ayarlayamaz ve girişi yapamaz (kayıtta
"önceden ayarlanamadı" / "kaldıraç 12x yapılamadı"). Çoksa 10x'e dönülmeli; o zaman kazancın çoğu gider.

#### Rapor 47 araştırması: K ayarı ve sıcak fren muafiyetinin düşüş sınırı (Aralık 2026)
Taban: H20 (rapor 46 "dengeli"; sunucudaki rapor_7 bu ayarla: 72 hesap ortancası +%10.951, %60+ 12, kill-switch 0),
**4.000 USDT**, düzeltilmiş motor, 10 çekiliş, her ayın 1'inde başlayan 71 hesap.

**Hatalı motor döneminde seçilen ayarlar yeniden (H20'ye göre).** Küçük ama tutarlı üç kazanç; diğerleri kötü:

| Değişiklik | 12 ay ortanca | %60+ | Alt çeyrek | Eşli: ortanca | Eşli: alt çeyrek |
|---|---|---|---|---|---|
| H20 | +%8.919 | 12 | +%3.899 | – | – |
| Derin çöküş sınırı %25 → %30 | +%9.110 | 13 | +%3.942 | 8/10 (+237) | 7/10 (+184) |
| Sıcak seri eşiği +%0.8 → +%0.6 | +%9.043 | 12.5 | +%3.746 | 7/10 (+129) | 7/10 (+19) |
| 24 saat freni %7 → %6 | +%9.194 | 14 | +%3.910 | 6/10 (+139) | 6/10 (+235) |
| 13x | +%9.331 | 15 | +%4.292 | 8/10 (+619) | 9/10 (+503) |
| Ek boy ilkinin %25 · %33'ü | +%8.344 · +%7.935 | 13.5 · 20 | | 0 · 1/10 | |
| Derin ek ≥ eşik ×4 · durulma %3 · yeniden giriş boyu %100 | +%8.464 · +%8.537 · +%8.706 | 12.5 · 11.5 · 17 | | 1 · 1 · 3/10 | |
| BTC haftası ×1.5 · ek kapı 6 · seri son 8 işlem | +%8.352 · +%8.607 · +%8.443 | 14 · 13 · 14.5 | | 0 · 3 · 1/10 | |
| Vadeli-spot %0.3 · sıcak ek %150 · sıcak derin Kâr Al %9 | +%9.006 · +%8.893 · +%8.958 | 13.5 · 13.5 · 12.5 | | 6 · 6 · 4/10 | |

**Yeni fikirler:**

| Fikir | Sonuç | Karar |
|---|---|---|
| Saat / gün etkisi (UTC 4 saatlik dilimler, haftanın günleri, iki dönemde) | Dönemler arasında tutarlı fark yok (ör. 00-04 UTC +%0.18 / +%0.49) | Elendi |
| İki kademeli düşüşte küçültme (zirveden %20-25 … %40 arası ×0.75) | 12x'te 1-2/10; 13x ile düz 13x'ten iyi değil | Elendi |
| Zirveye yakınken büyüt (zirvenin %10'undan yakın → ×1.15) | 6/10 +92 | Gürültü |
| Taze seri (seri yalnız son işlem ≤ 1-4 sa önce ya da 5 işlemin hepsi ≤ 6-24 sa içinde kapandıysa) | 0-2/10 | Elendi: eski dalganın sonuçları da bilgi taşıyor |
| **Sıcak fren muafiyetinin düşüş sınırı** (muafiyet yalnız son 24 saatin zirvesinden düşüş < %X iken) | H20'de < %20: %60+ 12 → 5, 1/10 −466 | **Eklendi** (aşağıda) |

**Birleşimler.** B = derin sınır %30 + sıcak eşik +%0.6; **K = B + fren %6 + 13x**:

| Aday | 12 ay ortanca | %60+ | Alt çeyrek | Eşli: ortanca | Eşli: alt çeyrek |
|---|---|---|---|---|---|
| H20 | +%8.919 | 12 | +%3.899 | – | – |
| B | +%9.195 | 13.5 | +%3.793 | 9/10 (+396) | 6/10 (+123) |
| B + fren %6 | +%9.386 | 12.5 | +%3.765 | 8/10 (+621) | 6/10 (+72) |
| B + 13x | +%9.950 | 14.5 | +%4.116 | 9/10 (+1.044) | 7/10 (+487) |
| **K** | **+%9.986** | 15 | **+%4.211** | **10/10 (+1.366)** | **9/10 (+471)** |
| K + muafiyet < %25 | +%9.492 | **10** | +%3.761 | 8/10 (+375) | 5/10 (−18) |
| K + muafiyet < %20 · < %30 · < %40 | +%9.446 · +%9.361 · +%9.585 | 9 · 13 · 15 | | 8 · 9 · 10/10 | 4 · 5 · 5/10 |
| K + küçültme 40 / 40 · 35 / 50 | +%9.781 · +%9.824 | 14.5 · 14.5 | | 10 · 10/10 | 6 · 6/10 |
| B + 14x + küçültme 35 / 50 + muafiyet < %20 | +%9.538 | 14.5 | +%3.368 | 9/10 (+434) | 2/10 (−492) |

**Stres testleri** (eşli: aynı stresteki H20'ye göre; sert stresler 0. çekilişte, kill-switch açık):

| Stres | H20 | K | K + muafiyet < %25 |
|---|---|---|---|
| Canlıda ölçülen dolum: ortanca (eşli) | +%7.306 | **+%7.747 (10/10, +1.039)** | +%7.287 (7/10, +131) |
| … %60+ · alt çeyrek | 14 · +%2.700 | 16 · +%2.868 | **11.5** · +%2.551 |
| Emir defteri kayması ×1.5: ortanca (eşli) | +%7.317 | **+%8.026 (10/10, +736)** | +%7.751 (7/10, +357) |
| … %60+ | 15.5 | 17.5 | **12.5** |
| Kayma ×2: ortanca (eşli) | +%5.780 | **+%6.384 (10/10, +708)** | +%5.838 (7/10, +103) |
| … %60+ | 19.5 | 21 | **16.5** |
| Kötümser stop: ortanca · zararda · kill-switch | +%40 · 32 · 24 | +%12 · 30 · 25 | **+%163 · 23 · 17** |
| 3 kat kayma: ortanca · %60+ | +%6.994 · 16 | **+%8.094** · 17 | +%6.992 · **12** |
| Canlı dolum + 3 kat kayma: ortanca · %60+ | +%6.871 · 21 | **+%7.840** · 28 | +%7.612 · 23 |

K her streste H20'den kârlı (10/10), alt çeyreği de çoğunlukla iyi; bedeli büyük düşüşün biraz artması. Muafiyet sınırı
(%25) K'nın kârının yarısını koruyup büyük düşüşü ve en kötü stop durumunu belirgin azaltıyor. Resmi motor iki ayarda da
araştırma motoruyla birebir aynı (2 çekiliş, tam dönem).

**Eklenen ayar:** `FUTURES_STREAK_HOT_BRAKE_MAX_PCT` (0 = sınır yok; 1-90): sıcak seride fren muafiyeti
(`FUTURES_STREAK_HOT_BRAKE=true`) yalnız bakiye son 24 saatin zirvesinin bu %'sinden az altındayken geçerli; daha derin
düşüşte sıcak seride de ek pozisyonlara 24 saat freni uygulanır. Canlı bot ve backtest aynı kuralı kullanır
(`config.hot_brake_relief_ok`). Telegram: 🌊 Dalga modu → 🧱 (yalnız muafiyet ve 24 saat freni açıkken görünür); rapor
başlığındaki 🔥 satırında yazar, tek kural tablosunda %20 / %30 / sınırsız satırları.

**Öneri:** en kârlısı **K**: `FUTURES_DEPTH_CAP_DEEP_PCT=30`, `FUTURES_STREAK_HOT_PCT=0.6`, `FUTURES_DAY_BRAKE_PCT=6`,
`FUTURES_LEVERAGE=13` (diğerleri H20 gibi). Daha az riskli seçenek: K + `FUTURES_STREAK_HOT_BRAKE_MAX_PCT=25`.
**Doğrulanamayan:** 13x'i Binance bazı coinlerde kabul etmeyebilir (12x'te sunucuda 25 / 25 coin kabul etti); geçişten
sonra kayıtta "ayarlanamadı" satırı aranmalı.

**Rapor_8 (K + muafiyet %25, 13x): kill-switch 0 → 1.** Resmi rapor tek çekilişle (0.) hesaplanır ve bu çekiliş bu ayar
için 10 çekilişin en kötüsü: 72 hesap ortancası +%10.488 (H20'de bu çekilişte +%11.012), %60+ 15 (13), kill-switch 1 (0).
Tetikleyen hesap 1 Mart 2023 başlangıçlı: bahar 2023'te yarıya inmişti, 10 Haziran 2023 çöküşünde 13x'te bakiye 1.598
USDT'ye indi (kill-switch sınırı 1.600). H20 aynı hesapta 1.687'ye inmişti (sınıra 87 USDT). Diğer 9 çekilişte
kill-switch yok. Aynı ayar 12x'te bu hesapta 1.683'te kalıyor:

| Aday | 0. çekiliş (rapor): ortanca · %60+ · kill | 10 çekiliş: ortanca (eşli) · %60+ · kill olan çekiliş |
|---|---|---|
| H20 | +%11.012 · 13 · 0 | +%8.919 · 12 · 0 |
| K + muafiyet %25, 13x | +%10.718 · 15 · 1 | +%9.492 (8/10) · 10 · 1 |
| **K + muafiyet %25, 12x** | **+%11.491 · 13 · 0** | +%9.083 (6/10, +191) · **7** · **0** |
| K + muafiyet %25, 13x + koruma 25 / 50 | +%10.718 · 15 · 0 | +%9.371 (8/10) · 10 · 0 |
| K + muafiyet %20, 13x · + küçültme 35 / 50 · + 40 / 40 · + koruma 30 / 40 | | 1-3 çekilişte kill |

12x'teki birleşimin stresi (H20'ye göre): canlıda ölçülen dolumda +%6.992 (4/10, −122), %60+ 14 → 9; emir defteri kayması
×1.5'te 6/10 (+107), %60+ 15.5 → 10; ×2'de 7/10 (+206), %60+ 19.5 → 11.5; bu streslerde H20'de bazı çekilişlerde
kill-switch var, 12x'te hiç yok. Kötümser stop dolumunda alt çeyrek −%60 → −%13, kill-switch 24 → 12; 3 kat kaymada %60+
16 → 9. **Kill-switch'ten kaçınmak isteyene öneri: aynı ayar 12x** (kâr H20 kadar, büyük düşüş ve kill-switch belirgin az).

#### Rapor 48 araştırması: kill-switch'siz kâr (Aralık 2026)
Taban: H21 (rapor 47 K + muafiyet sınırı %25, 12x; sunucudaki rapor_9 bu ayarla: 72 hesap ortancası +%11.388, %60+ 13,
kill-switch 0), **4.000 USDT**, düzeltilmiş motor, 10 çekiliş, her ayın 1'inde başlayan 71 hesap. Şart: kill-switch
(toplam zarar sermayenin %60'ı) 10 çekilişin hiçbirinde, canlıda ölçülen dolum ve emir defteri kayması ×1.5 / ×2
streslerinde de tetiklenmemeli. Kill-switch'i tetikleyen hesaplar çöküşten önce zaten yarıya inmiş yeni hesaplar
(ör. 2023-03 başlangıçlı hesap, 10 Haziran 2023).

**Derin koruma kademesi (yeni fikir, elendi).** Bakiye başlangıcın %40-50 altına inince yeni pozisyonlar ×0.3-0.5:
13x'te kill-switch 1-3 çekilişte (yalnız 13x: 1). Küçük boyla hesap toparlanamıyor, kill-switch çizgisinin yanında daha
uzun kalıyor. İşe yarayan, mevcut sermaye korumasını erkene çekmek:

| Aday | 12 ay ortanca | %60+ | Alt çeyrek | Eşli: ortanca | Kill-switch olan çekiliş |
|---|---|---|---|---|---|
| H21 (12x) | +%9.083 | 7 | +%3.486 | – | 0 |
| 13x | +%9.492 | 10 | +%3.761 | 7/10 (+376) | 1 |
| 13x + koruma 25 / 50 | +%9.371 | 10 | +%3.247 | 7/10 (+320) | 0 |
| 13x + koruma 20 / 50 · 25 / 40 | +%9.288 · +%9.283 | 12 · 12.5 | | 7 · 7/10 | 0 · 0 |
| 13x + koruma 25 / 50 + kâr yastığı 1.5 kat | +%9.572 | 12.5 | +%3.488 | 8/10 (+442) | 0 |
| 13x + koruma 25 / 50 + kâr yastığı 2 kat / %125 | **+%9.887** | 18.5 | +%3.650 | **9/10 (+648)** | 0 |
| 14x + koruma 20 / 50 | +%10.061 | 17.5 | +%3.754 | 9/10 (+1.011) | 0 |
| 14x + koruma 25 / 50 · 20 / 40 · 15x + 20 / 40 | +%9.976 · +%9.963 · +%9.976 | 17.5 · 18 · 24.5 | | 9 · 9 · 10/10 | 2 · 2 · 2 |
| 13x + derin koruma %45 → ×0.4 · %40 → ×0.5 | +%9.492 · +%9.382 | 10.5 · 11 | | 7 · 7/10 | 2 · 3 |

**Stres** (eşli: aynı stresteki H21'e göre; kill-switch: 10 çekilişte):

| Stres | 13x + koruma 25 / 50 + yastık 1.5 | 13x + koruma 25 / 50 + yastık 2 / %125 | 14x + koruma 20 / 50 |
|---|---|---|---|
| Canlıda ölçülen dolum (H21 +%6.992) | +%7.636, 9/10 (+622), kill 0 | +%7.765, 10/10 (+843), kill 0 | +%7.786, 10/10, kill 0 |
| Emir defteri kayması ×1.5 (H21 +%7.602) | +%7.871, 7/10 (+211), kill 0 | +%7.652, 7/10 (+295), kill 0 | +%8.123, 8/10, kill 0 |
| Kayma ×2 (H21 +%5.915) | +%5.845, 5/10 (+8), kill 0 | +%5.748, 6/10 (+96), kill 0 | +%5.880, 5/10, **kill 8 çekilişte** |
| Kötümser stop (0. çekiliş; H21 kill 12) | kill 11, alt çeyrek −%5 | kill 9, alt çeyrek +%7 | |

14x elendi (kayma ×2'de kill-switch). Büyük düşüşü azaltmak için denenenler (yastıkla birlikte küçültme 35 / 50, muafiyet
%20, fren boyu %25) kârın çoğunu da geri aldı (ör. yastık 2 / %125 + küçültme 35 / 50: +%9.571, %60+ 12).

**Öneri (kod değişikliği yok, yalnız ayar):** `FUTURES_LEVERAGE=13`, `FUTURES_GUARD_PCT=25`, `FUTURES_GUARD_SIZE_PCT=50`
ve kâr yastığı: dengeli `FUTURES_CUSHION_X=1.5` (ortanca +%5, %60+ 7 → 12.5) ya da daha kârlı
`FUTURES_CUSHION_SIZE_PCT=125` (ortanca +%9, %60+ 7 → 18.5). Telegram: sermaye koruması sayfasına %25 seçeneği eklendi.
**Rapordaki tek çekiliş:** sunucu raporu 0. çekilişi kullanır; H21 o çekilişte şanslı (71 hesapta +%11.491). Bu
ayarlarda 0. çekiliş +%10.706 (yastık 1.5) / +%11.024 (yastık 2 / %125): rapor daha düşük görünebilir, 10 çekilişte
8-9'unda daha iyi. Kill-switch 0. çekilişte de 0.

#### Rapor 49 araştırması: rapor_10 ve ilk pozisyonun payı (Aralık 2026)
Taban: H22 (rapor 48 önerisi: H21 + 13x + koruma 25 / 50 + kâr yastığı 2 kat / %125; sunucudaki rapor_10 bu ayarla),
**4.000 USDT**, düzeltilmiş motor, 10 çekiliş, her ayın 1'inde başlayan 71 hesap. Şart (rapor 48 gibi): kill-switch
10 çekilişin hiçbirinde, canlıda ölçülen dolum ve emir defteri kayması ×1.5 / ×2 streslerinde de tetiklenmemeli.

**rapor_10 neden "az arttı"?** İki ayrı ölçü var:

| rapor_9 (H21) → rapor_10 (H22) | rapor_9 | rapor_10 | Açıklama |
|---|---|---|---|
| A: 2020'de açılan tek hesap | 9.752.176 | 9.764.182 | A kaldıraçtan neredeyse bağımsız: hesap büyüyünce boyu derinlik sınırı belirliyor |
| 72 hesabın 12 ay ortancası (0. çekiliş) | +%11.388 | +%11.002 | Rapor tek çekilişe bakar; H21 o çekilişte şanslıydı |
| 72 hesapta %60'ı aşan düşüş | 13 | 24 | Kâr yastığı 2 kat / %125'in bedeli (rapor 48: 10 çekilişte 7 → 18.5) |
| Kill-switch | 0 | 0 | |

Rapor 48'deki beklenti 10 çekilişin ortancası içindi: H21 +%9.083 → H22 +%9.887, 10 çekilişin 9'unda daha iyi. Aynı
yerde 0. çekiliş için H22 +%11.024 (H21 +%11.491) yazılmıştı; rapor_10'un +%11.002'si bununla uyumlu. Yani ayar
beklendiği gibi çalışıyor, raporun tek çekilişi farkı göstermiyordu. Bu yüzden rapora yeni satır eklendi (özet bölümü):
"🎲 Aynı 72 hesap 10 çekilişte ...: ortanca, ortalama (çekilişler en düşük … en yüksek) | %60'ı aşan düşüş | kill-switch".
Ayarları raporlar arasında bu satırla karşılaştırın. Rapor süresi 6-9 dk uzar.

**Zarar nereden geliyor?** H22'nin 0. çekilişinde en çok eriyen 6 hesabın 5'inde dibe kadar olan zararın neredeyse
tamamı dalgadaki ilk pozisyonlardan (≥8 coin düşerken, açık pozisyon yokken açılan; bakiyenin %51.8'i teminat):
her birinde −2.000 … −2.200 USDT; aynı dönemde ek pozisyonlar +200 … +400 USDT. Ör. 2023-03 başlangıçlı hesap
10 Haziran 2023'te 2.121 USDT'ye indi: dalga ilk pozisyonları 21 işlemde −2.033, ekler 85 işlemde +219 USDT.

**Tur 1-2: ilk pozisyonun riskini kaydırmak.** Stopu sıkılaştırmak çok kötü (sıçrama stoptan önce gelmiyor). İlk
pozisyonu küçültüp kaldıracı 14x'e çıkarmak, ek pozisyonları aynı tutarda bırakıyor ve ilk pozisyonun tutarını (teminat
× kaldıraç) neredeyse değiştirmiyor; kazanç küçük:

| Aday | 12 ay ortanca | %60+ | Alt çeyrek | Eşli: ortanca | Eşli: alt çeyrek | Kill-switch olan çekiliş |
|---|---|---|---|---|---|---|
| H22 (rapor_10) | +%9.887 | 18.5 | +%3.650 | – | – | 0 |
| Dalga ilk pozisyonu ×0.8 | +%9.145 | 10.5 | +%3.502 | 0/10 (−743) | 3/10 (−16) | 0 |
| Dalga ilk ×0.8 + 14x | +%9.753 | 15.5 | +%4.079 | 4/10 (−188) | 7/10 (+370) | 0 |
| Dalga ilk ×0.8 + ekler ×1.25 · ×0.7 + ekler ×1.5 | +%9.345 · +%8.791 | 23 · 25.5 | | 2 · 1/10 | 8 · 8/10 | 0 · 0 |
| Dalga ilk pozisyonunda stop %4 · %3.5 (şimdi %4.75) | +%7.517 · +%7.110 | 19 · 10 | +%2.220 · +%2.201 | 0 · 0/10 (−2.061 · −2.386) | 0 · 0/10 | 0 · 0 |
| Yalnız çöküş boyu %25 (şimdi %50) | +%9.470 | 19 | +%3.521 | 1/10 (−322) | 5/10 (−42) | 0 |
| Yalnız çöküş %25 + 14x | +%9.969 | 24.5 | +%3.817 | 9/10 (+297) | 4/10 (−34) | **2** |
| İlk pozisyon ×0.9 · ×0.85 · ×0.8 + 14x | +%9.956 · +%9.651 · +%9.549 | 19 · 15.5 · 14 | | 6 · 7 · 4/10 | 8 · 8 · 9/10 | 0 · 0 · 0 |
| İlk ×0.75 + 15x | +%9.557 | 21 | +%4.243 | 6/10 (+38) | 10/10 (+585) | 0 |
| **Ayar: kullanım %90 + ek %18.5 + 14x** | **+%10.209** | 19.5 | +%3.856 | **8/10 (+235)** | **10/10 (+170)** | 0 |
| Ayar: kullanım %87 + ek %19.5 + 14x | +%9.516 | 15 | +%3.885 | 5/10 (+62) | 8/10 (+299) | 0 |
| Ayar: kullanım %84 + ek %20.7 + 14x | +%9.439 | 12 | +%3.789 | 2/10 (−150) | 7/10 (+215) | **2** |

"Ayar" satırları kodsuz eşdeğerler: ilk pozisyon payı = kullanım / (1 + 5 × ek); kullanım %90 + ek %18.5 → ilk
pozisyon %46.8 (H22: %51.8), ekler %8.65 (aynı). 14x'te ilk pozisyonun tutarı 4.000 USDT'de 26.9 binden 26.2 bine
iner, eklerinki %8 artar.

**Stres** (10 çekiliş; eşli: aynı stresteki H22'ye göre daha iyi çekiliş sayısı, fark ortancası ve ortalaması; %60+:
H22 → aday; kill-switch: 10 çekilişte):

| Stres | Kullanım %90 + ek %18.5 + 14x | Kullanım %87 + ek %19.5 + 14x |
|---|---|---|
| Stressiz | 8/10, ortanca +235, ortalama +303; %60+ 18.5 → 19.5; kill 0 | 5/10, +62, +72; 18.5 → 15; kill 0 |
| Canlıda ölçülen dolum | 6/10, +98, **ortalama −216** (4 çekilişte −780 … −1.540); 13 → 16; kill 0 | 2/10, −123, −180; 13 → 15; kill 0 |
| Emir defteri kayması ×1.5 | 7/10, +112, +263; 17 → 21; kill 0 | 7/10, +288, +218; 17 → 17; kill 0 |
| Kayma ×2 | 5/10, −70, −52; 18 → 25.5; kill 0 | 7/10, +206, +313; 18 → 23.5; kill 0 |
| Kötümser stop (0. çekiliş, H22 kill 9) | kill 9, alt çeyrek +%7 → +%14 | kill 11 |
| Kayma ×3 · canlı dolum + kayma ×3 (0. çekiliş) | kill 0 · 0; ortanca +%7.532 → +%7.313 · +%7.611 → +%7.421 | kill 0 · 0 |

Kill-switch hiçbir streste artmıyor (14x rapor 48'de kayma ×2'de 8 çekilişte kill-switch veriyordu; küçük ilk pozisyonla
vermiyor). Ama kazanç sağlam değil: en gerçekçi streste (canlıda ölçülen dolum) ortalamada geride, kayma ×2'de başa
baş; %60'ı aşan düşüş 3-7 hesap artıyor. **Önerilmedi.**

**Tur 3-4: kâr yastığı ve pozisyon sayısı.** U90 = kullanım %90 + ek %18.5 + 14x. Eşli: H22'ye göre (fark ortancası,
parantezde ortalaması).

| Aday | 12 ay ortanca | %60+ | Eşli: ortanca | Eşli: alt çeyrek | Kill-switch olan çekiliş |
|---|---|---|---|---|---|
| U90 | +%10.209 | 19.5 | 8/10 +235 (+303) | 10/10 +170 | 0 |
| U90 + yastık 2.5 kat / %140 | +%9.981 | 20.5 | 8/10 +330 (+357) | 8/10 +363 | 0 |
| U90 + yastık 1.5 kat / %125 | +%10.295 | 22 | 7/10 +407 (+410) | 6/10 +46 | 0 |
| U90 + yastık 2 kat / %150 · 3 kat / %150 | +%9.826 · +%9.881 | 28 · 23 | 8 · 7/10 (+416 · +335) | 6 · 6/10 | 0 · 0 |
| Kullanım %92.5 + ek %17.6 + 14x | +%10.095 | 23 | 8/10 +356 (+322) | 7/10 +187 | 0 |
| U90 ama 13x · 13x + yastık 2 kat / %150 | +%9.561 · +%9.650 | 11.5 · 26 | 3 · 4/10 (−205 · −48) | 4 · 4/10 | 0 · 0 |
| 7 pozisyon + ek %20 + 14x (kullanım %95) | +%9.654 | 20 | 4/10 −31 (+76) | **10/10 +522** | 0 |
| 7 pozisyon + ek %16.7 + 14x | +%9.819 | 21.5 | 7/10 +324 (+235) | 7/10 +191 | 0 |
| 7 pozisyon + ek %20 + 13x · ek %18 + 14x · 8 pozisyon + ek %18 + 14x | +%9.306 · +%9.494 · +%9.713 | 19 · 19.5 · 17 | 1 · 5 · 5/10 | 8 · 8 · 7/10 | 2 · 2 · 2 |
| 7 pozisyon + ek %20 + 15x | +%9.988 | 25 | 7/10 +139 | 8/10 +544 | **5** |
| 5 pozisyon + kullanım %90 + ek %18.5 + 14x | +%10.440 | 24.5 | 9/10 +425 (+515) | 8/10 +140 | **2** |

İlk pozisyonu küçültmek tek başına kârı düşürüyor (U90 13x: 3/10); kazanç 14x'ten geliyor, küçük ilk pozisyon yalnız
14x'in kill-switch'ini önlüyor. 7 pozisyon (canlıda en çok 6 ayarlanabiliyor) ortancayı artırmıyor, alt çeyreği
iyileştiriyor.

**Tur 5: çıkışlar yeniden.** Çıkışlar rapor 15-30'da eski motorla seçilmişti; düzeltilmiş motor ve H22 boyuyla
yeniden denendi. Hepsi H22'den kötü, şimdiki çıkışlar yerinde:

| Değişiklik | 12 ay ortanca | %60+ | Eşli: ortanca | Kill-switch olan çekiliş |
|---|---|---|---|---|
| Zarar kes %5 · %4.5 (şimdi %4.75) | +%8.973 · +%8.432 | 22.5 · 12.5 | 0 · 0/10 (−650 · −749) | **5** · 0 |
| Kâr al %6.5 · %5.5 (şimdi %6) | +%9.414 · +%9.795 | 18 · 17.5 | 3 · 5/10 (−212 · −25) | 0 · 0 |
| Başabaş tetiği %1.0 · %1.25 (şimdi %1.1) | +%9.630 · +%9.224 | 17 · 21 | 3 · 2/10 (−191 · −286) | 0 · 0 |
| Zaman stopu 50 dk (şimdi 45) | +%9.432 | 17 | 3/10 (−202) | 0 |

**Tur 6-7: kâr yastığı H22'de (13x).** Kâr yastığı (`FUTURES_CUSHION_X` / `_SIZE_PCT`) sermaye başlangıcın X katına
çıkınca yeni pozisyonları büyütür; kill-switch çizgisi (başlangıcın %40'ı) o noktada çok uzaktır.

| Yastık | 12 ay ortanca | %60+ | Alt çeyrek | Eşli: ortanca | Eşli: alt çeyrek | Kill-switch olan çekiliş |
|---|---|---|---|---|---|---|
| 2 kat / %125 (H22) | +%9.887 | 18.5 | +%3.650 | – | – | 0 |
| 1.5 kat / %125 | +%9.672 | 20 | | 6/10 +13 (−30) | 4/10 | 0 |
| 2 kat / %135 | +%9.969 | 21.5 | +%3.767 | 9/10 +282 (+330) | 6/10 +47 | 0 |
| 2.5 kat / %135 | +%9.893 | 18.5 | +%3.771 | 8/10 +261 (+303) | 7/10 +82 | 0 |
| 2.5 kat / %140 | +%10.099 | 19.5 | +%3.750 | 8/10 +524 (+379) | 6/10 +88 | 0 |
| **3 kat / %135** | +%9.929 | **14.5** | +%3.679 | **10/10 +354 (+394)** | 7/10 +50 | 0 |
| 3 kat / %130 · %140 | +%9.800 · +%10.062 | 13.5 · 17 | | 4 · 10/10 (−37 · +475) | 5 · 4/10 | 0 · 0 |
| 3.5 kat / %135 · %140 · 4 kat / %135 | +%9.893 · +%9.931 · +%9.753 | 14.5 · 16 · 15 | | 8 · 7 · 5/10 | 3 · 4 · 4/10 | 0 · 0 · 0 |
| 2 kat / %150 · 3 kat / %150 · 4 kat / %150 | +%9.496 · +%9.643 · +%9.913 | 28 · 21.5 · 22 | | 6 · 6 · 5/10 | 3 · 3 · 2/10 | 0 · 0 · 0 |

%135-140 boy 2-3 katta tutarlı biçimde iyi; %150 büyük düşüşü artırıp kazancı siliyor. Eşik çevresinde sonuç oynak
(3 kat: %130 4/10, %135 10/10), o yüzden stresle seçildi:

**Yastık stresleri** (10 çekiliş; eşli: aynı stresteki H22'ye göre, fark ortancası ve parantezde ortalaması; %60+:
H22 → aday):

| Stres | Yastık 2.5 kat / %140 | Yastık 2 kat / %135 | Yastık 3 kat / %135 |
|---|---|---|---|
| Stressiz | 8/10 +524 (+379); 18.5 → 19.5 | 9/10 +282 (+330); 18.5 → 21.5 | 10/10 +354 (+394); 18.5 → 14.5 |
| Canlıda ölçülen dolum (H22 +%7.765) | 9/10 +418 (+393); 13 → 19.5 | 9/10 +478 (+462); 13 → 21 | 7/10 +381 (+292); 13 → 17 |
| Emir defteri kayması ×1.5 (H22 +%7.652) | **10/10** +413 (+481); 17 → 21 | 8/10 +324 (+269); 17 → 20.5 | 8/10 +303 (+230); 17 → 18 |
| Kayma ×2 (H22 +%5.748) | 6/10 +272 (+164); 18 → 25.5 | 6/10 +147 (+296); 18 → 26 | 3/10 −99 (−69); 18 → 22.5 |
| Kill-switch (bütün streslerde, 10 çekiliş) | 0 | 0 | 0 |

**Sert stres** (0. çekiliş, 71 hesap, kill-switch açık; H22 → aday; ortanca, alt çeyrek, kill-switch olan hesap):

| Stres | H22 | Yastık 2.5 kat / %140 | Yastık 2 kat / %135 | Yastık 3 kat / %135 |
|---|---|---|---|---|
| Kayma ×3 | +%7.532, +%2.352, 0 | +%7.166, +%1.922, 0 | +%8.108, +%2.103, 0 | +%7.598, +%2.162, 0 |
| Canlı dolum + kayma ×3 | +%7.611, +%2.311, 0 | +%6.997, +%2.108, 0 | +%6.937, +%2.049, 0 | +%7.887, +%2.274, 0 |
| Kötümser stop (fitilin ortası) | +%156, +%7, **9** | +%97, −%2, **11** | +%95, +%6, **10** | +%117, +%4, **10** |

**Kötümser stop 10 çekilişte** (her çekilişte 71 hesap; toplam 710 hesapta kill-switch; eşli: 12 ay ortancası):

| Aday | Kill-switch olan hesap (10 çekilişte toplam) | Çekiliş başına | 12 ay ortanca | Eşli |
|---|---|---|---|---|
| H22 | 100 | 8-14 | +%117 | – |
| **Yastık 3 kat / %135** | **99** | 8-14 | +%119 | 7/10 (+17) |
| Yastık 2 kat / %135 | 104 | 8-14 | +%89 | 3/10 (−17) |
| Yastık 2.5 kat / %140 | **111** | 8-15 | +%106 | 4/10 (−13) |

Kötümser stop (stop fitilin ortasından dolar) en kötü durum varsayımıdır; H22'de de hesapların ~%14'ünde kill-switch
var. 3 kat / %135 bu riski artırmayan tek aday.

**Öneri (kod değişikliği yok, yalnız ayar):** `FUTURES_CUSHION_X=3`, `FUTURES_CUSHION_SIZE_PCT=135` (şimdi 2 / 125;
diğerleri H22 gibi, 13x). Sermaye bota verilenin 3 katına çıkınca yeni pozisyonlar %135 boy; 2-3 kat arasında yastık
yok (bu yüzden büyük düşüş azalıyor). 10 çekilişin hepsinde daha iyi: çekilişlerin ortalaması +%9.808 → +%10.202 (+%4),
canlıda ölçülen dolumda +%7.651 → +%7.943; %60'ı aşan düşüş 18.5 → 14.5; kill-switch hiçbir çekilişte ve streste
artmıyor. Zayıf yanı: emir defteri kayması ×2'de 3/10 (−99). Daha kârlı ama riskli seçenek: 2.5 / 140 (canlı dolumda
9/10 +418, ama kötümser stopta kill-switch 100 → 111). Telegram: 🧯 Risk sigortaları → 🛏️ (%135 ve %140, 2.5 kat
düğmeleri eklendi).

**Raporda beklenen:** 0. çekiliş (sunucu raporunun ana satırı) 71 hesapta +%11.024 → +%11.485, %60+ 22 → 21. Çekilişlerin
ortancası çok az oynar (+%9.887 → +%9.929): ortadaki iki çekilişte fark küçük. Bu yüzden 🎲 satırına çekilişlerin
**ortalaması** da eklendi (+%9.808 → +%10.202); ayarları raporlar arasında bununla karşılaştırın.

**Doğrulanamayan: Binance kaldıraç kademeleri.** Binance pozisyon büyüdükçe izin verilen kaldıracı düşürür; ayarlanan
kaldıraca uymayan büyüklükteki emir reddedilir (`-2027`; bot "Vadeli pozisyon açılamadı" yazar ve o taramada sıradaki
sinyallere geçmez). Backtest bunu bilmiyor (kademeler arşivde yok) ve kademe tablosu hesaba özel bir istek olduğu için
buradan okunamadı. 4.000 USDT'de 13x'te ilk pozisyon ~26.9 bin USDT; kâr yastığında (3 katta, ×1.35) bakiyeyle
birlikte büyür. Yeni komut: `main.py --kaldirac-kontrol` (salt okuma) her coin için ayarlanan kaldıraçta açılabilecek en
büyük pozisyonu Binance'ten okuyup ilk pozisyonla ve ilk pozisyonun sığdığı en yüksek bakiyeyle karşılaştırır.

#### Rapor 50 araştırması: çöküş sonrası yatay seyir → yukarı kırılım (Aralık 2026)
Soru: çöküşten sonra coin bir süre yatay gidip, hiç düşmeden yukarı kırarsa bot hiçbir şey yapmıyor; bu kırılımda long
açmak kârlı mı? Tanım nedensel, her 5 dk kapanışında yalnız o ana kadar bilinenlerle:

- coinde ana kuralın çöküş sinyali (1 sa %6 | 4 sa %10) son W saat içinde, ama son K saatte sinyal yok (bant tamamen
  çöküşten sonra);
- bant genişliği (son K saatin en yükseği / en düşüğü − 1) ≤ R;
- kırılım: kapanış bant tepesinin b üstünde;
- isteğe bağlı şartlar: hacim (kırılım mumu ≥ bant ortalamasının 2 katı), "hiç düşmeden" (bant dibi çöküş dibinin altına
  inmemiş), BTC onayı (BTC de aynı mumda kendi bandını kırıyor).

Bir çöküş kümesinde (6 saatten yakın sinyaller) yalnız ilk kırılım işleme döner. Kırılımdan sonra yeni çöküş gelse de işlem
sayılır (başarısız kırılımlar dahil). Giriş kapanış + %0.04'ten (canlıda ölçülen gecikme + kayma payı), piyasa emriyle;
çıkışlar 1 dk mumlarla. Aynı dakikada Kâr Al ve Zarar Kes birlikte olursa zarar kes sayılır. Komisyon, kayma ve fonlama ana
botla aynı. Veri: 60 coin, 2020-01 → 2026-11; seçim dönemi 2020-2023, doğrulama 2024-2026.

Denenen değerler: K 2 / 4 / 8 saat, R %3 / %5 / %8, W 24 / 48 saat, b %0 / %0.5, hacim şartı, dip şartı, BTC onayı. Çıkışlar:
KA3 / ZK2 / 4 sa, KA5 / ZK3 / 12 sa, ana botunki (KA6 / ZK4.75 / 45 dk), KA8 / ZK4 / 24 sa, KA12 / ZK6 / 48 sa ve iz süren
stop (+%3'te başlar %2 geriden; +%5'te başlar %3 geriden). Toplam 1.056 birleşim.

| Aday (sabit boy) | İşlem / yıl | Kazanma | İşlem başı net | Seçim / doğrulama | Kârlı yıl |
|---|---|---|---|---|---|
| Tarife uyan: bant 4 sa ≤%5, kırılım +%0.5, hacim ≥2x, dip korunmuş, KA6 / ZK4.75 / 45 dk | 217 | %42 | −%0.05 | −%0.15 / +%0.11 | 3/7 |
| Aynısı KA3 / ZK2 / 4 sa · KA12 / ZK6 / 48 sa (kârı koşturan) | 217 | %41 · %39 | −%0.10 · −%0.40 | −%0.29 / +%0.20 · −%0.30 / −%0.54 | 3 · 1/7 |
| Doğrulamada en iyisi: bant 2 sa ≤%8, dip korunmuş, BTC onayı, KA8 / ZK4 / 24 sa | 255 | %40 | %0.00 | −%0.39 / +%0.65 | 4/7 |
| Seçimde en iyisi: bant 8 sa ≤%5, hacim ≥2x, KA12 / ZK6 / 48 sa | 54 | %42 | −%0.03 | +%0.75 / −%1.38 | 2/7 |
| Kontrol: çöküşten 4 sa sonra koşulsuz long, KA6 / ZK4.75 / 45 dk | 431 | %43 | −%0.19 | −%0.15 / −%0.25 | 0/7 |
| Ana strateji (çöküş long'u, aynı maliyetler) | ~1.030 | %73 | **+%0.47** | +%0.44 / +%0.51 | 7/7 |

**Sonuç: 1.056 birleşimin hiçbiri iki dönemde de artıda değil.** Kırılım birleşimlerinin işlem başı ortalaması −%0.22.
Bir dönemde iyi görünen öbür dönemde tersine dönüyor; seçim döneminde en iyi olan doğrulamada −%1.38. BTC onayı
2024-2026'yı iyileştiriyor (kısa çıkışlarda +%0.2), 2020-2023'ü kötüleştiriyor (−%0.3 … −%0.7). İz süren stop sabit
çıkışlardan kötü.

Neden: ana stratejinin avantajı çöküşteki zorla satıştan (likidasyon zinciri) geliyor. Çöküşten sonraki yatay seyir ve
kırılım sıradan fiyat hareketi; maliyet (~%0.15) avantajı yiyor. "Sakin günler için ayrı strateji" araştırmasıyla aynı sonuç.
**Eklenmedi:** bot kırılımda işlem açmıyor, sermaye bir sonraki çöküşe hazır bekliyor.

**Yan soru: büyük hesap kuralları küçük bakiyede.** Büyük hesap kuralları şunlar: zayıf sinyale son ödenen fonlama ≤ 0 ise
girilmez, güçlü sinyale 2 ek yuva açılır. Şimdi yalnız 5.000 USDT üstünde açıklar. Taban H22 + yastık 3 kat / %135 iken
her bakiyede açık olsa: eşli 5/10 (+6, ortalama −87), alt çeyrek 3/10, %60'ı aşan düşüş 14.5 → 16. Kill-switch 5
çekilişte tetikleniyor, çünkü ek yuvalar küçük hesapta riski artırıyor. 3.000 eşiğinde de 5 çekilişte. Değişmedi.

**Yan soru 2: yalnız fonlama kuralı küçük bakiyede (ek yuva olmadan).** Taban H23 (H22 + yastık 3 kat / %135), 10 çekiliş
× 71 aylık hesap, 4.000 USDT:

| Aday | 12 ay ortanca | Eşli, H23'e göre | %60+ düşüş | Kill-switch |
|---|---|---|---|---|
| H23: iki kural da ≥5.000 USDT (şimdiki) | +%9.929 | — | 14.5 | 0 |
| Fonlama kuralı her bakiyede, ek yuva ≥5.000 | +%10.052 | 2/10 (ortanca +0, ortalama −5) | 15.5 | 0 |
| Fonlama kuralı her bakiyede, ek yuva hiç yok | +%9.412 | 0/10 (ortanca −584) | 12.0 | 0 |
| İki kural da kapalı | +%8.913 | 0/10 (ortanca −975) | 12.5 | 0 |

- 5.000 altına fonlama kuralını eklemek bir şey kazandırmıyor: 10 çekilişin 2'sinde iyi, ortalama fark −5 puan, %60'ı aşan
  düşüş 14.5 → 15.5. 2.000 eşiği her bakiyeyle aynı sonucu verdi (hiçbir hesap 2.000'in altına inmedi).
- Kural tek başına, kapalıya göre: eşli 8/10, ortanca +536. 5.000 altında etkisi sıfır olduğuna göre bu kazanç hesabın
  5.000 üstünde geçirdiği dönemden geliyor.
- Neden küçük hesapta işe yaramıyor: kuralın atlayacağı işlemler (zayıf sinyal + son fonlama ≤ 0; çekiliş başına ~254,
  toplam ~6.660 işlemden) sabit boylu hesapta işlem başı +%0.21 getiriyor (kazanma %77.5; 2020-23 +%0.13, 2024-26
  +%0.54). Kalan işlemlerin ortalaması +%0.45. Bu işlemler zayıf ama kârlı; atlamak küçük hesapta yalnız kârı azaltıyor.

Değişmedi: fonlama kuralı 5.000 USDT altında açılmıyor.

**Canlı karşılaştırma notu (5 Aralık 01:48).** O gece canlı bot 6 pozisyon açtı, A hiç açmadı. İlk tahmin A'nın büyük
hesap kurallarıydı (A milyonlarca USDT'ye büyümüş tek hesap); **yanlış çıktı.** Rapor artık canlı hesap büyüklüğünde ayrı
bir backtest hesabı da gösteriyor (bkz. "Canlı bot karşılaştırması"). rapor_14'te bu hesap (1.623 USDT) da o gece hiç
işlem açmadı.

Asıl neden: 5 Aralık sabahki raporlarda 4 Aralık verisi hiç yoktu. Binance arşivi o günün dosyasını henüz yayımlamamıştı.
Kanıtlar:

- Her sinyale giren C hesabının işlem sayısı 4 Aralık raporunda da 5 Aralık raporlarında da 7.131; çöküş gününden tek
  işlem eklenmemiş.
- Spot fiyatlarıyla yeniden hesap: 01:48 kapanışında FIL, WLD, AAVE, DOT, LTC ve PEPE çöküş kuralını eşiğin 1,46-1,59
  katıyla geçiyor.
- BTC haftası kuralı da bunlara izin veriyor: BTC 7 günde −%12,8, ilk pozisyon için en az 1,35 kat gerekiyor.

Yani veri olsaydı backtest de büyük olasılıkla girerdi. Düzeltme için bkz. "Son günün verisi".

**Doğrulandı (5 Aralık 14:22, 7 günlük rapor, 4 Aralık verisiyle):**

- Canlı büyüklükteki hesap 01:48'deki 6 pozisyonun hepsini açtı.
- Aralıktaki sonuç: backtest 58 işlem, −702,75 USDT; canlı bot 46 işlem, −712,82 USDT. Canlı bot backtestle aynı davrandı;
  kayıp stratejinin kendi kaybı. Aynı dakikada açılan 6 pozisyon bir dakika sonra zarar kese gitti.
- Yalnız canlıda açılan 4 işlemin hepsi ARB. Büyük olasılıkla ARB o sırada backtest evreninde yoktu; rapor artık bunu
  ayrıca yazıyor.
- Bu haftanın tek kural tablosunda 5 dk tarama +%77, dakikalık tarama −%41. Farkın büyük kısmı o tek dakikadan
  geliyor (dakikalık tarama son düşüş ayağından önce girdi, 5 dk tarama dipten sonra). Tam dönemde dakikalık tarama +%246.036, 5 dk tarama +%103.354 (rapor_14);
  ayar değişmedi.

#### Rapor 51 araştırması: rapor_1'in ▲ satırları ve kill-switch'siz kâr (Aralık 2026)
Taban: H23 (sunucudaki ayar: H22 + kâr yastığı 3 kat / %135), **4.000 USDT**, 10 çekiliş, her ayın 1'inde başlayan 71
hesap. rapor_1 Telegram'daki "💼 Sermaye: bot" seçimiyle canlı bakiyeden (910 USDT) başladı; 4.000 USDT'lik raporlarla
doğrudan karşılaştırılamaz. 910 USDT'de %60'ı aşan düşüş yaşayan hesap 10 çekilişte ortanca 24, 4.000 USDT'de 14.5;
kill-switch ikisinde de 0.

**Tur 1: rapor_1'in ▲ satırları 71 hesapta.** Bu satırlar tek hesaba (A) göre ▲ idi; 71 hesapta hepsi kötü:

| Değişiklik | 12 ay ortanca | %60+ | Eşli: ortanca | Kill-switch olan çekiliş |
|---|---|---|---|---|
| H23 | +%9.929 | 14.5 | – | 0 |
| Zaman stopu 120 dk | +%9.577 | 17.5 | 1/10 (−418) | 0 |
| Ek pozisyon ilkinin %25 · %33.3'ü · eşit | +%9.314 · +%8.546 · +%5.452 | 21 · 24 · 31 | 1 · 0 · 0/10 | 0 |
| 24 saat freni eşiği %15 · boyu %70 · kapalı | +%9.381 · +%9.652 · +%8.856 | 25 · 40 · 57.5 | 0 · 2 · 0/10 | 0 · 0 · **9** |
| Sıcak derin ekte Kâr Al %9 | +%10.341 | 17 | 3/10 (−338) | **2** |
| Derinlik sınırı %25 · ek pozisyon zaman stopu 60 dk | +%9.723 · +%9.963 | 17.5 · 16 | 1 · 2/10 | 0 |

**Tur 1-2: yeni adaylar ve birleşimler.**

| Aday | 12 ay ortanca | %60+ | Eşli: ortanca (ortalama) | Kill-switch olan çekiliş |
|---|---|---|---|---|
| 24 saat freni boyu %45 · %50 (şimdi %35) | +%10.445 · +%10.342 | 25 · 26 | 8/10 +97 (+200) · 9/10 +139 (+185) | 0 |
| 24 saat freni %5 / %45 (şimdi %6 / %35) | +%10.354 | 25.5 | 8/10 +278 (+305) | 0 |
| Derin çöküş sınırı %35 · %40 (şimdi %30) | +%10.307 · +%10.463 | 16 · 17 | 7/10 +300 (+208) · 8/10 +497 (+405) | 0 |
| Derin %35 + durulmuş sayılan düşüş < %2 | +%10.390 | 17 | 9/10 +356 (+368) | 0 |
| Derin %35, derin = eşik ×1.5 (şimdi ×2) | +%10.514 | 17 | 7/10 +517 (+317) | 0 |
| Kâr yastığına 2. kademe: 30 kat → %150 (kod gerekir) · 10 kat → %150 | +%10.027 · +%10.099 | 15 · 19 | 6/10 +61 · 6/10 +17 | 0 |

24 saat freninin boyunu büyütmek kârı %1-3 artırıyor ama %60'ı aşan düşüşü 14.5'ten 25'e çıkarıyor; bu bir risk artışı.
Derin çöküş sınırı adayları stresle sınandı.

**Stres** (eşli: aynı stresteki H23'e göre fark ortancası; kötümser stop satırı: 10 çekilişin 710 hesabındaki
kill-switch toplamı):

| Stres | Derin %35 | Derin %40 | Derin %35 + durulmuş < %2 | Derin %35 ×1.5 |
|---|---|---|---|---|
| Canlıda ölçülen dolum | 6/10 +26 | 7/10 +465 | 6/10 +286 | 4/10 −183 |
| Emir defteri kayması ×1.5 | 2/10 −270 | 3/10 −408 | 4/10 −297 | 1/10 −364 |
| Emir defteri kayması ×2 | 5/10 +5 | 3/10 −179 | 4/10 −20 | 1/10 −455 |
| Kötümser stop: kill-switch (H23: 99) | 112 | 107 | 95 | 110 |

Derin çöküş sınırını büyütmek, emir defteri kayması modeldekinden biraz yüksekse kazancı kaybediyor ve kötümser stopta
kill-switch'i çoğunlukla artırıyor. **Önerilmedi.**

**Sonuç: değişiklik yok.** H23'ü riski artırmadan geçen tek ayar ya da birleşim bulunmadı. Kârı artıran adayların hepsi
ya büyük düşüşü (fren boyu) ya da kayma / kötümser stop riskini (derin çöküş sınırı) artırıyor.

#### Kill-switch eşiği (rapor 23, Kasım 2026)
**Nasıl çalışır:** botun toplam zararı (kapanan işlemler + açık pozisyonların anlık zararı) botun sermayesinin
(başlangıç + /sermayeekle) `MAX_TOTAL_LOSS_PCT`'sine ulaşınca durum dosyasına "kill-switch" yazılır, yeni pozisyon
açılmaz, açık pozisyonlar piyasa emriyle kapatılır (kapanmayan ~5 sn'de bir yeniden denenir) ve bot kapanır. systemd
yeniden başlatmaz (`RestartPreventExitStatus=1 2`); elle başlatılsa da kilitli durumda açılmaz. **Kendiliğinden devam
etmez:** `python main.py --mode live --reset-state` ile durum sıfırlanınca (eski dosya yedeklenir) bot vadeli
cüzdandaki serbest bakiyeyi yeni başlangıç sermayesi sayar ve limiti ona göre yeniden hesaplar. Ölçü başlangıç
sermayesidir, zirve değil: büyümüş hesap zirvesinden çok düşse de toplamda kârdaysa kill-switch çalışmaz (kârı
düşüşte küçültme ve 24 saat freni korur).

**Eşik taraması** (4.000 USDT, rapor 23 ayarı 8x + 24 saat freni %10 / %50, 10 çekiliş, her ayın 1'inde başlayan 71
hesabın ilk 12 ayı):

| Eşik | 12 ay ortanca | %60+ düşüş | Kill-switch | Zararla biten | Durdurulanlar durdurulmasaydı |
|---|---|---|---|---|---|
| %30 | +%747 | 5 | 26 | 27 | 251 durdurmanın 224'ü kâra dönerdi (ortanca +%883) |
| %40 | +%1.431 | 8 | 18 | 19 | 165'in 144'ü kâra dönerdi (+%658) |
| %50 | +%1.762 | 9 | 6 | 8 | 60'ın 48'i kâra dönerdi (+%577) |
| **%60** | **+%1.841** | **12** | **0** | **3** | 710 hesap-çekilişte 12 durdurma; 7'si kâra dönerdi (+%21), hiçbiri daha da düşmezdi |
| %70 / %80 / kapalı | +%1.841 | 12 | 0 | 3 | hiç devreye girmiyor |

Sıkı eşik (%30-50), stratejinin olağan düşüşlerinde hesabı durdurup sonradan gelen toparlanmayı kaçırtıyor. %60
backtestte neredeyse hiç devreye girmiyor ama backtestin görmediği felakette (borsa sorunu, LUNA / FTT gibi çöken coin,
hata, stopun çok kötü dolması; kötümser stop dolumunda 8x + fren %10 / %60 ile 71 hesabın 33'ünde devreye giriyor)
kaybı %60'ta tutuyor. %70-80 backtestte %60 ile aynı, felakette daha çok kaybettirir. Öneri: %60.

### 🏆 Strateji turnuvası (`--turnuva`)
Hangi strateji türünün sizin dönemde işe yaradığını **tek komutla** görmek için:
```bash
python main.py --backtest --turnuva --sermaye 32
```
Aynı bir yılda (varsayılan 365 gün; `--gun`, `--bitis` ile değişir) şu birleşimleri, her biri kendi çıkış
kurallarıyla dener ve kazanma oranı, ortalama kazanç / kayıp, işlem başı sonuç ve dönemin iki yarısıyla sıralar:
- **Giriş:** `mean_revert`, `rsi_divergence`, `swing_pullback`, `swing` (1 saatlik mumlar)
- **Çıkış:** küçük hedef (+%1.5 / −%5, 2 gün — kazanma oranı yüksek), dengeli (+%3 / −%3, 3 gün),
  trend (+%12 / −%6, izleyen stop, 5 gün)
- **Piyasa filtresi:** zayıf piyasada alım yap / yapma (`REGIME_SKIP_WEAK`)
- **Rotasyon** (günlük mumlar): haftalık momentum rotasyonu, **BTC trendi** ve **BTC/ETH trendi** (büyük coin trendi)
- Kıyas: aynı dönemde BTC'yi alıp tutmak

✅ işaretli satır (iki yarıda kârlı, ≥30 işlem, şanstan ayırt edilebiliyor) varsa rapor `.env`'ye yazılacak satırları
verir. **Kazanma oranı tek başına kârlılık değildir:** %70 kazanan işlem, kayıplar kazançların 3 katıysa yine zarar
ettirir; kararı "İşl.başı" sütunu verir. Seçilen birleşimi `--bitis` ile önceki yılda doğrulayın ve test modunda izleyin.

Bir birleşimi kill-switch açık **normal backtest**le (işlem listesi, çıkış nedenleri, grafik) tekrar görmek için
Telegram'da: 🧭 Strateji → ör. `mean_revert`, ⚙️ Test ayarları → 🧩 Çıkış profili → `trend`, gerekirse "Zayıfta alma".
Strateji 5 dk'dan 1 saatlik gruba geçince `MAX_24H_GAIN_PCT` turnuvadaki gibi en az 25 olur.

Hiç işlem açmayan satırın nedeni raporda yazılır. Küçük sermayede en sık neden **toz sınırıdır**: komisyon alınan
coinden kesilince satışta LOT adımının (BTC'de 0.00001 BTC) altında bir kalıntı kalır; bu adımın değeri sermayenin
`MAX_DUST_PCT`'sinden (%0.5) büyükse coin alınmaz (canlıda da). Örneğin BTC ~78.000 $ iken bunun için ~160 USDT
gerekir. Komisyonu **BNB ile** ödüyorsanız coin azalmaz, toz kalmaz: `BNB_FEES=true` ile bot (canlı, test modu ve
backtest) BTC / ETH'yi küçük sermayeyle de alır. Telegram'da teste özel: ⚙️ Test ayarları → "Komisyon BNB'den";
büyük coin trendi için 🧭 Strateji → `rotation`, ⚙️ Test ayarları → 🪙 Rotasyon coinleri.

**Rotasyon sonuçlarına dikkat:** backtest bugünün en hacimli coinleriyle yapılır; bunlar dönem içinde yükselmiş
(hayatta kalmış) coinlerdir. Momentum rotasyonu tam da yükselen coini aldığı için sonuç olduğundan çok iyi görünür
(sonradan çöken coinler listede yoktur). Adil bir sınama için 🪙 Rotasyon coinleri → "10 büyük (Kasım 2023)" (son 3
yıl), "10 büyük (Kasım 2020)" (⏮️ önceki dönem) ya da "10 büyük (Kasım 2017)" (⏮️⏮️ iki dönem önce) seçin: dönem
başındaki en büyük 10 coinden sabit bir liste. 2017 listesinde artık Binance'te olmayan NEM ve Monero yerine sıradaki
IOTA ve QTUM var; bu coinlerin çoğunun USDT paritesi 2018'de açıldı, backtest onları listelendikleri gün sıralamaya alır.

**Dengeleme günü şansı (🎲):** haftada bir dengelenen rotasyon az işlem yapar; sonuç, ilk dengelemenin hangi gün
yapıldığına çok bağlıdır (canlı bot başlatıldığı gün başlar). Dönemi bir gün kaydırmak bile sonucu ikiye katlayabilir.
Rotasyon raporları bu yüzden aynı ayarın 7 farklı başlangıç günündeki en kötü / ortanca / en iyi sonucunu da yazar;
karar için ortancaya ve en kötüye bakın. Çıkış taraması her gün dengelemeyi (`ROTATION_DAYS=1`, bu şans yok ama daha
çok al-sat) de dener.

---

## 📊 Backtest nasıl okunur?

- **Vadeli rapor sırası:** başlık (ayarlar) → 📋 ÖZET → sinyal hunisi → canlı bot karşılaştırması → A (tek hesap) ve
  6 aylık bakiyesi → B (her yıl yeniden) → C (sabit tutar) ve çıkış nedenleri → marjin riski → aylık yığılma → kaldıraç
  tablosu → kaldıraç riski → Kâr Al / Zarar Kes ızgarası → tek kural tablosu. Telegram'dan gelen `rapor.txt`'ye ayar
  uyarıları (⚠️, bot açılırken zaten yazılır) ve ilerleme satırları (⏳) girmez.
- **📋 ÖZET** (başlığın altında): A'nın sonucu ve en büyük düşüşü, B'de kârlı yıl sayısı, her ayın 1'inde başlayan
  hesapların 12 ay ortancası / %60'ı aşan düşüş / kill-switch sayısı (kaldıraç tablosundaki şimdiki satır), stratejinin
  işlem başı neti ve çıkış dağılımı, canlı girişlerin ölçülen dolum maliyeti.
- **📌 Çıkış nedenleri (C):** her çıkış için işlem sayısı ve payı, net ortalama (komisyon, kayma ve fonlama dahil fiyat
  hareketi), toplam kârdaki payı, ROE ve süre. Başabaş çıkışları net ~%0'dır: kâr çıkışı değil, dönüşü sönen işlemi zarar
  kese gitmeden kapatır (bkz. "Rapor 15").
- **🎚️ KALDIRAÇ DUYARLILIĞI: 2x-10x** (+ ayardaki kaldıraç; aynı sinyaller ve çıkışlar). Sol taraf her ayın 1'inde
  başlayan hesapların ilk 12 ayı (kill-switch uygulanır): ortanca getiri, %60'ı aşan düşüş yaşayan ve kill-switch'in
  durdurduğu hesap sayısı. Kaldıraç seçiminde asıl ölçü bu. Sağ taraf A (tek başlangıç tarihi; hesap büyüyünce derinliğe
  göre boy pozisyonu sınırladığı için kaldıraçtan neredeyse bağımsız, kill-switch'in durduracağı gün yazılır) ve B'de en
  kötü yıl içi düşüş. Zarar kes likidasyona 0.5 puandan yakınsa "⛔ canlı bot açmaz"; likidasyonun ötesindeyse satır
  hesaplanmaz. Tek çekiliştir; 10 çekilişli ölçüm README "Kaldıraç yeniden". Dalga modunda tablonun sonunda üç fren
  satırı vardır: 24 saat freni kapalıysa şimdiki kaldıraç ve iki üstü frenle ("8x + 24 sa fren", %10 → %50), açıksa
  şimdiki ve iki altı frensiz ("6x, fren yok"); frenin asıl ölçüsü bu satırlardır (bkz. "Rapor 22 araştırması").
- **🧯 KALDIRAÇ RİSKİ** (ayardaki kaldıraç ve bir alt kıyas kaldıracı, 10x için 5x): her yıl 1 Ocak'tan başlayan hesabın
  yıl içindeki en büyük düşüşü (dip tarihiyle) ve en düşük bakiyesi; kill-switch (`MAX_TOTAL_LOSS_PCT`) uygulansaydı
  hangi yıllarda botu hangi gün durduracağı; en kötü günler; her ayın 1'inde başlayan hesapların ilk 12 ayı (%80 / %90'ı
  aşan düşüş, bakiyenin 5 USDT altına inmesi, 3 ve 12 ay sonra zararda kalma, kill-switch, ortanca getiri, ayardaki
  kaldıracın kıyastan kötü bittiği başlangıçlar); zarar kes kayarsa likidasyon bölgesine giren işlemler.
- **🎯 KÂR AL / ZARAR KES:** şimdiki ayarın çevresi (Kâr Al ±1, Zarar Kes ±0.5; canlı botun kabul ettiği aralıkta),
  şimdiki hücre "◀ şimdiki" ile işaretli.
- **🧪 TEK KURAL DEĞİŞİNCE** (diğer her şey aynı; dört grup): ▸ çıkışlar ve başabaş (başabaş kalkanı, tetiği 0.8 / 1.5 /
  2, tabanı 0.15 / 0.35 / 0.5, zaman stopu 30 / 60 / 120 dk, ek pozisyon başabaşı ve Faz 9 zaman stopları, Kâr Al emri),
  ▸ pozisyon büyüklüğü ve dalga modu (derinliğe göre boy, teminat kullanımı ×0.75 / ×0.6, en fazla 2 / 3 / 5 pozisyon,
  ek pozisyon boyu ve kapısı, yalnız çöküş, durulmuş çöküş, dalgada yeniden giriş, düşüşte küçültme), ▸ giriş kuralı,
  tarama ve bekleme (çöküş eşiği ±2, ek pencereler, likidasyon şartı, zarardan sonra ve aynı coine bekleme, zarar serisi
  molası), ▸ maliyet ve gerçekçilik (kayma 2 / 3 / 5 kat, komisyon 2 kat, kötümser stop, canlıda ölçülen giriş maliyeti).
  Maliyet satırlarında C'deki kazanma oranının sert düşmesi (ör. %85 → %18) hata değil: başabaş çıkışları net ~%0
  olduğu için maliyet artınca küçük zarara döner; satırın altındaki not bunu söyler. Kötümser stop dolumu (fitilin
  yarısı) çok kötümser bir varsayımdır: saniyelik veride gerçek dolum, mumun stop ötesindeki fitilinin ~%3'ü.
  Denenen değerler mevcut ayarınızın çevresindedir; mevcut değere eşit olan satır yazılmaz. Dakikalık taramada yeni
  sinyal gerektiren satırlar "· 5 dk taramayla" hesaplanır; önce "5 dk'da bir tarama" kıyas satırı gelir ve bu satırların
  ▲ / ▼ işareti ona göredir. **▲ / ▼**: A'daki son bakiye kıyasınkinden çekiliş aralığından (aynı ayarın 10 farklı mum
  içi başabaş çekilişi) fazla yüksek / düşük; işaretsiz satırlardaki fark şans olabilir. C (sabit pozisyon) sütunu bileşik
  büyümeden bağımsızdır, karşılaştırmada önce ona bakın. Başka kaldıraçla hesaplanan eski ön ayar satırları (Faz 5 / 6
  setleri), iyimser izleyen stop ve gerçek dışı kıyaslar (kayma yok, eski hesap) artık yazılmaz.
- **📒 A'NIN 6 AYLIK BAKİYESİ** (A'nın hemen altında): tek hesabın her 6 aylık dönemin (1 Ocak / 1 Temmuz) sonundaki
  bakiyesi. Ayrıca dönemdeki değişim, dönem içindeki en düşük bakiye ve en büyük düşüş, dönemde açılan işlem sayısı
  gösterilir. İlk ve son dönem kısmi olabilir. Bakiye kapanan işlemlerle hesaplanır; açık pozisyonun anlık kârı ya da
  zararı sayılmaz. Kill-switch'in botu durduracağı ve hesabın eridiği dönem işaretlenir. Hesap büyüdükçe derinliğe göre
  boy sınırı yüzde büyümeyi yavaşlatır: rapor 12 ayarıyla 2021 ortasında yaklaşık 2 milyon USDT'den sonra 6 aylık
  büyüme %0-20'ye iner.
- **Girişten önceki 15 dk'daki düşüşe göre** (A bölümünde, genişlik satırlarının altında; sabit tutar): işlemlerin
  girişten önceki 15 dakikadaki düşüşe göre işlem başı sonucu (%1'den az, %1-2.4, %2.4-5.5, %5.5+). Çöküş durulmuşken
  açılan işlemler zayıfsa `FUTURES_RECENT_SIZE_PCT` ile küçültülebilir (bkz. "Rapor 14 araştırması"); açıksa kural
  başlıktaki 🌊 satırında da yazar.
- **Girişteki vadeli / spot farkına göre** (aynı yerde; sabit tutar): işlemlerin girişteki vadeli / spot fiyat farkına
  göre işlem başı sonucu (−%0.5'ten derin, −%0.5 … −%0.1, −%0.1 … 0, 0 ve üstü). Derin farklı işlemler
  `FUTURES_BASIS_SIZE_PCT` ile büyütülebilir; açıksa başlıkta "⚖️ Vadeli-spot farkı" satırı A'da kaç işlemin büyük boyla
  açıldığını yazar. Spot fiyatları backtestin ilk çalıştırmasında arşivden indirilir.
- **Sinyal kalitesi puanına göre** (aynı yerde; sabit tutar): yedi ölçülü kalite puanının 2020-2023 sinyallerindeki
  dilimine göre işlem başı sonuç (en zayıf %40, %40-60, %60-80, en güçlü %20). Zayıf dilimler `FUTURES_QUALITY_SIZE_PCT`
  ile küçültülebilir; açıksa başlıkta "🧮 Sinyal kalitesi" satırı A'da kaç işlemin küçük boyla açıldığını yazar.
- **🏦 Büyük hesap kuralları** (`FUTURES_BIG_ACCOUNT_USDT` açıksa başlıkta): A'da kaç işlemin ek yuvadan açıldığını ve
  kaç sinyalin fonlama yüzünden atlandığını yazar; atlanan sinyaller "Atlanan sinyal" satırında da görünür.
- **🔼 En küçük emre yuvarlama** (`FUTURES_QUALITY_ROUNDUP` açıksa başlıkta): A'da kaç işlemin en küçük emir tutarına
  yuvarlanarak açıldığını yazar.
- **📆 AYLIK İŞLEM YIĞILMASI** (yıl yıl): ayın günlük işlem hızı o yılın ortalamasının en az 1.5 katıysa o ay yığılma
  sayılır. Her yıl için yığılma ayları (işlem sayısı ve kaç kat), bu ayların yılın işlemlerinden ve C'deki net kârından
  payı; yığılma ayları olmadan C'nin toplamı, işlem başı sonucu ve B'nin "bu aylar yatay geçseydi" sonucu. Yığılma yoksa yılın en yoğun ayı yazılır. Son
  satır tüm yılların özeti (yığılma aylarında ve diğer aylarda işlem başı sonuç).
- **📚 Emir defteri kayması / 📏 Derinliğe göre boy satırları** (rapor başlığında): 📚, büyük pozisyonların defteri
  tüketmesinden gelen kaymanın A'daki toplamını (USDT) ve 2023 öncesinde derinliği hacimden tahmin edilen işlem sayısını
  gösterir; 📏, derinliğe göre boy açıksa sınıra takılan işlem sayısını; 🕳️, derin çöküş sınırı
  (`FUTURES_DEPTH_CAP_DEEP_PCT`) açıksa derin çöküş sayılan işlem sayısını ve bunların kaçının yine sınıra takıldığını.
  `FUTURES_BACKTEST_DEPTH=false` ise ⚠️ satırı büyük bakiyedeki sonuçların gerçekçi olmadığını hatırlatır (bkz.
  "Likidite tavanı").
- **📉 Düşüşte küçültme satırı** (rapor başlığında, `FUTURES_DD_SCALE_PCT` açıkken): bakiye zirvesinin eşik kadar
  altındayken açılan pozisyonların küçük boyla açıldığını ve A'daki (tek hesap) kaç işlemin küçük boyla açıldığını
  gösterir. A ve B aynı kuralı kullanır; C (sabit tutar) kullanmaz.
- **🐻 Ayı piyasası satırı** (rapor başlığında, `FUTURES_BEAR_SIZE_PCT` açıkken): BTC'nin girişten önceki günkü
  kapanışı N günlük ortalamasının altındayken açılan pozisyonların küçük boyla açıldığını ve A'da kaç işlemin bu boyla
  açıldığını gösterir. A, B ve C aynı kuralı kullanır.
- **🚦 24 saat freni satırı** (rapor başlığında, `FUTURES_DAY_BRAKE_PCT` açıkken): bakiye son 24 saatteki en yüksek
  değerinin eşik kadar altındayken açılan pozisyonların küçük boyla açıldığını ve A'da kaç işlemin frenle açıldığını
  gösterir. Fren A'nın son bakiyesini genellikle düşürür (2020 başındaki büyük dönüşleri küçük boyla karşılar); kazancı
  her ayın 1'inde başlayan hesaplarda ve bir kademe yüksek kaldıraçla birlikte görünür (kaldıraç tablosundaki fren
  satırları). "Tek kural değişince" tablosunda kapalı / eşik / boy satırları vardır.
- **↩️ V dönüşü satırı** (rapor başlığında, `FUTURES_BOUNCE_CALM_PCT` / `FUTURES_BOUNCE_BOOST_PCT` açıkken): fiyat son 15
  dk'nın dibinden eşik kadar yukarıdayken durulmuş sayılmayan ve büyük boyla açılan işlemlerin A'daki sayısını gösterir.
  A ve B aynı kuralı kullanır; büyütme C'de de (sabit tutar × boy) uygulanır.
- **🔪 Düşen bıçak satırı** (rapor başlığında, `FUTURES_FALL7_PCT` açıkken): son 7 günde eşikten fazla düşmüş
  coinlerde küçük boyla açılan işlem sayısını (A) gösterir. Sert çöküş muafiyeti (`FUTURES_FALL7_EXEMPT_X`) açıksa
  düşüşü eşiğin o katı ve üstündeki çöküşler tam boy açılır (sayıya girmez); piyasa düşüşü kuralı
  (`FUTURES_FALL7_BTC_PCT`) açıksa BTC düşüşü yüzünden atlanan sinyal sayısı da yazılır; BTC haftasında ilk pozisyon
  şartı (`FUTURES_FALL7_BTC_FIRST_X`) açıksa o yüzden atlanan ilk pozisyon sinyali sayısı da. A, B ve C aynı kuralı
  kullanır.
- **🔥 Seri satırı** (rapor başlığında, `FUTURES_STREAK_*` açıkken, dalga modunda): son kapanan işlemlerin ortalamasına göre
  küçük (soğuk seri) ve büyük (sıcak seri) açılan ek pozisyon sayısını (A) gösterir; sıcak seride derin ek pozisyon, fren
  ve başabaş (`FUTURES_STREAK_HOT_BE_PCT`) kuralları açıksa onların sayısı da yazılır. Kapanan işlemin neti emir defteri
  kayması dahil sayılır (canlıdaki gibi). A, B ve C aynı kuralı kullanır.
- **♻️ Başabaştan sonra yeniden giriş satırı** (rapor başlığında, `FUTURES_BE_REENTRY_X` açıkken, dalga modunda): ek
  pozisyon başabaşla kapandıktan sonra aynı coine yeniden girilen işlem sayısını ve işlem başı netini (A) gösterir. A, B ve
  C aynı kuralı kullanır.
- **🔱 Derin ek pozisyon satırı** (rapor başlığında, `FUTURES_EXTRA_DEEP_X` açıkken, dalga modunda): başka pozisyon
  açıkken düşüşü çöküş eşiğinin X katı ya da fazlası olan çöküşte büyük boyla açılan işlem sayısını (A) gösterir. A, B ve
  C aynı kuralı kullanır.
- **🧩 Ek pozisyonda küçük çöküş satırı** (rapor başlığında, `FUTURES_EXTRA_MIN_X` açıkken, dalga modunda): başka
  pozisyon açıkken düşüşü çöküş eşiğinin X katından az olduğu için girilmeyen sinyal sayısını (A) gösterir. A, B ve C aynı
  kuralı kullanır.
- **🎯 Küçük çöküşte Kâr Al satırı** (rapor başlığında, `FUTURES_SMALL_TP_X` açıkken): düşüşü çöküş eşiğinin X
  katından az olan çöküşlerde Kâr Al'ın %Y olduğunu ve A'da kaç işlemin bu hedefle açıldığını gösterir. A, B ve C aynı
  kuralı kullanır; ayarlar satırında "Kâr Al +%6 (küçük çöküşte +%5)".
- **📐 Destek bölgesi satırı** (rapor başlığında, `FUTURES_SUPPORT_SIZE_PCT` açıkken): fiyat coinin önceki N günlük
  dibinin (sinyalden en az 1 saat önce kapanmış 1 saatlik mumlar) en fazla %Z altındayken açılan pozisyonların küçük
  boyla açıldığını ve A'da kaç işlemin bu boyla açıldığını gösterir. A, B ve C aynı kuralı kullanır.
- **🛏️ Kâr yastığı satırı** (rapor başlığında, `FUTURES_CUSHION_X` açıkken): bakiye başlangıç sermayesinin X katına
  çıktıktan sonra açılan pozisyonların büyük boyla açıldığını ve A'da kaç işlemin bu boyla açıldığını gösterir (A
  2020'nin ortasından beri hep yastıkta). A ve B aynı kuralı kullanır; C kullanmaz.
- **🛡️ Sermaye koruması satırı** (rapor başlığında, `FUTURES_GUARD_PCT` açıkken): bakiye başlangıç sermayesinin eşik
  kadar altındayken (toplam zarar) açılan pozisyonların küçük boyla açıldığını ve A'da kaç işlemin bu boyla açıldığını
  gösterir. Kazancı A'da değil her ayın 1'inde başlayan hesaplarda görünür: kaldıraç tablosundaki "koruma yok / +
  koruma" satırında kill-switch sütunu (tek çekiliş; bu sayı çekilişten çekilişe çok oynar, bkz. "Rapor 26").
- **Teşhis bölümü:** işlem başına fiyat hareketiyle komisyon + spread maliyetini ayırır, işlemlerin ne kadarının
  hedefe ulaştığını ve dönemin iki yarısının ayrı sonuçlarını gösterir.
- **K/Z dağılım grafiği:** normal backtest her işlemin net K/Z'sini nokta grafiği olarak `data/backtest_grafik_*.png`
  dosyasına çizer (matplotlib gerekir) ve Telegram ayarlıysa grafiği + raporu Telegram'a gönderir (`--grafiksiz` ile kapanır).
- **A/B filtre testi** (`--tara-ab`): her giriş filtresini / risk sigortasını (BTC sigortası, piyasa rejimi, üst
  fitil, VWAP, aşırı ısınma, RSI uyumsuzluğu teyidi, önceki trend, zarar serisi, günlük limit, zarardan sonra
  bekleme, takılan işlem çıkışı; rsi_divergence'ta trend filtresi)
  tek tek açıp kapatarak aynı veriyle kazanma oranına ve net kâra etkisini gösterir. Yalnızca dönemin **iki
  yarısında da** kârı artıran değişikliği önerir (🟢); tek yarıda işe yarayan 🟡 (şans olabilir), sermayenin
  %0.5'inden küçük fark ≈ (önemsiz) işaretlenir. "Yedek akçe %50" yalnızca kıyas satırıdır: DCA / piramit ona göre ölçülür (DCA tetiği zarar kesten büyükse,
  örn. tetik -%5 / zarar kes -%4, DCA hiç çalışmayacağı için satır zarar kesin yarısıyla denenir). Takılan işlem
  satırları yalnızca maks. süreden kısa değerlerle denenir. Emir defteri / tape filtreleri geçmiş veriyle denenemez.
- **Taramalar** (`--tara`, `--tara-giris`, `--tara-filtre`): veri bir kez indirilir, ayarlar aynı veriyle denenir;
  karşılaştırma adil olsun diye kill-switch kapalıdır; canlıda kill-switch'e takılacak ayarlar MaksDD yanında `!` ile
  işaretlenir ve raporun altında ☠️ ile tarihiyle yazılır (o tarihten sonraki sonuçlar canlıda hiç gerçekleşmez). Çok ayar denendiğinde birkaçı tesadüfen kârlı çıkar:
  yalnızca **iki yarıda da kârlı (✅) ve ≥30 işlemli** satırları ciddiye alın, sonra çakışmayan daha eski bir
  dönemde (`--bitis`) doğrulayın. Tüm satırlar `data/tarama_*.csv` dosyasına yazılır.
- **İşlem başı sonuç negatifse işlem sayısını artırmak zararı da artırır.**
- Geçmiş geleceği garanti etmez: backtest bugünün en hacimli coinleriyle yapılır (listeden çıkan coinler yok),
  kayma yoktur.

---

## 📁 Dosya yapısı

```
tradebot/
├── ayarlar.env        # Tüm ayarlar (GitHub'da, gizli bilgi yok)
├── .env               # Gizli bilgiler — yalnızca sunucuda, GitHub'a yüklenmez
├── VPS_KURULUM.md     # Sunucu kurulumu: sıfırdan, adım adım
├── deploy/tradebot.service  # systemd servisi
├── main.py            # Giriş noktası (komut satırı, modlar)
├── config.py          # Ayarları okur ve doğrular
├── trader.py          # Ana döngü: tarama, alım, pozisyon takibi, yedek stop, kill-switch, raporlar
├── strategy.py        # Giriş stratejileri
├── rotation.py        # Momentum rotasyonu karar fonksiyonları
├── coin_filters.py    # Tehlikeli coin filtresi
├── market_regime.py   # Piyasa rejimi tespiti
├── indicators.py      # RSI, EMA, ATR
├── risk.py            # Kâr al / zarar kes / izleyen stop / başabaş / boyutlandırma
├── exchange.py        # Binance kuralları, canlı ve sanal (paper) borsa
├── binance_client.py  # Binance REST API istemcisi
├── price_stream.py    # Anlık fiyat akışı (WebSocket)
├── telegram_bot.py    # Telegram bildirimleri
├── commands.py        # Telegram komutları
├── control_panel.py   # Telegram kontrol paneli (/menu): düğmeler, ayar değiştirme, strateji seçimi, reset
├── settings_menu.py   # Ayrıntılı ayar sayfaları: vadeli işlem, kill-switch, risk sigortaları, raporlar
├── futures_universe.py # Vadeli "en hacimli N köklü coin" evreni (canlı uygunluk kuralları + geçmiş hacim sıralaması)
├── runtime_settings.py  # Telegram'dan değiştirilebilen ayarlar ve .env'ye güvenli yazma
├── entry_filters.py   # Ek giriş filtreleri (fitil, VWAP, aşırı ısınma, RSI uyumsuzluğu, emir defteri, tape)
├── ip_monitor.py      # Sunucunun dış IP'sini izler, değişirse alarm
├── market_scan.py     # "Piyasayı Tara" ve pozitif RSI uyumsuzluğu taraması
├── smart_manager.py   # Akıllı yönetim (canlı): hedef uzatma, DCA, piramit, sorular, kademeli alım, pano
├── position_rules.py  # Akıllı yönetim kuralları ve RSI uyumsuzluğu tespiti (canlı ve backtest ortak)
├── liquidations.py    # Binance vadeli işlemler likidasyon akışı
├── futures_trader.py  # Vadeli scalping motoru (FuturesBot): giriş, başabaş, zaman stopu, Binance'teki stop / hedef
├── futures_exchange.py  # Binance USDⓈ-M bağlantısı (CCXT): One-Way, ISOLATED, kaldıraç, emirler; test modu
├── futures_backtest.py  # Vadeli backtest: yıllara göre kazanma oranı, düşüş, likidasyon riski, grafik
├── futures_data.py    # Binance vadeli geçmiş verisi (data.binance.vision) indirme ve önbellek
├── charts.py          # Backtest K/Z dağılım grafiği (matplotlib)
├── backtest_runner.py # Telegram'dan backtest: düğmeli menü, ayrı süreçte çalıştırma, sonuçları gönderme
├── stats.py           # İstatistikler ve raporlar
├── backtest.py        # Geçmiş veriyle strateji testi ve taramalar
├── state.py           # Kalıcı durum ve işlem kayıtları (data/)
├── selftest.py        # Self-test
├── logger.py          # Log ayarları (logs/bot.log), gizli bilgileri maskeleme
├── tests/             # Otomatik testler (sunucuda gerekmez)
└── requirements.txt
```

İşlem geçmişi `data/trades_<mod>.csv`, bakiye seyri `data/equity_<mod>.csv`, durum `data/state_<mod>.json`.

---

## 🩺 Sorun giderme

| Sorun | Çözüm |
|---|---|
| `systemctl status` → `failed` / `activating (auto-restart)` | `sudo journalctl -u tradebot -n 50 --no-pager` ile nedenine bakın |
| `Service unavailable from a restricted location` (451) | Sunucunun konumu Binance tarafından engelleniyor; başka bir (ABD dışı) konumda sunucu açın |
| Telegram mesajı gelmiyor | Bota `/start` yazdığınızdan emin olun; `.env`'deki token ve chat ID'yi kontrol edin |
| Telegram komutlarına cevap yok / mesajlar iki kez geliyor | Aynı token'la başka bir bot (ör. bilgisayardaki) çalışıyor; onu kapatın |
| `Timestamp ... recvWindow` (-1021) | `timedatectl` ile saatin senkronize olduğunu kontrol edin |
| `Invalid API-key, IP, or permissions` (-2015) | Çoğunlukla sunucunun dış IP'si değişmiştir (ev interneti). Vadeli bot açılışta bağlanamazsa kapanmaz, **🛟 bekleme moduna** geçer (aşağıda): Telegram'dan `/ip` ile yeni adresi görün, Binance → API Yönetimi → anahtar → Düzenle → güvenilir IP listesine ekleyin; bot 2 dk içinde (ya da 🔄 Şimdi dene ile hemen) devam eder. Anahtarın 'Vadeli işlemleri etkinleştir' izni de açık olmalı |
| **Pozisyon açılamıyor: Çoklu Varlık modu** (`-4168`, "Unable to adjust to isolated-margin mode under the Multi-Assets mode"; Telegram'da ve `/tarama`'da ⛔, backtest raporunda "N taramada giriş reddedildi") | Binance vadeli hesabı **Çoklu Varlık (Multi-Assets)** modunda; bu modda yalıtılmış teminat kullanılamaz ve bot **hiçbir** sinyali açamaz. Açık vadeli pozisyon ve emirleri kapatıp Binance uygulaması → Vadeli → ⚙️ Tercihler → **Varlık Modu → Tek Varlık Modu** seçin; bot yeniden başlatılmadan devam eder. Bot bunu kendisi de dener; seçenek yoksa ya da değişmiyorsa hesap Kredi İşlem Modu'nda (Credits Trading Mode, BNFCR) olabilir: o modda yalıtılmış teminat yoktur, Binance desteğine danışın |
| "Serbest USDT bakiyesi yok" | USDT'yi Binance'te **Cüzdan → Transfer** ile **Spot**'a aktarın |
| Coinler Binance'te "kilitli" görünüyor | Normal: yedek zarar-kes emri bekliyor |
| Kill-switch kilidi | Servisi durdurun, `python main.py --mode paper --reset-state --yes`, servisi başlatın |
| Bot hiç alım yapmıyor | Telegram'dan `/tarama` yazın; hangi filtrenin elediğini gösterir |
| `Unable to adjust to isolated-margin mode under the Multi-Assets mode` (-4168) | Vadeli hesap Çoklu Varlık modunda; bu modda yalıtılmış teminat kullanılamaz. Bot açılışta ve ilk işlemde hesabı kendisi Tek Varlık moduna alır. Alamazsa: açık vadeli pozisyon ve emirleri kapatıp Binance → Vadeli → Ayarlar (Tercihler) → Varlık Modu → **Tek Varlık Modu** |
| Backtest işlem gösteriyor, canlı bot açmadı (vadeli) | 🧪 Backtest → 7 gün: raporun başındaki 🔍 CANLI BOT KARŞILAŞTIRMASI her işlemin neden kaçtığını yazar; `/tarama`'da 🪙 Evren satırına bakın |

### 🛟 Bekleme modu: açılışta Binance'e bağlanılamazsa (vadeli bot)
Bot açılırken Binance'e bağlanamazsa (API anahtarı / IP kısıtlaması / izin hatası, bağlantı sorunu, vadeli cüzdanda
USDT yok) eskiden "⛔ Bot durdu" deyip kapanıyordu ve Telegram komutları da çalışmıyordu; düzeltmek için sunucunun
başında olmak gerekiyordu. Artık kapanmaz, **bekleme moduna** geçer:
- Telegram'a "🛟 Bekleme modu" mesajı gelir: hata, ne yapılacağı ve sunucunun **şu anki dış IP adresi** (IPv4 / IPv6).
- Telegram açık kalır, işlem açılmaz. Çalışan komutlar: **/ip** (sunucunun IP adresi), **/dene** (hemen yeniden dene),
  **/durum**, **/kapat** (onaylı). Mesajın altındaki düğmeler de aynı işi yapar; diğer komutlar bot bağlanınca çalışır.
- Bot `STARTUP_RETRY_MINUTES` (varsayılan 2) dakikada bir kendiliğinden yeniden dener. Sorunu telefondan düzeltince
  (ör. yeni IP'yi Binance → API Yönetimi'nde eklemek, Spot'tan Vadeli cüzdana USDT aktarmak) bot "✅ Binance bağlantısı
  düzeldi" der ve normal açılışa devam eder; açık pozisyonlar varsa kaldığı yerden takip eder.
- Aynı hata sürerken mesaj yağmuru olmaz: hata değişince, /dene sonrasında ve 6 saatte bir hatırlatma gelir.
- `/kapat` → "Evet, kapat" botu gerçekten kapatır; o zaman yalnızca sunucuda yeniden başlatılabilir.
- Telegram ayarlı değilse ya da `STARTUP_RETRY_MINUTES=0` ise eskisi gibi kapanır. Kill-switch kilidi bekleme moduna
  girmez (bilerek sıfırlanması gerekir, bkz. "Kill-switch eşiği").
- Spot botta (STRATEGY=futures değilken) bekleme modu yok.

**Geliştiriciler için testler:** `.venv/bin/pip install pytest && .venv/bin/python -m pytest`

"""Ayar değişikliğini geri alma (↩️ Son değişikliği geri al / /geri): Telegram menüsünden ve /ayar ile yapılan
değişiklikler geçmişe yazılır; düğme en son değişikliği gösterir, onaylanınca eski değeri bota ve .env'ye geri yazar,
art arda basınca daha eskilere gider. Kill-switch gibi korumalar geri almada da geçerli. Sahte borsayla; gerçek emir yok."""
from commands import Command
from state import SETTINGS_UNDO_KEEP, StateStore
from test_settings_menu import buttons, env_text, fut, press, spot  # noqa: F401 - pytest fikstürü


def undo(bot):
    press(bot, "undo")
    pending = bot.commands.pending
    assert pending is not None and pending.action == "undo"
    press(bot, f"yes:{pending.token}")


def test_change_is_recorded_and_undone_after_confirmation(fut):
    bot, notes = fut
    press(bot, "pg:risk")
    assert "undo" not in buttons(notes.menus[-1][1])                 # Geçmiş yok: düğme yok
    press(bot, "kv:risk:FUTURES_DEPTH_CAP_PCT:20")
    assert bot.cfg.futures_depth_cap_pct == 20.0
    (entry,) = bot.state.settings_undo
    assert (entry["old"], entry["new"]) == ({"FUTURES_DEPTH_CAP_PCT": "0"}, {"FUTURES_DEPTH_CAP_PCT": "20"})
    assert "undo" in buttons(notes.menus[-1][1])                     # Ayar sayfasında geri alma düğmesi
    press(bot, "menu")
    assert ("↩️ Son değişikliği geri al", "undo") in [b for row in notes.menus[-1][1] for b in row]
    press(bot, "undo")
    pending = bot.commands.pending
    text = notes.menus[-1][0]
    assert pending.action == "undo" and pending.values == {"FUTURES_DEPTH_CAP_PCT": "0"}
    assert "Son ayar değişikliği geri alınsın mı?" in text and "<code>FUTURES_DEPTH_CAP_PCT</code>): 20 → <b>0</b>" in text
    assert bot.cfg.futures_depth_cap_pct == 20.0                     # Onaysız değişmez
    press(bot, f"yes:{pending.token}")
    assert bot.cfg.futures_depth_cap_pct == 0.0 and "FUTURES_DEPTH_CAP_PCT=0" in env_text(bot)
    assert "Geri alındı" in notes.messages[-1] and bot.state.settings_undo == []
    press(bot, "menu")
    assert "undo" not in buttons(notes.menus[-1][1])
    press(bot, "undo")
    assert "Geri alınacak ayar değişikliği yok" in notes.messages[-1] and bot.commands.pending is None


def test_multi_level_undo_skips_no_op_and_keeps_history_short(fut):
    bot, _notes = fut
    press(bot, "kv:risk:FUTURES_DEPTH_CAP_PCT:20")
    press(bot, "kv:risk:FUTURES_DEPTH_CAP_PCT:20")                   # Aynı değer: kayıt yok
    press(bot, "kv:risk:FUTURES_DEPTH_CAP_PCT:25")
    assert [h["new"]["FUTURES_DEPTH_CAP_PCT"] for h in bot.state.settings_undo] == ["20", "25"]
    undo(bot)
    assert bot.cfg.futures_depth_cap_pct == 20.0
    undo(bot)                                                         # Art arda: daha eski değişiklik
    assert bot.cfg.futures_depth_cap_pct == 0.0 and not bot.state.settings_undo
    for i in range(SETTINGS_UNDO_KEEP + 5):
        press(bot, f"kv:risk:FUTURES_DEPTH_CAP_PCT:{(10, 15)[i % 2]}")
    assert len(bot.state.settings_undo) == SETTINGS_UNDO_KEEP
    saved = StateStore(bot.store.path).load()                         # Yeniden başlatmada da duruyor
    assert saved.settings_undo == bot.state.settings_undo and saved.settings_undo_seq == 2 + SETTINGS_UNDO_KEEP + 5


def test_text_command_and_geri(fut):
    bot, notes = fut
    old = bot.cfg.futures_leverage
    bot.commands.handle(Command("ayar", ["FUTURES_LEVERAGE", str(old + 1)]))
    assert bot.cfg.futures_leverage == old + 1
    assert bot.state.settings_undo[-1]["old"] == {"FUTURES_LEVERAGE": str(old)}
    bot.commands.handle(Command("geri"))
    assert bot.commands.pending.action == "undo" and "Son ayar değişikliği geri alınsın mı?" in notes.menus[-1][0]
    bot.commands.handle(Command("evet"))
    assert bot.cfg.futures_leverage == old and f"FUTURES_LEVERAGE={old}" in env_text(bot)
    bot.commands.handle(Command("geri"))
    assert "Geri alınacak ayar değişikliği yok" in notes.messages[-1]


def test_stale_confirmation_and_cancel(fut):
    bot, notes = fut
    press(bot, "kv:risk:FUTURES_DEPTH_CAP_PCT:20")
    press(bot, "undo")
    token = bot.commands.pending.token
    press(bot, "kv:risk:FUTURES_DEPTH_CAP_PCT:25")                   # Onay beklerken yeni değişiklik
    press(bot, f"yes:{token}")
    assert "başka bir ayar değişti" in notes.messages[-1] and bot.cfg.futures_depth_cap_pct == 25.0
    assert len(bot.state.settings_undo) == 2
    press(bot, "undo")
    press(bot, f"no:{bot.commands.pending.token}")                    # Vazgeç: değişmez, geçmiş kalır
    assert bot.cfg.futures_depth_cap_pct == 25.0 and len(bot.state.settings_undo) == 2


def test_kill_switch_guards_apply_to_undo(spot):
    bot, notes = spot
    old = bot.cfg.max_total_loss_pct
    press(bot, "kv:ks:MAX_TOTAL_LOSS_PCT:20")                         # Sıkılaştırma: onaysız
    assert bot.cfg.max_total_loss_pct == 20
    press(bot, "undo")                                                 # Geri almak gevşetir: uyarı onayda
    assert "Kill-switch gevşetiliyor" in notes.menus[-1][0]
    press(bot, f"no:{bot.commands.pending.token}")
    bot.state.realized_pnl = -(bot.state.capital * old / 100) - 1     # Eski limit hemen tetiklenirdi
    press(bot, "undo")
    assert "seçilemez" in notes.messages[-1] and bot.commands.pending is None and bot.cfg.max_total_loss_pct == 20

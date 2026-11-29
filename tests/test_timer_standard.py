"""Zug-Uhr: Standard 10 s (Kalle 29.11.2026, vorher 6 s – zu kurz)."""
import json

from server import game as gmod


def test_neu_startet_mit_10_sekunden(fresh_game):
    assert fresh_game.timer_seconds == 10


def test_alte_standard_6_wird_einmal_angehoben(fresh_game):
    gmod.SETTINGS_FILE.write_text(json.dumps({"timerSeconds": 6}), encoding="utf-8")
    g = gmod.Game()
    assert g.timer_seconds == 10


def test_bewusst_gewaehlte_6_bleibt(fresh_game):
    fresh_game.apply({"type": "set_timer", "seconds": 6})
    saved = json.loads(gmod.SETTINGS_FILE.read_text(encoding="utf-8"))
    assert saved["timerSeconds"] == 6 and saved["timerStandard"] == 10
    assert gmod.Game().timer_seconds == 6


def test_andere_alte_werte_bleiben(fresh_game):
    gmod.SETTINGS_FILE.write_text(json.dumps({"timerSeconds": 20}), encoding="utf-8")
    assert gmod.Game().timer_seconds == 20

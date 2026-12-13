"""Overlays und Screens im lokalen Modus: daten.js liegt im Ordner, so wie seit Version 3.0.0 in OBS."""
import time

from conftest import adresse, daten_schreiben

BEREIT = "document.body.classList.contains('bereit')"


def mit_szenen(daten):
    jetzt = int(time.time() * 1000)
    daten['szenen'] = {
        'fusszeile': 'discord.gg/phantomorder',
        'start': {'titel': 'Gleich geht’s los', 'text': 'Heute: VALORANT', 'ziel': jetzt + 5 * 60000},
        'pause': {'titel': 'Pause', 'text': 'Wir sind gleich zurück.', 'ziel': jetzt - 1000},
        'offline': {'titel': 'Offline', 'text': 'Danke fürs Zuschauen!', 'naechster': 'Freitag, 19 Uhr'},
    }
    return daten


def test_facecam_zeigt_namensschild(paket, beispiel, seite):
    beispiel['facecam']['name'] = '@phantomorder'
    daten_schreiben(paket, beispiel)
    pg = seite(640, 360)
    pg.goto(adresse(paket / 'facecam.html', '?lokal'))
    pg.wait_for_function(BEREIT)
    pg.wait_for_function("!document.getElementById('schild').hidden", timeout=6000)
    assert pg.text_content('#schild-text') == '@phantomorder'


def test_facecam_laeuft_ohne_daten(paket, seite):
    pg = seite(640, 360)
    pg.goto(adresse(paket / 'facecam.html', '?lokal'))
    pg.wait_for_function(BEREIT)
    assert pg.is_hidden('#schild')


def test_facecam_uebernimmt_aenderungen(paket, beispiel, seite):
    daten_schreiben(paket, beispiel)
    pg = seite(640, 360)
    pg.goto(adresse(paket / 'facecam.html', '?lokal'))
    pg.wait_for_function(BEREIT)
    beispiel['facecam']['name'] = 'Neuer Name'
    daten_schreiben(paket, beispiel)
    pg.wait_for_function("document.getElementById('schild-text').textContent === 'Neuer Name'", timeout=6000)


def test_sponsoren_karte_erscheint(paket, beispiel, seite):
    daten_schreiben(paket, beispiel)
    pg = seite(640, 200)
    pg.goto(adresse(paket / 'sponsoren.html', '?lokal'))
    pg.wait_for_function("!document.getElementById('karte').hidden", timeout=6000)
    aktive = [s['name'] for s in beispiel['sponsoren']['liste'] if s['aktiv']]
    assert pg.text_content('#name') in aktive


def test_sponsoren_ausgeschaltet(paket, beispiel, seite):
    beispiel['sponsoren']['aktiv'] = False
    daten_schreiben(paket, beispiel)
    pg = seite(640, 200)
    pg.goto(adresse(paket / 'sponsoren.html', '?lokal'))
    pg.wait_for_timeout(2500)
    assert pg.is_hidden('#karte')


def test_starting_zaehlt_runter(paket, beispiel, seite):
    daten_schreiben(paket, mit_szenen(beispiel))
    pg = seite(1920, 1080)
    pg.goto(adresse(paket / 'starting.html', '?lokal'))
    pg.wait_for_function("!document.getElementById('platte-huelle').hidden", timeout=6000)
    assert pg.text_content('#platte-label') == 'Start in'
    assert pg.text_content('#platte-wert')[:3] in ('04:', '05:')
    assert pg.text_content('#fuss-text') == 'discord.gg/phantomorder'
    assert not pg.evaluate("document.body.classList.contains('wach')")


def test_pause_nach_ablauf(paket, beispiel, seite):
    daten_schreiben(paket, mit_szenen(beispiel))
    pg = seite(1920, 1080)
    pg.goto(adresse(paket / 'pause.html', '?lokal'))
    pg.wait_for_function("document.getElementById('platte-wert').textContent === 'Jeden Moment'", timeout=6000)


def test_offline_naechster_stream(paket, beispiel, seite):
    daten_schreiben(paket, mit_szenen(beispiel))
    pg = seite(1920, 1080)
    pg.goto(adresse(paket / 'offline.html', '?lokal'))
    pg.wait_for_function("document.getElementById('platte-wert').textContent === 'Freitag, 19 Uhr'", timeout=6000)
    assert pg.text_content('#platte-label') == 'Nächster Stream'
    assert pg.evaluate("document.body.classList.contains('schlaeft')")


def test_screens_ohne_daten(paket, seite):
    pg = seite(1280, 720)
    pg.goto(adresse(paket / 'starting.html', '?lokal'))
    pg.wait_for_function(BEREIT, timeout=6000)
    assert pg.text_content('#titel') == 'Gleich geht’s los'
    assert pg.is_hidden('#platte-huelle')

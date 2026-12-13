"""Streamer dürfen sich gegenseitig nicht beeinflussen.

Fehler in 3.0.0, behoben in 3.0.1: Die Steuerung speicherte ihre Sicherung und den gemerkten Ordner in
IndexedDB unter festen Schlüsseln ('daten', 'ordner'). Alle per file:// geöffneten Seiten teilen sich diesen
Speicher. Lagen zwei Overlay-Ordner auf einem PC, zeigte die Steuerung von Ordner B die Änderungen aus
Ordner A. Seitdem gelten die Schlüssel pro Ordner. Details: quelle/aufgaben/mehrere-streamer.md
"""
import shutil

from conftest import adresse, daten_schreiben


def mit_name(daten, name):
    return dict(daten, facecam=dict(daten['facecam'], name=name))


def test_zwei_ordner_auf_einem_pc_bleiben_getrennt(paket, beispiel, seite, tmp_path):
    ordner_b = tmp_path / 'overlay-b'
    shutil.copytree(paket, ordner_b)
    daten_schreiben(paket, mit_name(beispiel, 'STREAMER A'))
    daten_schreiben(ordner_b, mit_name(beispiel, 'STREAMER B'))

    a = seite(1280, 800)
    a.goto(adresse(paket / 'steuerung.html', '?lokal'))
    a.wait_for_function("document.querySelectorAll('.sponsor').length === 2", timeout=6000)
    a.click('#reiter-facecam')
    a.fill('#fc-name', 'NUR FÜR A')
    a.wait_for_timeout(1500)   # die Sicherung wird nach 700 ms geschrieben

    b = seite.beobachten(a.context.new_page())
    b.goto(adresse(ordner_b / 'steuerung.html', '?lokal'))
    b.wait_for_function("document.querySelectorAll('.sponsor').length === 2", timeout=6000)
    b.click('#reiter-facecam')
    assert b.input_value('#fc-name') == 'STREAMER B'

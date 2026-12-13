"""Streamer dürfen sich gegenseitig nicht beeinflussen.

Bekannter Fehler in 3.0.0: Die Steuerung speichert ihre Sicherung und den gemerkten Ordner in IndexedDB
unter festen Schlüsseln ('daten', 'ordner'). Alle per file:// geöffneten Seiten teilen sich diesen Speicher.
Liegen zwei Overlay-Ordner auf einem PC, zeigt die Steuerung von Ordner B die Änderungen aus Ordner A
und würde sie mit Ordner-Zugriff sogar dorthin schreiben.

Der Test ist als erwarteter Fehler markiert. Ist der Fehler behoben, schlägt er wegen strict=True fehl:
dann die Markierung entfernen. Details: quelle/aufgaben/mehrere-streamer.md
"""
import shutil

import pytest

from conftest import adresse, daten_schreiben


def mit_name(daten, name):
    return dict(daten, facecam=dict(daten['facecam'], name=name))


@pytest.mark.xfail(strict=True, reason='Bekannter Fehler: Steuerungen verschiedener Ordner teilen sich die Sicherung in IndexedDB')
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

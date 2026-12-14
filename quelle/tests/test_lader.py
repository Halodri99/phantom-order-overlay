"""Auto-Update: Installierte Seiten holen sich eine neuere Fassung von GitHub.

Statt GitHub dient ein lokaler Testserver als Quelle. Er liefert dasselbe Paket mit Version 9.9.9 aus.
"""
import functools
import http.server
import shutil
import threading
import time

import pytest

from conftest import GITHUB, PAKET, VERSION, ZENTRAL_AUS, adresse, daten_schreiben, zentral_umstellen

NEU = '9.9.9'


class CorsHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, *args):
        pass


def quelle_umstellen(ordner, url, version=None):
    for datei in ordner.glob('*.html'):
        text = datei.read_text(encoding='utf-8').replace(GITHUB, url)
        if version:
            text = text.replace(f"var EIGENE = '{VERSION}'", f"var EIGENE = '{version}'")
        datei.write_text(text, encoding='utf-8')
    if version:
        (ordner / 'version.js').write_text(f"window.PO_VERSION = '{version}';\n", encoding='utf-8')


@pytest.fixture
def testserver(tmp_path):
    wurzel = tmp_path / 'github'
    wurzel.mkdir()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(CorsHandler, directory=str(wurzel)))
    faden = threading.Thread(target=srv.serve_forever, daemon=True)
    faden.start()
    url = f'http://127.0.0.1:{srv.server_address[1]}/overlay/'
    entfernt = wurzel / 'overlay'
    shutil.copytree(PAKET, entfernt, ignore=shutil.ignore_patterns('daten.js'))
    quelle_umstellen(entfernt, url, NEU)
    zentral_umstellen(entfernt, ZENTRAL_AUS)

    def stoppen():
        srv.shutdown()
        srv.server_close()

    yield url, stoppen
    if faden.is_alive():
        stoppen()


@pytest.mark.parametrize('datei, breite, hoehe, laeuft', [
    ('sponsoren.html', 640, 200, "!document.getElementById('karte').hidden"),
    ('facecam.html', 640, 360, "document.body.classList.contains('bereit')"),
    ('starting.html', 1920, 1080, "document.body.classList.contains('bereit')"),
    ('steuerung.html', 1280, 800, "document.querySelectorAll('.sponsor').length === 2"),
])
def test_seite_ersetzt_sich_mit_neuer_version(paket, beispiel, seite, testserver, datei, breite, hoehe, laeuft):
    url, _ = testserver
    quelle_umstellen(paket, url)
    daten_schreiben(paket, beispiel)
    pg = seite(breite, hoehe)
    pg.goto(adresse(paket / datei))
    pg.wait_for_function(laeuft, timeout=10000)
    assert pg.evaluate('PO_SEITE.version') == NEU
    assert pg.evaluate('!!window.PO_VON_GITHUB')


def test_ohne_verbindung_laeuft_die_eigene_version(paket, beispiel, seite, testserver):
    url, stoppen = testserver
    quelle_umstellen(paket, url)
    daten_schreiben(paket, beispiel)
    stoppen()
    pg = seite(640, 200)
    start = time.time()
    pg.goto(adresse(paket / 'sponsoren.html'))
    pg.wait_for_function("!document.getElementById('karte').hidden", timeout=10000)
    assert time.time() - start < 6
    assert pg.evaluate('PO_SEITE.version') == VERSION
    assert not pg.evaluate('!!window.PO_VON_GITHUB')


def test_gleiche_version_bleibt_lokal(paket, beispiel, seite, testserver, tmp_path):
    url, _ = testserver
    entfernt = tmp_path / 'github' / 'overlay'
    (entfernt / 'version.js').write_text(f"window.PO_VERSION = '{VERSION}';\n", encoding='utf-8')
    quelle_umstellen(paket, url)
    daten_schreiben(paket, beispiel)
    pg = seite(640, 360)
    pg.goto(adresse(paket / 'facecam.html'))
    pg.wait_for_function("document.body.classList.contains('bereit')", timeout=10000)
    assert pg.evaluate('PO_SEITE.version') == VERSION
    assert not pg.evaluate('!!window.PO_VON_GITHUB')

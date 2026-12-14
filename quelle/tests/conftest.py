"""Gemeinsame Hilfen für die Browser-Tests (pytest und Playwright).

Aufruf aus dem Repo-Ordner:  python -m pytest quelle/tests
Getestet wird immer das gebaute Paket in overlay/, also vorher bauen.
Chrome: Umgebungsvariable PO_CHROME, sonst /usr/bin/google-chrome, sonst das Chromium von Playwright
(einmalig: python -m playwright install chromium).
"""
import json
import os
import shutil
import time
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

WURZEL = Path(__file__).resolve().parents[2]
PAKET = WURZEL / 'overlay'
BEISPIEL = WURZEL / 'quelle' / 'assets' / 'daten-beispiel.js'
VERSION = (WURZEL / 'quelle' / 'VERSION').read_text(encoding='utf-8').strip()
GITHUB = 'https://raw.githubusercontent.com/Halodri99/phantom-order-overlay/main/overlay/'
# Zentrale Sponsoren (quelle/src/zentral.js). In Tests nie das echte Repo abfragen.
ZENTRAL = 'https://raw.githubusercontent.com/Halodri99/phantom-order-sponsoren/main/'
ZENTRAL_AUS = 'http://127.0.0.1:65531/zentral/'

# Meldungen, die im lokalen Modus erwartet sind: fehlende daten.js, abgeschalteter Testserver
HARMLOS = ('ERR_FILE_NOT_FOUND', 'ERR_CONNECTION_REFUSED')

# Liest die Sicherung der Steuerung. Der Schlüssel gilt pro Overlay-Ordner und Streamer-Datei,
# gebildet wie in steuerung.html: 'daten|<Ordnerpfad>|daten.js'.
SICHERUNG_LESEN = """() => new Promise((ok, fehler) => {
  const ordner = decodeURIComponent(location.pathname).replace(/[^/]*$/, '');
  const r = indexedDB.open('phantom-order-steuerung', 1);
  r.onupgradeneeded = () => r.result.createObjectStore('werte');
  r.onsuccess = () => {
    const q = r.result.transaction('werte').objectStore('werte').get('daten|' + ordner + '|daten.js');
    q.onsuccess = () => ok(q.result || null);
    q.onerror = () => fehler(q.error);
  };
  r.onerror = () => fehler(r.error);
})"""


def chrome_pfad():
    pfad = os.environ.get('PO_CHROME')
    if pfad:
        return pfad
    if os.path.exists('/usr/bin/google-chrome'):
        return '/usr/bin/google-chrome'
    return None


def adresse(pfad, anhang=''):
    return Path(pfad).resolve().as_uri() + anhang


def daten_lesen(pfad=BEISPIEL):
    t = Path(pfad).read_text(encoding='utf-8')
    return json.loads(t[t.index('{'):t.rindex('}') + 1])


def daten_schreiben(ordner, daten):
    text = 'window.PO_DATEN = ' + json.dumps(daten, ensure_ascii=False) + ';\n'
    Path(ordner, 'daten.js').write_text(text, encoding='utf-8')


def sicherung(pg, pruefen, sekunden=5):
    """Wartet, bis die Sicherung der Steuerung in IndexedDB die Bedingung erfüllt, und gibt sie zurück."""
    ende = time.time() + sekunden
    while True:
        d = pg.evaluate(SICHERUNG_LESEN)
        if d and pruefen(d):
            return d
        if time.time() > ende:
            raise AssertionError(f'Sicherung erfüllt die Bedingung nicht: {json.dumps(d, ensure_ascii=False)[:400]}')
        pg.wait_for_timeout(200)


@pytest.fixture(scope='session')
def browser():
    assert (PAKET / 'steuerung.html').exists(), 'overlay/ fehlt, zuerst bauen: python quelle/werkzeuge/build.py'
    with sync_playwright() as p:
        pfad = chrome_pfad()
        b = p.chromium.launch(executable_path=pfad) if pfad else p.chromium.launch()
        yield b
        b.close()


def zentral_umstellen(ordner, url):
    """Lässt die Seiten die zentralen Sponsoren von url statt vom echten Repo holen."""
    for datei in Path(ordner).glob('*.html'):
        text = datei.read_text(encoding='utf-8')
        neu = text.replace(ZENTRAL, url).replace(ZENTRAL_AUS, url)
        if neu != text:
            datei.write_text(neu, encoding='utf-8')


@pytest.fixture
def paket(tmp_path):
    """Frische Kopie des gebauten Pakets, ohne daten.js. Zentrale Sponsoren gibt es darin nicht."""
    ziel = tmp_path / 'overlay'
    shutil.copytree(PAKET, ziel, ignore=shutil.ignore_patterns('daten.js', 'sponsoren-zentral.js'))
    zentral_umstellen(ziel, ZENTRAL_AUS)
    return ziel


@pytest.fixture
def beispiel():
    return daten_lesen()


@pytest.fixture
def seite(browser):
    """Öffnet Seiten in eigenen Browser-Kontexten und schlägt fehl, wenn JavaScript-Fehler auftreten."""
    kontexte, fehler = [], []

    def beobachten(pg):
        pg.on('pageerror', lambda e: fehler.append(f'Seitenfehler: {e}'))
        pg.on('console', lambda m: fehler.append(f'Konsole: {m.text}')
              if m.type == 'error' and not any(h in m.text for h in HARMLOS) else None)
        return pg

    def neu(breite=1280, hoehe=800, **optionen):
        ctx = browser.new_context(viewport={'width': breite, 'height': hoehe}, **optionen)
        kontexte.append(ctx)
        return beobachten(ctx.new_page())

    neu.fehler = fehler
    neu.beobachten = beobachten   # für weitere Seiten im selben Kontext: seite.beobachten(pg.context.new_page())
    yield neu
    for ctx in kontexte:
        ctx.close()
    assert not fehler, 'Fehler im Browser:\n' + '\n'.join(fehler)

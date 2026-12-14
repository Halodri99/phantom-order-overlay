"""Zentrale Sponsoren: Liste, Takt und An/Aus kommen für alle Streamer aus einem eigenen GitHub-Repo.

Statt GitHub liefert ein lokaler Testserver stand.json und sponsoren.json aus. Das Veröffentlichen
über die GitHub-API wird im Browser abgefangen (kein echter Zugriff, kein echter Schlüssel).
"""
import base64
import functools
import http.server
import json
import threading
import time

import pytest

from conftest import adresse, daten_schreiben, sicherung, zentral_umstellen

API = 'https://api.github.com/repos/Halodri99/phantom-order-sponsoren'


class CorsHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, *args):
        pass


def sponsor(id, name, aktiv=True):
    return {'id': id, 'name': name, 'text': '', 'logo': '', 'hintergrund': 'weiss', 'aktiv': aktiv}


def zentrale_daten(liste, **einstellungen):
    sp = {'aktiv': True, 'ueberschrift': 'Partner', 'modus': 'dauerhaft', 'sekunden': 120, 'minuten': 10, 'anker': 0, 'liste': liste}
    sp.update(einstellungen)
    return {'version': 1, 'geaendert': int(time.time() * 1000), 'sponsoren': sp}


@pytest.fixture
def zentrale(tmp_path, paket, seite):
    """Testserver für das Sponsoren-Repo. zentrale.setzen(daten) legt eine neue Fassung ab."""
    wurzel = tmp_path / 'sponsoren-repo'
    wurzel.mkdir()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(CorsHandler, directory=str(wurzel)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    zentral_umstellen(paket, f'http://127.0.0.1:{srv.server_address[1]}/')

    class Zentrale:
        laeuft = True

        def setzen(self, daten):
            (wurzel / 'sponsoren.json').write_text(json.dumps(daten), encoding='utf-8')
            (wurzel / 'stand.json').write_text(json.dumps({'geaendert': daten['geaendert']}), encoding='utf-8')

        def stoppen(self):
            if self.laeuft:
                srv.shutdown()
                srv.server_close()
                self.laeuft = False

    z = Zentrale()
    yield z
    z.stoppen()
    # 404 ist hier erwartet: Repo oder Datei gibt es (noch) nicht
    seite.fehler[:] = [f for f in seite.fehler if 'status of 404' not in f]


def name_im_overlay(pg):
    return pg.evaluate("document.getElementById('karte').hidden ? null : document.getElementById('name').textContent")


def test_overlay_zeigt_zentrale_statt_eigener_sponsoren(paket, beispiel, seite, zentrale):
    zentrale.setzen(zentrale_daten([sponsor('z1', 'ZENTRAL EINS')]))
    daten_schreiben(paket, beispiel)
    pg = seite(640, 200)
    pg.goto(adresse(paket / 'sponsoren.html', '?lokal'))
    pg.wait_for_function("document.getElementById('name').textContent === 'ZENTRAL EINS'", timeout=8000)
    assert pg.text_content('#ueberschrift') == 'Partner'


def test_jetzt_zeigen_des_streamers_wirkt_auf_zentrale_liste(paket, beispiel, seite, zentrale):
    # Intervall, das gerade nicht läuft: Ohne Befehl wäre die Karte unsichtbar.
    jetzt = int(time.time() * 1000)
    zentrale.setzen(zentrale_daten([sponsor('z1', 'ZENTRAL EINS'), sponsor('z2', 'ZENTRAL ZWEI')],
                                   modus='intervall', minuten=240, anker=jetzt + 3600_000))
    daten = json.loads(json.dumps(beispiel))
    daten['sponsoren']['befehl'] = {'typ': 'zeigen', 'id': 'z2', 'zeit': jetzt + 1500}
    daten_schreiben(paket, daten)
    pg = seite(640, 200)
    pg.goto(adresse(paket / 'sponsoren.html', '?lokal'))
    pg.wait_for_function("!document.getElementById('karte').hidden", timeout=10000)
    assert name_im_overlay(pg) == 'ZENTRAL ZWEI'


def test_ohne_internet_gilt_die_kopie_im_ordner(paket, beispiel, seite, zentrale):
    zentrale.stoppen()
    kopie = zentrale_daten([sponsor('k1', 'AUS DER KOPIE')])
    (paket / 'sponsoren-zentral.js').write_text('window.PO_ZENTRAL = ' + json.dumps(kopie) + ';\n', encoding='utf-8')
    daten_schreiben(paket, beispiel)
    pg = seite(640, 200)
    pg.goto(adresse(paket / 'sponsoren.html', '?lokal'))
    pg.wait_for_function("document.getElementById('name').textContent === 'AUS DER KOPIE'", timeout=8000)


def test_ohne_zentrale_liste_laeuft_die_eigene(paket, beispiel, seite, zentrale):
    daten_schreiben(paket, beispiel)   # Repo noch leer: 404
    pg = seite(640, 200)
    pg.goto(adresse(paket / 'sponsoren.html', '?lokal'))
    pg.wait_for_function("!document.getElementById('karte').hidden", timeout=8000)
    namen = [s['name'] for s in beispiel['sponsoren']['liste']]
    assert name_im_overlay(pg) in namen


def test_logo_als_link_wird_verworfen(paket, beispiel, seite, zentrale):
    z = zentrale_daten([dict(sponsor('z1', 'MIT LINK'), logo='https://example.com/spion.png')])
    zentrale.setzen(z)
    daten_schreiben(paket, beispiel)
    pg = seite(640, 200)
    pg.goto(adresse(paket / 'sponsoren.html', '?lokal'))
    pg.wait_for_function("document.getElementById('name').textContent === 'MIT LINK'", timeout=8000)
    assert pg.evaluate("document.getElementById('logo') ? document.getElementById('logo').getAttribute('src') : null") is None


def steuerung(seite, paket, beispiel):
    daten_schreiben(paket, beispiel)
    pg = seite(1440, 900)
    pg.goto(adresse(paket / 'steuerung.html', '?lokal'))
    return pg


def test_steuerung_zentral_nur_ansehen_und_jetzt_zeigen(paket, beispiel, seite, zentrale):
    zentrale.setzen(zentrale_daten([sponsor('z1', 'ZENTRAL EINS'), sponsor('z2', 'ZENTRAL ZWEI')]))
    pg = steuerung(seite, paket, beispiel)
    pg.wait_for_function("[...document.querySelectorAll('.a-name')].map(e => e.textContent).join('|') === 'ZENTRAL EINS|ZENTRAL ZWEI'", timeout=8000)
    assert not pg.locator('.sponsor .entfernen').first.is_visible()
    assert not pg.locator('#sp-ablage').is_visible()
    assert pg.is_disabled('#sp-sekunden')

    pg.locator('.sponsor').nth(1).locator('.zeigen').click()
    d = sicherung(pg, lambda d: (d['sponsoren'].get('befehl') or {}).get('id') == 'z2')
    # Die eigene Liste bleibt, wie sie war
    assert [s['name'] for s in d['sponsoren']['liste']] == [s['name'] for s in beispiel['sponsoren']['liste']]


def test_eigene_logos_fuer_panels_bleiben_bearbeitbar(paket, beispiel, seite, zentrale):
    zentrale.setzen(zentrale_daten([sponsor('z1', 'ZENTRAL EINS')]))
    pg = steuerung(seite, paket, beispiel)
    pg.wait_for_function("!document.getElementById('zt-ansicht').hidden", timeout=8000)
    pg.click('#zt-ansicht label:nth-child(2)')
    anzahl = len(beispiel['sponsoren']['liste'])
    pg.wait_for_function(f"document.querySelectorAll('.sponsor').length === {anzahl}")
    assert pg.inner_text('#sp-liste-titel') == 'Logos für deine Panels'
    assert not pg.locator('#sp-einblendung').is_visible()
    pg.locator('.sponsor').nth(0).locator('.entfernen').click()
    sicherung(pg, lambda d: len(d['sponsoren']['liste']) == anzahl - 1)


def test_berechtigte_veroeffentlichen_ueber_github(paket, beispiel, seite, zentrale):
    """Noch keine zentrale Liste: Die eigene Liste wird als Entwurf übernommen und veröffentlicht."""
    anfragen = []
    dateien = {}

    def antwort(route, status=200, daten=None):
        route.fulfill(status=status, body=json.dumps(daten if daten is not None else {}), headers={
            'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*',
            'Access-Control-Allow-Methods': 'GET, PUT, OPTIONS', 'Content-Type': 'application/json'})

    def github(route):
        req = route.request
        if req.method == 'OPTIONS':
            return antwort(route, 204)
        pfad = req.url[len(API):].split('?')[0]
        anfragen.append((req.method, pfad, req.headers.get('authorization')))
        if req.method == 'GET' and pfad == '':
            return antwort(route, 200, {'full_name': 'Halodri99/phantom-order-sponsoren', 'permissions': {'push': True}})
        if pfad.startswith('/contents/'):
            name = pfad[len('/contents/'):]
            if req.method == 'GET':
                if name not in dateien:
                    return antwort(route, 404, {'message': 'Not Found'})
                return antwort(route, 200, {'sha': 'sha-' + name, 'content': base64.b64encode(dateien[name].encode()).decode()})
            if req.method == 'PUT':
                body = json.loads(req.post_data)
                dateien[name] = base64.b64decode(body['content']).decode('utf-8')
                return antwort(route, 201, {'content': {'sha': 'sha-' + name}})
        return antwort(route, 404, {'message': 'Not Found'})

    pg = steuerung(seite, paket, beispiel)
    pg.context.route(API + '**', github)
    pg.wait_for_function("document.querySelectorAll('.sponsor').length > 0", timeout=8000)
    pg.click('#zt-bearbeiten')
    pg.fill('#zt-token', 'testschluessel')
    pg.click('#zt-anmelden-los')
    pg.wait_for_function("!document.getElementById('zt-entwurf').hidden", timeout=8000)

    # Im Entwurf ist die Liste bearbeitbar
    pg.locator('.sponsor').nth(0).locator('.bearbeiten').click()
    pg.fill('.sponsor:first-child .f-name', 'Neu Zentral')
    pg.click('#zt-veroeffentlichen')
    pg.wait_for_function("document.getElementById('zt-entwurf').hidden", timeout=8000)

    assert 'sponsoren.json' in dateien and 'stand.json' in dateien
    neu = json.loads(dateien['sponsoren.json'])
    assert neu['sponsoren']['liste'][0]['name'] == 'Neu Zentral'
    assert len(neu['sponsoren']['liste']) == len(beispiel['sponsoren']['liste'])
    assert json.loads(dateien['stand.json'])['geaendert'] == neu['geaendert']
    assert all(auth == 'Bearer testschluessel' for _, _, auth in anfragen)
    puts = [p for m, p, _ in anfragen if m == 'PUT']
    assert puts == ['/contents/sponsoren.json', '/contents/stand.json']

    # Danach zeigt die Steuerung die veröffentlichte Liste nur noch zum Ansehen
    assert pg.locator('.a-name').first.inner_text().lower() == 'neu zentral'
    assert not pg.locator('.sponsor .entfernen').first.is_visible()


def test_ohne_schreibrecht_kein_bearbeiten(paket, beispiel, seite, zentrale):
    def github(route):
        h = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Content-Type': 'application/json'}
        if route.request.method == 'OPTIONS':
            return route.fulfill(status=204, headers=h)
        route.fulfill(status=200, headers=h, body=json.dumps({'permissions': {'push': False}}))

    pg = steuerung(seite, paket, beispiel)
    pg.context.route(API + '**', github)
    pg.wait_for_function("document.querySelectorAll('.sponsor').length > 0", timeout=8000)
    pg.click('#zt-bearbeiten')
    pg.fill('#zt-token', 'nurlesen')
    pg.click('#zt-anmelden-los')
    pg.wait_for_function("document.getElementById('toast').textContent.includes('nicht ändern')", timeout=8000)
    assert pg.locator('#zt-entwurf').is_hidden()

"""Steuerung im lokalen Modus: als Datei geöffnet, ohne verbundenen Ordner."""
import json

from PIL import Image, ImageDraw

from conftest import adresse, daten_schreiben, sicherung


def oeffnen(seite, paket, beispiel, breite=1440, hoehe=900, **optionen):
    daten_schreiben(paket, beispiel)
    pg = seite(breite, hoehe, **optionen)
    pg.goto(adresse(paket / 'steuerung.html', '?lokal'))
    anzahl = len(beispiel['sponsoren']['liste'])
    pg.wait_for_function(f"document.querySelectorAll('.sponsor').length === {anzahl}", timeout=6000)
    return pg


def logo_datei(pfad):
    """Logo mit viel durchsichtigem Rand, wie es Sponsoren oft schicken."""
    im = Image.new('RGBA', (900, 600), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([250, 220, 420, 380], radius=30, fill=(30, 120, 220, 255))
    d.rectangle([450, 260, 700, 340], fill=(20, 20, 30, 255))
    im.save(pfad)
    return str(pfad)


def test_sponsoren_bearbeiten(paket, beispiel, seite, tmp_path):
    pg = oeffnen(seite, paket, beispiel)
    pg.set_input_files('#sp-dateien', logo_datei(tmp_path / 'nova.png'))
    pg.wait_for_function("document.querySelectorAll('.sponsor').length === 3")
    pg.fill('.sponsor:last-child .f-name', 'Nova Energy')
    pg.fill('.sponsor:last-child .f-text', 'Mit Code PHANTOM 15 % sparen')

    pg.locator('.sponsor:last-child .hoch').click()
    assert pg.locator('.a-name').all_inner_texts()[1].lower() == 'nova energy'

    pg.locator('.sponsor').nth(0).locator('.schalter').click()
    assert pg.inner_text('#sp-zaehler') == '2 von 3 eingeschaltet'

    pg.locator('.sponsor').nth(1).locator('.entfernen').click()
    pg.wait_for_function("document.querySelectorAll('.sponsor').length === 2")
    pg.click('#toast button')
    pg.wait_for_function("document.querySelectorAll('.sponsor').length === 3")

    d = sicherung(pg, lambda d: any(s['name'] == 'Nova Energy' for s in d['sponsoren']['liste']))
    nova = next(s for s in d['sponsoren']['liste'] if s['name'] == 'Nova Energy')
    assert nova['text'] == 'Mit Code PHANTOM 15 % sparen'
    assert nova['logo'].startswith('data:image/')


def test_intervall_zeigt_plan(paket, beispiel, seite):
    pg = oeffnen(seite, paket, beispiel)
    pg.locator('label:has(input[value="intervall"])').click()
    pg.wait_for_function("document.getElementById('sp-plan').textContent.trim() !== ''")
    sicherung(pg, lambda d: d['sponsoren']['modus'] == 'intervall')


def test_facecam_name_wird_gesichert(paket, beispiel, seite):
    pg = oeffnen(seite, paket, beispiel)
    pg.click('#reiter-facecam')
    pg.fill('#fc-name', '@phantomorder')
    sicherung(pg, lambda d: d['facecam']['name'] == '@phantomorder')


def test_download_ohne_ordnerzugriff(paket, beispiel, seite):
    """Firefox und Safari können nicht in den Ordner schreiben: daten.js wird heruntergeladen."""
    pg = seite(1280, 800, accept_downloads=True)
    pg.context.add_init_script('delete window.showDirectoryPicker;')
    daten_schreiben(paket, beispiel)
    pg.goto(adresse(paket / 'steuerung.html', '?lokal'))
    pg.wait_for_function("document.querySelectorAll('.sponsor').length === 2", timeout=6000)
    pg.fill('#sp-ueberschrift', 'Partner')
    pg.wait_for_function("!document.getElementById('hinweis-knopf').hidden && document.getElementById('hinweis-knopf').textContent !== ''")
    with pg.expect_download() as dl:
        pg.click('#hinweis-knopf')
    assert dl.value.suggested_filename == 'daten.js'
    t = open(dl.value.path(), encoding='utf-8').read()
    d = json.loads(t[t.index('{'):t.rindex('}') + 1])
    assert d['sponsoren']['ueberschrift'] == 'Partner'
    assert len(d['sponsoren']['liste']) == 2


def test_schmaler_bildschirm_ohne_querscrollen(paket, beispiel, seite):
    pg = oeffnen(seite, paket, beispiel, breite=400, hoehe=860)
    for reiter in ('sponsoren', 'facecam', 'screens', 'panels', 'einrichtung'):
        pg.click(f'#reiter-{reiter}')
        pg.wait_for_timeout(300)
        breite = pg.evaluate('document.documentElement.scrollWidth')
        assert breite <= 400, f'Reiter {reiter}: Seite ist {breite} px breit'

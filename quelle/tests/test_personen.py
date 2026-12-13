"""Hochkant-Panel mit bis zu drei Personen (Reiter Twitch-Panels der Steuerung)."""
from PIL import Image, ImageDraw

from conftest import adresse, daten_schreiben, sicherung


def person(pfad, farbe, haut, breite=700, hoehe=980):
    """Freigestellter Oberkörper mit durchsichtigem Hintergrund."""
    im = Image.new('RGBA', (breite, hoehe), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([90, 470, breite - 90, hoehe + 80], radius=160, fill=farbe)
    d.ellipse([breite / 2 - 120, 150, breite / 2 + 120, 450], fill=haut)
    d.rectangle([breite / 2 - 55, 400, breite / 2 + 55, 500], fill=haut)
    d.ellipse([breite / 2 - 128, 120, breite / 2 + 128, 300], fill=(40, 28, 20, 255))
    im.save(pfad)
    return str(pfad)


def foto_mit_hintergrund(pfad):
    im = Image.new('RGB', (800, 1000), (60, 90, 130))
    d = ImageDraw.Draw(im)
    for y in range(1000):
        d.line([(0, y), (800, y)], fill=(60 + y // 25, 90, 130 - y // 20))
    d.ellipse([280, 180, 520, 460], fill=(225, 180, 150))
    d.rectangle([180, 500, 620, 1000], fill=(30, 30, 34))
    im.save(pfad, quality=90)
    return str(pfad)


def arten(pg):
    return pg.locator('.p-art').all_inner_texts()


def plaetze(pg):
    return pg.locator('.p-platz').all_inner_texts()


def test_hochkant_panel(paket, beispiel, seite, tmp_path):
    daten_schreiben(paket, beispiel)
    pg = seite(1440, 1000, accept_downloads=True)
    pg.goto(adresse(paket / 'steuerung.html', '?lokal'))
    pg.wait_for_function("document.querySelectorAll('.sponsor').length === 2", timeout=6000)
    pg.click('#reiter-panels')
    pg.wait_for_function("document.querySelectorAll('.person').length === 3")
    assert arten(pg) == ['Platzhalter'] * 3
    pg.wait_for_function("(() => { const c = document.getElementById('panel-leinwand'); return c.width === 640 && c.height === 960; })()")

    farben = [((235, 235, 240, 255), (225, 180, 150, 255)), ((25, 25, 30, 255), (200, 150, 120, 255)),
              ((240, 92, 0, 255), (235, 195, 165, 255))]
    for i, (kleidung, haut) in enumerate(farben):
        pg.set_input_files(f'.person:nth-child({i + 1}) .p-datei', person(tmp_path / f'p{i}.png', kleidung, haut))
        pg.wait_for_function(f"document.querySelectorAll('.p-art')[{i}].textContent === 'Ohne Hintergrund'")
    assert plaetze(pg) == ['vorne in der Mitte', 'hinten links', 'hinten rechts']

    pg.locator('.person').nth(2).locator('.weg').click()
    pg.wait_for_function("document.querySelectorAll('.person').length === 2")
    assert plaetze(pg) == ['links', 'rechts']

    pg.set_input_files('.person:nth-child(2) .p-datei', foto_mit_hintergrund(tmp_path / 'foto.jpg'))
    pg.wait_for_function("document.querySelectorAll('.p-art')[1].textContent === 'Mit Hintergrund'")
    assert plaetze(pg) == ['Streifen 1', 'Streifen 2']

    pg.fill('#ps-titel', 'Line-up')
    d = sicherung(pg, lambda d: d['personen']['titel'] == 'Line-up')
    assert [p['freigestellt'] for p in d['personen']['liste']] == [True, False]
    assert all(p['bild'].startswith('data:image/') for p in d['personen']['liste'])

    with pg.expect_download() as dl:
        pg.click('#ps-speichern')
    assert dl.value.suggested_filename.endswith('-hochkant.png')
    assert Image.open(dl.value.path()).size == (640, 960)

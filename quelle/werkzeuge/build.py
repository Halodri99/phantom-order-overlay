"""Baut den Ordner overlay/ aus quelle/src und quelle/assets.

Aufruf:  python quelle/werkzeuge/build.py
Danach bei geänderten Panels:  python quelle/werkzeuge/panels_rendern.py  (ruft den Build am Ende selbst noch einmal auf)
Die Version steht in quelle/VERSION. Vor jedem Hochladen auf GitHub hochzählen, sonst holen sich die PCs das Update nicht.
"""
import json
import os
import shutil

WURZEL = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(WURZEL, 'quelle', 'src')
ASSETS = os.path.join(WURZEL, 'quelle', 'assets')
AUS = os.path.join(WURZEL, 'overlay')


def lesen(*pfad):
    # Immer UTF-8, auch unter Windows (dort ist sonst cp1252 voreingestellt)
    with open(os.path.join(*pfad), encoding='utf-8') as f:
        return f.read()


VERSION = lesen(WURZEL, 'quelle', 'VERSION').strip()

teile = json.loads(lesen(ASSETS, 'logo_parts.json'))
fontface = lesen(ASSETS, 'fontface.css')
gemeinsam = lesen(SRC, 'gemeinsam.js')
lader = lesen(SRC, 'lader.js')
zentral = lesen(SRC, 'zentral.js')


def vb(box, rand):
    x0, y0, x1, y1 = box
    return f'{x0 - rand:.0f} {y0 - rand:.0f} {x1 - x0 + 2 * rand:.0f} {y1 - y0 + 2 * rand:.0f}'


ERSETZEN = {
    '/*@FONTFACE@*/': fontface,
    '/*@GEMEINSAM@*/': gemeinsam,
    '/*@ZENTRAL@*/': zentral,
    '@@EMBLEM_VIEWBOX@@': vb(teile['emblem_box'], 20),
    '@@WORD_VIEWBOX@@': vb(teile['word_box'], 10),
    '@@EMBLEM_BODY@@': teile['emblem_body'],
    '@@EYE_L@@': teile['eyes'][0],
    '@@EYE_R@@': teile['eyes'][1],
    '@@WORDMARK@@': teile['word'],
    '/*@LOGO_JS@*/': 'var PO_LOGO = ' + json.dumps({
        'koerper': teile['emblem_body'], 'augen': teile['eyes'], 'wort': teile['word'],
        'emblemBox': [round(v, 1) for v in teile['emblem_box']], 'wortBox': [round(v, 1) for v in teile['word_box']],
    }, separators=(',', ':')) + ';',
}


def seite_bauen(html, datei):
    html = html.replace('/*@LADER@*/', lader.replace('@@VERSION@@', VERSION).replace('@@DATEI@@', datei))
    for k, v in ERSETZEN.items():
        html = html.replace(k, v)
    rest = [m for m in ('@@', '/*@') if m in html]
    assert not rest, f'Platzhalter übrig in {datei}: {rest}'
    assert html.rstrip().endswith('</html>'), f'{datei} endet nicht mit </html>'
    with open(os.path.join(AUS, datei), 'w', encoding='utf-8', newline='\n') as f:
        f.write(html)
    print(f'{datei:16} {len(html.encode()):>8} Bytes')


os.makedirs(os.path.join(AUS, 'twitch-panels'), exist_ok=True)
os.makedirs(os.path.join(AUS, 'lizenzen'), exist_ok=True)

for name in ('facecam.html', 'sponsoren.html', 'steuerung.html'):
    seite_bauen(lesen(SRC, name), name)

vorlage = lesen(SRC, 'szene.html')
for datei, szene, titel in (('starting.html', 'start', 'Starting'), ('pause.html', 'pause', 'Pause'), ('offline.html', 'offline', 'Offline')):
    seite_bauen(vorlage.replace('@@SZENE@@', szene).replace('@@SZENE_NAME@@', titel), datei)

shutil.copy(os.path.join(ASSETS, 'Roboto-OFL.txt'), os.path.join(AUS, 'lizenzen', 'Roboto-OFL.txt'))

with open(os.path.join(AUS, 'version.js'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(f"/* Phantom Order Overlay: installierte Version. Wird bei Updates ersetzt. */\nwindow.PO_VERSION = '{VERSION}';\n")

lies = """PHANTOM ORDER – STREAM-OVERLAY
==============================

Was im Ordner liegt
- steuerung.html   Hier verwaltest du Sponsoren, Facecam, Screens und Twitch-Panels.
- facecam.html     Rahmen für deine Kamera. OBS-Browserquelle, Größe wie deine Kamera im Bild (z. B. 640 x 360).
- sponsoren.html   Sponsoren-Einblendung. OBS-Browserquelle, 640 x 200.
- starting.html    Screen vor dem Stream, mit Countdown. OBS-Browserquelle, 1920 x 1080.
- pause.html       Pausen-Screen, mit Countdown. OBS-Browserquelle, 1920 x 1080.
- offline.html     Offline-Screen mit dem nächsten Stream. OBS-Browserquelle, 1920 x 1080.
- twitch-panels    Fertige Panels für deine Twitch-Kanalseite (640 x 200, Twitch zeigt sie mit 320 x 100).
                   Das Hochkant-Panel mit bis zu drei Personen erstellst du in der Steuerung.
- daten.js         Deine Einstellungen, Sponsoren und Fotos. Die Steuerung legt diese Datei an.
                   Sie bleibt immer auf deinem PC und wird von Updates nie angefasst.
- sponsoren-zentral.js  Kopie der zentralen Sponsoren für den Fall, dass das Internet fehlt.
                   Die Steuerung legt sie an. Die Sponsoren im Stream kommen für alle Streamer
                   zentral von GitHub, mit "Jetzt zeigen" blendest du einen sofort ein.

Automatische Updates
Neue Versionen kommen von GitHub (github.com/Halodri99/phantom-order-overlay):
- Jede Seite schaut beim Start nach, ob es eine neuere Fassung gibt, und nimmt dann diese.
- Laufende Overlays in OBS laden sich spätestens nach 20 Minuten selbst neu.
- Ist die Steuerung mit dem Ordner verbunden, legt sie neue Dateien auch in diesen Ordner.
Ohne Internet läuft einfach die Version auf dem PC weiter.

Update von einer älteren Version (einmalig von Hand)
Entpack das ZIP in deinen bisherigen Overlay-Ordner und lass die Dateien ersetzen.
Im ZIP steckt keine daten.js, deine Sponsoren und Einstellungen bleiben also erhalten.
Ab dieser Version kommen alle weiteren Updates von selbst.

Neu einrichten
1. ZIP entpacken und den Ordner an einen festen Platz legen, zum Beispiel unter Dokumente.
2. In OBS für jede Datei oben eine Browserquelle anlegen: "Lokale Datei" anhaken, die Datei wählen
   und die Größe wie oben eintragen. Den Facecam-Rahmen genau über die Kamera legen.
   Für Starting, Pause und Offline am besten je eine eigene Szene.
3. steuerung.html in Chrome oder Edge öffnen und oben auf "Overlay-Ordner verbinden" klicken.
   Ab dann ist jede Änderung nach etwa zwei Sekunden im Stream.

Eine ausführliche Anleitung steht in der Steuerung im Reiter "Einrichtung".

Schrift: Roboto, SIL Open Font License 1.1 (siehe lizenzen/Roboto-OFL.txt).
"""
with open(os.path.join(AUS, 'LIES-MICH.txt'), 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(lies)

# Liste aller Dateien für das Update der Steuerung (daten.js gehört nie dazu)
dateien = []
for wurzel, ordner, namen in os.walk(AUS):
    ordner.sort()
    for n in sorted(namen):
        pfad = os.path.relpath(os.path.join(wurzel, n), AUS).replace(os.sep, '/')
        if pfad in ('daten.js', 'dateien.json', 'sponsoren-zentral.js') or n.startswith('.'):
            continue
        dateien.append(pfad)
with open(os.path.join(AUS, 'dateien.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump({'version': VERSION, 'dateien': dateien}, f, ensure_ascii=False, indent=1)
print(f'Version {VERSION}, {len(dateien)} Dateien in dateien.json')

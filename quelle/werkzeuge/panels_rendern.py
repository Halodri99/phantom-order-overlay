"""Rendert die Standard-Twitch-Panels mit dem Panel-Generator der Steuerung (Playwright nötig).

Aufruf:  python quelle/werkzeuge/panels_rendern.py [pfad-zu-chrome]
Chrome: Argument, sonst Umgebungsvariable PO_CHROME, sonst /usr/bin/google-chrome,
sonst das Chromium von Playwright (einmalig: python -m playwright install chromium).
Danach läuft der Build noch einmal, damit dateien.json die Panels enthält.
"""
import base64
import os
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WURZEL = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
AUS = os.path.join(WURZEL, 'overlay')
CHROME = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('PO_CHROME')
if not CHROME and os.path.exists('/usr/bin/google-chrome'):
    CHROME = '/usr/bin/google-chrome'

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME) if CHROME else p.chromium.launch()
    seite = browser.new_page(viewport={'width': 1280, 'height': 800})
    seite.goto(Path(AUS, 'steuerung.html').resolve().as_uri() + '?lokal')
    seite.wait_for_function('window.PO_PANEL && document.fonts.status === "loaded"')
    panels = seite.evaluate("""async () => {
      const aus = [];
      let i = 1;
      for (const v of PO_PANEL.VORLAGEN) {
        const c = document.createElement('canvas');
        await PO_PANEL.panelZeichnen(c, v);
        aus.push({ name: String(i).padStart(2, '0') + '-' + PO_PANEL.slug(v.titel) + '.png', url: c.toDataURL('image/png') });
        i++;
      }
      return aus;
    }""")
    browser.close()

ziel = os.path.join(AUS, 'twitch-panels')
os.makedirs(ziel, exist_ok=True)
for e in panels:
    with open(os.path.join(ziel, e['name']), 'wb') as f:
        f.write(base64.b64decode(e['url'].split(',')[1]))
print(len(panels), 'Panels geschrieben')
subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), 'build.py')], check=True)

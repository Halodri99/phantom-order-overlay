# Phantom Order – Stream-Overlay

Overlays für OBS (Facecam-Rahmen, Sponsoren-Einblendung, Starting-, Pause- und Offline-Screen), eine Steuerung im Browser und Twitch-Panels für die E-Sport-Organisation Phantom Order (VALORANT, Rainbow Six Siege). Oberfläche und Texte auf Deutsch in der Du-Form.

**Aktuelle Aufgabe:** [`quelle/aufgaben/mehrere-streamer.md`](quelle/aufgaben/mehrere-streamer.md) – mehrere Streamer getrennt voneinander, weiter als lokaler Ordner in OBS. Keine eigene Anwendung, kein Server, keine Datenbank, kein Einbau ins HQ. Vor dem ersten Schritt ganz lesen.

## Aufbau

- `quelle/src/` – Quellen: `facecam.html`, `sponsoren.html`, `szene.html` (Vorlage für `starting`, `pause`, `offline`), `steuerung.html`, `gemeinsam.js` (Daten laden, Augen-Animation), `lader.js` (Auto-Update), `zentral.js` (zentrale Sponsoren).
- `quelle/assets/` – eingebettete Schrift (Roboto schmal, Subset, OFL), Logo-Pfade (`logo_parts.json`), Beispieldaten `daten-beispiel.js`.
- `quelle/werkzeuge/` – `build.py`, `panels_rendern.py`, `make_fonts.py`, `split_logo.py`.
- `quelle/tests/` – Browser-Tests mit pytest und Playwright.
- `quelle/aufgaben/` – Aufgaben mit den Entscheidungen des Nutzers.
- `overlay/` – das gebaute Paket. Nie von Hand ändern, immer über `build.py`.

## Befehle

```
python -m pip install -r quelle/tests/anforderungen.txt   # einmalig
python quelle/werkzeuge/build.py                          # nach jeder Änderung in quelle/
python quelle/werkzeuge/panels_rendern.py                 # nur wenn sich die Twitch-Panels ändern
python -m pytest quelle/tests                             # alle Tests, prüfen das gebaute overlay/
```

Chrome für Tests und Panels: Umgebungsvariable `PO_CHROME`, sonst `/usr/bin/google-chrome`, sonst das Chromium von Playwright (`python -m playwright install chromium`).

## Veröffentlichen

Der Nutzer will nie Dateien herunterladen. Jede Änderung am Overlay kommt deshalb über GitHub auf die PCs:

1. `quelle/VERSION` hochzählen. Ohne höhere Version kommt das Update nirgends an.
2. Bauen und alle Tests laufen lassen.
3. Committen und auf `main` pushen.

Änderungen nur an Doku, Tests oder Werkzeugen brauchen keine neue Version.

## Auto-Update nicht kaputt machen

Installationen ab 3.0.0 laden beim Start `overlay/version.js` von `https://raw.githubusercontent.com/Halodri99/phantom-order-overlay/main/overlay/`. Ist die Version dort höher, holen sie ihre eigene HTML-Datei von dort und ersetzen sich per `document.write`. Laufende Seiten prüfen alle 20 Minuten. Daraus folgt:

- `overlay/` bleibt, wo es ist, ebenso die Dateinamen darin und `overlay/version.js` (`window.PO_VERSION = 'x.y.z';`).
- Jede gebaute Seite enthält `var EIGENE = 'x.y.z'` und endet mit `</html>`, sonst nimmt der Lader sie nicht.
- Seiten-Code läuft in `poStart(...)`. Auf oberster Ebene der Skripte kein `const` oder `let`, nur `var` oder `window.…`: Beim Ersetzen bleibt das Fenster bestehen, doppelte Deklarationen würden abbrechen.
- Die Steuerung schreibt neue Dateien aus `overlay/dateien.json` in den verbundenen Ordner, `version.js` zuletzt.
- Zum Testen ohne Abruf bei GitHub die Seite mit `?lokal` öffnen.

## Im Phantom Order HQ (ab 3.1.0)

- Das HQ (`E:\esport\Phantom-Order-HQ`) liefert die gebauten Seiten unter `/overlay/` aus. Sein Skript `scripts/overlay-import.mjs` zieht Inline-Skripte und -Styles in eigene Dateien (strenge CSP) und setzt `window.PO_HQ = { person }` davor. Deshalb keine `style="…"`-Attribute, keine Inline-Handler und kein `javascript:` in den Seiten.
- Mit `window.PO_HQ`: lader.js ersetzt die Seite nicht und prüft nicht alle 20 Minuten, zentral.js lädt keine `sponsoren-zentral.js`, die Steuerung lädt und speichert über `/api/overlay/<person>` (Leiste `#hq-leiste`), gleicht alle 15 Sekunden ab und schreibt weiter `daten.js` in den verbundenen Ordner.
- Nach Änderungen hier: bauen, testen, im HQ importieren und dort den Selbsttest laufen lassen.

## Zentrale Sponsoren (ab 3.1.0)

Entscheidung des Nutzers vom 14. Dezember 2026: Die Sponsoren-Einblendung wird zentral von Berechtigten geschaltet, alles andere macht jeder Streamer selbst. Weiter ohne Server und ohne Kosten.

- Daten liegen im eigenen öffentlichen Repo `Halodri99/phantom-order-sponsoren`: `sponsoren.json` (`{version, geaendert, sponsoren: {...}}`, Format wie `PO_DATEN.sponsoren`) und `stand.json` (`{geaendert}`). Nur Daten, nie Code.
- `quelle/src/zentral.js` (in `sponsoren.html` und `steuerung.html` eingebaut) lädt per `fetch` als JSON, prüft mit `poZentralPruefen()` (Logos nur `data:image/…`) und fragt `stand.json` jede Minute ab. Offline gilt die Kopie `sponsoren-zentral.js`, die die Steuerung in den Overlay-Ordner schreibt (nie ins Repo, nie in `dateien.json`).
- Zentral sind Liste, Reihenfolge, An/Aus, Modus, Takt, Überschrift. Pro Streamer bleibt nur „Jetzt zeigen“ (`daten.sponsoren.befehl`, verweist auf die zentrale ID). Die eigene Liste in `daten.js` dient nur noch den Panels; ohne zentrale Liste ist sie wie früher auch die Stream-Liste.
- Veröffentlichen: Steuerung schreibt über die GitHub-Contents-API mit einem Fine-grained token des Berechtigten (nur dieses Repo, Contents read/write), gespeichert in IndexedDB (`github-schluessel`). Erst `sponsoren.json`, dann `stand.json`.
- Tests fragen nie das echte Repo ab (`zentral_umstellen` in `conftest.py`), die API wird in `test_zentral.py` abgefangen.

## Daten im lokalen Modus

- `daten.js` (`window.PO_DATEN = {...}`) liegt im Overlay-Ordner auf dem PC. Die Steuerung schreibt sie, Overlays laden sie alle 2 Sekunden neu. Sie kommt nie ins Repo (`.gitignore`).
- Neue Felder immer mit Standardwert in `normalisieren()` der Steuerung, damit ältere Daten weiter funktionieren.

## Gestaltung

- Farben: Verlauf `#F35C00` → `#CC4700` und Schwarz, Schwarz auf Orange wie im Logo.
- 45°-Schrägschnitte aus dem Logo an Platten, Knöpfen und Panels.
- Schrift „PO Condensed“ (Roboto, wdth 75, Gewichte 600 und 800) ist eingebettet. Braucht ein Text neue Zeichen, `make_fonts.py` neu laufen lassen.
- Die Augen des Emblems (`augenGlut`, `blinzeln`) sind die wiederkehrende Bewegung. Weitere Animationen sparsam.
- Texte auf Deutsch in der Du-Form. Fehlermeldungen sagen, was passiert ist und was zu tun ist.

## Sicherheit

- Das Repo ist öffentlich, und alles darin läuft auf allen Stream-PCs. Keine Geheimnisse committen: keine Schlüssel, Tokens oder Zugangsdaten, keine `daten.js` oder Streamer-Dateien mit Sponsoren und Fotos.
- Vor allem, was Geld kostet oder Einstellungen bei GitHub ändert, den Nutzer fragen.

## Mit dem Nutzer

Auf Deutsch antworten. Kurz sagen, was sich für ihn ändert und was er selbst tun muss, zum Beispiel in OBS. Technik nur erklären, wenn er fragt.

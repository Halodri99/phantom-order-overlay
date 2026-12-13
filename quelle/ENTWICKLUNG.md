# Entwicklung

Für Claude Code gilt zusätzlich [`CLAUDE.md`](../CLAUDE.md) im Root. Offene Aufgaben mit den Entscheidungen des Nutzers liegen in `quelle/aufgaben/`.

## Aufbau

- `quelle/src/`: die Seiten (`facecam.html`, `sponsoren.html`, `steuerung.html`, `szene.html` als Vorlage für Starting, Pause und Offline), dazu `gemeinsam.js` (Laden von `daten.js`, Augen-Animation) und `lader.js` (Auto-Update).
- `quelle/assets/`: eingebettete Schrift (Roboto schmal, Subset, OFL), Logo-Pfade (`logo_parts.json`, aus `phantom-order-logo.svg` gelöst), Beispieldaten für Tests.
- `quelle/werkzeuge/`: `build.py`, `panels_rendern.py`, `make_fonts.py`, `split_logo.py`.
- `quelle/tests/`: Browser-Tests (pytest und Playwright) für Overlays, Screens, Steuerung, Hochkant-Panel und Auto-Update.
- `overlay/`: das fertige Paket, so wie es auf den PCs liegt. Wird gebaut, nicht von Hand bearbeitet.

## Bauen und testen

```
python quelle/werkzeuge/build.py                          # schreibt overlay/, inkl. version.js und dateien.json
python quelle/werkzeuge/panels_rendern.py                 # nur wenn sich die Twitch-Panels ändern
python -m pip install -r quelle/tests/anforderungen.txt   # einmalig für die Tests
python -m pytest quelle/tests                             # testet das gebaute overlay/
```

Chrome für Tests und Panels: Umgebungsvariable `PO_CHROME`, sonst `/usr/bin/google-chrome`, sonst das Chromium von Playwright (`python -m playwright install chromium`). Der Auto-Update-Test nutzt einen lokalen Testserver statt GitHub.

## Neue Version veröffentlichen

1. `quelle/VERSION` hochzählen (z. B. 3.0.0 → 3.1.0). Ohne höhere Version holen sich die PCs nichts.
2. Bauen und testen.
3. Committen und auf `main` pushen.

Die PCs merken das Update beim nächsten Start einer Seite oder spätestens nach 20 Minuten. raw.githubusercontent.com puffert bis zu 5 Minuten.

## Regeln für den Code

- Seiten-Code läuft in `poStart(() => { ... })`. Der Lader entscheidet zuerst, ob die Datei vom PC läuft oder ob er die neuere Fassung von GitHub per `document.write` einsetzt.
- Auf oberster Ebene der Skripte kein `const` oder `let`: Beim Ersetzen bleibt das Fenster bestehen, doppelte Deklarationen würden abbrechen. `var` und `window.…` sind in Ordnung.
- Zum Testen ohne GitHub-Abruf die Seite mit `?lokal` öffnen.
- `daten.js` kommt nie ins Repo (`.gitignore`). Neue Felder immer in `normalisieren()` der Steuerung mit Standardwerten versehen, damit ältere `daten.js` weiter funktionieren.
- Texte auf Deutsch in der Du-Form. Fehlermeldungen sagen, was passiert ist und was zu tun ist.

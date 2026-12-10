# Entwicklung

## Aufbau

- `quelle/src/`: die Seiten (`facecam.html`, `sponsoren.html`, `steuerung.html`, `szene.html` als Vorlage für Starting, Pause und Offline), dazu `gemeinsam.js` (Laden von `daten.js`, Augen-Animation) und `lader.js` (Auto-Update).
- `quelle/assets/`: eingebettete Schrift (Roboto schmal, Subset, OFL), Logo-Pfade (`logo_parts.json`, aus `phantom-order-logo.svg` gelöst), Beispieldaten für Tests.
- `quelle/werkzeuge/`: `build.py`, `panels_rendern.py`, `make_fonts.py`, `split_logo.py`.
- `overlay/`: das fertige Paket, so wie es auf den PCs liegt. Wird gebaut, nicht von Hand bearbeitet.

## Bauen

```
python quelle/werkzeuge/build.py            # schreibt overlay/, inkl. version.js und dateien.json
python quelle/werkzeuge/panels_rendern.py   # nur wenn sich die Twitch-Panels ändern (Playwright + Chrome)
```

## Neue Version veröffentlichen

1. `quelle/VERSION` hochzählen (z. B. 3.0.0 → 3.1.0). Ohne höhere Version holen sich die PCs nichts.
2. Bauen.
3. Committen und auf `main` pushen.

Die PCs merken das Update beim nächsten Start einer Seite oder spätestens nach 20 Minuten. raw.githubusercontent.com puffert bis zu 5 Minuten.

## Regeln für den Code

- Seiten-Code läuft in `poStart(() => { ... })`. Der Lader entscheidet zuerst, ob die Datei vom PC läuft oder ob er die neuere Fassung von GitHub per `document.write` einsetzt.
- Auf oberster Ebene der Skripte kein `const` oder `let`: Beim Ersetzen bleibt das Fenster bestehen, doppelte Deklarationen würden abbrechen. `var` und `window.…` sind in Ordnung.
- Zum Testen ohne GitHub-Abruf die Seite mit `?lokal` öffnen.
- `daten.js` kommt nie ins Repo (`.gitignore`). Neue Felder immer in `normalisieren()` der Steuerung mit Standardwerten versehen, damit ältere `daten.js` weiter funktionieren.
- Texte auf Deutsch in der Du-Form. Fehlermeldungen sagen, was passiert ist und was zu tun ist.

# Aufgabe: Mehrere Streamer, getrennt voneinander

Stand 14. Dezember 2026, Ausgangsversion 3.0.0. Übergabe an Claude Code.

**Stand der Umsetzung (14. Dezember 2026):** Der Nutzer hat geklärt: Jeder Streamer streamt an seinem eigenen PC. Der Fehler mit zwei Ordnern ist in 3.0.1 behoben (Schlüssel `daten|<Ordnerpfad>|daten.js` und `ordner|<Ordnerpfad>`, `test_trennung.py` ohne `xfail`). Ein alter `ordner`-Eintrag wird nur übernommen, wenn Ordnername und Stand der `daten.js` passen. Die Streamer-Verwaltung in einem Ordner ist nicht gebaut; offen ist, ob der Nutzer sie trotzdem will.

**Geändert am 14. Dezember 2026:** Für die Sponsoren-Einblendung will der Nutzer doch eine zentrale Steuerung: Berechtigte schalten die Sponsoren für alle, Streamer dürfen nur „Jetzt zeigen“. Panels bleiben pro Streamer. Umgesetzt in 3.1.0 ohne Server über ein eigenes Daten-Repo, siehe „Zentrale Sponsoren“ in `CLAUDE.md`. Für alles andere gilt weiter: keine zentrale Steuerung. Regeln für Code, Build und Veröffentlichung stehen in [`CLAUDE.md`](../../CLAUDE.md).

Diese Fassung ersetzt die vom 13. Dezember (Online-Steuerung mit Supabase und GitHub Pages). Die ist verworfen.

## Was der Nutzer will

- Mehrere Streamer nutzen die Overlays gleichzeitig und getrennt voneinander. Jeder hat:
  - eine eigene Facecam mit Namensschild,
  - eine eigene Sponsoren-Einblendung,
  - eigene Starting-, Pause- und Offline-Screens mit eigenem Countdown,
  - ein eigenes Hochkant-Panel.
- Was ein Streamer ändert, betrifft keinen anderen.
- In der Steuerung lassen sich mehrere Streamer nebeneinander anlegen.
- Neue Versionen kommen wie bisher automatisch. Niemand lädt Dateien herunter.

## Was nicht gebaut wird

Am 14. Dezember 2026 hat der Nutzer entschieden:

- **Keine eigene Anwendung.** Also kein Server, keine Datenbank (kein Supabase), kein GitHub Pages, keine Benutzerkonten und keine Desktop-App. Es entstehen keine laufenden Kosten.
- **Nirgends einbauen, auch nicht ins Phantom Order HQ.** Ob das Overlay später ins HQ wandert, entscheidet der Nutzer noch.
- **Keine zentrale Steuerung über mehrere PCs.**

Das Overlay bleibt ein Ordner mit Dateien, der in OBS läuft und sich von GitHub aktualisiert.

Damit ein späterer Umzug ins HQ leicht bleibt:
- Die Daten jedes Streamers behalten das bisherige Format (`PO_DATEN`).
- Streamer werden über eine feste ID angesprochen.
- Die Seiten laden ihre Daten an genau einer Stelle (`gemeinsam.js`). So lässt sich später eine andere Quelle einsetzen.

## Ausgangslage

Ein Streamer pro Ordner funktioniert schon heute: eigener Ordner, eigene Steuerung, eigene `daten.js`. Streamen alle an getrennten PCs, sind sie bereits unabhängig voneinander.

### Gefundener Fehler, zuerst beheben (erledigt in 3.0.1)

Zwei Overlay-Ordner **auf demselben PC** beeinflussen sich:

- Die Steuerung speichert ihre Sicherung und den gemerkten Ordner in IndexedDB unter festen Schlüsseln. Das sind `daten` und `ordner` in der Datenbank `phantom-order-steuerung`. Alle per `file://` geöffneten Seiten teilen sich diesen Speicher.
- Öffnet man die Steuerung von Ordner B, nachdem in Ordner A etwas geändert wurde, zeigt sie die Daten von A. Weil die Sicherung neuer ist als `daten.js`, gilt sie dort als ungespeicherte Änderung.
- Mit erteiltem Ordner-Zugriff verbindet sich die Steuerung von B außerdem mit dem gemerkten Ordner A.

Nachgestellt ist das in `quelle/tests/test_trennung.py`. Der Test ist dort als erwarteter Fehler markiert (`xfail`, `strict=True`). Nach der Behebung die Markierung entfernen.

**Lösung:**
- Alle Schlüssel in IndexedDB pro Overlay-Ordner führen, etwa aus `location.pathname` ohne Dateinamen.
- Die Sicherung zusätzlich pro Streamer führen.
- Alte Einträge unter `daten` und `ordner` nicht blind übernehmen. Im Zweifel gewinnt die Datei im Ordner.
- Danach den Helfer `SICHERUNG_LESEN` in `quelle/tests/conftest.py` auf die neuen Schlüssel umstellen.

## Lösung: Streamer in einem Ordner

### Erst mit dem Nutzer klären

Streamen mehrere Streamer über **einen** PC (zum Beispiel mehrere Facecams in einer Übertragung), oder jeder an **seinem eigenen** PC?

- **Nur eigene PCs:** Pro PC ein Ordner reicht. Dann den Fehler oben beheben, die Einrichtung pro PC in der Steuerung und im README gut erklären und fragen, ob er die Streamer-Verwaltung trotzdem will, etwa um mehrere Streamer vorzubereiten.
- **Ein PC oder beides:** wie folgt bauen.

### Steuerung

- **Streamer-Auswahl oben:** anlegen, umbenennen, auswählen, entfernen. Entfernen mit Rückgängig wie bei den Sponsoren. Erst danach die Datei wirklich löschen.
- Alle Reiter (Sponsoren, Facecam, Screens, Hochkant-Panel, Sponsor-Panels) gelten nur für den gewählten Streamer. Der gewählte Streamer ist überall sichtbar.
- Der Generator für die 13 Twitch-Panels bleibt gemeinsam.
- **Der erste Streamer ist der bisherige Stand in `daten.js`.** So läuft jede bestehende Einrichtung unverändert weiter. Sein Name ist änderbar.
- **Alles ist getrennt, auch die Sponsoren.** Als Komfort gibt es „Sponsoren von … übernehmen“. Das ist eine einmalige Kopie, danach sind die Listen unabhängig.
- **Speichern** schreibt nur die Datei des gewählten Streamers. „Jetzt zeigen“ und „Intro abspielen“ wirken nur bei ihm.
- **Herunterladen-Weg (Firefox, Safari):** lädt die Datei des gewählten Streamers mit dem richtigen Namen und sagt, wohin sie gehört.
- **Reiter „Einrichtung“:** zeigt pro Streamer die OBS-Adressen mit Kopieren-Knopf und Größe. Facecam wie die Kamera im Bild, Sponsoren 640 × 200, Screens 1920 × 1080.

### Dateien

| Datei | Inhalt |
|---|---|
| `daten.js` | erster Streamer, wie bisher |
| `streamer/<id>.js` | jeder weitere Streamer, `window.PO_DATEN = {...}` im bisherigen Format |
| `streamer/liste.js` | `window.PO_STREAMER = [{id, name}]`: Namen und Reihenfolge |

- `<id>` entsteht aus dem Namen, klein geschrieben, nur `a-z0-9-`, eindeutig.
- Die ID ändert sich beim Umbenennen nicht, sonst brechen die OBS-Adressen.
- `daten.js` und `streamer/` gehören nie ins Repo: `.gitignore` um `overlay/streamer/` ergänzen.
- `dateien.json` und das Update-Schreiben der Steuerung fassen beides nie an.

### Seiten

- `gemeinsam.js` liest `?streamer=<id>`, prüft es gegen `^[a-z0-9-]{1,32}$` und lädt dann `streamer/<id>.js` statt `daten.js`.
- Ohne Parameter gilt `daten.js` wie bisher.
- Fehlt die Datei: Standardwerte zeigen, einen Hinweis in die Konsole schreiben, kein Fehlertext im Bild.
- Der Lader muss mit `?streamer=…` und `?streamer=…&lokal` funktionieren.

### OBS

- Seiten bekommen den Streamer über die Adresse. In OBS heißt das:
  - Browserquelle anlegen, „Lokale Datei“ aus.
  - `file:///…/facecam.html?streamer=<id>` als Adresse einfügen.
  - Die Steuerung kennt ihren eigenen Pfad (`location.href`) und zeigt die fertigen Adressen.
- Mehrere Facecams in einer Szene: je eine Browserquelle mit der Adresse des jeweiligen Streamers.
- **Bevor alles darauf aufbaut, mit dem Nutzer in OBS prüfen:** Lädt eine `file:///`-Adresse mit `?streamer=`, findet sie ihre Datei und aktualisiert sie sich live? Die Tests laufen nur in Chrome.
- **Ausweichlösung, falls das in OBS nicht geht:**
  - Ein Unterordner pro Streamer (`streamer/<id>/`) mit Kopien der Seiten und eigener `daten.js`. In OBS dann „Lokale Datei“ wie bisher.
  - Die Steuerung legt die Kopien an und hält sie bei Updates aktuell.

## Version und Tests

- `quelle/VERSION` hochzählen, Vorschlag 3.1.0. Installationen ab 3.0.0 holen sich das Update selbst.
- Die bestehenden Tests bleiben grün.
- Neue Tests:
  - Änderungen an Streamer A lassen die Datei von Streamer B Byte für Byte unverändert.
  - `facecam.html?streamer=a` und `?streamer=b` zeigen gleichzeitig verschiedene Namen.
  - Einen Streamer zu entfernen lässt die anderen unberührt.
  - Beim Umbenennen bleibt die ID gleich.
  - Seiten ohne Parameter zeigen `daten.js`.
  - Das Auto-Update klappt auch mit `?streamer=`.
- Danach `README.md`, den Text von `LIES-MICH.txt` in `build.py`, `quelle/ENTWICKLUNG.md` und `CLAUDE.md` anpassen und diese Aufgabe als erledigt markieren.

## Fertig, wenn

- Zwei Facecam-Quellen verschiedener Streamer zeigen in einer OBS-Szene ihre eigenen Namen. Eine Änderung bei einem Streamer ist nur bei ihm zu sehen.
- Zwei Overlay-Ordner auf einem PC beeinflussen sich nicht mehr (`test_trennung.py` ohne `xfail`).
- Bestehende Installationen laufen nach dem Update unverändert weiter.
- Es gibt keinen Server, keine Datenbank und keine laufenden Kosten.

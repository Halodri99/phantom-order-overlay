# Phantom Order – Stream-Overlay

Overlays, Screens und Twitch-Panels für die Streams von Phantom Order. Alles läuft als lokale Dateien in OBS und wird über `steuerung.html` bedient. Neue Versionen kommen automatisch aus diesem Repo auf alle PCs.

## Inhalt des Ordners `overlay/`

| Datei | Wofür | Größe der OBS-Browserquelle |
|---|---|---|
| `steuerung.html` | Sponsoren, Facecam, Screens und Twitch-Panels verwalten | wird in Chrome oder Edge geöffnet |
| `facecam.html` | Rahmen für die Kamera | Größe der Kamera im Bild, z. B. 640 × 360 |
| `sponsoren.html` | Sponsoren-Einblendung | 640 × 200 |
| `starting.html` | Screen vor dem Stream mit Countdown | 1920 × 1080 |
| `pause.html` | Pausen-Screen mit Countdown | 1920 × 1080 |
| `offline.html` | Offline-Screen mit dem nächsten Stream | 1920 × 1080 |
| `twitch-panels/` | 13 fertige Panels für die Twitch-Kanalseite | – |

## Auf einem neuen PC einrichten

1. Oben auf **Code → Download ZIP** klicken, entpacken und den Ordner `overlay` an einen festen Platz legen, zum Beispiel unter Dokumente. Umbenennen geht, etwa in `Phantom-Order-Overlay`.
2. In OBS für jede Datei eine Browserquelle anlegen: „Lokale Datei“ anhaken, Datei wählen, Größe wie in der Tabelle.
3. `steuerung.html` in Chrome oder Edge öffnen und oben auf „Overlay-Ordner verbinden“ klicken.

Ab dann kommen alle Updates von selbst.

## So funktionieren die Updates

- Jede Seite liest beim Start `overlay/version.js` aus diesem Repo. Ist die Version höher als ihre eigene, lädt sie ihre neue Fassung von hier und nutzt diese.
- Laufende Overlays schauen alle 20 Minuten nach und laden sich bei einer neuen Version selbst neu.
- Ist die Steuerung mit dem Overlay-Ordner verbunden, schreibt sie neue Dateien zusätzlich in den Ordner (Liste in `overlay/dateien.json`).
- `daten.js` mit Sponsoren, Fotos und Einstellungen liegt nur auf dem jeweiligen PC und kommt nie ins Repo.
- Ohne Internet läuft einfach die Version weiter, die auf dem PC liegt.

**Wichtig:** Was in diesem Repo liegt, läuft auf allen PCs in OBS. Gib Schreibrechte nur Leuten, denen ihr vertraut.

## Entwicklung

Die Quellen liegen in `quelle/`. Wie man baut, testet und eine neue Version veröffentlicht, steht in [`quelle/ENTWICKLUNG.md`](quelle/ENTWICKLUNG.md).

Weiterentwickelt wird mit Claude Code: Es liest [`CLAUDE.md`](CLAUDE.md) beim Start selbst. Die nächste Aufgabe, mehrere Streamer getrennt voneinander, steht in [`quelle/aufgaben/mehrere-streamer.md`](quelle/aufgaben/mehrere-streamer.md).

## Zentrale Sponsoren

Ab Version 3.1.0 laufen die Sponsoren in der Einblendung bei allen Streamern gleich. Liste, Reihenfolge, Takt und An/Aus kommen aus dem eigenen Repo [`Halodri99/phantom-order-sponsoren`](https://github.com/Halodri99/phantom-order-sponsoren). Darin liegen nur Daten (`sponsoren.json`, `stand.json`), kein Code.

- **Streamer** sehen die zentrale Liste in der Steuerung und können mit „Jetzt zeigen“ einen Sponsor sofort in ihrem Stream einblenden. Ändern können sie die Liste nicht. Die Logos für ihre eigenen Twitch-Panels und das Hochkant-Panel pflegen sie weiter selbst („Logos für meine Panels“).
- **Berechtigte** klicken in der Steuerung auf „Zentral bearbeiten“, melden sich einmal mit einem GitHub-Zugangsschlüssel an, ändern die Liste und klicken auf „Für alle veröffentlichen“. Nach ein bis zwei Minuten ist die neue Liste bei allen Streamern.
- Berechtigt ist, wer Schreibrechte am Sponsoren-Repo hat. Das gibt keinen Zugriff auf den Code des Overlays.
- Ohne Internet zeigt die Einblendung den zuletzt geladenen Stand (`sponsoren-zentral.js` im Overlay-Ordner, legt die Steuerung an). Gibt es noch keine zentrale Liste, läuft wie bisher die eigene Liste.

Zugangsschlüssel anlegen (für Berechtigte): Auf GitHub unter Settings → Developer settings → Personal access tokens → Fine-grained tokens einen neuen Schlüssel erstellen. „Repository access“: nur `Halodri99/phantom-order-sponsoren`. „Permissions“: Contents auf „Read and write“. Den Schlüssel nur in die Steuerung einfügen, nirgends sonst ablegen.

## Mehrere Streamer

Jeder Streamer streamt an seinem eigenen PC und hat dort seinen eigenen Overlay-Ordner mit eigener Steuerung und eigener `daten.js`. Facecam, Sponsoren, Screens und Hochkant-Panel sind damit pro Streamer getrennt. Updates kommen auf jedem PC von selbst.

Ab Version 3.0.1 stören sich auch zwei Overlay-Ordner auf demselben PC nicht mehr: Jede Steuerung merkt sich ihre Sicherung und ihren Ordner getrennt. Nach dem Update fragt die Steuerung eventuell einmal neu nach dem Overlay-Ordner.

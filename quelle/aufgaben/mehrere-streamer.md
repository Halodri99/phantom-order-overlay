# Aufgabe: Mehrere Streamer gleichzeitig, online

Stand 14. Dezember 2026, Ausgangsversion 3.0.0. Geschrieben als Übergabe an Claude Code. Regeln für Code, Build und Veröffentlichung stehen in [`CLAUDE.md`](../../CLAUDE.md).

## Was der Nutzer will

Mehrere Streamer sollen gleichzeitig mit der Facecam und allem anderen (Sponsoren-Einblendung, Starting-, Pause- und Offline-Screen, Hochkant-Panel) arbeiten. Der Nutzer will dafür mehrere Facecams und alles andere nebeneinander anlegen können, und er will nie wieder Dateien herunterladen müssen.

## Was schon entschieden ist

Der Nutzer hat am 13. Dezember 2026 gewählt:

- **Online statt lokaler Dateien.** Die Steuerung ist eine Webseite, in OBS kommen nur noch Links. Alle Streamer werden zentral gesteuert, auch wenn jeder an seinem eigenen PC streamt. Gehostet wird über GitHub Pages aus diesem Repo (öffentlich, kostenlos).
- **Eigenes Supabase-Projekt im Pro-Tarif** als Speicher (ab 25 $ im Monat).
  - Dafür bekommt Phantom Order eine **eigene Supabase-Organisation**. Die bestehende Organisation „MediaTimo“ mit den Projekten „Tasks“ und „Kalender“ wird nicht angefasst und **nicht** auf Pro hochgestuft: Dort würde jedes der dann drei Projekte Rechenzeit kosten, zusammen etwa 45 $ im Monat statt 25 $.
  - Die Organisation mit Zahlungsdaten legt der Nutzer selbst an. Zahlungsdaten gibst du nie ein.
- **Umsetzung durch Claude Code.**

## Vorgaben, die du am Anfang kurz bestätigen lässt

Stell sie dem Nutzer in einer kurzen Nachricht vor. Ändert er nichts, gelten sie.

1. **Zugang über geheime Links statt Benutzerkonten.** So braucht es keinen E-Mail-Versand. Es gibt drei Arten:
   - Der Nutzer meldet sich mit einem **Admin-Schlüssel** an.
   - Jeder Streamer kann einen eigenen **Steuer-Link** bekommen.
   - Jeder Streamer bekommt **Lese-Links** für OBS.
2. **Sponsoren sind ein gemeinsamer Pool.** Pro Streamer wird festgelegt, ob alle oder nur bestimmte Sponsoren laufen.
3. **Ein Streamer kann mit seinem Steuer-Link:** Facecam, Screens samt Countdown und sein Hochkant-Panel bearbeiten und „Jetzt zeigen“ auslösen. Sponsoren auswählen oder die Einblendung abschalten kann er nicht. Andere Streamer sieht er nicht.

## Zielbild

### Für den Nutzer

- Die Steuerung liegt unter `https://halodri99.github.io/phantom-order-overlay/overlay/steuerung.html`. Die Startseite `https://halodri99.github.io/phantom-order-overlay/` leitet dorthin weiter. Er meldet sich einmal mit dem Admin-Schlüssel an, der Browser merkt sich das.
- Er legt beliebig viele Streamer an, benennt sie um, sortiert und entfernt sie (mit Rückgängig).
- Jeder Streamer hat eigene Facecam-Einstellungen (Namensschild), eigene Screens mit eigenem Countdown, eine eigene Sponsoren-Einblendung mit Auswahl aus dem Pool und ein eigenes Hochkant-Panel.
- Pro Streamer zeigt die Steuerung die OBS-Links (Facecam, Sponsoren, Starting, Pause, Offline) mit Kopieren-Knopf und empfohlener Größe.
- Mehrere Facecams in einer OBS-Szene: je eine Browserquelle mit dem Link des jeweiligen Streamers.
- Änderungen sind in 1 bis 2 Sekunden in allen laufenden Overlays zu sehen, egal an welchem PC.
- Neue Versionen: Push auf `main`, GitHub Pages veröffentlicht, laufende Quellen laden sich selbst neu. Niemand lädt etwas herunter.

### Bestehende Installationen

PCs mit Version 3.0.0 als lokaler Ordner aktualisieren sich wie gewohnt auf 4.0.0. Sie laufen danach **im lokalen Modus mit ihrer `daten.js` unverändert weiter**, bis die OBS-Quellen auf die neuen Links umgestellt sind. Nichts darf dabei kaputtgehen. Die vorhandenen Tests in `quelle/tests/` sichern genau das ab und müssen grün bleiben.

## Architektur

### Hosting über GitHub Pages

- Pages aus dem Branch `main`, Ordner `/ (root)`. Eine leere `.nojekyll` im Root, damit Jekyll nichts umbaut. `index.html` im Root leitet auf `overlay/steuerung.html` weiter.
- `overlay/` zieht **nicht** um, weil das Auto-Update alter Installationen an diesem Pfad hängt.
- Pages einschalten geht in den Repo-Einstellungen oder mit `gh api -X POST repos/Halodri99/phantom-order-overlay/pages -f "source[branch]=main" -f "source[path]=/"`. Nur nach OK des Nutzers.
- Schlüssel stehen im Hash der Adresse, damit sie nicht an GitHubs Server gehen:
  - OBS-Link: `…/overlay/facecam.html#s=<lese-schluessel>`
  - Steuer-Link: `…/overlay/steuerung.html#k=<steuer-schluessel>`
- Achtung, die Steuerung nutzt den Hash heute für den Reiter (`tabZeigen(location.hash.slice(1))`). Das muss mit `#k=` zusammenpassen, zum Beispiel `#k=…&reiter=screens`.
- Alle Pages-Seiten unter `halodri99.github.io` teilen sich einen Origin und damit `localStorage`. Solange dort nur dieses Projekt liegt, ist der Admin-Schlüssel in `localStorage` in Ordnung. Kommen andere Pages-Projekte dazu, ist eine eigene Domain besser.

### Supabase

- Organisation „Phantom Order“ (Pro, legt der Nutzer an). Projekt `phantom-order-overlay`, Region `eu-central-1` wie seine anderen Projekte. Spend Cap eingeschaltet lassen.
- Zugang für dich: der Supabase-Connector (MCP), falls verbunden, sonst die Supabase-CLI (`npx supabase login`, die Anmeldung macht der Nutzer im Browser). Projekt erst anlegen, wenn der Nutzer die Kosten bestätigt hat.
- Migrationen liegen unter `supabase/migrations/` im Repo.
- Projekt-URL und Publishable Key gehören in `quelle/konfiguration.json`, `build.py` setzt sie in die Seiten ein. Secret- oder Service-Role-Schlüssel nie ins Repo.

#### Datenmodell

Die JSON-Teile haben genau die Form, die die Seiten heute aus `PO_DATEN` lesen. So bleibt der Seiten-Code fast unverändert.

```sql
create schema po;   -- nicht über die API freigegeben
revoke all on schema po from public, anon, authenticated;

create table po.verwaltung (            -- genau eine Zeile
  id int primary key default 1 check (id = 1),
  admin_hash bytea not null,            -- SHA-256 des Admin-Schlüssels
  pool_stand bigint not null default 1  -- steigt bei jeder Änderung am Sponsoren-Pool
);

create table po.sponsor (               -- gemeinsamer Pool
  id uuid primary key default gen_random_uuid(),
  name text not null default '',        -- wie normalisieren(): höchstens 40 Zeichen
  text text not null default '',        -- höchstens 80 Zeichen
  logo text not null default '',        -- Data-URL wie heute, Obergrenze etwa 400 KB
  hintergrund text not null default 'weiss' check (hintergrund in ('weiss', 'schwarz', 'ohne')),
  aktiv boolean not null default true,
  reihenfolge int not null default 0
);

create table po.streamer (
  id uuid primary key default gen_random_uuid(),
  name text not null,                   -- nur in der Steuerung sichtbar
  reihenfolge int not null default 0,
  lese_schluessel text not null unique, -- im Klartext, weil der OBS-Link wieder angezeigt werden muss
  steuer_hash bytea unique,             -- SHA-256 des Steuer-Schlüssels, null = kein Steuer-Link
  kanal text not null unique,           -- zufälliger Name des Realtime-Kanals
  facecam jsonb not null,               -- {name, blinzeln, lauflicht, befehl}
  sponsoren jsonb not null,             -- {aktiv, ueberschrift, modus, sekunden, minuten, anker, befehl, auswahl}
  szenen jsonb not null,                -- {fusszeile, start{titel,text,ziel}, pause{…}, offline{titel,text,naechster}}
  personen jsonb not null,              -- {titel, sponsorleiste, liste[{id,bild,freigestellt,zoom,hoehe}]}
  stand bigint not null default 1,      -- steigt bei jeder Änderung an diesem Streamer
  geaendert timestamptz not null default now()
);
```

- `sponsoren.auswahl` ist entweder `"alle"` oder eine Liste von Sponsor-IDs in der gewünschten Reihenfolge.
- An allen Tabellen RLS einschalten, ohne Policies.
- Obergrenzen per Check oder in den Funktionen: Texte wie in `normalisieren()`, `personen` höchstens etwa 2,5 MB.

#### Zugriff nur über Funktionen

Alle Funktionen liegen in `public`, heißen `po_…` und sind `security definer` mit `set search_path = ''`. Ausführen darf sie `anon`. Hilfsfunktionen liegen in `po` und sind nicht freigegeben. Jede Funktion prüft zuerst den Schlüssel. Bei falschem Schlüssel gibt sie nichts preis und wirft einen allgemeinen Fehler.

Schlüssel bestehen aus 24 Zufallsbytes als base64url (`extensions.gen_random_bytes`). Admin- und Steuer-Schlüssel werden nur als `extensions.digest(…, 'sha256')` gespeichert.

| Funktion | Wer | Zweck |
|---|---|---|
| `po_admin_laden(admin)` | Admin | Pool, alle Streamer mit Lese-Schlüsseln, `pool_stand` |
| `po_sponsor_speichern(admin, sponsor jsonb)` | Admin | Sponsor anlegen oder ändern |
| `po_sponsor_loeschen(admin, id)` | Admin | Sponsor entfernen, auch aus allen `auswahl`-Listen |
| `po_sponsoren_ordnen(admin, ids uuid[])` | Admin | Reihenfolge im Pool |
| `po_streamer_anlegen(admin, name)` | Admin | Streamer mit Standardwerten, Lese-Schlüssel und Kanal |
| `po_streamer_speichern(admin, id, teil, daten jsonb)` | Admin | `teil` ist `name`, `facecam`, `sponsoren`, `szenen` oder `personen` |
| `po_streamer_loeschen(admin, id)`, `po_streamer_ordnen(admin, ids uuid[])` | Admin | |
| `po_steuer_link_erneuern(admin, id)` | Admin | Gibt den neuen Steuer-Schlüssel genau einmal zurück, der alte wird ungültig |
| `po_steuer_link_entfernen(admin, id)` | Admin | |
| `po_lese_link_erneuern(admin, id)` | Admin | Neue OBS-Links, falls ein Link öffentlich geworden ist |
| `po_befehl(admin, ids uuid[], art)` | Admin | „Jetzt zeigen“ oder „Intro abspielen“ für mehrere Streamer, `ids` null = alle |
| `po_admin_schluessel_aendern(admin, neu)` | Admin | |
| `po_selbst_laden(steuer)` | Streamer | Eigener Streamer mit Lese-Links, Pool nur zum Ansehen |
| `po_selbst_speichern(steuer, teil, daten)` | Streamer | Nur `facecam`, `szenen` und `personen` |
| `po_selbst_befehl(steuer, art)` | Streamer | „Jetzt zeigen“ oder „Intro abspielen“ |
| `po_overlay(lese, teil)` | OBS | `teil` ist `facecam`, `sponsoren`, `start`, `pause` oder `offline`. Ergebnis siehe unten |
| `po_overlay_stand(lese)` | OBS | Nur `stand`, `pool_stand` und die Serverzeit, für das Nachfragen im Hintergrund |

`po_overlay` liefert `{kanal, stand, pool_stand, jetzt, daten}`. `daten` hat die Form von `PO_DATEN`, aber nur mit dem nötigen Teil:

- `facecam` liefert `{facecam}`.
- `sponsoren` liefert `{sponsoren}`. Darin ist `liste` schon aufgelöst: die eingeschalteten und ausgewählten Sponsoren aus dem Pool in Reihenfolge, mit Logos.
- `start`, `pause` und `offline` liefern `{szenen}`.

Fotos aus `personen` braucht nur die Steuerung. Overlays bekommen sie nie.

Nach der Migration den Security Advisor laufen lassen und alle Warnungen beheben.

#### Live-Aktualisierung

- Jede schreibende Funktion erhöht `stand` beziehungsweise `pool_stand`. Danach meldet sie die Änderung über Realtime Broadcast aus der Datenbank:
  ```sql
  realtime.send(jsonb_build_object('stand', …), 'geaendert', 'po-' || kanal, false)
  ```
  Änderungen am Pool gehen an die Kanäle aller Streamer. Prüf im echten Projekt, dass öffentliche Broadcasts aus der Datenbank ankommen.
- Falls nicht: eine Tabelle `public.po_meldung(kanal text primary key, stand bigint)` mit Postgres Changes. RLS erlaubt `anon` dort nur das Lesen, die Tabelle enthält nur Kanalnamen und Zähler.
- Overlays abonnieren ihren Kanal und laden bei `geaendert` neu (entprellt). Zusätzlich fragen sie alle 60 Sekunden `po_overlay_stand` ab, als Sicherheitsnetz und nach einem Verbindungsabbruch.

#### Uhrzeit

Heute vergleichen die Overlays Befehle und Countdowns mit der Uhr des eigenen PCs. Ein Beispiel ist `jetzt - befehl.zeit < dauer` in `sponsoren.html`. Laufen Steuerung und Overlay auf verschiedenen PCs, kann ein paar Sekunden Abweichung „Jetzt zeigen“ verschlucken. Deshalb:

- Befehle bekommen ihre Zeit vom Server.
- `po_overlay` und `po_overlay_stand` liefern die Serverzeit `jetzt`. Steuerung und Overlays rechnen damit einen Versatz aus und nutzen `Date.now() + versatz` für Befehle, Countdowns (`ziel`) und den Sponsoren-Takt (`anker`).

### Frontend

#### `gemeinsam.js`

- **Modus wählen:** Mit `#s=` im Hash läuft die Seite online. Mit `?vorschau` läuft sie wie heute über postMessage. Sonst läuft sie lokal wie heute über `daten.js`.
- **Online:**
  - Die Seite meldet ihren Teil, ruft `po_overlay` auf und gibt `daten` an denselben Rückruf wie bisher.
  - Den letzten Stand in `localStorage` unter `po-cache:<lese>:<teil>` sichern und beim Start sofort zeigen. So läuft das Overlay weiter, wenn Supabase kurz nicht erreichbar ist. `localStorage` in `try/catch`.
  - Bei ungültigem Link: in der Konsole einen klaren Hinweis ausgeben, im Bild neutral bleiben (Standardwerte, kein Fehlertext im Stream).
- Für Tests sollte sich der Abfrage-Takt per Parameter verkürzen lassen.
- Für Supabase entweder `supabase-js` in fester Version nach `overlay/vendor/` legen (MIT-Lizenz nach `overlay/lizenzen/`) und nur im Online-Modus laden, oder REST per `fetch` und einen kleinen Realtime-Client selbst schreiben. Zur Laufzeit keine CDNs.

#### `lader.js`

- Von GitHub Pages ausgeliefert (`https:`) entfällt das Ersetzen über raw.githubusercontent.com.
- Stattdessen alle 20 Minuten `version.js?t=…` vom eigenen Server prüfen. Bei neuer Version die Seite mit `location.replace(pfad + '?v=' + neu + location.hash)` neu laden. Pages puffert sonst bis zu 10 Minuten.
- Lokal (`file:` und OBS `http://absolute/`) bleibt alles wie in 3.0.0.

#### Steuerung

- **Speichern:** Hinter einer Schnittstelle mit zwei Arten.
  - Die bisherige Ordner-Logik bleibt für den lokalen Modus.
  - Neu ist das Online-Speichern: geänderte Teile per Funktion, entprellt etwa 600 ms.
  - Status „Gespeichert“, „Speichert …“ oder „Keine Verbindung, wird nachgeholt“.
- **Anmelden:** Admin-Schlüssel einfügen, Abmelden-Knopf. Oder Steuer-Link `#k=`. Ein falscher Schlüssel bekommt eine klare Meldung, was zu tun ist.
- **Neuer Reiter „Streamer“:**
  - Liste mit Anlegen, Umbenennen, Sortieren und Entfernen mit Rückgängig.
  - Pro Streamer die OBS-Links mit Größe und Kopieren-Knopf, „Steuer-Link erstellen“ oder „erneuern“ und „OBS-Links erneuern“ (alte Links werden ungültig, das klar sagen).
  - Der gewählte Streamer ist in allen Reitern oben sichtbar und umschaltbar.
- **Sponsoren:**
  - Den Pool wie bisher bearbeiten, mit dem Hinweis, dass er für alle gilt.
  - Für den gewählten Streamer: Einblendung (an/aus, Modus, Dauer, Überschrift) und Auswahl „Alle“ oder einzelne Sponsoren.
  - „Jetzt zeigen“ für diesen Streamer und „Bei allen zeigen“.
- **Facecam, Screens, Hochkant-Panel:** gelten für den gewählten Streamer. Der Generator für die Twitch-Panels bleibt gemeinsam.
- **„Lokale Daten übernehmen“:** `daten.js` per Dateiauswahl lesen, mit dem vorhandenen `datenAusText()` und `normalisieren()`.
  - Die Sponsoren kommen in den Pool, doppelte (gleicher Name und gleiches Logo) werden übersprungen.
  - Facecam, Screens, Personen und Einblendung werden ein neuer Streamer.
- **Vorschau-Bühne:** wie bisher, mit den Daten des gewählten Streamers.
- Auf schmalen Bildschirmen benutzbar, ohne waagrechtes Scrollen.
- **Lokal als Datei geöffnet:** alles wie 3.0.0, dazu ein Hinweis auf die Online-Steuerung mit Link.
- **Reiter „Einrichtung“:** erklärt die OBS-Einrichtung mit Links. Browserquelle anlegen, „Lokale Datei“ aus, Link einfügen. Größen: Facecam wie die Kamera im Bild, Sponsoren 640 × 200, Screens 1920 × 1080.

## Ablauf

1. Vorgaben bestätigen lassen.
2. Supabase klären: Organisation im Pro-Tarif angelegt? Wie bekommst du Zugang? Projekt anlegen, nachdem der Nutzer die Kosten bestätigt hat.
3. Migration schreiben und anwenden, Advisor prüfen. Die Rechte per HTTP gegen das Projekt testen:
   - Falscher Schlüssel bekommt nichts.
   - Ein Steuer-Link kann einen fremden Streamer weder lesen noch ändern.
   - Ein Lese-Link kann nichts ändern.
   - Die Größenlimits greifen.
4. Admin-Schlüssel erzeugen und dem Nutzer einmal zeigen. Nicht ins Repo, nicht in Logs. Sag ihm, dass er ihn wie ein Passwort aufbewahrt.
5. Frontend umbauen.
   - Die bestehenden Tests bleiben grün.
   - Neue Tests für den Online-Modus laufen gegen einen kleinen Python-Testserver, der die `po_…`-Funktionen nachbildet. Realtime fehlt dort, also läuft der Test über das Nachfragen.
   - Dazu ein kurzer Durchlauf gegen das echte Projekt mit einem Test-Streamer, der danach wieder gelöscht wird.
6. GitHub Pages einschalten (nach OK). `quelle/VERSION` auf 4.0.0, bauen, Tests, pushen. Prüfen, dass die Pages-Adresse lädt und alte lokale Installationen ohne Fehler auf 4.0.0 wechseln.
7. Mit dem Nutzer durchgehen: anmelden, alte `daten.js` übernehmen, Streamer anlegen, Links in OBS eintragen.
8. `README.md`, den Text von `LIES-MICH.txt` in `build.py`, `quelle/ENTWICKLUNG.md` und `CLAUDE.md` aktualisieren. Diese Aufgabe als erledigt markieren.

## Fertig, wenn

- Zwei Facecam-Quellen mit den Links von zwei Streamern zeigen in einer Szene verschiedene Namen.
- Eine Änderung in der Steuerung ist in höchstens 3 Sekunden in den laufenden Overlays zu sehen.
- Ändert sich ein Sponsor im Pool, aktualisieren sich die Einblendungen aller Streamer, die ihn zeigen.
- Die Countdowns der Streamer laufen unabhängig voneinander. „Jetzt zeigen“ klappt auch, wenn die Uhr des Overlay-PCs 30 Sekunden falsch geht.
- Die Zugriffsrechte halten:
  - Ein Steuer-Link sieht und ändert nur den eigenen Streamer.
  - Ein Lese-Link ändert nichts.
  - Falsche Schlüssel bekommen nichts.
- Ist Supabase nicht erreichbar, zeigen die Overlays den letzten bekannten Stand.
- Alte lokale Installationen laufen nach dem Update unverändert weiter (`quelle/tests/`).
- Keine Geheimnisse im Repo. Der Security Advisor meldet keine Warnungen.
- Alle Texte auf Deutsch in der Du-Form, die Gestaltung wie in `CLAUDE.md`.

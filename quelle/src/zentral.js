/* Phantom Order: Zentrale Sponsoren.
   Die Sponsoren-Einblendung kommt für alle Streamer aus einem eigenen GitHub-Repo (nur Daten, kein Code).
   Ändern können sie nur Leute mit Schreibrechten an diesem Repo, über die Steuerung.
   - stand.json      {"geaendert": <ms>}: klein, wird jede Minute abgefragt
   - sponsoren.json  {"version": 1, "geaendert": <ms>, "sponsoren": {...}}: nur geholt, wenn sich der Stand ändert
   Die Steuerung legt eine Kopie als sponsoren-zentral.js in den Overlay-Ordner, damit es auch offline läuft.
   Daten werden als JSON gelesen und geprüft, nie als Code ausgeführt (bis auf die lokale Kopie, die die
   Steuerung selbst aus geprüften Daten schreibt). */
var PO_ZENTRAL_QUELLE = {
  repo: 'Halodri99/phantom-order-sponsoren',
  zweig: 'main',
  roh: 'https://raw.githubusercontent.com/Halodri99/phantom-order-sponsoren/main/',
  api: 'https://api.github.com/repos/Halodri99/phantom-order-sponsoren',
  datei: 'sponsoren.json',
  stand: 'stand.json',
  kopie: 'sponsoren-zentral.js'
};

/* Prüft zentrale Daten und gibt eine bereinigte Fassung zurück, sonst null. */
function poZentralPruefen(d) {
  if (!d || typeof d !== 'object' || !d.sponsoren || typeof d.sponsoren !== 'object') return null;
  var sp = d.sponsoren;
  var zahl = function (v, a, b, std) { v = Math.round(Number(v)); return isFinite(v) ? Math.min(b, Math.max(a, v)) : std; };
  var liste = (Array.isArray(sp.liste) ? sp.liste : []).filter(function (x) { return x && typeof x === 'object' && x.id; }).slice(0, 50).map(function (x) {
    return {
      id: String(x.id).slice(0, 40),
      name: String(x.name || '').slice(0, 40),
      text: String(x.text || '').slice(0, 80),
      logo: typeof x.logo === 'string' && /^data:image\/(png|jpeg|webp|gif|svg\+xml)[;,]/.test(x.logo) ? x.logo : '',
      hintergrund: ['weiss', 'schwarz', 'ohne'].indexOf(x.hintergrund) >= 0 ? x.hintergrund : 'weiss',
      aktiv: x.aktiv !== false
    };
  });
  return {
    version: 1,
    geaendert: Number(d.geaendert) || 0,
    sponsoren: {
      aktiv: sp.aktiv !== false,
      ueberschrift: String(sp.ueberschrift == null ? 'Sponsoren' : sp.ueberschrift).slice(0, 24),
      modus: sp.modus === 'intervall' ? 'intervall' : 'dauerhaft',
      sekunden: zahl(sp.sekunden, 3, 120, 8),
      minuten: zahl(sp.minuten, 1, 240, 10),
      anker: Number(sp.anker) || 0,
      befehl: null,
      liste: liste
    }
  };
}

/* Holt die zentralen Sponsoren und ruft rueckruf(daten, vonGithub) bei jeder neuen Fassung auf.
   Erst die lokale Kopie, dann GitHub. Sobald GitHub einmal geantwortet hat, zählt nur noch GitHub. */
function poZentralBeobachten(rueckruf, opt) {
  opt = opt || {};
  var Q = PO_ZENTRAL_QUELLE;
  var vonGithub = false;
  var letzterStand = -1;
  var letzteKopie = -1;

  function melden(d, github) {
    d = poZentralPruefen(d);
    if (!d) return;
    try { rueckruf(d, github); } catch (e) { console.error(e); }
  }

  function kopieLaden() {
    if (vonGithub) return;
    var s = document.createElement('script');
    s.src = Q.kopie + '?t=' + Date.now();
    s.onload = function () {
      s.remove();
      var d = window.PO_ZENTRAL;
      if (!vonGithub && d && Number(d.geaendert) !== letzteKopie) { letzteKopie = Number(d.geaendert); melden(d, false); }
    };
    s.onerror = function () { s.remove(); };
    document.head.appendChild(s);
  }

  function json(pfad) {
    var ctrl = typeof AbortController === 'function' ? new AbortController() : null;
    var uhr = setTimeout(function () { if (ctrl) ctrl.abort(); }, 15000);
    return fetch(Q.roh + pfad + '?t=' + Date.now(), { cache: 'no-store', signal: ctrl ? ctrl.signal : undefined })
      .then(function (r) { clearTimeout(uhr); if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); },
        function (e) { clearTimeout(uhr); throw e; });
  }

  function githubPruefen() {
    if (typeof fetch !== 'function') return;
    json(Q.stand).then(function (s) {
      var stand = Number(s && s.geaendert) || 0;
      if (!stand || stand === letzterStand) return;
      return json(Q.datei).then(function (d) {
        // GitHub liefert die beiden Dateien getrennt aus. Ist sponsoren.json noch älter als der Stand,
        // beim nächsten Mal noch einmal versuchen.
        if (!d || (Number(d.geaendert) || 0) < stand) return;
        letzterStand = stand;
        vonGithub = true;
        melden(d, true);
      });
    }).catch(function () { /* offline oder noch nicht eingerichtet: lokale Kopie gilt */ });
  }

  // Im HQ gibt es keine Kopie neben der Seite; dort zählt nur GitHub.
  if (opt.kopie !== false && !window.PO_HQ) { kopieLaden(); setInterval(kopieLaden, 30000); }
  githubPruefen();
  setInterval(githubPruefen, opt.takt || 60000);
  return { jetzt: githubPruefen };
}

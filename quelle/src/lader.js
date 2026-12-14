/* Phantom Order: Jede Seite schaut beim Start auf GitHub nach einer neueren Fassung von sich selbst.
   Gibt es eine, ersetzt sie sich damit. Ohne Internet oder bei Fehlern läuft einfach die Datei vom PC. */
(function () {
  var EIGENE = '@@VERSION@@';
  var DATEI = '@@DATEI@@';
  var QUELLE = 'https://raw.githubusercontent.com/Halodri99/phantom-order-overlay/main/overlay/';
  var warteschlange = [];
  var stand = 'pruefe';

  function neuer(a, b) {
    var x = String(a).split('.'), y = String(b).split('.');
    for (var i = 0; i < 3; i++) {
      var p = parseInt(x[i], 10) || 0, q = parseInt(y[i], 10) || 0;
      if (p !== q) return p > q;
    }
    return false;
  }

  function versionAusText(t) {
    var m = /PO_VERSION\s*=\s*'([0-9.]+)'/.exec(t || '');
    return m ? m[1] : null;
  }

  function holen(pfad, ms) {
    var ctrl = typeof AbortController === 'function' ? new AbortController() : null;
    var uhr = setTimeout(function () { if (ctrl) ctrl.abort(); }, ms);
    return fetch(QUELLE + pfad + '?t=' + Date.now(), { cache: 'no-store', signal: ctrl ? ctrl.signal : undefined })
      .then(function (r) { clearTimeout(uhr); if (!r.ok) throw new Error('HTTP ' + r.status); return r.text(); },
        function (e) { clearTimeout(uhr); throw e; });
  }

  function regelmaessigPruefen() {
    setInterval(function () {
      holen('version.js', 8000).then(function (t) {
        var v = versionAusText(t);
        if (!v || !neuer(v, EIGENE)) return;
        if (typeof window.poNeueVersion === 'function') window.poNeueVersion(v);
        else location.reload();
      }).catch(function () {});
    }, 20 * 60 * 1000);
  }

  function starten() {
    if (stand !== 'pruefe') return;
    stand = 'lokal';
    var w = warteschlange;
    warteschlange = [];
    for (var i = 0; i < w.length; i++) {
      try { w[i](); } catch (e) { console.error(e); }
    }
    // Im HQ kommen neue Fassungen mit dem HQ-Update; ein Neuladen brächte nichts.
    if (!window.PO_HQ) regelmaessigPruefen();
  }

  function ersetzen(html) {
    stand = 'ersetzt';
    window.PO_VON_GITHUB = true;
    var los = function () { document.open(); document.write(html); document.close(); };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', los);
    else los();
  }

  window.PO_SEITE = { version: EIGENE, datei: DATEI, quelle: QUELLE, neuer: neuer, versionAusText: versionAusText, holen: holen };
  window.poStart = function (fn) {
    if (stand === 'lokal') fn();
    else if (stand === 'pruefe') warteschlange.push(fn);
  };

  // Im Phantom Order HQ liefert der HQ-Server die Seiten aus (ohne Inline-Skripte); dort nie selbst ersetzen.
  if (window.PO_VON_GITHUB || window.PO_HQ || /[?&]lokal(=|&|$)/.test(location.search) || typeof fetch !== 'function') {
    starten();
    return;
  }

  holen('version.js', 4000)
    .then(function (t) {
      var v = versionAusText(t);
      if (!v || !neuer(v, EIGENE)) { starten(); return; }
      return holen(DATEI, 10000).then(function (html) {
        var m = /var EIGENE = '([0-9.]+)'/.exec(html);
        if (m && neuer(m[1], EIGENE) && /<\/html>\s*$/i.test(html)) ersetzen(html);
        else starten();
      });
    })
    .catch(function () { starten(); });
})();

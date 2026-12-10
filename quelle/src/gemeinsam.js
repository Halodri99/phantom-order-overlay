/* Laedt daten.js aus dem Overlay-Ordner (alle 2 Sekunden) oder bekommt die Daten in der Vorschau von der Steuerung. */
var PO = (() => {
  const vorschau = new URLSearchParams(location.search).has('vorschau');
  let letzter = '';
  let rueckruf = null;
  let mitZeitstempel = true;
  let fehler = 0;

  function anwenden(d) {
    if (!d || typeof d !== 'object') return;
    let text;
    try { text = JSON.stringify(d); } catch (e) { return; }
    if (text === letzter) return;
    letzter = text;
    try { rueckruf(d); } catch (e) { console.error(e); }
  }

  function laden() {
    const s = document.createElement('script');
    s.src = 'daten.js' + (mitZeitstempel ? '?t=' + Date.now() : '');
    s.onload = () => { s.remove(); fehler = 0; anwenden(window.PO_DATEN); };
    s.onerror = () => {
      s.remove();
      fehler += 1;
      if (fehler >= 2) { mitZeitstempel = !mitZeitstempel; fehler = 0; }
    };
    document.head.appendChild(s);
  }

  return {
    vorschau,
    start(fn) {
      rueckruf = fn;
      if (vorschau) {
        addEventListener('message', (e) => {
          if (e.source !== parent || !e.data) return;
          if (e.data.typ === 'po-daten') anwenden(e.data.daten);
          else if (e.data.typ === 'po-intro' && typeof PO.onIntro === 'function') PO.onIntro();
        });
        parent.postMessage({ typ: 'po-bereit' }, '*');
      } else {
        laden();
        setInterval(laden, 2000);
      }
    }
  };
})();

/* Augen des Emblems: kurz aufleuchten und blinzeln */
function augenGlut(augen, glut, verzoegerung = 0, farbe = '#000') {
  const t = { duration: 950, delay: verzoegerung, easing: 'ease-out' };
  for (const a of augen) a.animate([{ fill: farbe }, { fill: '#FFF3E6', offset: 0.22 }, { fill: '#FFF3E6', offset: 0.5 }, { fill: farbe }], t);
  for (const g of glut) g.animate([{ opacity: 0 }, { opacity: 1, offset: 0.22 }, { opacity: 0.85, offset: 0.5 }, { opacity: 0 }], t);
}

function blinzeln(teile, doppelt) {
  const kf = [{ transform: 'scaleY(1)' }, { transform: 'scaleY(0.1)', offset: 0.45 }, { transform: 'scaleY(1)' }];
  for (const a of teile) {
    a.animate(kf, { duration: 170, easing: 'ease-in-out' });
    if (doppelt) a.animate(kf, { duration: 170, delay: 280, easing: 'ease-in-out' });
  }
}

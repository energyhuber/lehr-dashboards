// Vom Kraftwerk zum Verbraucher: Strom läuft durch die Spannungsebenen, ein markiertes Paket zeigt Spannung und Strom.
// Erwartet globales Objekt W mit Beschriftungen L.
(function () {
  const cv = document.getElementById('nv'), ctx = cv.getContext('2d'), bar = document.getElementById('nbar');
  let BW = 900, BH = 330;
  function resize() { const d = window.devicePixelRatio || 1; BW = Math.max(320, cv.clientWidth); BH = cv.clientHeight;
    cv.width = BW * d; cv.height = BH * d; ctx.setTransform(d, 0, 0, d, 0, 0); }
  window.addEventListener('resize', resize); resize();
  const L = W.L;
  let modus = 'frueher', t0 = performance.now(), pause = false, tp = 0;
  function knopf(txt, fn) { const b = document.createElement('button'); b.textContent = txt; b.onclick = () => fn(b); bar.appendChild(b); return b; }
  const mk = {};
  [['frueher', L.frueher], ['mittag', L.mittag], ['abend', L.abend]].forEach(([k, txt]) => {
    mk[k] = knopf(txt, () => { modus = k; t0 = performance.now(); mark(); });
  });
  knopf('⏯ ' + L.pause, () => { pause = !pause; if (pause) tp = performance.now(); else t0 += performance.now() - tp; });
  function mark() { Object.entries(mk).forEach(([k, b]) => b.classList.toggle('on', k === modus)); }
  mark();

  // Abschnitte: x-Anteile, Ebene, Spannung (kV), Farbe, Linienbreite
  const SEG = [
    { a: 0.10, b: 0.17, name: L.gen, kv: 21, farbe: '#7f8c8d', br: 5 },
    { a: 0.17, b: 0.41, name: L.hoes, kv: 380, farbe: '#c0392b', br: 7 },
    { a: 0.41, b: 0.59, name: L.hs, kv: 110, farbe: '#e67e22', br: 6 },
    { a: 0.59, b: 0.77, name: L.ms, kv: 20, farbe: '#2e86c1', br: 4.5 },
    { a: 0.77, b: 0.975, name: L.ns, kv: 0.4, farbe: '#27ae60', br: 3.5 },
  ];
  const STAT = [[0.17, L.trafo1], [0.41, L.uw1], [0.59, L.uw2], [0.77, L.ons]];
  const fmt = (v, nk = 0) => v.toLocaleString(L.locale, { minimumFractionDigits: nk, maximumFractionDigits: nk });

  function richtung(i) {          // +1 = zum Verbraucher, -1 = Rückspeisung, 0.3 = schwach
    if (modus === 'mittag') return i >= 3 ? -1 : (i === 0 ? 0.25 : 0.6);
    return 1;
  }

  function mast(x, yl, h) {
    ctx.strokeStyle = '#34495e'; ctx.lineWidth = 1.6; ctx.beginPath();
    ctx.moveTo(x - h * 0.22, yl + h); ctx.lineTo(x, yl - 4); ctx.lineTo(x + h * 0.22, yl + h);
    ctx.moveTo(x - h * 0.3, yl + 2); ctx.lineTo(x + h * 0.3, yl + 2);
    ctx.moveTo(x - h * 0.15, yl + h * 0.4); ctx.lineTo(x + h * 0.15, yl + h * 0.4);
    ctx.moveTo(x - h * 0.13, yl + h * 0.4); ctx.lineTo(x + h * 0.2, yl + h); ctx.moveTo(x + h * 0.13, yl + h * 0.4); ctx.lineTo(x - h * 0.2, yl + h);
    ctx.stroke();
  }
  function haus(x, yb, s, pv, sonne) {
    ctx.fillStyle = '#fdebd0'; ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 1.3;
    ctx.fillRect(x - s / 2, yb - s * 0.7, s, s * 0.7); ctx.strokeRect(x - s / 2, yb - s * 0.7, s, s * 0.7);
    ctx.fillStyle = '#c0392b'; ctx.beginPath(); ctx.moveTo(x - s / 2 - 4, yb - s * 0.7); ctx.lineTo(x, yb - s * 1.15); ctx.lineTo(x + s / 2 + 4, yb - s * 0.7); ctx.fill();
    if (pv) { ctx.fillStyle = sonne ? '#1f4e79' : '#34495e'; ctx.beginPath(); ctx.moveTo(x + 2, yb - s * 1.08); ctx.lineTo(x + s / 2 + 1, yb - s * 0.76);
      ctx.lineTo(x + s / 2 - 5, yb - s * 0.72); ctx.lineTo(x + 1, yb - s * 0.98); ctx.fill(); }
    ctx.fillStyle = '#f9e79f'; ctx.fillRect(x - s / 4, yb - s * 0.45, s / 5, s / 5);
  }
  function windrad(x, yb, h, phase) {
    ctx.strokeStyle = '#7f8c8d'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(x, yb); ctx.lineTo(x, yb - h); ctx.stroke();
    ctx.lineWidth = 2.5; ctx.strokeStyle = '#95a5a6';
    for (let k = 0; k < 3; k++) { const a = phase + k * 2 * Math.PI / 3; ctx.beginPath(); ctx.moveTo(x, yb - h);
      ctx.lineTo(x + Math.cos(a) * h * 0.45, yb - h + Math.sin(a) * h * 0.45); ctx.stroke(); }
    ctx.fillStyle = '#2c3e50'; ctx.beginPath(); ctx.arc(x, yb - h, 3, 0, 7); ctx.fill();
  }
  function trafo(x, y) {
    ctx.lineWidth = 2.2; ctx.strokeStyle = '#2c3e50'; ctx.fillStyle = 'rgba(255,255,255,.9)';
    ctx.beginPath(); ctx.arc(x - 7, y, 12, 0, 7); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.arc(x + 7, y, 12, 0, 7); ctx.stroke();
  }

  function frame(now) {
    const zeit = (pause ? tp : now) - t0, ts = zeit / 1000;
    ctx.clearRect(0, 0, BW, BH);
    const yl = BH * 0.52, X = f => f * BW;
    const mittag = modus === 'mittag';
    // Himmel
    ctx.fillStyle = modus === 'abend' ? '#eaf0f8' : '#fbfcfd'; ctx.fillRect(0, 0, BW, BH);
    if (mittag) { ctx.fillStyle = '#f7dc6f'; ctx.beginPath(); ctx.arc(X(0.88), 40, 16, 0, 7); ctx.fill(); }
    if (modus === 'abend') { ctx.fillStyle = '#d5dbdb'; ctx.beginPath(); ctx.arc(X(0.88), 40, 13, 0, 7); ctx.fill();
      ctx.fillStyle = '#eaf0f8'; ctx.beginPath(); ctx.arc(X(0.88) + 6, 36, 12, 0, 7); ctx.fill(); }
    // Boden
    ctx.fillStyle = '#eafaf1'; ctx.fillRect(0, yl + 62, BW, BH - yl - 62);
    // Kraftwerk
    const kx = X(0.055);
    ctx.fillStyle = '#bdc3c7'; ctx.fillRect(kx - 30, yl - 25, 48, 50); ctx.fillStyle = '#95a5a6'; ctx.fillRect(kx + 6, yl - 70, 10, 45);
    const qualm = mittag ? 0.25 : 0.7;
    for (let k = 0; k < 3; k++) { const ph = (ts * 0.6 + k / 3) % 1; ctx.fillStyle = `rgba(149,165,166,${qualm * (1 - ph)})`;
      ctx.beginPath(); ctx.arc(kx + 11 + ph * 12, yl - 74 - ph * 40, 6 + ph * 10, 0, 7); ctx.fill(); }
    // Generator (dreht)
    const gx = kx - 8, gy = yl + 2;
    ctx.fillStyle = '#fff'; ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(gx, gy, 14, 0, 7); ctx.fill(); ctx.stroke();
    const wg = ts * (mittag ? 4 : 8);
    ctx.lineWidth = 3; ctx.strokeStyle = '#c0392b'; ctx.beginPath(); ctx.moveTo(gx + Math.cos(wg) * 10, gy + Math.sin(wg) * 10); ctx.lineTo(gx, gy); ctx.stroke();
    ctx.strokeStyle = '#2e86c1'; ctx.beginPath(); ctx.moveTo(gx - Math.cos(wg) * 10, gy - Math.sin(wg) * 10); ctx.lineTo(gx, gy); ctx.stroke();
    ctx.fillStyle = '#2c3e50'; ctx.font = 'bold 12px sans-serif'; ctx.textAlign = 'center';
    ctx.fillText(L.kw, kx - 6, yl - 82);
    // Masten
    [0.23, 0.29, 0.35].forEach(f => mast(X(f), yl, 58));
    [0.47, 0.53].forEach(f => mast(X(f), yl, 42));
    [0.64, 0.68, 0.72].forEach(f => { ctx.strokeStyle = '#6e4b2a'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(X(f), yl); ctx.lineTo(X(f), yl + 52); ctx.stroke(); });
    // Leitungen + Strompakete
    SEG.forEach((s, i) => {
      const x0 = X(s.a), x1 = X(s.b), r = richtung(i);
      ctx.strokeStyle = s.farbe; ctx.lineWidth = s.br; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x0, yl); ctx.lineTo(x1, yl); ctx.stroke();
      const gap = 22, len = x1 - x0, v = 60 * Math.sign(r), off = ((ts * v) % gap + gap) % gap;
      ctx.fillStyle = r < 0 ? '#f39c12' : '#f4d03f';
      const dichte = Math.abs(r) < 0.5 ? 2 : 1;
      let k = 0;
      for (let p = off; p < len; p += gap) { if (k++ % dichte) continue; ctx.beginPath(); ctx.arc(x0 + p, yl, s.br * 0.45 + 1.5, 0, 7); ctx.fill(); }
      // Ebenenname + Spannung unter der Leitung
      ctx.fillStyle = s.farbe; ctx.font = 'bold 13px sans-serif'; ctx.textAlign = 'center';
      if (i > 0) { ctx.fillText(s.name, (x0 + x1) / 2, yl + 84); ctx.fillStyle = '#2c3e50'; ctx.font = '12px sans-serif';
        ctx.fillText(fmt(s.kv, s.kv < 1 ? 1 : 0) + ' kV', (x0 + x1) / 2, yl + 100); }
    });
    // Umspannwerke
    STAT.forEach(([f, name]) => { trafo(X(f), yl); ctx.fillStyle = '#2c3e50'; ctx.font = '11px sans-serif'; ctx.textAlign = 'center';
      ctx.fillText(name, X(f), yl - 22); });
    // Häuser
    [0.83, 0.895, 0.96].forEach((f, k) => { haus(X(f), yl + 52, 26, modus !== 'frueher' && k !== 1, mittag);
      ctx.strokeStyle = '#27ae60'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(X(f), yl); ctx.lineTo(X(f), yl + 30); ctx.stroke(); });
    ctx.fillStyle = '#2c3e50'; ctx.font = 'bold 12px sans-serif'; ctx.fillText(L.haus, X(0.895), yl - 22);
    // Wind in "heute"
    if (modus !== 'frueher') {
      const ph = ts * (mittag ? 2.2 : 1.2);
      windrad(X(0.50), yl - 6, 60, ph); windrad(X(0.66), yl - 6, 44, ph + 1);
      ctx.fillStyle = '#2c3e50'; ctx.font = '11px sans-serif'; ctx.fillText(L.wind, X(0.50), yl - 92); ctx.fillText(L.wind, X(0.66), yl - 76);
    }
    // markiertes Paket: Kraftwerk → Haus (oder Haus → Umspannwerk bei Rückspeisung)
    const dauer = 9;
    const u = (ts % dauer) / dauer;
    let xp, seg;
    if (mittag) { xp = X(0.96) - u * (X(0.96) - X(0.45)); } else { xp = X(0.08) + u * (X(0.96) - X(0.08)); }
    seg = SEG.findIndex(s => xp >= X(s.a) && xp <= X(s.b)); if (seg < 0) seg = mittag ? 2 : 0;
    const s = SEG[seg];
    ctx.fillStyle = 'rgba(241,196,15,.35)'; ctx.beginPath(); ctx.arc(xp, yl, 13, 0, 7); ctx.fill();
    ctx.fillStyle = '#f1c40f'; ctx.strokeStyle = '#b7950b'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(xp, yl, 7, 0, 7); ctx.fill(); ctx.stroke();
    // Infokasten
    const strom = 1e6 / (Math.sqrt(3) * s.kv * 1e3);
    const bx = Math.min(Math.max(xp - 115, 6), BW - 236), by = 8;
    ctx.fillStyle = 'rgba(255,255,255,.95)'; ctx.strokeStyle = s.farbe; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.roundRect ? ctx.roundRect(bx, by, 230, 62, 8) : ctx.rect(bx, by, 230, 62); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(xp, by + 62); ctx.lineTo(xp, yl - 14); ctx.setLineDash([3, 3]); ctx.stroke(); ctx.setLineDash([]);
    ctx.textAlign = 'left'; ctx.fillStyle = s.farbe; ctx.font = 'bold 13px sans-serif';
    ctx.fillText(s.name + ' · ' + fmt(s.kv, s.kv < 1 ? 1 : 0) + ' kV', bx + 10, by + 20);
    ctx.fillStyle = '#2c3e50'; ctx.font = '12px sans-serif';
    ctx.fillText(L.strom1mw + ' ' + fmt(strom, strom < 10 ? 1 : 0) + ' A', bx + 10, by + 38);
    ctx.fillText(mittag && seg >= 3 ? L.rueck : (seg === 0 ? L.genzeile : L.vorw), bx + 10, by + 54);
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();

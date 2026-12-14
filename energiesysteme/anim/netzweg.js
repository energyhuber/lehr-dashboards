// Vom Kraftwerk zum Verbraucher.
// "Früher": eine Kette Kraftwerk → Höchst- → Hoch- → Mittel- → Niederspannung → Haus, ein markiertes Paket zeigt U und I.
// "Heute": ein vermaschtes Netz mit Erzeugern auf allen Ebenen; Flussrichtungen wechseln zwischen Mittag und Abend.
// Erwartet globales Objekt W mit Beschriftungen L.
(function () {
  const cv = document.getElementById('nv'), ctx = cv.getContext('2d'), bar = document.getElementById('nbar');
  let BW = 900, BH = 380;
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
  const fmt = (v, nk = 0) => v.toLocaleString(L.locale, { minimumFractionDigits: nk, maximumFractionDigits: nk });
  const FARBE = { 380: '#c0392b', 110: '#e67e22', 20: '#2e86c1', 0.4: '#27ae60', 21: '#7f8c8d' };
  const BREITE = { 380: 6, 110: 5, 20: 3.6, 0.4: 2.6, 21: 4 };

  // ------------------------------------------------------------------ Zeichenhelfer (Pixelkoordinaten)
  function rrect(x, y, w, h, r) { ctx.beginPath(); if (ctx.roundRect) ctx.roundRect(x, y, w, h, r); else ctx.rect(x, y, w, h); }
  function text(s, x, y, gr = 11, farbe = '#2c3e50', fett = false, anker = 'center') {
    ctx.font = (fett ? 'bold ' : '') + gr + 'px sans-serif'; ctx.fillStyle = farbe; ctx.textAlign = anker; ctx.fillText(s, x, y); }
  function mast(x, yl, h) {
    ctx.strokeStyle = '#34495e'; ctx.lineWidth = 1.5; ctx.beginPath();
    ctx.moveTo(x - h * 0.22, yl + h); ctx.lineTo(x, yl - 4); ctx.lineTo(x + h * 0.22, yl + h);
    ctx.moveTo(x - h * 0.3, yl + 2); ctx.lineTo(x + h * 0.3, yl + 2);
    ctx.moveTo(x - h * 0.15, yl + h * 0.4); ctx.lineTo(x + h * 0.15, yl + h * 0.4);
    ctx.moveTo(x - h * 0.13, yl + h * 0.4); ctx.lineTo(x + h * 0.2, yl + h); ctx.moveTo(x + h * 0.13, yl + h * 0.4); ctx.lineTo(x - h * 0.2, yl + h);
    ctx.stroke();
  }
  function haus(x, yb, s, pv, sonne, licht) {
    ctx.fillStyle = '#fdebd0'; ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 1.2;
    ctx.fillRect(x - s / 2, yb - s * 0.7, s, s * 0.7); ctx.strokeRect(x - s / 2, yb - s * 0.7, s, s * 0.7);
    ctx.fillStyle = '#c0392b'; ctx.beginPath(); ctx.moveTo(x - s / 2 - 3, yb - s * 0.7); ctx.lineTo(x, yb - s * 1.15); ctx.lineTo(x + s / 2 + 3, yb - s * 0.7); ctx.fill();
    if (pv) { ctx.fillStyle = sonne ? '#1f4e79' : '#4d5d6c'; ctx.beginPath(); ctx.moveTo(x + 1, yb - s * 1.08); ctx.lineTo(x + s / 2 + 1, yb - s * 0.76);
      ctx.lineTo(x + s / 2 - 4, yb - s * 0.71); ctx.lineTo(x, yb - s * 0.98); ctx.fill();
      if (sonne) { ctx.strokeStyle = 'rgba(247,220,111,.9)'; ctx.lineWidth = 1; ctx.stroke(); } }
    ctx.fillStyle = licht ? '#f7dc6f' : '#d6eaf8'; ctx.fillRect(x - s / 4, yb - s * 0.48, s / 5, s / 5);
  }
  function windrad(x, yb, h, phase) {
    ctx.strokeStyle = '#7f8c8d'; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(x, yb); ctx.lineTo(x, yb - h); ctx.stroke();
    ctx.lineWidth = 2; ctx.strokeStyle = '#95a5a6';
    for (let k = 0; k < 3; k++) { const a = phase + k * 2 * Math.PI / 3; ctx.beginPath(); ctx.moveTo(x, yb - h);
      ctx.lineTo(x + Math.cos(a) * h * 0.45, yb - h + Math.sin(a) * h * 0.45); ctx.stroke(); }
    ctx.fillStyle = '#2c3e50'; ctx.beginPath(); ctx.arc(x, yb - h, 2.5, 0, 7); ctx.fill();
  }
  function trafo(x, y, r = 11) {
    ctx.lineWidth = 2; ctx.strokeStyle = '#2c3e50'; ctx.fillStyle = 'rgba(255,255,255,.92)';
    ctx.beginPath(); ctx.arc(x - r * 0.6, y, r, 0, 7); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.arc(x + r * 0.6, y, r, 0, 7); ctx.stroke();
  }
  function kraftwerk(x, yb, s, an, ts) {
    ctx.fillStyle = '#bdc3c7'; ctx.fillRect(x - s, yb - s, s * 1.6, s); ctx.fillStyle = '#95a5a6'; ctx.fillRect(x + s * 0.2, yb - s * 2.2, s * 0.35, s * 1.2);
    if (an) for (let k = 0; k < 3; k++) { const ph = (ts * 0.6 + k / 3) % 1; ctx.fillStyle = `rgba(149,165,166,${0.7 * (1 - ph)})`;
      ctx.beginPath(); ctx.arc(x + s * 0.38 + ph * 10, yb - s * 2.3 - ph * 26, 4 + ph * 7, 0, 7); ctx.fill(); }
  }
  function punkte(x0, y0, x1, y1, richt, ts, farbe, r) {
    if (!richt) return;
    const len = Math.hypot(x1 - x0, y1 - y0), gap = 20, v = 55 * Math.abs(richt);
    const off = ((ts * v) % gap + gap) % gap;
    ctx.fillStyle = farbe;
    for (let p = off; p < len; p += gap) {
      const q = richt > 0 ? p / len : 1 - p / len;
      ctx.beginPath(); ctx.arc(x0 + (x1 - x0) * q, y0 + (y1 - y0) * q, r, 0, 7); ctx.fill();
    }
  }

  // ================================================================== FRÜHER: Kette
  const SEG = [
    { a: 0.10, b: 0.17, name: L.gen, kv: 21 }, { a: 0.17, b: 0.41, name: L.hoes, kv: 380 },
    { a: 0.41, b: 0.59, name: L.hs, kv: 110 }, { a: 0.59, b: 0.77, name: L.ms, kv: 20 }, { a: 0.77, b: 0.975, name: L.ns, kv: 0.4 },
  ];
  function kette(ts) {
    const yl = BH * 0.44, X = f => f * BW;
    ctx.fillStyle = '#fbfcfd'; ctx.fillRect(0, 0, BW, BH);
    ctx.fillStyle = '#eafaf1'; ctx.fillRect(0, yl + 62, BW, BH - yl - 62);
    const kx = X(0.055);
    kraftwerk(kx + 4, yl + 25, 26, true, ts);
    const gx = kx - 8, gy = yl + 6, wg = ts * 8;
    ctx.fillStyle = '#fff'; ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(gx, gy, 13, 0, 7); ctx.fill(); ctx.stroke();
    ctx.lineWidth = 3; ctx.strokeStyle = '#c0392b'; ctx.beginPath(); ctx.moveTo(gx + Math.cos(wg) * 10, gy + Math.sin(wg) * 10); ctx.lineTo(gx, gy); ctx.stroke();
    ctx.strokeStyle = '#2e86c1'; ctx.beginPath(); ctx.moveTo(gx - Math.cos(wg) * 10, gy - Math.sin(wg) * 10); ctx.lineTo(gx, gy); ctx.stroke();
    text(L.kw, kx, yl - 66, 12, '#2c3e50', true);
    [0.23, 0.29, 0.35].forEach(f => mast(X(f), yl, 58));
    [0.47, 0.53].forEach(f => mast(X(f), yl, 42));
    [0.64, 0.68, 0.72].forEach(f => { ctx.strokeStyle = '#6e4b2a'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(X(f), yl); ctx.lineTo(X(f), yl + 52); ctx.stroke(); });
    SEG.forEach((s, i) => {
      const x0 = X(s.a), x1 = X(s.b);
      ctx.strokeStyle = FARBE[s.kv]; ctx.lineWidth = BREITE[s.kv]; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x0, yl); ctx.lineTo(x1, yl); ctx.stroke();
      punkte(x0, yl, x1, yl, 1, ts, '#f4d03f', BREITE[s.kv] * 0.45 + 1.4);
      if (i > 0) { text(s.name, (x0 + x1) / 2, yl + 84, 13, FARBE[s.kv], true); text(fmt(s.kv, s.kv < 1 ? 1 : 0) + ' kV', (x0 + x1) / 2, yl + 100, 12); }
    });
    [[0.17, L.trafo1], [0.41, L.uw], [0.59, L.uw], [0.77, L.ons]].forEach(([f, name]) => { trafo(X(f), yl, 12); text(name, X(f), yl - 22); });
    [0.83, 0.895, 0.96].forEach(f => { haus(X(f), yl + 52, 26, false, false, true);
      ctx.strokeStyle = FARBE[0.4]; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(X(f), yl); ctx.lineTo(X(f), yl + 30); ctx.stroke(); });
    text(L.haus, X(0.895), yl - 22, 12, '#2c3e50', true);
    // markiertes Paket mit Infokasten
    const u = (ts % 9) / 9, xp = X(0.08) + u * (X(0.96) - X(0.08));
    let seg = SEG.findIndex(s => xp >= X(s.a) && xp <= X(s.b)); if (seg < 0) seg = 0;
    const s = SEG[seg], f = FARBE[s.kv];
    ctx.fillStyle = 'rgba(241,196,15,.35)'; ctx.beginPath(); ctx.arc(xp, yl, 13, 0, 7); ctx.fill();
    ctx.fillStyle = '#f1c40f'; ctx.strokeStyle = '#b7950b'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(xp, yl, 7, 0, 7); ctx.fill(); ctx.stroke();
    const strom = 1e6 / (Math.sqrt(3) * s.kv * 1e3);
    const bx = Math.min(Math.max(xp - 120, 6), BW - 246), by = 10;
    ctx.fillStyle = 'rgba(255,255,255,.95)'; ctx.strokeStyle = f; ctx.lineWidth = 2; rrect(bx, by, 240, 62, 8); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(xp, by + 62); ctx.lineTo(xp, yl - 14); ctx.setLineDash([3, 3]); ctx.stroke(); ctx.setLineDash([]);
    text(s.name + ' · ' + fmt(s.kv, s.kv < 1 ? 1 : 0) + ' kV', bx + 10, by + 20, 13, f, true, 'left');
    text(L.strom1mw + ' ' + fmt(strom, strom < 10 ? 1 : 0) + ' A', bx + 10, by + 38, 12, '#2c3e50', false, 'left');
    text(seg === 0 ? L.genzeile : L.vorw, bx + 10, by + 54, 12, '#2c3e50', false, 'left');
  }

  // ================================================================== HEUTE: vermaschtes Netz (virtuelle Koordinaten 1000 × 400)
  const K = {
    H1: [120, 95, 380], H2: [330, 60, 380], H3: [580, 95, 380], H4: [830, 60, 380],
    M1: [150, 190, 110], M2: [380, 178, 110], M3: [620, 192, 110], M4: [850, 182, 110],
    D1: [70, 272, 20], D2: [230, 282, 20], D3: [400, 276, 20], D4: [570, 282, 20], D5: [710, 270, 20],
    OFF: [38, 95, 0], KW: [952, 58, 0], NB: [955, 130, 0], WON: [55, 175, 0], IND: [948, 200, 0], PVP: [22, 300, 0], BAT: [800, 290, 0],
  };
  const STR = { D2: [180, 225, 270], D3: [350, 400, 450], D4: [520, 565, 610] };
  STR.D2.forEach((x, i) => { K['h2' + i] = [x, 362, 0]; }); STR.D3.forEach((x, i) => { K['h3' + i] = [x, 362, 0]; });
  STR.D4.forEach((x, i) => { K['h4' + i] = [x, 362, 0]; });
  // [von, nach, Ebene, Richtung mittags, Richtung abends]  (+1 = von→nach, −1 = umgekehrt, 0 = kein Fluss)
  const E = [
    ['OFF', 'H1', 380, 1, 1], ['H1', 'H2', 380, 1, 1], ['H1', 'H3', 380, 1, 0.5], ['H2', 'H3', 380, 1, 0.5],
    ['H2', 'H4', 380, 1, -1], ['H3', 'H4', 380, 1, -1], ['KW', 'H4', 380, 0, 1], ['H4', 'NB', 380, 1, -1],
    ['H1', 'M1', 380, -1, 1], ['H2', 'M2', 380, -1, 1], ['H3', 'M3', 380, -1, 1], ['H4', 'M4', 380, 1, 1],
    ['WON', 'M1', 110, 1, 1], ['M1', 'M2', 110, 1, 0.5], ['M2', 'M3', 110, 0.5, 0.5], ['M3', 'M4', 110, 1, 1], ['M4', 'IND', 110, 1, 1],
    ['M1', 'D1', 110, -1, 1], ['M1', 'D2', 110, -1, 1], ['M2', 'D3', 110, -1, 1], ['M3', 'D4', 110, -1, 1], ['M3', 'D5', 110, 0.5, -0.5],
    ['PVP', 'D1', 20, 1, 0], ['D5', 'BAT', 20, 1, -1], ['D2', 'D3', 20, 0, 0, 'offen'],
  ];
  ['2', '3', '4'].forEach(n => {
    const d = 'D' + n; E.push([d, 'h' + n + '0', 20, -1, 1]);
    E.push(['h' + n + '0', 'h' + n + '1', 0.4, -1, 1]); E.push(['h' + n + '1', 'h' + n + '2', 0.4, -1, 1]);
  });
  // Abzweig zu den Häusern ist Niederspannung (nach der Ortsnetzstation)
  E.forEach(e => { if (e[1].startsWith('h') && e[0].startsWith('D')) e[2] = 0.4; });

  function netz(ts) {
    const sx = BW / 1000, sy = BH / 400, P = k => [K[k][0] * sx, K[k][1] * sy], s = Math.min(sx, sy);
    const mittag = modus === 'mittag';
    ctx.fillStyle = mittag ? '#fdfefe' : '#edf1f7'; ctx.fillRect(0, 0, BW, BH);
    // Meer links oben für Offshore
    ctx.fillStyle = '#d6eaf8'; ctx.fillRect(0, 60 * sy, 70 * sx, 60 * sy);
    if (mittag) { ctx.fillStyle = '#f7dc6f'; ctx.beginPath(); ctx.arc(480 * sx, 22 * sy, 13 * s, 0, 7); ctx.fill(); }
    else { ctx.fillStyle = '#d5dbdb'; ctx.beginPath(); ctx.arc(480 * sx, 22 * sy, 11 * s, 0, 7); ctx.fill();
      ctx.fillStyle = '#edf1f7'; ctx.beginPath(); ctx.arc(485 * sx, 18 * sy, 10 * s, 0, 7); ctx.fill(); }
    // Ebenen-Bänder
    [[380, 40, 120], [110, 150, 215], [20, 245, 310], [0.4, 330, 398]].forEach(([kv, y0, y1]) => {
      ctx.fillStyle = FARBE[kv] + '10'; ctx.fillRect(0, y0 * sy, BW, (y1 - y0) * sy);
    });
    // Leitungen
    E.forEach(([a, b, kv, rm, ra, art]) => {
      const [x0, y0] = P(a), [x1, y1] = P(b);
      ctx.strokeStyle = FARBE[kv]; ctx.lineWidth = BREITE[kv] * s * 1.1; ctx.lineCap = 'round';
      if (art === 'offen') ctx.setLineDash([6, 6]);
      ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke(); ctx.setLineDash([]);
      if (art === 'offen') { const mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
        ctx.fillStyle = '#fff'; ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 1.5; ctx.fillRect(mx - 6, my - 6, 12, 12); ctx.strokeRect(mx - 6, my - 6, 12, 12);
        text(L.offen, mx, my - 10, 10, '#566573'); }
      const r = mittag ? rm : ra;
      punkte(x0, y0, x1, y1, r, ts, (mittag && r < 0 && kv !== 380) ? '#f39c12' : '#f4d03f', Math.max(1.6, BREITE[kv] * 0.42 * s + 0.8));
      // Trafo auf Verbindungen zwischen Ebenen
      if ((a[0] === 'H' && b[0] === 'M') || (a[0] === 'M' && b[0] === 'D')) trafo((x0 + x1) / 2, (y0 + y1) / 2, 7.5 * s);
      if (a[0] === 'D' && b.startsWith('h')) trafo(x0 + (x1 - x0) * 0.35, y0 + (y1 - y0) * 0.35, 6.5 * s);
    });
    // Knoten
    Object.entries(K).forEach(([k, [x, y, kv]]) => {
      if (!kv) return;
      ctx.fillStyle = '#fff'; ctx.strokeStyle = FARBE[kv]; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.arc(x * sx, y * sy, (kv === 380 ? 7 : 6) * s, 0, 7); ctx.fill(); ctx.stroke();
    });
    // Erzeuger und Verbraucher
    const ph = ts * (mittag ? 2.0 : 1.4);
    let [x, y] = P('OFF'); windrad(x, y + 6 * s, 30 * s, ph); text(L.offshore, x + 4, y + 22 * s, 10);
    [x, y] = P('WON'); windrad(x - 10 * s, y + 4 * s, 26 * s, ph + 1); windrad(x + 8 * s, y + 6 * s, 22 * s, ph + 2);
    text(L.wind, x, y + 20 * s, 10);
    [x, y] = P('KW'); kraftwerk(x, y + 10 * s, 16 * s, !mittag, ts); text(mittag ? L.kwaus : L.kwan, x - 4, y + 24 * s, 10);
    [x, y] = P('NB'); ctx.fillStyle = '#d5d8dc'; rrect(x - 30 * s, y - 10 * s, 52 * s, 20 * s, 4); ctx.fill();
    text(L.nachbar, x - 4, y + 4 * s, 10, '#2c3e50', true);
    text(mittag ? L.export : L.import, x - 4, y + 22 * s, 10, mittag ? '#d35400' : '#2c3e50');
    [x, y] = P('IND'); ctx.fillStyle = '#aab7b8'; ctx.beginPath(); ctx.moveTo(x - 22 * s, y + 10 * s); ctx.lineTo(x - 22 * s, y - 6 * s);
    for (let i = 0; i < 3; i++) { ctx.lineTo(x - 22 * s + (i + 1) * 13 * s, y - 14 * s); ctx.lineTo(x - 22 * s + (i + 1) * 13 * s, y - 6 * s); }
    ctx.lineTo(x + 17 * s, y + 10 * s); ctx.fill(); text(L.industrie, x - 3, y + 22 * s, 10);
    [x, y] = P('PVP'); for (let i = 0; i < 3; i++) { ctx.fillStyle = mittag ? '#1f4e79' : '#4d5d6c';
      ctx.beginPath(); ctx.moveTo(x - 14 * s + i * 11 * s, y + 4 * s); ctx.lineTo(x - 8 * s + i * 11 * s, y - 6 * s); ctx.lineTo(x - 1 * s + i * 11 * s, y - 6 * s);
      ctx.lineTo(x - 7 * s + i * 11 * s, y + 4 * s); ctx.fill(); }
    text(L.pvpark, x + 4, y + 18 * s, 10);
    [x, y] = P('BAT'); const fuell = mittag ? 0.3 + 0.6 * ((ts % 8) / 8) : 0.9 - 0.6 * ((ts % 8) / 8);
    ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 1.8; ctx.strokeRect(x - 14 * s, y - 9 * s, 28 * s, 18 * s); ctx.fillStyle = '#2c3e50';
    ctx.fillRect(x + 14 * s, y - 4 * s, 3 * s, 8 * s); ctx.fillStyle = '#58d68d'; ctx.fillRect(x - 12 * s, y - 7 * s, 24 * s * fuell, 14 * s);
    text(L.batterie, x, y + 22 * s, 10); text(mittag ? L.laedt : L.entlaedt, x, y + 34 * s, 10, '#566573');
    ['2', '3', '4'].forEach(n => [0, 1, 2].forEach(i => {
      const [hx, hy] = P('h' + n + i); haus(hx, hy + 22 * s, 18 * s, i !== 1, mittag, !mittag);
      if (!mittag && i === 1) { ctx.fillStyle = '#2e86c1'; rrect(hx + 11 * s, hy + 12 * s, 9 * s, 6 * s, 2); ctx.fill(); }   // E-Auto
    }));
    // Legende + Erklärung unten rechts
    const lx = 655 * sx, ly = 316 * sy, lb = BW - lx - 6;
    ctx.fillStyle = 'rgba(255,255,255,.93)'; ctx.strokeStyle = '#d5d8dc'; ctx.lineWidth = 1; rrect(lx, ly, lb, BH - ly - 6, 8); ctx.fill(); ctx.stroke();
    text(mittag ? L.txtmittag1 : L.txtabend1, lx + 10, ly + 17, 12, '#2c3e50', true, 'left');
    text(mittag ? L.txtmittag2 : L.txtabend2, lx + 10, ly + 33, 11, '#2c3e50', false, 'left');
    let ex = lx + 10, ey = ly + 50;
    const eintraege = [[380, '380 kV'], [110, '110 kV'], [20, '20 kV'], [0.4, L.nsk]];
    if (mittag) eintraege.push(['rueck', L.rueckkurz]);
    ctx.font = '10px sans-serif';
    eintraege.forEach(([kv, name]) => {
      const breite = ctx.measureText(name).width + 34;
      if (ex + breite > lx + lb) { ex = lx + 10; ey += 15; }
      if (kv === 'rueck') { ctx.fillStyle = '#f39c12'; ctx.beginPath(); ctx.arc(ex + 8, ey - 3, 4, 0, 7); ctx.fill(); }
      else { ctx.fillStyle = FARBE[kv]; ctx.fillRect(ex, ey - 6, 16, 5); }
      text(name, ex + 20, ey, 10, '#2c3e50', false, 'left'); ctx.font = '10px sans-serif';
      ex += breite;
    });
  }

  function frame(now) {
    const ts = ((pause ? tp : now) - t0) / 1000;
    ctx.clearRect(0, 0, BW, BH);
    if (modus === 'frueher') kette(ts); else netz(ts);
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();

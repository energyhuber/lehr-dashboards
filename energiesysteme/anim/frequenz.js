// 50 Hz: Waage (Erzeugung gegen Verbrauch) → rotierende Masse (bremst/beschleunigt) → Frequenzkurve (fällt und kommt zurück).
// Spielt simulierte Verläufe im Zeitraffer ab.
// Erwartet globales Objekt F: szen {aus: {...}, last: {...}} mit t, f, traeg, last, fcr, ffr, afrr, abwurf (GW);
// dp (GW), basis (GW), L (Beschriftungen).
(function () {
  const cv = document.getElementById('fv'), ctx = cv.getContext('2d'), bar = document.getElementById('fbar');
  let BW = 900, BH = 380;
  function resize() { const d = window.devicePixelRatio || 1; BW = Math.max(320, cv.clientWidth); BH = cv.clientHeight;
    cv.width = BW * d; cv.height = BH * d; }
  window.addEventListener('resize', resize); resize();
  const L = F.L, fmt = (v, nk = 0) => v.toLocaleString(L.locale, { minimumFractionDigits: nk, maximumFractionDigits: nk });
  const vz = (v, nk = 1) => (v >= 0 ? '+' : '−') + fmt(Math.abs(v), nk);
  let szen = null, start = null, pause = false, tp = 0, winkel = 0, last = performance.now(), th = 0, blitz = 0;
  function knopf(txt, fn) { const b = document.createElement('button'); b.textContent = txt; b.onclick = () => fn(b); bar.appendChild(b); return b; }
  const kAus = knopf('⚡ ' + L.ausfall, () => los('aus'));
  const kLast = knopf('🔌 ' + L.lastweg, () => los('last'));
  knopf('⏯ ' + L.pause, () => { if (!start) return; pause = !pause; if (pause) tp = performance.now(); else start += performance.now() - tp; });
  knopf('↺ ' + L.reset, () => { start = null; szen = null; mark(); });
  function los(s) { szen = s; start = performance.now(); pause = false; blitz = 1; mark(); }
  function mark() { kAus.classList.toggle('on', szen === 'aus'); kLast.classList.toggle('on', szen === 'last'); }

  // Zeitraffer: erste 6 s Animation = 0–15 s Simulation, danach 14 s Animation = 15–150 s
  const T_END = 150;
  function simZeit(now) {
    if (!start) return null;
    const a = ((pause ? tp : now) - start) / 1000;
    if (a < 6) return a * 2.5;
    return Math.min(T_END, 15 + (a - 6) * (T_END - 15) / 14);
  }
  function wert(key, ts) {
    if (ts === null || !szen) return key === 'f' ? 50 : 0;
    const S = F.szen[szen], T = S.t, A = S[key];
    let lo = 0, hi = T.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (T[m] <= ts) lo = m; else hi = m; }
    const w = T[hi] > T[lo] ? Math.max(0, Math.min(1, (ts - T[lo]) / (T[hi] - T[lo]))) : 0;
    return A[lo] + (A[hi] - A[lo]) * w;
  }
  function rrect(x, y, w, h, r) { ctx.beginPath(); if (ctx.roundRect) ctx.roundRect(x, y, w, h, r); else ctx.rect(x, y, w, h); }
  function text(s, x, y, gr = 12, farbe = '#2c3e50', fett = false, anker = 'center') {
    ctx.font = (fett ? 'bold ' : '') + gr + 'px sans-serif'; ctx.fillStyle = farbe; ctx.textAlign = anker; ctx.fillText(s, x, y); }
  function pfeil(x0, y0, x1, y1, farbe, breite) {
    const a = Math.atan2(y1 - y0, x1 - x0);
    ctx.strokeStyle = farbe; ctx.fillStyle = farbe; ctx.lineWidth = breite; ctx.beginPath(); ctx.moveTo(x0, y0);
    ctx.lineTo(x1 - Math.cos(a) * 10, y1 - Math.sin(a) * 10); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x1 - Math.cos(a - 0.5) * 16, y1 - Math.sin(a - 0.5) * 16);
    ctx.lineTo(x1 - Math.cos(a + 0.5) * 16, y1 - Math.sin(a + 0.5) * 16); ctx.fill();
  }
  function schale(cx, cy, breite, titel, chips, gesamt) {
    ctx.strokeStyle = '#7f8c8d'; ctx.lineWidth = 1.2; ctx.beginPath();
    ctx.moveTo(cx, cy - 120); ctx.lineTo(cx - breite / 2, cy); ctx.moveTo(cx, cy - 120); ctx.lineTo(cx + breite / 2, cy); ctx.stroke();
    ctx.fillStyle = '#d5dbdb'; ctx.strokeStyle = '#566573'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(cx - breite / 2 - 6, cy); ctx.quadraticCurveTo(cx, cy + 22, cx + breite / 2 + 6, cy); ctx.closePath(); ctx.fill(); ctx.stroke();
    const ch = 17, cw = breite - 6;
    chips.forEach(([txt, farbe, leer], i) => {
      const y = cy - 3 - (i + 1) * (ch + 2);
      if (leer) { ctx.setLineDash([4, 3]); ctx.strokeStyle = farbe; ctx.lineWidth = 1.6; rrect(cx - cw / 2, y, cw, ch, 4); ctx.stroke(); ctx.setLineDash([]);
        text(txt, cx, y + 12.5, 11, farbe, true); }
      else { ctx.fillStyle = farbe; rrect(cx - cw / 2, y, cw, ch, 4); ctx.fill(); text(txt, cx, y + 12.5, 11, '#fff', true); }
    });
    text(titel, cx, cy + 32, 13, '#2c3e50', true);
    text(fmt(gesamt, 1) + ' GW', cx, cy + 48, 12, '#2c3e50');
  }

  function frame(now) {
    const dpr = window.devicePixelRatio || 1;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    const ts = simZeit(now), f = wert('f', ts), v = k => wert(k, ts);
    const ungl = -v('traeg');                     // GW: + = Überschuss, − = Mangel
    ctx.fillStyle = '#fbfcfd'; ctx.fillRect(0, 0, BW, BH);
    if (blitz > 0) { ctx.fillStyle = `rgba(231,76,60,${0.25 * blitz})`; ctx.fillRect(0, 0, BW, BH); blitz = Math.max(0, blitz - dt * 1.2); }
    const b1 = BW * 0.38, b2 = BW * 0.64;

    // ======================== 1) Waage
    const cx = b1 / 2, py = 62, bl = Math.min(b1 * 0.28, 140);
    const ziel = Math.max(-0.3, Math.min(0.3, -ungl * 0.1));
    th += (ziel - th) * Math.min(1, dt * 6);
    ctx.fillStyle = '#566573'; ctx.beginPath(); ctx.moveTo(cx, py); ctx.lineTo(cx - 20, BH - 62); ctx.lineTo(cx + 20, BH - 62); ctx.closePath(); ctx.fill();
    ctx.fillRect(cx - 46, BH - 64, 92, 8);
    const lx = cx - bl * Math.cos(th), ly = py - bl * Math.sin(th), rx = cx + bl * Math.cos(th), ry = py + bl * Math.sin(th);
    ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 6; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(lx, ly); ctx.lineTo(rx, ry); ctx.stroke();
    ctx.fillStyle = '#2c3e50'; ctx.beginPath(); ctx.arc(cx, py, 7, 0, 7); ctx.fill();
    const sb = Math.min(b1 * 0.42, 180);
    const gen = [[L.erzeugung_basis, '#7f8c8d']], ver = [[L.verbrauch_basis, '#7f8c8d']];
    if (szen === 'aus' && ts !== null) gen.push([L.chip_ausfall + ' −' + fmt(F.dp, 1), '#c0392b', true]);
    if (szen === 'last' && ts !== null) ver.push([L.chip_lastweg + ' −' + fmt(F.dp, 1), '#c0392b', true]);
    const add = (liste, key, name, farbe) => { const x = v(key); if (Math.abs(x) > 0.05) liste.push([name + ' ' + vz(x), farbe, x < 0]); };
    add(gen, 'fcr', L.fcr, '#e67e22'); add(gen, 'ffr', L.ffr, '#8e44ad'); add(gen, 'afrr', L.afrr, '#2e86c1');
    const lr = v('last'); if (Math.abs(lr) > 0.05) ver.push([L.lastreg + ' ' + vz(-lr), '#95a5a6', -lr < 0]);
    const ab = v('abwurf'); if (ab > 0.05) ver.push([L.abwurf + ' −' + fmt(ab, 1), '#e74c3c', true]);
    const gsum = F.basis - (szen === 'aus' && ts !== null ? F.dp : 0) + v('fcr') + v('ffr') + v('afrr');
    const vsum = F.basis - (szen === 'last' && ts !== null ? F.dp : 0) - lr - ab;
    schale(lx, ly + 120, sb, L.erzeugung, gen, gsum);
    schale(rx, ry + 120, sb, L.verbrauch, ver, vsum);
    const ok = Math.abs(ungl) < 0.05;
    text(ok ? L.gleich : (ungl < 0 ? L.mangel : L.ueberschuss).replace('{x}', fmt(Math.abs(ungl), 1)),
         cx, 22, 14, ok ? '#27ae60' : (ungl < 0 ? '#c0392b' : '#1e8449'), true);

    // ======================== 2) Rotierende Masse
    const gx = (b1 + b2) / 2, gy = BH * 0.45, R = Math.min((b2 - b1) * 0.38, BH * 0.25);
    const ueber = 40;                                         // Drehzahländerung überhöht dargestellt
    if (!pause) winkel += dt * 2 * Math.PI * 0.45 * (1 + ueber * (f - 50) / 50);
    // Scheibe (Stahl) mit Speichen und Gewichten am Rand
    const grad = ctx.createRadialGradient(gx - R * 0.3, gy - R * 0.3, R * 0.1, gx, gy, R);
    grad.addColorStop(0, '#d5d8dc'); grad.addColorStop(1, '#717d7e');
    ctx.fillStyle = grad; ctx.beginPath(); ctx.arc(gx, gy, R, 0, 7); ctx.fill();
    ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 3; ctx.stroke();
    ctx.fillStyle = '#fbfcfd'; ctx.beginPath(); ctx.arc(gx, gy, R * 0.68, 0, 7); ctx.fill(); ctx.stroke();
    ctx.lineWidth = 6; ctx.strokeStyle = '#5d6d7e';
    for (let k = 0; k < 4; k++) { const a = winkel + k * Math.PI / 2; ctx.beginPath(); ctx.moveTo(gx, gy); ctx.lineTo(gx + Math.cos(a) * R * 0.7, gy + Math.sin(a) * R * 0.7); ctx.stroke(); }
    ctx.fillStyle = '#c0392b'; ctx.beginPath(); ctx.arc(gx + Math.cos(winkel) * R * 0.84, gy + Math.sin(winkel) * R * 0.84, R * 0.09, 0, 7); ctx.fill();
    ctx.fillStyle = '#2c3e50'; ctx.beginPath(); ctx.arc(gx, gy, R * 0.12, 0, 7); ctx.fill();
    text(L.masse, gx, 22, 13, '#2c3e50', true);
    // Energiefluss zwischen Masse und Netz
    if (Math.abs(ungl) > 0.05) {
      const mangel = ungl < 0, farbe = mangel ? '#c0392b' : '#27ae60', br = 3 + Math.min(6, Math.abs(ungl) * 2);
      if (mangel) pfeil(gx - R - 4, gy, b1 - 4, gy, farbe, br); else pfeil(b1 - 4, gy, gx - R - 4, gy, farbe, br);
      text(mangel ? L.energie_raus : L.energie_rein, gx, gy - R - 12, 12, farbe, true);
      text(mangel ? L.bremst : L.beschl, gx, gy + R + 22, 14, farbe, true);
    } else {
      text(L.konstant, gx, gy + R + 22, 14, '#27ae60', true);
    }
    const n = 60 * f;
    text(fmt(n, 0) + ' ' + L.upm, gx, gy + R + 42, 15, '#2c3e50', true);
    text(L.ueberhoeht, gx, gy + R + 58, 10, '#7f8c8d');

    // ======================== 3) Frequenzkurve
    const ox = b2 + 30, ow = BW - ox - 14, oy = 44, oh = BH - 118;
    text(L.netzfrequenz, ox + ow / 2, 22, 13, '#2c3e50', true);
    const S = szen ? F.szen[szen] : null;
    let dmax = 0.3;
    if (S) S.f.forEach(x => { dmax = Math.max(dmax, Math.abs(x - 50) * 1.25); });
    const fy = x => oy + oh / 2 - (x - 50) / dmax * oh / 2, tx = s => ox + Math.min(1, s / T_END) * ow;
    ctx.fillStyle = '#fff'; ctx.strokeStyle = '#d5d8dc'; ctx.lineWidth = 1; ctx.fillRect(ox, oy, ow, oh); ctx.strokeRect(ox, oy, ow, oh);
    ctx.fillStyle = 'rgba(39,174,96,.10)'; ctx.fillRect(ox, fy(50.2), ow, fy(49.8) - fy(50.2));
    [[50, '#2c3e50', '50'], [49.8, '#e67e22', fmt(49.8, 1)], [50.2, '#e67e22', fmt(50.2, 1)]].forEach(([y, c, s]) => {
      if (Math.abs(y - 50) > dmax) return;
      ctx.strokeStyle = c; ctx.setLineDash(y === 50 ? [] : [4, 4]); ctx.beginPath(); ctx.moveTo(ox, fy(y)); ctx.lineTo(ox + ow, fy(y)); ctx.stroke(); ctx.setLineDash([]);
      text(s, ox - 4, fy(y) + 4, 10, c, false, 'right'); });
    if (49.0 >= 50 - dmax) { ctx.strokeStyle = '#c0392b'; ctx.setLineDash([6, 3]); ctx.beginPath(); ctx.moveTo(ox, fy(49)); ctx.lineTo(ox + ow, fy(49)); ctx.stroke();
      ctx.setLineDash([]); text('49 · ' + L.abwurf, ox + 4, fy(49) - 4, 10, '#c0392b', false, 'left'); }
    [0, 30, 60, 90, 120, 150].forEach(s => text(s + ' s', tx(s), oy + oh + 14, 10, '#7f8c8d'));
    // Kurve bis zur aktuellen Zeit
    ctx.strokeStyle = '#2e86c1'; ctx.lineWidth = 3; ctx.beginPath();
    if (S && ts !== null) {
      let erst = true;
      for (let i = 0; i < S.t.length && S.t[i] <= ts; i++) { const x = tx(S.t[i]), y = fy(S.f[i]); erst ? ctx.moveTo(x, y) : ctx.lineTo(x, y); erst = false; }
      ctx.lineTo(tx(ts), fy(f)); ctx.stroke();
      ctx.fillStyle = '#2e86c1'; ctx.beginPath(); ctx.arc(tx(ts), fy(f), 6, 0, 7); ctx.fill();
      // Phasen markieren
      ctx.fillStyle = 'rgba(230,126,34,.12)'; ctx.fillRect(tx(0), oy, tx(Math.min(ts, 30)) - tx(0), 10);
      if (ts > 30) { ctx.fillStyle = 'rgba(46,134,193,.15)'; ctx.fillRect(tx(30), oy, tx(ts) - tx(30), 10); }
      text(L.fcr, tx(15), oy + 22, 10, '#e67e22', true); if (ts > 30) text(L.afrr, tx(Math.min(90, (30 + ts) / 2)), oy + 22, 10, '#2e86c1', true);
    } else { ctx.moveTo(ox, fy(50)); ctx.lineTo(ox + ow, fy(50)); ctx.stroke(); }
    const fFarbe = Math.abs(f - 50) > 0.8 ? '#c0392b' : (Math.abs(f - 50) > 0.2 ? '#d35400' : '#27ae60');
    text(fmt(f, 3) + ' Hz', ox + ow / 2, oy + oh + 38, 22, fFarbe, true);
    if (ts !== null) text('t = ' + fmt(ts, 0) + ' s · ' + L.zeitraffer, ox + ow / 2, oy + oh + 54, 11, '#7f8c8d');

    // ======================== Erklärzeile
    let st;
    if (ts === null) st = L.st0;
    else if (ts < 3) st = szen === 'aus' ? L.st1a : L.st1l;
    else if (ts < 30) st = L.st2;
    else if (Math.abs(f - 50) > 0.01) st = L.st3;
    else st = L.st4;
    ctx.fillStyle = '#f4f6f7'; rrect(8, BH - 30, BW - 16, 24, 6); ctx.fill();
    text(st, BW / 2, BH - 13, 13, '#2c3e50', true);
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();

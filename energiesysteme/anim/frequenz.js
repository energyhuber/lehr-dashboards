// 50 Hz als Waage: Erzeugung gegen Verbrauch. Ein Ungleichgewicht bremst oder beschleunigt die rotierenden Generatoren
// (Schwungmasse), die Frequenz weicht ab, dann gleicht die Regelleistung aus. Spielt simulierte Verläufe im Zeitraffer ab.
// Erwartet globales Objekt F: szen {aus: {...}, last: {...}} mit t, f, traeg, last, fcr, ffr, afrr, abwurf (GW);
// dp (GW), basis (GW), L (Beschriftungen).
(function () {
  const cv = document.getElementById('fv'), ctx = cv.getContext('2d'), bar = document.getElementById('fbar');
  let BW = 900, BH = 380;
  function resize() { const d = window.devicePixelRatio || 1; BW = Math.max(320, cv.clientWidth); BH = cv.clientHeight;
    cv.width = BW * d; cv.height = BH * d; ctx.setTransform(d, 0, 0, d, 0, 0); }
  window.addEventListener('resize', resize); resize();
  const L = F.L, fmt = (v, nk = 0) => v.toLocaleString(L.locale, { minimumFractionDigits: nk, maximumFractionDigits: nk });
  const vz = (v, nk = 1) => (v >= 0 ? '+' : '−') + fmt(Math.abs(v), nk);
  let p = 1, szen = null, start = null, pause = false, tp = 0, winkel = 0, last = performance.now(), winkelWaage = 0;
  function knopf(txt, fn) { const b = document.createElement('button'); b.textContent = txt; b.onclick = () => fn(b); bar.appendChild(b); return b; }
  const kAus = knopf('⚡ ' + L.ausfall, () => los('aus'));
  const kLast = knopf('🔌 ' + L.lastweg, () => los('last'));
  knopf('⏯ ' + L.pause, () => { if (!start) return; pause = !pause; if (pause) tp = performance.now(); else start += performance.now() - tp; });
  knopf('↺ ' + L.reset, () => { start = null; szen = null; mark(); });
  const pk = [];
  L.pole.forEach(([pp, txt]) => pk.push(knopf(txt, () => { p = pp; pk.forEach((b, i) => b.classList.toggle('on', L.pole[i][0] === p)); })));
  pk[0].classList.add('on');
  function los(s) { szen = s; start = performance.now(); pause = false; mark(); }
  function mark() { kAus.classList.toggle('on', szen === 'aus'); kLast.classList.toggle('on', szen === 'last'); }

  const DAUER = 26000;      // ms Animation für die ganze Simulation (Zeitraffer, am Anfang langsam)
  function simZeit(now) {
    if (!start) return null;
    const S = F.szen[szen], u = Math.min(1, ((pause ? tp : now) - start) / DAUER);
    return S.t[S.t.length - 1] * Math.pow(u, 2.2);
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

  // Chips auf einer Waagschale: [Text, Farbe, gestrichelt?]
  function schale(cx, cy, breite, titel, chips, gesamt) {
    // Seile
    ctx.strokeStyle = '#7f8c8d'; ctx.lineWidth = 1.2; ctx.beginPath();
    ctx.moveTo(cx, cy - 130); ctx.lineTo(cx - breite / 2, cy); ctx.moveTo(cx, cy - 130); ctx.lineTo(cx + breite / 2, cy); ctx.stroke();
    // Schale
    ctx.fillStyle = '#d5dbdb'; ctx.strokeStyle = '#566573'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(cx - breite / 2 - 6, cy); ctx.quadraticCurveTo(cx, cy + 22, cx + breite / 2 + 6, cy); ctx.closePath(); ctx.fill(); ctx.stroke();
    // Chips von unten nach oben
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
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    const ts = simZeit(now), f = wert('f', ts);
    const v = k => wert(k, ts);
    const ungl = -v('traeg');                     // GW: + = Überschuss (beschleunigt), − = Mangel (bremst)
    const dfdt = ts === null ? 0 : ungl * 50 / (2 * F.ekin);
    ctx.clearRect(0, 0, BW, BH);
    ctx.fillStyle = '#fbfcfd'; ctx.fillRect(0, 0, BW, BH);
    const b1 = BW * 0.46, b2 = BW * 0.72;
    // ======================== Waage
    const cx = b1 / 2, py = 70, bl = Math.min(b1 * 0.27, 150);
    const ziel = Math.max(-0.32, Math.min(0.32, -ungl * 0.11));      // Mangel → Verbrauch (rechts) sinkt
    winkelWaage += (ziel - winkelWaage) * Math.min(1, dt * 6);
    const th = winkelWaage;
    ctx.fillStyle = '#566573'; ctx.beginPath(); ctx.moveTo(cx, py); ctx.lineTo(cx - 22, BH - 70); ctx.lineTo(cx + 22, BH - 70); ctx.closePath(); ctx.fill();
    ctx.fillRect(cx - 50, BH - 72, 100, 8);
    const lx = cx - bl * Math.cos(th), ly = py - bl * Math.sin(th), rx = cx + bl * Math.cos(th), ry = py + bl * Math.sin(th);
    ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 6; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(lx, ly); ctx.lineTo(rx, ry); ctx.stroke();
    ctx.fillStyle = '#2c3e50'; ctx.beginPath(); ctx.arc(cx, py, 7, 0, 7); ctx.fill();
    // Zeiger der Waage
    ctx.strokeStyle = '#c0392b'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(cx, py); ctx.lineTo(cx + Math.sin(th) * 46, py - Math.cos(th) * 46); ctx.stroke();
    const sb = Math.min(b1 * 0.4, 190);
    const gen = [[L.erzeugung_basis, '#7f8c8d']];
    const ver = [[L.verbrauch_basis, '#7f8c8d']];
    if (szen === 'aus' && ts !== null) gen.push([L.chip_ausfall + ' −' + fmt(F.dp, 1), '#c0392b', true]);
    if (szen === 'last' && ts !== null) ver.push([L.chip_lastweg + ' −' + fmt(F.dp, 1), '#c0392b', true]);
    const add = (liste, key, name, farbe) => { const x = v(key); if (Math.abs(x) > 0.05) liste.push([name + ' ' + vz(x), farbe, x < 0]); };
    add(gen, 'fcr', L.fcr, '#e67e22'); add(gen, 'ffr', L.ffr, '#8e44ad'); add(gen, 'afrr', L.afrr, '#2e86c1');
    const lr = v('last'); if (Math.abs(lr) > 0.05) ver.push([L.lastreg + ' ' + vz(-lr), '#95a5a6', -lr < 0]);
    const ab = v('abwurf'); if (ab > 0.05) ver.push([L.abwurf + ' −' + fmt(ab, 1), '#e74c3c', true]);
    const gsum = F.basis - (szen === 'aus' && ts !== null ? F.dp : 0) + v('fcr') + v('ffr') + v('afrr');
    const vsum = F.basis - (szen === 'last' && ts !== null ? F.dp : 0) - lr - ab;
    schale(lx, ly + 130, sb, L.erzeugung, gen, gsum);
    schale(rx, ry + 130, sb, L.verbrauch, ver, vsum);
    text(Math.abs(ungl) < 0.05 ? L.gleich : (ungl < 0 ? L.mangel + ' ' + fmt(-ungl, 1) + ' GW' : L.ueberschuss + ' ' + fmt(ungl, 1) + ' GW'),
         cx, 24, 14, Math.abs(ungl) < 0.05 ? '#27ae60' : '#c0392b', true);

    // ======================== Generator / Schwungmasse
    const gx = (b1 + b2) / 2, gy = BH * 0.4, R = Math.min((b2 - b1) * 0.36, BH * 0.25);
    if (!pause) winkel += dt * 2 * Math.PI * 0.5 * (f / 50) / p;
    ctx.fillStyle = '#ecf0f1'; ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(gx, gy, R, 0, 7); ctx.fill(); ctx.stroke();
    for (let k = 0; k < 2 * p; k++) {
      const a0 = winkel + k * Math.PI / p, da = Math.PI / p * 0.8;
      ctx.fillStyle = k % 2 ? '#2e86c1' : '#c0392b';
      ctx.beginPath(); ctx.moveTo(gx, gy); ctx.arc(gx, gy, R * 0.8, a0 - da / 2, a0 + da / 2); ctx.closePath(); ctx.fill();
      if (p <= 2) text(k % 2 ? 'S' : 'N', gx + Math.cos(a0) * R * 0.55, gy + Math.sin(a0) * R * 0.55 + 5, 13, '#fff', true);
    }
    ctx.fillStyle = '#2c3e50'; ctx.beginPath(); ctx.arc(gx, gy, R * 0.1, 0, 7); ctx.fill();
    // Beschleunigungspfeil am Rand
    if (Math.abs(dfdt) > 0.003) {
      const bremst = dfdt < 0, farbe = bremst ? '#c0392b' : '#27ae60', st = Math.min(1.6, 0.4 + Math.abs(dfdt) * 6);
      ctx.strokeStyle = farbe; ctx.lineWidth = 5; ctx.beginPath(); ctx.arc(gx, gy, R + 10, -Math.PI / 2 - st / 2, -Math.PI / 2 + st / 2); ctx.stroke();
      const ae = bremst ? -Math.PI / 2 - st / 2 : -Math.PI / 2 + st / 2, ax = gx + Math.cos(ae) * (R + 10), ay = gy + Math.sin(ae) * (R + 10);
      const tang = ae + (bremst ? -Math.PI / 2 : Math.PI / 2);
      ctx.fillStyle = farbe; ctx.beginPath(); ctx.moveTo(ax + Math.cos(tang) * 10, ay + Math.sin(tang) * 10);
      ctx.lineTo(ax + Math.cos(tang + 2.4) * 9, ay + Math.sin(tang + 2.4) * 9); ctx.lineTo(ax + Math.cos(tang - 2.4) * 9, ay + Math.sin(tang - 2.4) * 9); ctx.fill();
      text(bremst ? L.bremst : L.beschl, gx, gy - R - 24, 13, farbe, true);
    } else text(L.konstant, gx, gy - R - 24, 13, '#27ae60', true);
    const n = 60 * f / p;
    text(fmt(n, n < 1000 ? 1 : 0) + ' ' + L.upm, gx, gy + R + 28, 18, '#2c3e50', true);
    text('n = 60 · f / p   (p = ' + p + ')', gx, gy + R + 46, 11, '#7f8c8d');
    text(L.schwung, gx, gy + R + 62, 11, '#7f8c8d');

    // ======================== Frequenz
    const fx = (b2 + BW) / 2, fy = BH * 0.5, fr = Math.min((BW - b2) * 0.4, BH * 0.3);
    const fmin = 48.8, fmax = 51.2, ang = x => Math.PI + (Math.max(fmin, Math.min(fmax, x)) - fmin) / (fmax - fmin) * Math.PI;
    [[fmin, 49.0, '#e74c3c'], [49.0, 49.8, '#f39c12'], [49.8, 50.2, '#27ae60'], [50.2, 51.0, '#f39c12'], [51.0, fmax, '#e74c3c']].forEach(([a, b, c]) => {
      ctx.strokeStyle = c; ctx.lineWidth = 13; ctx.lineCap = 'butt'; ctx.beginPath(); ctx.arc(fx, fy, fr, ang(a), ang(b)); ctx.stroke(); });
    [49, 50, 51].forEach(x => { const a = ang(x); text(fmt(x, 0), fx + Math.cos(a) * (fr - 22), fy + Math.sin(a) * (fr - 22) + 4, 11); });
    const a = ang(f);
    ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 3; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(fx, fy); ctx.lineTo(fx + Math.cos(a) * fr * 0.9, fy + Math.sin(a) * fr * 0.9); ctx.stroke();
    ctx.fillStyle = '#2c3e50'; ctx.beginPath(); ctx.arc(fx, fy, 5, 0, 7); ctx.fill();
    const fFarbe = Math.abs(f - 50) > 1 ? '#c0392b' : (Math.abs(f - 50) > 0.2 ? '#d35400' : '#27ae60');
    text(fmt(f, 3) + ' Hz', fx, fy + 32, 22, fFarbe, true);
    text(ts === null ? L.normal : 't = ' + fmt(ts, ts < 10 ? 1 : 0) + ' s', fx, fy + 52, 12);
    if (ts !== null) text(L.zeitraffer, fx, fy + 67, 11, '#7f8c8d');
    text(L.netzfrequenz, fx, fy - fr - 16, 13, '#2c3e50', true);

    // ======================== Erklärzeile unten
    let st;
    if (ts === null) st = L.st0;
    else if (ts < 2) st = szen === 'aus' ? L.st1a : L.st1l;
    else if (ts < 30) st = L.st2;
    else if (Math.abs(f - 50) > 0.01) st = L.st3;
    else st = L.st4;
    ctx.fillStyle = '#f4f6f7'; rrect(8, BH - 34, BW - 16, 26, 6); ctx.fill();
    text(st, BW / 2, BH - 16, 13, '#2c3e50', true);
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();

// 50 Hz = Drehzahl: Generator dreht synchron zur Netzfrequenz. Nach einem Kraftwerksausfall spielt die Animation
// den simulierten Frequenzverlauf ab (Zeitraffer): Rotor, Zeiger und Leistungsbalken (Schwungmasse, Regelleistung).
// Erwartet globales Objekt F: t, f, traeg, last, fcr, ffr, afrr, abwurf (GW), ausfall (GW), L (Beschriftungen).
(function () {
  const cv = document.getElementById('fv'), ctx = cv.getContext('2d'), bar = document.getElementById('fbar');
  let BW = 900, BH = 360;
  function resize() { const d = window.devicePixelRatio || 1; BW = Math.max(320, cv.clientWidth); BH = cv.clientHeight;
    cv.width = BW * d; cv.height = BH * d; ctx.setTransform(d, 0, 0, d, 0, 0); }
  window.addEventListener('resize', resize); resize();
  const L = F.L, fmt = (v, nk = 0) => v.toLocaleString(L.locale, { minimumFractionDigits: nk, maximumFractionDigits: nk });
  let p = 1, start = null, pause = false, tp = 0, winkel = 0, last = performance.now();
  function knopf(txt, fn) { const b = document.createElement('button'); b.textContent = txt; b.onclick = () => fn(b); bar.appendChild(b); return b; }
  const ka = knopf('⚡ ' + L.ausfall, () => { start = performance.now(); pause = false; });
  ka.classList.add('on');
  knopf('⏯ ' + L.pause, () => { if (!start) return; pause = !pause; if (pause) tp = performance.now(); else start += performance.now() - tp; });
  knopf('↺ ' + L.reset, () => { start = null; });
  const pk = [];
  L.pole.forEach(([pp, txt]) => pk.push(knopf(txt, () => { p = pp; pk.forEach((b, i) => b.classList.toggle('on', L.pole[i][0] === p)); })));
  pk[0].classList.add('on');

  const DAUER = 22000;   // ms Animation für 240 s Simulation
  function simZeit(now) {
    if (!start) return null;
    const u = Math.min(1, ((pause ? tp : now) - start) / DAUER);
    return F.t[F.t.length - 1] * u * u;
  }
  function wert(arr, ts) {
    if (ts === null) return arr === F.f ? 50 : 0;
    let i = 0; while (i < F.t.length - 1 && F.t[i + 1] < ts) i++;
    const a = F.t[i], b = F.t[Math.min(i + 1, F.t.length - 1)], w = b > a ? (ts - a) / (b - a) : 0;
    return arr[i] + (arr[Math.min(i + 1, arr.length - 1)] - arr[i]) * Math.max(0, Math.min(1, w));
  }

  function frame(now) {
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    const ts = simZeit(now), f = wert(F.f, ts);
    ctx.clearRect(0, 0, BW, BH);
    const b1 = BW * 0.36, b2 = BW * 0.66;
    // ---------------- Generator
    const cx = b1 * 0.5, cy = BH * 0.43, R = Math.min(b1 * 0.32, BH * 0.3);
    // sichtbare Drehung: elektrisch 0,5 Hz × f/50 (100-fach verlangsamt), mechanisch geteilt durch Polpaarzahl
    if (!pause) winkel += dt * 2 * Math.PI * 0.5 * (f / 50) / p;
    ctx.fillStyle = '#ecf0f1'; ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(cx, cy, R, 0, 7); ctx.fill(); ctx.stroke();
    for (let k = 0; k < 2 * p; k++) {
      const a0 = winkel + k * Math.PI / p, da = Math.PI / p * 0.8;
      ctx.fillStyle = k % 2 ? '#2e86c1' : '#c0392b';
      ctx.beginPath(); ctx.moveTo(cx, cy); ctx.arc(cx, cy, R * 0.78, a0 - da / 2, a0 + da / 2); ctx.closePath(); ctx.fill();
      if (p <= 4) { ctx.fillStyle = '#fff'; ctx.font = 'bold 13px sans-serif'; ctx.textAlign = 'center';
        ctx.fillText(k % 2 ? 'S' : 'N', cx + Math.cos(a0) * R * 0.55, cy + Math.sin(a0) * R * 0.55 + 5); }
    }
    ctx.fillStyle = '#2c3e50'; ctx.beginPath(); ctx.arc(cx, cy, R * 0.1, 0, 7); ctx.fill();
    const n = 60 * f / p;
    ctx.textAlign = 'center'; ctx.fillStyle = '#2c3e50'; ctx.font = 'bold 20px sans-serif';
    ctx.fillText(fmt(n, n < 1000 ? 1 : 0) + ' ' + L.upm, cx, cy + R + 30);
    ctx.font = '12px sans-serif'; ctx.fillStyle = '#7f8c8d';
    ctx.fillText('n = 60 · f / p   (p = ' + p + ')', cx, cy + R + 48);
    ctx.fillText(L.langsam, cx, 16);
    // ---------------- Frequenzzeiger
    const gx = (b1 + b2) / 2, gy = BH * 0.55, gr = Math.min((b2 - b1) * 0.42, BH * 0.4);
    const fmin = 48.8, fmax = 50.4, ang = v => Math.PI + (Math.max(fmin, Math.min(fmax, v)) - fmin) / (fmax - fmin) * Math.PI;
    [[fmin, 49.0, '#e74c3c'], [49.0, 49.8, '#f39c12'], [49.8, 50.2, '#27ae60'], [50.2, fmax, '#f39c12']].forEach(([a, b, c]) => {
      ctx.strokeStyle = c; ctx.lineWidth = 14; ctx.beginPath(); ctx.arc(gx, gy, gr, ang(a), ang(b)); ctx.stroke(); });
    ctx.fillStyle = '#2c3e50'; ctx.font = '11px sans-serif';
    [49.0, 49.5, 50.0].forEach(v => { const a = ang(v); ctx.fillText(fmt(v, 1), gx + Math.cos(a) * (gr - 24), gy + Math.sin(a) * (gr - 24) + 4); });
    const a = ang(f);
    ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(gx, gy); ctx.lineTo(gx + Math.cos(a) * gr * 0.9, gy + Math.sin(a) * gr * 0.9); ctx.stroke();
    ctx.beginPath(); ctx.arc(gx, gy, 6, 0, 7); ctx.fill();
    ctx.font = 'bold 26px sans-serif'; ctx.fillStyle = f < 49.0 ? '#c0392b' : (f < 49.8 ? '#d35400' : '#27ae60');
    ctx.fillText(fmt(f, 3) + ' Hz', gx, gy + 36);
    ctx.font = '13px sans-serif'; ctx.fillStyle = '#2c3e50';
    ctx.fillText(ts === null ? L.normal : 't = ' + fmt(ts, ts < 10 ? 1 : 0) + ' s  (' + L.zeitraffer + ')', gx, gy + 58);
    // ---------------- Leistungsbalken
    const px = b2 + 20, pw = BW - px - 10, oben = 40, unten = BH - 60, mitte = (oben + unten) / 2;
    const skala = (unten - oben) / 2 / Math.max(F.ausfall * 1.15, 1);
    ctx.textAlign = 'left'; ctx.font = 'bold 13px sans-serif'; ctx.fillStyle = '#2c3e50'; ctx.fillText(L.bilanz, px, 22);
    ctx.strokeStyle = '#7f8c8d'; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(px, mitte); ctx.lineTo(px + pw, mitte); ctx.stroke();
    const bb = Math.min(46, pw * 0.3);
    // Ausfall nach unten
    const aus = ts === null ? 0 : F.ausfall;
    ctx.fillStyle = '#c0392b'; ctx.fillRect(px + 8, mitte, bb, aus * skala);
    ctx.fillStyle = '#2c3e50'; ctx.font = '12px sans-serif'; ctx.fillText(L.fehlt + ' ' + fmt(aus, 1) + ' GW', px + 4, mitte + aus * skala + 16);
    // Ersatz nach oben, gestapelt
    let y = mitte;
    const teile = [['traeg', '#95a5a6', L.traeg], ['last', '#bdc3c7', L.lastreg], ['ffr', '#8e44ad', L.ffr], ['fcr', '#e67e22', L.fcr],
                   ['afrr', '#2e86c1', L.afrr], ['abwurf', '#e74c3c', L.abwurf]];
    const lx = px + bb + 26;
    let ly = oben + 6;
    teile.forEach(([k, c, name]) => {
      const v = Math.max(0, wert(F[k], ts)), h = v * skala;
      ctx.fillStyle = c; ctx.fillRect(px + 8, y - h, bb, h); y -= h;
      if (k === 'ffr' && !F.ffr.some(x => x > 0)) return;
      if (k === 'abwurf' && !F.abwurf.some(x => x > 0)) return;
      ctx.fillStyle = c; ctx.fillRect(lx, ly - 9, 10, 10);
      ctx.fillStyle = '#2c3e50'; ctx.font = '12px sans-serif'; ctx.fillText(name + ': ' + fmt(v, 1) + ' GW', lx + 14, ly); ly += 17;
    });
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();

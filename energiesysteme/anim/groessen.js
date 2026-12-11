// Größenordnungen anschaulich: (a) Zoom durch die Leistungsstufen, (b) was in einer Energiemenge steckt.
// Erwartet globales Objekt C: modus ("leistung" | "energie"), L (Beschriftungen), stufen bzw. kwh.
(function () {
  const cv = document.getElementById('cv'), ctx = cv.getContext('2d');
  const H = 400; let W = 900;
  function resize() { const d = window.devicePixelRatio || 1; W = Math.max(320, cv.clientWidth);
    cv.width = W * d; cv.height = H * d; ctx.setTransform(d, 0, 0, d, 0, 0); }
  resize(); new ResizeObserver(resize).observe(cv);
  const bar = document.getElementById('bar');
  function btn(txt, fn) { const b = document.createElement('button'); b.textContent = txt; b.onclick = () => fn(b); bar.appendChild(b); return b; }
  function text(s, x, y, farbe = '#222', gr = 14, fett = true, anker = 'center') {
    ctx.fillStyle = farbe; ctx.font = `${fett ? 'bold ' : ''}${gr}px sans-serif`; ctx.textAlign = anker; ctx.fillText(s, x, y); }
  const fmt = (x) => x.toLocaleString(C.L.locale, { maximumFractionDigits: x < 10 ? 1 : 0 });

  // ------------------------------------------------------------------------------------------------ Symbole
  function symbol(art, x, y, s) {                      // s = Größe (Höhe in px)
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100); ctx.lineWidth = 4; ctx.strokeStyle = '#2c3e50';
    const P = (pts, f) => { ctx.beginPath(); ctx.moveTo(...pts[0]); for (const p of pts.slice(1)) ctx.lineTo(...p); ctx.closePath(); ctx.fillStyle = f; ctx.fill(); ctx.stroke(); };
    if (art === 'herz') { ctx.fillStyle = '#e74c3c'; ctx.beginPath(); ctx.moveTo(0, 35);
      ctx.bezierCurveTo(-60, -5, -30, -55, 0, -25); ctx.bezierCurveTo(30, -55, 60, -5, 0, 35); ctx.fill(); }
    else if (art === 'kuehl') { P([[-28, -48], [28, -48], [28, 48], [-28, 48]], '#ecf0f1'); ctx.beginPath(); ctx.moveTo(-28, -10); ctx.lineTo(28, -10); ctx.stroke();
      ctx.fillStyle = '#2c3e50'; ctx.fillRect(14, -40, 5, 20); ctx.fillRect(14, 0, 5, 30); }
    else if (art === 'wasch') { P([[-40, -45], [40, -45], [40, 45], [-40, 45]], '#ecf0f1'); ctx.beginPath(); ctx.arc(0, 8, 26, 0, 7); ctx.fillStyle = '#aed6f1'; ctx.fill(); ctx.stroke(); }
    else if (art === 'zug') { P([[-70, -25], [55, -25], [75, 5], [75, 25], [-70, 25]], '#fdfefe'); ctx.fillStyle = '#c0392b'; ctx.fillRect(-70, 8, 145, 6);
      ctx.fillStyle = '#34495e'; for (const xx of [-55, -25, 5, 35]) ctx.fillRect(xx, -15, 20, 12); }
    else if (art === 'kkw') { P([[-60, 50], [-45, -10], [-55, -50], [-5, -50], [-15, -10], [0, 50]], '#d5dbdb');
      ctx.fillStyle = '#ecf0f1'; ctx.beginPath(); ctx.arc(40, 30, 22, Math.PI, 0); ctx.lineTo(62, 50); ctx.lineTo(18, 50); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.fillStyle = 'rgba(189,195,199,.8)'; for (const [dx, dy, r] of [[-30, -62, 14], [-15, -75, 12], [-38, -80, 10]]) { ctx.beginPath(); ctx.arc(dx, dy, r, 0, 7); ctx.fill(); } }
    else if (art === 'damm') { P([[-80, -40], [80, -40], [70, 45], [-70, 45]], '#aab7b8'); ctx.fillStyle = '#5dade2'; ctx.fillRect(-80, -60, 160, 18);
      ctx.strokeStyle = '#ecf0f1'; ctx.lineWidth = 3; for (const xx of [-50, -20, 10, 40]) { ctx.beginPath(); ctx.moveTo(xx, -38); ctx.lineTo(xx, 42); ctx.stroke(); } }
    else if (art === 'de') { P([[-20, -60], [20, -55], [35, -30], [45, 0], [30, 40], [40, 60], [-10, 62], [-40, 45], [-45, 10], [-30, -20], [-40, -45]], '#58d68d');
      ctx.fillStyle = '#f4d03f'; for (const [dx, dy] of [[-10, -30], [15, 0], [-20, 20], [10, 40], [25, -25]]) { ctx.beginPath(); ctx.arc(dx, dy, 5, 0, 7); ctx.fill(); } }
    ctx.restore();
  }

  // ------------------------------------------------------------------------------------------------ (a) Leistung
  if (C.modus === 'leistung') {
    const S = C.stufen; let ia = 0, ib = 1, t0 = performance.now(), auto = false, autoT = 0;
    function zeile(titel) { const z = document.createElement('div'); z.style.cssText = 'display:flex;flex-wrap:wrap;gap:6px;align-items:center;width:100%';
      const l = document.createElement('b'); l.textContent = titel; l.style.minWidth = '110px'; z.appendChild(l); bar.appendChild(z); return z; }
    function knopf(z, txt, fn) { const b = document.createElement('button'); b.textContent = txt; b.onclick = () => fn(b); z.appendChild(b); return b; }
    const zl = zeile(C.L.links || 'Links:'), zr = zeile(C.L.rechts || 'Rechts:');
    const kl = S.map((s, i) => knopf(zl, s.kurz, () => { ia = i; if (ib <= ia) ib = Math.min(ia + 1, S.length - 1); if (ia >= ib) ia = ib - 1; neu(); }));
    const kr = S.map((s, i) => knopf(zr, s.kurz, () => { ib = i; if (ia >= ib) ia = Math.max(ib - 1, 0); if (ib <= ia) ib = ia + 1; neu(); }));
    knopf(zr, '⏵ ' + C.L.auto, () => { auto = !auto; autoT = performance.now(); });
    function neu() { t0 = performance.now(); auto = false; mark(); }
    function mark() { kl.forEach((b, i) => b.classList.toggle('on', i === ia)); kr.forEach((b, i) => b.classList.toggle('on', i === ib)); }
    mark();
    function frame(now) {
      if (auto && now - autoT > 4200) { ib = ib % (S.length - 1) + 1; ia = ib - 1; t0 = now; autoT = now; mark(); }
      const a = S[ia], b = S[ib], n = b.w / a.w, f = Math.min(1, (now - t0) / 2500);
      ctx.fillStyle = '#f8f9fa'; ctx.fillRect(0, 0, W, H);
      // linke Hälfte: n kleine Symbole des vorherigen Objekts füllen sich auf
      const links = W * 0.55, zeigen = Math.min(n, 400), spalten = Math.ceil(Math.sqrt(zeigen * links / (H - 90))),
            zeilen = Math.ceil(zeigen / spalten), zelle = Math.min(links / spalten, (H - 90) / zeilen), sichtbar = Math.floor(zeigen * f);
      for (let i = 0; i < sichtbar; i++) {
        const cx = 20 + (i % spalten + 0.5) * zelle, cy = 60 + (Math.floor(i / spalten) + 0.5) * zelle;
        symbol(a.art, cx, cy, zelle * 0.8);
      }
      text(`${fmt(Math.round(n * f))} × ${a.name}`, links / 2 + 10, 35, '#2c3e50', 18);
      if (n > 400) text(`(${C.L.gezeigt} 400 ${C.L.von} ${fmt(n)})`, links / 2 + 10, H - 10, '#7f8c8d', 12, false);
      // rechte Hälfte: das neue Objekt
      text('=', links + 30, H / 2, '#2c3e50', 40);
      const pul = 1 + 0.03 * Math.sin(now / 300);
      symbol(b.art, links + (W - links) / 2 + 20, H / 2 + 10, 170 * pul * (0.3 + 0.7 * f));
      text(b.name, links + (W - links) / 2 + 20, 50, '#2c3e50', 18);
      text(b.txt, links + (W - links) / 2 + 20, H - 25, '#c0392b', 22);
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
    return;
  }

  // ------------------------------------------------------------------------------------------------ (b) Energie
  const E = C.kwh, MJ = E * 3.6;
  let t0 = performance.now();
  btn('↻ ' + C.L.nochmal, () => { t0 = performance.now(); });
  const hoehe = MJ * 1e6 / (1000 * 9.81), km = E / C.auto_kwh_km, std = E * 1000 / 100, liter = E / 10, wasser = E * 3.6e6 / (4186 * 60);
  function frame(now) {
    const f = Math.min(1, (now - t0) / 4000), e = 1 - Math.pow(1 - f, 3);
    ctx.fillStyle = '#f8f9fa'; ctx.fillRect(0, 0, W, H);
    const sp = W / 4;
    // 1) Kran hebt 1 t
    const x1 = sp * 0.5, boden = H - 60, oben = 70, hz = Math.min(hoehe, 1e9), skal = Math.log10(1 + hz) / Math.log10(1 + Math.max(hz, 400));
    const y = boden - (boden - oben) * e * skal;
    ctx.strokeStyle = '#7f8c8d'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(x1 - 40, boden); ctx.lineTo(x1 - 40, oben - 20); ctx.lineTo(x1 + 30, oben - 20); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(x1 + 20, oben - 20); ctx.lineTo(x1 + 20, y - 18); ctx.stroke();
    ctx.fillStyle = '#34495e'; ctx.fillRect(x1, y - 18, 40, 30); text('1 t', x1 + 20, y + 3, '#fff', 13);
    text(`${fmt(hoehe * e)} m`, x1 + 20, 30, '#2c3e50', 18); text(C.L.heben, x1, H - 30, '#555', 12, false);
    // 2) E-Auto fährt
    const x2 = sp * 1.5, strecke = sp * 0.8;
    ctx.fillStyle = '#bdc3c7'; ctx.fillRect(x2 - strecke / 2, boden - 4, strecke, 8);
    const ax = x2 - strecke / 2 + strecke * e;
    ctx.fillStyle = '#3498db'; ctx.beginPath(); ctx.roundRect(ax - 22, boden - 30, 44, 18, 5); ctx.fill();
    ctx.fillStyle = '#2c3e50'; ctx.beginPath(); ctx.arc(ax - 12, boden - 10, 5, 0, 7); ctx.arc(ax + 12, boden - 10, 5, 0, 7); ctx.fill();
    text(`${fmt(km * e)} km`, x2, 30, '#2c3e50', 18); text(C.L.auto, x2, H - 30, '#555', 12, false);
    // 3) Mensch auf dem Rad (100 W)
    const x3 = sp * 2.5, w = now / 200;
    ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 3;
    for (const dx of [-22, 22]) { ctx.beginPath(); ctx.arc(x3 + dx, boden - 20, 16, 0, 7); ctx.stroke(); }
    ctx.beginPath(); ctx.moveTo(x3 - 22, boden - 20); ctx.lineTo(x3, boden - 45); ctx.lineTo(x3 + 22, boden - 20); ctx.moveTo(x3, boden - 45); ctx.lineTo(x3 - 4, boden - 80);
    ctx.lineTo(x3 + 10, boden - 95); ctx.stroke(); ctx.beginPath(); ctx.arc(x3 + 12, boden - 105, 8, 0, 7); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(x3 - 4, boden - 60); ctx.lineTo(x3 + Math.cos(w) * 10, boden - 30 + Math.sin(w) * 10); ctx.stroke();
    text(`${fmt(std * e)} h`, x3, 30, '#2c3e50', 18); text(C.L.rad, x3, H - 30, '#555', 12, false);
    // 4) Wasser erwärmen (60-l-Badewanne) bzw. Heizöl
    const x4 = sp * 3.5, wanne = 60;
    ctx.fillStyle = '#ecf0f1'; ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 3; ctx.beginPath(); ctx.roundRect(x4 - 50, boden - 45, 100, 45, 12); ctx.fill(); ctx.stroke();
    const dT = wasser * e, rot = Math.min(1, dT / 40);
    ctx.fillStyle = `rgb(${Math.round(93 + 160 * rot)},${Math.round(173 - 90 * rot)},${Math.round(226 - 170 * rot)})`; ctx.fillRect(x4 - 45, boden - 35, 90, 30);
    for (let i = 0; i < 3; i++) { const ph = (now / 900 + i / 3) % 1; ctx.strokeStyle = `rgba(127,140,141,${(1 - ph) * rot})`; ctx.beginPath();
      ctx.moveTo(x4 - 20 + i * 20, boden - 50 - ph * 40); ctx.quadraticCurveTo(x4 - 10 + i * 20, boden - 60 - ph * 40, x4 - 20 + i * 20, boden - 70 - ph * 40); ctx.stroke(); }
    text(`+${fmt(dT)} K`, x4, 30, '#2c3e50', 18); text(C.L.wasser, x4, H - 30, '#555', 12, false);
    text(`≈ ${fmt(liter * e)} ${C.L.oel}`, x4, 55, '#7f8c8d', 12, false);
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();

// Gleichstrom → Wechselstrom → Transformator.
// Ladungen laufen im Gleichstrom stetig im Kreis, im Wechselstrom pendeln sie hin und her (50 Hz, stark verlangsamt).
// Am Transformator kommt nur bei Wechselstrom auf der zweiten Seite etwas an. Rechts ein Oszilloskop.
// Erwartet globales Objekt S mit Beschriftungen L.
(function () {
  const cv = document.getElementById('sv'), ctx = cv.getContext('2d'), bar = document.getElementById('sbar');
  let BW = 900, BH = 320;
  function resize() { const d = window.devicePixelRatio || 1; BW = Math.max(320, cv.clientWidth); BH = cv.clientHeight;
    cv.width = BW * d; cv.height = BH * d; ctx.setTransform(d, 0, 0, d, 0, 0); }
  window.addEventListener('resize', resize); resize();
  const L = S.L;
  let modus = 'dc', t0 = performance.now();
  const MODI = [['dc', L.dc], ['ac', L.ac], ['tdc', L.tdc], ['tac', L.tac]];
  const kn = {};
  MODI.forEach(([k, txt]) => { const b = document.createElement('button'); b.textContent = txt;
    b.onclick = () => { modus = k; t0 = performance.now(); mark(); }; bar.appendChild(b); kn[k] = b; });
  function mark() { Object.entries(kn).forEach(([k, b]) => b.classList.toggle('on', k === modus)); }
  mark();
  const OMEGA = 2 * Math.PI * 0.5;          // Anzeige: 0,5 Hz statt 50 Hz (100-fach verlangsamt)

  function text(s, x, y, gr = 12, farbe = '#2c3e50', fett = false, anker = 'center') {
    ctx.font = (fett ? 'bold ' : '') + gr + 'px sans-serif'; ctx.fillStyle = farbe; ctx.textAlign = anker; ctx.fillText(s, x, y); }

  // Punkt auf einem Rechteck-Umlauf (im Uhrzeigersinn ab oben links)
  function umlauf(x0, y0, x1, y1, s) {
    const w = x1 - x0, h = y1 - y0, U = 2 * (w + h);
    s = ((s % U) + U) % U;
    if (s < w) return [x0 + s, y0];
    if (s < w + h) return [x1, y0 + s - w];
    if (s < 2 * w + h) return [x1 - (s - w - h), y1];
    return [x0, y1 - (s - 2 * w - h)];
  }
  function kreis(x0, y0, x1, y1, offset, aktiv) {
    ctx.strokeStyle = '#5d6d7e'; ctx.lineWidth = 6; ctx.strokeRect(x0, y0, x1 - x0, y1 - y0);
    if (!aktiv) return;
    const U = 2 * ((x1 - x0) + (y1 - y0)), gap = 26;
    ctx.fillStyle = '#f4d03f'; ctx.strokeStyle = '#b7950b'; ctx.lineWidth = 1;
    for (let s = 0; s < U; s += gap) { const [x, y] = umlauf(x0, y0, x1, y1, s + offset);
      ctx.beginPath(); ctx.arc(x, y, 4.5, 0, 7); ctx.fill(); ctx.stroke(); }
  }
  function batterie(x, y) {
    ctx.fillStyle = '#fbfcfd'; ctx.fillRect(x - 30, y - 26, 60, 52);
    ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(x - 24, y - 8); ctx.lineTo(x + 24, y - 8); ctx.stroke();
    ctx.lineWidth = 9; ctx.beginPath(); ctx.moveTo(x - 13, y + 10); ctx.lineTo(x + 13, y + 10); ctx.stroke();
    text('+', x + 36, y - 4, 16, '#c0392b', true); text('−', x + 36, y + 16, 16, '#2e86c1', true);
  }
  function generator(x, y, ts) {
    ctx.fillStyle = '#fff'; ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(x, y, 30, 0, 7); ctx.fill(); ctx.stroke();
    const a = ts * OMEGA;
    ctx.lineWidth = 9; ctx.lineCap = 'butt';
    ctx.strokeStyle = '#c0392b'; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + Math.cos(a) * 21, y + Math.sin(a) * 21); ctx.stroke();
    ctx.strokeStyle = '#2e86c1'; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - Math.cos(a) * 21, y - Math.sin(a) * 21); ctx.stroke();
    ctx.lineCap = 'round'; text('~', x, y + 50, 20, '#2c3e50', true);
  }
  function lampe(x, y, hell) {
    ctx.fillStyle = `rgba(247,220,111,${0.15 + 0.75 * hell})`; ctx.beginPath(); ctx.arc(x, y, 30 + 14 * hell, 0, 7); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(x, y, 20, 0, 7); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(x - 14, y - 14); ctx.lineTo(x + 14, y + 14); ctx.moveTo(x + 14, y - 14); ctx.lineTo(x - 14, y + 14); ctx.stroke();
  }
  function spule(x, y0, y1, windungen, rechts) {
    ctx.strokeStyle = '#b9770e'; ctx.lineWidth = 4;
    const h = (y1 - y0) / windungen;
    for (let i = 0; i < windungen; i++) { ctx.beginPath();
      ctx.ellipse(x, y0 + h * (i + 0.5), 13, h * 0.48, 0, rechts ? -Math.PI / 2 : Math.PI / 2, rechts ? Math.PI / 2 : 3 * Math.PI / 2); ctx.stroke(); }
  }

  function frame(now) {
    const ts = (now - t0) / 1000;
    const d = window.devicePixelRatio || 1, sk = Math.min(BW / 1000, BH / 320), dx = (BW - 1000 * sk) / 2;
    ctx.setTransform(d, 0, 0, d, 0, 0); ctx.fillStyle = '#fbfcfd'; ctx.fillRect(0, 0, BW, BH);
    ctx.setTransform(d * sk, 0, 0, d * sk, d * dx, 0);
    const ac = modus === 'ac' || modus === 'tac', trafo = modus === 'tdc' || modus === 'tac';
    const u = ac ? Math.sin(ts * OMEGA) : 1;                 // Spannung der Quelle (relativ)
    const off = ac ? -38 * Math.cos(ts * OMEGA) : ts * 70;   // Ladungsverschiebung
    let u2 = 0;
    if (!trafo) {
      kreis(110, 55, 560, 245, off, true);
      ac ? generator(110, 150, ts) : batterie(110, 150);
      lampe(560, 150, ac ? u * u : 1);
      text(ac ? L.pendeln : L.fliessen, 335, 35, 13, '#2c3e50', true);
      if (!ac) { ctx.fillStyle = '#e67e22'; ctx.beginPath(); ctx.moveTo(300, 68); ctx.lineTo(370, 68); ctx.lineTo(370, 60); ctx.lineTo(388, 72);
        ctx.lineTo(370, 84); ctx.lineTo(370, 76); ctx.lineTo(300, 76); ctx.fill(); }
      else { const r = Math.cos(ts * OMEGA) > 0 ? 1 : -1; ctx.fillStyle = '#e67e22';
        ctx.beginPath(); ctx.moveTo(335 - 35 * r, 68); ctx.lineTo(335 + 35 * r, 68); ctx.lineTo(335 + 35 * r, 60); ctx.lineTo(335 + 53 * r, 72);
        ctx.lineTo(335 + 35 * r, 84); ctx.lineTo(335 + 35 * r, 76); ctx.lineTo(335 - 35 * r, 76); ctx.fill(); }
    } else {
      // Primärkreis
      kreis(60, 70, 290, 230, off, true);
      ac ? generator(60, 150, ts) : batterie(60, 150);
      // Eisenkern
      ctx.fillStyle = '#aab7b8'; ctx.fillRect(300, 60, 90, 180); ctx.fillStyle = '#fbfcfd'; ctx.fillRect(322, 82, 46, 136);
      spule(300, 90, 210, 6, false); spule(390, 105, 195, 3, true);
      // Magnetfeld im Kern: Pfeile, deren Stärke dem Strom folgt
      const phi = ac ? Math.sin(ts * OMEGA) : 1;
      ctx.strokeStyle = `rgba(142,68,173,${0.25 + 0.6 * Math.abs(phi)})`; ctx.lineWidth = 2 + 4 * Math.abs(phi); ctx.setLineDash([8, 6]);
      ctx.strokeRect(311, 71, 68, 158); ctx.setLineDash([]);
      text(L.magnet, 345, 52, 11, '#8e44ad', true);
      u2 = ac ? Math.cos(ts * OMEGA) : 0;            // Induktion: Spannung folgt der Änderung des Feldes
      kreis(400, 100, 600, 200, ac ? -38 * Math.sin(ts * OMEGA) * 0.9 : 0, ac);
      lampe(600, 150, ac ? u2 * u2 : 0);
      text(L.primaer, 175, 262, 12, '#2c3e50', true); text(L.sekundaer, 500, 228, 12, '#2c3e50', true);
      text(ac ? L.trafo_ok : L.trafo_nichts, 330, 300, 13, ac ? '#27ae60' : '#c0392b', true);
    }
    if (!trafo) text(ac ? L.info_ac : L.info_dc, 335, 290, 13, '#2c3e50', false);
    // Oszilloskop
    const ox = 650, oy = 40, ow = 330, oh = 220, my = oy + oh / 2;
    ctx.fillStyle = '#17202a'; ctx.fillRect(ox, oy, ow, oh);
    ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 1;
    for (let i = 1; i < 4; i++) { ctx.beginPath(); ctx.moveTo(ox, oy + oh * i / 4); ctx.lineTo(ox + ow, oy + oh * i / 4); ctx.stroke(); }
    ctx.strokeStyle = '#566573'; ctx.beginPath(); ctx.moveTo(ox, my); ctx.lineTo(ox + ow, my); ctx.stroke();
    const fkt = (idx, tau) => idx === 1 ? (ac ? Math.sin(tau * OMEGA) : 1) : (trafo && ac ? Math.cos(tau * OMEGA) : 0);
    const kurve = (idx, farbe) => { ctx.strokeStyle = farbe; ctx.lineWidth = 2.5; ctx.beginPath();
      for (let i = 0; i <= 200; i++) { const tau = Math.max(0, ts - 4 + 4 * i / 200); if (ts - 4 + 4 * i / 200 < 0) continue;
        const x = ox + ow - (ts - tau) / 4 * ow, y = my - fkt(idx, tau) * oh * 0.38; i && ctx.lineTo ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }
      ctx.stroke(); };
    kurve(1, '#5dade2'); if (trafo) kurve(2, '#58d68d');
    text(L.oszi, ox + ow / 2, oy - 10, 12, '#2c3e50', true);
    text(L.u1, ox + 8, oy + 16, 11, '#5dade2', true, 'left'); if (trafo) text(L.u2, ox + 8, oy + 32, 11, '#58d68d', true, 'left');
    text(L.zeit, ox + ow / 2, oy + oh + 16, 11, '#7f8c8d');
    text('0', ox - 6, my + 4, 11, '#7f8c8d', false, 'right');
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();

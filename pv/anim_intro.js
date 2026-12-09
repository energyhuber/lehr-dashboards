// Einstieg: Von der Sonne zur Steckdose. Photonen fliegen zum Modul, in der Lupe entstehen
// Elektron-Loch-Paare, Elektronen fließen über Kabel und Wechselrichter zu Haus und Netz.
// Erwartet globales Objekt C mit L (Beschriftungen) und eta (Modulwirkungsgrad).
(function () {
  const cv = document.getElementById('cv'), ctx = cv.getContext('2d');
  const H = 460; let W = 900;
  function resize() { const d = window.devicePixelRatio || 1; W = Math.max(320, cv.clientWidth);
    cv.width = W * d; cv.height = H * d; ctx.setTransform(d, 0, 0, d, 0, 0); }
  resize(); new ResizeObserver(resize).observe(cv);

  const L = C.L;
  let modus = 'sonne', play = true;
  const G_MODUS = { sonne: 1000, wolken: 300, nacht: 0 };
  const bar = document.getElementById('bar');
  const knoepfe = {};
  function btn(key, txt) {
    const b = document.createElement('button'); b.textContent = txt;
    b.onclick = () => { modus = key; for (const k in knoepfe) knoepfe[k].classList.toggle('on', k === key); };
    bar.appendChild(b); knoepfe[key] = b; return b;
  }
  btn('sonne', L.sonne).classList.add('on'); btn('wolken', L.wolken); btn('nacht', L.nacht);
  const pb = document.createElement('button'); pb.textContent = '⏯'; pb.onclick = () => { play = !play; }; bar.appendChild(pb);
  const info = document.createElement('span'); info.style.marginLeft = '10px'; info.style.fontWeight = 'bold'; bar.appendChild(info);

  let G = 1000;                                        // geglättete Einstrahlung
  let photonen = [], elektronen = [], paare = [], wolkenX = 0, zeit = 0, acc = 0, accP = 0;

  function geo() {
    const hx0 = W * 0.42, hx1 = W * 0.70, boden = 400, traufe = 250, first = 150;
    return {
      sonne: [W * 0.10, 70], hx0, hx1, boden, traufe, first,
      // Modul auf der rechten Dachfläche (Parallelogramm)
      mod: [[hx0 + (hx1 - hx0) * 0.55, first + 18], [hx1 - 10, traufe - 12]],
      wr: [W * 0.80, 330], mast: [W * 0.93, 300], lampe: [hx0 + (hx1 - hx0) * 0.35, 320],
      lupe: [W * 0.20, 330, Math.min(85, W * 0.12)],
    };
  }
  function modulPunkt(g, f) {                         // Punkt auf der Moduloberfläche, f in [0,1]
    const [[x1, y1], [x2, y2]] = g.mod; return [x1 + (x2 - x1) * f, y1 + (y2 - y1) * f];
  }
  function kabel(g) {                                  // Elektronenweg: Modul → Wechselrichter → Haus bzw. Netz
    const [x2, y2] = g.mod[1];
    return {
      dc: [[x2, y2], [g.hx1 + 12, y2 + 8], [g.hx1 + 12, g.wr[1]], [g.wr[0] - 28, g.wr[1]]],
      haus: [[g.wr[0] - 28, g.wr[1] + 12], [g.lampe[0] + 12, g.wr[1] + 12], [g.lampe[0] + 12, g.lampe[1] + 14]],
      netz: [[g.wr[0] + 28, g.wr[1]], [g.mast[0], g.wr[1]], [g.mast[0], g.mast[1] - 50]],
    };
  }
  function pfadPunkt(pts, s) {                         // s in Pixeln entlang des Polygonzugs
    for (let i = 0; i < pts.length - 1; i++) {
      const [ax, ay] = pts[i], [bx, by] = pts[i + 1], l = Math.hypot(bx - ax, by - ay);
      if (s <= l) return [ax + (bx - ax) * s / l, ay + (by - ay) * s / l];
      s -= l;
    }
    return null;
  }
  function linie(pts, farbe, b) {
    ctx.strokeStyle = farbe; ctx.lineWidth = b; ctx.lineJoin = 'round';
    ctx.beginPath(); ctx.moveTo(...pts[0]); for (const p of pts.slice(1)) ctx.lineTo(...p); ctx.stroke();
  }
  function text(s, x, y, farbe = '#222', fett = true, gr = 13, anker = 'center') {
    ctx.fillStyle = farbe; ctx.font = `${fett ? 'bold ' : ''}${gr}px sans-serif`; ctx.textAlign = anker; ctx.fillText(s, x, y);
  }

  function zeichne(dt) {
    const g = geo(), nacht = modus === 'nacht';
    // Himmel
    const gr = ctx.createLinearGradient(0, 0, 0, H);
    if (nacht) { gr.addColorStop(0, '#0b1d3a'); gr.addColorStop(1, '#2c3e50'); }
    else if (modus === 'wolken') { gr.addColorStop(0, '#aab7c4'); gr.addColorStop(1, '#e5e8e8'); }
    else { gr.addColorStop(0, '#74b9ff'); gr.addColorStop(1, '#eaf6fb'); }
    ctx.fillStyle = gr; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = nacht ? '#1e3d1e' : '#7cb342'; ctx.fillRect(0, g.boden, W, H - g.boden);
    // Sonne / Mond
    const [sx, sy] = g.sonne;
    if (nacht) {
      ctx.fillStyle = '#f7f9f9'; ctx.beginPath(); ctx.arc(sx, sy, 24, 0, 7); ctx.fill();
      ctx.fillStyle = '#0b1d3a'; ctx.beginPath(); ctx.arc(sx + 10, sy - 6, 21, 0, 7); ctx.fill();
      ctx.fillStyle = '#fff'; for (const [x, y] of [[0.3, 40], [0.5, 90], [0.62, 30], [0.85, 70], [0.95, 120]]) { ctx.fillRect(W * x, y, 2, 2); }
    } else {
      const puls = 1 + 0.05 * Math.sin(zeit * 3);
      ctx.fillStyle = '#ffd43b'; ctx.beginPath(); ctx.arc(sx, sy, 32 * puls, 0, 7); ctx.fill();
      ctx.strokeStyle = '#ffd43b'; ctx.lineWidth = 3;
      for (let k = 0; k < 12; k++) { const w = k * Math.PI / 6 + zeit * 0.3;
        ctx.beginPath(); ctx.moveTo(sx + Math.cos(w) * 40, sy + Math.sin(w) * 40); ctx.lineTo(sx + Math.cos(w) * 52, sy + Math.sin(w) * 52); ctx.stroke(); }
    }
    // Haus
    ctx.fillStyle = '#fdebd0'; ctx.strokeStyle = '#7b7d7d'; ctx.lineWidth = 2;
    ctx.fillRect(g.hx0 + 10, g.traufe, g.hx1 - g.hx0 - 20, g.boden - g.traufe); ctx.strokeRect(g.hx0 + 10, g.traufe, g.hx1 - g.hx0 - 20, g.boden - g.traufe);
    ctx.fillStyle = '#c0392b'; ctx.beginPath(); ctx.moveTo(g.hx0 - 5, g.traufe); ctx.lineTo((g.hx0 + g.hx1) / 2, g.first);
    ctx.lineTo(g.hx1 + 5, g.traufe); ctx.closePath(); ctx.fill();
    // Modul
    const [[m1x, m1y], [m2x, m2y]] = g.mod, dicke = 16;
    ctx.fillStyle = '#1b4f72'; ctx.beginPath(); ctx.moveTo(m1x, m1y); ctx.lineTo(m2x, m2y); ctx.lineTo(m2x - 8, m2y - dicke); ctx.lineTo(m1x - 8, m1y - dicke); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = '#5dade2'; ctx.lineWidth = 1;
    for (let k = 1; k < 6; k++) { const [px, py] = modulPunkt(g, k / 6); ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(px - 8, py - dicke); ctx.stroke(); }
    text(L.modul, (m1x + m2x) / 2 + 40, (m1y + m2y) / 2 - 22, '#1b4f72');
    // Kabel, Wechselrichter, Mast, Lampe
    const k = kabel(g);
    linie(k.dc, '#2c3e50', 3); linie(k.haus, '#2c3e50', 3); linie(k.netz, '#2c3e50', 3);
    ctx.fillStyle = '#ecf0f1'; ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 2;
    ctx.fillRect(g.wr[0] - 28, g.wr[1] - 22, 56, 44); ctx.strokeRect(g.wr[0] - 28, g.wr[1] - 22, 56, 44);
    text('DC → AC', g.wr[0], g.wr[1] + 5, '#2c3e50', true, 11);
    text(L.wr, g.wr[0], g.wr[1] - 30, '#2c3e50', true, 12);
    const [mx, my] = g.mast; ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(mx - 15, g.boden); ctx.lineTo(mx, my - 60); ctx.lineTo(mx + 15, g.boden);
    ctx.moveTo(mx - 12, my - 40); ctx.lineTo(mx + 12, my - 40); ctx.moveTo(mx - 9, my - 15); ctx.lineTo(mx + 9, my - 15); ctx.stroke();
    text(L.netz, mx, my - 70, '#2c3e50', true, 12);
    const hell = Math.min(1, G / 1000);
    const [lx, ly] = g.lampe;
    if (hell > 0.02) { const rg = ctx.createRadialGradient(lx, ly, 2, lx, ly, 50 * hell + 5);
      rg.addColorStop(0, `rgba(255,224,102,${0.9 * hell})`); rg.addColorStop(1, 'rgba(255,224,102,0)');
      ctx.fillStyle = rg; ctx.beginPath(); ctx.arc(lx, ly, 55, 0, 7); ctx.fill(); }
    ctx.fillStyle = hell > 0.02 ? '#ffe066' : '#bdc3c7'; ctx.beginPath(); ctx.arc(lx, ly, 10, 0, 7); ctx.fill();
    ctx.strokeStyle = '#7b7d7d'; ctx.beginPath(); ctx.moveTo(lx, ly - 10); ctx.lineTo(lx, g.traufe); ctx.stroke();
    text(L.haus, (g.hx0 + g.hx1) / 2, g.boden - 12, '#7b4a1e', true, 12);

    // Photonen erzeugen und bewegen
    if (play) {
      acc += dt * G / 1000 * 26;
      while (acc >= 1) { acc -= 1; photonen.push({ f: Math.random(), s: 0, ph: Math.random() * 6 }); }
    }
    photonen = photonen.filter(p => {
      const [zx, zy] = modulPunkt(g, p.f); const dx = zx - 8 - sx, dy = zy - 10 - sy, l = Math.hypot(dx, dy);
      if (play) p.s += dt * 260;
      if (p.s >= l) {                                   // Treffer: Elektron startet (ca. 20 % der Energie → Strom)
        if (Math.random() < 0.6) elektronen.push({ s: 0, weg: Math.random() < 0.55 ? 'haus' : 'netz' });
        return false;
      }
      const x = sx + dx * p.s / l, y = sy + dy * p.s / l, nx = -dy / l, ny = dx / l, a = 4 * Math.sin(p.s / 7 + p.ph);
      ctx.strokeStyle = 'rgba(245,159,0,0.55)'; ctx.lineWidth = 1.5; ctx.beginPath();
      for (let q = 0; q < 6; q++) { const ss = p.s - q * 4, xx = sx + dx * ss / l + nx * 4 * Math.sin(ss / 7 + p.ph), yy = sy + dy * ss / l + ny * 4 * Math.sin(ss / 7 + p.ph);
        if (q === 0) ctx.moveTo(xx, yy); else ctx.lineTo(xx, yy); }
      ctx.stroke(); ctx.fillStyle = '#f59f00'; ctx.beginPath(); ctx.arc(x + nx * a, y + ny * a, 3.5, 0, 7); ctx.fill();
      return true;
    });
    if (!nacht) text(L.photonen, (sx + m1x) / 2 + 10, (sy + m1y) / 2 - 18, '#b9770e', true, 12);
    // Elektronen entlang der Kabel
    elektronen = elektronen.filter(e => {
      if (play) e.s += dt * 120;
      const ldc = k.dc.reduce((a, p, i) => i ? a + Math.hypot(p[0] - k.dc[i - 1][0], p[1] - k.dc[i - 1][1]) : 0, 0);
      let p = e.s < ldc ? pfadPunkt(k.dc, e.s) : pfadPunkt(k[e.weg], e.s - ldc);
      if (!p) return false;
      ctx.fillStyle = e.s < ldc ? '#1c7ed6' : '#f08c00'; ctx.beginPath(); ctx.arc(p[0], p[1], 3.5, 0, 7); ctx.fill();
      return true;
    });

    // Lupe: Elektron-Loch-Paare in der Zelle
    const [lux, luy, lr] = g.lupe;
    ctx.save(); ctx.beginPath(); ctx.arc(lux, luy, lr, 0, 7); ctx.clip();
    ctx.fillStyle = '#d6eaf8'; ctx.fillRect(lux - lr, luy - lr, 2 * lr, lr);
    ctx.fillStyle = '#fadbd8'; ctx.fillRect(lux - lr, luy, 2 * lr, lr);
    ctx.strokeStyle = '#7b7d7d'; ctx.setLineDash([4, 4]); ctx.beginPath(); ctx.moveTo(lux - lr, luy); ctx.lineTo(lux + lr, luy); ctx.stroke(); ctx.setLineDash([]);
    text('n', lux - lr + 16, luy - lr + 34, '#1b4f72', true, 15); text('p', lux - lr + 16, luy + lr - 22, '#922b21', true, 15);
    if (play) { accP += dt * G / 1000 * 3; while (accP >= 1) { accP -= 1; paare.push({ x: lux + (Math.random() - 0.5) * lr * 1.2, t: 0 }); } }
    paare = paare.filter(q => {
      if (play) q.t += dt;
      const ein = Math.min(q.t / 0.5, 1);
      if (q.t < 0.5) {                                   // Photon fällt ein
        ctx.fillStyle = '#f59f00'; ctx.beginPath(); ctx.arc(q.x, luy - lr + ein * (lr - 10), 3.5, 0, 7); ctx.fill(); return true;
      }
      const s = (q.t - 0.5) * 60;
      ctx.fillStyle = '#1c7ed6'; ctx.beginPath(); ctx.arc(q.x - 4, luy - 10 - s, 4, 0, 7); ctx.fill();
      ctx.strokeStyle = '#c0392b'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(q.x + 4, luy + 10 + s, 4, 0, 7); ctx.stroke();
      return s < lr;
    });
    ctx.restore();
    ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(lux, luy, lr, 0, 7); ctx.stroke();
    text(L.lupe, lux, luy - lr - 8, '#2c3e50', true, 12);
    // Wolken
    if (modus === 'wolken') {
      wolkenX = (wolkenX + dt * 25) % (W + 200);
      for (const [ox, oy, f] of [[0, 60, 1], [W * 0.45, 40, 0.8], [W * 0.8, 80, 1.1]]) {
        const x = ((ox + wolkenX) % (W + 200)) - 100;
        ctx.fillStyle = 'rgba(236,240,241,0.95)';
        for (const [dx, dy, r] of [[0, 0, 26], [24, -10, 30], [50, 0, 24], [25, 8, 26]]) { ctx.beginPath(); ctx.arc(x + dx * f, oy + dy * f, r * f, 0, 7); ctx.fill(); }
      }
    }
    // Kennzahlen
    const pel = G * C.eta;
    info.innerHTML = `${L.einstr}: ${Math.round(G)} W/m² → ${L.strom}: ${Math.round(pel)} W/m² (η ≈ ${Math.round(C.eta * 100)} %)`;
  }

  let last = performance.now();
  function frame(now) {
    const dt = Math.min(0.12, (now - last) / 1000); last = now;
    if (play) zeit += dt;
    G += (G_MODUS[modus] - G) * Math.min(1, dt * 2);
    zeichne(dt);
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();

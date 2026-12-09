// Einstieg: Von der Sonne zur Steckdose. Photonen treffen das Modul (sonnenzugewandte Dachseite), Elektronen fließen
// als Gleichstrom zum Wechselrichter und von dort zu Verbrauchern, Batterie und Netz. Klick aufs Modul → Reiter pn-Übergang.
// Erwartet globales Objekt C mit L (Beschriftungen), eta (Modulwirkungsgrad), pn_tab (Text des Ziel-Reiters).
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
  const info = document.createElement('div'); info.style.width = '100%'; info.style.fontWeight = 'bold'; bar.appendChild(info);

  let G = 1000, soc = 0.5, hover = false;
  let photonen = [], elektronen = [], wolkenX = 0, zeit = 0, acc = 0, accBedarf = 0;
  const ZIELE = ['licht', 'tv', 'wasch', 'auto'];
  const BEDARF = 6;                                     // Elektronen pro Sekunde zu den Verbrauchern

  function geo() {
    const hx0 = W * 0.30, hx1 = W * 0.66, boden = 410, traufe = 250, first = 140, mid = (hx0 + hx1) / 2, b = hx1 - hx0;
    const wr = [hx0 + b * 0.16, 292], bus = 336;
    return {
      sonne: [W * 0.08, 62], hx0, hx1, boden, traufe, first, mid, bus, wr,
      // Modul auf der linken, der Sonne zugewandten Dachfläche (von der Traufe zum First)
      mod: [[hx0 + b * 0.04, traufe - 14], [mid - b * 0.08, first + 26]],
      bat: [wr[0], 382], licht: [hx0 + b * 0.45, traufe + 30], tv: [hx0 + b * 0.63, bus + 34],
      wasch: [hx0 + b * 0.85, bus + 36], auto: [W * 0.78, 388], mast: [W * 0.93, 230],
    };
  }
  function modulPunkt(g, f) { const [[x1, y1], [x2, y2]] = g.mod; return [x1 + (x2 - x1) * f, y1 + (y2 - y1) * f]; }
  function wege(g) {                                    // alle AC-Wege beginnen am Knoten N unter dem Wechselrichter
    const N = [g.wr[0], g.bus], [m1x, m1y] = g.mod[0];
    return {
      dc: [[m1x, m1y], [g.hx0 - 8, m1y + 4], [g.hx0 - 8, g.wr[1]], [g.wr[0] - 24, g.wr[1]]],
      wr: [[g.wr[0], g.wr[1] + 18], N],
      bat: [N, [g.bat[0], g.bat[1] - 20]],
      licht: [N, [g.licht[0], g.bus], [g.licht[0], g.licht[1] + 10]],
      tv: [N, [g.tv[0], g.bus], [g.tv[0], g.tv[1] - 16]],
      wasch: [N, [g.wasch[0], g.bus], [g.wasch[0], g.wasch[1] - 22]],
      auto: [N, [g.auto[0] - 30, g.bus], [g.auto[0] - 30, g.auto[1] - 42]],
      netz: [N, [g.mast[0], g.bus], [g.mast[0], g.mast[1] + 8]],
    };
  }
  const umkehr = (p) => [...p].reverse();
  function pfadPunkt(pts, s) {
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
  function text(s, x, y, farbe = '#222', fett = true, gr = 12, anker = 'center') {
    ctx.fillStyle = farbe; ctx.font = `${fett ? 'bold ' : ''}${gr}px sans-serif`; ctx.textAlign = anker; ctx.fillText(s, x, y);
  }
  function starte(quelle, ziel, farbe) {                 // Route: Quelle → Knoten N → Ziel
    const w = wege(geo());
    const route = (quelle === 'wr' ? w.wr : umkehr(w[quelle])).concat(w[ziel].slice(1));
    elektronen.push({ s: 0, route, farbe, ziel });
  }

  // Klick aufs Modul → Reiter pn-Übergang
  function aufModul(x, y) {
    const g = geo(), [[x1, y1], [x2, y2]] = g.mod, dx = x2 - x1, dy = y2 - y1, l2 = dx * dx + dy * dy;
    const f = Math.max(0, Math.min(1, ((x - x1) * dx + (y - y1) * dy) / l2));
    return Math.hypot(x - (x1 + dx * f) + 4, y - (y1 + dy * f) + 5) < 24;
  }
  function pos(ev) { const r = cv.getBoundingClientRect(); return [ev.clientX - r.left, ev.clientY - r.top]; }
  cv.addEventListener('mousemove', (ev) => { hover = aufModul(...pos(ev)); cv.style.cursor = hover ? 'pointer' : 'default'; });
  cv.addEventListener('click', (ev) => {
    if (!aufModul(...pos(ev))) return;
    try {
      const tabs = [...window.parent.document.querySelectorAll('[role="tab"]')];
      const ziel = tabs.find(t => t.innerText.includes(C.pn_tab));
      if (ziel) { ziel.click(); ziel.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
    } catch (e) { /* anderer Ursprung: nichts tun */ }
  });

  function zeichne(dt) {
    const g = geo(), nacht = modus === 'nacht', w = wege(g);
    const gr = ctx.createLinearGradient(0, 0, 0, H);
    if (nacht) { gr.addColorStop(0, '#0b1d3a'); gr.addColorStop(1, '#2c3e50'); }
    else if (modus === 'wolken') { gr.addColorStop(0, '#aab7c4'); gr.addColorStop(1, '#e5e8e8'); }
    else { gr.addColorStop(0, '#74b9ff'); gr.addColorStop(1, '#eaf6fb'); }
    ctx.fillStyle = gr; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = nacht ? '#1e3d1e' : '#7cb342'; ctx.fillRect(0, g.boden, W, H - g.boden);
    const [sx, sy] = g.sonne;
    if (nacht) {
      ctx.fillStyle = '#f7f9f9'; ctx.beginPath(); ctx.arc(sx, sy, 24, 0, 7); ctx.fill();
      ctx.fillStyle = '#0b1d3a'; ctx.beginPath(); ctx.arc(sx + 10, sy - 6, 21, 0, 7); ctx.fill();
      ctx.fillStyle = '#fff'; for (const [x, y] of [[0.3, 40], [0.5, 90], [0.62, 30], [0.85, 70], [0.95, 120]]) ctx.fillRect(W * x, y, 2, 2);
    } else {
      const puls = 1 + 0.05 * Math.sin(zeit * 3);
      ctx.fillStyle = '#ffd43b'; ctx.beginPath(); ctx.arc(sx, sy, 30 * puls, 0, 7); ctx.fill();
      ctx.strokeStyle = '#ffd43b'; ctx.lineWidth = 3;
      for (let k = 0; k < 12; k++) { const a = k * Math.PI / 6 + zeit * 0.3;
        ctx.beginPath(); ctx.moveTo(sx + Math.cos(a) * 38, sy + Math.sin(a) * 38); ctx.lineTo(sx + Math.cos(a) * 50, sy + Math.sin(a) * 50); ctx.stroke(); }
    }
    // Haus
    ctx.fillStyle = '#fdebd0'; ctx.strokeStyle = '#7b7d7d'; ctx.lineWidth = 2;
    ctx.fillRect(g.hx0, g.traufe, g.hx1 - g.hx0, g.boden - g.traufe); ctx.strokeRect(g.hx0, g.traufe, g.hx1 - g.hx0, g.boden - g.traufe);
    ctx.fillStyle = '#c0392b'; ctx.beginPath(); ctx.moveTo(g.hx0 - 15, g.traufe); ctx.lineTo(g.mid, g.first); ctx.lineTo(g.hx1 + 15, g.traufe); ctx.closePath(); ctx.fill();
    // Modul (links, zur Sonne)
    const [[m1x, m1y], [m2x, m2y]] = g.mod, nx = -7, ny = -9;
    ctx.fillStyle = hover ? '#2471a3' : '#1b4f72'; ctx.beginPath(); ctx.moveTo(m1x, m1y); ctx.lineTo(m2x, m2y); ctx.lineTo(m2x + nx, m2y + ny); ctx.lineTo(m1x + nx, m1y + ny); ctx.closePath(); ctx.fill();
    if (hover) { ctx.strokeStyle = '#f59f00'; ctx.lineWidth = 3; ctx.stroke(); }
    ctx.strokeStyle = '#5dade2'; ctx.lineWidth = 1;
    for (let k = 1; k < 6; k++) { const [px, py] = modulPunkt(g, k / 6); ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(px + nx, py + ny); ctx.stroke(); }
    text(L.modul, m2x - 70, m2y - 22, '#1b4f72', true, 12);
    text(L.klick, m2x - 70, m2y - 8, hover ? '#d35400' : '#34495e', false, 11);
    // Leitungen
    linie(w.dc, '#1c7ed6', 3);
    for (const k of ['wr', 'bat', 'licht', 'tv', 'wasch', 'auto', 'netz']) linie(w[k], '#2c3e50', 3);
    // Wechselrichter
    const [wx, wy] = g.wr;
    ctx.fillStyle = '#ecf0f1'; ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 2;
    ctx.fillRect(wx - 24, wy - 18, 48, 36); ctx.strokeRect(wx - 24, wy - 18, 48, 36);
    text('DC', wx - 10, wy - 2, '#1c7ed6', true, 10); text('AC', wx + 10, wy + 12, '#d35400', true, 10);
    ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(wx + 20, wy - 14); ctx.lineTo(wx - 20, wy + 14); ctx.stroke();
    text(L.wr, wx + 30, wy - 8, '#2c3e50', true, 11, 'left');
    // Batterie mit Ladestand
    const [bx, by] = g.bat;
    ctx.fillStyle = '#fff'; ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 2; ctx.fillRect(bx - 16, by - 20, 32, 44); ctx.strokeRect(bx - 16, by - 20, 32, 44);
    ctx.fillStyle = '#2c3e50'; ctx.fillRect(bx - 6, by - 25, 12, 5);
    ctx.fillStyle = soc > 0.2 ? '#2b8a3e' : '#e67e22'; ctx.fillRect(bx - 13, by + 21 - 38 * soc, 26, 38 * soc);
    text(`${L.batterie} ${Math.round(soc * 100)} %`, bx + 22, by + 20, '#2b8a3e', true, 11, 'left');
    // Licht
    const [lx, ly] = g.licht, rg = ctx.createRadialGradient(lx, ly, 2, lx, ly, 48);
    rg.addColorStop(0, 'rgba(255,224,102,0.9)'); rg.addColorStop(1, 'rgba(255,224,102,0)');
    ctx.fillStyle = rg; ctx.beginPath(); ctx.arc(lx, ly, 50, 0, 7); ctx.fill();
    ctx.fillStyle = '#ffe066'; ctx.beginPath(); ctx.arc(lx, ly, 9, 0, 7); ctx.fill();
    text(L.licht, lx, ly - 14, '#7b4a1e', true, 11);
    // Fernseher
    const [tx, ty] = g.tv;
    ctx.fillStyle = '#2c3e50'; ctx.fillRect(tx - 22, ty - 16, 44, 28); ctx.fillRect(tx - 3, ty + 12, 6, 8);
    ctx.fillStyle = `hsl(${(zeit * 60) % 360},60%,${55 + 10 * Math.sin(zeit * 7)}%)`; ctx.fillRect(tx - 19, ty - 13, 38, 22);
    text(L.tv, tx, ty + 34, '#7b4a1e', true, 11);
    // Waschmaschine
    const [qx, qy] = g.wasch;
    ctx.fillStyle = '#fdfefe'; ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 2; ctx.fillRect(qx - 20, qy - 22, 40, 44); ctx.strokeRect(qx - 20, qy - 22, 40, 44);
    ctx.fillStyle = '#aed6f1'; ctx.beginPath(); ctx.arc(qx, qy + 3, 12, 0, 7); ctx.fill(); ctx.stroke();
    ctx.strokeStyle = '#1b4f72'; ctx.beginPath(); ctx.moveTo(qx, qy + 3); ctx.lineTo(qx + Math.cos(zeit * 6) * 10, qy + 3 + Math.sin(zeit * 6) * 10); ctx.stroke();
    text(L.wasch, qx, qy + 36, '#7b4a1e', true, 11);
    // Wallbox und E-Auto
    const [ax, ay] = g.auto;
    ctx.fillStyle = '#34495e'; ctx.fillRect(ax - 38, ay - 42, 16, 30);
    ctx.fillStyle = '#58d68d'; ctx.fillRect(ax - 35, ay - 38, 10, 6);
    ctx.fillStyle = '#3498db'; ctx.beginPath(); ctx.moveTo(ax - 12, ay + 14); ctx.lineTo(ax - 12, ay - 4); ctx.lineTo(ax + 2, ay - 18);
    ctx.lineTo(ax + 34, ay - 18); ctx.lineTo(ax + 48, ay - 4); ctx.lineTo(ax + 56, ay - 2); ctx.lineTo(ax + 56, ay + 14); ctx.closePath(); ctx.fill();
    ctx.fillStyle = '#d6eaf8'; ctx.fillRect(ax + 6, ay - 14, 12, 10); ctx.fillRect(ax + 22, ay - 14, 12, 10);
    ctx.fillStyle = '#2c3e50'; ctx.beginPath(); ctx.arc(ax + 2, ay + 14, 7, 0, 7); ctx.arc(ax + 42, ay + 14, 7, 0, 7); ctx.fill();
    ctx.strokeStyle = '#2c3e50'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(ax - 30, ay - 12); ctx.quadraticCurveTo(ax - 22, ay + 6, ax - 12, ay); ctx.stroke();
    text(L.eauto, ax + 10, ay - 50, nacht ? '#ecf0f1' : '#2c3e50', true, 11);
    // Strommast
    const [mx, my] = g.mast; ctx.strokeStyle = nacht ? '#bdc3c7' : '#2c3e50'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(mx - 15, g.boden); ctx.lineTo(mx, my - 10); ctx.lineTo(mx + 15, g.boden);
    ctx.moveTo(mx - 14, my + 8); ctx.lineTo(mx + 14, my + 8); ctx.moveTo(mx - 10, my + 40); ctx.lineTo(mx + 10, my + 40); ctx.stroke();
    text(L.netz, mx, my - 18, nacht ? '#ecf0f1' : '#2c3e50', true, 12);

    // Bilanz: Defizit aus Batterie bzw. Netz
    const pvRate = G / 1000 * 14;
    if (play) {
      acc += dt * G / 1000 * 26;
      while (acc >= 1) { acc -= 1; photonen.push({ f: Math.random(), s: 0, ph: Math.random() * 6 }); }
      const defizit = BEDARF - pvRate;
      if (defizit > 0) {
        accBedarf += dt * defizit;
        while (accBedarf >= 1) { accBedarf -= 1;
          const ziel = ZIELE[Math.floor(Math.random() * ZIELE.length)];
          if (soc > 0.02) { starte('bat', ziel, '#2b8a3e'); soc = Math.max(0, soc - 0.004); }
          else starte('netz', ziel, '#7f8c8d');
        }
      }
    }
    // Photonen
    photonen = photonen.filter(p => {
      const [zx, zy] = modulPunkt(g, p.f), dx = zx - 4 - sx, dy = zy - 5 - sy, l = Math.hypot(dx, dy);
      if (play) p.s += dt * 260;
      if (p.s >= l) { if (Math.random() < 0.54) elektronen.push({ s: 0, route: w.dc, farbe: '#1c7ed6', ziel: 'wr' }); return false; }
      const nxx = -dy / l, nyy = dx / l;
      ctx.strokeStyle = 'rgba(245,159,0,0.55)'; ctx.lineWidth = 1.5; ctx.beginPath();
      for (let q = 0; q < 6; q++) { const ss = p.s - q * 4, a = 4 * Math.sin(ss / 7 + p.ph);
        const xx = sx + dx * ss / l + nxx * a, yy = sy + dy * ss / l + nyy * a; if (q === 0) ctx.moveTo(xx, yy); else ctx.lineTo(xx, yy); }
      ctx.stroke();
      const a = 4 * Math.sin(p.s / 7 + p.ph);
      ctx.fillStyle = '#f59f00'; ctx.beginPath(); ctx.arc(sx + dx * p.s / l + nxx * a, sy + dy * p.s / l + nyy * a, 3.5, 0, 7); ctx.fill();
      return true;
    });
    if (!nacht) text(L.photonen, (sx + m2x) / 2 + 20, (sy + m2y) / 2 - 24, '#b9770e', true, 12);
    // Elektronen
    elektronen = elektronen.filter(e => {
      if (play) e.s += dt * 120;
      const p = pfadPunkt(e.route, e.s);
      if (!p) {
        if (e.ziel === 'wr') {                          // am Wechselrichter: DC → AC, Ziel wählen
          let ziel;
          if (Math.random() < Math.min(1, BEDARF / Math.max(pvRate, 0.01))) ziel = ZIELE[Math.floor(Math.random() * ZIELE.length)];
          else if (soc < 0.98) { ziel = 'bat'; soc = Math.min(1, soc + 0.004); }
          else ziel = 'netz';
          starte('wr', ziel, '#f08c00');
        }
        return false;
      }
      ctx.fillStyle = e.farbe; ctx.beginPath(); ctx.arc(p[0], p[1], 3.5, 0, 7); ctx.fill();
      return true;
    });
    // Wolken
    if (modus === 'wolken') {
      wolkenX = (wolkenX + dt * 25) % (W + 200);
      for (const [ox, oy, f] of [[0, 60, 1], [W * 0.45, 40, 0.8], [W * 0.8, 80, 1.1]]) {
        const x = ((ox + wolkenX) % (W + 200)) - 100;
        ctx.fillStyle = 'rgba(236,240,241,0.95)';
        for (const [dx, dy, r] of [[0, 0, 26], [24, -10, 30], [50, 0, 24], [25, 8, 26]]) { ctx.beginPath(); ctx.arc(x + dx * f, oy + dy * f, r * f, 0, 7); ctx.fill(); }
      }
    }
    // Legende
    const leg = [['#f59f00', L.photonen], ['#1c7ed6', 'DC'], ['#f08c00', 'AC (PV)'], ['#2b8a3e', L.batterie], ['#7f8c8d', L.netz]];
    ctx.fillStyle = 'rgba(255,255,255,0.85)'; ctx.fillRect(8, H - 30, 470, 22);
    leg.forEach(([f, s], i) => { ctx.fillStyle = f; ctx.beginPath(); ctx.arc(20 + i * 92, H - 19, 5, 0, 7); ctx.fill(); text(s, 30 + i * 92, H - 15, '#222', false, 11, 'left'); });
    // Kennzahlen
    const pel = G * C.eta, rest = pvRate - BEDARF;
    let zustand;
    if (rest > 0.3) zustand = soc < 0.98 ? L.laden : L.einsp;
    else if (rest < -0.3) zustand = soc > 0.02 ? L.entladen : L.bezug;
    else zustand = L.deckt;
    info.innerHTML = `${L.einstr}: ${Math.round(G)} W/m² → ${L.strom}: ${Math.round(pel)} W/m² (η ≈ ${Math.round(C.eta * 100)} %) · ${zustand}`;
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

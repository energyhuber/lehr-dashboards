// Warming Stripes als Animation: Jahr für Jahr ein Farbstreifen, Kurve, Jahreszahl und Thermometer laufen mit.
// Erwartet globales Objekt K: jahre, werte (°C ggü. 1850–1900), szen {name: [jahre, werte]}, L (Beschriftungen).
(function () {
  const cv = document.getElementById('kv'), ctx = cv.getContext('2d'), bar = document.getElementById('kbar');
  let W = 800, H = 380;
  function resize() { const d = window.devicePixelRatio || 1; W = Math.max(320, cv.clientWidth); H = cv.clientHeight;
    cv.width = W * d; cv.height = H * d; ctx.setTransform(d, 0, 0, d, 0, 0); }
  window.addEventListener('resize', resize); resize();

  // Farbskala wie bei den Warming Stripes: blau (kühl) – weiß – rot (warm) – dunkelrot
  const STOPS = [[-0.4, [8, 48, 107]], [0.0, [107, 174, 214]], [0.35, [247, 247, 247]], [0.8, [252, 146, 114]],
                 [1.3, [203, 24, 29]], [2.0, [103, 0, 13]], [3.5, [40, 0, 5]]];
  function farbe(v) {
    if (v <= STOPS[0][0]) return `rgb(${STOPS[0][1]})`;
    for (let i = 1; i < STOPS.length; i++) if (v <= STOPS[i][0]) {
      const [a, ca] = STOPS[i - 1], [b, cb] = STOPS[i], f = (v - a) / (b - a);
      return `rgb(${ca.map((c, j) => Math.round(c + (cb[j] - c) * f)).join(',')})`;
    }
    return `rgb(${STOPS[STOPS.length - 1][1]})`;
  }
  const fmt = (v, nk = 1) => v.toLocaleString(K.L.locale, { minimumFractionDigits: nk, maximumFractionDigits: nk });

  // Reihe zusammensetzen: Messung + gewähltes Szenario
  let szen = null, t0 = performance.now(), pause = false, tp = 0;
  function reihe() {
    const j = K.jahre.slice(), w = K.werte.slice();
    if (szen) { const [sj, sw] = K.szen[szen]; sj.forEach((x, i) => { if (x > j[j.length - 1]) { j.push(x); w.push(sw[i]); } }); }
    return [j, w];
  }
  function knopf(txt, fn) { const b = document.createElement('button'); b.textContent = txt; b.onclick = () => fn(b); bar.appendChild(b); return b; }
  const kn = [];
  kn.push(knopf('↻ ' + K.L.nochmal, () => { t0 = performance.now(); pause = false; }));
  kn.push(knopf('⏯ ' + K.L.pause, () => { pause = !pause; if (pause) tp = performance.now(); else t0 += performance.now() - tp; }));
  const sk = Object.keys(K.szen).map(n => knopf(K.L.bis2100 + ': ' + n, (b) => { szen = szen === n ? null : n; t0 = performance.now(); pause = false; mark(); }));
  function mark() { sk.forEach((b, i) => b.classList.toggle('on', Object.keys(K.szen)[i] === szen)); }

  function frame(now) {
    const [j, w] = reihe(), n = j.length;
    const dauer = 9000 * n / K.jahre.length;
    const zeit = pause ? tp : now;
    const f = Math.min(1, (zeit - t0) / dauer), k = Math.max(1, Math.floor(f * n));
    ctx.clearRect(0, 0, W, H);
    const li = 10, re = W - 130, ob = 50, un = H - 40, sw = (re - li) / n;
    // Streifen
    for (let i = 0; i < k; i++) { ctx.fillStyle = farbe(w[i]); ctx.fillRect(li + i * sw, ob, Math.ceil(sw) + 0.5, un - ob); }
    ctx.strokeStyle = '#ced4da'; ctx.strokeRect(li, ob, re - li, un - ob);
    // Kurve (weiß mit Schatten)
    const vmin = -0.5, vmax = szen ? 3.2 : 1.8, yv = v => un - (v - vmin) / (vmax - vmin) * (un - ob);
    ctx.beginPath(); for (let i = 0; i < k; i++) { const x = li + (i + 0.5) * sw, y = yv(w[i]); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }
    ctx.lineWidth = 4; ctx.strokeStyle = 'rgba(0,0,0,.35)'; ctx.stroke(); ctx.lineWidth = 2; ctx.strokeStyle = '#fff'; ctx.stroke();
    // 1,5-°C-Linie
    ctx.setLineDash([6, 4]); ctx.strokeStyle = '#212529'; ctx.lineWidth = 1.5; ctx.beginPath();
    ctx.moveTo(li, yv(1.5)); ctx.lineTo(re, yv(1.5)); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = '#212529'; ctx.font = 'bold 12px sans-serif'; ctx.textAlign = 'left'; ctx.fillText(K.L.paris, li + 6, yv(1.5) - 6);
    if (n > K.jahre.length) {           // Grenze Messung / Szenario
      const xg = li + K.jahre.length * sw; ctx.strokeStyle = '#495057'; ctx.beginPath(); ctx.moveTo(xg, ob - 6); ctx.lineTo(xg, un + 6); ctx.stroke();
      ctx.font = '12px sans-serif'; ctx.textAlign = 'left'; ctx.fillStyle = '#495057'; ctx.fillText(K.L.szenario, xg + 4, ob - 8);
    }
    // Achsenbeschriftung
    ctx.fillStyle = '#495057'; ctx.font = '12px sans-serif'; ctx.textAlign = 'center';
    for (let i = 0; i < n; i++) if (j[i] % 25 === 0) ctx.fillText(j[i], li + (i + 0.5) * sw, un + 16);
    // Jahr und Wert groß
    const jahr = j[k - 1], wert = w[k - 1];
    ctx.textAlign = 'left'; ctx.fillStyle = '#212529'; ctx.font = 'bold 30px sans-serif'; ctx.fillText(jahr, li, 36);
    ctx.fillStyle = farbe(Math.max(wert, 0.9)); ctx.font = 'bold 30px sans-serif';
    ctx.fillText((wert >= 0 ? '+' : '−') + fmt(Math.abs(wert)) + ' °C', li + 95, 36);
    // Thermometer
    const tx = W - 70, tob = ob + 10, tun = un - 30, tv = v => tun - (Math.max(v, vmin) - vmin) / (vmax - vmin) * (tun - tob);
    ctx.fillStyle = '#f1f3f5'; ctx.strokeStyle = '#495057'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.roundRect(tx - 11, tob - 6, 22, tun - tob + 12, 11); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.arc(tx, tun + 14, 18, 0, 2 * Math.PI); ctx.fillStyle = farbe(Math.max(wert, 0.9)); ctx.fill(); ctx.stroke();
    ctx.fillRect(tx - 6, tv(wert), 12, tun + 6 - tv(wert));
    ctx.font = '11px sans-serif'; ctx.fillStyle = '#495057'; ctx.textAlign = 'right';
    [0, 1, 1.5, 2, 3].filter(v => v <= vmax).forEach(v => { ctx.fillText(fmt(v, v % 1 ? 1 : 0) + ' °C', tx - 16, tv(v) + 4);
      ctx.beginPath(); ctx.moveTo(tx - 11, tv(v)); ctx.lineTo(tx - 4, tv(v)); ctx.stroke(); });
    requestAnimationFrame(frame);
  }
  mark(); requestAnimationFrame(frame);
})();

"""Rechenmodelle und Schemata für die Seite Stromnetz.

Alle Zahlen sind gerundete Lehrwerte zur Veranschaulichung (keine Netzplanung).
"""

import numpy as np

from kurs import t
from schemata import DUNKEL, _haus, _mast, _svg, _text, _wolken

RHO_AL = 0.0286          # Ω·mm²/m
SPANNUNGEN = [0.4, 20, 110, 380]   # kV


# ================================================================================================ Hochspannung
def leitungsverluste(p_mw, l_km, a_mm2, u_kv):
    """Drehstrom, cos φ = 1. Gibt Strom (A), Verlustanteil (-) und nötigen Querschnitt für 5 % Verlust (mm²)."""
    u = np.asarray(u_kv, dtype=float) * 1e3
    p = p_mw * 1e6
    r = RHO_AL * l_km * 1e3 / a_mm2
    strom = p / (np.sqrt(3) * u)
    anteil = p * r / u ** 2
    a_noetig = RHO_AL * l_km * 1e3 * p / (0.05 * u ** 2)
    return strom, anteil, a_noetig


# ================================================================================================ Gleichzeitigkeit
GERAETE = {  # Spitzenleistung kW, Gleichzeitigkeit für sehr viele Häuser
    "haus": (12.0, 0.08),
    "wp": (3.0, 0.85),
    "wb": (11.0, 0.25),
}


def gleichzeitig(n, p_max, g_inf):
    n = np.asarray(n, dtype=float)
    return n * p_max * (g_inf + (1 - g_inf) * n ** -0.75)


def spitzenlast(n, wp=False, wb=False, dimm=False):
    s = gleichzeitig(n, *GERAETE["haus"])
    if wp:
        s = s + gleichzeitig(n, *GERAETE["wp"])
    if wb:
        p_wb = 4.2 if dimm else GERAETE["wb"][0]
        s = s + gleichzeitig(n, p_wb, GERAETE["wb"][1] if not dimm else 0.6)
    return s


# ================================================================================================ Straßenzug (NS-Strang)
KABEL = {"NAYY 4×150": (0.206, 0.080, 275), "NAYY 4×240": (0.125, 0.079, 364)}


def strang(n, laenge_m, kabel, pv_kwp, pv_anteil, begrenzung, blind, wp_anteil, wb_anteil, p14a, ront, trafo_kva,
           straenge=2):
    """Spannungsprofil eines Strahlennetzes mit n gleichen Hausanschlüssen, Mittag (PV) und Abend (Last).

    Gibt dict mit x (m), u_mittag, u_abend (V Strang, Bezug 230 V), Kabel- und Trafoauslastung (-).
    """
    r_, x_, i_max = KABEL[kabel]
    d = laenge_m / n / 1000                     # km je Abschnitt
    erg = {"x": np.arange(0, n + 1) * laenge_m / n}
    einsp = pv_kwp * min(0.7, 0.6 if begrenzung else 1.0)
    faelle = {
        # P je Haus (kW, + = Bezug), Q je Haus (kvar, + = induktiv/Bezug), Trafospannung (pu)
        "mittag": (0.3 - pv_anteil * einsp, (pv_anteil * einsp * 0.484 if blind else 0.0) + 0.05,
                   0.97 if ront else 1.04),
        "abend": (1.5 + wp_anteil * 3.0 + wb_anteil * (2.5 if p14a else 5.0), None, 1.03 if ront else 0.98),
    }
    for fall, (p, q, u0) in faelle.items():
        if q is None:
            q = 0.33 * p
        p_seg = p * np.arange(n, 0, -1)             # kW im Abschnitt 1..n
        q_seg = q * np.arange(n, 0, -1)
        du = (p_seg * 1e3 * r_ * d + q_seg * 1e3 * x_ * d) / 400.0   # V (Außenleiter)
        u = u0 - np.concatenate([[0], np.cumsum(du)]) / 400.0
        erg["u_" + fall] = 230 * u
        s1 = np.hypot(p_seg[0], q_seg[0])
        erg["kabel_" + fall] = s1 * 1e3 / (np.sqrt(3) * 400 * u0) / i_max
        erg["trafo_" + fall] = straenge * s1 / trafo_kva
    return erg


def strang_ok(e, fall):
    u = e["u_" + fall]
    return u.max() <= 253 and u.min() >= 207 and e["kabel_" + fall] <= 1 and e["trafo_" + fall] <= 1


def aufnahme_pv(**kw):
    """Größte PV-Leistung je Haus (kWp), bei der der Mittag im Rahmen bleibt."""
    best = 0.0
    for kwp in np.arange(0, 60.01, 0.5):
        kw["pv_kwp"] = kwp
        if not strang_ok(strang(**kw), "mittag"):
            break
        best = kwp
    return best


def aufnahme_wb(**kw):
    """Größter Wallbox-Anteil (%), bei dem der Abend im Rahmen bleibt."""
    best = 0
    for a in range(0, 101, 5):
        kw["wb_anteil"] = a / 100
        if not strang_ok(strang(**kw), "abend"):
            break
        best = a
    return best


# ================================================================================================ Punkt zu Punkt (Nord → Süd)
LAST_NORD = 3.0          # GW eigener Verbrauch im Norden
GW_JE_KREIS = 1.5        # GW, die ein 380-kV-Stromkreis dauerhaft sicher trägt (Lehrwert)


def transport(wind, last_sued, kreise, ausfall):
    """Gibt dict: Wunsch-Transport, möglicher Transport, Fluss, Abregelung (Redispatch), Gas im Süden, (n-1)-Reserve."""
    wunsch = min(max(wind - LAST_NORD, 0.0), last_sued)
    aktiv = kreise - (1 if ausfall else 0)
    kap = GW_JE_KREIS * aktiv
    fluss = min(wunsch, kap)
    return dict(wunsch=wunsch, kap=kap, aktiv=aktiv, fluss=fluss, redispatch=wunsch - fluss, gas=last_sued - fluss,
                n1_ok=wunsch <= GW_JE_KREIS * (kreise - 1), je_kreis=fluss / aktiv if aktiv else 0.0)


def _trafo(cx, cy, oben, unten, dx=0):
    """Umspannwerk: Zaun, zwei überlappende Wicklungskreise, Spannungen darunter."""
    return (f'<rect x="{cx - 34}" y="{cy - 30}" width="68" height="60" rx="6" fill="#f4f6f7" stroke="#95a5a6" '
            f'stroke-width="1.5" stroke-dasharray="4 3"/>'
            f'<circle cx="{cx - 9}" cy="{cy}" r="15" fill="none" stroke="{DUNKEL}" stroke-width="2.5"/>'
            f'<circle cx="{cx + 9}" cy="{cy}" r="15" fill="none" stroke="#c0392b" stroke-width="2.5"/>'
            + _text(cx + dx, cy - 52, oben, groesse=12, fett=True) + _text(cx + dx, cy - 38, unten, groesse=11, farbe="#566573"))


def _pylon(x, ys, basis):
    top = min(ys) - 14
    s = (f'<path d="M {x - 16} {basis} L {x - 4} {top} L {x + 4} {top} L {x + 16} {basis} '
         f'M {x - 12} {basis - 30} L {x + 9} {top + 30} M {x + 12} {basis - 30} L {x - 9} {top + 30}" '
         f'fill="none" stroke="#b2babb" stroke-width="2"/>')
    for y in ys:
        s += f'<line x1="{x - 22}" y1="{y}" x2="{x + 22}" y2="{y}" stroke="#b2babb" stroke-width="2"/>'
    return s


def leitung_svg(e, kreise, ausfall, fmt, namen):
    """A → B: Windpark – Umspannwerk hoch – 380-kV-Stromkreise – Umspannwerk runter – Stadt; Gaskraftwerk im Süden."""
    s, basis = "", 235
    ys = [120 + 40 * i - 20 * (kreise - 1) for i in range(kreise)]
    fliesst = e["fluss"] > 0.01
    # Masten hinter den Seilen
    for x in (360, 500, 640):
        s += _pylon(x, ys, basis)
    # Norden: Windräder und Sammelleitung zum Umspannwerk
    for i, (x, h) in enumerate([(25, 70), (80, 88), (135, 70)]):
        s += (f'<line x1="{x}" y1="{basis}" x2="{x}" y2="{basis - h}" stroke="#7f8c8d" stroke-width="3"/>'
              f'<g transform="translate({x},{basis - h})"><g class="rotor" style="animation:skrot {1.4 + 0.3 * i}s linear infinite">'
              f'<line x1="0" y1="0" x2="0" y2="-25" stroke="#95a5a6" stroke-width="3"/>'
              f'<line x1="0" y1="0" x2="21.7" y2="12.5" stroke="#95a5a6" stroke-width="3"/>'
              f'<line x1="0" y1="0" x2="-21.7" y2="12.5" stroke="#95a5a6" stroke-width="3"/></g>'
              f'<circle r="3" fill="{DUNKEL}"/></g>')
    d = f"M 25 {basis - 8} L 196 {basis - 8} L 196 150"
    s += f'<path d="{d}" fill="none" stroke="#7f8c8d" stroke-width="3"/>' + (f'<path class="fl" d="{d}" fill="none"/>' if e["wunsch"] > 0.01 else "")
    s += _text(160, basis - 14, namen["mv"], groesse=11, farbe="#566573")
    if e["redispatch"] > 0.05:
        s += _text(80, 105, namen["abgeregelt"], groesse=13, fett=True, farbe="#c0392b")
    # Sammelschienen
    s += (f'<line x1="250" y1="{min(ys) - 6}" x2="250" y2="{max(ys) + 6}" stroke="{DUNKEL}" stroke-width="4"/>'
          f'<line x1="750" y1="{min(ys) - 6}" x2="750" y2="{max(ys) + 6}" stroke="{DUNKEL}" stroke-width="4"/>'
          f'<line x1="230" y1="120" x2="250" y2="120" stroke="{DUNKEL}" stroke-width="3"/>'
          f'<line x1="750" y1="120" x2="770" y2="120" stroke="{DUNKEL}" stroke-width="3"/>')
    # Stromkreise
    for i, y in enumerate(ys):
        if ausfall and i == kreise - 1:
            s += (f'<line x1="250" y1="{y}" x2="750" y2="{y}" stroke="#bbb" stroke-width="5" stroke-dasharray="10 8"/>'
                  + _text(570, y + 7, "✗", groesse=24, fett=True, farbe="#c0392b"))
            continue
        last = e["je_kreis"] / GW_JE_KREIS
        farbe = "#27ae60" if last < 0.7 else ("#e67e22" if last < 0.999 else "#c0392b")
        d = f"M 250 {y} L 750 {y}"
        s += f'<path d="{d}" stroke="{farbe}" stroke-width="{4 + 5 * last:.1f}" stroke-linecap="round"/>'
        if fliesst:
            s += f'<path class="fl" d="{d}"/>'
        s += _text(430, y - 9, f"{fmt(e['je_kreis'], 1)} GW · {last * 100:.0f} %", groesse=12, fett=True, farbe=farbe)
    # Umspannwerke
    s += _trafo(200, 120, namen["uw"], namen["hoch"], -14) + _trafo(800, 120, namen["uw"], namen["runter"], 14)
    # Süden: 110 kV zur Stadt, Gaskraftwerk an der Sammelschiene
    d = f"M 834 120 L 850 120 L 850 {basis - 8} L 990 {basis - 8}"
    s += f'<path d="{d}" fill="none" stroke="#7f8c8d" stroke-width="3"/><path class="fl" d="{d}" fill="none"/>'
    s += _text(925, 125, namen["hv"], groesse=11, farbe="#566573")
    for x, h in [(870, 60), (898, 85), (926, 50), (952, 70)]:
        s += f'<rect x="{x}" y="{basis - 8 - h}" width="24" height="{h}" fill="#aab7b8" stroke="{DUNKEL}" stroke-width="1.2"/>'
    s += (f'<rect x="700" y="{basis - 40}" width="40" height="40" fill="#bdc3c7" stroke="{DUNKEL}" stroke-width="1.2"/>'
          f'<rect x="726" y="{basis - 72}" width="9" height="33" fill="#95a5a6"/>'
          f'<path d="M 740 {basis - 20} L 750 {basis - 20} L 750 {max(ys) + 6}" fill="none" stroke="#7f8c8d" stroke-width="3"/>')
    if e["gas"] > 0.05:
        s += _wolken(730, basis - 84, 7) + f'<path class="fl" d="M 740 {basis - 20} L 750 {basis - 20} L 750 {max(ys) + 6}" fill="none"/>'
    s += _text(720, basis + 14, namen["gas"], groesse=11, farbe="#566573")
    s += (_text(100, basis + 32, namen["nord"], groesse=15, fett=True) + _text(100, basis + 50, namen["nord2"], groesse=12)
          + _text(910, basis + 32, namen["sued"], groesse=15, fett=True) + _text(910, basis + 50, namen["sued2"], groesse=12)
          + _text(500, basis + 32, namen["mitte"], groesse=12, farbe="#566573"))
    css = "<style>@keyframes skrot{to{transform:rotate(360deg)}}</style>"
    return _svg(css + f'<g transform="translate(0,-28)">{s}</g>', 1000, 262)


# ================================================================================================ Frequenz
def frequenz(ausfall_gw, anteil_sync, fcr=True, ffr_gw=0.0, last_gw=300.0, h=5.0, t_end=240.0, dt=0.02):
    """Aggregierte Schwungmassengleichung für Kontinentaleuropa.

    Gibt (t, f, Leistungen dict, Lastabwurf-Zeit oder None).
    """
    f0 = 50.0
    e_kin = h * anteil_sync * last_gw      # GW·s
    d_last = 0.01 * last_gw                # Selbstregeleffekt der Last: 1 %/Hz
    n = int(t_end / dt) + 1
    tt = np.linspace(0, t_end, n)
    f = np.empty(n)
    p_fcr = p_ffr = p_afrr = 0.0
    abwurf, abwurf_t = 0.0, None
    aufz = {k: np.empty(n) for k in ("fcr", "ffr", "afrr", "last", "abwurf", "traeg")}
    fi = f0
    for k in range(n):
        df = fi - f0
        if fcr:
            ziel = 3.0 * min(1.0, max(-1.0, -df / 0.2))
            p_fcr += dt * (ziel - p_fcr) / 7.0
        if ffr_gw > 0:
            ziel = ffr_gw * min(1.0, max(-1.0, -df / 0.2))
            p_ffr += dt * (ziel - p_ffr) / 0.4
        if tt[k] > 30:
            p_afrr += dt * 0.25 * (-df) * 3.0       # Sekundärregelung (Integralregler)
            p_afrr = min(max(p_afrr, -abs(ausfall_gw) - 2), abs(ausfall_gw) + 2)
        if fi < 49.0 and abwurf == 0.0:
            abwurf, abwurf_t = 0.1 * last_gw, tt[k]
        p_bilanz = -ausfall_gw + p_fcr + p_ffr + p_afrr + abwurf - d_last * df
        fi = fi + dt * f0 / (2 * e_kin) * p_bilanz
        f[k] = fi
        aufz["fcr"][k], aufz["ffr"][k], aufz["afrr"][k] = p_fcr, p_ffr, p_afrr
        aufz["last"][k], aufz["abwurf"][k], aufz["traeg"][k] = -d_last * df, abwurf, -p_bilanz
    return tt, f, aufz, abwurf_t


# ================================================================================================ AC vs. DC
KOSTEN = {  # Lehrwerte für ca. 2 GW: Endpunkte (Mio €), je km (Mio €), Kompensation je 50 km (Mio €)
    "frei": {"ac": (60, 1.5, 0), "dc": (400, 1.0, 0)},
    "kabel": {"ac": (60, 5.0, 60), "dc": (400, 2.5, 0)},
}


def kosten_trasse(l_km, art):
    l = np.asarray(l_km, dtype=float)
    a0, ak, komp = KOSTEN[art]["ac"]
    d0, dk, _ = KOSTEN[art]["dc"]
    ac = a0 + ak * l + komp * np.floor(l / 50)
    dc = d0 + dk * l
    return ac, dc


def verluste_trasse(l_km, art):
    l = np.asarray(l_km, dtype=float)
    ac = (0.8 if art == "frei" else 0.5) * l / 100 + 0.5
    if art == "kabel":
        ac = ac + 0.004 * l ** 1.6 / 10     # Ladestrom der Kabelkapazität
    dc = 0.35 * l / 100 + 1.5
    return ac, dc


# ================================================================================================ Netzebenen-Schema
def netzebenen_svg():
    xs = [120, 340, 560, 780]
    ebenen = [
        (t("Höchstspannung", "Extra-high voltage"), "380 / 220 kV", 9, "#c0392b"),
        (t("Hochspannung", "High voltage"), "110 kV", 7, "#e67e22"),
        (t("Mittelspannung", "Medium voltage"), "10–30 kV", 5, "#2e86c1"),
        (t("Niederspannung", "Low voltage"), "0,4 kV" if t("de", "en") == "de" else "0.4 kV", 3, "#27ae60"),
    ]
    angeschlossen = [
        [t("Großkraftwerke", "Large power plants"), t("Offshore-Wind", "Offshore wind"), t("Nachbarländer", "Neighbouring countries")],
        [t("Windparks", "Wind farms"), t("Großindustrie", "Heavy industry"), t("Städte (Umspannwerke)", "Cities (substations)")],
        [t("PV-Freifläche, Wind", "Utility PV, wind"), t("Gewerbe, Krankenhaus", "Business, hospital"), t("Ortsnetzstationen", "Local substations")],
        [t("Haushalte", "Households"), t("Dach-PV, Wärmepumpe", "Rooftop PV, heat pump"), t("Wallbox", "Wallbox")],
    ]
    laenge = [t("≈ 37.000 km", "≈ 37,000 km"), t("≈ 95.000 km", "≈ 95,000 km"), t("≈ 520.000 km", "≈ 520,000 km"),
              t("≈ 1,2 Mio. km", "≈ 1.2 million km")]
    s = ""
    # Klammern Übertragungsnetz / Verteilnetz
    s += (f'<rect x="20" y="8" width="200" height="30" rx="6" fill="#fadbd8"/>'
          + _text(120, 29, t("Übertragungsnetz (4 ÜNB)", "Transmission grid (4 TSOs)"), groesse=14, fett=True)
          + f'<rect x="240" y="8" width="640" height="30" rx="6" fill="#d6eaf8"/>'
          + _text(560, 29, t("Verteilnetz (≈ 870 Verteilnetzbetreiber)", "Distribution grid (≈ 870 DSOs)"), groesse=14,
                  fett=True))
    for i, (x, (name, u, breite, farbe)) in enumerate(zip(xs, ebenen)):
        x0 = x - 110 if i else 20
        x1 = x + 110 if i < 3 else 880
        d = f"M {x0} 175 L {x1} 175"
        s += f'<path d="{d}" stroke="{farbe}" stroke-width="{breite}"/><path class="strom" d="{d}"/>'
        s += _text(x, 62, name, groesse=15, fett=True, farbe=farbe) + _text(x, 82, u, groesse=14, fett=True)
        if i < 2:
            s += _mast(x - 15, 85)
        elif i == 2:
            s += (f'<line x1="{x}" y1="105" x2="{x}" y2="175" stroke="{DUNKEL}" stroke-width="3"/>'
                  f'<line x1="{x - 14}" y1="110" x2="{x + 14}" y2="110" stroke="{DUNKEL}" stroke-width="2"/>')
        else:
            s += _haus(x - 45, 130, 30) + _haus(x + 15, 130, 30)
        for j, zeile in enumerate(angeschlossen[i]):
            s += _text(x, 220 + j * 18, zeile, groesse=13)
        s += _text(x, 290, laenge[i], groesse=13, fett=True, farbe="#566573")
        if i < 3:   # Transformator zwischen den Ebenen
            xt = x + 110
            s += (f'<circle cx="{xt - 8}" cy="175" r="15" fill="#fff" fill-opacity=".85" stroke="{DUNKEL}" stroke-width="2.5"/>'
                  f'<circle cx="{xt + 8}" cy="175" r="15" fill="none" stroke="{DUNKEL}" stroke-width="2.5"/>')
    s += _text(450, 318, t("Stromkreislänge in Deutschland, gerundet  ·  ⚭ = Transformator (Umspannwerk / Ortsnetzstation)",
                           "Circuit length in Germany, rounded  ·  ⚭ = transformer (substation / local substation)"),
               groesse=12, farbe="#7f8c8d")
    return _svg(s, 900, 330)


# ================================================================================================ Stromkreis A → B
RHO_CU = 0.0178          # Ω·mm²/m


def stromkreis(u, p_nenn, l_m, a_mm2):
    """Gleichstromkreis: Quelle U, Verbraucher mit Nennleistung p_nenn bei U, Hin- und Rückleiter je l_m aus Kupfer."""
    r_last = u ** 2 / p_nenn
    r_l = 2 * RHO_CU * l_m / a_mm2
    i = u / (r_last + r_l)
    return dict(r_last=r_last, r_l=r_l, i=i, u_last=i * r_last, du=i * r_l, p_last=i ** 2 * r_last, p_verl=i ** 2 * r_l)


def _zickzack(x0, x1, y, n=6, h=9):
    pts = [f"{x0},{y}"]
    for k in range(n):
        pts.append(f"{x0 + (x1 - x0) * (k + 0.5) / n},{y + (h if k % 2 == 0 else -h)}")
    pts.append(f"{x1},{y}")
    return "M " + " L ".join(pts)


def stromkreis_svg(e, u, fmt):
    """Schaltbild Quelle – Leitung – Verbraucher mit Messwerten; Ladungsträger laufen je nach Strom schneller."""
    dauer = float(np.clip(25 / max(e["i"], 0.01), 0.25, 5))
    hell = float(np.clip(e["p_last"] / (u ** 2 / e["r_last"]), 0, 1))
    s = (f'<style>.lad{{fill:none;stroke:#f4d03f;stroke-width:7;stroke-linecap:round;stroke-dasharray:1 17;'
         f'animation:skfl {dauer:.2f}s linear infinite}}</style>')
    draht = "M 90 112 L 90 50 L 300 50 M 400 50 L 610 50 L 610 92 M 610 168 L 610 210 L 400 210 M 300 210 L 90 210 L 90 148"
    s += f'<path d="{draht}" fill="none" stroke="#5d6d7e" stroke-width="6" stroke-linejoin="round"/>'
    for y in (50, 210):
        s += f'<path d="{_zickzack(300, 400, y)}" fill="none" stroke="#c0392b" stroke-width="4" stroke-linejoin="round"/>'
    s += (f'<path class="lad" d="M 90 112 L 90 50 L 610 50 L 610 92"/>'
          f'<path class="lad" d="M 610 168 L 610 210 L 90 210 L 90 148"/>')
    # Quelle
    s += (f'<line x1="62" y1="116" x2="118" y2="116" stroke="{DUNKEL}" stroke-width="4"/>'
          f'<line x1="74" y1="144" x2="106" y2="144" stroke="{DUNKEL}" stroke-width="8"/>'
          + _text(128, 112, "+", groesse=18, fett=True) + _text(128, 152, "−", groesse=18, fett=True)
          + _text(30, 135, f"U = {fmt(u, 0)} V", anker="middle", groesse=15, fett=True))
    # Verbraucher (Lampe)
    s += (f'<circle cx="610" cy="130" r="54" fill="#f9e79f" opacity="{0.15 + 0.75 * hell:.2f}"/>'
          f'<circle cx="610" cy="130" r="36" fill="#fff" stroke="{DUNKEL}" stroke-width="3"/>'
          f'<path d="M 585 105 L 635 155 M 635 105 L 585 155" stroke="{DUNKEL}" stroke-width="3"/>'
          + _text(610, 270 - 8, t("Verbraucher", "Load"), groesse=13)
          + _text(680, 125, f"{fmt(e['u_last'], 1)} V", anker="start", groesse=15, fett=True, farbe="#27ae60")
          + _text(680, 145, f"{fmt(e['p_last'], 0)} W", anker="start", groesse=13, farbe="#27ae60"))
    # Leitung
    s += (_text(350, 28, f"ΔU = {fmt(e['du'] / 2, 2)} V", groesse=13, fett=True, farbe="#c0392b")
          + _text(350, 242, f"ΔU = {fmt(e['du'] / 2, 2)} V", groesse=13, fett=True, farbe="#c0392b")
          + _text(350, 122, t("Leitung", "Cable"), groesse=13, fett=True)
          + _text(350, 140, f"R = {fmt(e['r_l'], 3)} Ω", groesse=13)
          + _text(350, 158, t(f"Verlust {fmt(e['p_verl'], 0)} W", f"loss {fmt(e['p_verl'], 0)} W"), groesse=13, farbe="#c0392b"))
    s += (f'<path d="M 190 66 L 230 66" stroke="#e67e22" stroke-width="3"/><polygon points="230,60 242,66 230,72" fill="#e67e22"/>'
          + _text(216, 88, f"I = {fmt(e['i'], 1 if e['i'] < 100 else 0)} A", groesse=14, fett=True, farbe="#e67e22"))
    return _svg(s, 760, 270)


# ================================================================================================ Netzstrukturen
def _hausklein(x, y, an):
    fen = "#f7dc6f" if an else "#5d6d7e"
    return (f'<rect x="{x - 9}" y="{y - 6}" width="18" height="13" fill="{"#fdebd0" if an else "#d5d8dc"}" stroke="{DUNKEL}" stroke-width="1.2"/>'
            f'<path d="M {x - 11} {y - 6} L {x} {y - 15} L {x + 11} {y - 6} Z" fill="{"#c0392b" if an else "#7f8c8d"}"/>'
            f'<rect x="{x - 3}" y="{y - 2}" width="6" height="5" fill="{fen}"/>')


def topologie_svg(art, fehler):
    """art: strahl | ring | masche. fehler: Kabelfehler an einer Stelle ja/nein."""
    s = ""
    linie = lambda a, b, farbe="#2e86c1", strich="": (
        f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{farbe}" stroke-width="4" {strich}/>')
    station = lambda x, y: (f'<rect x="{x - 16}" y="{y - 14}" width="32" height="28" rx="4" fill="#fff" stroke="{DUNKEL}" stroke-width="2"/>'
                            f'<circle cx="{x - 4}" cy="{y}" r="7" fill="none" stroke="{DUNKEL}" stroke-width="1.6"/>'
                            f'<circle cx="{x + 4}" cy="{y}" r="7" fill="none" stroke="{DUNKEL}" stroke-width="1.6"/>')
    blitz = lambda x, y: (f'<polygon points="{x - 4},{y - 14} {x + 6},{y - 2} {x},{y - 1} {x + 5},{y + 13} {x - 7},{y + 1} {x - 1},{y}" '
                          f'fill="#e74c3c" stroke="#922b21" stroke-width="1"/>')
    if art == "strahl":
        st0 = (150, 32)
        a = [(80, 85), (62, 140), (44, 195)]
        b = [(220, 85), (238, 140), (256, 195)]
        aus = "#bbb" if fehler else "#2e86c1"      # Fehler zwischen a0 und a1: a1, a2 ohne Strom
        s += (linie(st0, a[0]) + linie(a[0], a[1], aus) + linie(a[1], a[2], aus)
              + linie(st0, b[0]) + linie(b[0], b[1]) + linie(b[1], b[2]))
        if fehler:
            s += blitz(71, 112)
        s += station(*st0)
        for i, p in enumerate(a):
            s += _hausklein(p[0] - 18, p[1], not (fehler and i > 0))
        for p in b:
            s += _hausklein(p[0] + 18, p[1], True)
    elif art == "ring":
        st0 = (150, 32)
        r = [(70, 85), (52, 150), (150, 205), (248, 150), (230, 85)]
        kette = [st0] + r + [st0]
        for i in range(len(kette) - 1):
            p, q = kette[i], kette[i + 1]
            if (p, q) == (r[2], r[3]):     # Trennstelle
                s += linie(p, q, "#2e86c1" if fehler else "#85c1e9", "" if fehler else 'stroke-dasharray="6 6"')
            elif fehler and (p, q) == (r[0], r[1]):
                s += linie(p, q, "#bbb") + blitz(61, 118)
            else:
                s += linie(p, q)
        mx, my = (r[2][0] + r[3][0]) / 2, (r[2][1] + r[3][1]) / 2
        s += (f'<rect x="{mx - 7}" y="{my - 7}" width="14" height="14" fill="{"#27ae60" if fehler else "#fff"}" stroke="{DUNKEL}" stroke-width="1.5"/>'
              + _text(mx + 12, my + 22, t("zu" if fehler else "offen", "closed" if fehler else "open"), groesse=11, farbe="#566573"))
        s += station(*st0)
        for p in r:
            s += _hausklein(p[0] + (-18 if p[0] < 150 else 18 if p[0] > 150 else 0), p[1] + (0 if p[0] != 150 else 20), True)
    else:
        st1, st2 = (70, 32), (230, 32)
        g = [[(50, 100), (150, 100), (250, 100)], [(50, 180), (150, 180), (250, 180)]]
        kanten = [(st1, g[0][0]), (st1, g[0][1]), (st2, g[0][1]), (st2, g[0][2])]
        for z in g:
            kanten += [(z[0], z[1]), (z[1], z[2])]
        kanten += [(g[0][k], g[1][k]) for k in range(3)]
        for p, q in kanten:
            if fehler and (p, q) == (g[0][0], g[0][1]):
                s += linie(p, q, "#bbb") + blitz(100, 100)
            else:
                s += linie(p, q)
        s += station(*st1) + station(*st2)
        for z in g:
            for p in z:
                s += f'<circle cx="{p[0]}" cy="{p[1]}" r="4" fill="#2e86c1"/>' + _hausklein(p[0] + 16, p[1] + 20, True)
    return _svg(s, 300, 230)

"""Vereinfachte, animierte Anlagenschemata als SVG (Dampfkraftwerk, KWK, Kernkraftwerk, Gasturbine, GuD).

Die Strömungen laufen als weiße Striche durch die Rohre (CSS-Animation), Flammen flackern, Dampfwolken pulsieren.
Ausgabe als HTML-String für st.html – ohne JavaScript.
"""

import base64

import streamlit as st

from kurs import t

DAMPF, WASSER, NASSDAMPF = "#d64541", "#2e86c1", "#e59866"
KUEHL, WAERME, RAUCH = "#5dade2", "#e67e22", "#95a5a6"
BRENNST, PRIMAER, LUFT, HEISSGAS = "#6e4b2a", "#f39c12", "#85c1e9", "#e74c3c"
DUNKEL = "#2c3e50"

CSS = """<style>
.sk text{font-family:Arial,Helvetica,sans-serif;fill:#2c3e50}
.sk .fl{fill:none;stroke:#fff;stroke-width:2.2;stroke-dasharray:6 12;opacity:.85;animation:skfl 1s linear infinite}
.sk .fl.langsam{animation-duration:1.8s}
@keyframes skfl{to{stroke-dashoffset:-18}}
.sk .flamme{transform-box:fill-box;transform-origin:50% 100%;animation:skfz .5s ease-in-out infinite alternate}
@keyframes skfz{from{transform:scaleY(.8) scaleX(1.05)}to{transform:scaleY(1.12) scaleX(.95)}}
.sk .wolke{animation:skwo 3.5s ease-in-out infinite}
.sk .wolke.b{animation-delay:-1.2s}.sk .wolke.c{animation-delay:-2.4s}
@keyframes skwo{0%,100%{opacity:.25}50%{opacity:.75}}
.sk .blase{animation:skbl 1.6s linear infinite}
@keyframes skbl{0%{opacity:0;transform:translateY(0)}30%{opacity:.9}100%{opacity:0;transform:translateY(-40px)}}
.sk .strom{fill:none;stroke:#f4d03f;stroke-width:3;stroke-dasharray:4 6;animation:skfl .6s linear infinite}
</style>"""


def _rohr(d, farbe, breite=7, langsam=False):
    return (f'<path d="{d}" fill="none" stroke="{farbe}" stroke-width="{breite}" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<path class="fl{" langsam" if langsam else ""}" d="{d}"/>')


def _text(x, y, s, anker="middle", groesse=13, fett=False, farbe=None):
    f = f' style="fill:{farbe}"' if farbe else ""
    b = ' font-weight="bold"' if fett else ""
    return f'<text x="{x}" y="{y}" text-anchor="{anker}" font-size="{groesse}"{b}{f}>{s}</text>'


def _zustand(x, y, n):
    return (f'<circle cx="{x}" cy="{y}" r="10" fill="#fff" stroke="{DUNKEL}" stroke-width="1.5"/>'
            + _text(x, y + 4.5, n, groesse=12, fett=True))


def _pumpe(x, y):
    return (f'<circle cx="{x}" cy="{y}" r="13" fill="#fff" stroke="{DUNKEL}" stroke-width="2"/>'
            f'<path d="M {x - 6} {y - 8} L {x + 8} {y} L {x - 6} {y + 8} Z" fill="{DUNKEL}"/>')


def _generator(x, y, b=80, h=50, titel=None):
    titel = titel or t("Generator", "Generator")
    return (f'<rect x="{x}" y="{y}" width="{b}" height="{h}" rx="8" fill="#d5dbdb" stroke="{DUNKEL}" stroke-width="2"/>'
            f'<circle cx="{x + b / 2}" cy="{y + h / 2}" r="15" fill="#fff" stroke="{DUNKEL}"/>'
            + _text(x + b / 2, y + h / 2 + 5, "G", groesse=15, fett=True) + _text(x + b / 2, y + h + 16, titel, groesse=12))


def _turbine(x0, x1, ym, h0, h1, fuellung, blaetter=8):
    """Trapez von Höhe h0 (bei x0) auf h1 (bei x1), mit Schaufelreihen."""
    s = (f'<polygon points="{x0},{ym - h0 / 2} {x1},{ym - h1 / 2} {x1},{ym + h1 / 2} {x0},{ym + h0 / 2}" '
         f'fill="{fuellung}" stroke="{DUNKEL}" stroke-width="2"/>')
    for i in range(1, blaetter + 1):
        x = x0 + (x1 - x0) * i / (blaetter + 1)
        h = h0 + (h1 - h0) * i / (blaetter + 1)
        s += f'<line x1="{x}" y1="{ym - h / 2 + 3}" x2="{x}" y2="{ym + h / 2 - 3}" stroke="{DUNKEL}" stroke-width="1.2" opacity=".6"/>'
    return s


def _flammen(xs, yb, h=34):
    s = ""
    for x in xs:
        s += (f'<path class="flamme" d="M {x - 11} {yb} Q {x - 13} {yb - h * .55} {x} {yb - h} Q {x + 13} {yb - h * .55} {x + 11} {yb} Z" '
              f'fill="#f5b041"/><path class="flamme" d="M {x - 5} {yb} Q {x - 6} {yb - h * .35} {x} {yb - h * .6} '
              f'Q {x + 6} {yb - h * .35} {x + 5} {yb} Z" fill="#e74c3c"/>')
    return s


def _wolken(cx, cy, r=14):
    return "".join(f'<circle class="wolke {k}" cx="{cx + dx}" cy="{cy + dy}" r="{r * f}" fill="#bfc9ca"/>'
                   for k, dx, dy, f in [("", 0, 0, 1), ("b", -r * .9, -r * .7, .8), ("c", r, -r * 1.1, .9)])


def _mast(x, y):
    return (f'<path d="M {x} {y + 90} L {x + 15} {y} L {x + 30} {y + 90} M {x + 4} {y + 25} H {x + 26} '
            f'M {x + 8} {y + 50} H {x + 22} M {x + 7} {y + 22} L {x + 23} {y + 50} M {x + 23} {y + 22} L {x + 7} {y + 50}" '
            f'fill="none" stroke="{DUNKEL}" stroke-width="2"/>')


def _haus(x, y, b=40):
    return (f'<rect x="{x}" y="{y}" width="{b}" height="{b * .7}" fill="#fdebd0" stroke="{DUNKEL}" stroke-width="1.5"/>'
            f'<path d="M {x - 5} {y} L {x + b / 2} {y - b * .45} L {x + b + 5} {y} Z" fill="#c0392b"/>'
            f'<rect x="{x + b * .4}" y="{y + b * .35}" width="{b * .2}" height="{b * .35}" fill="{DUNKEL}"/>')


def _svg(inhalt, breite=900, hoehe=390):
    """Als Bild (data-URI) einbinden: st.html entfernt Inline-SVG, CSS-Animationen laufen im Bild aber weiter."""
    svg = (f'<svg class="sk" viewBox="0 0 {breite} {hoehe}" width="{breite}" height="{hoehe}" '
           f'xmlns="http://www.w3.org/2000/svg">{CSS.replace("<style>", "<style>").strip()}{inhalt}</svg>')
    b64 = base64.b64encode(svg.encode("utf-8")).decode()
    return (f'<div style="width:100%;max-width:{breite * 1.15:.0f}px;margin:auto">'
            f'<img src="data:image/svg+xml;base64,{b64}" style="width:100%;height:auto" alt="Schema"/></div>')


def dampfkraftwerk(quelle="kohle", senke="kuehlturm"):
    """quelle: kohle | swr | dwr; senke: kuehlturm | fernwaerme."""
    s = ""
    # ---------------------------------------------------------------- Wärmesenke (hinten)
    if senke == "kuehlturm":
        s += (f'<path d="M 730 340 Q 790 240 752 140 L 858 140 Q 820 240 880 340 Z" fill="#e5e8e8" stroke="{DUNKEL}" stroke-width="2"/>'
              + _wolken(790, 115) + _wolken(830, 105, 12))
        s += _rohr("M 490 255 H 775 V 235", KUEHL) + _rohr("M 805 335 V 362 H 520 V 280 H 490", KUEHL)
        for x in range(770, 845, 12):
            s += f'<line class="fl" x1="{x}" y1="242" x2="{x}" y2="300" style="stroke:{KUEHL};stroke-width:1.5"/>'
        s += _pumpe(640, 362) + _text(805, 160, t("Kühlturm", "Cooling tower"), groesse=12, fett=True)
        s += _text(640, 245, "Q̇<tspan dy='4' font-size='10'>ab</tspan>", groesse=15, fett=True, farbe=KUEHL)
        s += _text(560, 382, t("Kühlwasser", "Cooling water"), groesse=11)
    else:
        for x, y in [(735, 285), (790, 268), (845, 285)]:
            s += _haus(x, y)
        s += _rohr("M 490 255 H 620 V 230 H 885", WAERME) + _rohr("M 885 345 H 520 V 280 H 490", "#f0b27a")
        s += _pumpe(640, 345) + _text(810, 220, t("Vorlauf ≈ 90 °C", "Supply ≈ 90 °C"), groesse=12, farbe=WAERME)
        s += _text(810, 370, t("Rücklauf ≈ 50 °C", "Return ≈ 50 °C"), groesse=12, farbe="#ca6f1e")
        s += _text(810, 200, t("Fernwärmenetz", "District heating"), groesse=13, fett=True)
        s += _text(660, 222, "Q̇<tspan dy='4' font-size='10'>Nutz</tspan>", groesse=15, fett=True, farbe=WAERME)
    # ---------------------------------------------------------------- Turbine, Generator, Netz
    s += _rohr("M 455 168 V 240", NASSDAMPF)
    s += f'<line x1="470" y1="130" x2="530" y2="130" stroke="{DUNKEL}" stroke-width="6"/>'
    s += _turbine(300, 480, 130, 36, 84, "#f5eef8", 9) + _text(390, 76, t("Dampfturbine", "Steam turbine"), groesse=13, fett=True)
    s += _text(318, 104, t("HD", "HP"), groesse=10) + _text(462, 82, t("ND", "LP"), groesse=10)
    s += _generator(530, 105) + f'<path class="strom" d="M 610 130 H 662"/>' + _mast(660, 85)
    s += _text(675, 70, "P<tspan dy='4' font-size='10'>el</tspan>", groesse=15, fett=True, farbe="#b7950b")
    # ---------------------------------------------------------------- Kondensator
    s += f'<rect x="330" y="240" width="160" height="50" rx="12" fill="#eaf2f8" stroke="{DUNKEL}" stroke-width="2"/>'
    for y in (252, 264, 276):
        s += f'<line x1="345" y1="{y}" x2="480" y2="{y}" stroke="{KUEHL if senke == "kuehlturm" else WAERME}" stroke-width="2.5"/>'
    s += _text(410, 306, t("Heizkondensator", "Heating condenser") if senke != "kuehlturm" else t("Kondensator", "Condenser"),
               groesse=12, fett=True)
    # ---------------------------------------------------------------- Wärmequelle
    zufuhr = "M 340 290 V 330 H 170 V 300"
    if quelle == "kohle":
        s += f'<rect x="15" y="25" width="26" height="285" fill="#aab7b8" stroke="{DUNKEL}" stroke-width="1.5"/>' + _wolken(28, 12, 11)
        s += _rohr("M 60 80 H 41", RAUCH, 10)
        s += f'<rect x="60" y="60" width="140" height="245" rx="6" fill="#fdf2e9" stroke="{DUNKEL}" stroke-width="2"/>'
        s += _flammen([95, 128, 160], 300)
        s += _rohr("M 170 300 V 245 H 90 V 215 H 170 V 185 H 90", WASSER, 5, True)
        s += _rohr("M 90 185 V 155 H 170 V 125 H 90 V 95 H 130 V 60", DAMPF, 5, True)
        s += _rohr("M 75 372 V 306", BRENNST, 6) + _text(80, 386, t("Kohle + Luft", "Coal + air"), groesse=12)
        s += _text(130, 322, t("Kessel", "Boiler"), groesse=12, fett=True) + _text(30, 325, t("Kamin", "Stack"), groesse=11)
        s += _text(228, 275, "Q̇<tspan dy='4' font-size='10'>zu</tspan>", groesse=15, fett=True, farbe="#d35400")
        start, dampf_txt = "M 130 60", t("Frischdampf ≈ 600 °C, 250 bar", "Live steam ≈ 600 °C, 250 bar")
    else:
        s += (f'<path d="M 45 340 V 110 A 87 87 0 0 1 222 110 V 340 Z" fill="#ecf0f1" stroke="#7f8c8d" stroke-width="2" '
              f'stroke-dasharray="6 4"/>' + _text(133, 356, t("Sicherheitsbehälter", "Containment"), groesse=11))
        if quelle == "swr":
            s += f'<rect x="80" y="100" width="100" height="205" rx="30" fill="#fff" stroke="{DUNKEL}" stroke-width="2.5"/>'
            s += '<rect x="83" y="170" width="94" height="130" rx="10" fill="#aed6f1"/>'
            for x in range(95, 170, 15):
                s += f'<rect x="{x}" y="205" width="8" height="80" fill="#f1c40f" stroke="#b7950b"/>'
            for i, x in enumerate(range(92, 172, 13)):
                s += f'<circle class="blase" style="animation-delay:-{i * .27:.2f}s" cx="{x}" cy="200" r="3.5" fill="#fff"/>'
            s += _text(74, 120, t("Reaktordruck-", "Reactor pressure"), anker="end", groesse=10, fett=True) + _text(74, 133, t("behälter", "vessel"), anker="end", groesse=10, fett=True)
            s += _text(228, 275, t("Spaltung", "Fission"), groesse=12, fett=True, farbe="#d35400")
            start = "M 130 100"
            dampf_txt = t("Dampf ≈ 285 °C, 70 bar – radioaktiv!", "Steam ≈ 285 °C, 70 bar – radioactive!")
        else:
            s += f'<rect x="58" y="175" width="58" height="130" rx="18" fill="#aed6f1" stroke="{DUNKEL}" stroke-width="2.5"/>'
            for x in range(66, 110, 12):
                s += f'<rect x="{x}" y="215" width="7" height="75" fill="#f1c40f" stroke="#b7950b"/>'
            s += f'<rect x="70" y="120" width="22" height="40" rx="10" fill="#fadbd8" stroke="{DUNKEL}"/>'
            s += f'<line x1="81" y1="160" x2="95" y2="172" stroke="{PRIMAER}" stroke-width="3"/>'
            s += f'<rect x="140" y="60" width="62" height="190" rx="28" fill="#fdf2e9" stroke="{DUNKEL}" stroke-width="2.5"/>'
            s += _rohr("M 105 178 V 158 H 155 V 235", PRIMAER, 6) + _rohr("M 155 235 V 120 Q 171 95 187 120 V 235", PRIMAER, 4)
            s += _rohr("M 187 240 V 290 H 116", PRIMAER, 6) + _pumpe(150, 290)
            s += _text(87, 330, t("Reaktor", "Reactor"), groesse=11, fett=True)
            s += _text(136, 75, t("Dampferzeuger", "Steam generator"), anker="end", groesse=11, fett=True)
            s += _text(60, 112, t("Druckhalter", "Pressuriser"), groesse=10, anker="start")
            s += _text(150, 316, t("Primärkreis 155 bar", "Primary 155 bar"), groesse=10, farbe="#b9770e")
            start, zufuhr = "M 171 60", "M 340 290 V 330 H 215 V 200 H 202"
            dampf_txt = t("Sekundärkreis: Dampf ≈ 280 °C, 65 bar", "Secondary: steam ≈ 280 °C, 65 bar")
    s += _rohr(f"{start} V 40 H 280 V 130 H 300", DAMPF)
    s += _text(215, 28, dampf_txt, groesse=11) if quelle == "kohle" else _text(292, 26, dampf_txt, anker="start", groesse=11)
    s += _rohr(zufuhr, WASSER) + _pumpe(255, 330)
    s += _text(255, 360, t("Speisewasserpumpe", "Feed pump"), groesse=11)
    s += _text(462, 222, t("Abdampf ≈ 35 °C", "Exhaust ≈ 35 °C"), anker="start", groesse=11)
    for x, y, n in [(300, 330, "1"), (215, 330, "2") if quelle != "dwr" else (215, 300, "2"), (280, 70, "3"), (455, 200, "4")]:
        s += _zustand(x, y, n)
    return _svg(s)


def gasturbine(gud=False):
    s = ""
    s += f'<line x1="80" y1="120" x2="415" y2="120" stroke="{DUNKEL}" stroke-width="6"/>'
    s += _generator(15, 95, 65, 50) + f'<path class="strom" d="M 47 95 V 60"/>'
    s += _text(47, 52, "P<tspan dy='4' font-size='10'>el,GT</tspan>", groesse=14, fett=True, farbe="#b7950b")
    s += _rohr("M 125 8 V 70", LUFT, 9) + _text(140, 20, t("Luft", "Air"), anker="start", groesse=12)
    s += _turbine(100, 210, 120, 100, 40, "#d6eaf8", 7) + _text(155, 192, t("Verdichter", "Compressor"), groesse=13, fett=True)
    s += _rohr("M 210 108 V 60 H 232", LUFT, 8)
    s += _rohr("M 256 0 V 35", BRENNST, 6) + _text(266, 12, t("Erdgas", "Natural gas"), anker="start", groesse=12)
    s += f'<rect x="232" y="35" width="50" height="52" rx="8" fill="#fdebd0" stroke="{DUNKEL}" stroke-width="2"/>'
    s += _flammen([248, 266], 82, 30)
    s += _text(288, 34, t("Brennkammer", "Combustor"), anker="start", groesse=11, fett=True)
    s += _rohr("M 282 60 H 292 V 108 H 300", HEISSGAS, 8)
    s += _turbine(300, 410, 120, 40, 100, "#fadbd8", 7) + _text(355, 192, t("Turbine", "Turbine"), groesse=13, fett=True)
    s += _text(250, 140, "Q̇<tspan dy='4' font-size='10'>zu</tspan>", groesse=15, fett=True, farbe="#d35400")
    if not gud:
        s += _rohr("M 410 120 H 482", RAUCH, 18) + f'<rect x="482" y="30" width="36" height="110" fill="#aab7b8" stroke="{DUNKEL}"/>'
        s += _wolken(500, 18, 12)
        s += _text(530, 165, t("Abgas 450–650 °C", "Exhaust 450–650 °C"), anker="start", groesse=12)
        s += _text(530, 182, t("= ungenutzte Wärme", "= unused heat"), anker="start", groesse=12, farbe="#7f8c8d")
        zust = [(125, 45, "1"), (210, 82, "2"), (292, 84, "3"), (445, 120, "4")]
        for x, y, n in zust:
            s += _zustand(x, y, n)
        return _svg(s, 640, 210)
    # ------------------------------------------------------------------- Abhitzekessel + Dampfprozess
    s += _rohr("M 410 120 H 440", RAUCH, 18)
    s += f'<rect x="440" y="45" width="130" height="150" rx="6" fill="#f4f6f6" stroke="{DUNKEL}" stroke-width="2"/>'
    s += _rohr("M 545 195 V 175 H 462 V 155 H 545 V 135 H 462", WASSER, 5, True)
    s += _rohr("M 462 135 V 115 H 545 V 95 H 462 V 75 H 505 V 45", DAMPF, 5, True)
    s += f'<rect x="450" y="0" width="28" height="45" fill="#aab7b8" stroke="{DUNKEL}"/>'
    s += _text(436, 60, t("Kamin ≈ 100 °C", "Stack ≈ 100 °C"), anker="end", groesse=11)
    s += _text(485, 213, t("Abhitzekessel", "Heat recovery boiler"), groesse=12, fett=True)
    s += _rohr("M 505 45 V 22 H 632 V 120 H 650", DAMPF)
    s += f'<line x1="745" y1="120" x2="790" y2="120" stroke="{DUNKEL}" stroke-width="6"/>'
    s += _turbine(650, 750, 120, 34, 76, "#f5eef8", 7) + _text(700, 72, t("Dampfturbine", "Steam turbine"), groesse=13, fett=True)
    s += _generator(790, 95, 65, 50) + f'<path class="strom" d="M 822 95 V 60"/>'
    s += _text(822, 52, "P<tspan dy='4' font-size='10'>el,DT</tspan>", groesse=14, fett=True, farbe="#b7950b")
    s += _rohr("M 728 155 V 235", NASSDAMPF)
    s += f'<rect x="650" y="235" width="140" height="48" rx="12" fill="#eaf2f8" stroke="{DUNKEL}" stroke-width="2"/>'
    for y in (247, 259, 271):
        s += f'<line x1="663" y1="{y}" x2="780" y2="{y}" stroke="{KUEHL}" stroke-width="2.5"/>'
    s += _text(720, 299, t("Kondensator", "Condenser"), groesse=12, fett=True)
    s += _rohr("M 790 250 H 885", KUEHL) + _rohr("M 885 272 H 790", KUEHL)
    s += _text(840, 240, t("Kühlwasser", "Cooling water"), groesse=11) + _text(840, 292, "Q̇<tspan dy='4' font-size='10'>ab</tspan>",
                                                                              groesse=15, fett=True, farbe=KUEHL)
    s += _rohr("M 665 283 V 320 H 545 V 195", WASSER) + _pumpe(605, 320)
    s += _text(605, 348, t("Speisewasserpumpe", "Feed pump"), groesse=11)
    for x, y, n in [(125, 45, "1"), (210, 82, "2"), (292, 84, "3"), (425, 120, "4")]:
        s += _zustand(x, y, n)
    return _svg(s, 900, 360)


def zeige(svg):
    st.html(svg)


def legende():
    farben = [(DAMPF, t("Dampf", "Steam")), (WASSER, t("Wasser", "Water")), (KUEHL, t("Kühlwasser", "Cooling water")),
              (RAUCH, t("Abgas", "Flue gas")), (HEISSGAS, t("Heißgas", "Hot gas")), (WAERME, t("Nutzwärme", "Useful heat")),
              ("#f4d03f", t("Strom", "Power"))]
    st.html('<div style="display:flex;flex-wrap:wrap;gap:14px;font-size:13px;color:#555">' + "".join(
        f'<span><span style="display:inline-block;width:22px;height:6px;border-radius:3px;background:{f};'
        f'vertical-align:middle;margin-right:5px"></span>{n}</span>' for f, n in farben)
        + '<span>① – ④ ' + t("Zustandspunkte des Kreisprozesses", "state points of the cycle") + '</span></div>')


# ================================================================================================ Wind
BODEN = {  # z0 in m → Darstellung
    "wasser": 0.0002, "gras": 0.03, "acker": 0.1, "wald": 0.8, "stadt": 1.6}


def _boden(art, y0=330, breite=520):
    s = ""
    if art == "wasser":
        s += f'<rect x="0" y="{y0}" width="{breite}" height="30" fill="#5dade2"/>'
        for x in range(0, breite, 40):
            s += f'<path d="M {x} {y0 + 6} q 10 -6 20 0 t 20 0" fill="none" stroke="#fff" stroke-width="1.5"/>'
        return s
    s += f'<rect x="0" y="{y0}" width="{breite}" height="30" fill="{"#a9cce3" if art == "stadt" else "#82b366"}"/>'
    if art == "gras":
        for x in range(5, breite, 14):
            s += f'<path d="M {x} {y0} l 3 -7 l 3 7" fill="none" stroke="#4d7f3a" stroke-width="1.2"/>'
    elif art == "acker":
        for x in range(10, breite, 70):
            s += f'<rect x="{x}" y="{y0 - 12}" width="45" height="12" fill="#6b8e23" rx="5"/>'
    elif art == "wald":
        for x in range(8, breite, 26):
            s += (f'<rect x="{x + 8}" y="{y0 - 10}" width="4" height="10" fill="#6e4b2a"/>'
                  f'<path d="M {x} {y0 - 8} L {x + 10} {y0 - 36} L {x + 20} {y0 - 8} Z" fill="#1e8449"/>')
    elif art == "stadt":
        for i, x in enumerate(range(5, breite, 34)):
            h = 25 + (i * 37) % 40
            s += f'<rect x="{x}" y="{y0 - h}" width="28" height="{h}" fill="#85929e" stroke="#566573"/>'
    return s


def hoehenprofil(v_ref, h_ref, z0, art, nabe, d_rotor, v_max=None):
    """Windprofil mit animierten Pfeilen (Geschwindigkeit ∝ v) und drehendem Rotor."""
    import math
    y = lambda h: 330 - h * 1.45                                         # noqa: E731
    v = lambda h: v_ref * math.log(max(h, z0 * 1.01) / z0) / math.log(h_ref / z0)   # noqa: E731
    v_max = v_max or max(v(200), 1)
    k = 230 / v_max
    s = ('<style>@keyframes wipf{to{stroke-dashoffset:-24}} @keyframes wirot{to{transform:rotate(360deg)}}'
         '.wpf{fill:none;stroke:#2e86c1;stroke-width:3;stroke-dasharray:14 10;animation:wipf linear infinite}</style>')
    s += '<rect x="0" y="0" width="520" height="360" fill="#eaf6fb"/>'
    for h in (50, 100, 150, 200):
        s += (f'<line x1="0" y1="{y(h)}" x2="520" y2="{y(h)}" stroke="#d6eaf8" stroke-dasharray="3 4"/>'
              + _text(515, y(h) - 4, f"{h} m", anker="end", groesse=11, farbe="#7f8c8d"))
    pkt = []
    for h in range(10, 201, 15):
        vh = v(h)
        laenge = max(vh * k, 2)
        dauer = 24 / max(vh * 12, 1)                                     # Strichgeschwindigkeit ∝ v
        s += (f'<line class="wpf" x1="15" y1="{y(h)}" x2="{15 + laenge}" y2="{y(h)}" style="animation-duration:{dauer:.2f}s"/>'
              f'<path d="M {15 + laenge} {y(h) - 5} l 8 5 l -8 5 Z" fill="#2e86c1"/>')
        pkt.append(f"{15 + laenge + 8:.1f},{y(h):.1f}")
    s += f'<polyline points="{" ".join(pkt)}" fill="none" stroke="#c0392b" stroke-width="2" stroke-dasharray="5 4"/>'
    s += _boden(art)
    # Turbine
    hx, hy, r = 400, y(nabe), d_rotor / 2 * 1.45
    s += f'<path d="M {hx - 5} 330 L {hx - 2.5} {hy} L {hx + 2.5} {hy} L {hx + 5} 330 Z" fill="#fdfefe" stroke="#7f8c8d"/>'
    vn = v(nabe)
    periode = 2 * math.pi / (7 * max(vn, 0.01) / max(d_rotor / 2, 1))
    anim = f"animation:wirot {min(max(periode, 0.8), 30):.2f}s linear infinite" if vn > 2.5 else ""
    s += f'<g style="transform-origin:{hx}px {hy}px;{anim}">'
    for w in (0, 120, 240):
        s += (f'<path d="M {hx} {hy} L {hx - 4} {hy - r * 0.25} L {hx} {hy - r} L {hx + 4} {hy - r * 0.2} Z" '
              f'fill="#fdfefe" stroke="#7f8c8d" transform="rotate({w} {hx} {hy})"/>')
    s += f'</g><circle cx="{hx}" cy="{hy}" r="5" fill="#d5dbdb" stroke="#7f8c8d"/>'
    s += _text(hx + 12, hy - 8, f"{vn:.1f} m/s".replace(".", "," if t("de", "en") == "de" else "."), anker="start",
               groesse=13, fett=True, farbe="#c0392b")
    return _svg(s, 520, 360)


def seewind(tag=True):
    """Land-See-Wind-Zirkulation; tagsüber Seewind, nachts Landwind."""
    rich = "" if tag else "animation-direction:reverse;"
    s = ('<style>@keyframes swz{to{stroke-dashoffset:-30}}'
         f'.zirk{{fill:none;stroke:#2e86c1;stroke-width:4;stroke-dasharray:18 12;animation:swz 1.4s linear infinite;{rich}}}</style>')
    s += f'<rect x="0" y="0" width="600" height="300" fill="{"#d6eaf8" if tag else "#1b2631"}"/>'
    if tag:
        s += '<circle cx="520" cy="50" r="26" fill="#f4d03f"/>' + "".join(
            f'<line x1="520" y1="50" x2="{520 + 42 * c}" y2="{50 + 42 * sn}" stroke="#f4d03f" stroke-width="3"/>'
            for c, sn in [(1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7)])
    else:
        s += '<circle cx="520" cy="50" r="22" fill="#f7f9f9"/><circle cx="530" cy="44" r="20" fill="#1b2631"/>'
        s += "".join(f'<circle cx="{x}" cy="{y}" r="1.5" fill="#fff"/>' for x, y in [(80, 30), (200, 60), (330, 25), (430, 80)])
    s += '<rect x="0" y="240" width="300" height="60" fill="#2e86c1"/>'
    s += '<path d="M 300 240 L 600 225 L 600 300 L 300 300 Z" fill="#a04000"/><path d="M 300 240 L 600 225 L 600 235 L 300 248 Z" fill="#58d68d"/>'
    s += '<path class="zirk" d="M 150 215 H 450 Q 480 215 480 185 V 120 Q 480 90 450 90 H 150 Q 120 90 120 120 V 185 Q 120 215 150 215 Z"/>'
    fl = "#1b2631" if tag else "#fdfefe"
    land_t = t("Land wird warm → Luft steigt", "land warms → air rises") if tag else t("Land kühlt ab → Luft sinkt", "land cools → air sinks")
    see_t = t("Meer bleibt kühler → Luft sinkt", "sea stays cooler → air sinks") if tag else t("Meer wärmer → Luft steigt", "sea warmer → air rises")
    s += _text(450, 275, land_t, groesse=13, fett=True, farbe="#fdfefe") + _text(150, 275, see_t, groesse=13, fett=True, farbe="#fdfefe")
    s += _text(300, 235, t("Seewind →", "sea breeze →") if tag else t("← Landwind", "← land breeze"), groesse=15, fett=True, farbe=fl)
    return _svg(s, 600, 300)


# ================================================================================================ weitere Erneuerbare
ROT = ('<style>@keyframes skrot{to{transform:rotate(360deg)}} @keyframes skrotr{to{transform:rotate(-360deg)}}'
       '@keyframes skstr{to{stroke-dashoffset:-40}}'
       '.strahl{stroke:#f4d03f;stroke-width:2.5;stroke-dasharray:10 30;animation:skstr .9s linear infinite;fill:none}</style>')


def _sonne(x, y, r=24):
    s = f'<circle cx="{x}" cy="{y}" r="{r}" fill="#f4d03f"/>'
    for w in range(0, 360, 45):
        import math
        c, sn = math.cos(math.radians(w)), math.sin(math.radians(w))
        s += f'<line x1="{x + c * (r + 5)}" y1="{y + sn * (r + 5)}" x2="{x + c * (r + 16)}" y2="{y + sn * (r + 16)}" stroke="#f4d03f" stroke-width="3"/>'
    return s


def _rad(x, y, r, dauer=1.5, rueck=False, farbe="#5d6d7e"):
    s = f'<g style="transform-origin:{x}px {y}px;animation:{"skrotr" if rueck else "skrot"} {dauer}s linear infinite">'
    for w in range(0, 360, 45):
        s += f'<path d="M {x} {y} Q {x + r * .5} {y - r * .55} {x} {y - r}" fill="none" stroke="{farbe}" stroke-width="4" transform="rotate({w} {x} {y})"/>'
    return s + f'</g><circle cx="{x}" cy="{y}" r="{r * .25}" fill="{farbe}"/>'


EXTRA = ('<style>@keyframes skwel{to{transform:translateX(-80px)}} @keyframes skbob{0%,100%{transform:translateY(-9px)}50%{transform:translateY(9px)}}'
         '@keyframes skkolb{0%,100%{transform:translateY(0)}50%{transform:translateY(16px)}}'
         '@keyframes sktropf{0%{opacity:0;transform:translateY(0)}20%{opacity:1}100%{opacity:0;transform:translateY(46px)}}'
         '@keyframes skwarm{0%{opacity:0;transform:translateY(0)}40%{opacity:.8}100%{opacity:0;transform:translateY(-22px)}}'
         '@keyframes skfahr{0%,100%{transform:translateX(0)}50%{transform:translateX(70px)}}'
         '@keyframes skspr{0%{opacity:.9;transform:translate(0,0)}100%{opacity:0;transform:translate(26px,18px)}}'
         '@keyframes skkap{0%{transform:scaleX(1)}25%{transform:scaleX(.15)}50%{transform:scaleX(-1)}75%{transform:scaleX(.15)}100%{transform:scaleX(1)}}'
         '.wfl{fill:none;stroke:#fff;stroke-width:2;stroke-dasharray:14 22;opacity:.8;animation:skfl 1.1s linear infinite}'
         '</style>')


def _dusche(x, y):
    """Duschkopf bei (x, y) mit fallenden Tropfen."""
    s = f'<path d="M {x - 16} {y} H {x + 16} L {x + 10} {y - 8} H {x - 10} Z" fill="#7f8c8d"/>'
    for i, dx in enumerate((-12, -6, 0, 6, 12)):
        s += (f'<line x1="{x + dx}" y1="{y + 4}" x2="{x + dx}" y2="{y + 12}" stroke="#3498db" stroke-width="2" '
              f'style="animation:sktropf .9s linear infinite;animation-delay:-{i * .18:.2f}s"/>')
    return s


def _heizkoerper(x, y, b=56, h=34):
    s = f'<rect x="{x}" y="{y}" width="{b}" height="{h}" rx="3" fill="#fdfefe" stroke="{DUNKEL}" stroke-width="1.5"/>'
    for i in range(1, 7):
        s += f'<line x1="{x + i * b / 7:.1f}" y1="{y + 3}" x2="{x + i * b / 7:.1f}" y2="{y + h - 3}" stroke="#aab7b8"/>'
    for i, dx in enumerate((10, 28, 46)):
        s += (f'<path d="M {x + dx} {y - 4} q 4 -5 0 -10 q -4 -5 0 -10" fill="none" stroke="#e67e22" stroke-width="1.5" '
              f'style="animation:skwarm 2s linear infinite;animation-delay:-{i * .6:.1f}s"/>')
    return s


def solarthermie():
    """Einfamilienhaus: Kollektor auf der Sonnenseite, Solarspeicher, Kessel zur Nachheizung, Dusche und Heizkörper."""
    s = ROT + EXTRA + '<rect width="680" height="360" fill="#eaf6fb"/><rect y="330" width="680" height="30" fill="#a9cce3" opacity=".5"/>'
    s += _sonne(55, 50)
    s += '<path d="M 95 140 L 335 40 L 575 140 Z" fill="#c0392b"/><rect x="110" y="140" width="450" height="190" fill="#fdebd0" stroke="#7b7d7d" stroke-width="2"/>'
    s += '<line x1="110" y1="235" x2="560" y2="235" stroke="#7b7d7d" stroke-width="2"/>'
    s += '<polygon points="160,113 285,61 281,50 156,102" fill="#1b4f72" stroke="#2c3e50" stroke-width="1.5"/>'
    for i in range(1, 6):
        x0, y0 = 160 + i * 21, 113 - i * 8.7
        s += f'<line x1="{x0}" y1="{y0:.1f}" x2="{x0 - 4}" y2="{y0 - 11:.1f}" stroke="#5dade2"/>'
    for x0, y0, x1, y1 in [(80, 72, 175, 100), (85, 60, 215, 84), (88, 48, 255, 67)]:
        s += f'<line class="strahl" x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}"/>'
    s += _text(205, 40, t("Kollektor", "Collector"), groesse=12, fett=True)
    # Solarkreis: Vorlauf vom oberen Kollektorende, Rücklauf mit Pumpe zum unteren
    s += _rohr("M 285 61 V 125 H 182 V 300 H 200", DAMPF, 5) + _rohr("M 200 318 H 162 V 113", WASSER, 5) + _pumpe(162, 280)
    s += _text(146, 284, t("Pumpe", "Pump"), anker="end", groesse=10)
    # Speicher mit Solar-Wärmetauscher unten
    s += f'<rect x="200" y="245" width="60" height="80" rx="22" fill="#fff" stroke="{DUNKEL}" stroke-width="2"/>'
    s += '<rect x="202" y="247" width="56" height="38" rx="20" fill="#f5b7b1"/><rect x="202" y="285" width="56" height="38" rx="20" fill="#aed6f1"/>'
    s += f'<path d="M 200 300 H 245 Q 252 304 245 309 H 210 Q 203 313 210 318 H 200" fill="none" stroke="{DAMPF}" stroke-width="3"/>'
    s += _text(230, 345, t("Solarspeicher", "Solar tank"), groesse=11, fett=True)
    # Heizkreis: Speicher → Kessel (heizt nur bei Bedarf nach) → Heizkörper → zurück
    s += _rohr("M 260 258 H 300", "#e74c3c", 4)
    s += f'<rect x="300" y="245" width="44" height="50" rx="5" fill="#d5dbdb" stroke="{DUNKEL}"/>' + _flammen([322], 290, 20)
    s += _text(322, 310, t("Kessel", "Boiler"), groesse=11, fett=True) + _text(322, 322, t("(Nachheizung)", "(backup)"), groesse=9)
    s += _rohr("M 322 245 V 200 H 380", "#e74c3c", 4) + _heizkoerper(380, 186)
    s += _rohr("M 436 212 H 470 V 312 H 260", WASSER, 4)
    s += _text(408, 232, t("Heizkörper", "Radiator"), groesse=11, fett=True)
    # Warmwasser zur Dusche, Kaltwasser von unten
    s += _rohr("M 215 245 V 160 H 515 V 172", "#e74c3c", 4) + _dusche(515, 176)
    s += f'<rect x="495" y="222" width="40" height="8" fill="#d6eaf8" stroke="{DUNKEL}"/>'
    s += _text(515, 152, t("Dusche", "Shower"), groesse=11, fett=True)
    s += _rohr("M 245 352 V 323", WASSER, 4) + _text(255, 352, t("Kaltwasser", "Cold water"), anker="start", groesse=10)
    s += _text(620, 200, t("Die Sonne heizt", "The sun heats"), groesse=11)
    s += _text(620, 215, t("den Speicher, der", "the tank, the boiler"), groesse=11)
    s += _text(620, 230, t("Kessel springt nur", "only steps in"), groesse=11)
    s += _text(620, 245, t("bei Bedarf ein.", "when needed."), groesse=11)
    return _svg(s, 680, 360)


def csp():
    """Parabolrinne → Salzspeicher heiß → Dampferzeuger → Salzspeicher kalt → zurück; Dampf treibt die Turbine."""
    s = ROT + '<rect width="800" height="300" fill="#fef9e7"/>' + _sonne(70, 40)
    s += '<path d="M 60 140 Q 160 300 260 140" fill="none" stroke="#bfc9ca" stroke-width="10"/>'
    s += '<path d="M 60 140 Q 160 300 260 140" fill="none" stroke="#ecf0f1" stroke-width="4"/>'
    s += f'<line x1="160" y1="222" x2="160" y2="266" stroke="{DUNKEL}" stroke-width="4"/><line x1="135" y1="266" x2="185" y2="266" stroke="{DUNKEL}" stroke-width="4"/>'
    for x, yy in ((85, 175), (120, 207), (200, 207), (235, 175)):
        s += f'<path class="strahl" d="M {x} 20 V {yy} L 160 160"/>'
    s += '<circle cx="160" cy="160" r="8" fill="#2c3e50" stroke="#e74c3c" stroke-width="3"/>'
    s += _text(160, 288, t("Parabolrinne bündelt Direktstrahlung auf das Absorberrohr", "Parabolic trough focuses direct sunlight on the absorber"), groesse=11, fett=True)
    # Kreislauf mit Salzspeicher
    s += _rohr("M 168 160 H 290 V 85 H 320", PRIMAER, 6)
    s += f'<rect x="320" y="55" width="55" height="60" rx="10" fill="#f5b7b1" stroke="{DUNKEL}" stroke-width="2"/>'
    s += _text(347, 83, t("heiß", "hot"), groesse=11, fett=True) + _text(347, 98, "≈ 390 °C", groesse=10)
    s += _rohr("M 375 85 H 445 V 120", PRIMAER, 6)
    s += f'<rect x="420" y="120" width="55" height="90" rx="10" fill="#fdf2e9" stroke="{DUNKEL}" stroke-width="2"/>'
    s += _text(447, 228, t("Dampferzeuger", "Steam generator"), groesse=11, fett=True)
    s += _rohr("M 445 210 V 245 H 375", "#f8c471", 6)
    s += f'<rect x="320" y="215" width="55" height="60" rx="10" fill="#aed6f1" stroke="{DUNKEL}" stroke-width="2"/>'
    s += _text(347, 243, t("kalt", "cold"), groesse=11, fett=True) + _text(347, 258, "≈ 290 °C", groesse=10)
    s += _rohr("M 320 255 H 40 V 160 H 152", "#f8c471", 6)
    s += _text(347, 150, t("Salzspeicher:", "Molten salt:"), groesse=11, fett=True, farbe="#922b21")
    s += _text(347, 165, t("Strom auch nachts", "power at night"), groesse=11, farbe="#922b21")
    # Wasser-Dampf-Kreislauf
    s += _rohr("M 475 140 H 520 V 115", DAMPF, 6) + _turbine(520, 600, 115, 30, 60, "#f5eef8", 6)
    s += f'<line x1="600" y1="115" x2="625" y2="115" stroke="{DUNKEL}" stroke-width="5"/>' + _generator(625, 90, 65, 50)
    s += _rohr("M 580 143 V 190 H 475", WASSER, 5) + '<path class="strom" d="M 690 115 H 740"/>' + _mast(740, 75)
    s += _text(560, 80, t("Dampfturbine", "Steam turbine"), groesse=12, fett=True)
    return _svg(s, 800, 300)


def _wasser_fluss(ys, x0, x1, dauer=1.1):
    return "".join(f'<path class="wfl" style="animation-duration:{dauer}s" d="M {x0} {y} H {x1}"/>' for y in ys)


def wasserkraft(modus="fluss"):
    """modus: 'fluss' (Laufwasserkraftwerk), 'speicher' (Turbinieren) oder 'pumpen'."""
    if modus == "fluss":
        s = ROT + EXTRA + '<rect width="760" height="320" fill="#eaf6fb"/>'
        s += '<path d="M 0 255 L 330 262 L 760 285 V 320 H 0 Z" fill="#7b7d7d"/>'
        s += '<path d="M 0 120 H 300 V 262 L 0 255 Z" fill="#2e86c1"/><path d="M 410 195 H 760 V 285 L 410 266 Z" fill="#5dade2"/>'
        s += _wasser_fluss([140, 170, 200, 230], 0, 290) + _wasser_fluss([215, 240, 262], 420, 760, .8)
        s += f'<path d="M 300 60 H 410 V 270 H 300 Z" fill="#aab7b8" stroke="{DUNKEL}" stroke-width="2"/>'
        s += '<path d="M 300 150 Q 340 150 345 200 V 245 Q 350 262 410 262 V 230 Q 375 230 372 205 V 150 Z" fill="#2e86c1"/>'
        s += '<path class="wfl" d="M 300 165 Q 335 165 355 205 V 240 Q 362 250 410 248"/>'
        s += '<g style="transform-origin:358px 214px;animation:skkap .5s linear infinite">'
        s += '<ellipse cx="349" cy="216" rx="10" ry="4" fill="#1b4f72"/><ellipse cx="367" cy="212" rx="10" ry="4" fill="#1b4f72"/></g>'
        s += f'<line x1="358" y1="208" x2="358" y2="110" stroke="{DUNKEL}" stroke-width="4"/>'
        s += f'<rect x="338" y="80" width="40" height="30" rx="5" fill="#d5dbdb" stroke="{DUNKEL}"/>' + _text(358, 100, "G", groesse=13, fett=True)
        s += '<path class="strom" d="M 378 90 H 560 V 80"/>' + _mast(545, -10)
        s += _text(150, 105, t("Oberwasser (Fluss aufgestaut)", "Headwater (dammed river)"), groesse=12, fett=True)
        s += _text(600, 180, t("Unterwasser", "Tailwater"), groesse=12, fett=True)
        s += _text(358, 52, t("Krafthaus mit Kaplanturbine", "Powerhouse with Kaplan turbine"), groesse=12, fett=True)
        s += '<line x1="282" y1="120" x2="282" y2="195" stroke="#c0392b" stroke-dasharray="5 4"/><line x1="272" y1="195" x2="440" y2="195" stroke="#c0392b" stroke-dasharray="5 4"/>'
        s += _text(274, 165, t("Fallhöhe 3–15 m", "Head 3–15 m"), anker="end", groesse=12, fett=True, farbe="#fdfefe")
        s += _text(200, 300, t("Viel Wasser, wenig Gefälle – läuft rund um die Uhr", "Lots of water, little head – runs around the clock"), groesse=11, farbe="#fdfefe")
        s += _text(660, 110, t("Strom ins Netz", "Power to grid"), groesse=12, farbe="#b7950b")
        return _svg(s, 760, 320)
    pumpen = modus == "pumpen"
    s = ROT + EXTRA + '<rect width="720" height="330" fill="#eaf6fb"/>'
    s += '<path d="M 0 120 L 200 120 L 230 300 L 0 300 Z" fill="#7b7d7d"/><path d="M 0 80 H 190 V 130 H 0 Z" fill="#5dade2"/>'
    s += '<path d="M 190 60 L 215 60 L 240 300 L 190 300 Z" fill="#aab7b8" stroke="#566573"/>'
    s += '<path d="M 230 300 L 720 300 L 720 330 L 0 330 L 0 300 Z" fill="#7b7d7d"/><rect x="520" y="255" width="200" height="45" fill="#5dade2"/>'
    s += _text(80, 70, t("Oberbecken / Stausee", "Upper reservoir"), groesse=12, fett=True)
    s += _rohr("M 420 250 H 380 L 180 120" if pumpen else "M 180 120 L 380 250 H 420", "#2e86c1", 12)
    s += f'<rect x="400" y="200" width="110" height="80" rx="6" fill="#fdfefe" stroke="{DUNKEL}" stroke-width="2"/>'
    s += _rad(440, 250, 24, 1.2, rueck=pumpen, farbe="#1b4f72")
    s += _rohr("M 540 262 H 464" if pumpen else "M 464 262 H 540", "#2e86c1", 10)
    s += f'<line x1="440" y1="250" x2="440" y2="215" stroke="{DUNKEL}" stroke-width="4"/>'
    s += f'<rect x="470" y="205" width="30" height="30" rx="5" fill="#d5dbdb" stroke="{DUNKEL}"/>' + _text(485, 225, "M" if pumpen else "G", groesse=13, fett=True)
    s += '<path class="strom" d="M 600 140 V 215 H 500"/>' if pumpen else '<path class="strom" d="M 500 215 H 600 V 140"/>'
    s += _mast(585, 50)
    s += _text(455, 195, t("Pumpe + Motor", "Pump + motor") if pumpen else t("Francisturbine + Generator", "Francis turbine + generator"), groesse=12, fett=True)
    s += _text(620, 245, t("Unterbecken", "Lower basin"), groesse=12, fett=True)
    s += _text(330, 165, t("Fallhöhe 100–700 m", "Head 100–700 m"), groesse=12, fett=True, farbe="#c0392b")
    s += '<line x1="300" y1="80" x2="300" y2="262" stroke="#c0392b" stroke-dasharray="5 4"/>'
    s += _text(640, 120, t("Strom aus dem Netz", "Power from grid") if pumpen else t("Strom ins Netz", "Power to grid"), groesse=12, farbe="#b7950b")
    return _svg(s, 720, 330)


def turbinen():
    """Pelton, Francis, Kaplan nebeneinander – mit Einsatzbereich der Fallhöhe."""
    import math
    s = ROT + EXTRA + '<rect width="900" height="330" fill="#f8f9f9"/>'
    # Pelton: Rad mit Bechern, Düse mit Freistrahl
    cx, cy, r = 150, 150, 62
    g = f'<g style="transform-origin:{cx}px {cy}px;animation:skrot 1.4s linear infinite">'
    g += f'<circle cx="{cx}" cy="{cy}" r="{r - 12}" fill="#d5dbdb" stroke="{DUNKEL}" stroke-width="2"/>'
    for w in range(0, 360, 24):
        x, y = cx + math.cos(math.radians(w)) * r, cy + math.sin(math.radians(w)) * r
        g += f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="9" ry="6" fill="#7f8c8d" stroke="{DUNKEL}" transform="rotate({w + 90} {x:.1f} {y:.1f})"/>'
    s += g + f'</g><circle cx="{cx}" cy="{cy}" r="8" fill="{DUNKEL}"/>'
    s += f'<path d="M 20 {cy + r - 6} H 70 L 82 {cy + r - 1} L 70 {cy + r + 4} H 20 Z" fill="#7f8c8d"/>'
    s += f'<path class="wfl" style="stroke:#2e86c1;stroke-width:5;stroke-dasharray:10 6;opacity:1;animation-duration:.4s" d="M 82 {cy + r - 1} H {cx}"/>'
    s += _text(45, cy + r + 22, t("Düse", "Nozzle"), groesse=11)
    s += _text(150, 40, "Pelton", groesse=17, fett=True)
    s += _text(150, 260, t("Freistrahl trifft Becher", "Free jet hits buckets"), groesse=12)
    s += _text(150, 280, t("Fallhöhe 300–2.000 m", "Head 300–2,000 m"), groesse=12, fett=True, farbe="#c0392b")
    s += _text(150, 298, t("wenig Wasser, Alpen-Speicher", "little water, alpine storage"), groesse=11)
    # Francis: Spiralgehäuse (Draufsicht), Laufrad dreht
    cx, cy = 450, 150
    spirale = f"M {cx - 100} {cy - 72} H {cx} A 72 72 0 0 1 {cx} {cy + 72} A 60 60 0 0 1 {cx - 60} {cy} A 48 48 0 0 1 {cx} {cy - 48}"
    s += f'<path d="{spirale}" fill="none" stroke="#2e86c1" stroke-width="16"/><path class="wfl" d="{spirale}"/>'
    s += f'<g style="transform-origin:{cx}px {cy}px;animation:skrot 1s linear infinite">'
    for w in range(0, 360, 30):
        s += f'<path d="M {cx} {cy} Q {cx + 18} {cy - 20} {cx + 6} {cy - 36}" fill="none" stroke="#1b4f72" stroke-width="5" transform="rotate({w} {cx} {cy})"/>'
    s += f'</g><circle cx="{cx}" cy="{cy}" r="9" fill="{DUNKEL}"/>'
    s += _text(450, 40, "Francis", groesse=17, fett=True)
    s += _text(450, 260, t("Spirale → Laufrad → Saugrohr", "Spiral → runner → draft tube"), groesse=12)
    s += _text(450, 280, t("Fallhöhe 20–700 m", "Head 20–700 m"), groesse=12, fett=True, farbe="#c0392b")
    s += _text(450, 298, t("Allrounder, auch Pumpspeicher", "all-rounder, also pumped storage"), groesse=11)
    # Kaplan: Rohr mit verstellbarem Propeller (Seitenansicht)
    cx, cy = 750, 150
    s += f'<path d="M {cx - 45} 60 H {cx + 45} V 240 H {cx - 45} Z" fill="#aed6f1" stroke="{DUNKEL}" stroke-width="2"/>'
    for x in (cx - 30, cx - 10, cx + 10, cx + 30):
        s += f'<path class="wfl" style="stroke:#2e86c1;animation-duration:.8s" d="M {x} 60 V 240"/>'
    s += f'<line x1="{cx}" y1="45" x2="{cx}" y2="{cy}" stroke="{DUNKEL}" stroke-width="5"/>'
    s += f'<g style="transform-origin:{cx}px {cy}px;animation:skkap .5s linear infinite">'
    s += f'<ellipse cx="{cx - 22}" cy="{cy + 4}" rx="22" ry="8" fill="#1b4f72"/><ellipse cx="{cx + 22}" cy="{cy - 4}" rx="22" ry="8" fill="#1b4f72"/></g>'
    s += f'<circle cx="{cx}" cy="{cy}" r="9" fill="{DUNKEL}"/>'
    s += _text(750, 36, "Kaplan", groesse=17, fett=True)
    s += _text(750, 260, t("Propeller, Flügel verstellbar", "Propeller, adjustable blades"), groesse=12)
    s += _text(750, 280, t("Fallhöhe 2–30 m", "Head 2–30 m"), groesse=12, fett=True, farbe="#c0392b")
    s += _text(750, 298, t("viel Wasser, Flusskraftwerk", "lots of water, river plant"), groesse=11)
    s += _text(450, 324, t("Alle drei erreichen Wirkungsgrade um 90 %.", "All three reach efficiencies around 90 %."), groesse=12, fett=True)
    return _svg(s, 900, 330)


def gezeiten():
    s = ('<style>@keyframes sktide{0%,100%{transform:translateY(-26px)}50%{transform:translateY(26px)}}'
         '@keyframes sktide2{0%,100%{transform:translateY(-8px)}50%{transform:translateY(8px)}}</style>') + ROT + EXTRA
    s += '<rect width="800" height="300" fill="#eaf6fb"/>'
    s += '<g style="animation:sktide 8s ease-in-out infinite"><rect x="0" y="120" width="300" height="200" fill="#2e86c1"/></g>'
    s += '<g style="animation:sktide2 8s ease-in-out infinite;animation-delay:-2s"><rect x="340" y="120" width="260" height="200" fill="#5dade2"/></g>'
    s += '<path d="M 0 270 H 590 L 640 150 L 800 140 V 300 H 0 Z" fill="#7b7d7d"/>'
    s += '<path d="M 590 270 L 640 150 L 800 140 V 156 L 646 166 Z" fill="#82e0aa"/>'
    s += _haus(690, 120, 34) + _haus(745, 118, 30)
    s += f'<rect x="300" y="60" width="40" height="210" fill="#aab7b8" stroke="{DUNKEL}"/>'
    s += f'<rect x="290" y="200" width="60" height="40" rx="6" fill="#fdfefe" stroke="{DUNKEL}"/>' + _rad(320, 220, 16, 1.0)
    s += _text(150, 60, t("Offenes Meer: Ebbe und Flut", "Open sea: ebb and flow"), groesse=13, fett=True)
    s += _text(470, 60, t("Becken / Flussmündung", "Basin / estuary"), groesse=13, fett=True)
    s += _text(720, 80, t("Land", "Land"), groesse=14, fett=True, farbe="#1e8449")
    s += _text(320, 52, t("Damm mit Turbine", "Dam with turbine"), groesse=12, fett=True)
    s += _text(470, 82, t("Wasserstand folgt verzögert –", "Level follows with a delay –"), groesse=11)
    s += _text(470, 97, t("die Höhendifferenz treibt die Turbine", "the height difference drives the turbine"), groesse=11)
    s += _text(150, 290, t("z. B. La Rance (F): 240 MW, Tidenhub bis 13 m", "e.g. La Rance (F): 240 MW, tidal range up to 13 m"), groesse=11, farbe="#fdfefe")
    return _svg(s, 800, 300)


def wellen():
    """Wellenkraftwerke: Punktabsorber-Boje (offshore) und oszillierende Wassersäule (Küste)."""
    welle = "".join(f"Q {x + 20} 136 {x + 40} 150 T {x + 80} 150 " for x in range(0, 960, 80))
    s = ROT + EXTRA + '<rect width="800" height="320" fill="#eaf6fb"/>'
    s += f'<g style="animation:skwel 2.4s linear infinite"><path d="M 0 150 {welle} V 320 H 0 Z" fill="#2e86c1"/></g>'
    s += '<rect y="300" width="800" height="20" fill="#7b7d7d"/>'
    # Boje mit Lineargenerator
    s += f'<g style="animation:skbob 2.4s ease-in-out infinite"><ellipse cx="200" cy="146" rx="34" ry="14" fill="#f39c12" stroke="{DUNKEL}" stroke-width="2"/>'
    s += f'<line x1="200" y1="160" x2="200" y2="250" stroke="{DUNKEL}" stroke-width="3"/></g>'
    s += f'<rect x="185" y="250" width="30" height="50" rx="4" fill="#d5dbdb" stroke="{DUNKEL}"/>' + _text(200, 280, "G", groesse=12, fett=True)
    s += '<path class="strom" d="M 215 292 H 520"/>'
    s += _text(200, 60, t("Punktabsorber (Boje)", "Point absorber (buoy)"), groesse=13, fett=True)
    s += _text(200, 78, t("Boje hebt und senkt sich →", "Buoy moves up and down →"), groesse=11)
    s += _text(200, 93, t("Lineargenerator am Meeresgrund", "linear generator on the seabed"), groesse=11)
    # Küste mit oszillierender Wassersäule
    s += '<path d="M 640 300 V 70 H 800 V 300 Z" fill="#7b7d7d"/><path d="M 640 70 L 700 60 L 800 55 V 70 Z" fill="#82e0aa"/>'
    s += _haus(735, 30, 30)
    s += _text(700, 100, t("Land", "Land"), groesse=14, fett=True, farbe="#fdfefe")
    s += f'<path d="M 520 90 H 640 V 300 H 600 V 120 H 560 V 210 H 520 Z" fill="#aab7b8" stroke="{DUNKEL}" stroke-width="2"/>'
    s += '<g style="animation:skbob 2.4s ease-in-out infinite;animation-delay:-.6s"><rect x="560" y="165" width="40" height="140" fill="#2e86c1"/></g>'
    s += '<path class="wfl" style="stroke:#7f8c8d;stroke-width:3;animation-duration:.7s" d="M 580 150 V 92"/>'
    s += f'<rect x="562" y="66" width="36" height="22" rx="4" fill="#d5dbdb" stroke="{DUNKEL}"/>' + _rad(580, 77, 9, .5, farbe=DUNKEL)
    s += _text(480, 40, t("Oszillierende Wassersäule", "Oscillating water column"), groesse=13, fett=True)
    s += _text(480, 58, t("Welle drückt Luft durch die Turbine", "Wave pushes air through the turbine"), groesse=11)
    s += _text(330, 316, t("Noch im Versuchsstadium: Stürme, Salzwasser und Bewuchs setzen den Anlagen zu.", "Still experimental: storms, salt water and fouling stress the devices."), groesse=11, farbe="#fdfefe")
    return _svg(s, 800, 320)


def _gasmotor(x, y):
    """Hubkolbenmotor: zwei Zylinder mit auf- und abgehenden Kolben, Kurbelwelle, Schwungrad."""
    s = f'<rect x="{x}" y="{y}" width="90" height="80" rx="6" fill="#d5dbdb" stroke="{DUNKEL}" stroke-width="2"/>'
    for i, dx in enumerate((14, 50)):
        s += f'<rect x="{x + dx}" y="{y + 8}" width="26" height="46" fill="#fff" stroke="{DUNKEL}"/>'
        s += (f'<g style="animation:skkolb .5s ease-in-out infinite;animation-delay:-{i * .25}s">'
              f'<rect x="{x + dx + 2}" y="{y + 12}" width="22" height="14" fill="#7f8c8d"/>'
              f'<line x1="{x + dx + 13}" y1="{y + 26}" x2="{x + dx + 13}" y2="{y + 50}" stroke="{DUNKEL}" stroke-width="3"/></g>')
    s += f'<line x1="{x + 10}" y1="{y + 66}" x2="{x + 120}" y2="{y + 66}" stroke="{DUNKEL}" stroke-width="4"/>'
    s += (f'<g style="transform-origin:{x + 104}px {y + 66}px;animation:skrot .5s linear infinite">'
          f'<circle cx="{x + 104}" cy="{y + 66}" r="13" fill="#aab7b8" stroke="{DUNKEL}" stroke-width="2"/>'
          f'<line x1="{x + 104}" y1="{y + 54}" x2="{x + 104}" y2="{y + 78}" stroke="{DUNKEL}" stroke-width="3"/></g>')
    return s


def biogas():
    s = ROT + EXTRA + '<rect width="860" height="370" fill="#f4f6f6"/>'
    s += '<rect x="0" y="250" width="860" height="120" fill="#a9dfbf" opacity=".45"/><rect x="0" y="300" width="430" height="70" fill="#b9770e" opacity=".3"/>'
    for x in range(20, 120, 18):
        s += f'<path d="M {x} 245 V 200" stroke="#6b8e23" stroke-width="3"/><ellipse cx="{x + 4}" cy="210" rx="5" ry="10" fill="#f4d03f"/>'
    s += _text(65, 192, t("Mais, Gülle, Reststoffe", "Maize, manure, residues"), groesse=11, fett=True)
    s += _rohr("M 125 230 H 180", BRENNST, 8)
    s += '<path d="M 180 250 V 160 Q 270 70 360 160 V 250 Z" fill="#a9dfbf" stroke="#2c3e50" stroke-width="2"/>'
    s += '<path d="M 180 250 V 190 H 360 V 250 Z" fill="#7e5109" opacity=".7"/>'
    for i, x in enumerate(range(200, 350, 14)):
        s += f'<circle class="blase" style="animation-delay:-{i * .23:.2f}s" cx="{x}" cy="205" r="4" fill="#f4d03f"/>'
    s += _text(270, 268, t("Fermenter (≈ 40 °C, ohne Sauerstoff)", "Digester (≈ 40 °C, no oxygen)"), groesse=11, fett=True)
    s += _text(270, 140, "CH₄ + CO₂", groesse=14, fett=True)
    s += _rohr("M 270 105 V 60 H 500 V 120", "#f4d03f", 7)
    s += _text(390, 50, t("Biogas (≈ 53 % Methan)", "Biogas (≈ 53 % methane)"), groesse=12, fett=True)
    s += _gasmotor(455, 120) + _text(500, 222, t("BHKW: Gasmotor", "CHP: gas engine"), groesse=12, fett=True)
    s += _generator(578, 161, 60, 50)
    s += '<path class="strom" d="M 638 186 H 740"/>' + _mast(740, 140)
    s += _rohr("M 500 200 V 238 H 645", WAERME, 6)
    for x in (650, 700):
        s += _haus(x, 222, 36)
    s += _text(760, 128, t("Strom ≈ 40 %", "Power ≈ 40 %"), groesse=12, fett=True, farbe="#b7950b")
    s += _text(690, 268, t("Wärme ≈ 45 %", "Heat ≈ 45 %"), groesse=12, fett=True, farbe=WAERME)
    # Gärrest → Lager → Feld
    s += _rohr("M 360 235 H 395", "#7e5109", 7)
    s += f'<rect x="395" y="215" width="60" height="40" rx="6" fill="#a04000" stroke="{DUNKEL}" stroke-width="2"/>'
    s += _text(432, 278, t("Gärrestlager", "Digestate store"), anker="start", groesse=11, fett=True)
    s += _rohr("M 425 255 V 330 H 340", "#7e5109", 5, langsam=True)
    s += '<g style="animation:skfahr 6s ease-in-out infinite">'
    s += f'<rect x="200" y="308" width="70" height="26" rx="5" fill="#7e5109" stroke="{DUNKEL}"/>'
    s += f'<rect x="150" y="300" width="42" height="30" rx="4" fill="#27ae60" stroke="{DUNKEL}"/><rect x="160" y="290" width="22" height="14" fill="#d6eaf8" stroke="{DUNKEL}"/>'
    s += f'<line x1="192" y1="322" x2="200" y2="322" stroke="{DUNKEL}" stroke-width="3"/>'
    for cx, r in ((160, 13), (185, 9), (222, 9), (252, 9)):
        s += f'<circle cx="{cx}" cy="{346 - r}" r="{r}" fill="{DUNKEL}"/>'
    for i in range(5):
        s += (f'<circle cx="272" cy="326" r="3" fill="#7e5109" '
              f'style="animation:skspr .8s linear infinite;animation-delay:-{i * .16:.2f}s"/>')
    s += '</g>'
    s += _text(160, 364, t("Gärrest als Dünger zurück aufs Feld", "Digestate back to the field as fertiliser"), groesse=11, fett=True)
    s += '<defs><marker id="pf" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="#1e8449"/></marker></defs>'
    s += '<path d="M 60 300 V 258" stroke="#1e8449" stroke-width="2.5" stroke-dasharray="5 4" marker-end="url(#pf)"/>'
    s += _text(68, 285, t("Nährstoffe", "Nutrients"), anker="start", groesse=10, farbe="#1e8449")
    return _svg(s, 860, 370)


def geothermie():
    s = ROT + '<rect width="660" height="360" fill="#eaf6fb"/>'
    for y0, farbe in [(90, "#d4ac0d"), (150, "#ca6f1e"), (220, "#a04000")]:
        s += f'<rect x="0" y="{y0}" width="660" height="70" fill="{farbe}" opacity=".75"/>'
    s += '<rect x="0" y="290" width="660" height="70" fill="#922b21" opacity=".9"/>'
    s += _text(560, 330, t("Heißwasser-Reservoir", "Hot water reservoir"), groesse=12, fett=True, farbe="#fdfefe")
    s += _text(560, 346, t("z. B. Malm, 2–4 km, ≈ 120 °C", "e.g. Malm, 2–4 km, ≈ 120 °C"), groesse=11, farbe="#fdfefe")
    s += _rohr("M 180 320 V 55 H 250", DAMPF, 7) + _rohr("M 300 80 V 105 H 400 V 320", WASSER, 7)
    s += _pumpe(180, 260) + _text(165, 200, t("Förderbohrung", "Production well"), anker="end", groesse=12, fett=True)
    s += _text(415, 200, t("Reinjektion", "Reinjection"), anker="start", groesse=12, fett=True)
    s += f'<rect x="250" y="30" width="80" height="50" rx="8" fill="#fdf2e9" stroke="{DUNKEL}" stroke-width="2"/>'
    s += _text(290, 22, t("Wärmeübertrager", "Heat exchanger"), groesse=12, fett=True)
    # geschlossener Fernwärmekreis: Vorlauf oben, Rücklauf über die Hausanschlüsse zurück
    s += _rohr("M 330 40 H 630 V 82", WAERME, 5) + _rohr("M 630 82 H 345 V 68 H 330", "#f0b27a", 5)
    s += _pumpe(372, 82)
    for x in (430, 500, 570):
        s += _haus(x, 62, 40)
    s += _text(480, 32, t("Fernwärme-Vorlauf ≈ 90 °C", "District heat supply ≈ 90 °C"), groesse=11, fett=True, farbe=WAERME)
    s += _text(500, 106, t("Rücklauf ≈ 50 °C", "Return ≈ 50 °C"), groesse=11, farbe="#7e5109")
    s += _text(560, 125, t("zwei getrennte Kreisläufe:", "two separate loops:"), groesse=11, farbe="#fdfefe")
    s += _text(560, 140, t("Thermalwasser ↔ Fernwärme", "thermal water ↔ district heat"), groesse=11, farbe="#fdfefe")
    return _svg(s, 660, 360)


# ================================================================================================ Thermodynamik
def _pfeil(pts, breite, farbe):
    """Dicker Pfeil entlang eines Polygonzugs (letztes Segment mit Spitze), mit laufenden Strichen."""
    d = "M " + " L ".join(f"{x} {y}" for x, y in pts)
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    import math
    w = math.atan2(y2 - y1, x2 - x1)
    b = max(breite, 3)
    sp = [(x2 + math.cos(w) * b * .9, y2 + math.sin(w) * b * .9),
          (x2 + math.cos(w + math.pi / 2) * b, y2 + math.sin(w + math.pi / 2) * b),
          (x2 + math.cos(w - math.pi / 2) * b, y2 + math.sin(w - math.pi / 2) * b)]
    s = f'<path d="{d}" fill="none" stroke="{farbe}" stroke-width="{b:.1f}" stroke-linejoin="round"/>'
    s += f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in sp)}" fill="{farbe}"/>'
    if breite > 5:
        s += f'<path class="fl" d="{d}"/>'
    return s


def waermemaschine(t_h, t_c, pumpe=False):
    """Energieflussbild einer Carnot-Maschine. t_h, t_c in °C. Pfeilbreite ∝ Energiefluss."""
    th, tc = t_h + 273.15, t_c + 273.15
    eta = max(0.0, 1 - tc / th)
    s = '<rect width="460" height="340" fill="#fbfcfc"/>'
    s += f'<rect x="60" y="10" width="340" height="56" rx="10" fill="#f5b7b1" stroke="{DUNKEL}" stroke-width="2"/>'
    s += f'<rect x="60" y="274" width="340" height="56" rx="10" fill="#aed6f1" stroke="{DUNKEL}" stroke-width="2"/>'
    s += _text(230, 36, t("Wärmequelle", "Heat source") if not pumpe else t("Heizung (warm)", "Heating (warm)"), groesse=14, fett=True)
    s += _text(230, 54, f"T_H = {t_h:.0f} °C  ({th:.0f} K)", groesse=12)
    s += _text(230, 300, t("Umgebung / Kühlwasser", "Environment / cooling water") if not pumpe else t("Umgebung (kalt)", "Environment (cold)"), groesse=14, fett=True)
    s += _text(230, 318, f"T_C = {t_c:.0f} °C  ({tc:.0f} K)", groesse=12)
    s += f'<circle cx="200" cy="170" r="46" fill="#fdfefe" stroke="{DUNKEL}" stroke-width="3"/>'
    s += _text(200, 166, t("Wärme-", "Heat") if not pumpe else t("Wärme-", "Heat"), groesse=12, fett=True)
    s += _text(200, 182, t("kraftmaschine", "engine") if not pumpe else t("pumpe", "pump"), groesse=12, fett=True)
    skal = 0.4
    if not pumpe:
        q_h, w, q_c = 100, 100 * eta, 100 * (1 - eta)
        s += _pfeil([(200, 66), (200, 120)], q_h * skal, "#e74c3c")
        s += _pfeil([(246, 170), (350, 170)], max(w * skal, 2), "#f1c40f")
        s += _pfeil([(200, 216), (200, 262)], max(q_c * skal, 2), "#3498db")
        s += _text(245, 100, f"Q_zu = 100 %", anker="start", groesse=13, fett=True, farbe="#c0392b")
        s += _text(385, 165, t("Arbeit W", "Work W"), anker="start", groesse=13, fett=True, farbe="#b7950b")
        s += _text(385, 184, f"= {eta * 100:.0f} %", anker="start", groesse=13, fett=True, farbe="#b7950b")
        s += _text(245, 248, f"Q_ab = {(1 - eta) * 100:.0f} %", anker="start", groesse=13, fett=True, farbe="#2471a3")
    else:
        cop = th / max(th - tc, 1e-9)
        w, q_h = 100 / cop, 100
        q_c = q_h - w
        s += _pfeil([(200, 262), (200, 222)], q_c * skal, "#3498db")
        s += _pfeil([(360, 170), (252, 170)], max(w * skal, 2), "#f1c40f")
        s += _pfeil([(200, 124), (200, 104)], q_h * skal, "#e74c3c")
        s += _text(245, 100, f"Q_H = 100 %", anker="start", groesse=13, fett=True, farbe="#c0392b")
        s += _text(372, 152, t("Strom W", "Power W"), anker="start", groesse=13, fett=True, farbe="#b7950b")
        s += _text(372, 169, f"= {w:.0f} %", anker="start", groesse=13, fett=True, farbe="#b7950b")
        s += _text(245, 248, t(f"Umweltwärme {q_c:.0f} %", f"Ambient heat {q_c:.0f} %"), anker="start", groesse=13, fett=True, farbe="#2471a3")
        s += _text(60, 170, f"COP_C = {cop:.1f}", anker="start", groesse=14, fett=True)
    return _svg(_tief(s), 460, 340)


def _tief(s):
    """Indizes wie T_H, Q_ab als tiefgestellten Text darstellen."""
    import re
    return re.sub(r"([A-Za-zη])_(\w+)", r'\1<tspan baseline-shift="sub" font-size="75%">\2</tspan>', s)


def carnot_ts(t_h, t_c, pumpe=False):
    """T-s-Diagramm des Carnot-Prozesses mit umlaufendem Zustandspunkt (SMIL) und markierten Flächen.

    pumpe=False: rechtsdrehender Kreisprozess (Wärmekraftmaschine), pumpe=True: linksdrehend (Wärmepumpe)."""
    th, tc = t_h + 273.15, t_c + 273.15
    x0, x1, yb, yt = 150, 350, 290, 30
    tmax = max(th * 1.1, 400)
    y = lambda T: yb - (yb - yt) * T / tmax
    yh, yc = y(th), y(tc)
    xm = (x0 + x1) / 2
    s = '<rect width="500" height="340" fill="#fbfcfc"/>'
    s += f'<line x1="60" y1="{yb}" x2="470" y2="{yb}" stroke="{DUNKEL}" stroke-width="2"/><line x1="60" y1="{yb}" x2="60" y2="18" stroke="{DUNKEL}" stroke-width="2"/>'
    s += _text(478, yb + 18, "s", groesse=14, fett=True) + _text(48, 24, "T", groesse=14, fett=True)
    s += f'<rect x="{x0}" y="{yc}" width="{x1 - x0}" height="{yb - yc}" fill="#aed6f1" opacity=".7"/>'
    s += f'<rect x="{x0}" y="{yh}" width="{x1 - x0}" height="{yc - yh}" fill="#f9e79f"/>'
    s += f'<rect x="{x0}" y="{yh}" width="{x1 - x0}" height="{yc - yh}" fill="none" stroke="{DUNKEL}" stroke-width="3"/>'
    s += f'<line x1="55" y1="{yh}" x2="{x0}" y2="{yh}" stroke="#c0392b" stroke-dasharray="4 3"/>' + _text(52, yh + 4, "T_H", anker="end", groesse=12, farbe="#c0392b")
    s += f'<line x1="55" y1="{yc}" x2="{x0}" y2="{yc}" stroke="#2471a3" stroke-dasharray="4 3"/>' + _text(52, yc + 4, "T_C", anker="end", groesse=12, farbe="#2471a3")
    if not pumpe:
        punkte = [(x0, yh), (x1, yh), (x1, yc), (x0, yc)]                  # im Uhrzeigersinn
        s += _text(xm, (yh + yc) / 2 + 5, t("Arbeit W (gewonnen)", "Work W (gained)"), groesse=14, fett=True, farbe="#7d6608")
        s += _text(xm, (yc + yb) / 2 + 5, t("Abwärme Q_ab", "Waste heat Q_out"), groesse=13, fett=True, farbe="#1b4f72")
        s += _text(xm, yh - 8, t("1→2 Wärme zu bei T_H", "1→2 heat in at T_H"), groesse=11, farbe="#c0392b")
        rechts, links = (t("2→3 Entspannung", "2→3 expansion"), t("(Turbine)", "(turbine)")), (t("4→1 Verdichtung", "4→1 compression"), t("(Pumpe)", "(pump)"))
        unten = t("3→4 Wärme ab bei T_C", "3→4 heat out at T_C")
        formel = t("η_C = gelb / (gelb + blau) = 1 − T_C / T_H", "η_C = yellow / (yellow + blue) = 1 − T_C / T_H")
        dreh = t("↻ rechtsdrehend", "↻ clockwise")
    else:
        punkte = [(x0, yc), (x1, yc), (x1, yh), (x0, yh)]                  # gegen den Uhrzeigersinn
        s += _text(xm, (yh + yc) / 2 + 5, t("Strom W (zugeführt)", "Power W (supplied)"), groesse=14, fett=True, farbe="#7d6608")
        s += _text(xm, (yc + yb) / 2 + 5, t("Umweltwärme Q_C", "Ambient heat Q_C"), groesse=13, fett=True, farbe="#1b4f72")
        s += _text(xm, yh - 8, t("3→4 Heizwärme ab bei T_H", "3→4 heating heat out at T_H"), groesse=11, farbe="#c0392b")
        rechts, links = (t("2→3 Verdichtung", "2→3 compression"), t("(Verdichter)", "(compressor)")), (t("4→1 Entspannung", "4→1 expansion"), t("(Ventil)", "(valve)"))
        unten = t("1→2 Umweltwärme auf bei T_C", "1→2 ambient heat in at T_C")
        formel = t("COP_C = (gelb + blau) / gelb = T_H / (T_H − T_C)", "COP_C = (yellow + blue) / yellow = T_H / (T_H − T_C)")
        dreh = t("↺ linksdrehend", "↺ counter-clockwise")
    for n, (px, py) in enumerate(punkte, 1):
        s += _zustand(px, py, str(n))
    s += _text(x1 + 10, (yh + yc) / 2, rechts[0], anker="start", groesse=11) + _text(x1 + 10, (yh + yc) / 2 + 14, rechts[1], anker="start", groesse=11)
    s += _text(x0 - 10, (yh + yc) / 2, links[0], anker="end", groesse=11) + _text(x0 - 10, (yh + yc) / 2 + 14, links[1], anker="end", groesse=11)
    s += _text(xm, yc + 16, unten, groesse=11, farbe="#1b4f72")
    s += _text(470, 30, dreh, anker="end", groesse=13, fett=True)
    pfad = "M " + " L ".join(f"{px} {py}" for px, py in punkte) + " Z"
    s += (f'<circle r="8" fill="#e74c3c" stroke="#fff" stroke-width="2">'
          f'<animateMotion dur="6s" repeatCount="indefinite" path="{pfad}"/></circle>')
    s += _text(250, 330, formel, groesse=12, fett=True)
    return _svg(_tief(s), 500, 340)

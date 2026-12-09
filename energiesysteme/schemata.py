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

"""Rechenkern Kühlvarianten (ohne Streamlit).

Stündliche Simulation 1. Mai – 30. September eines Ein-Zonen-Gebäudes mit einer Speichermasse
(vereinfachtes 5R1C nach DIN EN ISO 13790) für vier Varianten:
  0 Basis (keine Maßnahmen, keine Kühlung)
  1 Passiv (Sonnenschutz, Nachtlüftung, Sonnenschutzglas, effiziente Geräte)
  2 PV + Kompressionskältemaschine
  3 Fernwärme + Absorptionskältemaschine
Wetter: synthetisch, Ingolstadt-ähnlich (48,8° N), mit Hitzewellen Mitte Juli und Mitte August.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

TAGE = 153                      # 1. Mai bis 30. September
N = TAGE * 24
LAT = math.radians(48.77)
ERSTER_WOCHENTAG = 4            # 1. Mai 2026 ist ein Freitag (0 = Montag)
HITZEWELLE_START = 73           # Tag-Index, Standardwoche im Dashboard

# Speichermasse nach DIN EN ISO 13790: C_m in Wh/(m²K) je m² NGF, A_m / A_f
MASSE = {"leicht": (31.0, 2.5), "mittel": (46.0, 2.5), "schwer": (72.0, 3.0)}
FC = {"keiner": 1.0, "innen": 0.65, "aussen": 0.25}
FASSADEN = (("S", 0.40), ("E", 0.25), ("W", 0.25), ("N", 0.10))
WOHNPROFIL = np.array([.6, .6, .6, .6, .6, .6, .8, 1, .8, .6, .6, .6,
                       .7, .7, .7, .7, .8, 1.2, 1.6, 1.6, 1.4, 1.2, .9, .7])
U_FENSTER = 1.1                 # W/(m²K)
H_OPAK = 0.3                    # W/K je m² NGF
RAUMHOEHE = 3.0
SCHWELLE_SONNENSCHUTZ = 200.0   # W/m² auf der Fassade
GRENZE_KH = 26.0                # DIN 4108-2, Klimaregion B
PV_RESTJAHR = 1 / 0.68 - 1        # Mai–Sep. liefern etwa 68 % des PV-Jahresertrags
ANNUITAET = 0.04 * 1.04 ** 20 / (1.04 ** 20 - 1)


def wochentag(tag: int) -> int:
    return (ERSTER_WOCHENTAG + tag) % 7


def wetter(delta_t: float = 0.0, seed: int = 1407) -> dict[str, np.ndarray]:
    """Synthetisches Stundenwetter: Außentemperatur und Einstrahlung auf Fassaden und PV (30° Süd)."""
    rng = np.random.default_rng(seed)
    wolken = np.zeros(TAGE)
    mittel = np.zeros(TAGE)
    c, a = 0.7, 0.0
    for d in range(TAGE):
        c = min(1.0, max(0.0, 0.4 * c + 0.6 * rng.random() ** 0.3))
        a = 0.75 * a + 1.4 * rng.standard_normal() - 2.0 * (c - 0.7)
        hw = 0.0
        if 73 <= d <= 81:
            hw, c = 6.5 * math.sin(math.pi * (d - 72) / 10), min(c, 0.12)
        if 104 <= d <= 108:
            hw, c = 3.5 * math.sin(math.pi * (d - 103) / 6), min(c, 0.2)
        wolken[d] = c
        mittel[d] = 9.5 + 10 * math.cos(2 * math.pi * (121 + d - 202) / 365) + a + hw + delta_t

    t = np.arange(N)
    tag = t // 24
    std = t % 24 + 0.5
    x = tag + std / 24 - 0.5                      # Tagesmittel auf Mittag zentriert, linear interpoliert
    tm = np.interp(x, np.arange(TAGE), mittel)
    c = wolken[tag]
    to = tm + (3 + 4.5 * (1 - c)) * np.cos(2 * np.pi * (std - 15) / 24)

    doy = 121 + tag
    dekl = np.radians(23.45) * np.sin(2 * np.pi * (284 + doy) / 365)
    w = np.radians((std - 1.24 - 12) * 15)        # Sommerzeit, 11,4° Ost
    cz = np.sin(LAT) * np.sin(dekl) + np.cos(LAT) * np.cos(dekl) * np.cos(w)
    tagsueber = cz > 0.02
    cz = np.where(tagsueber, cz, 1.0)
    sz = np.sqrt(np.clip(1 - cz ** 2, 0, None))
    az = np.arctan2(np.sin(w), np.cos(w) * np.sin(LAT) - np.tan(dekl) * np.cos(LAT))   # 0 = Süd, + West
    ghi = 1098 * cz * np.exp(-0.057 / cz) * (1 - 0.75 * c ** 3.4)
    kt = np.clip(ghi / (1367 * cz), 0, 1)
    kd = np.where(kt <= 0.22, 1 - 0.09 * kt,
                  np.where(kt <= 0.8, 0.9511 - 0.1604 * kt + 4.388 * kt ** 2 - 16.638 * kt ** 3 + 12.336 * kt ** 4,
                           0.165))                # Erbs
    dhi = ghi * kd
    dni = np.clip((ghi - dhi) / cz, 0, 1000)
    ghi, dhi, dni = (np.where(tagsueber, v, 0.0) for v in (ghi, dhi, dni))

    def flaeche(neigung: float, azimut: float) -> np.ndarray:
        cb = math.cos(neigung)
        ct = cz * cb + sz * math.sin(neigung) * np.cos(az - azimut)
        return dni * np.clip(ct, 0, None) + dhi * (1 + cb) / 2 + ghi * 0.2 * (1 - cb) / 2

    v = math.pi / 2
    return {"To": to, "S": flaeche(v, 0), "E": flaeche(v, -v), "W": flaeche(v, v), "N": flaeche(v, math.pi),
            "PV": flaeche(math.radians(30), 0), "GHI": ghi}


@dataclass
class Param:
    nutzung: str = "buero"          # buero | wohnen
    flaeche: float = 250.0          # m² NGF
    fensteranteil: float = 25.0     # % der NGF
    g: float = 0.6
    masse: str = "mittel"
    interne_last: float = 12.0      # W/m² in der Nutzungszeit (Wohnen: Tagesmittel)
    klima: float = 0.0              # K Zuschlag
    sonnenschutz: str = "aussen"
    nachtlueftung: float = 4.0      # 1/h
    sonnenschutzglas: bool = False
    effizient: bool = False
    passiv_bei_aktiv: bool = False
    sollwert: float = 26.0
    kaelte_wm2: float = 60.0        # installierte Kälteleistung W/m² NGF
    pv_kwp: float = 20.0
    vorlauf: float = 80.0           # °C Fernwärme
    preis_strom: float = 0.28
    verguetung: float = 0.08
    preis_fw: float = 0.07
    co2_strom: float = 0.36
    co2_fw: float = 0.12
    inv_kkm: float = 450.0          # €/kW Kälte
    inv_akm: float = 1100.0         # €/kW Kälte inkl. größerer Rückkühlung
    inv_pv: float = 1100.0          # €/kWp
    inv_ss_aussen: float = 350.0    # €/m² Fenster
    inv_ss_innen: float = 60.0
    inv_glas: float = 90.0          # Mehrkosten €/m² Fenster
    inv_nacht: float = 25.0         # €/m² NGF (Fensterantriebe, Regelung)

    @property
    def grenzwert(self) -> float:
        return 500.0 if self.nutzung == "buero" else 1200.0


@dataclass
class Ergebnis:
    name: str
    massnahmen: bool
    kuehlung: int                   # 0 keine, 1 Kompression, 2 Absorption
    Ti: np.ndarray
    Qc: np.ndarray                  # kW Kälte (Stundenmittel)
    nutzung: np.ndarray             # bool: bewertete Stunde
    kh: float
    h26: int
    tmax: float
    qc: float                       # kWh
    spitze: float                   # kW
    strom: np.ndarray = field(default_factory=lambda: np.zeros(N))     # kW el. Kältemaschine
    pv: np.ndarray = field(default_factory=lambda: np.zeros(N))        # kW PV
    waerme: np.ndarray = field(default_factory=lambda: np.zeros(N))    # kW Fernwärme
    netz: float = 0.0
    pv_eigen: float = 0.0
    pv_einsp: float = 0.0
    fw: float = 0.0
    co2: float = 0.0
    inv: float = 0.0
    betrieb: float = 0.0
    jahr: float = 0.0
    eer_mittel: float = 0.0
    cop: float = 0.0


def simuliere(w: dict, p: Param, massnahmen: bool, kuehlung: int, name: str) -> Ergebnis:
    A = p.flaeche
    vol = RAUMHOEHE * A
    aw = A * p.fensteranteil / 100
    buero = p.nutzung == "buero"
    g = min(p.g, 0.35) if (massnahmen and p.sonnenschutzglas) else p.g
    fc = FC[p.sonnenschutz] if massnahmen else 1.0
    nv = p.nachtlueftung if massnahmen else 0.0
    ef = 0.7 if (massnahmen and p.effizient) else 1.0
    cm, am = MASSE[p.masse]
    Cm, Him, Hem, Htw = cm * A, 9.1 * am * A, H_OPAK * A, U_FENSTER * aw

    # solare Gewinne je Stunde (Rahmenanteil 30 %, F_W 0,9 nach DIN V 18599, Sonnenschutz automatisch ab Schwelle)
    gs = np.zeros(N)
    for k, anteil in FASSADEN:
        I = w[k]
        gs += anteil * aw * g * 0.7 * 0.9 * I * np.where(I > SCHWELLE_SONNENSCHUTZ, fc, 1.0)

    t = np.arange(N)
    tag, h = t // 24, t % 24
    werktag = np.array([wochentag(d) < 5 for d in range(TAGE)])[tag]
    if buero:
        nutz = werktag & (h >= 7) & (h < 18)
        gi = A * ef * np.where(nutz, p.interne_last, 1.0)
        ach = np.where(werktag & (h >= 6) & (h < 19), 1.0, 0.3)
        betrieb = werktag & (h >= 6) & (h < 18)
    else:
        nutz = np.ones(N, bool)
        gi = A * ef * p.interne_last * WOHNPROFIL[h] / WOHNPROFIL.mean()
        ach = np.full(N, 0.5)
        betrieb = np.ones(N, bool)
    nacht = (h >= 22) | (h < 6)
    fenster = nutz if buero else (h >= 6) & (h < 22)   # Fensterlüftung durch Nutzer (DIN 4108-2: 3/h)

    To = w["To"]
    Ti = np.zeros(N)
    Qc = np.zeros(N)
    Tm = ti = 21.0
    soll = p.sollwert
    cap = p.kaelte_wm2 * A
    for i in range(N):
        to = To[i]
        n = ach[i]
        an = kuehlung > 0 and betrieb[i]
        if nv > 0 and nacht[i] and to < ti - 1 and ti > 20:
            n += nv
        elif not an and fenster[i] and ti > 23 and to < ti:
            n += 3.0
        He = Htw + 0.34 * n * vol
        Fi = 0.5 * gi[i] + 0.5 * gs[i]
        Fm = Fi
        q = 0.0
        for _ in range(4):                          # 15-min-Schritte
            x = (He * to + Him * Tm + Fi) / (He + Him)
            if an and x > soll:
                qq = min((x - soll) * (He + Him), cap)
                q += qq / 4
                x -= qq / (He + Him)
            Tm += 0.25 * (Him * (x - Tm) + Hem * (to - Tm) + Fm) / Cm
            ti = x
        Ti[i] = ti
        Qc[i] = q / 1000

    ueber = np.where(nutz, np.clip(Ti - GRENZE_KH, 0, None), 0)
    return Ergebnis(name=name, massnahmen=massnahmen, kuehlung=kuehlung, Ti=Ti, Qc=Qc, nutzung=nutz,
                    kh=float(ueber.sum()), h26=int((ueber > 0).sum()), tmax=float(Ti[nutz].max()),
                    qc=float(Qc.sum()), spitze=float(Qc.max()))


def bewerte(w: dict, p: Param, e: Ergebnis) -> Ergebnis:
    A = p.flaeche
    aw = A * p.fensteranteil / 100
    if e.massnahmen:
        e.inv += {"aussen": p.inv_ss_aussen, "innen": p.inv_ss_innen}.get(p.sonnenschutz, 0.0) * aw
        if p.sonnenschutzglas and p.g > 0.35:
            e.inv += p.inv_glas * aw
        if p.nachtlueftung > 0:
            e.inv += p.inv_nacht * A
    To = w["To"]
    if e.kuehlung == 1:
        eer = np.clip(0.45 * 280.15 / np.maximum(To + 5, 0.5), 2, 7)    # Verdampfung 7 °C, Kondensation To + 12 K
        e.strom = e.Qc / eer
        G = w["PV"]
        e.pv = p.pv_kwp * G / 1000 * 0.85 * (1 - 0.004 * (To + 0.03 * G - 25))
        eigen = np.minimum(e.pv, e.strom)
        e.pv_eigen = float(eigen.sum())
        e.pv_einsp = float((e.pv - eigen).sum()) + float(e.pv.sum()) * PV_RESTJAHR   # Okt.–Apr. voll eingespeist
        e.netz = float((e.strom - eigen).sum())
        e.eer_mittel = e.qc / max(float(e.strom.sum()), 1e-9)
        e.inv += p.inv_kkm * p.kaelte_wm2 * A / 1000 + p.inv_pv * p.pv_kwp
    elif e.kuehlung == 2:
        e.cop = min(0.75, max(0.3, 0.75 - 0.02 * max(0.0, 88 - p.vorlauf)))
        e.waerme = e.Qc / e.cop
        e.fw = float(e.waerme.sum())
        e.netz = 0.04 * e.qc                                             # Pumpen, Rückkühlwerk
        e.inv += p.inv_akm * p.kaelte_wm2 * A / 1000
    e.co2 = e.netz * p.co2_strom + e.fw * p.co2_fw
    e.betrieb = e.netz * p.preis_strom + e.fw * p.preis_fw - e.pv_einsp * p.verguetung
    e.jahr = e.betrieb + e.inv * ANNUITAET
    return e


def rechne(p: Param, namen: tuple[str, str, str, str]) -> tuple[dict, list[Ergebnis]]:
    w = wetter(p.klima)
    var = [(False, 0), (True, 0), (p.passiv_bei_aktiv, 1), (p.passiv_bei_aktiv, 2)]
    return w, [bewerte(w, p, simuliere(w, p, m, k, n)) for (m, k), n in zip(var, namen)]


if __name__ == "__main__":
    import time
    t0 = time.time()
    w, erg = rechne(Param(), ("Basis", "Passiv", "PV+KKM", "FW+AKM"))
    print(f"{time.time() - t0:.2f} s  To {w['To'].min():.1f}..{w['To'].max():.1f} °C")
    for e in erg:
        print(f"{e.name:8s} Kh {e.kh:7.0f}  h>26 {e.h26:5d}  Tmax {e.tmax:5.1f}  Qc {e.qc:7.0f} kWh  "
              f"Spitze {e.spitze:5.1f} kW  Netz {e.netz:6.0f}  PV {e.pv_eigen:5.0f}/{e.pv_einsp:5.0f}  "
              f"FW {e.fw:6.0f}  CO2 {e.co2:6.0f} kg  Inv {e.inv:7.0f}  Jahr {e.jahr:6.0f} €")

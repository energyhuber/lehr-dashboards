"""Rechenkern für die Abschnitte Wirtschaftlichkeit und Strommärkte (ohne Streamlit)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

DATEN = Path(__file__).resolve().parent / "daten"

# ----------------------------------------------------------------------------------------------
# Investitionsrechnung
# ----------------------------------------------------------------------------------------------


def anf(i: float, n: int) -> float:
    """Annuitätenfaktor (Kapitalwiedergewinnungsfaktor)."""
    if abs(i) < 1e-12:
        return 1.0 / n
    q = (1 + i) ** n
    return i * q / (q - 1)


def barwert(zahlungen: np.ndarray, i: float) -> np.ndarray:
    """Barwerte einer Zahlungsreihe; Index 0 = heute."""
    t = np.arange(len(zahlungen))
    return np.asarray(zahlungen, float) / (1 + i) ** t


def kapitalwert(zahlungen, i: float) -> float:
    return float(barwert(np.asarray(zahlungen, float), i).sum())


def interner_zinsfuss(zahlungen, lo: float = -0.99, hi: float = 2.0) -> float | None:
    """Interner Zinsfuß per Bisektion (None, wenn kein Vorzeichenwechsel)."""
    z = np.asarray(zahlungen, float)
    f_lo, f_hi = kapitalwert(z, lo), kapitalwert(z, hi)
    if f_lo * f_hi > 0:
        return None
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        f_mid = kapitalwert(z, mid)
        if f_lo * f_mid <= 0:
            hi = mid
        else:
            lo, f_lo = mid, f_mid
    return 0.5 * (lo + hi)


def amortisation(zahlungen) -> float | None:
    """Zeitpunkt (Jahre, linear interpoliert), ab dem die kumulierte Summe ≥ 0 ist."""
    kum = np.cumsum(np.asarray(zahlungen, float))
    for t in range(1, len(kum)):
        if kum[t] >= 0 > kum[t - 1]:
            return t - 1 + (-kum[t - 1]) / (kum[t] - kum[t - 1])
    return None if kum[-1] < 0 else 0.0


# ----------------------------------------------------------------------------------------------
# Stromgestehungskosten
# ----------------------------------------------------------------------------------------------

# Standardannahmen in Anlehnung an die Übung „Berechnung Stromgestehungskosten“ (Kap. 6)
TECHNOLOGIEN = pd.DataFrame(
    [
        # name,          farbe,     inv €/kW, fix €/kW/a, FLH,  η,    Brennstoff, EF t/MWh_th
        ("Solar PV",      "#f2b705",   800,  15,  1000, 1.00, "–",        0.00),
        ("Wind Onshore",  "#4fb3e8",  1200,  30,  2000, 1.00, "–",        0.00),
        ("Wind Offshore", "#2f5aa8",  2500,  80,  2700, 1.00, "–",        0.00),
        ("Kernenergie",   "#d62728",  6000, 100,  7000, 0.33, "Uran",     0.00),
        ("Braunkohle",    "#7b4a1e",  1800,  40,  7000, 0.40, "Braunkohle", 0.40),
        ("Steinkohle",    "#555555",  1200,  35,  4000, 0.45, "Steinkohle", 0.34),
        ("GuD (Erdgas)",  "#e07b39",   800,  20,  3000, 0.58, "Erdgas",   0.20),
        ("Gasturbine",    "#f0b27a",   450,  15,   500, 0.38, "Erdgas",   0.20),
    ],
    columns=["Technologie", "Farbe", "Investition", "Fixkosten", "Volllaststunden",
             "Wirkungsgrad", "Brennstoff", "Emissionsfaktor"],
)

BRENNSTOFFPREISE = {"–": 0.0, "Uran": 3.3, "Braunkohle": 5.0, "Steinkohle": 15.0, "Erdgas": 35.0}


def lcoe_teile(inv, fix, flh, eta, p_br, ef, p_co2, i, n, var_om=0.0) -> dict:
    """LCOE-Bestandteile in €/MWh_el (Jahresscheiben-Methode)."""
    flh = max(float(flh), 1e-6)
    return {
        "Kapital": inv * anf(i, n) * 1000 / flh,
        "Fix": fix * 1000 / flh,
        "Brennstoff": p_br / eta,
        "CO2": ef * p_co2 / eta,
        "Var": var_om,
    }


def lcoe_diskontiert(inv, fix, flh, eta, p_br, ef, p_co2, i, n) -> float:
    """LCOE als Quotient diskontierter Kosten und diskontierter Strommengen (1 kW Anlage)."""
    t = np.arange(1, n + 1)
    df = 1 / (1 + i) ** t
    e = flh / 1000.0                                   # MWh je kW und Jahr
    kosten = inv + ((fix + e * (p_br + ef * p_co2) / eta) * df).sum()
    return kosten / (e * df).sum()


# ----------------------------------------------------------------------------------------------
# Strommarkt: Kraftwerkspark und Dispatch (nach Excel „Flexmärkte03_SimulationDispatch“)
# ----------------------------------------------------------------------------------------------

PARK = pd.DataFrame(
    [
        # name,        farbe,     GW,     Verfügb., Brennstoff, η,    EF t/MWh_th, var. O&M €/MWh
        ("Kernenergie", "#c0392b", 12.075, 0.70, "Uran",       1.00, 0.00, 0.0),
        ("Braunkohle",  "#7b4a1e", 23.0,   0.75, "Braunkohle", 0.38, 0.40, 2.5),
        ("Steinkohle neu", "#7f7f7f", 7.914, 0.75, "Steinkohle", 0.43, 0.33, 1.5),
        ("Steinkohle alt", "#4d4d4d", 25.214, 0.70, "Steinkohle", 0.40, 0.33, 2.0),
        ("GuD",         "#e67e22", 17.59,  0.95, "Erdgas",     0.55, 0.20, 2.0),
        ("Gasturbine",  "#f5b041", 10.317, 0.95, "Erdgas",     0.35, 0.20, 1.0),
        ("Öl",          "#8e44ad", 7.233,  0.90, "Öl",         0.30, 0.28, 2.0),
    ],
    columns=["Kraftwerk", "Farbe", "Leistung", "Verfuegbarkeit", "Brennstoff", "Wirkungsgrad",
             "Emissionsfaktor", "VarOM"],
)

PREISE_MARKT = {"Uran": 10.0, "Braunkohle": 3.0, "Steinkohle": 12.0, "Erdgas": 35.0, "Öl": 45.0}


def grenzkosten(p_br, eta, ef, p_co2, var_om=0.0) -> float:
    """Grenzkosten in €/MWh_el. Uran-Preis ist schon auf MWh_el bezogen (η=1)."""
    return (p_br + ef * p_co2) / eta + var_om


ETA_STREUUNG = (-0.04, -0.015, 0.01, 0.035)        # Wirkungsgradspanne innerhalb einer Kraftwerksklasse


def merit_order(park: pd.DataFrame, preise: dict, p_co2: float, streuung: bool = True) -> pd.DataFrame:
    """Merit Order; jede fossile Klasse wird in Blöcke mit leicht verschiedenem Wirkungsgrad geteilt."""
    df = park.copy()
    df["Verfuegbar"] = df["Leistung"] * df["Verfuegbarkeit"]
    if streuung:
        bloecke = []
        for _, r in df.iterrows():
            if r["Brennstoff"] == "Uran":
                bloecke.append(r)
                continue
            for d in ETA_STREUUNG:
                b = r.copy()
                b["Wirkungsgrad"] = r["Wirkungsgrad"] + d
                b["Verfuegbar"] = r["Verfuegbar"] / len(ETA_STREUUNG)
                bloecke.append(b)
        df = pd.DataFrame(bloecke).reset_index(drop=True)
    df["Grenzkosten"] = [grenzkosten(preise[b], e, f, p_co2, v) for b, e, f, v in
                         zip(df["Brennstoff"], df["Wirkungsgrad"], df["Emissionsfaktor"], df["VarOM"])]
    df["CO2_t_MWh"] = df["Emissionsfaktor"] / df["Wirkungsgrad"]
    df = df.sort_values("Grenzkosten", kind="stable").reset_index(drop=True)
    df["Bis"] = df["Verfuegbar"].cumsum()
    df["Von"] = df["Bis"] - df["Verfuegbar"]
    return df


def profile_laden() -> pd.DataFrame:
    df = pd.read_csv(DATEN / "profile_2017.csv", parse_dates=["zeit"])
    return df


def batterie_fahren(rest: np.ndarray, leistung_gw: float, energie_gwh: float, eta: float = 0.85) -> tuple:
    """Einfache Batteriestrategie: Glätten der Residuallast um ihr Tagesmittel.

    Liegt die Residuallast unter dem Mittel des Tages, wird geladen, darüber entladen – jeweils höchstens so viel,
    dass die Residuallast auf das Tagesmittel kommt, begrenzt durch Leistung und Füllstand.
    Gibt Laden (GW, aus dem Netz), Entladen (GW, ins Netz) und Füllstand (GWh) zurück.
    """
    n = len(rest)
    laden, entladen, soc = np.zeros(n), np.zeros(n), np.zeros(n)
    if leistung_gw <= 0 or energie_gwh <= 0:
        return laden, entladen, soc
    tage = n // 24
    mittel = np.repeat(rest[: tage * 24].reshape(tage, 24).mean(axis=1), 24)
    mittel = np.r_[mittel, np.full(n - len(mittel), rest[tage * 24:].mean() if n > tage * 24 else 0.0)]
    w = eta ** 0.5                                                                # Wirkungsgrad je Richtung
    e = energie_gwh / 2                                                           # Start halb voll
    for k in range(n):
        d = rest[k] - mittel[k]
        if d < 0:                                                                 # Laden
            c = min(-d, leistung_gw, (energie_gwh - e) / w)
            laden[k] = c
            e += c * w
        elif d > 0:                                                               # Entladen
            x = min(d, leistung_gw, e * w)
            entladen[k] = x
            e -= x / w
        soc[k] = e
    return laden, entladen, soc


def dispatch(profile: pd.DataFrame, mo: pd.DataFrame, wind_on_gw: float, wind_off_gw: float,
             pv_gw: float, sonstige_gw: float = 1.4, last_faktor: float = 1.0,
             batt_gw: float = 0.0, batt_gwh: float = 0.0, batt_eta: float = 0.85,
             dsm_gw: float = 0.0, dsm_preis: float = 1000.0, preis_knappheit: float = 3000.0) -> pd.DataFrame:
    """Stündlicher Einsatz nach Merit Order, Preis = Grenzkosten des letzten Kraftwerks.

    Erneuerbare (Grenzkosten 0) decken zuerst; Überschuss wird abgeregelt (Preis 0). Eine Batterie glättet die
    Residuallast. Reicht der Kraftwerkspark nicht, wird Last abgeschaltet (Lastmanagement zum Preis dsm_preis);
    reicht auch das nicht, bleibt Last ungedeckt (Knappheitspreis).
    """
    last = profile["last_mw"].to_numpy() * last_faktor / 1000.0                    # GW
    wind_on = wind_on_gw * profile["cf_wind_on"].to_numpy()
    wind_off = wind_off_gw * profile["cf_wind_off"].to_numpy()
    pv = pv_gw * profile["cf_pv"].to_numpy()
    ee = wind_on + wind_off + pv + sonstige_gw
    laden, entladen, soc = batterie_fahren(last - ee, batt_gw, batt_gwh, batt_eta)
    rest = last - ee + laden - entladen                                           # Residuallast nach Batterie
    out = {"zeit": profile["zeit"], "Last": last, "Wind Onshore": wind_on,
           "Wind Offshore": wind_off, "Solar PV": pv, "Bio/Wasser": np.full_like(last, sonstige_gw),
           "Batterie laden": laden, "Batterie entladen": entladen, "Batterie Füllstand": soc}
    rest_pos = np.clip(rest, 0, None)
    preis = np.zeros_like(last)
    co2 = np.zeros_like(last)                                                     # kt je Stunde
    for _, k in mo.iterrows():
        p = np.clip(rest_pos - k["Von"], 0, k["Verfuegbar"])
        out[k["Kraftwerk"]] = out.get(k["Kraftwerk"], 0) + p
        co2 += p * k["CO2_t_MWh"]
        preis = np.where(p > 1e-9, k["Grenzkosten"], preis)
    park_gw = mo["Bis"].iloc[-1] if len(mo) else 0.0
    fehlt = np.clip(rest_pos - park_gw, 0, None)
    dsm = np.minimum(fehlt, dsm_gw)
    ungedeckt = fehlt - dsm
    preis = np.where(dsm > 1e-9, dsm_preis, preis)
    preis = np.where(ungedeckt > 1e-9, preis_knappheit, preis)
    out["Lastmanagement"] = dsm
    out["Ungedeckt"] = ungedeckt
    out["CO2"] = co2
    ueberschuss = np.clip(-rest, 0, None)
    out["Abregelung"] = ueberschuss
    out["Preis"] = preis
    df = pd.DataFrame(out)
    # Abregelung anteilig von Wind und PV abziehen, damit die Bilanz stimmt
    var = wind_on + wind_off + pv
    anteil = np.divide(ueberschuss, var, out=np.zeros_like(var), where=var > 1e-9).clip(0, 1)
    for s_ in ("Wind Onshore", "Wind Offshore", "Solar PV"):
        df[s_ + " (eingespeist)"] = df[s_] * (1 - anteil)
    return df


def marktwert(erzeugung: np.ndarray, preis: np.ndarray) -> float:
    e = np.asarray(erzeugung, float)
    return float((e * preis).sum() / e.sum()) if e.sum() > 0 else float("nan")

# ----------------------------------------------------------------------------------------------
# Wasserstoffgestehungskosten (LCOH)
# ----------------------------------------------------------------------------------------------

LHV_H2 = 33.33          # kWh/kg (unterer Heizwert)


def lcoh_teile(inv, fix_anteil, flh, eta, p_el, i, n, lhv=LHV_H2) -> dict:
    """LCOH-Bestandteile eines Elektrolyseurs in €/kg H2 (Jahresscheiben-Methode).

    inv in €/kW_el, fix_anteil = jährliche Fixkosten als Anteil der Investition, flh = Volllaststunden,
    eta = Wirkungsgrad Strom -> H2 (Heizwert), p_el in €/MWh_el.
    """
    h2 = max(float(flh), 1e-6) * eta / lhv            # kg H2 je kW_el und Jahr
    return {
        "Kapital": inv * anf(i, n) / h2,
        "Fix": inv * fix_anteil / h2,
        "Strom": p_el * lhv / (eta * 1000.0),
    }


def lcoh_grau(p_gas, p_co2, eta=0.76, ef=0.202, kapital=0.35, lhv=LHV_H2) -> dict:
    """Graues Wasserstoff aus Erdgas-Dampfreformierung in €/kg H2 (Gas, CO2, Kapital+Fix)."""
    gas_kwh = lhv / eta
    return {"Gas": gas_kwh * p_gas / 1000.0, "CO2": gas_kwh * ef * p_co2 / 1000.0, "Kapital": kapital}


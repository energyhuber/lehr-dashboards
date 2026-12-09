"""Rechenkern PtX-Kostenkette (ohne Streamlit): Strom -> Wasserstoff -> NH3 / Methanol / E-Kerosin.

Alle Werte sind grobe Lehrwerte (Größenordnungen), keine Projektkalkulation.
"""

from __future__ import annotations

LHV_H2 = 33.33  # kWh/kg


def anf(i: float, n: int) -> float:
    """Annuitätenfaktor."""
    if abs(i) < 1e-12:
        return 1.0 / n
    q = (1 + i) ** n
    return i * q / (q - 1)


# name: (Icon, LHV kWh/kg, kg H2 je kg Produkt, kg CO2 je kg Produkt, Zusatzstrom kWh/kg,
#        Synthese Kapital+Betrieb €/kg, fossile Referenz: Gas kWh_th/kg, Prozess-CO2 kg/kg,
#        Basispreis Referenz €/kg (ohne Gas/CO2), Referenz-Bezeichnung)
PRODUKTE = {
    "H2": dict(icon="💧", lhv=LHV_H2, h2=1.0, co2=0.0, el_extra=0.0, synth=0.0,
               ref_gas=LHV_H2 / 0.76, ref_co2=8.9, ref_base=0.35,
               ref_de="grauer H₂ (Erdgas-SMR)", ref_en="grey H₂ (natural-gas SMR)"),
    "NH3": dict(icon="🧪", lhv=5.17, h2=0.178, co2=0.0, el_extra=0.5, synth=0.10,
                ref_gas=8.0, ref_co2=1.8, ref_base=0.10,
                ref_de="grauer Ammoniak (Haber-Bosch, Erdgas)", ref_en="grey ammonia (Haber-Bosch, natural gas)"),
    "MeOH": dict(icon="⚗️", lhv=5.53, h2=0.189, co2=1.375, el_extra=0.25, synth=0.12,
                 ref_gas=9.2, ref_co2=0.7, ref_base=0.08,
                 ref_de="fossiles Methanol (Erdgas)", ref_en="fossil methanol (natural gas)"),
    "FT": dict(icon="✈️", lhv=11.9, h2=0.476, co2=3.14, el_extra=0.8, synth=0.45,
               ref_gas=0.0, ref_co2=3.16, ref_base=0.65,
               ref_de="fossiles Kerosin (inkl. CO₂ der Verbrennung)", ref_en="fossil kerosene (incl. combustion CO₂)"),
}

NAMEN = {
    "H2": ("Wasserstoff", "Hydrogen"),
    "NH3": ("Ammoniak", "Ammonia"),
    "MeOH": ("Methanol", "Methanol"),
    "FT": ("E-Kerosin (Fischer-Tropsch)", "E-kerosene (Fischer-Tropsch)"),
}


def kosten(prod: str, p_el: float, flh: float, inv: float, fix: float, eta: float, i: float, n: int,
           c_co2_quelle: float) -> dict:
    """Herstellkosten in €/kg Produkt, aufgeteilt in Bestandteile; dazu Wirkungsgrad Strom -> Produkt."""
    P = PRODUKTE[prod]
    h2_je_kw = max(flh, 1e-6) * eta / LHV_H2                    # kg H2 je kW_el und Jahr
    ely_kap = inv * anf(i, n) / h2_je_kw * P["h2"]
    ely_fix = inv * fix / h2_je_kw * P["h2"]
    strom_h2 = p_el * LHV_H2 / (eta * 1000) * P["h2"]
    strom_syn = p_el * P["el_extra"] / 1000
    co2 = c_co2_quelle * P["co2"] / 1000
    syn = P["synth"]
    strom_je_kg = P["h2"] * LHV_H2 / eta + P["el_extra"]        # kWh_el je kg Produkt
    return {"Elektrolyseur (Kapital)": ely_kap, "Elektrolyseur (Fix)": ely_fix, "Strom": strom_h2 + strom_syn,
            "CO2-Quelle": co2, "Synthese": syn,
            "_summe": ely_kap + ely_fix + strom_h2 + strom_syn + co2 + syn,
            "_eta": P["lhv"] / strom_je_kg, "_strom_kwh": strom_je_kg}


def fossil(prod: str, p_gas: float, p_co2: float, p_oel: float) -> dict:
    """Fossile Referenz in €/kg Produkt (Gas, CO2, Basis)."""
    P = PRODUKTE[prod]
    basis = P["ref_base"] if prod != "FT" else p_oel
    return {"Basis": basis, "Gas": P["ref_gas"] * p_gas / 1000, "CO2": P["ref_co2"] * p_co2 / 1000}


def je_mwh(wert_je_kg: float, prod: str) -> float:
    """€/kg -> €/MWh (Heizwert)."""
    return wert_je_kg / PRODUKTE[prod]["lhv"] * 1000


def pel_parität(prod, flh, inv, fix, eta, i, n, c_co2_quelle, ziel) -> float:
    """Strompreis (€/MWh), bei dem die Herstellkosten gleich ``ziel`` (€/kg) sind (linear in p_el)."""
    k0 = kosten(prod, 0.0, flh, inv, fix, eta, i, n, c_co2_quelle)["_summe"]
    k1 = kosten(prod, 100.0, flh, inv, fix, eta, i, n, c_co2_quelle)["_summe"]
    steigung = (k1 - k0) / 100.0
    return (ziel - k0) / steigung if steigung > 0 else float("nan")

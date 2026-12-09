"""PtX-Kostenkette interaktiv: Strom -> Wasserstoff -> Ammoniak / Methanol / E-Kerosin.

Herstellkosten = Elektrolyseur (Kapital + Fix) + Strom + CO2-Quelle + Synthese, verglichen mit der fossilen Referenz.
Alle Werte sind Lehrwerte (Größenordnungen).
"""

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from ptxmodel import NAMEN, PRODUKTE, fossil, je_mwh, kosten, pel_parität

st.set_page_config(page_title="PtX-Kosten", page_icon="⚗️", layout="wide")

LANG = st.sidebar.radio("Sprache / Language", ["Deutsch", "English"], horizontal=True)
DE = LANG == "Deutsch"


def t(de: str, en: str) -> str:
    return de if DE else en


def zahl(x, nk=2):
    s = f"{x:,.{nk}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if DE else s


FARBEN = {"Elektrolyseur (Kapital)": "#3b6fb6", "Elektrolyseur (Fix)": "#8fb3e0", "Strom": "#2e8b57",
          "CO2-Quelle": "#8e6bbf", "Synthese": "#e8a000", "Basis": "#999999", "Gas": "#e07b39", "CO2": "#555555"}
LABEL = {"Elektrolyseur (Kapital)": t("Elektrolyseur Kapital", "Electrolyser capital"),
         "Elektrolyseur (Fix)": t("Elektrolyseur fix", "Electrolyser fixed"),
         "Strom": t("Strom", "Electricity"), "CO2-Quelle": t("CO₂-Quelle", "CO₂ source"),
         "Synthese": t("Synthese", "Synthesis"), "Basis": t("Basis/Kapital", "Base/capital"),
         "Gas": t("Erdgas", "Natural gas"), "CO2": t("CO₂-Kosten", "CO₂ cost")}


def pname(k):
    return NAMEN[k][0 if DE else 1]


def layout(fig, h=430, **kw):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=45, b=10), legend=dict(orientation="h", y=-0.2), **kw)
    return fig


st.title(t("⚗️ PtX-Kosten: vom Strom zum Kraftstoff", "⚗️ PtX cost: from electricity to fuels"))
st.markdown(t(
    "Power-to-X macht aus **Strom, Wasser und (CO₂ oder Stickstoff)** Wasserstoff und daraus Ammoniak, Methanol oder "
    "E-Kerosin. Was kostet ein Kilogramm – und wann ist es günstiger als die **fossile Referenz**? "
    "Eingaben stehen jeweils bei den Grafiken; alle Werte sind grobe Lehrwerte.",
    "Power-to-X turns **electricity, water and (CO₂ or nitrogen)** into hydrogen and from it ammonia, methanol or "
    "e-kerosene. What does a kilogram cost – and when is it cheaper than the **fossil reference**? "
    "Inputs are next to the charts; all values are rough teaching values."))

tabs = st.tabs([t("🔗 Kostenkette", "🔗 Cost chain"), t("⚖️ Produktvergleich", "⚖️ Product comparison"),
                t("🗺️ Sensitivität", "🗺️ Sensitivity"), t("📋 Annahmen", "📋 Assumptions")])


def eingaben(prefix: str, mit_co2: bool = True):
    a = st.columns(5)
    p_el = a[0].slider(t("Strompreis (€/MWh)", "Electricity price (€/MWh)"), 0, 150, 40, 5, key=prefix + "pel")
    flh = a[1].slider(t("Elektrolyseur-VLS (h/a)", "Electrolyser FLH (h/a)"), 1000, 8000, 4500, 250, key=prefix + "flh")
    inv = a[2].slider(t("Elektrolyseur (€/kW)", "Electrolyser (€/kW)"), 400, 2000, 900, 50, key=prefix + "inv")
    eta = a[3].slider(t("Wirkungsgrad (%)", "Efficiency (%)"), 50, 80, 65, 1, key=prefix + "eta") / 100
    i = a[4].slider(t("Zins (%)", "Interest (%)"), 2.0, 12.0, 7.0, 0.5, key=prefix + "i") / 100
    b = st.columns(5)
    fix = b[0].slider(t("Fixkosten (% Inv./a)", "Fixed cost (% inv./a)"), 1.0, 6.0, 3.0, 0.5, key=prefix + "fix") / 100
    n = b[1].slider(t("Lebensdauer (a)", "Lifetime (a)"), 10, 30, 20, key=prefix + "n")
    quellen = {60: t("Punktquelle (60 €/t)", "Point source (60 €/t)"),
               100: t("Biogene Quelle (100 €/t)", "Biogenic source (100 €/t)"),
               300: t("Direct Air Capture (300 €/t)", "Direct air capture (300 €/t)")}
    c_co2 = b[2].selectbox(t("CO₂-Quelle", "CO₂ source"), list(quellen), format_func=quellen.get, key=prefix + "q")
    g = st.columns(3)
    p_gas = g[0].slider(t("Referenz: Erdgas (€/MWh_th)", "Reference: natural gas (€/MWh_th)"), 10, 100, 35, 5, key=prefix + "gas")
    p_co2 = g[1].slider(t("Referenz: CO₂-Preis (€/t)", "Reference: CO₂ price (€/t)"), 0, 300, 80, 5, key=prefix + "co2")
    p_oel = g[2].slider(t("Referenz: Rohöl-Kerosin (€/kg)", "Reference: jet fuel (€/kg)"), 0.3, 1.5, 0.65, 0.05, key=prefix + "oel")
    return dict(p_el=p_el, flh=flh, inv=inv, eta=eta, i=i, fix=fix, n=n, c_co2=c_co2, p_gas=p_gas, p_co2=p_co2, p_oel=p_oel)


def kosten_von(prod, E, **over):
    a = dict(p_el=E["p_el"], flh=E["flh"], inv=E["inv"], fix=E["fix"], eta=E["eta"], i=E["i"], n=E["n"],
             c_co2_quelle=E["c_co2"])
    a.update(over)
    return kosten(prod, a["p_el"], a["flh"], a["inv"], a["fix"], a["eta"], a["i"], a["n"], a["c_co2_quelle"])


# ==============================================================================================
with tabs[0]:
    prod = st.radio(t("Produkt", "Product"), list(PRODUKTE), format_func=lambda k: PRODUKTE[k]["icon"] + " " + pname(k),
                    horizontal=True, key="prod")
    E = eingaben("a_")
    K = kosten_von(prod, E)
    F = fossil(prod, E["p_gas"], E["p_co2"], E["p_oel"])
    sk, sf = K["_summe"], sum(F.values())
    P = PRODUKTE[prod]

    m = st.columns(4)
    m[0].metric(t("PtX-Herstellkosten (€/kg)", "PtX cost (€/kg)"), zahl(sk))
    m[1].metric(t("Fossile Referenz (€/kg)", "Fossil reference (€/kg)"), zahl(sf))
    m[2].metric(t("Faktor PtX / fossil", "Ratio PtX / fossil"), zahl(sk / sf, 1) + " ×")
    m[3].metric(t("Wirkungsgrad Strom→Produkt (%)", "Efficiency power→product (%)"), zahl(K["_eta"] * 100, 0))

    c1, c2 = st.columns(2)
    with c1:
        fig = go.Figure()
        for k in ["Elektrolyseur (Kapital)", "Elektrolyseur (Fix)", "Strom", "CO2-Quelle", "Synthese"]:
            if K[k] > 1e-9:
                fig.add_bar(x=["PtX"], y=[K[k]], name=LABEL[k], marker_color=FARBEN[k])
        for k in ["Basis", "Gas", "CO2"]:
            if F[k] > 1e-9:
                fig.add_bar(x=[t("Fossil", "Fossil")], y=[F[k]], name=LABEL[k], marker_color=FARBEN[k])
        layout(fig, 450, barmode="stack", yaxis_title="€/kg", title=f"{pname(prod)}: " + t("Kosten je kg", "cost per kg"))
        st.plotly_chart(fig, width="stretch")
    with c2:
        pe = pel_parität(prod, E["flh"], E["inv"], E["fix"], E["eta"], E["i"], E["n"], E["c_co2"], sf)
        st.markdown(t("##### Rechenweg", "##### Calculation"))
        st.markdown(t(
            f"- Wasserstoffbedarf: **{zahl(P['h2'], 3)} kg H₂ je kg** → Strom dafür {zahl(P['h2'] * 33.33 / E['eta'], 1)} kWh"
            f" + Synthese {zahl(P['el_extra'], 2)} kWh = **{zahl(K['_strom_kwh'], 1)} kWh/kg**\n"
            f"- Strom: {zahl(K['_strom_kwh'], 1)} kWh × {E['p_el']} €/MWh = **{zahl(K['Strom'])} €/kg**\n"
            f"- Elektrolyseur: {zahl(K['Elektrolyseur (Kapital)'] + K['Elektrolyseur (Fix)'])} €/kg bei {E['flh']} h/a\n"
            f"- CO₂-Quelle: {zahl(P['co2'], 2)} kg/kg × {E['c_co2']} €/t = {zahl(K['CO2-Quelle'])} €/kg;  Synthese: {zahl(K['Synthese'])} €/kg\n"
            f"- **Summe {zahl(sk)} €/kg = {zahl(je_mwh(sk, prod), 0)} €/MWh** (Heizwert)",
            f"- Hydrogen demand: **{zahl(P['h2'], 3)} kg H₂ per kg** → power {zahl(P['h2'] * 33.33 / E['eta'], 1)} kWh"
            f" + synthesis {zahl(P['el_extra'], 2)} kWh = **{zahl(K['_strom_kwh'], 1)} kWh/kg**\n"
            f"- Electricity: {zahl(K['_strom_kwh'], 1)} kWh × {E['p_el']} €/MWh = **{zahl(K['Strom'])} €/kg**\n"
            f"- Electrolyser: {zahl(K['Elektrolyseur (Kapital)'] + K['Elektrolyseur (Fix)'])} €/kg at {E['flh']} h/yr\n"
            f"- CO₂ source: {zahl(P['co2'], 2)} kg/kg × {E['c_co2']} €/t = {zahl(K['CO2-Quelle'])} €/kg;  synthesis: {zahl(K['Synthese'])} €/kg\n"
            f"- **Total {zahl(sk)} €/kg = {zahl(je_mwh(sk, prod), 0)} €/MWh** (LHV)"))
        st.markdown(t(f"##### Parität mit: {P['ref_de']}", f"##### Parity with: {P['ref_en']}"))
        if pe > 0:
            st.success(t(f"Bei diesen Annahmen wäre der Strompreis für Parität **{zahl(pe, 0)} €/MWh** "
                         f"(heute eingestellt: {E['p_el']} €/MWh).",
                         f"For parity the electricity price would have to be **{zahl(pe, 0)} €/MWh** "
                         f"(currently set: {E['p_el']} €/MWh)."))
        else:
            st.warning(t("Selbst mit kostenlosem Strom bleibt PtX bei diesen Annahmen teurer als die fossile Referenz "
                         f"(Strom 0 €/MWh: {zahl(kosten_von(prod, E, p_el=0.0)['_summe'])} €/kg).",
                         "Even with free electricity PtX stays more expensive than the fossil reference under these assumptions "
                         f"(power 0 €/MWh: {zahl(kosten_von(prod, E, p_el=0.0)['_summe'])} €/kg)."))

# ==============================================================================================
with tabs[1]:
    E2 = eingaben("b_")
    keys = list(PRODUKTE)
    einheit = st.radio(t("Einheit", "Unit"), ["€/MWh (Heizwert)", "€/kg"], horizontal=True, key="b_unit")
    jm = einheit.startswith("€/MWh")
    fig = go.Figure()
    teile = ["Elektrolyseur (Kapital)", "Elektrolyseur (Fix)", "Strom", "CO2-Quelle", "Synthese"]
    for k in teile:
        ys = [(je_mwh(kosten_von(p, E2)[k], p) if jm else kosten_von(p, E2)[k]) for p in keys]
        fig.add_bar(x=[pname(p) for p in keys], y=ys, name=LABEL[k], marker_color=FARBEN[k], offsetgroup="a")
    for k in ["Basis", "Gas", "CO2"]:
        ys = [(je_mwh(fossil(p, E2["p_gas"], E2["p_co2"], E2["p_oel"])[k], p) if jm else fossil(p, E2["p_gas"], E2["p_co2"], E2["p_oel"])[k])
              for p in keys]
        fig.add_bar(x=[pname(p) for p in keys], y=ys, name=LABEL[k] + " (" + t("fossil", "fossil") + ")",
                    marker_color=FARBEN[k], offsetgroup="b")
    fig.update_layout(barmode="relative")
    layout(fig, 500, yaxis_title="€/MWh" if jm else "€/kg",
           title=t("Links PtX, rechts fossile Referenz (je Produkt)", "Left PtX, right fossil reference (per product)"))
    st.plotly_chart(fig, width="stretch")
    st.caption(t("Hinweis: Je MWh Heizwert verglichen; Ammoniak und Methanol haben weniger Energie je kg als Kerosin. "
                 "Die Referenz enthält CO₂-Kosten (Erzeugung bzw. bei Kerosin die Verbrennung).",
                 "Note: compared per MWh of heating value; ammonia and methanol carry less energy per kg than kerosene. "
                 "The reference includes CO₂ cost (production, or combustion for kerosene)."))
    tab = [{t("Produkt", "Product"): pname(p), "PtX €/kg": round(kosten_von(p, E2)["_summe"], 2),
            t("fossil €/kg", "fossil €/kg"): round(sum(fossil(p, E2["p_gas"], E2["p_co2"], E2["p_oel"]).values()), 2),
            "PtX €/MWh": round(je_mwh(kosten_von(p, E2)["_summe"], p), 0),
            t("Wirkungsgrad %", "Efficiency %"): round(kosten_von(p, E2)["_eta"] * 100, 0)} for p in keys]
    st.dataframe(tab, hide_index=True, width="stretch")

# ==============================================================================================
with tabs[2]:
    prod3 = st.radio(t("Produkt", "Product"), list(PRODUKTE), format_func=lambda k: PRODUKTE[k]["icon"] + " " + pname(k),
                     horizontal=True, key="prod3")
    E3 = eingaben("c_")
    sf3 = sum(fossil(prod3, E3["p_gas"], E3["p_co2"], E3["p_oel"]).values())
    pe_ax = np.arange(0, 151, 10)
    flh_ax = np.arange(1500, 8001, 500)
    Z = np.array([[kosten_von(prod3, E3, p_el=float(pe), flh=float(fl))["_summe"] / sf3 for pe in pe_ax] for fl in flh_ax])
    c1, c2 = st.columns(2)
    with c1:
        fig = go.Figure(go.Heatmap(x=pe_ax, y=flh_ax, z=Z, zmin=0.5, zmax=4, colorscale="RdYlGn_r",
                                   colorbar=dict(title=t("PtX / fossil", "PtX / fossil")),
                                   hovertemplate="p_el %{x} €/MWh<br>VLS %{y} h<br>×%{z:.2f}<extra></extra>"))
        fig.add_contour(x=pe_ax, y=flh_ax, z=Z, contours=dict(start=1, end=1, size=1, coloring="none"),
                        line=dict(color="black", width=3), showscale=False, name=t("Parität", "Parity"))
        fig.add_scatter(x=[E3["p_el"]], y=[E3["flh"]], mode="markers", marker=dict(color="white", size=12, line=dict(color="black", width=2)),
                        name=t("dein Fall", "your case"))
        layout(fig, 470, xaxis_title=t("Strompreis (€/MWh)", "Electricity price (€/MWh)"),
               yaxis_title=t("Elektrolyseur-VLS (h/a)", "Electrolyser FLH (h/a)"),
               title=t("Faktor PtX/fossil – schwarze Linie = Parität", "Ratio PtX/fossil – black line = parity"))
        st.plotly_chart(fig, width="stretch")
    with c2:
        fig = go.Figure()
        for co2p, col in [(0, "#999999"), (80, "#e8a000"), (200, "#c0392b")]:
            sf_ = sum(fossil(prod3, E3["p_gas"], co2p, E3["p_oel"]).values())
            fig.add_hline(y=sf_, line=dict(color=col, dash="dot"), annotation_text=f"fossil @ {co2p} €/t CO₂",
                          annotation_position="top left")
        y = [kosten_von(prod3, E3, p_el=float(pe))["_summe"] for pe in pe_ax]
        fig.add_scatter(x=pe_ax, y=y, name="PtX", line=dict(color="#2e8b57", width=3))
        layout(fig, 470, xaxis_title=t("Strompreis (€/MWh)", "Electricity price (€/MWh)"), yaxis_title="€/kg",
               title=t("Strompreis gegen fossile Referenz bei verschiedenen CO₂-Preisen", "Electricity price vs fossil reference at several CO₂ prices"))
        st.plotly_chart(fig, width="stretch")

# ==============================================================================================
with tabs[3]:
    st.markdown(t(
        "**Annahmen (Lehrwerte, keine Projektkalkulation):**\n"
        "- Elektrolyseur: Jahresscheibenmethode (Annuität + Fixkosten), 1 kg H₂ = 33,3 kWh (Heizwert).\n"
        "- Ammoniak: 0,178 kg H₂/kg, 0,5 kWh Zusatzstrom/kg (Luftzerlegung, Verdichtung), Synthese 0,10 €/kg.\n"
        "- Methanol: 0,189 kg H₂ und 1,375 kg CO₂ je kg, 0,25 kWh/kg, Synthese 0,12 €/kg.\n"
        "- E-Kerosin (Fischer-Tropsch): 0,476 kg H₂ und 3,14 kg CO₂ je kg (Wirkungsgrad Chemie ~75 %), 0,8 kWh/kg, Synthese 0,45 €/kg.\n"
        "- Fossile Referenzen: grauer H₂ (SMR, η 76 %), Ammoniak ~8 kWh Gas/kg, Methanol ~9,2 kWh Gas/kg, "
        "Kerosin 0,65 €/kg zuzüglich CO₂-Preis auf die Verbrennung (3,16 kg/kg). Bei den Chemikalien zählt nur das Prozess-CO₂.\n"
        "- **Nicht enthalten:** Transport, Speicherung, Strom-Netzentgelte, Subventionen, Zwischenspeicher für schwankende Erzeugung.\n\n"
        "**Lesehilfe:** Die großen Hebel sind **Strompreis** und **Volllaststunden** (Elektrolyseur-Kapital!). "
        "Bei E-Kerosin kommt die **CO₂-Quelle** dazu: Direct Air Capture ist deutlich teurer als eine Punktquelle.",
        "**Assumptions (teaching values, not a project calculation):**\n"
        "- Electrolyser: annual-slice method (annuity + fixed cost), 1 kg H₂ = 33.3 kWh (LHV).\n"
        "- Ammonia: 0.178 kg H₂/kg, 0.5 kWh extra power/kg (air separation, compression), synthesis €0.10/kg.\n"
        "- Methanol: 0.189 kg H₂ and 1.375 kg CO₂ per kg, 0.25 kWh/kg, synthesis €0.12/kg.\n"
        "- E-kerosene (Fischer-Tropsch): 0.476 kg H₂ and 3.14 kg CO₂ per kg (chemistry efficiency ~75 %), 0.8 kWh/kg, synthesis €0.45/kg.\n"
        "- Fossil references: grey H₂ (SMR, η 76 %), ammonia ~8 kWh gas/kg, methanol ~9.2 kWh gas/kg, "
        "kerosene €0.65/kg plus CO₂ price on combustion (3.16 kg/kg). For chemicals only process CO₂ counts.\n"
        "- **Not included:** transport, storage, grid fees, subsidies, buffer storage for variable supply.\n\n"
        "**How to read it:** the big levers are **electricity price** and **full-load hours** (electrolyser capital!). "
        "For e-kerosene the **CO₂ source** adds to it: direct air capture is far more expensive than a point source."))

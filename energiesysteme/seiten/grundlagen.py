"""Abschnitt Grundlagen: Energie und Klima, Begriffe, Umwandlung, Energiesystem heute (Kap. 1–2)."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
import streamlit.components.v1 as components

from kurs import de, t
from oeko import profile_laden
from quiz import selbsttest
from schemata import carnot_ts, waermemaschine, zeige as schema


def layout(fig, hoehe=400, **kw):
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.2))
    fig.update_layout(**kw)
    return fig


def zahl(x, nk=0):
    s = f"{x:,.{nk}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if de() else s


ANIM_CSS = """<style>
 html,body{margin:0;font-family:sans-serif;overflow:hidden}
 #bar{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 8px 0;align-items:center;font-size:13px}
 #bar button{border:1px solid #ced4da;background:#fff;border-radius:6px;padding:5px 10px;cursor:pointer;font-size:13px}
 #bar button:hover{background:#f1f3f5}
 #bar button.on{background:#ffd43b;border-color:#f59f00;font-weight:bold}
 canvas{width:100%;display:block;border-radius:10px;border:1px solid #e9ecef;height:400px}
</style>"""


def animation(cfg: dict) -> None:
    js = (Path(__file__).parent.parent / "anim" / "groessen.js").read_text(encoding="utf-8")
    components.html(ANIM_CSS + '<div id="bar"></div><canvas id="cv"></canvas>'
                    + "<script>const C = " + json.dumps(cfg) + ";\n" + js + "</script>", height=400 + 150)


def einh(w):
    return next(f"{zahl(w / f, 1 if w / f < 10 else 0)} {e}" for f, e in
                [(1e9, "GW"), (1e6, "MW"), (1e3, "kW"), (1, "W")] if w >= f)


def klimapfad(emiss, nz, start=2025, ende=2100):
    """Linearer Pfad auf Netto-Null; Erwärmung über TCRE-Faustformel (aus Restbudgets 130 Gt ↔ 1,5 °C, 1.050 Gt ↔ 2 °C)."""
    jahre = list(range(start + 1, ende + 1))
    e = [max(emiss * (1 - (y - start) / max(nz - start, 1)), 0.0) for y in jahre]
    kum = np.cumsum(e)
    temp = [1.43 + 0.543 * k / 1000 for k in kum]
    return jahre, e, temp


def klima_animation(szen: dict) -> None:
    stuetz_j = [1850, 1880, 1890, 1900, 1910, 1920, 1930, 1940, 1945, 1950, 1960, 1970, 1976, 1980, 1990, 1998, 2000,
                2010, 2015, 2016, 2020, 2023, 2024, 2025]
    stuetz_t = [0.0, -0.05, -0.2, -0.1, -0.3, -0.1, 0.0, 0.3, 0.2, 0.05, 0.2, 0.15, 0.05, 0.4, 0.55, 0.85, 0.7,
                0.95, 1.1, 1.3, 1.3, 1.48, 1.55, 1.45]
    jahre = list(range(1850, 2026))
    werte = [round(float(v), 3) for v in np.interp(jahre, stuetz_j, stuetz_t)]
    js = (Path(__file__).parent.parent / "anim" / "klima.js").read_text(encoding="utf-8")
    cfg = dict(jahre=jahre, werte=werte, szen=szen, L=dict(
        locale="de-DE" if de() else "en-US", nochmal=t("Nochmal", "Replay"), pause="Pause", bis2100=t("bis 2100", "to 2100"),
        paris=t("Paris-Ziel 1,5 °C", "Paris goal 1.5 °C"), szenario=t("Szenario", "Scenario")))
    components.html(ANIM_CSS.replace("#bar", "#kbar").replace("height:400px", "height:380px")
                    + '<div id="kbar"></div><canvas id="kv"></canvas><script>const K = ' + json.dumps(cfg) + ";\n" + js + "</script>",
                    height=380 + 90)
    st.caption(t("Warming Stripes nach Ed Hawkins; Werte geglättet aus gerundeten Stützjahren (WMO/Copernicus), keine Einzeljahre.",
                 "Warming stripes after Ed Hawkins; values smoothed from rounded anchor years (WMO/Copernicus), not individual years."))


@st.cache_data
def profile():
    return profile_laden()


st.title(t("📐 Grundlagen", "📐 Fundamentals"))
st.markdown(t(
    "Warum wir das Energiesystem umbauen (Klima, fossile Energie), dann Energie und Leistung, die Kette von der Primär- "
    "zur Nutzenergie und die Grenzen der Umwandlung (Hauptsätze, Carnot) – die Basis für alle weiteren Abschnitte.",
    "Why we are rebuilding the energy system (climate, fossil energy), then energy and power, the chain from primary "
    "to useful energy and the limits of conversion (laws of thermodynamics, Carnot) – the basis for all other sections."))

tabs = st.tabs([t("🌍 Energie & Klima", "🌍 Energy & climate"),
                t("⚡ Energie & Leistung", "⚡ Energy & power"),
                t("🔗 Wirkungsgradketten", "🔗 Efficiency chains"),
                t("🔥 Brennstoffe & Heizkosten", "🔥 Fuels & heating cost"),
                t("🌡️ Hauptsätze & Carnot", "🌡️ Laws & Carnot"),
                t("⏱️ Volllaststunden", "⏱️ Full-load hours"),
                t("🎯 Quiz", "🎯 Quiz")])

# ==============================================================================================
# 1  Energie & Leistung
# ==============================================================================================
with tabs[1]:
    c1, c2 = st.columns([1.1, 1])
    with c1:
        st.subheader(t("Energie ist Leistung mal Zeit", "Energy is power times time"))
        st.latex(r"E = P \cdot t \qquad 1\,\text{kWh} = 1\,\text{kW} \cdot 1\,\text{h} = 3{,}6\,\text{MJ}")
        st.markdown(t(
            "- **Energie E** – Fähigkeit, Arbeit zu verrichten; Zustandsgröße, im abgeschlossenen System erhalten. "
            "Einheit J = Ws, in der Energiewirtschaft meist kWh.\n"
            "- **Leistung P** – Energie pro Zeit, P = dE/dt, Einheit W = J/s. Mechanisch P = F·v, elektrisch P = U·I.\n"
            "- **Arbeit W** und **Wärme Q** sind *Prozessgrößen*: Energie, die über die Systemgrenze fließt.",
            "- **Energy E** – the ability to do work; a state variable, conserved in a closed system. "
            "Unit J = Ws, in the energy industry mostly kWh.\n"
            "- **Power P** – energy per time, P = dE/dt, unit W = J/s. Mechanical P = F·v, electrical P = U·I.\n"
            "- **Work W** and **heat Q** are *process quantities*: energy crossing the system boundary."))
        r = st.columns(3)
        p_kw = r[0].number_input(t("Leistung (kW)", "Power (kW)"), 0.0, 1e7, 150.0, 10.0, key="gl_p")
        e_kwh = r[1].number_input(t("Energie (kWh)", "Energy (kWh)"), 0.0, 1e9, 60.0, 5.0, key="gl_e")
        r[2].metric(t("Dauer t = E / P", "Duration t = E / P"),
                    f"{e_kwh / p_kw * 60:.0f} min" if p_kw > 0 else "–")
        st.caption(t("Voreinstellung = Übung: 60 kWh Akku an einer 150-kW-Schnellladesäule (ohne Verluste).",
                     "Default = exercise: 60 kWh battery at a 150 kW fast charger (without losses)."))
    with c2:
        st.subheader(t("Leistung: Größenordnungen", "Power: orders of magnitude"))
        gr = pd.DataFrame({
            "Was": [t("menschliches Herz", "human heart"), t("Kühlschrank (Betrieb)", "fridge (running)"),
                    t("Waschmaschine", "washing machine"), t("ICE 3 (Antrieb)", "ICE 3 (traction)"),
                    t("Kernkraftwerk", "nuclear plant"), t("Drei-Schluchten-Damm", "Three Gorges Dam"),
                    t("alle Kraftwerke in DE (2021)", "all power plants in DE (2021)")],
            "W": [1.5, 140, 2e3, 8e6, 1e9, 18.2e9, 223.3e9]})

        fig = go.Figure(go.Bar(y=gr["Was"], x=gr["W"], orientation="h", marker_color="#3b6fb6",
                               text=[einh(w) for w in gr["W"]], textposition="outside", cliponaxis=False))
        layout(fig, 360, xaxis=dict(type="log", title=t("Leistung (W, logarithmisch)", "Power (W, log scale)"),
                                    range=[-0.5, 12.8]), yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig, width="stretch")
        st.caption(t("Werte aus den Vorlesungsfolien (u. a. Umweltbundesamt).",
                     "Values from the lecture slides (incl. German Environment Agency)."))

    st.subheader(t("Größenordnungen zum Anfassen", "Orders of magnitude you can grasp"))
    LOC = "de-DE" if de() else "en-US"
    an1, an2 = st.tabs([t("⚡ Leistung: wie viele passen hinein?", "⚡ Power: how many fit in?"),
                        t("🔋 Energie: was steckt in …?", "🔋 Energy: what is in …?")])
    with an1:
        st.caption(t("Wähle oben das kleine und unten das große Objekt (oder ⏵ Automatisch): Links füllen sich so viele "
                     "kleine Objekte auf, wie die Leistung des großen ausmacht.",
                     "Pick the small object in the top row and the large one in the bottom row (or ⏵ Auto): on the left, "
                     "as many small objects fill up as the large one's power amounts to."))
        stufen = [dict(art="herz", name=t("Herz", "heart"), w=1.5),
                  dict(art="kuehl", name=t("Kühlschrank", "fridge"), w=140),
                  dict(art="wasch", name=t("Waschmaschine", "washing machine"), w=2e3),
                  dict(art="zug", name="ICE 3", w=8e6),
                  dict(art="kkw", name=t("Kernkraftwerk", "nuclear plant"), w=1e9),
                  dict(art="damm", name=t("Drei-Schluchten-Damm", "Three Gorges Dam"), w=18.2e9),
                  dict(art="de", name=t("alle Kraftwerke DE", "all plants DE"), w=223.3e9)]
        for s_ in stufen:
            s_["kurz"] = s_["name"]
            s_["txt"] = einh(s_["w"])
        animation(dict(modus="leistung", stufen=stufen, L=dict(
            locale=LOC, auto=t("Automatisch", "Auto"), links=t("Klein (links):", "Small (left):"), rechts=t("Groß (rechts):", "Large (right):"), gezeigt=t("gezeigt", "showing"), von=t("von", "of"))))
    with an2:
        e_anim = st.select_slider(t("Energiemenge", "Amount of energy"),
                                  options=[1, 10, 60, 1000, 3500], value=10, key="gl_anim_e",
                                  format_func=lambda x: {1: "1 kWh", 10: t("10 kWh (≈ 1 l Heizöl)", "10 kWh (≈ 1 l heating oil)"),
                                                         60: t("60 kWh (E-Auto-Akku)", "60 kWh (EV battery)"),
                                                         1000: "1 MWh", 3500: t("3.500 kWh (Haushalt/Jahr)", "3,500 kWh (household/year)")}[x])
        animation(dict(modus="energie", kwh=e_anim, auto_kwh_km=0.18, L=dict(
            locale=LOC, nochmal=t("nochmal", "replay"), heben=t("1 Tonne hochheben", "lift 1 tonne"),
            auto=t("E-Auto fährt (18 kWh/100 km)", "EV drives (18 kWh/100 km)"),
            rad=t("Mensch strampelt mit 100 W", "human pedals at 100 W"),
            wasser=t("60 l Badewanne erwärmen", "heat a 60 l bathtub"), oel=t("l Heizöl", "l heating oil"))))
        st.caption(t("Alles ohne Verluste gerechnet: E = m·g·h, E = P·t, Q = m·c·ΔT (c_Wasser = 4,19 kJ/(kg·K)). "
                     "Ab sehr großen Mengen wird die Badewanne rechnerisch „heißer als kochend“ – dann verdampft sie längst.",
                     "All without losses: E = m·g·h, E = P·t, Q = m·c·ΔT (c_water = 4.19 kJ/(kg·K)). For very large amounts "
                     "the bathtub would mathematically be “hotter than boiling” – it would have evaporated long ago."))

    st.subheader(t("Einheitenrechner", "Unit converter"))
    EINHEITEN = {"J": 1, "kJ": 1e3, "MJ": 1e6, "GJ": 1e9, "TJ": 1e12, "PJ": 1e15, "EJ": 1e18,
                 "Wh": 3600, "kWh": 3.6e6, "MWh": 3.6e9, "GWh": 3.6e12, "TWh": 3.6e15,
                 "kg SKE": 29.308e6, "t SKE": 29.308e9, "toe": 41.868e9, "kcal": 4186.8,
                 t("l Heizöl (≈10 kWh)", "l heating oil (≈10 kWh)"): 3.6e7,
                 t("m³ Erdgas (≈10 kWh)", "m³ natural gas (≈10 kWh)"): 3.6e7}
    u = st.columns([1, 1, 3])
    wert = u[0].number_input(t("Wert", "Value"), value=1.0, key="gl_uw", format="%g")
    von = u[1].selectbox(t("Einheit", "Unit"), list(EINHEITEN), index=list(EINHEITEN).index("PJ"), key="gl_uv")
    joule = wert * EINHEITEN[von]
    with u[2]:
        tab = pd.DataFrame({t("Einheit", "Unit"): list(EINHEITEN),
                            t("Wert", "Value"): [f"{joule / f:.4g}" for f in EINHEITEN.values()]})
        st.dataframe(tab.set_index(t("Einheit", "Unit")).T, width="stretch")
    st.caption(t("1 kg SKE (Steinkohleeinheit) = 29,3 MJ = 8,14 kWh; 1 toe (Tonne Öleinheit) = 41,9 GJ = 11,63 MWh.",
                 "1 kg SKE (coal equivalent) = 29.3 MJ = 8.14 kWh; 1 toe (tonne of oil equivalent) = 41.9 GJ = 11.63 MWh."))

    st.subheader(t("Übung: Energie oder Leistung?", "Exercise: energy or power?"))
    ZUORDNUNG = [(t("Akkukapazität eines E-Autos", "Battery capacity of an EV"), 0),
                 (t("Ladeleistung einer Schnellladesäule", "Charging power of a fast charger"), 1),
                 (t("Jahresstromverbrauch eines Haushalts", "Annual electricity use of a household"), 0),
                 (t("Nennleistung einer Windenergieanlage", "Rated power of a wind turbine"), 1),
                 (t("Heizwert von 1 l Heizöl", "Heating value of 1 l heating oil"), 0),
                 (t("Anschlusswert eines Wasserkochers", "Rating of a kettle"), 1)]
    opts = [t("Energie (kWh, J)", "Energy (kWh, J)"), t("Leistung (kW, W)", "Power (kW, W)")]
    sp = st.columns(3)
    antworten = [sp[k % 3].radio(text, opts, index=None, key=f"gl_zu{k}") for k, (text, _) in enumerate(ZUORDNUNG)]
    if all(a is not None for a in antworten):
        richtig = sum(opts.index(a) == r for a, (_, r) in zip(antworten, ZUORDNUNG))
        voll = richtig == len(ZUORDNUNG)
        (st.success if voll else st.warning)(
            t(f"{richtig} von {len(ZUORDNUNG)} richtig.", f"{richtig} of {len(ZUORDNUNG)} correct.")
            + ("" if voll else t(" Tipp: Steckt eine Zeit „drin“ (pro Jahr, Kapazität, Heizwert), ist es Energie.",
                                 " Hint: if time is “inside” (per year, capacity, heating value), it is energy.")))

# ==============================================================================================
# 2  Wirkungsgradketten
# ==============================================================================================
with tabs[2]:
    st.subheader(t("Von der Primär- zur Nutzenergie", "From primary to useful energy"))
    st.markdown(t(
        "**Primärenergie** (Rohöl, Kohle, Uran, Sonnenlicht, Wind) → **Sekundärenergie** (Ölprodukte, erzeugter Strom) "
        "→ **Endenergie** (Diesel im Tank, Strom im Netz, Pellets im Keller) → **Nutzenergie** (Wärme, Licht, Bewegung). "
        "Auf jeder Stufe gibt es Umwandlungs- und Transportverluste. Der Gesamtwirkungsgrad ist das **Produkt** der "
        "Einzelwirkungsgrade:",
        "**Primary energy** (crude oil, coal, uranium, sunlight, wind) → **secondary energy** (oil products, generated "
        "electricity) → **final energy** (diesel in the tank, power in the grid, pellets in the basement) → **useful "
        "energy** (heat, light, motion). Every step has conversion and transport losses. The overall efficiency is the "
        "**product** of the individual efficiencies:"))
    st.latex(r"\eta_\text{ges} = \eta_1 \cdot \eta_2 \cdot \ldots \cdot \eta_n \qquad "
             r"E_\text{ein} = \frac{E_\text{Nutz}}{\eta_\text{ges}}")

    K_MOB = t("Mobilität (je 100 % EE-Strom)", "Mobility (per 100 % RE power)")
    KETTEN = {
        K_MOB: {
            t("Batterie-E-Auto", "Battery EV"): [(t("Netz", "Grid"), 0.95), (t("Batterie", "Battery"), 0.90),
                                                (t("E-Motor", "E-motor"), 0.85), (t("Mechanik", "Mechanics"), 0.95)],
            t("Brennstoffzellen-Auto (H₂)", "Fuel-cell car (H₂)"): [
                (t("Netz", "Grid"), 0.95), (t("Elektrolyse", "Electrolysis"), 0.70),
                (t("Kompression/Transport", "Compression/transport"), 0.80), (t("Brennstoffzelle", "Fuel cell"), 0.60),
                (t("E-Motor", "E-motor"), 0.85), (t("Mechanik", "Mechanics"), 0.95)],
            t("Verbrenner mit E-Fuel (PtL)", "Combustion car with e-fuel (PtL)"): [
                (t("Netz", "Grid"), 0.95), (t("Elektrolyse", "Electrolysis"), 0.70), (t("PtL-Synthese", "PtL synthesis"), 0.70),
                ("Transport", 0.95), (t("Verbrennungsmotor", "Combustion engine"), 0.30), (t("Mechanik", "Mechanics"), 0.95)]},
        t("Übung 1: Wärme aus Erdgas (10 MWh_th)", "Exercise 1: heat from natural gas (10 MWh_th)"): {
            t("a) Gaskessel", "a) gas boiler"): [(t("Heizkessel", "Boiler"), 1.0)],
            t("b) GuD + Wärmepumpe", "b) CCGT + heat pump"): [(t("GuD", "CCGT"), 0.60), (t("Wärmepumpe (COP)", "Heat pump (COP)"), 3.0)],
            t("c) GuD + Heizstab", "c) CCGT + heating rod"): [(t("GuD", "CCGT"), 0.60), (t("Heizstab", "Heating rod"), 1.0)]},
        t("Übung 2: Wärme aus EE-Strom (10 MWh_th)", "Exercise 2: heat from RE power (10 MWh_th)"): {
            t("a) Methan → Kessel", "a) methane → boiler"): [(t("Methanisierung", "Methanation"), 0.55), (t("Kessel", "Boiler"), 1.0)],
            t("b) H₂ → Strom → Wärmepumpe", "b) H₂ → power → heat pump"): [
                (t("Elektrolyse", "Electrolysis"), 0.65), (t("Rückverstromung", "Re-electrification"), 0.60),
                (t("Wärmepumpe (COP)", "Heat pump (COP)"), 3.0)],
            t("c) Methan → Strom → Heizstab", "c) methane → power → heating rod"): [
                (t("Methanisierung", "Methanation"), 0.55), (t("Rückverstromung", "Re-electrification"), 0.60),
                (t("Heizstab", "Heating rod"), 1.0)],
            t("d) Heizstab direkt", "d) heating rod directly"): [(t("Heizstab", "Heating rod"), 1.0)],
            t("e) Heizstab + Wärmespeicher", "e) heating rod + heat storage"): [(t("Heizstab", "Heating rod"), 1.0),
                                                                             (t("Wärmespeicher", "Heat storage"), 0.90)]},
    }
    wahl = st.segmented_control(t("Beispiel", "Example"), list(KETTEN), default=K_MOB, key="gl_kette") or K_MOB
    ketten = KETTEN[wahl]
    mob = wahl == K_MOB
    with st.expander(t("✏️ Wirkungsgrade anpassen", "✏️ Adjust efficiencies")):
        angepasst = {}
        for i_n, (name, schritte) in enumerate(ketten.items()):
            st.markdown(f"**{name}**")
            sp = st.columns(6)
            angepasst[name] = [(s, sp[k].number_input(s, 0.05, 6.0, float(w), 0.05, key=f"gl_k{list(KETTEN).index(wahl)}_{i_n}_{k}"))
                               for k, (s, w) in enumerate(schritte)]
    ergebnis = {n: float(np.prod([w for _, w in sch])) for n, sch in angepasst.items()}
    c1, c2 = st.columns([1.3, 1])
    with c1:
        # je Kette ein Sankey; Mobilität je 100 % Strom, Übungen in MWh für 10 MWh Wärme
        quelle = t("EE-Strom", "RE power") if wahl != list(KETTEN)[1] else t("Erdgas", "Natural gas")
        einheit = "%" if mob else "MWh"
        flussdaten, groesste = {}, 0.0
        for n, sch in angepasst.items():
            e = [100.0 if mob else 10.0 / ergebnis[n]]
            for _, w in sch:
                e.append(e[-1] * w)
            flussdaten[n] = e
            groesste = max(groesste, max(e))
        for n, sch in angepasst.items():
            e = flussdaten[n]
            k = len(sch)
            labels = [quelle] + [s for s, _ in sch] + [t("Nutzenergie", "Useful energy"), t("Verluste", "Losses")]
            farben = ["#2e8b57" if quelle != t("Erdgas", "Natural gas") else "#e67e22"] + ["#5d6d7e"] * k + ["#2c6fbb", "#bdc3c7"]
            i_nutz, i_verl = k + 1, k + 2
            src, tgt, val, col = [0], [1], [e[0]], ["rgba(52,152,219,0.45)"]
            for j in range(1, k + 1):
                nach = j + 1 if j < k else i_nutz
                src.append(j); tgt.append(nach); val.append(e[j]); col.append("rgba(52,152,219,0.45)")
                diff = e[j - 1] - e[j]
                if diff > 1e-9:
                    src.append(j); tgt.append(i_verl); val.append(diff); col.append("rgba(149,165,166,0.45)")
                elif diff < -1e-9:                                         # Wärmepumpe: Umweltwärme kommt hinzu
                    labels.append(t("Umweltwärme", "Ambient heat")); farben.append("#85c1e9")
                    src.append(len(labels) - 1); tgt.append(j); val.append(-diff); col.append("rgba(133,193,233,0.5)")
            spitze = max(max(e), e[0] + sum(v for s_, v in zip(src, val) if labels[s_] == t("Umweltwärme", "Ambient heat")))
            hoehe = int(110 + 230 * spitze / max(groesste, 1e-9)) if not mob else 230
            fig = go.Figure(go.Sankey(
                arrangement="snap", valueformat=".1f", valuesuffix=f" {einheit}",
                node=dict(label=labels, color=farben, pad=14, thickness=14),
                link=dict(source=src, target=tgt, value=val, color=col)))
            eta_txt = f"η_ges = {zahl(ergebnis[n] * 100, 0)} %" if ergebnis[n] <= 1 else f"{zahl(ergebnis[n], 2)} kWh_th/kWh"
            fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=34, b=6),
                              title=dict(text=f"<b>{n}</b> · {eta_txt}"
                                         + ("" if mob else f" · {t('Einsatz', 'input')} {zahl(e[0], 1)} MWh"), font_size=14))
            st.plotly_chart(fig, width="stretch", key=f"gl_sankey_{n}")
        st.caption(t("Breite der Bänder = Energiemenge. Grau: Verluste, hellblau: Umweltwärme der Wärmepumpe."
                     + ("" if mob else " Die Höhe der Diagramme ist maßstäblich zum größten Fluss."),
                     "Band width = amount of energy. Grey: losses, light blue: ambient heat of the heat pump."
                     + ("" if mob else " Diagram heights are scaled to the largest flow.")))
    with c2:
        if mob:
            bedarf = st.slider(t("Nutzenergie am Rad (kWh/100 km)", "Useful energy at the wheel (kWh/100 km)"),
                               5.0, 25.0, 12.0, 0.5, key="gl_rad")
            df = pd.DataFrame({t("Antrieb", "Drive"): list(ergebnis),
                               t("Gesamtwirkungsgrad", "Overall efficiency"): [f"{v * 100:.0f} %" for v in ergebnis.values()],
                               t("EE-Strom je 100 km", "RE power per 100 km"): [f"{bedarf / v:.0f} kWh" for v in ergebnis.values()]})
            st.dataframe(df, hide_index=True, width="stretch")
            w = list(ergebnis.values())
            st.info(t(f"Für dieselbe Strecke braucht das E-Fuel-Auto rund **{w[0] / w[2]:.0f}-mal** so viel Wind- und "
                      "Solarstrom wie das Batterieauto.",
                      f"For the same distance the e-fuel car needs about **{w[0] / w[2]:.0f} times** as much wind and "
                      "solar power as the battery car."))
            st.caption(t("Kette nach Agora Verkehrswende / Agora Energiewende / Frontier Economics (2018).",
                         "Chain after Agora Verkehrswende / Agora Energiewende / Frontier Economics (2018)."))
        else:
            einsatz = {n: 10 / v for n, v in ergebnis.items()}
            lo, hi = min(einsatz.values()), max(einsatz.values())
            fig = go.Figure(go.Bar(x=list(einsatz.values()), y=list(einsatz), orientation="h",
                                   marker_color=["#2e8b57" if v == lo else "#c0392b" if v == hi else "#7f8c8d"
                                                 for v in einsatz.values()],
                                   text=[f"{zahl(v, 1)} MWh" for v in einsatz.values()], textposition="outside",
                                   cliponaxis=False))
            layout(fig, 420, xaxis=dict(title=t("Einsatz für 10 MWh Wärme (MWh)", "Input for 10 MWh heat (MWh)"),
                                        range=[0, hi * 1.3]),
                   yaxis=dict(autorange="reversed"), title=t("Benötigte Erdgas- bzw. Strommenge", "Required gas or power input"))
            st.plotly_chart(fig, width="stretch")
            st.caption(t("Wärmepumpen „vervielfachen“ Strom mit Umweltwärme (COP > 1). Jede zusätzliche Umwandlung "
                         "(Strom → Gas → Strom) kostet dagegen viel Energie.",
                         "Heat pumps “multiply” electricity with ambient heat (COP > 1). Every additional conversion "
                         "(power → gas → power) costs a lot of energy."))

# ==============================================================================================
# 3  Brennstoffe & Heizkosten
# ==============================================================================================
with tabs[3]:
    st.subheader(t("Brennstoffe und ihr Energiewert", "Fuels and their energy value"))
    st.markdown(t(
        "**Heizwert** (unterer Heizwert, H_u): Wasser im Abgas bleibt dampfförmig. **Brennwert** (oberer Heizwert, H_o): "
        "das Wasser kondensiert, seine Verdampfungswärme wird zusätzlich genutzt (Brennwertkessel). Vorsicht bei Einheiten!",
        "**Lower heating value** (LHV): water in the flue gas stays vapour. **Higher heating value** (HHV): the water "
        "condenses and its latent heat is also used (condensing boiler). Watch the units!"))
    BR = pd.DataFrame({
        t("Brennstoff", "Fuel"): [t("Steinkohle", "Hard coal"), t("Braunkohle", "Lignite"), t("Erdgas", "Natural gas"),
                                  t("Heizöl", "Heating oil"), t("Holz", "Wood")],
        t("Dichte (kg/m³)", "Density (kg/m³)"): ["1.280", "1.175", "0,787", "840", "780"],
        t("Heizwert", "LHV"): ["8,83 kWh/kg", "5,35 kWh/kg", "10 kWh/m³", "11,86 kWh/kg", "4,0 kWh/kg"],
        t("Brennwert", "HHV"): ["9,17 kWh/kg", "–", "10,9 kWh/m³", "12,61 kWh/kg", "5,0 kWh/kg"],
        t("CO₂ (kg/kWh Brennstoff)", "CO₂ (kg/kWh fuel)"): ["0,34", "0,37–0,42", "0,20", "0,28", t("0,39 (bilanziell 0)", "0,39 (balance 0)")]})
    if not de():
        for c in BR.columns[1:]:
            BR[c] = BR[c].str.replace(".", "§").str.replace(",", ".").str.replace("§", ",")
    st.dataframe(BR, hide_index=True, width="stretch")
    st.caption(t("Quellen laut Folie: HLK 2017 (TU Graz), Quaschning (CO₂-spezifisch).",
                 "Sources per slide: HLK 2017 (TU Graz), Quaschning (specific CO₂)."))

    st.subheader(t("Woher kommt das CO₂? Ein Blick in die Chemie", "Where does the CO₂ come from? A look at the chemistry"))
    CHEM = {t("reiner Kohlenstoff (≈ Kohle)", "pure carbon (≈ coal)"): (r"C + O_2 \rightarrow CO_2", 12, 1, 32.8),
            t("Methan (≈ Erdgas)", "Methane (≈ natural gas)"): (r"CH_4 + 2\,O_2 \rightarrow CO_2 + 2\,H_2O", 16, 1, 50.0),
            t("Oktan (≈ Benzin)", "Octane (≈ petrol)"): (r"2\,C_8H_{18} + 25\,O_2 \rightarrow 16\,CO_2 + 18\,H_2O", 114, 8, 44.4),
            t("Wasserstoff", "Hydrogen"): (r"2\,H_2 + O_2 \rightarrow 2\,H_2O", 2, 0, 120.0)}
    c1, c2 = st.columns([1, 1.3])
    with c1:
        stoff = st.radio(t("Brennstoff", "Fuel"), list(CHEM), key="gl_chem")
        gl, M, nC, hu = CHEM[stoff]
        st.latex(gl)
    co2_kg = nC * 44 / M                                       # kg CO2 je kg Brennstoff (je Molekül)
    hu_kwh = hu / 3.6
    with c2:
        m = st.columns(3)
        m[0].metric(t("CO₂ je kg Brennstoff", "CO₂ per kg fuel"), f"{zahl(co2_kg, 2)} kg")
        m[1].metric(t("Heizwert", "LHV"), f"{zahl(hu_kwh, 1)} kWh/kg")
        m[2].metric(t("CO₂ je kWh", "CO₂ per kWh"), f"{zahl(co2_kg / hu_kwh, 3)} kg")
        st.caption(t("Molmassen: C = 12, H = 1, O = 16 g/mol → CO₂ = 44 g/mol. Je mehr Wasserstoff im Brennstoff, desto "
                     "mehr Energie kommt aus der Bildung von Wasser statt CO₂ – deshalb ist Erdgas CO₂-ärmer als Kohle.",
                     "Molar masses: C = 12, H = 1, O = 16 g/mol → CO₂ = 44 g/mol. The more hydrogen in the fuel, the more "
                     "energy comes from forming water instead of CO₂ – that is why gas emits less CO₂ than coal."))

    st.subheader(t("Übung: Was kostet die Heizung?", "Exercise: what does heating cost?"))
    st.caption(t("Preise sind Annahmen – recherchiere aktuelle Werte und trage sie ein.",
                 "Prices are assumptions – look up current values and enter them."))
    waerme = st.number_input(t("Wärmebedarf (kWh/a)", "Heat demand (kWh/a)"), 1000, 100000, 10000, 1000, key="gl_hw")
    h = st.columns(4)
    p_oel = h[0].number_input(t("Heizöl (€/l)", "Heating oil (€/l)"), 0.3, 3.0, 1.05, 0.05, key="gl_poel")
    p_gas = h[1].number_input(t("Erdgas (ct/kWh)", "Gas (ct/kWh)"), 3.0, 40.0, 11.0, 0.5, key="gl_pgas")
    p_pel = h[2].number_input(t("Pellets (€/t)", "Pellets (€/t)"), 150, 800, 380, 10, key="gl_ppel")
    p_str = h[3].number_input(t("Wärmepumpenstrom (ct/kWh)", "Heat-pump power (ct/kWh)"), 10.0, 60.0, 28.0, 0.5, key="gl_pstr")
    h2 = st.columns(5)
    eta_oel = h2[0].slider(t("η Ölkessel", "η oil boiler"), 0.7, 1.0, 0.92, 0.01, key="gl_eoel")
    eta_gas = h2[1].slider(t("η Gaskessel", "η gas boiler"), 0.7, 1.05, 0.95, 0.01, key="gl_egas")
    eta_pel = h2[2].slider(t("η Pelletkessel", "η pellet boiler"), 0.7, 1.0, 0.90, 0.01, key="gl_epel")
    jaz = h2[3].slider(t("Jahresarbeitszahl WP", "Heat pump SPF"), 2.0, 5.0, 3.5, 0.1, key="gl_jaz")
    ef_strom = h2[4].slider(t("CO₂ Strommix (kg/kWh)", "CO₂ power mix (kg/kWh)"), 0.0, 0.8, 0.36, 0.01, key="gl_efstrom",
                            help=t("Annahme, Größenordnung deutscher Strommix der letzten Jahre.",
                                   "Assumption, order of magnitude of the German power mix in recent years."))
    namen = [t("Öl", "Oil"), "Gas", "Pellets", t("Wärmepumpe", "Heat pump")]
    kosten = [waerme / eta_oel / 10 * p_oel, waerme / eta_gas * p_gas / 100, waerme / eta_pel / 4.8 * p_pel / 1000,
              waerme / jaz * p_str / 100]
    co2 = [waerme / eta_oel * 0.28, waerme / eta_gas * 0.20, 0.0, waerme / jaz * ef_strom]
    mengen = [f"{zahl(waerme / eta_oel / 10)} l", f"{zahl(waerme / eta_gas)} kWh", f"{zahl(waerme / eta_pel / 4.8)} kg",
              f"{zahl(waerme / jaz)} kWh"]
    c1, c2 = st.columns(2)
    for spalte, werte, titel, farbe, einheit in [(c1, kosten, t("Kosten (€/a)", "Cost (€/a)"), "#3b6fb6", "€"),
                                                 (c2, co2, t("CO₂ (kg/a)", "CO₂ (kg/a)"), "#7f8c8d", "kg")]:
        fig = go.Figure(go.Bar(x=namen, y=werte, marker_color=farbe, text=[f"{zahl(v)} {einheit}" for v in werte],
                               textposition="outside", cliponaxis=False))
        layout(fig, 330, title=titel, yaxis_range=[0, max(werte) * 1.25 + 1])
        spalte.plotly_chart(fig, width="stretch")
    st.caption(t("Brennstoffmenge: ", "Fuel amount: ") + " · ".join(f"{a}: {b}" for a, b in zip(namen, mengen)) +
               t(". Heizöl ≈ 10 kWh/l, Pellets 4,8 kWh/kg; Holz bilanziell CO₂-neutral (ohne Vorketten).",
                 ". Heating oil ≈ 10 kWh/l, pellets 4.8 kWh/kg; wood counted as CO₂-neutral (without upstream)."))

# ==============================================================================================
# 4  Hauptsätze & Carnot
# ==============================================================================================
with tabs[4]:
    st.markdown(t(
        "Zwei Naturgesetze legen fest, was bei jeder Energieumwandlung möglich ist: Der **1. Hauptsatz** sagt, wie viel "
        "Energie da ist, der **2. Hauptsatz**, wie viel davon man noch **nutzen** kann.",
        "Two laws of nature determine what is possible in any energy conversion: the **1st law** says how much energy "
        "there is, the **2nd law** how much of it can still be **used**."))
    c1, c2 = st.columns(2)
    with c1:
        st.subheader(t("1. Hauptsatz: Energie bleibt erhalten", "1st law: energy is conserved"))
        st.latex(r"\Delta U = Q - W \qquad \sum E_\text{rein} = \sum E_\text{raus}")
        st.markdown(t(
            "- Energie kann nur **umgewandelt**, nicht erzeugt oder vernichtet werden.\n"
            "- „Energieverbrauch“ heißt eigentlich: Umwandlung in eine weniger nutzbare Form, am Ende Umgebungswärme.\n"
            "- Folge für jede Anlage: **Energiebilanz** – was hineingeht, kommt auch heraus, als Nutzen oder als Verlust.\n"
            "- Eine Maschine, die mehr Energie abgibt, als sie aufnimmt (Perpetuum mobile 1. Art), ist unmöglich.",
            "- Energy can only be **converted**, not created or destroyed.\n"
            "- “Energy consumption” really means conversion into a less usable form, finally ambient heat.\n"
            "- Consequence for every plant: **energy balance** – what goes in comes out, as benefit or as loss.\n"
            "- A machine that releases more energy than it takes in (perpetual motion of the 1st kind) is impossible."))
        zu = st.slider(t("Beispiel Kohlekraftwerk: Brennstoff (MW)", "Example coal plant: fuel (MW)"), 500, 3000, 1000, 100, key="gl_bil")
        fig = go.Figure(go.Sankey(node=dict(label=[t("Brennstoff", "Fuel"), t("Kraftwerk", "Plant"), t("Strom", "Power"),
                                                    t("Abwärme Kühlturm", "Waste heat cooling tower"), t("Abgas/sonstige", "Flue gas/other")],
                                             color=["#4d4d4d", "#7f8c8d", "#f1c40f", "#3498db", "#bdc3c7"], pad=18),
                                  link=dict(source=[0, 1, 1, 1], target=[1, 2, 3, 4],
                                            value=[zu, zu * .42, zu * .48, zu * .10],
                                            color=["rgba(77,77,77,.35)", "rgba(241,196,15,.5)", "rgba(52,152,219,.4)", "rgba(189,195,199,.5)"])))
        layout(fig, 250, title=t("Energiebilanz: 100 % rein = 100 % raus", "Energy balance: 100 % in = 100 % out"))
        st.plotly_chart(fig, width="stretch")
    with c2:
        st.subheader(t("2. Hauptsatz: Die Qualität nimmt ab", "2nd law: quality decreases"))
        st.latex(r"\Delta S_\text{isoliert} \geq 0 \qquad E = \underbrace{Ex}_{\text{nutzbar}} + \underbrace{An}_{\text{nicht nutzbar}}")
        st.markdown(t(
            "- Wärme fließt von selbst nur vom **Heißen zum Kalten**, nie umgekehrt (dafür braucht es eine Wärmepumpe).\n"
            "- Jede reale Umwandlung erzeugt **Entropie** – ein Teil der Energie wird unwiderruflich „wertlos“.\n"
            "- Energie besteht aus **Exergie** (in jede andere Form umwandelbar) und **Anergie** (Umgebungswärme, nicht nutzbar).\n"
            "- Strom und mechanische Arbeit sind reine Exergie; Wärme ist umso wertvoller, je heißer sie ist.",
            "- Heat flows spontaneously only from **hot to cold**, never the reverse (that needs a heat pump).\n"
            "- Every real conversion produces **entropy** – part of the energy becomes irreversibly “worthless”.\n"
            "- Energy consists of **exergy** (convertible into any other form) and **anergy** (ambient heat, not usable).\n"
            "- Electricity and mechanical work are pure exergy; heat is more valuable the hotter it is."))
        t_w = st.slider(t("Temperatur der Wärme (°C)", "Temperature of the heat (°C)"), 20, 1500, 60, 10, key="gl_exT")
        ex = max(0.0, 1 - 293.15 / (t_w + 273.15))
        fig = go.Figure()
        fig.add_bar(y=[""], x=[ex * 100], orientation="h", name=t("Exergie", "Exergy"), marker_color="#e67e22",
                    text=[f"{zahl(ex * 100, 0)} %"], textposition="inside")
        fig.add_bar(y=[""], x=[(1 - ex) * 100], orientation="h", name=t("Anergie", "Anergy"), marker_color="#aed6f1",
                    text=[f"{zahl((1 - ex) * 100, 0)} %"], textposition="inside")
        layout(fig, 170, barmode="stack", xaxis=dict(range=[0, 100], title="%"), legend=dict(orientation="h", y=-0.6),
               title=t("Wie viel der Wärme ist Exergie? (Umgebung 20 °C)", "How much of the heat is exergy? (ambient 20 °C)"))
        st.plotly_chart(fig, width="stretch")
        st.caption(t("Heizungswasser mit 60 °C ist nur zu ≈ 12 % Exergie – deshalb ist es Verschwendung, es mit einer "
                     "1.500-°C-Gasflamme zu erzeugen, und sinnvoll, Umweltwärme mit der Wärmepumpe zu heben.",
                     "Heating water at 60 °C is only ≈ 12 % exergy – so producing it with a 1,500 °C gas flame is a waste, "
                     "and lifting ambient heat with a heat pump makes sense."))
    st.subheader(t("Carnot-Wirkungsgrad: die Obergrenze jeder Wärmekraftmaschine",
                   "Carnot efficiency: the upper limit of every heat engine"))
    st.latex(r"\eta < \eta_C = 1 - \frac{T_C}{T_H} \qquad (T \text{ in Kelvin})")
    c1, c2 = st.columns([1, 2])
    with c1:
        th = st.slider(t("obere Temperatur T_H (°C)", "upper temperature T_H (°C)"), 50, 1500, 527, 1, key="gl_th")
        tc = st.slider(t("untere Temperatur T_C (°C)", "lower temperature T_C (°C)"), -20, 100, 27, 1, key="gl_tc")
        eta_c = max(0.0, 1 - (tc + 273.15) / (th + 273.15))
        st.metric("η_C", f"{zahl(eta_c * 100, 1)} %")
        st.metric(t("Abwärme mindestens", "Waste heat at least"), f"{zahl((1 - eta_c) * 100, 1)} %")
        st.caption(t("Mehr Wirkungsgrad gibt es nur mit heißerer Wärmezufuhr oder kälterer Wärmesenke (Kühlwasser).",
                     "Higher efficiency only with hotter heat supply or a colder heat sink (cooling water)."))
    with c2:
        T = np.linspace(300, 1800, 200)
        bsp = pd.DataFrame({"n": [t("Geothermie", "Geothermal"), t("Kernkraftwerk", "Nuclear"), t("Steinkohle", "Hard coal"),
                                  t("Gasturbine", "Gas turbine")],
                            "TH": [475, 600, 800, 1400], "lo": [0.10, 0.33, 0.33, 0.35], "hi": [0.10, 0.33, 0.45, 0.42]})
        bsp["real"] = (bsp["lo"] + bsp["hi"]) / 2
        fig = go.Figure()
        fig.add_scatter(x=T, y=np.clip(1 - (tc + 273.15) / T, 0, 1) * 100, name=t("η_C (eingestelltes T_C)", "η_C (selected T_C)"),
                        line=dict(color="#c0392b", width=3))
        fig.add_scatter(x=bsp["TH"], y=(1 - 300 / bsp["TH"]) * 100, mode="markers", name=t("η_C bei 300 K", "η_C at 300 K"),
                        marker=dict(size=10, color="#c0392b", symbol="circle-open"))
        fig.add_scatter(x=bsp["TH"], y=bsp["real"] * 100, mode="markers+text", text=bsp["n"], textposition="middle right",
                        name=t("real", "real"), marker=dict(size=11, color="#2c3e50"),
                        error_y=dict(type="data", symmetric=False, array=(bsp["hi"] - bsp["real"]) * 100,
                                     arrayminus=(bsp["real"] - bsp["lo"]) * 100))
        fig.add_vline(x=th + 273.15, line_dash="dash", line_color="grey")
        layout(fig, 400, xaxis_title="T_H (K)", yaxis=dict(title=t("Wirkungsgrad (%)", "Efficiency (%)"), range=[0, 90]),
               title=t("Carnot-Grenze und reale Kraftwerke", "Carnot limit and real plants"))
        st.plotly_chart(fig, width="stretch")
    st.markdown(t(
        "Die ideale Wärmekraftmaschine nach **Sadi Carnot** (1824): Wärme wird nur bei der höchsten Temperatur T_H "
        "aufgenommen und nur bei der tiefsten T_C abgegeben, dazwischen wird verlustfrei entspannt und verdichtet. "
        "Kein realer Prozess kann besser sein.",
        "The ideal heat engine according to **Sadi Carnot** (1824): heat is taken in only at the highest temperature T_H "
        "and released only at the lowest T_C, with loss-free expansion and compression in between. No real process can "
        "do better."))
    richtung = st.segmented_control(t("Richtung", "Direction"), [t("Wärmekraftmaschine", "Heat engine"), t("Wärmepumpe", "Heat pump")],
                                    default=t("Wärmekraftmaschine", "Heat engine"), key="gl_richtung") or t("Wärmekraftmaschine", "Heat engine")
    pumpe = richtung == t("Wärmepumpe", "Heat pump")
    th_w, tc_w = (min(th, 80), min(tc, 10)) if pumpe else (th, tc)
    b1, b2 = st.columns(2)
    with b1:
        schema(waermemaschine(th_w, tc_w, pumpe=pumpe))
    with b2:
        schema(carnot_ts(th_w, tc_w, pumpe=pumpe))
    if pumpe:
        st.caption(t("Als Wärmepumpe läuft der Prozess rückwärts: Mit Strom wird Umweltwärme auf Heiztemperatur gehoben. "
                     "Gezeigt mit T_H ≤ 80 °C und T_C ≤ 10 °C; COP_C = T_H / (T_H − T_C), real etwa die Hälfte.",
                     "As a heat pump the process runs backwards: power lifts ambient heat to heating temperature. "
                     "Shown with T_H ≤ 80 °C and T_C ≤ 10 °C; COP_C = T_H / (T_H − T_C), real about half of it."))
    st.page_link("seiten/thermisch.py", label=t("Weiter: Dampf-, Gas- und GuD-Kraftwerke im Detail",
                                                "Next: steam, gas and combined-cycle plants in detail"), icon="🏭")

# ==============================================================================================
# 5  Energiesystem & Klima
# ==============================================================================================
with tabs[0]:
    st.subheader(t("Klimawandel: Was die Messungen zeigen", "Climate change: what the measurements show"))
    p_emiss = st.session_state.get("gl_emiss", 42)
    p_nz = st.session_state.get("gl_nz", 2050)
    pfad_j, pfad_e, pfad_t = klimapfad(p_emiss, p_nz)
    st.markdown(t("Jeder Streifen ist ein Jahr, die Farbe zeigt die globale Temperatur (blau = kühl, rot = warm). "
                  "Mit den Knöpfen geht es weiter bis 2100 – „Dein Pfad“ kommt aus dem CO₂-Rechner weiter unten.",
                  "Each stripe is one year, the colour shows the global temperature (blue = cool, red = warm). The buttons "
                  "continue to 2100 – “Your path” comes from the CO₂ calculator further down."))
    klima_animation({t(f"Dein Pfad (Netto-Null {p_nz})", f"Your path (net zero {p_nz})"): [pfad_j, pfad_t],
                     t("weiter wie bisher", "current policies"): [list(range(2026, 2101)),
                                                                  [1.45 + 1.25 * (y - 2025) / 75 for y in range(2026, 2101)]]})
    jahre = [1960, 1965, 1970, 1975, 1980, 1985, 1990, 1995, 2000, 2005, 2010, 2015, 2020, 2023, 2024, 2025]
    co2 = [316.9, 320.0, 325.7, 331.1, 338.8, 346.4, 354.4, 360.8, 369.7, 379.8, 389.9, 401.0, 414.2, 421.1, 424.6, 427.0]
    t_jahre = [1880, 1900, 1920, 1940, 1960, 1980, 1990, 2000, 2010, 2015, 2020, 2023, 2024, 2025]
    t_anom = [0.0, 0.1, 0.1, 0.3, 0.3, 0.5, 0.7, 0.8, 0.95, 1.2, 1.3, 1.48, 1.55, 1.45]
    c1, c2 = st.columns(2)
    fig = go.Figure(go.Scatter(x=jahre, y=co2, mode="lines+markers", line=dict(color="#7f8c8d", width=3)))
    fig.add_hline(y=280, line_dash="dot", line_color="#27ae60", annotation_text=t("vorindustriell ≈ 280 ppm", "pre-industrial ≈ 280 ppm"))
    layout(fig, 320, title=t("CO₂ in der Atmosphäre (Mauna Loa)", "CO₂ in the atmosphere (Mauna Loa)"),
           yaxis=dict(title="ppm", range=[270, 440]))
    c1.plotly_chart(fig, width="stretch")
    fig = go.Figure(go.Bar(x=t_jahre, y=t_anom, marker_color=["#2471a3" if v < 0.5 else "#e67e22" if v < 1.2 else "#c0392b" for v in t_anom]))
    fig.add_hline(y=1.5, line_dash="dash", line_color="#c0392b", annotation_text=t("Paris: 1,5 °C", "Paris: 1.5 °C"))
    layout(fig, 320, title=t("Globale Erwärmung gegenüber 1850–1900", "Global warming vs. 1850–1900"),
           yaxis=dict(title="°C", range=[0, 1.8]))
    c2.plotly_chart(fig, width="stretch")
    st.caption(t("Gerundete Jahreswerte nach NOAA (CO₂) und WMO/Copernicus (Temperatur); 2024 war das erste Jahr über 1,5 °C.",
                 "Rounded annual values from NOAA (CO₂) and WMO/Copernicus (temperature); 2024 was the first year above 1.5 °C."))

    c1, c2 = st.columns([1.1, 1])
    with c1:
        st.subheader(t("Woher kommen die Treibhausgase?", "Where do greenhouse gases come from?"))
        quellen = {t("Industrie (Energie)", "Industry (energy)"): 24.2, t("Gebäude", "Buildings"): 17.5,
                   t("Verkehr", "Transport"): 16.2, t("Sonstige Energie (Förderung, Leckagen …)", "Other energy (extraction, leaks …)"): 15.3,
                   t("Landwirtschaft & Landnutzung", "Agriculture & land use"): 18.4,
                   t("Industrieprozesse (z. B. Zement)", "Industrial processes (e.g. cement)"): 5.2, t("Abfall", "Waste"): 3.2}
        fig = go.Figure(go.Pie(labels=list(quellen), values=list(quellen.values()), hole=0.45, sort=False,
                               marker_colors=["#4d4d4d", "#e67e22", "#8e44ad", "#7f8c8d", "#27ae60", "#a04000", "#bdc3c7"],
                               textinfo="percent"))
        layout(fig, 420, legend=dict(orientation="h", y=-0.05))
        st.plotly_chart(fig, width="stretch")
        st.caption(t("Welt, alle Treibhausgase in CO₂-Äquivalenten. Our World in Data / Climate Watch. "
                     "Rund drei Viertel stammen aus der Nutzung von Energie – überwiegend fossil.",
                     "World, all greenhouse gases in CO₂ equivalents. Our World in Data / Climate Watch. "
                     "About three quarters come from energy use – mostly fossil."))
    with c2:
        st.subheader(t("CO₂-Budget: Was ist das?", "CO₂ budget: what is it?"))
        st.markdown(t(
            "Die Erwärmung wächst fast **proportional zur Summe** aller jemals ausgestoßenen CO₂-Mengen – grob "
            "**+0,5 °C je 1.000 Gt CO₂**. Daraus folgt ein **Restbudget**: Wer 1,5 °C einhalten will, darf ab 2025 "
            "nur noch rund **130 Gt** ausstoßen, für 2 °C rund **1.050 Gt**. Heute sind es rund **42 Gt pro Jahr**.\n\n"
            "Erst bei **Netto-Null** hört die Erwärmung auf zu steigen. Spiele unten: Wann erreicht die Welt Netto-Null – "
            "und wie warm wird es dann?",
            "Warming grows almost **proportionally to the sum** of all CO₂ ever emitted – roughly **+0.5 °C per 1,000 Gt "
            "CO₂**. This gives a **remaining budget**: to stay at 1.5 °C only about **130 Gt** may be emitted from 2025, "
            "for 2 °C about **1,050 Gt**. Today it is about **42 Gt per year**.\n\n"
            "Only at **net zero** does warming stop rising. Play below: when does the world reach net zero – and how "
            "warm will it be then?"))

    st.subheader(t("Wie warm wird es? Dein Emissionspfad", "How warm will it get? Your emission path"))
    r1, r2 = st.columns([1, 2.2])
    with r1:
        emiss = st.slider(t("Weltweiter CO₂-Ausstoß heute (Gt/Jahr)", "Global CO₂ emissions today (Gt/year)"), 10, 50, 42, key="gl_emiss")
        nz = st.slider(t("Netto-Null erreicht im Jahr", "Net zero reached in"), 2030, 2100, 2050, 5, key="gl_nz",
                       help=t("Ausstoß sinkt linear von heute bis zu diesem Jahr auf null.", "Emissions fall linearly from today to zero in this year."))
    j_, e_, t_ = klimapfad(emiss, nz)
    kum = float(np.sum(e_))
    ueber15 = next((y for y, v in zip(j_, t_) if v > 1.5), None)
    with r2:
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_bar(x=j_, y=e_, name=t("CO₂-Ausstoß (Gt/Jahr)", "CO₂ emissions (Gt/year)"), marker_color="#95a5a6", opacity=.6)
        fig.add_scatter(x=j_, y=t_, name=t("Erwärmung (°C, rechts)", "Warming (°C, right)"), line=dict(color="#c0392b", width=4),
                        secondary_y=True)
        for v, txt in [(1.5, "1,5 °C" if de() else "1.5 °C"), (2.0, "2 °C")]:
            fig.add_scatter(x=[j_[0], j_[-1]], y=[v, v], mode="lines", line=dict(color="#2c3e50", dash="dash", width=1),
                            showlegend=False, secondary_y=True, hoverinfo="skip")
            fig.add_annotation(x=j_[-1], y=v, yref="y2", text=txt, showarrow=False, xanchor="right", yanchor="bottom")
        fig.update_yaxes(title_text="Gt CO₂", range=[0, 55], secondary_y=False)
        fig.update_yaxes(title_text="°C", range=[1.2, 3.0], showgrid=False, secondary_y=True)
        layout(fig, 340, title=t("Ausstoß und Erwärmung bis 2100", "Emissions and warming until 2100"))
        st.plotly_chart(fig, width="stretch")
    m = st.columns(4)
    m[0].metric(t("CO₂ ab 2025 (Gt)", "CO₂ from 2025 (Gt)"), zahl(kum))
    m[1].metric(t("Erwärmung bei Netto-Null", "Warming at net zero"), f"{zahl(max(t_), 1)} °C")
    m[2].metric(t("1,5 °C überschritten", "1.5 °C exceeded"), str(ueber15) if ueber15 else t("nie", "never"))
    m[3].metric(t("1,5-°C-Budget reicht noch", "1.5 °C budget lasts"), f"{zahl(130 / emiss, 1)} " + t("Jahre", "years"),
                help=t("bei gleichbleibendem Ausstoß", "at constant emissions"))
    st.caption(t("Vereinfachte Faustformel: Erwärmung ≈ 1,43 °C + 0,54 °C je 1.000 Gt CO₂ ab 2025 (abgeleitet aus den Restbudgets "
                 "nach Forster et al. 2025, inkl. anderer Treibhausgase). Die Streifen-Animation oben übernimmt diesen Pfad.",
                 "Simplified rule of thumb: warming ≈ 1.43 °C + 0.54 °C per 1,000 Gt CO₂ from 2025 (derived from the remaining "
                 "budgets after Forster et al. 2025, incl. other greenhouse gases). The stripes animation above uses this path."))

    st.subheader(t("Fossile Energie: Was spricht dagegen – außer dem Klima?", "Fossil energy: what speaks against it – besides climate?"))
    c1, c2 = st.columns([1, 1.2])
    with c1:
        fig = go.Figure(go.Bar(x=[t("Restbudget 1,5 °C", "Budget 1.5 °C"), t("Restbudget 2 °C", "Budget 2 °C"),
                                  t("CO₂ in bekannten Reserven", "CO₂ in proven reserves")],
                               y=[130, 1050, 2800], marker_color=["#27ae60", "#f1c40f", "#4d4d4d"],
                               text=["130 Gt", "1.050 Gt" if de() else "1,050 Gt", "≈ 2.800 Gt" if de() else "≈ 2,800 Gt"],
                               textposition="outside", cliponaxis=False))
        layout(fig, 320, title=t("Vorräte vs. CO₂-Budget", "Reserves vs. CO₂ budget"),
               yaxis=dict(title="Gt CO₂", range=[0, 3300]))
        st.plotly_chart(fig, width="stretch")
        st.caption(t("Reserven nach Carbon Tracker; der größte Teil muss im Boden bleiben.",
                     "Reserves according to Carbon Tracker; most of it has to stay in the ground."))
    with c2:
        st.markdown(t(
            "- **Erste Energiekrise im 16. Jahrhundert:** Holzmangel in England – gelöst durch Kohle, die neue Probleme brachte.\n"
            "- **Importabhängigkeit:** Deutschland importiert rund 70 % seiner Energie; Preisschocks wie die Gaskrise 2022 oder "
            "die Energiekrise 2026 (Sperrung der Straße von Hormus) treffen direkt Haushalte und Industrie.\n"
            "- **Luftverschmutzung:** Feinstaub und Stickoxide aus Verbrennung verursachen weltweit Millionen vorzeitiger Todesfälle.\n"
            "- **Kosten des Nichtstuns:** Laut PIK (Kotz et al., Nature 2024) sind die Klimaschäden etwa sechsmal so groß wie "
            "die Kosten, die Erwärmung auf 2 °C zu begrenzen.\n"
            "- **Lösungsansätze:** Kernfusion frühestens in der zweiten Jahrhunderthälfte; Kernspaltung CO₂-arm, aber Unfälle, "
            "Müll, Proliferation; die Sonne als Quelle für PV, Wind, Wasser und Biomasse.",
            "- **First energy crisis in the 16th century:** wood shortage in England – solved by coal, which brought new problems.\n"
            "- **Import dependence:** Germany imports about 70 % of its energy; price shocks such as the 2022 gas crisis or the "
            "2026 energy crisis (closure of the Strait of Hormuz) hit households and industry directly.\n"
            "- **Air pollution:** particulates and nitrogen oxides from combustion cause millions of premature deaths worldwide.\n"
            "- **Cost of inaction:** according to PIK (Kotz et al., Nature 2024) climate damages are about six times the cost of "
            "limiting warming to 2 °C.\n"
            "- **Solutions:** fusion at the earliest in the second half of the century; fission low-carbon but accidents, waste, "
            "proliferation; the sun as the source for PV, wind, hydro and biomass."))
        st.page_link("seiten/sektoren.py", label=t("Weiter: Wie gelingt die Dekarbonisierung?", "Next: how does decarbonisation work?"), icon="🏘️")

    st.subheader(t("Woher kommt unsere Energie heute?", "Where does our energy come from today?"))
    c1, c2, c3 = st.columns(3)
    FARBEN = {"Öl": "#8e44ad", "Mineralöl": "#8e44ad", "Kohle": "#4d4d4d", "Steinkohle": "#4d4d4d", "Braunkohle": "#7b4a1e",
              "Gas": "#e67e22", "Erdgas": "#e67e22", "Kernenergie": "#c0392b", "Erneuerbare": "#2e8b57", "Sonstige": "#bdc3c7"}
    EN = {"Öl": "Oil", "Mineralöl": "Oil", "Kohle": "Coal", "Steinkohle": "Hard coal", "Braunkohle": "Lignite", "Gas": "Gas",
          "Erdgas": "Natural gas", "Kernenergie": "Nuclear", "Erneuerbare": "Renewables", "Sonstige": "Other"}

    def torte(spalte, daten, titel, quelle):
        fig = go.Figure(go.Pie(labels=[k if de() else EN[k] for k in daten], values=list(daten.values()), hole=0.45,
                               marker_colors=[FARBEN[k] for k in daten], sort=False, textinfo="label+percent"))
        layout(fig, 360, title=titel, showlegend=False)
        spalte.plotly_chart(fig, width="stretch")
        spalte.caption(quelle)

    torte(c1, {"Öl": 33.5, "Kohle": 27.7, "Gas": 25.1, "Kernenergie": 5.2, "Erneuerbare": 8.6},
          t("Primärenergie Welt 2025", "Primary energy world 2025"),
          t("≈ 166.750 TWh, 86 % fossil. Our World in Data / Energy Institute 2026.",
            "≈ 166,750 TWh, 86 % fossil. Our World in Data / Energy Institute 2026."))
    torte(c2, {"Mineralöl": 35.7, "Erdgas": 26.9, "Erneuerbare": 20.6, "Steinkohle": 7.0, "Braunkohle": 7.0, "Sonstige": 2.8},
          t("Primärenergie Deutschland 2025", "Primary energy Germany 2025"),
          t("10.553 PJ (≈ 2.931 TWh). AG Energiebilanzen, Schätzung; Kohle je ca. 7 %, Rest gerundet.",
            "10,553 PJ (≈ 2,931 TWh). AGEB estimate; coal approx. 7 % each, rest rounded."))
    strom = pd.DataFrame({"q": [t("Wind an Land", "Onshore wind"), "PV", t("Braunkohle", "Lignite"), t("Erdgas", "Natural gas"),
                                t("Biomasse", "Biomass"), t("Steinkohle", "Hard coal"), t("Wind auf See", "Offshore wind"),
                                t("Wasserkraft", "Hydro")],
                          "twh": [106, 71, 67.2, 52.4, 36, 26.7, 26.1, 17.8], "ee": [1, 1, 0, 0, 1, 0, 1, 1]})
    fig = go.Figure(go.Bar(y=strom["q"], x=strom["twh"], orientation="h",
                           marker_color=["#2e8b57" if e else "#7f8c8d" for e in strom["ee"]],
                           text=[zahl(v, 1) for v in strom["twh"]], textposition="outside", cliponaxis=False))
    layout(fig, 360, yaxis=dict(autorange="reversed"), xaxis=dict(title="TWh", range=[0, 125]),
           title=t("Nettostromerzeugung DE 2025 (Auswahl)", "Net power generation DE 2025 (selection)"))
    c3.plotly_chart(fig, width="stretch")
    c3.caption(t("Energy-Charts (Fraunhofer ISE): EE 55,9 % der öffentlichen Nettostromerzeugung.",
                 "Energy-Charts (Fraunhofer ISE): RE 55.9 % of public net generation."))


# ==============================================================================================
# 6  Volllaststunden
# ==============================================================================================
with tabs[5]:
    st.subheader(t("Volllaststunden und Kapazitätsfaktor", "Full-load hours and capacity factor"))
    st.latex(r"\text{VLS} = \frac{E_\text{Jahr}}{P_\text{installiert}} \qquad CF = \frac{\text{VLS}}{8760\,\text{h}}")
    st.markdown(t(
        "Ein Jahr hat 8760 Stunden. Liefe eine Anlage immer mit voller Leistung, käme sie auf 8760 Volllaststunden (CF = 1). "
        "4380 h bei voller Leistung oder 8760 h bei halber Leistung ergeben beide CF = 0,5. Übung aus der Vorlesung: "
        "PV 5 MW und Wind 3 MW – hier mit den deutschlandweiten Profilen 2017 statt renewables.ninja-Daten für Ingolstadt.",
        "A year has 8760 hours. A plant always running at full power would reach 8760 full-load hours (CF = 1). "
        "4380 h at full power or 8760 h at half power both give CF = 0.5. Exercise from the lecture: PV 5 MW and wind 3 MW – "
        "here with Germany-wide profiles of 2017 instead of renewables.ninja data for Ingolstadt."))
    prof = profile()
    c1, c2 = st.columns([1, 2.5])
    with c1:
        p_pv = st.number_input("PV (MW)", 0.0, 1000.0, 5.0, 0.5, key="gl_ppv")
        p_wi = st.number_input(t("Wind an Land (MW)", "Onshore wind (MW)"), 0.0, 1000.0, 3.0, 0.5, key="gl_pwi")
        zeige_last = st.checkbox(t("Lastdauerlinie DE zum Vergleich (normiert)", "German load duration curve (normalised)"),
                                 key="gl_last")
    SUM = t("Summe", "Sum")
    reihen = {"PV": (p_pv, p_pv * prof["cf_pv"].to_numpy()), "Wind": (p_wi, p_wi * prof["cf_wind_on"].to_numpy())}
    reihen[SUM] = (p_pv + p_wi, reihen["PV"][1] + reihen["Wind"][1])
    kenn = pd.DataFrame({k: {t("Volllaststunden (h)", "Full-load hours (h)"): v.sum() / p if p > 0 else np.nan,
                             "CF": v.sum() / p / 8760 if p > 0 else np.nan,
                             t("Jahresenergie (MWh)", "Annual energy (MWh)"): v.sum(),
                             "Max (MW)": v.max(), t("Mittel (MW)", "Mean (MW)"): v.mean(), "Min (MW)": v.min()}
                         for k, (p, v) in reihen.items()})
    with c1:
        st.dataframe(kenn.style.format("{:,.2f}"), width="stretch")
    farbe = {"PV": "#f2b705", "Wind": "#4fb3e8", SUM: "#2c3e50"}
    with c2:
        fig = go.Figure()
        x = np.arange(1, 8761)
        for k, (_, v) in reihen.items():
            fig.add_scatter(x=x, y=np.sort(v)[::-1], name=k, line=dict(color=farbe[k], width=2.5))
        if zeige_last:
            last = np.sort(prof["last_mw"].to_numpy())[::-1]
            fig.add_scatter(x=x, y=last / last.max() * (p_pv + p_wi), name=t("Last (normiert)", "Load (normalised)"),
                            line=dict(color="grey", dash="dot"))
        layout(fig, 420, xaxis_title=t("Stunden des Jahres (sortiert)", "Hours of the year (sorted)"), yaxis_title="MW",
               title=t("Jahresdauerlinien der Erzeugung", "Annual duration curves of generation"))
        st.plotly_chart(fig, width="stretch")
    monat = pd.DataFrame({k: v for k, (_, v) in reihen.items() if k != SUM}, index=prof["zeit"]).resample("MS").sum()
    fig = go.Figure()
    for k in monat:
        fig.add_bar(x=monat.index.strftime("%m/%Y"), y=monat[k], name=k, marker_color=farbe[k])
    layout(fig, 300, barmode="stack", yaxis_title="MWh",
           title=t("Monatliche Erzeugung – PV und Wind ergänzen sich über das Jahr",
                   "Monthly generation – PV and wind complement each other over the year"))
    st.plotly_chart(fig, width="stretch")

# ==============================================================================================
# 7  Quiz
# ==============================================================================================
with tabs[6]:
    st.page_link("seiten/quiz.py", label=t("Zum Live-Quiz und allen Fragen", "To the live quiz and all questions"), icon="🎯")
    selbsttest(["grundlagen"], key="g_quiz")

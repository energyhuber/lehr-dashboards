"""Abschnitt Sektoren und Dekarbonisierung: Gebäude, Verkehr, Industrie, Power-to-X (Kap. 3)."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from kurs import de, t
from oeko import anf
from quiz import selbsttest


def layout(fig, hoehe=400, **kw):
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.2))
    fig.update_layout(**kw)
    return fig


def zahl(x, nk=0):
    s = f"{x:,.{nk}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if de() else s


def balken(namen, werte, farben, einheit, titel, hoehe=330, nk=0):
    fig = go.Figure(go.Bar(x=namen, y=werte, marker_color=farben, text=[f"{zahl(v, nk)} {einheit}" for v in werte],
                           textposition="outside", cliponaxis=False))
    return layout(fig, hoehe, title=titel, yaxis_range=[0, max(werte) * 1.25 + 1e-9])


st.title(t("🏘️ Sektoren & Dekarbonisierung", "🏘️ Sectors & decarbonisation"))
st.markdown(t(
    "Wie werden Gebäude, Verkehr und Industrie klimaneutral? Die Studien zeigen einen gemeinsamen Weg: **Ausbau der "
    "Erneuerbaren**, **Effizienz**, **Elektrifizierung** – und **synthetische Brennstoffe** dort, wo Strom nicht direkt geht.",
    "How do buildings, transport and industry become climate-neutral? Studies show a common path: **expanding renewables**, "
    "**efficiency**, **electrification** – and **synthetic fuels** where electricity cannot be used directly."))

tabs = st.tabs([t("🧭 Überblick", "🧭 Overview"), t("🏠 Gebäude & Wärme", "🏠 Buildings & heat"), t("🚗 Verkehr", "🚗 Transport"),
                t("🏭 Industrie", "🏭 Industry"), t("💧 Power-to-X", "💧 Power-to-X"), t("🎯 Quiz", "🎯 Quiz")])

# ==============================================================================================
# 1  Überblick
# ==============================================================================================
with tabs[0]:
    st.subheader(t("Vier Schritte zur Dekarbonisierung", "Four steps to decarbonisation"))
    s = st.columns(4)
    for sp, (ic, ti, tx) in zip(s, [
            ("📉", t("Effizienz", "Efficiency"), t("in allen Bereichen verbessern", "improve in all areas")),
            ("☀️", t("100 % EE-Strom", "100 % RE power"), t("Stromsektor vollständig erneuerbar", "fully renewable power sector")),
            ("🔌", t("Elektrifizierung", "Electrification"), t("möglichst viel, v. a. Verkehr und Wärme", "as much as possible, esp. transport and heat")),
            ("💧", "Power-to-X", t("für alles, was nicht elektrifiziert werden kann", "for everything that cannot be electrified"))]):
        with sp.container(border=True):
            st.markdown(f"### {ic}\n**{ti}**\n\n{tx}")
    st.caption(t("Nach IRENA (2018), Foliendesign GIZ PtX Hub.", "After IRENA (2018), slide design GIZ PtX Hub."))

    st.subheader(t("Strom wird zum zentralen Energieträger – wie viel mehr brauchen wir?",
                   "Electricity becomes the central energy carrier – how much more do we need?"))
    st.caption(t("Alle Mengen sind Annahmen zum Ausprobieren.", "All quantities are assumptions to play with."))
    c1, c2 = st.columns([1, 1.6])
    with c1:
        n_ev = st.slider(t("E-Autos (Mio.)", "EVs (million)"), 0.0, 50.0, 15.0, 0.5, key="sk_nev")
        km = st.slider(t("Fahrleistung (km/a)", "Mileage (km/a)"), 5000, 25000, 13000, 500, key="sk_km")
        verbr = st.slider(t("Verbrauch E-Auto (kWh/100 km)", "EV consumption (kWh/100 km)"), 12.0, 25.0, 18.0, 0.5, key="sk_vb")
        n_wp = st.slider(t("Wärmepumpen (Mio.)", "Heat pumps (million)"), 0.0, 20.0, 6.0, 0.5, key="sk_nwp")
        w_wp = st.slider(t("Wärme je Wärmepumpe (kWh/a)", "Heat per heat pump (kWh/a)"), 5000, 30000, 15000, 1000, key="sk_wwp")
        jaz = st.slider(t("Jahresarbeitszahl", "Seasonal performance factor"), 2.5, 5.0, 3.5, 0.1, key="sk_jaz")
        h2 = st.slider(t("Elektrolyse (TWh Strom)", "Electrolysis (TWh of power)"), 0, 200, 30, 5, key="sk_h2")
    zus = {t("E-Autos", "EVs"): n_ev * km * verbr / 100 / 1e3, t("Wärmepumpen", "Heat pumps"): n_wp * w_wp / jaz / 1e3,
           t("Elektrolyse", "Electrolysis"): float(h2)}
    summe = sum(zus.values())
    with c2:
        fig = go.Figure(go.Bar(x=list(zus), y=list(zus.values()), marker_color=["#3498db", "#e67e22", "#16a085"],
                               text=[f"{zahl(v)} TWh" for v in zus.values()], textposition="outside", cliponaxis=False))
        layout(fig, 300, yaxis=dict(title=t("zusätzlicher Strombedarf (TWh/a)", "additional power demand (TWh/a)"),
                                    range=[0, max(zus.values()) * 1.3 + 1]))
        st.plotly_chart(fig, width="stretch")
        m = st.columns(3)
        m[0].metric(t("zusätzlich gesamt", "additional total"), f"{zahl(summe)} TWh")
        m[1].metric(t("… als PV (900 h)", "… as PV (900 h)"), f"{zahl(summe / 0.9)} GW")
        m[2].metric(t("… als Wind an Land (2.000 h)", "… as onshore wind (2,000 h)"), f"{zahl(summe / 2.0)} GW")
    st.info(t("Der Endenergiebedarf sinkt trotzdem: Ein E-Auto braucht rund ein Drittel der Energie eines Verbrenners, eine "
              "Wärmepumpe liefert aus 1 kWh Strom 3–4 kWh Wärme (siehe **Grundlagen → Wirkungsgradketten**).",
              "Final energy demand still drops: an EV needs about a third of the energy of a combustion car, a heat pump "
              "delivers 3–4 kWh of heat from 1 kWh of power (see **Fundamentals → efficiency chains**)."))


    st.subheader(t("Die Primärenergie-Falle: Wir müssen nicht 2.900 TWh ersetzen",
                   "The primary energy fallacy: we do not have to replace 2,900 TWh"))
    st.markdown(t(
        "Deutschland verbraucht rund 2.900 TWh Primärenergie. Daraus wird oft geschlossen, Wind und PV müssten genauso viel "
        "liefern. Das stimmt nicht: Ein großer Teil davon sind **Umwandlungsverluste** in Kraftwerken, Verbrennungsmotoren "
        "und Kesseln, die mit Strom wegfallen. Schiebe die Annahmen:",
        "Germany uses about 2,900 TWh of primary energy. It is often concluded that wind and PV must deliver the same amount. "
        "That is wrong: a large part of it is **conversion losses** in power plants, combustion engines and boilers that "
        "disappear with electricity. Move the assumptions:"))
    c1, c2 = st.columns([1, 2])
    with c1:
        cop = st.slider(t("Wärmepumpe: Jahresarbeitszahl", "Heat pump: seasonal COP"), 2.0, 5.0, 3.0, 0.1, key="sk_pf_cop")
        f_ev = st.slider(t("E-Auto braucht … des Verbrenners (%)", "EV needs … of a combustion car (%)"), 20, 60, 33, key="sk_pf_ev") / 100
        f_ind = st.slider(t("Industrie: Strom/H₂ je kWh Brennstoff (%)", "Industry: power/H₂ per kWh fuel (%)"), 60, 150, 90, key="sk_pf_ind") / 100
        st.caption(t("Ausgangswerte gerundet (Lehrwerte nach AGEB): Umwandlungsverluste 650, Gebäudewärme 650, "
                     "Verkehr 650, Industrie-Brennstoffe 500, Strom heute 500 TWh.",
                     "Rounded starting values (teaching values after AGEB): conversion losses 650, building heat 650, "
                     "transport 650, industrial fuels 500, power today 500 TWh."))
    heute = {t("Umwandlungsverluste", "Conversion losses"): 650, t("Gebäudewärme", "Building heat"): 650,
             t("Verkehr", "Transport"): 650, t("Industrie-Brennstoffe", "Industrial fuels"): 500, t("Strom heute", "Power today"): 500}
    neu = [0, 650 / cop, 650 * f_ev, 500 * f_ind, 500]
    with c2:
        farben = ["#bdc3c7", "#e67e22", "#8e44ad", "#4d4d4d", "#f1c40f"]
        fig = go.Figure()
        for (name, alt), wert, f in zip(heute.items(), neu, farben):
            fig.add_bar(x=[t("Primärenergie heute", "Primary energy today"), t("Strombedarf klimaneutral", "Power demand climate-neutral")],
                        y=[alt, wert], name=name, marker_color=f, text=[zahl(alt), zahl(wert)], textposition="inside")
        layout(fig, 400, barmode="stack", yaxis_title="TWh",
               title=t(f"Heute {zahl(sum(heute.values()))} TWh → künftig ≈ {zahl(sum(neu))} TWh Strom",
                       f"Today {zahl(sum(heute.values()))} TWh → in future ≈ {zahl(sum(neu))} TWh of power"))
        st.plotly_chart(fig, width="stretch")
    st.info(t("Elektrifizierung halbiert ungefähr den Energiebedarf: Wärmepumpe und E-Motor nutzen Strom drei- bis viermal "
              "besser als Kessel und Verbrenner, und die Abwärme der Kraftwerke entfällt. Studien zur Klimaneutralität "
              "rechnen für Deutschland mit rund 1.000–1.400 TWh Strom.",
              "Electrification roughly halves energy demand: heat pumps and electric motors use power three to four times "
              "better than boilers and combustion engines, and the power plants' waste heat disappears. Climate-neutrality "
              "studies for Germany assume about 1,000–1,400 TWh of electricity."))
    with st.expander(t("Warum Statistiken trotzdem verwirren: Wirkungsgrad- vs. Substitutionsmethode",
                       "Why statistics still confuse: physical content vs. substitution method")):
        st.markdown(t(
            "Strom aus Wind und PV hat keinen „Brennstoff“. Wie viel Primärenergie man ihm zurechnet, ist eine **Konvention**: "
            "Die **Wirkungsgradmethode** (Deutschland, IEA) zählt 1 kWh Windstrom als 1 kWh Primärenergie, Kernenergie aber "
            "mit 33 % Wirkungsgrad, also 3 kWh. Die **Substitutionsmethode** (z. B. Energy Institute) zählt so viel, wie ein "
            "fossiles Kraftwerk für denselben Strom gebraucht hätte.",
            "Power from wind and PV has no “fuel”. How much primary energy is attributed to it is a **convention**: the "
            "**physical energy content method** (Germany, IEA) counts 1 kWh of wind power as 1 kWh of primary energy, but nuclear "
            "at 33 % efficiency, i.e. 3 kWh. The **substitution method** (e.g. Energy Institute) counts as much as a fossil "
            "plant would have needed for the same electricity."))
        c1, c2 = st.columns([1, 2])
        with c1:
            ee_twh = st.slider(t("Wind- und Solarstrom (TWh)", "Wind and solar power (TWh)"), 0, 500, 203, key="gl_ee")
            eta_ref = st.slider(t("Referenzwirkungsgrad fossil (%)", "Fossil reference efficiency (%)"), 30, 60, 40, key="gl_eref") / 100
            st.caption(t("Voreinstellung: Wind + PV in DE 2025 (≈ 203 TWh).", "Default: wind + PV in DE 2025 (≈ 203 TWh)."))
        with c2:
            fig = go.Figure(go.Bar(x=[t("Wirkungsgradmethode", "Physical content method"), t("Substitutionsmethode", "Substitution method")],
                                   y=[ee_twh, ee_twh / eta_ref], marker_color=["#2e8b57", "#7cc46b"],
                                   text=[f"{zahl(ee_twh)} TWh", f"{zahl(ee_twh / eta_ref)} TWh"], textposition="outside",
                                   cliponaxis=False))
            layout(fig, 300, yaxis_title=t("angerechnete Primärenergie (TWh)", "attributed primary energy (TWh)"),
                   yaxis_range=[0, max(10, ee_twh / eta_ref * 1.25)])
            st.plotly_chart(fig, width="stretch")
        st.info(t("Die Folge: Wenn Wind und PV fossile Kraftwerke ersetzen, sinkt der Primärenergieverbrauch stark – ohne dass "
                  "weniger Strom genutzt wird. Elektrifizierung (Wärmepumpe, E-Auto) verstärkt den Effekt.",
                  "Consequence: when wind and PV replace fossil plants, primary energy use drops sharply – without using less "
                  "electricity. Electrification (heat pump, EV) amplifies the effect."))

# ==============================================================================================
# 2  Gebäude & Wärme
# ==============================================================================================
with tabs[1]:
    st.subheader(t("Wärmepumpe: Umweltwärme auf ein nutzbares Temperaturniveau heben",
                   "Heat pump: lifting ambient heat to a usable temperature"))
    st.latex(r"\text{COP}_\text{Carnot} = \frac{T_\text{warm}}{T_\text{warm} - T_\text{kalt}} \qquad "
             r"\text{COP}_\text{real} \approx \eta_\text{Güte} \cdot \text{COP}_\text{Carnot}")
    c1, c2 = st.columns([1, 1.7])
    with c1:
        t_vl = st.slider(t("Vorlauftemperatur Heizung (°C)", "Heating supply temperature (°C)"), 25, 75, 35, key="sk_vl")
        t_q = st.slider(t("Quellentemperatur (Luft/Erde, °C)", "Source temperature (air/ground, °C)"), -15, 15, 2, key="sk_q")
        guete = st.slider(t("Gütegrad", "Carnot efficiency factor"), 0.3, 0.6, 0.45, 0.01, key="sk_guete")
        cop = guete * (t_vl + 273.15) / max(1, t_vl - t_q)
        st.metric("COP", zahl(cop, 2))
        st.caption(t("Fußbodenheizung (35 °C) statt alter Heizkörper (70 °C) – und ein gedämmtes Haus – machen die Wärmepumpe "
                     "deutlich effizienter.",
                     "Underfloor heating (35 °C) instead of old radiators (70 °C) – and an insulated house – make the heat pump "
                     "much more efficient."))
    with c2:
        vl = np.arange(25, 76)
        fig = go.Figure()
        for q, farbe in [(-10, "#2c6fbb"), (2, "#16a085"), (10, "#f39c12")]:
            fig.add_scatter(x=vl, y=guete * (vl + 273.15) / (vl - q), name=t(f"Quelle {q} °C", f"source {q} °C"),
                            line=dict(color=farbe, width=2.5))
        fig.add_scatter(x=[t_vl], y=[cop], mode="markers", marker=dict(size=13, color="#c0392b"), name=t("eingestellt", "selected"))
        layout(fig, 340, xaxis_title=t("Vorlauftemperatur (°C)", "Supply temperature (°C)"), yaxis=dict(title="COP", range=[0, 8]))
        st.plotly_chart(fig, width="stretch")
    st.subheader(t("CO₂ der Heizung im Vergleich", "CO₂ of heating compared"))
    c1, c2 = st.columns([1, 1.7])
    with c1:
        q_haus = st.number_input(t("Wärmebedarf (kWh/a)", "Heat demand (kWh/a)"), 2000, 60000, 15000, 1000, key="sk_qh")
        ef = st.slider(t("CO₂-Faktor Strom (g/kWh)", "CO₂ factor power (g/kWh)"), 0, 800, 360, 10, key="sk_ef",
                       help=t("Annahme; sinkt mit wachsendem EE-Anteil.", "Assumption; falls as the RE share grows."))
    gas = q_haus / 0.95 * 0.20
    wp = q_haus / cop * ef / 1000
    with c2:
        st.plotly_chart(balken([t("Gas-Brennwertkessel", "Gas condensing boiler"), t(f"Wärmepumpe (COP {zahl(cop, 1)})", f"Heat pump (COP {cop:.1f})")],
                               [gas, wp], ["#e67e22", "#16a085"], "kg", t("CO₂ pro Jahr", "CO₂ per year"), 300), width="stretch")
        st.caption(t(f"Die Wärmepumpe ist ab einem Strom-CO₂-Faktor unter {zahl(cop * 200 / 0.95)} g/kWh klimafreundlicher.",
                     f"The heat pump is more climate-friendly below a power CO₂ factor of {cop * 200 / 0.95:.0f} g/kWh."))
    with st.expander(t("📜 Effizienz im Gebäude: vom Wärmeschutz zum GEG", "📜 Building efficiency: from insulation rules to the GEG")):
        st.markdown(t(
            "- **Energieeinspargesetz 1976** – Reaktion auf die Ölkrisen.\n"
            "- **Wärmeschutzverordnung** 1977, 1984, 1995: weniger *Nutzenergie* durch bauliche Maßnahmen (Dämmung, Dichtheit, "
            "Doppelverglasung).\n"
            "- **Heizungsanlagenverordnung** 1989, 1994, 1998: weniger *Endenergie* durch bessere Technik (Kessel, Regelung).\n"
            "- **Energieeinsparverordnung (EnEV)** 2002–2014 fasste beides zusammen.\n"
            "- **Gebäudeenergiegesetz (GEG)** seit 2020, Novelle 2023 (65 % erneuerbare Wärme bei neuen Heizungen).\n\n"
            "*Aufgabe:* Was steht im neuesten GEG?",
            "- **Energy Saving Act 1976** – reaction to the oil crises.\n"
            "- **Thermal Insulation Ordinance** 1977, 1984, 1995: less *useful energy* through building measures (insulation, "
            "air-tightness, double glazing).\n"
            "- **Heating Systems Ordinance** 1989, 1994, 1998: less *final energy* through better technology (boilers, controls).\n"
            "- **Energy Saving Ordinance (EnEV)** 2002–2014 combined both.\n"
            "- **Buildings Energy Act (GEG)** since 2020, amended 2023 (65 % renewable heat for new heating systems).\n\n"
            "*Task:* what does the latest GEG say?"))

# ==============================================================================================
# 3  Verkehr
# ==============================================================================================
with tabs[2]:
    st.subheader(t("Übung: 250 km mit Diesel, E-Auto oder Bahn", "Exercise: 250 km by diesel, EV or train"))
    st.caption(t("Kennwerte sind gerundete Annahmen – recherchiere und passe sie an.", "Figures are rounded assumptions – research and adjust."))
    c1, c2, c3 = st.columns(3)
    with c1:
        strecke = st.number_input(t("Strecke (km)", "Distance (km)"), 10, 2000, 250, 10, key="sk_km_v")
        d_verbr = st.slider(t("Diesel (l/100 km)", "Diesel (l/100 km)"), 3.0, 12.0, 7.0, 0.1, key="sk_dv")
        d_co2 = st.number_input(t("CO₂ je l Diesel (kg)", "CO₂ per l diesel (kg)"), 2.0, 3.5, 2.65, 0.05, key="sk_dco2")
        d_pe = st.number_input(t("Primärenergiefaktor Diesel", "Primary energy factor diesel"), 1.0, 1.5, 1.1, 0.05, key="sk_dpe")
    with c2:
        e_verbr = st.slider(t("E-Auto (kWh/100 km)", "EV (kWh/100 km)"), 10.0, 30.0, 20.0, 0.5, key="sk_ev")
        e_co2 = st.slider(t("Strommix (g CO₂/kWh)", "Power mix (g CO₂/kWh)"), 0, 800, 360, 10, key="sk_eco2")
        e_pe = st.number_input(t("Primärenergiefaktor Strom", "Primary energy factor power"), 0.5, 3.0, 1.8, 0.1, key="sk_epe",
                               help=t("GEG-Wert für Netzstrom: 1,8.", "GEG value for grid power: 1.8."))
    with c3:
        b_co2 = st.slider(t("Bahn (g CO₂ je Personen-km)", "Train (g CO₂ per passenger-km)"), 0, 100, 30, 1, key="sk_bco2",
                          help=t("Annahme – je nach Strommix und Auslastung.", "Assumption – depends on power mix and occupancy."))
        b_kwh = st.slider(t("Bahn (kWh je Personen-km)", "Train (kWh per passenger-km)"), 0.03, 0.2, 0.08, 0.01, key="sk_bkwh")
    liter = strecke * d_verbr / 100
    kwh_e = strecke * e_verbr / 100
    co2 = [liter * d_co2, kwh_e * e_co2 / 1000, strecke * b_co2 / 1000]
    pe = [liter * 9.9 * d_pe, kwh_e * e_pe, strecke * b_kwh * e_pe]
    namen = ["Diesel", t("E-Auto", "EV"), t("Bahn", "Train")]
    c1, c2 = st.columns(2)
    c1.plotly_chart(balken(namen, co2, ["#7f8c8d", "#3498db", "#c0392b"], "kg", t("CO₂", "CO₂"), nk=1), width="stretch")
    c2.plotly_chart(balken(namen, pe, ["#7f8c8d", "#3498db", "#c0392b"], "kWh", t("Primärenergie", "Primary energy")), width="stretch")
    st.caption(t(f"Diesel: {zahl(liter, 1)} l à 9,9 kWh; E-Auto: {zahl(kwh_e, 1)} kWh. Bei der Bahn je Person – ein Auto mit "
                 "mehreren Personen teilt seine Emissionen entsprechend.",
                 f"Diesel: {liter:.1f} l at 9.9 kWh; EV: {kwh_e:.1f} kWh. Train per person – a car with several people "
                 "shares its emissions accordingly."))
    with st.expander(t("👥 Gruppenarbeit", "👥 Group work")):
        st.markdown(t("Wie kann die Dekarbonisierung des Verkehrs gelingen? Welche Herausforderungen bestehen bei Pkw, Lkw, "
                      "Bahn, Schiff und Flugzeug? Wo reicht Strom direkt, wo braucht es Wasserstoff oder E-Fuels?",
                      "How can transport be decarbonised? What are the challenges for cars, trucks, rail, ships and aircraft? "
                      "Where is electricity enough, where are hydrogen or e-fuels needed?"))

# ==============================================================================================
# 4  Industrie
# ==============================================================================================
with tabs[3]:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader(t("Zement: CO₂ aus dem Gestein", "Cement: CO₂ from the rock"))
        st.latex(r"\mathrm{CaCO_3 \rightarrow CaO + CO_2}")
        st.markdown(t("Kalkstein wird bei über 1.400 °C gebrannt. **60–70 %** des CO₂ entstehen chemisch beim Entsäuern – "
                      "auch mit grüner Wärme bleibt dieses CO₂. Option: **CCS** (Abscheidung und Speicherung).",
                      "Limestone is burnt at over 1,400 °C. **60–70 %** of the CO₂ arises chemically from calcination – "
                      "it remains even with green heat. Option: **CCS** (capture and storage)."))
        klinker = st.slider(t("Klinker (Mio. t/a)", "Clinker (million t/a)"), 1.0, 40.0, 20.0, 0.5, key="sk_kl")
        cao = st.slider(t("CaO-Anteil im Klinker (%)", "CaO share in clinker (%)"), 55, 70, 65, key="sk_cao") / 100
        proz = klinker * cao * 44 / 56
        st.metric(t("Prozess-CO₂", "Process CO₂"), f"{zahl(proz, 1)} Mt/a", t(f"{zahl(cao * 44 / 56, 2)} t je t Klinker",
                                                                                f"{cao * 44 / 56:.2f} t per t clinker"), delta_color="off")
        st.caption(t("Molmassen: CaCO₃ 100, CaO 56, CO₂ 44 g/mol.", "Molar masses: CaCO₃ 100, CaO 56, CO₂ 44 g/mol."))
    with c2:
        st.subheader(t("Stahl: Wasserstoff statt Koks", "Steel: hydrogen instead of coke"))
        st.latex(r"\mathrm{Fe_2O_3 + 3\,H_2 \rightarrow 2\,Fe + 3\,H_2O}")
        st.markdown(t("Bei der **Direktreduktion** entzieht Wasserstoff dem Eisenerz den Sauerstoff – es entsteht Wasser statt "
                      "CO₂ (z. B. HYBRIT in Schweden). Der Eisenschwamm wird im Elektrolichtbogenofen zu Stahl.",
                      "In **direct reduction** hydrogen removes the oxygen from the iron ore – water forms instead of CO₂ "
                      "(e.g. HYBRIT in Sweden). The sponge iron is turned into steel in an electric arc furnace."))
        stahl = st.slider(t("Stahl (Mio. t/a)", "Steel (million t/a)"), 1.0, 40.0, 10.0, 0.5, key="sk_st")
        kwh_kg = st.slider(t("Elektrolyse (kWh je kg H₂)", "Electrolysis (kWh per kg H₂)"), 45.0, 65.0, 55.0, 0.5, key="sk_el")
        h2_t = 3 * 2.016 / (2 * 55.85)                                      # t H2 je t Fe (stöchiometrisch)
        m = st.columns(2)
        m[0].metric(t("H₂ (stöchiometrisch)", "H₂ (stoichiometric)"), f"{zahl(h2_t * 1000)} kg/t",
                    t(f"{zahl(stahl * h2_t, 2)} Mio. t/a", f"{stahl * h2_t:.2f} million t/a"), delta_color="off")
        m[1].metric(t("Strom für Elektrolyse", "Power for electrolysis"), f"{zahl(stahl * h2_t * kwh_kg)} TWh/a")
        st.caption(t("Theoretisches Minimum – real braucht man mehr H₂ (Überschuss) und zusätzlich Strom für Aufheizen und "
                     "Lichtbogenofen.",
                     "Theoretical minimum – in reality more H₂ (excess) and additional power for heating and the arc furnace are needed."))

# ==============================================================================================
# 5  Power-to-X
# ==============================================================================================
with tabs[4]:
    st.subheader(t("Wasserstoff: Was kostet ein Kilogramm?", "Hydrogen: what does a kilogram cost?"))
    st.latex(r"\text{LCOH} = \frac{I \cdot \text{ANF} + c_\text{fix}}{\text{VLS} / e_\text{el}} + p_\text{Strom} \cdot e_\text{el}")
    c1, c2 = st.columns([1, 1.8])
    with c1:
        capex = st.slider(t("Elektrolyseur (€/kW)", "Electrolyser (€/kW)"), 300, 3000, 1500, 50, key="sk_capex")
        vls = st.slider(t("Volllaststunden (h/a)", "Full-load hours (h/a)"), 500, 8000, 4000, 100, key="sk_vls")
        p_str = st.slider(t("Strompreis (€/MWh)", "Power price (€/MWh)"), 0, 150, 40, 5, key="sk_pstr")
        e_el = st.slider(t("Verbrauch (kWh/kg H₂)", "Consumption (kWh/kg H₂)"), 45.0, 65.0, 55.0, 0.5, key="sk_eel")
        zins = st.slider(t("Zins (%)", "Interest (%)"), 0.0, 12.0, 7.0, 0.5, key="sk_zins") / 100
    a = anf(zins, 20)
    fix = 0.03 * capex

    def lcoh(h, p):
        return (capex * a + fix) / (h / e_el) + p / 1000 * e_el

    with c2:
        hh = np.linspace(500, 8000, 120)
        fig = go.Figure()
        for p, d in [(20, "dot"), (p_str, "solid"), (80, "dash")]:
            fig.add_scatter(x=hh, y=lcoh(hh, p), name=t(f"Strom {p} €/MWh", f"power {p} €/MWh"),
                            line=dict(width=3 if p == p_str else 1.5, dash=d))
        fig.add_scatter(x=[vls], y=[lcoh(vls, p_str)], mode="markers", marker=dict(size=13, color="#c0392b"), showlegend=False)
        layout(fig, 380, xaxis_title=t("Volllaststunden Elektrolyse (h/a)", "Electrolyser full-load hours (h/a)"),
               yaxis=dict(title="€/kg H₂", range=[0, 15]), title=t("Wasserstoffgestehungskosten", "Levelised cost of hydrogen"))
        st.plotly_chart(fig, width="stretch")
    m = st.columns(3)
    m[0].metric("LCOH", f"{zahl(lcoh(vls, p_str), 2)} €/kg")
    m[1].metric(t("davon Kapital & Fix", "of which capital & fixed"), f"{zahl((capex * a + fix) / (vls / e_el), 2)} €/kg")
    m[2].metric(t("davon Strom", "of which power"), f"{zahl(p_str / 1000 * e_el, 2)} €/kg")
    st.info(t("Wenige Volllaststunden machen Wasserstoff teuer – nur mit billigem Strom **und** hoher Auslastung wird er "
              "günstig. Deshalb sind Standorte mit PV **und** Wind (Hybrid) oder viel Wasserkraft und Geothermie am besten "
              "(Fasihi & Breyer 2020).",
              "Few full-load hours make hydrogen expensive – only cheap power **and** high utilisation make it affordable. "
              "That is why sites with PV **and** wind (hybrid) or lots of hydro and geothermal are best (Fasihi & Breyer 2020)."))
    st.caption(t("Annahmen: Lebensdauer 20 Jahre, Fixkosten 3 % der Investition pro Jahr.",
                 "Assumptions: lifetime 20 years, fixed cost 3 % of investment per year."))
    st.subheader(t("„Farbenlehre“ des Wasserstoffs", "The “colours” of hydrogen"))
    st.dataframe(pd.DataFrame({
        t("Farbe", "Colour"): ["🟢 " + t("grün", "green"), "⚪ " + t("grau", "grey"), "🔵 " + t("blau", "blue"),
                               "🟣 " + t("pink", "pink"), "🩵 " + t("türkis", "turquoise")],
        t("Herstellung", "Production"): [t("Elektrolyse mit erneuerbarem Strom", "electrolysis with renewable power"),
                                          t("Dampfreformierung von Erdgas, CO₂ in die Luft", "steam reforming of natural gas, CO₂ emitted"),
                                          t("wie grau, CO₂ wird abgeschieden und gespeichert (CCS)", "like grey, CO₂ captured and stored (CCS)"),
                                          t("Elektrolyse mit Atomstrom", "electrolysis with nuclear power"),
                                          t("Methanpyrolyse, fester Kohlenstoff entsteht", "methane pyrolysis, solid carbon forms")]}),
        hide_index=True, width="stretch")
    st.markdown(t(
        "**Wo Elektrifizierung nicht geht:** Stahl (Reduktionsmittel), Chemie (Ammoniak, Methanol, Kunststoffe), Schiff- und "
        "Luftfahrt, saisonale Speicherung. Dort helfen Wasserstoff und daraus erzeugte Stoffe (Power-to-X) mit Kohlenstoff aus "
        "Biomasse, Recycling oder der Luft – ein **Kreislauf** statt der Einbahnstraße fossiler Brennstoffe.",
        "**Where electrification is not possible:** steel (reducing agent), chemicals (ammonia, methanol, plastics), shipping and "
        "aviation, seasonal storage. There hydrogen and its derivatives (power-to-X) help, with carbon from biomass, recycling "
        "or the air – a **cycle** instead of the one-way street of fossil fuels."))

# ==============================================================================================
# 6  Quiz
# ==============================================================================================
with tabs[5]:
    st.page_link("seiten/quiz.py", label=t("Zum Live-Quiz und allen Fragen", "To the live quiz and all questions"), icon="🎯")
    selbsttest(["sektoren"], key="sk_quiz")

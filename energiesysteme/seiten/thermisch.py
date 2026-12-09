"""Abschnitt Thermische Kraftwerke: fossile und nukleare Stromerzeugung (Kap. 4)."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from kurs import de, t
from quiz import selbsttest
from schemata import dampfkraftwerk, gasturbine, legende, zeige as schema


def layout(fig, hoehe=400, **kw):
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=40, b=10),
                      legend=dict(orientation="h", y=-0.2), **kw)
    return fig


def zahl(x, nk=0):
    s = f"{x:,.{nk}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if de() else s


def sankey(knoten, fluesse, farben, hoehe=330, titel=None):
    """fluesse: Liste (von, nach, wert, farbe)."""
    fig = go.Figure(go.Sankey(
        arrangement="snap", valueformat=".1f", valuesuffix=" %",
        node=dict(label=knoten, color=farben, pad=18, thickness=16),
        link=dict(source=[f[0] for f in fluesse], target=[f[1] for f in fluesse], value=[f[2] for f in fluesse],
                  color=[f[3] for f in fluesse])))
    return layout(fig, hoehe, title=titel)


STROM, WAERME, VERLUST, BRENN = "rgba(52,152,219,0.55)", "rgba(230,126,34,0.5)", "rgba(149,165,166,0.45)", "rgba(44,62,80,0.35)"

st.title(t("🏭 Thermische Kraftwerke", "🏭 Thermal power plants"))
st.markdown(t(
    "Wie aus Kohle, Gas, Öl und Uran Strom und Wärme werden – und warum dabei so viel Wärme übrig bleibt. "
    "Grundlage sind die Hauptsätze der Thermodynamik und die Carnot-Grenze (siehe **Grundlagen**).",
    "How coal, gas, oil and uranium become electricity and heat – and why so much heat is left over. "
    "The basis are the laws of thermodynamics and the Carnot limit (see **Fundamentals**)."))

tabs = st.tabs([t("🗺️ Überblick", "🗺️ Overview"), t("💨 Dampfkraftwerk", "💨 Steam power plant"),
                t("🔥 Gasturbine & GuD", "🔥 Gas turbine & CCGT"), t("♨️ Kraft-Wärme-Kopplung", "♨️ Combined heat & power"),
                t("⛏️ Brennstoff & CO₂", "⛏️ Fuel & CO₂"), t("⚛️ Kernenergie", "⚛️ Nuclear"), t("🎯 Quiz", "🎯 Quiz")])

# ==============================================================================================
# 1  Überblick
# ==============================================================================================
with tabs[0]:
    st.subheader(t("Landkarte der Energieumwandlung: vom Brennstoff zum Produkt",
                   "Map of energy conversion: from fuel to product"))
    LK = pd.DataFrame({
        t("Umwandlung", "Conversion"): [t("Dampfturbine (Clausius-Rankine)", "Steam turbine (Rankine)"),
                                        t("Gasturbine (Joule/Brayton)", "Gas turbine (Brayton)"),
                                        t("GuD-Kraftwerk", "Combined cycle (CCGT)"), t("Heizkessel", "Boiler"),
                                        t("Raffinerie", "Refinery"), t("Reaktor + Dampfturbine", "Reactor + steam turbine")],
        t("Brennstoff", "Fuel"): [t("Kohle, Erdgas, Öl", "coal, gas, oil"), t("Erdgas, Öl", "gas, oil"),
                                  t("Erdgas, Öl", "gas, oil"), t("Erdgas, Öl", "gas, oil"), t("Öl", "oil"), "Uran" if de() else "uranium"],
        t("Produkt", "Product"): [t("Strom, Wärme", "power, heat"), t("Strom, Wärme", "power, heat"), t("Strom, Wärme", "power, heat"),
                                  t("Wärme", "heat"), t("Kraft-/Brennstoffe", "fuels"), t("Strom", "power")],
        "lo": [33, 35, 50, np.nan, np.nan, 33], "hi": [45, 42, 63, np.nan, np.nan, 33]})
    c1, c2 = st.columns([1.3, 1])
    with c1:
        zeige = LK.drop(columns=["lo", "hi"]).assign(**{t("η real", "η real"): [
            "–" if a != a else f"{a:.0f}–{b:.0f} %" if a != b else f"≈ {a:.0f} %" for a, b in zip(LK["lo"], LK["hi"])]})
        st.dataframe(zeige, hide_index=True, width="stretch")
        st.caption(t("Wirkungsgrade laut Vorlesungsfolien (bezogen auf den Heizwert).",
                     "Efficiencies per lecture slides (based on the lower heating value)."))
    with c2:
        kw_ = LK.dropna()
        fig = go.Figure()
        fig.add_bar(y=kw_.iloc[:, 0], x=kw_["hi"] - kw_["lo"] + 0.6, base=kw_["lo"] - 0.3, orientation="h",
                    marker_color=["#4d4d4d", "#f5b041", "#e67e22", "#c0392b"],
                    text=[f"{a:.0f}–{b:.0f} %" if a != b else f"{a:.0f} %" for a, b in zip(kw_["lo"], kw_["hi"])],
                    textposition="outside", cliponaxis=False)
        layout(fig, 300, xaxis=dict(range=[0, 80], title=t("elektrischer Wirkungsgrad (%)", "electrical efficiency (%)")),
               yaxis=dict(autorange="reversed"), showlegend=False)
        st.plotly_chart(fig, width="stretch")
    st.markdown(t(
        "**Gemeinsames Prinzip:** Brennstoff (oder Kernspaltung) liefert Wärme → ein Arbeitsmedium (Wasserdampf oder Gas) "
        "treibt eine Turbine → Generator → Strom. Nach dem 2. Hauptsatz muss ein großer Teil der Wärme an eine kalte Senke "
        "abgegeben werden (Kühlturm, Fluss) – oder er wird als Fern- oder Prozesswärme genutzt (KWK).",
        "**Common principle:** fuel (or nuclear fission) supplies heat → a working fluid (steam or gas) drives a turbine → "
        "generator → electricity. By the 2nd law a large part of the heat has to be rejected to a cold sink (cooling tower, "
        "river) – or it is used as district or process heat (CHP)."))

# ==============================================================================================
# 2  Dampfkraftwerk
# ==============================================================================================
# Sättigungslinie von Wasser (T in °C, s' und s'' in kJ/(kg K)), Wasserdampftafel gerundet
SAT = np.array([[0.01, 0.000, 9.155], [20, 0.2965, 8.666], [50, 0.7038, 8.075], [100, 1.3072, 7.3541],
                [150, 1.8418, 6.8371], [200, 2.3309, 6.4302], [250, 2.7935, 6.0721], [300, 3.2552, 5.7059],
                [350, 3.7783, 5.2177], [373.9, 4.407, 4.407]])


def s_fl(tc):
    return np.interp(tc, SAT[:, 0], SAT[:, 1])


def s_dampf(tc):
    return np.interp(tc, SAT[:, 0], SAT[:, 2])


with tabs[1]:
    st.subheader(t("So ist ein Kohlekraftwerk aufgebaut", "How a coal power plant works"))
    schema(dampfkraftwerk("kohle"))
    legende()
    st.subheader(t("Der Kreisprozess dahinter: Clausius-Rankine", "The cycle behind it: Rankine"))
    c1, c2 = st.columns([1, 1.6])
    with c1:
        st.markdown(t(
            "1. **Pumpe:** Speisewasser wird auf hohen Druck gebracht – als Flüssigkeit kostet das wenig Arbeit.\n"
            "2. **Kessel:** Bei konstantem Druck wird das Wasser erhitzt und verdampft (Wärmezufuhr Q_zu).\n"
            "3. **Turbine:** Der Dampf entspannt sich und leistet Arbeit – Temperatur und Druck sinken.\n"
            "4. **Kondensator:** Der Dampf kondensiert bei niedrigem Druck, Wärme geht an die Kühlung (Q_ab).",
            "1. **Pump:** feed water is brought to high pressure – as a liquid this costs little work.\n"
            "2. **Boiler:** at constant pressure the water is heated and evaporated (heat input Q_in).\n"
            "3. **Turbine:** the steam expands and does work – temperature and pressure drop.\n"
            "4. **Condenser:** the steam condenses at low pressure, heat goes to the cooling (Q_out)."))
        tv = st.slider(t("Verdampfungstemperatur (°C)", "Evaporation temperature (°C)"), 120, 370, 300, 5, key="th_tv")
        tk = st.slider(t("Kondensationstemperatur (°C)", "Condensing temperature (°C)"), 20, 100, 35, 1, key="th_tk")
    # idealer Kreisprozess mit Sattdampf: Flächen im T-s-Diagramm
    tt = np.linspace(tk, tv, 120)
    ss = s_fl(tt)
    q_fl = np.trapezoid(tt + 273.15, ss)                              # Erwärmen der Flüssigkeit
    q_vd = (tv + 273.15) * (s_dampf(tv) - s_fl(tv))                    # Verdampfen
    q_zu = q_fl + q_vd
    q_ab = (tk + 273.15) * (s_dampf(tv) - s_fl(tk))
    eta_r = 1 - q_ab / q_zu
    eta_c = 1 - (tk + 273.15) / (tv + 273.15)
    x_aus = (s_dampf(tv) - s_fl(tk)) / (s_dampf(tk) - s_fl(tk))
    with c2:
        dome_s = np.r_[SAT[:, 1], SAT[::-1, 2]]
        dome_t = np.r_[SAT[:, 0], SAT[::-1, 0]]
        fig = go.Figure()
        fig.add_scatter(x=dome_s, y=dome_t, name=t("Sättigungslinie", "Saturation line"), line=dict(color="grey", dash="dot"))
        zs = np.r_[s_fl(tk), ss, s_dampf(tv), s_dampf(tv), s_fl(tk)]
        zt = np.r_[tk, tt, tv, tk, tk]
        fig.add_scatter(x=zs, y=zt, fill="toself", fillcolor="rgba(52,152,219,0.25)", name=t("Nutzarbeit (Fläche)", "Net work (area)"),
                        line=dict(color="#2c6fbb", width=3))
        fig.add_scatter(x=[s_fl(tk), s_dampf(tv), s_dampf(tv), s_fl(tk)], y=[0, 0, tk, tk], fill="toself",
                        fillcolor="rgba(149,165,166,0.25)", line=dict(width=0), name=t("Abwärme (Fläche)", "Waste heat (area)"))
        for s_, t_, n in [(s_fl(tk), tk, "1"), (s_fl(tk) + 0.02, tk + 3, "2"), (s_dampf(tv), tv, "3"), (s_dampf(tv), tk, "4")]:
            fig.add_annotation(x=s_, y=t_, text=f"<b>{n}</b>", showarrow=False, yshift=10, xshift=-8)
        layout(fig, 420, xaxis_title=t("Entropie s (kJ/(kg·K))", "Entropy s (kJ/(kg·K))"), yaxis_title="T (°C)",
               title=t("T-s-Diagramm (idealer Prozess mit Sattdampf)", "T-s diagram (ideal cycle with saturated steam)"))
        st.plotly_chart(fig, width="stretch")
    m = st.columns(4)
    m[0].metric(t("η Rankine (ideal)", "η Rankine (ideal)"), f"{zahl(eta_r * 100, 1)} %")
    m[1].metric(t("η Carnot (gleiche T)", "η Carnot (same T)"), f"{zahl(eta_c * 100, 1)} %")
    m[2].metric(t("Dampfgehalt am Turbinenaustritt", "Steam quality at turbine exit"), f"{zahl(x_aus * 100, 0)} %",
                t("zu nass – Tropfenschlag!", "too wet – droplet erosion!") if x_aus < 0.88 else None, delta_color="inverse")
    m[3].metric(t("η real (Kohlekraftwerk)", "η real (coal plant)"), "33–45 %")
    st.caption(t("Die Fläche im Kreisprozess ist die Nutzarbeit, die graue Fläche darunter die Abwärme. Der Rankine-Prozess "
                 "bleibt unter Carnot, weil die Wärme beim Vorwärmen auf niedriger Temperatur zugeführt wird. Reale Anlagen "
                 "überhitzen den Dampf (bis ca. 600 °C) und überhitzen zwischen – das hebt den Wirkungsgrad und hält den Dampf "
                 "in der Turbine trocken.",
                 "The area enclosed by the cycle is the net work, the grey area below it the waste heat. The Rankine cycle stays "
                 "below Carnot because heat is added at low temperature during preheating. Real plants superheat the steam "
                 "(up to about 600 °C) and reheat it – this raises efficiency and keeps the steam in the turbine dry."))

    st.subheader(t("Energieflüsse eines Kohlekraftwerks", "Energy flows of a coal power plant"))
    c1, c2 = st.columns([1, 2])
    with c1:
        p_el = st.number_input(t("elektrische Leistung netto (MW)", "net electrical power (MW)"), 50, 2000, 800, 50, key="th_pel")
        eta_k = st.slider(t("Nettowirkungsgrad (%)", "Net efficiency (%)"), 30, 47, 42, key="th_eta") / 100
        dT = st.slider(t("Erwärmung Kühlwasser (K)", "Cooling water temperature rise (K)"), 5, 15, 10, key="th_dt")
        ev = 0.07                                                                         # Eigenbedarf
        kessel = 0.08                                                                     # Kessel- und Abgasverluste
        q_br = p_el / eta_k
        q_kond = q_br - p_el / (1 - ev) - kessel * q_br
        st.metric(t("Brennstoffleistung", "Fuel input"), f"{zahl(q_br)} MW")
        st.metric(t("Abwärme an Kühlung", "Heat to cooling"), f"{zahl(q_kond)} MW")
        st.metric(t("Kühlwasser (Durchlaufkühlung)", "Cooling water (once-through)"), f"{zahl(q_kond * 1e3 / (4.18 * dT), 0)} kg/s",
                  help=t("ṁ = Q / (c_p · ΔT) mit c_p = 4,18 kJ/(kg·K).", "ṁ = Q / (c_p · ΔT) with c_p = 4.18 kJ/(kg·K)."))
    with c2:
        p = 100 / q_br
        brutto = p_el / (1 - ev)
        fig = sankey([t("Brennstoff", "Fuel"), t("Kessel", "Boiler"), t("Turbine + Generator", "Turbine + generator"),
                      t("Strom ins Netz", "Power to grid"), t("Eigenbedarf", "Own use"), t("Kondensator / Kühlturm", "Condenser / cooling tower"),
                      t("Abgas & Kesselverluste", "Flue gas & boiler losses")],
                     [(0, 1, 100, BRENN), (1, 2, 100 - kessel * 100, BRENN), (1, 6, kessel * 100, VERLUST),
                      (2, 3, p_el * p, STROM), (2, 4, (brutto - p_el) * p, STROM), (2, 5, q_kond * p, VERLUST)],
                     ["#2c3e50", "#7b4a1e", "#34495e", "#3498db", "#85c1e9", "#95a5a6", "#bdc3c7"],
                     titel=t("Energieflüsse in % der Brennstoffleistung (vereinfacht)", "Energy flows in % of fuel input (simplified)"))
        st.plotly_chart(fig, width="stretch")
    st.caption(t("Annahmen: Kessel- und Abgasverluste 8 %, Eigenbedarf 7 % der Bruttoleistung.",
                 "Assumptions: boiler and flue-gas losses 8 %, own use 7 % of gross output."))

# ==============================================================================================
# 3  Gasturbine & GuD
# ==============================================================================================
with tabs[2]:
    bild = st.segmented_control(t("Anlage", "Plant"), [t("Gasturbine", "Gas turbine"), t("GuD-Kraftwerk", "Combined cycle")],
                                default=t("GuD-Kraftwerk", "Combined cycle"), key="th_bild_gt") or t("GuD-Kraftwerk", "Combined cycle")
    schema(gasturbine(gud=bild == t("GuD-Kraftwerk", "Combined cycle")))
    legende()
    c1, c2 = st.columns(2)
    with c1:
        st.subheader(t("Gasturbine (Joule-/Brayton-Prozess)", "Gas turbine (Brayton cycle)"))
        st.markdown(t(
            "1. **Verdichter** komprimiert Luft (angetrieben von der Turbine selbst).\n"
            "2. **Brennkammer:** Erdgas verbrennt bei konstantem Druck, die Temperatur steigt stark (bis ca. 1.500 °C).\n"
            "3. **Turbine:** Das heiße Gas entspannt sich und leistet Arbeit für Verdichter und Generator.\n"
            "4. **Abgas** verlässt die Turbine mit immer noch 450–650 °C.",
            "1. **Compressor** compresses air (driven by the turbine itself).\n"
            "2. **Combustor:** natural gas burns at constant pressure, temperature rises strongly (up to about 1,500 °C).\n"
            "3. **Turbine:** the hot gas expands and does work for compressor and generator.\n"
            "4. **Exhaust** leaves the turbine at still 450–650 °C."))
        pi = st.slider(t("Druckverhältnis Verdichter Π", "Compressor pressure ratio Π"), 2, 40, 18, key="th_pi")
        eta_b = 1 - pi ** (-(1.4 - 1) / 1.4)
        st.latex(r"\eta_\text{Brayton,ideal} = 1 - \Pi^{-\frac{\kappa-1}{\kappa}}"
                 + rf" = {eta_b * 100:.1f}\,\%".replace(".", "{,}" if de() else "."))
        pis = np.arange(2, 41)
        fig = go.Figure(go.Scatter(x=pis, y=(1 - pis ** (-0.4 / 1.4)) * 100, line=dict(color="#f5b041", width=3)))
        fig.add_scatter(x=[pi], y=[eta_b * 100], mode="markers", marker=dict(size=12, color="#c0392b"))
        layout(fig, 260, xaxis_title="Π", yaxis_title="η (%)", showlegend=False)
        st.plotly_chart(fig, width="stretch")
        st.caption(t("Ideal mit Luft (κ = 1,4). Real 35–42 %: Verluste in Verdichter und Turbine, begrenzte "
                     "Turbineneintrittstemperatur – Nickel-Superlegierungen schmelzen bei ca. 1.300 °C und brauchen "
                     "Filmkühlung und Wärmedämmschichten.",
                     "Ideal with air (κ = 1.4). Real 35–42 %: losses in compressor and turbine, limited turbine inlet "
                     "temperature – nickel superalloys melt at about 1,300 °C and need film cooling and thermal barrier coatings."))
    with c2:
        st.subheader(t("GuD: Gas- und Dampfturbine kombiniert", "CCGT: gas and steam turbine combined"))
        st.markdown(t("Die heißen Abgase der Gasturbine erzeugen in einem **Abhitzekessel** Dampf für eine Dampfturbine. "
                      "Was die Gasturbine nicht nutzt, nutzt der Dampfprozess teilweise:",
                      "The hot gas-turbine exhaust raises steam in a **heat recovery steam generator** for a steam turbine. "
                      "What the gas turbine does not use, the steam cycle partly does:"))
        st.latex(r"\eta_\text{GuD} = \eta_\text{GT} + \eta_\text{DT}\,(1 - \eta_\text{GT})")
        modus = st.segmented_control(t("Rechnen mit", "Compute with"), [t("realen Wirkungsgraden", "real efficiencies"),
                                                                       t("Carnot-Temperaturen", "Carnot temperatures")],
                                     default=t("realen Wirkungsgraden", "real efficiencies"), key="th_gud_mod")
        if modus == t("Carnot-Temperaturen", "Carnot temperatures"):
            t1 = st.slider(t("Turbineneintritt (K)", "Turbine inlet (K)"), 1000, 2000, 1600, 50, key="th_t1")
            t2 = st.slider(t("Abgas / Dampfprozess oben (K)", "Exhaust / steam cycle top (K)"), 500, 1000, 800, 25, key="th_t2")
            t3 = st.slider(t("Kühlung (K)", "Cooling (K)"), 280, 330, 300, 5, key="th_t3")
            e_gt, e_dt = 1 - t2 / t1, 1 - t3 / t2
        else:
            e_gt = st.slider(t("η Gasturbine (%)", "η gas turbine (%)"), 25, 45, 38, key="th_egt") / 100
            e_dt = st.slider(t("η Dampfprozess (bezogen auf Abwärme der GT, %)", "η steam cycle (of GT exhaust heat, %)"),
                             20, 45, 35, key="th_edt") / 100
        e_gud = e_gt + e_dt * (1 - e_gt)
        m = st.columns(3)
        m[0].metric("η GT", f"{zahl(e_gt * 100, 1)} %")
        m[1].metric("η DT", f"{zahl(e_dt * 100, 1)} %")
        m[2].metric("η GuD", f"{zahl(e_gud * 100, 1)} %")
        fig = sankey([t("Erdgas", "Gas"), t("Gasturbine", "Gas turbine"), t("Abhitzekessel", "HRSG"), t("Dampfturbine", "Steam turbine"),
                      t("Strom", "Power"), t("Kondensator", "Condenser"), t("Kamin", "Stack")],
                     [(0, 1, 100, BRENN), (1, 4, e_gt * 100, STROM), (1, 2, (1 - e_gt) * 100, WAERME),
                      (2, 3, (1 - e_gt) * 100 * 0.9, WAERME), (2, 6, (1 - e_gt) * 100 * 0.1, VERLUST),
                      (3, 4, e_dt * (1 - e_gt) * 100, STROM), (3, 5, max(0.01, (1 - e_gt) * 100 * 0.9 - e_dt * (1 - e_gt) * 100), VERLUST)],
                     ["#2c3e50", "#f5b041", "#e67e22", "#7f8c8d", "#3498db", "#95a5a6", "#bdc3c7"], hoehe=280)
        st.plotly_chart(fig, width="stretch")
        st.caption(t("Real 50–63 % (Heizwert); Kaminverlust hier pauschal 10 % der GT-Abwärme. Umrechnung: "
                     "Wirkungsgrad auf Brennwert ≈ 0,9 × Wirkungsgrad auf Heizwert.",
                     "Real 50–63 % (LHV); stack loss here 10 % of GT exhaust heat. Conversion: efficiency on HHV ≈ "
                     "0.9 × efficiency on LHV."))
    with st.expander(t("📝 Aufgabe aus der Vorlesung", "📝 Task from the lecture")):
        st.markdown(t(
            "- Wie funktioniert eine Gasturbine, was unterscheidet sie von einer Dampfturbine?\n"
            "- Was ist ein kombinierter Zyklus, welche Effizienzgewinne sind möglich?\n"
            "- Welche Turbinen könnten mit Wasserstoff betrieben werden – und wie?",
            "- How does a gas turbine work, how does it differ from a steam turbine?\n"
            "- What is a combined cycle, which efficiency gains are possible?\n"
            "- Which turbines could run on hydrogen – and how?"))

# ==============================================================================================
# 4  KWK
# ==============================================================================================
with tabs[3]:
    st.subheader(t("Kraft-Wärme-Kopplung: Abwärme nutzen statt wegkühlen", "Combined heat and power: use waste heat instead of cooling it away"))
    st.markdown(t(
        "Ein KWK-Kraftwerk (Heizkraftwerk, BHKW) erzeugt Strom **und** nutzt die Abwärme als Fern- oder Prozesswärme. "
        "Der elektrische Wirkungsgrad sinkt etwas (höhere Kondensationstemperatur), dafür steigt die **Brennstoffausnutzung** "
        "stark. Verglichen wird mit **getrennter Erzeugung** in Kraftwerk und Heizkessel:",
        "A CHP plant (cogeneration plant, CHP unit) generates power **and** uses the waste heat as district or process heat. "
        "The electrical efficiency drops slightly (higher condensing temperature), but the **fuel utilisation** rises strongly. "
        "The comparison is **separate generation** in a power plant and a boiler:"))
    schema(dampfkraftwerk("kohle", "fernwaerme"))
    st.caption(t("Statt im Kühlturm wird die Kondensationswärme im Heizkondensator an das Fernwärmenetz abgegeben. "
                 "Dafür kondensiert der Dampf bei höherer Temperatur (≈ 100 °C statt 35 °C) – etwas weniger Strom, "
                 "aber viel mehr genutzte Energie.",
                 "Instead of the cooling tower, the condensation heat goes to the district heating network via the heating "
                 "condenser. The steam therefore condenses at a higher temperature (≈ 100 °C instead of 35 °C) – slightly "
                 "less power, but much more energy used."))
    st.latex(r"\omega = \eta_\text{el} + \eta_\text{th} \qquad "
             r"\text{PEE} = 1 - \frac{1}{\dfrac{\eta_\text{th}}{\eta_\text{th,ref}} + \dfrac{\eta_\text{el}}{\eta_\text{el,ref}}}")
    c1, c2 = st.columns([1, 1.6])
    with c1:
        e_el = st.slider(t("η elektrisch KWK (%)", "η electrical CHP (%)"), 20, 55, 38, key="th_kel") / 100
        e_th = st.slider(t("η thermisch KWK (%)", "η thermal CHP (%)"), 20, 60, 47, key="th_kth") / 100
        r_el = st.slider(t("Referenz Kraftwerk η_el,ref (%)", "Reference power plant η_el,ref (%)"), 35, 60, 50, key="th_rel") / 100
        r_th = st.slider(t("Referenz Heizkessel η_th,ref (%)", "Reference boiler η_th,ref (%)"), 80, 100, 90, key="th_rth") / 100
        if e_el + e_th > 1:
            st.warning(t("η_el + η_th > 100 % – physikalisch nur mit Brennwertnutzung bezogen auf den Heizwert möglich.",
                         "η_el + η_th > 100 % – only possible with condensing use relative to the LHV."))
    getrennt = e_el / r_el + e_th / r_th                              # Brennstoff für gleiche Produkte, getrennt (je 1 Einheit KWK-Brennstoff)
    pee = 1 - 1 / getrennt
    with c2:
        m = st.columns(3)
        m[0].metric(t("Brennstoffausnutzung ω", "Fuel utilisation ω"), f"{zahl((e_el + e_th) * 100, 0)} %")
        m[1].metric(t("Primärenergieeinsparung", "Primary energy saving"), f"{zahl(pee * 100, 1)} %")
        m[2].metric(t("Stromkennzahl σ", "Power-to-heat ratio σ"), zahl(e_el / e_th, 2))
        fig = go.Figure()
        fig.add_bar(x=[t("KWK", "CHP")], y=[100], name=t("Brennstoff KWK", "Fuel CHP"), marker_color="#2c3e50")
        fig.add_bar(x=[t("getrennt", "separate")], y=[e_el / r_el * 100], name=t("Brennstoff Kraftwerk", "Fuel power plant"),
                    marker_color="#7f8c8d")
        fig.add_bar(x=[t("getrennt", "separate")], y=[e_th / r_th * 100], name=t("Brennstoff Heizkessel", "Fuel boiler"),
                    marker_color="#e67e22")
        layout(fig, 330, barmode="stack", yaxis_title=t("Brennstoffeinsatz (KWK = 100)", "Fuel input (CHP = 100)"),
               title=t(f"Gleiche Mengen Strom ({e_el * 100:.0f}) und Wärme ({e_th * 100:.0f})",
                       f"Same amounts of power ({e_el * 100:.0f}) and heat ({e_th * 100:.0f})"))
        st.plotly_chart(fig, width="stretch")
    st.caption(t("Formel für die Primärenergieeinsparung nach EU-Energieeffizienzrichtlinie (vereinfacht, ohne Korrekturfaktoren). "
                 "Hocheffiziente KWK: PEE ≥ 10 %.",
                 "Primary energy saving formula after the EU Energy Efficiency Directive (simplified, without correction factors). "
                 "High-efficiency CHP: PES ≥ 10 %."))

# ==============================================================================================
# 5  Brennstoff & CO2
# ==============================================================================================
with tabs[4]:
    st.subheader(t("Wie viel Brennstoff und CO₂ steckt in einer Kilowattstunde Strom?",
                   "How much fuel and CO₂ is in a kilowatt-hour of electricity?"))
    st.latex(r"b = \frac{1}{\eta} \qquad e_\text{el} = \frac{e_\text{Br}}{\eta}")
    KW = pd.DataFrame({"n": [t("Braunkohle", "Lignite"), t("Steinkohle", "Hard coal"), t("GuD (Erdgas)", "CCGT (gas)"),
                             t("Gasturbine", "Gas turbine"), t("Ölkraftwerk", "Oil plant")],
                       "eta": [0.40, 0.45, 0.58, 0.38, 0.35], "ef": [0.40, 0.34, 0.20, 0.20, 0.28],
                       "hu": [5.35, 8.83, 10.0, 10.0, 11.86], "einheit": ["kg", "kg", "m³", "m³", "kg"],
                       "farbe": ["#7b4a1e", "#4d4d4d", "#e67e22", "#f5b041", "#8e44ad"]})
    with st.expander(t("✏️ Annahmen bearbeiten", "✏️ Edit assumptions")):
        KW = st.data_editor(KW, hide_index=True, width="stretch", key="th_kw", disabled=["n", "einheit", "farbe"],
                            column_config={"n": t("Kraftwerk", "Plant"), "eta": "η", "ef": t("CO₂ (kg/kWh_th)", "CO₂ (kg/kWh_th)"),
                                           "hu": t("Heizwert (kWh/Einheit)", "LHV (kWh/unit)"), "einheit": t("Einheit", "Unit"),
                                           "farbe": None})
    KW["g"] = KW["ef"] / KW["eta"] * 1000
    KW["b"] = 1 / KW["eta"]
    c1, c2 = st.columns(2)
    with c1:
        fig = go.Figure(go.Bar(x=KW["n"], y=KW["g"], marker_color=KW["farbe"], text=[f"{zahl(v)} g" for v in KW["g"]],
                               textposition="outside", cliponaxis=False))
        layout(fig, 340, yaxis=dict(title="g CO₂ / kWh_el", range=[0, KW["g"].max() * 1.2]),
               title=t("CO₂ je kWh Strom", "CO₂ per kWh of electricity"))
        st.plotly_chart(fig, width="stretch")
    with c2:
        fig = go.Figure(go.Bar(x=KW["n"], y=KW["b"], marker_color=KW["farbe"], text=[f"{zahl(v, 2)} kWh" for v in KW["b"]],
                               textposition="outside", cliponaxis=False))
        layout(fig, 340, yaxis=dict(title="kWh_th / kWh_el", range=[0, KW["b"].max() * 1.2]),
               title=t("Brennstoff je kWh Strom", "Fuel per kWh of electricity"))
        st.plotly_chart(fig, width="stretch")
    st.subheader(t("Rechner: Ein Kraftwerk ein Jahr lang", "Calculator: one power plant for one year"))
    c1, c2 = st.columns([1, 2])
    with c1:
        wahl = st.selectbox(t("Kraftwerk", "Plant"), list(KW["n"]), key="th_wahl")
        leist = st.number_input(t("Leistung (MW)", "Capacity (MW)"), 10, 3000, 1000, 50, key="th_leist")
        vls = st.slider(t("Volllaststunden (h/a)", "Full-load hours (h/a)"), 500, 8000, 6000, 100, key="th_vls")
    r = KW.set_index("n").loc[wahl]
    strom_gwh = leist * vls / 1000
    br_gwh = strom_gwh / r["eta"]
    menge = br_gwh * 1e6 / r["hu"]                                     # kg bzw. m³
    with c2:
        m = st.columns(4)
        m[0].metric(t("Strom", "Electricity"), f"{zahl(strom_gwh / 1000, 2)} TWh")
        m[1].metric(t("Brennstoffenergie", "Fuel energy"), f"{zahl(br_gwh / 1000, 2)} TWh")
        m[2].metric(t("Brennstoffmenge", "Fuel amount"),
                    f"{zahl(menge / 1e9, 2)} Mrd. m³" if r["einheit"] == "m³" else f"{zahl(menge / 1e9, 2)} Mio. t")
        m[3].metric("CO₂", f"{zahl(br_gwh * r['ef'] / 1000, 2)} Mt")
        st.caption(t(f"Das sind rund {zahl(menge / 365 / (1 if r['einheit'] == 'm³' else 1000))} "
                     f"{'m³' if r['einheit'] == 'm³' else 't'} Brennstoff pro Tag.",
                     f"That is about {zahl(menge / 365 / (1 if r['einheit'] == 'm³' else 1000))} "
                     f"{'m³' if r['einheit'] == 'm³' else 't'} of fuel per day."))

# ==============================================================================================
# 6  Kernenergie
# ==============================================================================================
with tabs[5]:
    st.subheader(t("Kernenergie: Energie aus der Bindungsenergie", "Nuclear power: energy from binding energy"))
    typ = st.segmented_control(t("Reaktortyp", "Reactor type"), ["DWR / PWR", "SWR / BWR"], default="DWR / PWR",
                               key="th_rtyp") or "DWR / PWR"
    schema(dampfkraftwerk("dwr" if typ.startswith("DWR") else "swr"))
    legende()
    c1, c2 = st.columns([1.2, 1])
    with c1:
        st.markdown(t(
            "Bei der Spaltung von U-235 entstehen zwei leichtere Kerne, deren Nukleonen **stärker gebunden** sind. Die "
            "Differenz – der **Massendefekt** – wird nach E = m·c² frei: etwa **200 MeV je Spaltung**. Die Wärme erzeugt "
            "Dampf für eine Dampfturbine (η ≈ 33 %, wegen niedriger Dampftemperatur von ca. 300 °C).\n\n"
            "- **Siedewasserreaktor (SWR):** Das Wasser verdampft im Reaktordruckbehälter, der Dampf geht direkt zur Turbine.\n"
            "- **Druckwasserreaktor (DWR):** Ein Primärkreis unter hohem Druck (ca. 155 bar) bleibt flüssig und gibt seine Wärme "
            "im Dampferzeuger an einen getrennten Sekundärkreis ab – die Turbine bleibt frei von Radioaktivität.",
            "Fission of U-235 produces two lighter nuclei whose nucleons are **more tightly bound**. The difference – the "
            "**mass defect** – is released according to E = m·c²: about **200 MeV per fission**. The heat raises steam for a "
            "steam turbine (η ≈ 33 %, due to the low steam temperature of about 300 °C).\n\n"
            "- **Boiling water reactor (BWR):** the water boils in the reactor vessel, the steam goes directly to the turbine.\n"
            "- **Pressurised water reactor (PWR):** a primary circuit at high pressure (about 155 bar) stays liquid and transfers "
            "its heat in the steam generator to a separate secondary circuit – the turbine stays free of radioactivity."))
    e_kg = 200e6 * 1.602e-19 * 6.022e23 / 0.235                       # J je kg U-235 (vollständig gespalten)
    with c2:
        m = st.columns(2)
        m[0].metric(t("1 kg U-235 vollständig gespalten", "1 kg U-235 fully fissioned"), f"{zahl(e_kg / 3.6e12, 1)} GWh_th")
        m[1].metric(t("1 kg Steinkohle", "1 kg hard coal"), "8,83 kWh_th" if de() else "8.83 kWh_th")
        st.metric(t("Verhältnis", "Ratio"), t(f"≈ {zahl(e_kg / 3.6e6 / 8.83 / 1e6, 1)} Millionen", f"≈ {e_kg / 3.6e6 / 8.83 / 1e6:.1f} million"))
    st.subheader(t("Brennstoffbedarf eines Kernkraftwerks", "Fuel demand of a nuclear plant"))
    c1, c2 = st.columns([1, 2])
    with c1:
        p_kkw = st.number_input(t("elektrische Leistung (MW)", "electrical capacity (MW)"), 100, 2000, 1300, 50, key="th_pkkw")
        eta_kkw = st.slider(t("Wirkungsgrad (%)", "Efficiency (%)"), 30, 38, 33, key="th_ekkw") / 100
        vls_kkw = st.slider(t("Volllaststunden (h/a)", "Full-load hours (h/a)"), 5000, 8500, 8000, 100, key="th_vkkw")
        abbrand = st.slider(t("Abbrand (GWd/t Schwermetall)", "Burn-up (GWd/t heavy metal)"), 30, 60, 45, key="th_abb")
    e_th_gwd = p_kkw / eta_kkw * vls_kkw / 24 / 1000
    with c2:
        m = st.columns(3)
        m[0].metric(t("Strom", "Electricity"), f"{zahl(p_kkw * vls_kkw / 1e6, 1)} TWh")
        m[1].metric(t("U-235 gespalten (rechnerisch)", "U-235 fissioned (calc.)"), f"{zahl(e_th_gwd * 24e6 / (e_kg / 3.6e9) / 1000, 1)} t")
        m[2].metric(t("Brennelemente (Schwermetall)", "Fuel (heavy metal)"), f"{zahl(e_th_gwd / abbrand, 0)} t/a")
        kohle_t = p_kkw * vls_kkw / 0.45 / 8.83 / 1000
        st.info(t(f"Ein Steinkohlekraftwerk gleicher Leistung (η = 45 %) bräuchte rund **{zahl(kohle_t / 1e6, 1)} Mio. t** "
                  "Kohle pro Jahr.",
                  f"A hard-coal plant of the same capacity (η = 45 %) would need about **{kohle_t / 1e6:.1f} million t** "
                  "of coal per year."))
    st.markdown(t("**Bewertung (Kapitel 1):** CO₂-arm und konstante Erzeugung – aber Unfallrisiko, ungelöste Endlagerung, "
                  "Proliferation und hohe Baukosten. Deutschland ist im April 2023 ausgestiegen.",
                  "**Assessment (chapter 1):** low-carbon and constant output – but accident risk, unresolved final disposal, "
                  "proliferation and high construction costs. Germany phased out in April 2023."))
    with st.expander(t("📝 Aufgabe: Neue Kerntechnologien (SMR)", "📝 Task: new nuclear technologies (SMR)")):
        st.markdown(t("Erstelle 1–2 Folien zu Small Modular Reactors: Wie funktioniert die Technologie? Welche aktuellen "
                      "Entwicklungen gibt es? Was sind Vor- und Nachteile?",
                      "Prepare 1–2 slides on small modular reactors: how does the technology work? What are current "
                      "developments? What are pros and cons?"))

# ==============================================================================================
# 7  Quiz
# ==============================================================================================
with tabs[6]:
    st.page_link("seiten/quiz.py", label=t("Zum Live-Quiz und allen Fragen", "To the live quiz and all questions"), icon="🎯")
    selbsttest(["thermisch"], key="th_quiz")

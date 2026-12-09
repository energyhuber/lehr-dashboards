"""Abschnitt Wind: Betz-Dashboard plus Windentstehung, Höhenprofil, Kennlinie, Jahresdauerlinie, Ausbau (Kap. 5)."""

import math

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from kurs import de, einbetten, t
from oeko import profile_laden
from quiz import selbsttest
from schemata import hoehenprofil, seewind, zeige as schema


def layout(fig, hoehe=400, **kw):
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.2))
    fig.update_layout(**kw)
    return fig


def zahl(x, nk=0):
    s = f"{x:,.{nk}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if de() else s


@st.cache_data
def profile():
    return profile_laden()


def v_hoehe(v1, h1, h2, z0):
    return v1 * np.log(np.maximum(h2, z0 * 1.01) / z0) / np.log(h1 / z0)


RAUHEIT = {t("Wasser (z₀ = 0,0002 m)", "Water (z₀ = 0.0002 m)"): ("wasser", 0.0002),
           t("Offenes Gras (z₀ = 0,03 m)", "Open grass (z₀ = 0.03 m)"): ("gras", 0.03),
           t("Ackerland, Hecken (z₀ = 0,1 m)", "Farmland, hedges (z₀ = 0.1 m)"): ("acker", 0.1),
           t("Wald (z₀ = 0,8 m)", "Forest (z₀ = 0.8 m)"): ("wald", 0.8),
           t("Stadt (z₀ = 1,6 m)", "City (z₀ = 1.6 m)"): ("stadt", 1.6)}

st.title(t("🌬️ Windenergie", "🌬️ Wind energy"))
tabs = st.tabs([t("🌀 Betz & Rotor", "🌀 Betz & rotor"), t("🌍 Woher kommt der Wind?", "🌍 Where does wind come from?"),
                t("📏 Höhenprofil", "📏 Height profile"), t("📈 Kennlinie & Ertrag", "📈 Power curve & yield"),
                t("📉 Jahresdauerlinie", "📉 Duration curve"), t("🇩🇪 Ausbau & Fermi", "🇩🇪 Expansion & Fermi"),
                t("🎯 Quiz", "🎯 Quiz")])

# ==============================================================================================
# 1  Betz (eingebettetes Dashboard)
# ==============================================================================================
with tabs[0]:
    einbetten("betz")

# ==============================================================================================
# 2  Woher kommt der Wind?
# ==============================================================================================
with tabs[1]:
    c1, c2 = st.columns([1, 1.5])
    with c1:
        st.subheader(t("Sonne → Temperaturunterschiede → Wind", "Sun → temperature differences → wind"))
        st.markdown(t(
            "- Die Sonne erwärmt die Erde ungleichmäßig.\n"
            "- Zwischen Äquator und Polen zirkuliert Luft und bildet **globale Windmuster**.\n"
            "- Die **Erdrotation** lenkt die Luftströme ab (Corioliskraft) – so entstehen z. B. die Passatwinde.\n"
            "- Unterschiede zwischen **Land und Wasser** erzeugen lokale Winde.\n\n"
            "**An der Küste** weht der Wind besonders stark und gleichmäßig: Über dem glatten Wasser wird er kaum "
            "gebremst, und Land-See-Winde reichen bis zu 50 km ins Landesinnere.",
            "- The sun heats the earth unevenly.\n"
            "- Air circulates between equator and poles and forms **global wind patterns**.\n"
            "- The **earth's rotation** deflects the air flows (Coriolis force) – creating e.g. the trade winds.\n"
            "- Differences between **land and water** create local winds.\n\n"
            "**At the coast** wind is particularly strong and steady: over smooth water it is hardly slowed down, "
            "and land-sea breezes reach up to 50 km inland."))
        zeit = st.segmented_control(t("Tageszeit", "Time of day"), [t("☀️ Tag", "☀️ Day"), t("🌙 Nacht", "🌙 Night")],
                                    default=t("☀️ Tag", "☀️ Day"), key="wi_zeit") or t("☀️ Tag", "☀️ Day")
    with c2:
        schema(seewind(tag=zeit == t("☀️ Tag", "☀️ Day")))
        st.caption(t("Land-See-Wind: Tagsüber erwärmt sich das Land schneller als das Wasser, die Luft steigt auf und "
                     "kühle Meeresluft strömt nach. Nachts kehrt sich die Zirkulation um.",
                     "Land-sea breeze: during the day the land warms faster than the water, the air rises and cool sea "
                     "air flows in. At night the circulation reverses."))

# ==============================================================================================
# 3  Höhenprofil
# ==============================================================================================
with tabs[2]:
    st.subheader(t("Je höher, desto mehr Wind – vor allem über rauem Gelände",
                   "The higher, the more wind – especially over rough terrain"))
    st.latex(r"v(h_2) = v(h_1)\cdot\frac{\ln(h_2/z_0)}{\ln(h_1/z_0)}")
    c1, c2, c3 = st.columns([1, 1.5, 1.2])
    with c1:
        gel = st.selectbox(t("Gelände (Rauigkeitslänge z₀)", "Terrain (roughness length z₀)"), list(RAUHEIT), index=3, key="wi_gel")
        art, z0 = RAUHEIT[gel]
        v1 = st.slider(t("gemessen: v (m/s)", "measured: v (m/s)"), 1.0, 15.0, 5.0, 0.5, key="wi_v1")
        h1 = st.slider(t("in Messhöhe h₁ (m)", "at measuring height h₁ (m)"), 2, 50, 10, 1, key="wi_h1")
        nabe = st.slider(t("Nabenhöhe (m)", "Hub height (m)"), 40, 180, 120, 5, key="wi_nabe")
        d_rot = st.slider(t("Rotordurchmesser (m)", "Rotor diameter (m)"), 40, 170, 120, 5, key="wi_drot")
    vn = float(v_hoehe(v1, h1, nabe, z0))
    with c2:
        schema(hoehenprofil(v1, h1, z0, art, nabe, d_rot))
        st.caption(t("Pfeillänge und Strömungsgeschwindigkeit ∝ v(h). Der Rotor dreht mit Schnelllaufzahl 7 in Echtzeit.",
                     "Arrow length and flow speed ∝ v(h). The rotor turns with tip-speed ratio 7 in real time."))
    with c3:
        m = st.columns(2)
        m[0].metric(t("v in Nabenhöhe", "v at hub height"), f"{zahl(vn, 1)} m/s", f"{zahl((vn / v1 - 1) * 100)} %")
        m[1].metric(t("Leistung im Wind", "Power in the wind"), f"{zahl((vn / v1) ** 3, 1)} ×",
                    help=t("P ∝ v³ – verglichen mit der Messhöhe.", "P ∝ v³ – compared to the measuring height."))
        hh = np.linspace(2, 200, 120)
        fig = go.Figure()
        for name, (_, z) in RAUHEIT.items():
            fig.add_scatter(x=v_hoehe(v1, h1, hh, z), y=hh, name=name.split(" (")[0],
                            line=dict(width=3.5 if z == z0 else 1.3))
        fig.add_hline(y=nabe, line_dash="dot", line_color="#7f8c8d")
        layout(fig, 360, xaxis=dict(title="v (m/s)", range=[0, max(20, vn * 1.3)]), yaxis_title=t("Höhe (m)", "Height (m)"),
               legend=dict(orientation="h", y=-0.3, font_size=10))
        st.plotly_chart(fig, width="stretch")

    st.subheader(t("Übung 2: Höhenprofil und Kennlinie", "Exercise 2: height profile and power curve"))
    KL = pd.DataFrame({"v": list(range(0, 26)),
                       "P": [0, 0, 0, 51, 188, 434, 823, 1355, 2037, 2834, 3667, 4337, 4742, 4921] + [5000] * 12})
    c1, c2 = st.columns([1, 1.6])
    with c1:
        va = st.number_input(t("v in 5 m Höhe zu t₁ (m/s)", "v at 5 m at t₁ (m/s)"), 0.0, 20.0, 2.0, 0.5, key="wi_ua")
        vb = st.number_input(t("v in 5 m Höhe zu t₂ (m/s)", "v at 5 m at t₂ (m/s)"), 0.0, 20.0, 8.0, 0.5, key="wi_ub")
        plus = st.slider(t("b) Wind stärker um (%)", "b) wind stronger by (%)"), 0, 100, 0, 10, key="wi_plus")
        hn = st.select_slider(t("c) Nabenhöhe (m)", "c) hub height (m)"), [60, 80, 100, 120], 60, key="wi_hn")
        runden = st.toggle(t("auf ganze m/s runden (wie im Übungsblatt)", "round to whole m/s (as in the worksheet)"),
                           value=True, key="wi_rund")
    fak = math.log(hn / 0.8) / math.log(5 / 0.8)
    zeilen, punkte = [], []
    for name, v5 in [("t₁", va), ("t₂", vb)]:
        v5 = v5 * (1 + plus / 100)
        vh = v5 * fak
        p = 0.0 if vh >= 25 else float(np.interp(round(vh) if runden else vh, KL["v"], KL["P"]))
        punkte.append((min(vh, 27), p, name))
        zeilen.append({t("Zeitpunkt", "Time"): name, t("v in 5 m", "v at 5 m"): f"{zahl(v5, 1)} m/s",
                       t(f"v in {hn} m", f"v at {hn} m"): f"{zahl(vh, 1)} m/s",
                       "P": f"{zahl(p)} kW" + (t(" (Abschaltung)", " (cut-out)") if vh >= 25 else "")})
    with c2:
        st.dataframe(pd.DataFrame(zeilen), hide_index=True, width="stretch")
        st.caption(t(f"Wald, z₀ = 0,8 m: Faktor ln({hn}/0,8) / ln(5/0,8) = {zahl(fak, 2)}. Kennlinie der 5-MW-Anlage "
                     "aus dem Übungsblatt, Abschaltung ab 25 m/s.",
                     f"Forest, z₀ = 0.8 m: factor ln({hn}/0.8) / ln(5/0.8) = {fak:.2f}. Power curve of the 5 MW turbine "
                     "from the worksheet, cut-out from 25 m/s."))
        fig = go.Figure(go.Scatter(x=list(KL["v"]) + [25, 27], y=list(KL["P"]) + [0, 0],
                                   line=dict(color="#2c6fbb", width=3), name=t("Kennlinie", "Power curve")))
        fig.add_scatter(x=[p[0] for p in punkte], y=[p[1] for p in punkte], text=[p[2] for p in punkte], mode="markers+text",
                        textposition="top center", marker=dict(size=13, color="#c0392b"), name=t("Zeitpunkte", "Times"))
        layout(fig, 260, xaxis_title=t("v in Nabenhöhe (m/s)", "v at hub height (m/s)"), yaxis_title="P (kW)", showlegend=False)
        st.plotly_chart(fig, width="stretch")

# ==============================================================================================
# 4  Kennlinie & Ertrag
# ==============================================================================================
with tabs[3]:
    st.subheader(t("Vom Wind zur Generatorleistung", "From wind to generator output"))
    st.latex(r"P = c_p(v)\cdot\tfrac{1}{2}\,\rho\,A\,v^3 \qquad c_p \le \tfrac{16}{27} \approx 0{,}59")
    c1, c2 = st.columns([1, 2])
    with c1:
        d = st.slider(t("Rotordurchmesser (m)", "Rotor diameter (m)"), 40, 170, 71, 1, key="wi_d")
        pn = st.slider(t("Nennleistung (kW)", "Rated power (kW)"), 500, 8000, 2300, 100, key="wi_pn")
        cp = st.slider(t("c_p der Anlage (Teillast)", "c_p of the turbine (part load)"), 0.30, 0.55, 0.45, 0.01, key="wi_cp")
        v_ein = st.slider(t("Einschaltgeschwindigkeit (m/s)", "Cut-in speed (m/s)"), 1.5, 5.0, 2.5, 0.5, key="wi_vein")
        v_ab = st.slider(t("Abschaltgeschwindigkeit (m/s)", "Cut-out speed (m/s)"), 20, 34, 28, 1, key="wi_vab")
    A = math.pi * d ** 2 / 4
    vv = np.linspace(0, 32, 321)
    p_nat = 0.5 * 1.225 * A * vv ** 3 / 1000
    p_gen = np.where((vv >= v_ein) & (vv <= v_ab), np.minimum(cp * p_nat, pn), 0)
    v_nenn = (pn * 1000 / (cp * 0.5 * 1.225 * A)) ** (1 / 3)
    with c2:
        fig = go.Figure()
        fig.add_scatter(x=vv, y=p_nat, name=t("Leistung im Wind", "Power in the wind"), line=dict(color="#85c1e9", width=2))
        fig.add_scatter(x=vv, y=p_nat * 16 / 27, name=t("Betz-Maximum (59 %)", "Betz maximum (59 %)"),
                        line=dict(color="#2c6fbb", dash="dash"))
        fig.add_scatter(x=vv, y=p_gen, name=t("Generatorleistung", "Generator output"), line=dict(color="#c0392b", width=3.5),
                        fill="tozeroy", fillcolor="rgba(192,57,43,0.12)")
        for x_, txt in [(v_ein, t("Einschalten", "cut-in")), (v_nenn, t("Nennleistung", "rated")), (v_ab, t("Abschalten", "cut-out"))]:
            fig.add_vline(x=x_, line_dash="dot", line_color="#7f8c8d", annotation_text=txt, annotation_position="top")
        layout(fig, 400, xaxis_title=t("Windgeschwindigkeit (m/s)", "Wind speed (m/s)"),
               yaxis=dict(title="P (kW)", range=[0, max(pn * 2.2, 5000)]))
        st.plotly_chart(fig, width="stretch")
        st.caption(t(f"Ab etwa {zahl(v_nenn, 1)} m/s regelt die Anlage über den Blattwinkel (Pitch) auf Nennleistung ab. "
                     "Voreinstellung ähnlich Enercon E-70 (Folie).",
                     f"From about {v_nenn:.1f} m/s the turbine limits output to rated power via blade pitch. Defaults similar "
                     "to an Enercon E-70 (slide)."))

    st.subheader(t("Übung 1: Ausnutzungsgrad aus Häufigkeitsverteilung und Kennlinie",
                   "Exercise 1: capacity factor from frequency distribution and power curve"))
    st.latex(r"n_A = \sum_i \frac{P(v_i)}{P_N}\cdot h(v_i) \qquad W = n_A \cdot P_N \cdot 8760\,\text{h}")
    modus = st.segmented_control(t("Windverteilung", "Wind distribution"), [t("Übungsblatt", "Worksheet"), "Weibull"],
                                 default=t("Übungsblatt", "Worksheet"), key="wi_modus") or t("Übungsblatt", "Worksheet")
    mitten = np.arange(1, 28, 2)
    klassen = [f"{mm - 1}–{mm + 1}" for mm in mitten]
    c1, c2 = st.columns([1, 1.8])
    with c1:
        pn_u = st.number_input(t("Nennleistung P_N (MW)", "Rated power P_N (MW)"), 0.5, 15.0, 1.5, 0.5, key="wi_pnu")
        if modus == "Weibull":
            vm = st.slider(t("mittlere Windgeschwindigkeit (m/s)", "mean wind speed (m/s)"), 3.0, 12.0, 7.0, 0.1, key="wi_vm")
            kw = st.slider(t("Formfaktor k", "shape factor k"), 1.2, 3.5, 2.0, 0.1, key="wi_k")
            lam = vm / math.gamma(1 + 1 / kw)
            ff = np.linspace(0, 40, 4001)
            pdf = kw / lam * (ff / lam) ** (kw - 1) * np.exp(-(ff / lam) ** kw)
            kurve = np.interp(ff, [0, 4, 5, 7, 9, 11, 12, 25], [0, 0, .06, .22, .5, .87, 1, 1]) * (ff < 25)
            dv = ff[1] - ff[0]
            h = np.array([pdf[(ff >= mm - 1) & (ff < mm + 1)].sum() * dv for mm in mitten])
            p_k = np.array([(pdf * kurve)[(ff >= mm - 1) & (ff < mm + 1)].sum() * dv for mm in mitten]) / np.maximum(h, 1e-12)
            still = float((pdf * ((ff < 4) | (ff >= 25))).sum() * dv)
            n_a = float((pdf * kurve).sum() * dv)
            st.caption(t("Kennlinie wie im Übungsblatt (Einschalten 4 m/s, Nennleistung ab 12 m/s, Abschalten 25 m/s).",
                         "Power curve as in the worksheet (cut-in 4 m/s, rated from 12 m/s, cut-out 25 m/s)."))
        else:
            tab = pd.DataFrame({t("Klasse (m/s)", "Class (m/s)"): klassen,
                                "h (%)": [14, 18, 16, 12, 9, 7, 6, 5, 4, 3, 2, 1, 1, 2],
                                "P/P_N": [0, 0, .06, .22, .5, .87, 1, 1, 1, 1, 1, 1, .5, 0],
                                t("Stillstand", "Standstill"): [1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, .5, 1]})
            tab = st.data_editor(tab, hide_index=True, width="stretch", key="wi_tab",
                                 disabled=[t("Klasse (m/s)", "Class (m/s)")], height=320)
            h = tab["h (%)"].to_numpy(float) / 100
            p_k = tab["P/P_N"].to_numpy(float)
            n_a = float((h * p_k).sum())
            still = float((h * tab[t("Stillstand", "Standstill")].to_numpy(float)).sum())
            if abs(h.sum() - 1) > 0.005:
                st.warning(t(f"Die Häufigkeiten ergeben {zahl(h.sum() * 100)} % statt 100 %.",
                             f"Frequencies add up to {h.sum() * 100:.0f} % instead of 100 %."))
    with c2:
        m = st.columns(4)
        m[0].metric(t("a) Ausnutzungsgrad", "a) capacity factor"), f"{zahl(n_a * 100, 1)} %")
        m[1].metric(t("Volllaststunden", "Full-load hours"), f"{zahl(n_a * 8760)} h")
        m[2].metric(t("b) Jahresenergie", "b) annual energy"), f"{zahl(n_a * pn_u * 8.76, 2)} GWh")
        m[3].metric(t("c) Stillstand", "c) standstill"), f"{zahl(still * 8760)} h")
        fig = go.Figure()
        fig.add_bar(x=klassen, y=h * 100, name=t("Häufigkeit h (%)", "Frequency h (%)"), marker_color="#aed6f1")
        fig.add_bar(x=klassen, y=h * p_k * 100, name=t("Beitrag h · P/P_N (%)", "Contribution h · P/P_N (%)"),
                    marker_color="#2c6fbb")
        fig.add_scatter(x=klassen, y=p_k, name="P/P_N", yaxis="y2", line=dict(color="#c0392b", width=3), mode="lines+markers")
        layout(fig, 360, barmode="overlay", xaxis_title=t("Windgeschwindigkeitsklasse (m/s)", "Wind speed class (m/s)"),
               yaxis=dict(title="%"), yaxis2=dict(title="P/P_N", overlaying="y", side="right", range=[0, 1.1], showgrid=False))
        st.plotly_chart(fig, width="stretch")
        st.caption(t("Die dunkelblauen Balken ergeben zusammen den Ausnutzungsgrad. Zum Vergleich: Deutschland 2025 an Land "
                     "≈ 1.600 h, auf See ≈ 2.750 h.",
                     "The dark blue bars add up to the capacity factor. For comparison: Germany 2025 onshore ≈ 1,600 h, "
                     "offshore ≈ 2,750 h."))

# ==============================================================================================
# 5  Jahresdauerlinie
# ==============================================================================================
with tabs[4]:
    st.subheader(t("Übung 3: Jahresdauerlinie eines Windparks", "Exercise 3: annual duration curve of a wind farm"))
    c1, c2 = st.columns([1, 1.8])
    with c1:
        p_inst = st.number_input(t("installierte Leistung (MW)", "installed capacity (MW)"), 10, 5000, 200, 10, key="wi_pinst")
        pmax = st.slider(t("maximale Einspeisung (Anteil, Gleichzeitigkeit)", "maximum feed-in (share, simultaneity)"),
                         0.3, 1.0, 0.8, 0.05, key="wi_pmax")
        tend = st.slider(t("Einspeisung endet nach (h)", "feed-in ends after (h)"), 2000, 8760, 6000, 100, key="wi_tend")
        echt = st.toggle(t("Echte Dauerlinie Wind an Land 2017 einblenden", "Show real onshore duration curve 2017"),
                         value=True, key="wi_echt")
    tt = np.arange(8760)
    p_lin = np.clip(pmax * (1 - tt / tend), 0, None)
    flh = float(p_lin.sum())
    echte = np.sort(profile()["cf_wind_on"].to_numpy())[::-1]
    with c2:
        m = st.columns(4)
        m[0].metric(t("a) gesicherte Leistung", "a) firm capacity"), f"{zahl(p_lin.min() * p_inst)} MW")
        m[1].metric(t("b) Volllaststunden", "b) full-load hours"), f"{zahl(flh)} h")
        m[2].metric(t("c) Jahresenergie", "c) annual energy"), f"{zahl(flh * p_inst / 1000)} GWh")
        m[3].metric(t("d) maximale Einspeisung", "d) maximum feed-in"), f"{zahl(pmax * p_inst)} MW")
        fig = go.Figure()
        fig.add_scatter(x=tt, y=p_lin, name=t("Übungsblatt (vereinfacht)", "Worksheet (simplified)"), fill="tozeroy",
                        line=dict(color="#2c6fbb", width=3), fillcolor="rgba(44,111,187,0.2)")
        if echt:
            fig.add_scatter(x=tt, y=echte, name=t(f"Wind an Land DE 2017 ({zahl(echte.sum())} h)",
                                                  f"Onshore wind DE 2017 ({echte.sum():,.0f} h)"),
                            line=dict(color="#c0392b", width=2))
        layout(fig, 360, xaxis_title=t("Stunden des Jahres (sortiert)", "Hours of the year (sorted)"),
               yaxis=dict(title=t("Einspeisung / installierte Leistung", "Feed-in / installed capacity"), range=[0, 1]))
        st.plotly_chart(fig, width="stretch")
    st.info(t("Die Fläche unter der Dauerlinie ergibt die Volllaststunden. Die **gesicherte Leistung** ist praktisch null – "
              "es gibt Stunden ohne Wind. Darum ergänzen Speicher, Netze und regelbare Kraftwerke die Windenergie.",
              "The area under the duration curve gives the full-load hours. The **firm capacity** is practically zero – "
              "there are hours without wind. That is why storage, grids and dispatchable plants complement wind power."))

# ==============================================================================================
# 6  Ausbau & Fermi
# ==============================================================================================
with tabs[5]:
    st.subheader(t("Windenergie in Deutschland", "Wind energy in Germany"))
    m = st.columns(4)
    m[0].metric(t("an Land Ende 2025", "onshore end of 2025"), "68,2 GW" if de() else "68.2 GW")
    m[1].metric(t("auf See Ende 2025", "offshore end of 2025"), "9,7 GW" if de() else "9.7 GW")
    m[2].metric(t("Erzeugung 2025", "generation 2025"), "≈ 131 TWh")
    m[3].metric(t("Ziel 2030 (EEG/WindSeeG)", "target 2030 (EEG/WindSeeG)"), "115 + 30 GW")
    st.caption(t("Energy-Charts (Fraunhofer ISE); Stand Herbst 2026 bereits ca. 83 GW. Wind ist die größte erneuerbare "
                 "Stromquelle in Deutschland.",
                 "Energy-Charts (Fraunhofer ISE); by autumn 2026 already about 83 GW. Wind is Germany's largest renewable "
                 "power source."))
    st.subheader(t("Übung (Fermi): Wie viele Windräder braucht Deutschland?",
                   "Exercise (Fermi): how many wind turbines does Germany need?"))
    c1, c2 = st.columns([1, 1.6])
    with c1:
        p_anl = st.slider(t("Leistung je Anlage (MW)", "Capacity per turbine (MW)"), 1.0, 15.0, 5.0, 0.5, key="wi_fp")
        vls = st.slider(t("Volllaststunden (h)", "Full-load hours (h)"), 1000, 4500, 2200, 100, key="wi_fv")
        ziel = st.slider(t("Strommenge (TWh/a)", "Electricity (TWh/a)"), 10, 500, 100, 10, key="wi_fz")
    je = p_anl * vls / 1000
    with c2:
        m = st.columns(3)
        m[0].metric(t("a) Strom je Anlage", "a) power per turbine"), f"{zahl(je, 1)} GWh/a")
        m[1].metric(t("b) Anlagen", "b) turbines"), zahl(ziel * 1000 / je))
        m[2].metric(t("c) bei 1.600 h", "c) at 1,600 h"), zahl(ziel * 1000 / (p_anl * 1.6)))
        n_bar = [ziel * 1000 / (p_anl * h_ / 1000) for h_ in (1600, 2200, 2750, 4000)]
        fig = go.Figure(go.Bar(x=[t("an Land Ø 2025", "onshore avg 2025"), t("gute Lage an Land", "good onshore site"),
                                  t("auf See Ø 2025", "offshore avg 2025"), t("sehr guter Offshore-Standort", "very good offshore")],
                               y=n_bar, marker_color=["#82b366", "#4d7f3a", "#2e86c1", "#1b4f72"],
                               text=[zahl(v) for v in n_bar], textposition="outside", cliponaxis=False))
        layout(fig, 280, yaxis=dict(title=t("Anzahl Anlagen", "Number of turbines"), range=[0, max(n_bar) * 1.25]),
               title=t(f"Anlagen à {zahl(p_anl, 1)} MW für {ziel} TWh", f"Turbines of {p_anl:.1f} MW for {ziel} TWh"))
        st.plotly_chart(fig, width="stretch")
    st.markdown(t("**d) Recherche:** Wie viele Windenergieanlagen an Land gibt es heute? Vergleiche – und überlege, was "
                  "**Repowering** (größere Anlagen an alten Standorten) bewirkt.",
                  "**d) Research:** how many onshore wind turbines are there today? Compare – and consider what "
                  "**repowering** (larger turbines at old sites) achieves."))

# ==============================================================================================
# 7  Quiz
# ==============================================================================================
with tabs[6]:
    st.page_link("seiten/quiz.py", label=t("Zum Live-Quiz und allen Fragen", "To the live quiz and all questions"), icon="🎯")
    selbsttest(["wind"], key="wi_quiz")

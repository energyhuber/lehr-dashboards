"""Abschnitt weitere Erneuerbare und Speicher: Solarthermie, CSP, Wasser, Meer, Biomasse, Geothermie (Kap. 5)."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from kurs import de, t
from oeko import profile_laden
from quiz import selbsttest
from schemata import biogas, csp, geothermie, gezeiten, solarthermie, turbinen, wasserkraft, wellen, zeige as schema

RHO_W, G = 1000.0, 9.81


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


def loesung(schritte):
    """Rechenweg als nummerierte Liste in einem Ausklapper."""
    with st.expander(t("🧮 Rechenweg", "🧮 Solution steps")):
        st.markdown("\n".join(f"{k}. {s}" for k, s in enumerate(schritte, 1)))


st.title(t("🌊 Weitere Erneuerbare & Speicher", "🌊 Other renewables & storage"))
st.markdown(t(
    "Neben Wind und PV: Solarwärme, solarthermische Kraftwerke, Wasserkraft, Meeresenergie, Biomasse und Geothermie – "
    "jeweils mit der Rechenübung aus der Vorlesung. Zum Schluss: Wie passt alles ins Netz, und welche Speicher braucht es?",
    "Besides wind and PV: solar heat, concentrated solar power, hydro, ocean energy, biomass and geothermal – each with the "
    "calculation exercise from the lecture. Finally: how does it all fit into the grid, and which storage is needed?"))

tabs = st.tabs([t("🌡️ Solarthermie", "🌡️ Solar thermal"), "🪞 CSP", t("💧 Wasserkraft", "💧 Hydro"),
                t("🌊 Meer", "🌊 Ocean"), t("🌱 Biomasse", "🌱 Biomass"), t("🌋 Geothermie", "🌋 Geothermal"),
                t("📊 Vergleich", "📊 Comparison"), t("🔋 Netz & Speicher", "🔋 Grid & storage"), t("🎯 Quiz", "🎯 Quiz")])

# ==============================================================================================
# 1  Solarthermie
# ==============================================================================================
with tabs[0]:
    schema(solarthermie())
    st.subheader(t("Übung: Warmwasser mit Solarthermie", "Exercise: hot water with solar thermal"))
    st.markdown(t("Kollektoren (Flach- oder Vakuumröhrenkollektor) erwärmen eine Solarflüssigkeit, die über einen Wärmetauscher "
                  "den Speicher lädt; der Kessel heizt bei Bedarf nach.",
                  "Collectors (flat-plate or evacuated tube) heat a solar fluid which charges the storage tank via a heat "
                  "exchanger; the boiler tops up when needed."))
    c1, c2 = st.columns([1, 1.5])
    with c1:
        pers = st.slider(t("Personen", "Persons"), 1, 8, 4, key="er_p")
        liter = st.slider(t("Warmwasser je Person (l/Tag)", "Hot water per person (l/day)"), 20, 100, 50, 5, key="er_l")
        tk, tw = 10, st.slider(t("Warmwassertemperatur (°C)", "Hot water temperature (°C)"), 35, 65, 45, key="er_tw")
        flaeche = st.slider(t("Kollektorfläche (m²)", "Collector area (m²)"), 1.0, 15.0, 5.0, 0.5, key="er_a")
        ertrag = st.slider(t("Kollektorertrag (kWh/(m²·a))", "Collector yield (kWh/(m²·a))"), 250, 600, 400, 10, key="er_y")
        eta_k = st.slider(t("Wirkungsgrad Gaskessel (%)", "Gas boiler efficiency (%)"), 70, 100, 90, key="er_ek") / 100
    q_tag = pers * liter * 4.18 * (tw - tk) / 3600
    q_jahr = q_tag * 365
    solar = min(flaeche * ertrag, q_jahr)
    with c2:
        m = st.columns(2)
        m[0].metric(t("a) Wärme pro Tag", "a) heat per day"), f"{zahl(q_tag, 2)} kWh")
        m[1].metric(t("b) pro Jahr", "b) per year"), f"{zahl(q_jahr)} kWh")
        m = st.columns(2)
        m[0].metric(t("c) Solarer Deckungsanteil", "c) solar fraction"), f"{zahl(solar / q_jahr * 100)} %")
        m[1].metric(t("d) eingespartes Erdgas", "d) natural gas saved"), f"{zahl(solar / eta_k)} kWh")
        fig = go.Figure(go.Pie(labels=[t("Solar", "Solar"), t("Kessel", "Boiler")], values=[solar, q_jahr - solar], hole=0.5,
                               marker_colors=["#f2b705", "#e67e22"], sort=False))
        layout(fig, 250, showlegend=True)
        st.plotly_chart(fig, width="stretch")
    loesung([t(f"Q = m · c · ΔT = {pers * liter} kg · 4,18 kJ/(kg·K) · {tw - tk} K = {zahl(pers * liter * 4.18 * (tw - tk))} kJ = "
               f"{zahl(q_tag, 2)} kWh pro Tag", f"Q = m · c · ΔT = {pers * liter} kg · 4.18 kJ/(kg·K) · {tw - tk} K = "
               f"{pers * liter * 4.18 * (tw - tk):,.0f} kJ = {q_tag:.2f} kWh per day"),
             t(f"× 365 = {zahl(q_jahr)} kWh pro Jahr", f"× 365 = {q_jahr:,.0f} kWh per year"),
             t(f"Kollektor: {zahl(flaeche, 1)} m² × {ertrag} kWh/(m²·a) = {zahl(flaeche * ertrag)} kWh → "
               f"Anteil {zahl(solar / q_jahr * 100)} % (zeitlicher Verlauf vernachlässigt)",
               f"Collector: {flaeche:.1f} m² × {ertrag} kWh/(m²·a) = {flaeche * ertrag:,.0f} kWh → share {solar / q_jahr * 100:.0f} % "
               "(timing neglected)"),
             t(f"Gas: {zahl(solar)} kWh / {zahl(eta_k, 2)} = {zahl(solar / eta_k)} kWh", f"Gas: {solar:,.0f} kWh / {eta_k:.2f} = "
               f"{solar / eta_k:,.0f} kWh")])

    st.divider()
    st.subheader(t("Warum im Winter so wenig? Kollektorkennlinie", "Why so little in winter? Collector efficiency curve"))
    st.latex(r"\eta = \eta_0 - a_1 \frac{\Delta T}{G} - a_2 \frac{\Delta T^2}{G}")
    c1, c2 = st.columns([1, 2])
    with c1:
        g_st = st.slider(t("Einstrahlung G (W/m²)", "Irradiance G (W/m²)"), 100, 1000, 800, 50, key="er_g")
        dt_st = st.slider(t("Kollektor wärmer als Umgebung ΔT (K)", "Collector above ambient ΔT (K)"), 0, 120, 40, 5, key="er_dt")
        st.caption(t("Optischer Wirkungsgrad η₀: so viel Licht wird zu Wärme. a₁, a₂: Wärmeverluste – je heißer der Kollektor "
                     "und je schwächer die Sonne, desto mehr geht verloren.",
                     "Optical efficiency η₀: share of light turned into heat. a₁, a₂: heat losses – the hotter the collector "
                     "and the weaker the sun, the more is lost."))
    KOLL = {t("Flachkollektor", "Flat-plate"): (0.80, 3.5, 0.015, "#e67e22"),
            t("Vakuumröhre", "Evacuated tube"): (0.70, 1.2, 0.008, "#2e86c1"),
            t("Schwimmbadabsorber (unverglast)", "Pool absorber (unglazed)"): (0.90, 15.0, 0.0, "#27ae60")}
    xs = np.linspace(0, 150, 151)
    with c2:
        fig = go.Figure()
        for (nm, (e0, a1_, a2_, farbe)), pos in zip(KOLL.items(), ["bottom left", "top right", "top right"]):
            eta = np.clip(e0 - a1_ * xs / g_st - a2_ * xs ** 2 / g_st, 0, None)
            fig.add_trace(go.Scatter(x=xs, y=eta * 100, name=nm, line=dict(color=farbe, width=3)))
            e_p = max(0, e0 - a1_ * dt_st / g_st - a2_ * dt_st ** 2 / g_st)
            fig.add_trace(go.Scatter(x=[dt_st], y=[e_p * 100], mode="markers+text", text=[f"{e_p * 100:.0f} %"],
                                     textposition=pos, marker=dict(size=11, color=farbe), showlegend=False))
        for x, txt in [(10, t("Pool", "Pool")), (35, t("Warmwasser", "Hot water")), (60, t("Heizung", "Heating")),
                       (110, t("Prozesswärme", "Process heat"))]:
            fig.add_vline(x=x, line=dict(color="#bbb", dash="dot"))
            fig.add_annotation(x=x, y=98, text=txt, showarrow=False, font=dict(size=11, color="#566573"))
        layout(fig, 380, xaxis_title="ΔT (K)", yaxis=dict(title=t("Wirkungsgrad (%)", "Efficiency (%)"), range=[0, 100]))
        st.plotly_chart(fig, width="stretch")
    st.caption(t("Typische Kennwerte. Probier G = 200 W/m² (trüber Wintertag) und ΔT = 50 K: Der Flachkollektor liefert kaum "
                 "noch etwas, die Vakuumröhre schon. Nach Quaschning (2019), Kap. 6.",
                 "Typical parameters. Try G = 200 W/m² (dull winter day) and ΔT = 50 K: the flat-plate collector delivers "
                 "almost nothing, the evacuated tube still does. After Quaschning (2019), ch. 6."))

    st.subheader(t("Solarer Deckungsanteil über das Jahr", "Solar fraction over the year"))
    MON = [0.022, 0.040, 0.075, 0.110, 0.135, 0.140, 0.145, 0.125, 0.090, 0.060, 0.032, 0.026]
    monate = [t(m_de, m_en) for m_de, m_en in zip(
        "Jan Feb Mär Apr Mai Jun Jul Aug Sep Okt Nov Dez".split(), "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())]
    bedarf_m = np.full(12, q_jahr / 12)
    solar_m = np.minimum(np.array(MON) / sum(MON) * flaeche * ertrag, bedarf_m)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=monate, y=solar_m, name=t("Solar", "Solar"), marker_color="#f2b705"))
    fig.add_trace(go.Bar(x=monate, y=bedarf_m - solar_m, name=t("Kessel", "Boiler"), marker_color="#e67e22"))
    layout(fig, 330, barmode="stack", yaxis_title=t("Warmwasser (kWh/Monat)", "Hot water (kWh/month)"))
    st.plotly_chart(fig, width="stretch")
    m = st.columns(3)
    m[0].metric(t("Deckung übers Jahr (Monatsbilanz)", "Annual solar fraction (monthly balance)"), f"{zahl(solar_m.sum() / q_jahr * 100)} %",
                delta=f"{zahl(solar_m.sum() / q_jahr * 100 - solar / q_jahr * 100)} %-Pkt.", delta_color="off",
                help=t("Gegenüber der einfachen Jahresrechnung oben: Im Sommer gibt es mehr Wärme, als gebraucht wird.",
                       "Compared with the simple annual calculation above: in summer there is more heat than needed."))
    m[1].metric(t("Juli", "July"), f"{zahl(solar_m[6] / bedarf_m[6] * 100)} %")
    m[2].metric(t("Dezember", "December"), f"{zahl(solar_m[11] / bedarf_m[11] * 100)} %")
    st.caption(t("Im Sommer läuft der Speicher über, im Winter fehlt Sonne. Doppelte Kollektorfläche bringt deshalb nicht doppelte "
                 "Deckung – üblich sind in Deutschland 50–60 % beim Warmwasser. Monatsverteilung des Ertrags: typische Werte "
                 "für Süddeutschland.",
                 "In summer the tank overflows, in winter there is no sun. Doubling the collector area therefore does not "
                 "double the fraction – 50–60 % for hot water is typical in Germany. Monthly yield distribution: typical "
                 "values for southern Germany."))

# ==============================================================================================
# 2  CSP
# ==============================================================================================
with tabs[1]:
    schema(csp())
    st.subheader(t("Der Trick ist der Speicher: Solarstrom nach Sonnenuntergang", "The trick is the storage: solar power after sunset"))
    st.markdown(t("Das Spiegelfeld ist **größer** gebaut, als die Turbine braucht (**Solar Multiple** > 1). Der Überschuss am Mittag "
                  "lädt den **Salzspeicher** (heißer Tank ≈ 565 °C) – abends und nachts läuft die Turbine aus dem Speicher weiter. "
                  "Wärme speichern ist viel billiger als Strom speichern.",
                  "The mirror field is built **larger** than the turbine needs (**solar multiple** > 1). The surplus at noon charges "
                  "the **salt storage** (hot tank ≈ 565 °C) – in the evening and at night the turbine keeps running from storage. "
                  "Storing heat is much cheaper than storing electricity."))
    s1, s2 = st.columns([1, 2.3])
    with s1:
        sp_h = st.slider(t("Speichergröße (Volllaststunden)", "Storage size (full-load hours)"), 0, 16, 8, key="er_csp_sp")
        sm = st.slider(t("Solar Multiple (Feldgröße / Turbine)", "Solar multiple (field size / turbine)"), 1.0, 3.5, 2.2, 0.1, key="er_csp_sm")
        tage = st.radio(t("Wetter", "Weather"), [t("2 Sonnentage", "2 sunny days"), t("Sonne, dann Wolken", "sun, then clouds")],
                        key="er_csp_wetter", horizontal=True)
    std = np.arange(48)
    sonne = np.clip(np.sin((std % 24 - 6) / 13 * np.pi), 0, None) ** 1.2          # Profil 6–19 Uhr
    if tage != t("2 Sonnentage", "2 sunny days"):
        sonne[24:] *= 0.35
    waerme = sonne * sm                                                          # thermisch, in Turbinen-Volllast-Einheiten
    soc, strom, soc_v, dump = 0.0, [], [], []
    for q in waerme:
        direkt = min(q, 1.0)
        rest = q - direkt
        laden = min(rest, sp_h - soc)
        soc += laden
        entladen = min(1.0 - direkt, soc)
        soc -= entladen
        strom.append(direkt + entladen)
        soc_v.append(soc)
        dump.append(rest - laden)
    strom, soc_v, dump = np.array(strom), np.array(soc_v), np.array(dump)
    with s2:
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_scatter(x=std, y=waerme, name=t("Wärme vom Spiegelfeld", "Heat from mirror field"), line=dict(color="#f39c12", width=1),
                        fill="tozeroy", fillcolor="rgba(243,156,18,.2)")
        fig.add_scatter(x=std, y=np.minimum(sonne, 1.0), name=t("PV gleicher Leistung", "PV of same capacity"), line=dict(color="#7f8c8d", dash="dot"))
        fig.add_scatter(x=std, y=strom, name=t("Strom aus CSP", "Power from CSP"), line=dict(color="#c0392b", width=3))
        fig.add_bar(x=std, y=soc_v, name=t("Speicherfüllstand (h, rechts)", "Storage level (h, right)"), marker_color="rgba(142,68,173,.35)",
                    secondary_y=True)
        fig.update_yaxes(title_text=t("Leistung (Turbine = 1)", "Power (turbine = 1)"), range=[0, max(3.6, sm * 1.05)], secondary_y=False)
        fig.update_yaxes(title_text=t("Speicher (h)", "Storage (h)"), range=[0, max(sp_h, 1) * 1.1], showgrid=False, secondary_y=True)
        fig.update_xaxes(title_text=t("Stunde", "Hour"), tickvals=[0, 6, 12, 18, 24, 30, 36, 42, 48],
                         ticktext=["0", "6", "12", "18", "0", "6", "12", "18", "24"])
        fig.update_layout(height=360, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.25),
                          title=t("Zwei Tage: Sonne, Speicher, Strom", "Two days: sun, storage, power"))
        st.plotly_chart(fig, width="stretch")
    m = st.columns(4)
    m[0].metric(t("Betriebsstunden CSP", "CSP operating hours"), f"{int((strom > 0.05).sum())} / 48 h")
    m[1].metric(t("Betriebsstunden PV", "PV operating hours"), f"{int((sonne > 0.05).sum())} / 48 h")
    m[2].metric(t("Strom nach 20 Uhr", "Power after 8 pm"), f"{zahl(strom[(std % 24 >= 20) | (std % 24 < 6)].sum(), 1)} h")
    m[3].metric(t("Verworfene Wärme", "Dumped heat"), f"{zahl(dump.sum() / max(waerme.sum(), 1e-9) * 100)} %",
                help=t("Speicher voll – Spiegel werden aus dem Fokus gedreht.", "Storage full – mirrors are defocused."))
    st.caption(t("Probiere: Speicher auf 0 → CSP verhält sich wie PV. Großes Feld ohne Speicher → viel Wärme geht verloren. "
                 "Feld und Speicher passen zusammen: Solar Multiple ≈ 2–3 mit 8–15 h Speicher (z. B. Noor III, Marokko).",
                 "Try: storage at 0 → CSP behaves like PV. Large field without storage → much heat is lost. Field and storage "
                 "go together: solar multiple ≈ 2–3 with 8–15 h storage (e.g. Noor III, Morocco)."))

    st.subheader(t("Übung: Parabolrinnenkraftwerk – wie viel Spiegelfläche?", "Exercise: parabolic trough plant – how much mirror area?"))
    st.markdown(t("Spiegel bündeln die **Direktstrahlung** auf ein Absorberrohr, ein Thermoöl wird auf rund 400 °C erhitzt und "
                  "treibt über einen Dampfkreislauf eine Turbine an. Mit **thermischem Speicher** (Salzschmelze) läuft das "
                  "Kraftwerk auch nach Sonnenuntergang – ein Vorteil gegenüber PV.",
                  "Mirrors concentrate **direct radiation** onto an absorber tube; a thermal oil is heated to about 400 °C and "
                  "drives a turbine via a steam cycle. With **thermal storage** (molten salt) the plant keeps running after "
                  "sunset – an advantage over PV."))
    c1, c2 = st.columns([1, 1.5])
    with c1:
        p_csp = st.slider(t("Elektrische Leistung (MW)", "Electrical capacity (MW)"), 10, 500, 50, 10, key="er_pcsp")
        vls = st.slider(t("Volllaststunden mit Speicher (h/a)", "Full-load hours with storage (h/a)"), 1500, 6000, 3500, 100, key="er_vcsp")
        dni = st.slider(t("Direktnormalstrahlung (kWh/(m²·a))", "Direct normal irradiation (kWh/(m²·a))"), 1500, 3200, 2500, 50, key="er_dni")
        eta_csp = st.slider(t("Jahreswirkungsgrad Sonne → Strom (%)", "Annual efficiency sun → power (%)"), 8, 25, 15, key="er_ecsp") / 100
    e_gwh = p_csp * vls / 1000
    je_m2 = dni * eta_csp
    flaeche = e_gwh * 1e6 / je_m2
    with c2:
        m = st.columns(2)
        m[0].metric(t("a) Strom pro Jahr", "a) power per year"), f"{zahl(e_gwh)} GWh")
        m[1].metric(t("b) Strom je m² Spiegel", "b) power per m² mirror"), f"{zahl(je_m2)} kWh/a")
        m = st.columns(2)
        m[0].metric(t("c) Spiegelfläche", "c) mirror area"), f"{zahl(flaeche / 1e6, 2)} km²")
        m[1].metric(t("d) Fußballfelder (7.140 m²)", "d) football pitches (7,140 m²)"), zahl(flaeche / 7140))
    loesung([t(f"{p_csp} MW × {zahl(vls)} h = {zahl(e_gwh)} GWh", f"{p_csp} MW × {vls:,} h = {e_gwh:,.0f} GWh"),
             t(f"{zahl(dni)} kWh/m² × {zahl(eta_csp * 100)} % = {zahl(je_m2)} kWh/m²", f"{dni:,} kWh/m² × {eta_csp * 100:.0f} % = {je_m2:,.0f} kWh/m²"),
             t(f"{zahl(e_gwh)} GWh / {zahl(je_m2)} kWh/m² = {zahl(flaeche)} m²", f"{e_gwh:,.0f} GWh / {je_m2:,.0f} kWh/m² = {flaeche:,.0f} m²"),
             t(f"{zahl(flaeche)} / 7.140 ≈ {zahl(flaeche / 7140)} Fußballfelder", f"{flaeche:,.0f} / 7,140 ≈ {flaeche / 7140:,.0f} pitches")])

# ==============================================================================================
# 3  Wasserkraft
# ==============================================================================================
with tabs[2]:
    ARTEN = {t("🏞️ Laufwasser (Fluss)", "🏞️ Run-of-river"): "fluss",
             t("⛰️ Speicher: Turbinieren", "⛰️ Storage: generating"): "speicher",
             t("🔁 Pumpspeicher: Pumpen", "🔁 Pumped storage: pumping"): "pumpen"}
    art = st.segmented_control(t("Kraftwerkstyp", "Plant type"), list(ARTEN), default=list(ARTEN)[0], key="er_wtyp")
    schema(wasserkraft(ARTEN.get(art, "fluss")))
    st.subheader(t("Die drei Turbinentypen", "The three turbine types"))
    schema(turbinen())
    st.caption(t("Faustregel: Je größer die Fallhöhe und je kleiner der Durchfluss, desto eher Pelton; "
                 "flach und wasserreich → Kaplan; dazwischen Francis.",
                 "Rule of thumb: high head and small flow → Pelton; low head and lots of water → Kaplan; Francis in between."))
    st.subheader(t("Leistung eines Wasserkraftwerks", "Power of a hydro plant"))
    st.latex(r"P = \eta \cdot \rho \cdot g \cdot \dot V \cdot h")
    c1, c2 = st.columns([1, 1.5])
    with c1:
        q = st.number_input(t("Durchfluss V̇ (m³/s)", "Flow rate V̇ (m³/s)"), 0.1, 10000.0, 300.0, 10.0, key="er_q")
        h = st.number_input(t("Fallhöhe h (m)", "Head h (m)"), 1.0, 2000.0, 10.0, 1.0, key="er_h")
        eta_w = st.slider(t("Wirkungsgrad (%)", "Efficiency (%)"), 70, 95, 88, key="er_ew") / 100
        p_w = eta_w * RHO_W * G * q * h / 1e6
        st.metric(t("Leistung", "Power"), f"{zahl(p_w, 1)} MW")
        typ = ("Pelton" if h > 300 else "Francis" if h > 40 else "Kaplan")
        st.metric(t("typische Turbine", "typical turbine"), typ)
    with c2:
        fig = go.Figure()
        # Einsatzbereiche (grob, nach Herstellerkennfeldern): Durchfluss Q (m³/s) × Fallhöhe H (m)
        FELD = [("Kaplan", [(1.5, 2), (1000, 2), (1000, 25), (200, 70), (10, 70), (1.5, 30)], "#2e86c1"),
                ("Francis", [(0.5, 20), (2, 10), (800, 10), (800, 150), (80, 700), (2, 700), (0.5, 300)], "#16a085"),
                ("Pelton", [(0.05, 100), (5, 100), (50, 400), (50, 1800), (0.05, 1800)], "#8e44ad"),
                (t("Durchström (Ossberger)", "Cross-flow (Ossberger)"), [(0.03, 2), (10, 2), (10, 15), (1, 200), (0.03, 200)], "#d68910")]
        for name, pkt, farbe in FELD:
            xs_, ys_ = zip(*(pkt + [pkt[0]]))
            fig.add_scatter(x=xs_, y=ys_, fill="toself", mode="lines", name=name, line=dict(color=farbe, width=2), opacity=0.45)
        qq = np.logspace(-2, 3.3, 60)
        for p_mw in [0.1, 1, 10, 100, 1000]:
            hh = p_mw * 1e6 / (0.88 * RHO_W * G * qq)
            m_ = (hh > 1) & (hh < 2000)
            fig.add_scatter(x=qq[m_], y=hh[m_], mode="lines", line=dict(color="#7f8c8d", width=1, dash="dot"), showlegend=False,
                            hoverinfo="skip")
            fig.add_annotation(x=np.log10(qq[m_][-1] if m_.any() else 1), y=np.log10(max(hh[m_][-1], 1.2)) if m_.any() else 0,
                               text=f"{zahl(p_mw, 1 if p_mw < 1 else 0)} MW", showarrow=False, font=dict(size=10, color="#7f8c8d"),
                               xanchor="right", yanchor="bottom")
        for txt, x_, y_, farbe in [("Pelton", 0.4, 900, "#8e44ad"), ("Francis", 15, 120, "#16a085"), ("Kaplan", 150, 4, "#2e86c1"),
                                   (t("Durchström", "Cross-flow"), 0.15, 5, "#d68910")]:
            fig.add_annotation(x=np.log10(x_), y=np.log10(y_), text=f"<b>{txt}</b>", showarrow=False, font=dict(size=13, color=farbe))
        fig.add_scatter(x=[q], y=[h], mode="markers", marker=dict(size=16, color="#c0392b", symbol="x", line=dict(width=2, color="white")),
                        name=t("deine Anlage", "your plant"))
        layout(fig, 400, xaxis=dict(type="log", title=t("Durchfluss Q (m³/s, log.)", "Flow Q (m³/s, log)"), range=[-2, 3.3]),
               yaxis=dict(type="log", title=t("Fallhöhe H (m, log.)", "Head H (m, log)"), range=[0, 3.3]),
               title=t("Turbinen-Kennfeld: welche Turbine passt?", "Turbine map: which turbine fits?"))
        st.plotly_chart(fig, width="stretch")
        st.caption(t("Kaplan: Laufwasser, viel Wasser, wenig Gefälle · Francis: mittlere Fallhöhen, auch Pumpspeicher · "
                     "Pelton: Hochdruck im Gebirge, wenig Wasser. Deutschland 2025: 5,4 GW Wasserkraft, 17,8 TWh "
                     "(≈ 3.300 h), 9,9 GW Pumpspeicher.",
                     "Kaplan: run-of-river, lots of water, low head · Francis: medium heads, also pumped storage · "
                     "Pelton: high pressure in mountains, little water. Germany 2025: 5.4 GW hydro, 17.8 TWh (≈ 3,300 h), "
                     "9.9 GW pumped storage."))

    st.subheader(t("Übung (Fermi): Wie groß muss ein Pumpspeicher sein?", "Exercise (Fermi): how big must pumped storage be?"))
    st.latex(r"E = \rho \cdot g \cdot h \cdot V")
    c1, c2 = st.columns([1, 1.5])
    with c1:
        e_ps = st.slider(t("Speicherenergie (GWh)", "Stored energy (GWh)"), 0.5, 20.0, 1.0, 0.5, key="er_eps")
        h_ps = st.slider(t("Fallhöhe (m)", "Head (m)"), 50, 800, 300, 10, key="er_hps")
        tiefe = st.slider(t("nutzbare Beckentiefe (m)", "usable basin depth (m)"), 5, 50, 20, key="er_tps")
        eta_ps = st.slider(t("Wirkungsgrad Pumpen + Turbinieren (%)", "Efficiency pumping + generating (%)"), 60, 85, 75, key="er_eps2") / 100
    vol = e_ps * 3.6e12 / (RHO_W * G * h_ps)
    with c2:
        m = st.columns(2)
        m[0].metric(t("a) Wasservolumen", "a) water volume"), f"{zahl(vol / 1e6, 2)} Mio. m³" if de() else f"{vol / 1e6:.2f} million m³")
        m[1].metric(t("b) Beckenfläche", "b) basin area"), f"{zahl(vol / tiefe / 1e4, 1)} ha")
        m = st.columns(2)
        m[0].metric(t("Seitenlänge (quadratisch)", "side length (square)"), f"{zahl(np.sqrt(vol / tiefe))} m")
        m[1].metric(t("c) Strom zum Laden", "c) power to charge"), f"{zahl(e_ps / eta_ps, 2)} GWh")
        st.caption(t("Zum Vergleich: Ein großer Batteriespeicher mit 1 GWh passt auf wenige Hektar Fläche – Pumpspeicher "
                     "brauchen Gebirge und große Becken.",
                     "For comparison: a large 1 GWh battery fits on a few hectares – pumped storage needs mountains and "
                     "large basins."))

# ==============================================================================================
# 4  Meer
# ==============================================================================================
with tabs[3]:
    MEER = [t("🌊 Gezeitenkraftwerk", "🌊 Tidal power plant"), t("〰️ Wellenkraftwerke", "〰️ Wave power")]
    meer = st.segmented_control(t("Art", "Type"), MEER, default=MEER[0], key="er_meer") or MEER[0]
    schema(gezeiten() if meer == MEER[0] else wellen())
    if meer == MEER[1]:
        st.caption(t("Wellen tragen an der Atlantikküste im Mittel 30–70 kW je Meter Wellenfront. Genutzt wird die Auf- und "
                     "Abbewegung (Boje) oder der Luftdruck in einer Kammer (Wassersäule). Bisher nur Pilotanlagen, "
                     "z. B. Mutriku (Spanien, 0,3 MW).",
                     "Waves on the Atlantic coast carry on average 30–70 kW per metre of wave front. Devices use the "
                     "up-and-down motion (buoy) or air pressure in a chamber (water column). So far only pilot plants, "
                     "e.g. Mutriku (Spain, 0.3 MW)."))
    st.subheader(t("Übung: Gezeitenkraftwerk – wie viel Energie steckt im Tidenhub?",
                   "Exercise: tidal power plant – how much energy is in the tidal range?"))
    st.latex(r"E = \tfrac{1}{2}\,\rho\,g\,A\,h^2")
    c1, c2 = st.columns([1, 1.5])
    with c1:
        a_km2 = st.slider(t("Beckenfläche (km²)", "Basin area (km²)"), 1.0, 100.0, 20.0, 1.0, key="er_a_t")
        hub = st.slider(t("Tidenhub (m)", "Tidal range (m)"), 1.0, 15.0, 8.0, 0.5, key="er_hub")
        eta_t = st.slider(t("Gesamtwirkungsgrad (%)", "Overall efficiency (%)"), 10, 60, 30, key="er_et") / 100
        hh = st.number_input(t("Haushalt (kWh/a)", "Household (kWh/a)"), 1000, 10000, 3500, 100, key="er_hh")
    e_tide = 0.5 * 1025 * G * a_km2 * 1e6 * hub ** 2 / 3.6e9                  # MWh
    e_jahr = e_tide * 705
    with c2:
        m = st.columns(3)
        m[0].metric(t("a) je Tide", "a) per tide"), f"{zahl(e_tide)} MWh")
        m[1].metric(t("b) pro Jahr (705 Tiden)", "b) per year (705 tides)"), f"{zahl(e_jahr / 1e3)} GWh")
        m[2].metric(t("c) Haushalte", "c) households"), zahl(e_jahr * eta_t * 1000 / hh))
        hubs = np.linspace(1, 15, 60)
        fig = go.Figure(go.Scatter(x=hubs, y=0.5 * 1025 * G * a_km2 * 1e6 * hubs ** 2 / 3.6e9 * 705 * eta_t / 1e3,
                                   line=dict(color="#2e86c1", width=3)))
        fig.add_scatter(x=[hub], y=[e_jahr * eta_t / 1e3], mode="markers", marker=dict(size=12, color="#c0392b"))
        layout(fig, 260, xaxis_title=t("Tidenhub (m)", "Tidal range (m)"), yaxis_title=t("nutzbare Energie (GWh/a)", "usable energy (GWh/a)"),
               showlegend=False, title=t("Doppelter Tidenhub → vierfache Energie", "Double tidal range → four times the energy"))
        st.plotly_chart(fig, width="stretch")
    st.caption(t("Dichte Meerwasser 1.025 kg/m³. Beispiel: Gezeitenkraftwerk La Rance (Frankreich). Weitere Meerestechniken: "
                 "Wellenenergiewandler, Meeresströmungskraftwerke, Meereswärmekraftwerke (OTEC).",
                 "Sea water density 1,025 kg/m³. Example: La Rance tidal power plant (France). Other ocean technologies: wave "
                 "energy converters, tidal stream turbines, ocean thermal energy conversion (OTEC)."))

# ==============================================================================================
# 5  Biomasse
# ==============================================================================================
with tabs[4]:
    schema(biogas())
    c1, c2 = st.columns(2)
    with c1:
        st.subheader(t("Übung: Biogas – wie viel Fläche?", "Exercise: biogas – how much land?"))
        ertrag = st.slider(t("Silomais (t Frischmasse/(ha·a))", "Maize silage (t fresh matter/(ha·a))"), 20, 60, 45, key="er_mais")
        ausbeute = st.slider(t("Biogasausbeute (m³/t)", "Biogas yield (m³/t)"), 100, 250, 200, 5, key="er_aus")
        ch4 = st.slider(t("Methangehalt (%)", "Methane content (%)"), 45, 65, 53, key="er_ch4") / 100
        eta_bhkw = st.slider(t("η elektrisch BHKW (%)", "η electrical CHP unit (%)"), 30, 45, 40, key="er_bhkw") / 100
        p_bga = st.number_input(t("Anlagenleistung (kW_el)", "Plant capacity (kW_el)"), 50, 5000, 500, 50, key="er_pbga")
        vls_bga = st.slider(t("Volllaststunden (h/a)", "Full-load hours (h/a)"), 3000, 8500, 8000, 100, key="er_vbga")
        strom_ha = ertrag * ausbeute * ch4 * 9.97 * eta_bhkw                     # kWh_el je ha
        m = st.columns(3)
        m[0].metric(t("a) Strom je ha", "a) power per ha"), f"{zahl(strom_ha)} kWh")
        m[1].metric(t("b) Haushalte je ha", "b) households per ha"), zahl(strom_ha / 3500, 1))
        m[2].metric(t("c) Anbaufläche", "c) crop area"), f"{zahl(p_bga * vls_bga / strom_ha)} ha")
        st.caption(t(f"Zum Vergleich: 1 ha PV-Freifläche liefert rund 1.000 MWh/a – etwa {zahl(1e6 / strom_ha)}-mal so viel "
                     "Strom wie 1 ha Mais.",
                     f"For comparison: 1 ha of ground-mounted PV yields about 1,000 MWh/a – roughly {1e6 / strom_ha:.0f} times "
                     "as much power as 1 ha of maize."))
    with c2:
        st.subheader(t("Übung: Pelletheizung im Einfamilienhaus", "Exercise: pellet heating in a single-family house"))
        q_p = st.number_input(t("Wärmebedarf (kWh/a)", "Heat demand (kWh/a)"), 2000, 60000, 20000, 1000, key="er_qp")
        hu_p = st.number_input(t("Heizwert Pellets (kWh/kg)", "LHV pellets (kWh/kg)"), 4.0, 5.5, 4.8, 0.1, key="er_hup")
        eta_p = st.slider(t("Kesselwirkungsgrad (%)", "Boiler efficiency (%)"), 70, 100, 90, key="er_etap") / 100
        dichte = st.number_input(t("Schüttdichte (kg/m³)", "Bulk density (kg/m³)"), 500, 750, 650, 10, key="er_rho")
        preis_p = st.number_input(t("Pelletpreis (€/t)", "Pellet price (€/t)"), 150, 800, 400, 10, key="er_pp")
        kg = q_p / eta_p / hu_p
        m = st.columns(3)
        m[0].metric(t("a) Pellets", "a) pellets"), f"{zahl(kg)} kg")
        m[1].metric(t("b) Lager", "b) storage"), f"{zahl(kg / dichte, 1)} m³")
        m[2].metric(t("c) Kosten", "c) cost"), f"{zahl(kg / 1000 * preis_p)} €")
    st.subheader(t("Biogas im Energiesystem (Ende 2025)", "Biogas in the energy system (end of 2025)"))
    m = st.columns(4)
    m[0].metric(t("Anlagen mit Verstromung", "Plants with power generation"), "9.315" if de() else "9,315")
    m[1].metric(t("installierte Leistung", "installed capacity"), "6,8 GW" if de() else "6.8 GW")
    m[2].metric(t("Bemessungsleistung", "rated continuous output"), "3,3 GW" if de() else "3.3 GW")
    m[3].metric(t("Strom 2025", "Power 2025"), "29 TWh")
    st.caption(t("Fachverband Biogas, Branchenzahlen 2025. Die installierte Leistung ist etwa doppelt so hoch wie die "
                 "Dauerleistung – Anlagen können bei hoher Residuallast gezielt mehr liefern. Wärmenutzung und Substratwahl "
                 "(Gülle statt Mais) entscheiden über Effizienz und Klimawirkung.",
                 "Fachverband Biogas, industry figures 2025. Installed capacity is about twice the continuous output – plants "
                 "can deliver more at high residual load. Heat use and choice of substrate (manure instead of maize) decide on "
                 "efficiency and climate impact."))

    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        st.subheader(t("Brennholz: erst trocknen, dann heizen", "Firewood: dry first, then burn"))
        w = st.slider(t("Wassergehalt w (%)", "Water content w (%)"), 0, 60, 20, key="er_w") / 100
        ws = np.linspace(0, 0.6, 61)
        hu = 5.0 * (1 - ws) - 0.68 * ws            # kWh/kg; 0,68 kWh/kg Verdampfungswärme
        fig = go.Figure(go.Scatter(x=ws * 100, y=hu, line=dict(color="#8d6e63", width=3), showlegend=False))
        hu_w = 5.0 * (1 - w) - 0.68 * w
        fig.add_trace(go.Scatter(x=[w * 100], y=[hu_w], mode="markers+text", text=[f"{zahl(hu_w, 2)} kWh/kg"],
                                 textposition="top right", marker=dict(size=13, color="#5d4037"), showlegend=False))
        for x, txt in [(10, t("ofentrocken<br>gelagert", "kiln-dried<br>stored")), (20, t("2 Jahre<br>luftgetrocknet", "air-dried<br>2 years")),
                       (50, t("frisch<br>geschlagen", "freshly<br>cut"))]:
            fig.add_annotation(x=x, y=0.6, text=txt, showarrow=False, font=dict(size=11, color="#566573"))
        layout(fig, 340, xaxis_title=t("Wassergehalt (%)", "Water content (%)"),
               yaxis=dict(title=t("Heizwert (kWh/kg)", "Heating value (kWh/kg)"), range=[0, 5.5]))
        st.plotly_chart(fig, width="stretch")
        st.caption(t("H_u = H_u0 · (1 − w) − 0,68 kWh/kg · w, mit H_u0 ≈ 5 kWh/kg für trockenes Holz. Das Wasser muss erst "
                     "verdampfen – frisches Holz liefert weniger als die Hälfte. Nach Quaschning (2019), Kap. 12.",
                     "H_u = H_u0 · (1 − w) − 0.68 kWh/kg · w, with H_u0 ≈ 5 kWh/kg for dry wood. The water has to evaporate "
                     "first – fresh wood delivers less than half. After Quaschning (2019), ch. 12."))
    with c2:
        st.subheader(t("Wie weit fährt ein Auto mit 1 Hektar?", "How far does a car go on 1 hectare?"))
        # Kraftstoff je ha in Liter Dieseläquivalent (FNR), PV: Freifläche ≈ 1.000 MWh/ha·a
        HA = [(t("Pflanzenöl (Raps)", "Vegetable oil (rapeseed)"), 1480, "#c5e1a5"),
              (t("Biodiesel (Raps)", "Biodiesel (rapeseed)"), 1550, "#aed581"),
              (t("Bioethanol (Weizen)", "Bioethanol (wheat)"), 1660, "#9ccc65"),
              (t("BtL (synthetisch)", "BtL (synthetic)"), 4030, "#7cb342"),
              (t("Biomethan (Mais)", "Biomethane (maize)"), 4970, "#558b2f")]
        verbr = st.slider(t("Verbrenner (l/100 km)", "Combustion car (l/100 km)"), 4.0, 9.0, 6.0, 0.5, key="er_lkm")
        ev_v = st.slider(t("E-Auto (kWh/100 km)", "EV (kWh/100 km)"), 12, 25, 18, key="er_evkm")
        km = [(nm, l / verbr * 100, f) for nm, l, f in HA] + [(t("PV-Freifläche → E-Auto", "Ground-mounted PV → EV"),
                                                              1_000_000 / ev_v * 100, "#f2b705")]
        fig = go.Figure(go.Bar(y=[k[0] for k in km], x=[k[1] / 1000 for k in km], orientation="h",
                               marker_color=[k[2] for k in km], text=[f"{zahl(k[1] / 1000)} Tsd. km" if de() else f"{k[1] / 1000:,.0f}k km" for k in km],
                               textposition="outside", cliponaxis=False))
        layout(fig, 340, xaxis=dict(title=t("Tausend km pro Hektar und Jahr", "thousand km per hectare and year")),
               yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig, width="stretch")
        st.caption(t(f"Die PV-Fläche bringt das E-Auto rund {zahl(km[-1][1] / km[1][1])}-mal so weit wie Biodiesel vom selben Acker. "
                     "Kraftstofferträge: FNR, nach Quaschning (2019), Abb. 12.20; PV ≈ 1.000 MWh je ha und Jahr.",
                     f"PV land takes the EV about {km[-1][1] / km[1][1]:.0f} times as far as biodiesel from the same field. "
                     "Fuel yields: FNR, after Quaschning (2019), fig. 12.20; PV ≈ 1,000 MWh per ha and year."))

# ==============================================================================================
# 6  Geothermie
# ==============================================================================================
with tabs[5]:
    schema(geothermie())
    st.subheader(t("Geothermisches Heizwerk: Wie viel Wärme liefert eine Bohrung?",
                   "Geothermal heating plant: how much heat does a well deliver?"))
    st.latex(r"\dot Q = \dot m \cdot c_p \cdot (T_\text{Förder} - T_\text{Rückgabe})")
    c1, c2 = st.columns([1, 1.5])
    with c1:
        fl = st.slider(t("Förderrate (l/s)", "Flow rate (l/s)"), 10, 200, 100, 5, key="er_fl")
        t_f = st.slider(t("Fördertemperatur (°C)", "Production temperature (°C)"), 40, 180, 120, 5, key="er_tf")
        t_r = st.slider(t("Rückgabetemperatur (°C)", "Reinjection temperature (°C)"), 20, 80, 55, 5, key="er_tr")
        vls_g = st.slider(t("Volllaststunden Wärme (h/a)", "Heat full-load hours (h/a)"), 2000, 7000, 4500, 100, key="er_vg")
    q_mw = fl * 4.18 * max(0, t_f - t_r) / 1000
    eta_c = 1 - (t_r + 273.15) / (t_f + 273.15)
    with c2:
        m = st.columns(3)
        m[0].metric(t("Wärmeleistung", "Heat output"), f"{zahl(q_mw, 1)} MW_th")
        m[1].metric(t("Wärme pro Jahr", "Heat per year"), f"{zahl(q_mw * vls_g / 1000, 1)} GWh")
        m[2].metric(t("Haushalte (15 MWh/a)", "Households (15 MWh/a)"), zahl(q_mw * vls_g / 15))
        st.metric(t("Carnot-Grenze für Strom", "Carnot limit for power"), f"{zahl(eta_c * 100, 1)} %",
                  t("real ≈ 10 % – Geothermie ist vor allem eine Wärmequelle", "real ≈ 10 % – geothermal is mainly a heat source"),
                  delta_color="off")
        st.caption(t("Deutschland 2026: 442 MW thermisch, 47 MW elektrisch aus tiefer Geothermie; 18 Anlagen im Bau, 178 in "
                     "Planung – vor allem in Bayern (Malm) und am Oberrhein (Bundesverband Geothermie).",
                     "Germany 2026: 442 MW thermal, 47 MW electrical from deep geothermal; 18 plants under construction, 178 "
                     "planned – mainly in Bavaria (Malm) and the Upper Rhine (German Geothermal Association)."))
    st.subheader(t("Je tiefer, desto heißer", "The deeper, the hotter"))
    c1, c2 = st.columns([1, 2])
    with c1:
        grad = st.slider(t("Temperaturgradient (K je 100 m)", "Temperature gradient (K per 100 m)"), 2.0, 6.0, 3.0, 0.5, key="er_grad",
                         help=t("Normal ≈ 3 K/100 m. Oberrheingraben und Teile des Molassebeckens deutlich mehr.",
                                "Normal ≈ 3 K/100 m. Upper Rhine Graben and parts of the Molasse basin considerably more."))
        tiefe = st.slider(t("Bohrtiefe (m)", "Drilling depth (m)"), 100, 6000, 3000, 100, key="er_tiefe")
        t_tiefe = 10 + grad * tiefe / 100
        st.metric(t("Temperatur in dieser Tiefe", "Temperature at this depth"), f"{zahl(t_tiefe)} °C")
        st.caption(t("Oberflächennah (bis ≈ 400 m): zu kalt zum Heizen – nur mit Wärmepumpe. Ab ≈ 60 °C direkt ins "
                     "Wärmenetz. Strom lohnt erst ab ≈ 120 °C.",
                     "Near-surface (to ≈ 400 m): too cold for heating – only with a heat pump. From ≈ 60 °C directly into a "
                     "heating network. Power only pays off from ≈ 120 °C."))
    with c2:
        zz = np.linspace(0, 6000, 121)
        fig = go.Figure()
        for g_, nm, farbe in [(3.0, t("normal (3 K/100 m)", "normal (3 K/100 m)"), "#7f8c8d"),
                              (grad, t("eingestellt", "selected"), "#c0392b")]:
            fig.add_scatter(x=10 + g_ * zz / 100, y=zz, mode="lines", name=nm, line=dict(color=farbe, width=3,
                            dash="dot" if nm != t("eingestellt", "selected") else "solid"))
        for t0, t1, nm, farbe in [(0, 25, t("Wärmepumpe", "Heat pump"), "rgba(52,152,219,.15)"),
                                  (60, 120, t("Wärmenetz", "District heating"), "rgba(230,126,34,.15)"),
                                  (120, 250, t("Strom + Wärme", "Power + heat"), "rgba(192,57,43,.12)")]:
            fig.add_vrect(x0=t0, x1=t1, fillcolor=farbe, line_width=0, annotation_text=nm, annotation_position="top left")
        fig.add_scatter(x=[t_tiefe], y=[tiefe], mode="markers", marker=dict(size=14, color="#c0392b"), showlegend=False)
        layout(fig, 380, xaxis=dict(title=t("Temperatur (°C)", "Temperature (°C)"), range=[0, 250]),
               yaxis=dict(title=t("Tiefe (m)", "Depth (m)"), autorange="reversed"))
        st.plotly_chart(fig, width="stretch")
    st.caption(t("Im Oberrheingraben werden in 3.000 m über 150 °C erreicht. Nach Quaschning, Regenerative Energiesysteme "
                 "(2021), Kap. 8.",
                 "In the Upper Rhine Graben more than 150 °C is reached at 3,000 m. After Quaschning, Regenerative "
                 "Energiesysteme (2021), ch. 8."))
    with st.expander(t("👥 Rollenspiel: Geothermie-Heizwerk – bohren oder nicht?", "👥 Role play: geothermal heating plant – drill or not?")):
        st.markdown(t(
            "Eine Stadt im Alpenvorland plant ein geothermisches Heizwerk mit Fernwärmenetz. Rollen: Stadtwerke, "
            "Bürgerinitiative, Umweltamt, Geologin, Kämmerer, Landwirt. Jede Gruppe legt einen Entscheidungsvorschlag mit je "
            "zwei Pro- und Contra-Argumenten vor.\n\n"
            "*Hilfen:* Fündigkeitsrisiko (die Bohrung findet nicht genug heißes Wasser) · ein Wärmenetz braucht hohe "
            "Anschlussdichte · Alternativen: Wärmepumpen, Biomasse, Gas · Wer trägt das finanzielle Risiko?",
            "A town in the Alpine foothills plans a geothermal heating plant with a district heating network. Roles: municipal "
            "utility, citizens' initiative, environmental agency, geologist, treasurer, farmer. Each group presents a decision "
            "proposal with two pro and two con arguments.\n\n"
            "*Hints:* exploration risk (the well does not find enough hot water) · a heat network needs high connection "
            "density · alternatives: heat pumps, biomass, gas · who bears the financial risk?"))

# ==============================================================================================
# 7  Vergleich
# ==============================================================================================
with tabs[6]:
    st.subheader(t("Vergleich der Technologien: Deutschland 2025", "Comparison of technologies: Germany 2025"))
    vg = pd.DataFrame({
        t("Technologie", "Technology"): ["Photovoltaik" if de() else "Photovoltaics", t("Wind an Land", "Onshore wind"),
                                         t("Wind auf See", "Offshore wind"), t("Wasserkraft", "Hydro"), t("Biomasse", "Biomass")],
        t("Leistung Ende 2025", "Capacity end of 2025"): ["118 GW (DC)", "68,2 GW", "9,7 GW", t("5,4 GW (+ 9,9 GW Pumpspeicher)", "5.4 GW (+ 9.9 GW pumped storage)"), "9,0 GW"],
        t("Erzeugung 2025", "Generation 2025"): ["≈ 87 TWh", "106 TWh", "26,1 TWh", "17,8 TWh", "≈ 36 TWh"],
        "h": [800, 1600, 2750, 3300, 4000],
        t("Charakter", "Character"): [t("fluktuierend, tagesperiodisch", "fluctuating, daily cycle"),
                                      t("fluktuierend, im Winter stärker", "fluctuating, stronger in winter"),
                                      t("fluktuierend, hohe Auslastung", "fluctuating, high utilisation"),
                                      t("regelbar, Speicher möglich", "dispatchable, storage possible"),
                                      t("regelbar, speicherbar, Wärme", "dispatchable, storable, heat")]})
    if not de():
        for c in vg.columns[1:3]:
            vg[c] = vg[c].str.replace(",", ".")
    c1, c2 = st.columns([1.6, 1])
    with c1:
        st.dataframe(vg.rename(columns={"h": t("Auslastung (rechn.)", "Utilisation (calc.)")}).style.format(
            {t("Auslastung (rechn.)", "Utilisation (calc.)"): lambda v: f"≈ {zahl(v)} h"}), hide_index=True, width="stretch")
        st.caption(t("Quellen laut Folie: Energy-Charts (Fraunhofer ISE), Fachverband Biogas u. a.",
                     "Sources per slide: Energy-Charts (Fraunhofer ISE), Fachverband Biogas et al."))
    with c2:
        fig = go.Figure(go.Bar(y=vg.iloc[:, 0], x=vg["h"], orientation="h",
                               marker_color=["#f2b705", "#4fb3e8", "#2f5aa8", "#2e86c1", "#2e8b57"],
                               text=[f"{zahl(v)} h" for v in vg["h"]], textposition="outside", cliponaxis=False))
        layout(fig, 300, xaxis=dict(range=[0, 5000], title=t("Volllaststunden", "Full-load hours")), yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig, width="stretch")
    st.subheader(t("Welt 2025", "World 2025"))
    welt = pd.DataFrame({
        t("Technologie", "Technology"): ["Solar (PV + CSP)", "Wind", t("Wasserkraft", "Hydro"),
                                         t("Biomasse, Geothermie, Sonstige", "Biomass, geothermal, other")],
        t("Leistung", "Capacity"): ["≈ 2.400 GW", "≈ 1.290 GW", "≈ 1.300 GW", "≈ 170 GW"],
        t("Zubau 2025", "Additions 2025"): ["+ 511 GW", "+ 159 GW", "+ 18 GW", "+ 4 GW"],
        t("Erzeugung", "Generation"): ["2.778 TWh", "2.715 TWh", "4.437 TWh", "≈ 800 TWh"],
        t("Anteil Weltstrom", "Share of world power"): ["8,7 %", "8,5 %", "14 %", "–"]})
    if not de():
        for c in welt.columns[1:]:
            welt[c] = welt[c].str.replace(".", "§").str.replace(",", ".").str.replace("§", ",")
    st.dataframe(welt, hide_index=True, width="stretch")

# ==============================================================================================
# 8  Netz & Speicher
# ==============================================================================================
with tabs[7]:
    st.subheader(t("Residuallast: Was Wind und PV nicht decken", "Residual load: what wind and PV do not cover"))
    st.latex(r"\text{Residuallast}(t) = \text{Verbrauch}(t) - \text{PV}(t) - \text{Wind}(t)")
    prof = profile()
    c1, c2 = st.columns([1, 2.4])
    with c1:
        g_pv = st.slider("PV (GW)", 0, 500, 118, 5, key="er_gpv")
        g_won = st.slider(t("Wind an Land (GW)", "Onshore wind (GW)"), 0, 300, 68, 2, key="er_gwon")
        g_woff = st.slider(t("Wind auf See (GW)", "Offshore wind (GW)"), 0, 80, 10, 1, key="er_gwoff")
        sonst = st.slider(t("Biomasse + Wasser (GW, konstant)", "Biomass + hydro (GW, constant)"), 0.0, 15.0, 6.0, 0.5, key="er_sonst")
    last = prof["last_mw"].to_numpy() / 1000
    ee = g_pv * prof["cf_pv"].to_numpy() + g_won * prof["cf_wind_on"].to_numpy() + g_woff * prof["cf_wind_off"].to_numpy() + sonst
    rl = last - ee
    with c2:
        fig = go.Figure()
        fig.add_scatter(x=np.arange(1, 8761), y=np.sort(rl)[::-1], fill="tozeroy", line=dict(color="#2c3e50", width=2),
                        name=t("Residuallast", "Residual load"))
        fig.add_hline(y=0, line_color="grey")
        layout(fig, 340, xaxis_title=t("Stunden des Jahres (sortiert)", "Hours of the year (sorted)"), yaxis_title="GW",
               title=t("Dauerlinie der Residuallast (Lastprofil 2017)", "Duration curve of residual load (load profile 2017)"))
        st.plotly_chart(fig, width="stretch")
    m = st.columns(4)
    m[0].metric(t("EE-Anteil (ohne Speicher)", "RE share (without storage)"), f"{zahl(np.minimum(ee, last).sum() / last.sum() * 100)} %")
    m[1].metric(t("Stunden mit Überschuss", "Hours with surplus"), zahl((rl < 0).sum()))
    m[2].metric(t("Überschuss gesamt", "Total surplus"), f"{zahl(-rl[rl < 0].sum() / 1000, 1)} TWh")
    m[3].metric(t("höchste Residuallast", "peak residual load"), f"{zahl(rl.max(), 1)} GW")
    st.caption(t("Positive Residuallast müssen regelbare Kraftwerke, Speicher, Importe oder Lastmanagement decken; Überschüsse "
                 "lassen sich speichern, exportieren, in Wärme oder Wasserstoff umwandeln – oder werden abgeregelt. Wie das am "
                 "Strommarkt aussieht, zeigt **Strommärkte → Dispatch-Simulation** (mit Batterie und Lastmanagement).",
                 "Positive residual load must be covered by dispatchable plants, storage, imports or demand response; surpluses "
                 "can be stored, exported, converted into heat or hydrogen – or are curtailed. How this looks on the power market "
                 "is shown in **Electricity markets → dispatch simulation** (with battery and demand response)."))
    st.subheader(t("Speichertechnologien", "Storage technologies"))
    st.dataframe(pd.DataFrame({
        t("Zeitskala", "Time scale"): [t("Kurzfrist (Sekunden bis Stunden)", "Short term (seconds to hours)"),
                                       t("Mittelfrist (Stunden bis Tage)", "Medium term (hours to days)"),
                                       t("Langfrist (Wochen bis Saison)", "Long term (weeks to season)"), t("Wärme", "Heat")],
        t("Technologien", "Technologies"): [t("Schwungrad, Kondensatoren/Spulen, Batterien", "flywheel, capacitors/coils, batteries"),
                                            t("Pumpspeicher, Druckluft, elektrothermische Speicher", "pumped hydro, compressed air, electro-thermal storage"),
                                            t("Wasserstoff und Methanisierung", "hydrogen and methanation"),
                                            t("Warmwasserspeicher, thermoaktive Bauteile", "hot water tanks, thermally activated building parts")]}),
        hide_index=True, width="stretch")
    st.caption(t("Dazu „virtuelle Speicher“: Power-to-Heat, flexible Gaskraftwerke, E-Autos und andere Smart-Grid-Elemente.",
                 "Plus “virtual storage”: power-to-heat, flexible gas plants, EVs and other smart-grid elements."))

# ==============================================================================================
# 9  Quiz
# ==============================================================================================
with tabs[8]:
    st.page_link("seiten/quiz.py", label=t("Zum Live-Quiz und allen Fragen", "To the live quiz and all questions"), icon="🎯")
    selbsttest(["erneuerbare"], key="er_quiz")

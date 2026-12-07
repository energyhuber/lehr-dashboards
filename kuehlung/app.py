"""Kühlvarianten im Vergleich – Lehr-Dashboard für Building and Urban Energy Systems.

Stündliche Gebäudesimulation Mai–September (Rechenkern sim.py) für vier Varianten:
Basis · passive Kühlung · PV + Kompressionskälte · Fernwärme + Absorptionskälte.
Reiter: Woche · Sommer · Kosten & CO₂ · Modell & Aufgaben
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import sim

KURS = bool(st.session_state.get("kurs_modus"))
if not KURS:
    st.set_page_config(page_title="Kühlvarianten im Vergleich", page_icon="🧊", layout="wide")
if KURS:
    LANG = st.session_state.get("kurs_lang", "Deutsch")
else:
    LANG = st.sidebar.radio("Sprache / Language", ["Deutsch", "English"], horizontal=True)
DE = LANG == "Deutsch"


def t(de: str, en: str) -> str:
    return de if DE else en


def zahl(x: float, nk: int = 0) -> str:
    s = f"{x:,.{nk}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if DE else s


FARBEN = ("#8a8a83", "#2160b5", "#d19400", "#c0391f")
NAMEN = (t("Basis", "Baseline"), t("Passiv", "Passive"),
         t("PV + Kompression", "PV + compression"), t("Fernwärme + Absorption", "District heat + absorption"))
START = date(2026, 5, 1)
START_DT = datetime(2026, 5, 1)
WT = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"] if DE else ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
D = sim.Param()

# ------------------------------------------------------------------ Eingaben
sb = st.sidebar
if sb.button(t("Zurücksetzen", "Reset"), use_container_width=True):
    for k in list(st.session_state.keys()):
        if k.startswith("k_"):
            del st.session_state[k]

sb.header(t("Gebäude", "Building"))
nutzung = sb.selectbox(t("Nutzung", "Use"), ["buero", "wohnen"], key="k_nutzung",
                       format_func=lambda v: {"buero": t("Büro (Mo–Fr 7–18 Uhr)", "Office (Mon–Fri 7–18 h)"),
                                              "wohnen": t("Wohnen (ganztägig)", "Residential (all day)")}[v])
flaeche = sb.slider(t("Nettogrundfläche (m²)", "Net floor area (m²)"), 50, 1000, int(D.flaeche), 10, key="k_flaeche")
fenster = sb.slider(t("Fensterfläche (% der Grundfläche)", "Window area (% of floor area)"), 10, 60,
                    int(D.fensteranteil), 1, key="k_fenster")
g = sb.slider(t("g-Wert Verglasung", "Glazing g-value"), 0.25, 0.80, D.g, 0.05, key="k_g")
masse = sb.selectbox(t("Speichermasse", "Thermal mass"), list(sim.MASSE), index=1, key="k_masse",
                     format_func=lambda v: {"leicht": t("leicht", "light"), "mittel": t("mittel", "medium"),
                                            "schwer": t("schwer", "heavy")}[v])
last = sb.slider(t("Interne Lasten in Nutzung (W/m²)", "Internal gains during use (W/m²)"), 2, 30,
                 12 if nutzung == "buero" else 4, 1, key=f"k_last_{nutzung}")
klima = sb.selectbox(t("Klima", "Climate"), [0.0, 1.5, 3.0], key="k_klima",
                     format_func=lambda v: {0.0: t("heute", "today"), 1.5: t("+1,5 K (um 2050)", "+1.5 K (around 2050)"),
                                            3.0: t("+3 K (um 2080)", "+3 K (around 2080)")}[v])

sb.header(t("Passive Maßnahmen", "Passive measures"))
schutz = sb.selectbox(t("Sonnenschutz", "Solar shading"), list(sim.FC), index=2, key="k_schutz",
                      format_func=lambda v: {"keiner": t("keiner", "none"), "innen": t("innen (F_C 0,65)", "internal (F_C 0.65)"),
                                             "aussen": t("außen (F_C 0,25)", "external (F_C 0.25)")}[v])
nacht = sb.slider(t("Nachtlüftung 22–6 Uhr (1/h)", "Night ventilation 22–6 h (1/h)"), 0.0, 8.0, D.nachtlueftung, 0.5,
                  key="k_nacht")
glas = sb.checkbox(t("Sonnenschutzglas (g = 0,35)", "Solar control glass (g = 0.35)"), key="k_glas")
effi = sb.checkbox(t("Effiziente Geräte und Beleuchtung (−30 % interne Lasten)",
                     "Efficient equipment and lighting (−30 % internal gains)"), key="k_effi")
kombi = sb.checkbox(t("Passive Maßnahmen auch bei den aktiven Varianten", "Apply passive measures to the active variants too"),
                    key="k_kombi")

sb.header(t("Aktive Kühlung", "Active cooling"))
soll = sb.slider(t("Sollwert Raumtemperatur (°C)", "Room temperature set point (°C)"), 22.0, 28.0, D.sollwert, 0.5,
                 key="k_soll")
kaelte = sb.slider(t("Installierte Kälteleistung (W/m²)", "Installed cooling capacity (W/m²)"), 20, 150,
                   int(D.kaelte_wm2), 5, key="k_kaelte")
kwp = sb.slider(t("PV-Leistung (kWp)", "PV capacity (kWp)"), 0, 200, int(D.pv_kwp), 5, key="k_kwp")
vorlauf = sb.slider(t("Vorlauftemperatur Fernwärme (°C)", "District heating supply temperature (°C)"), 65, 100,
                    int(D.vorlauf), 1, key="k_vl")

with sb.expander(t("Preise, CO₂ und Investitionen", "Prices, CO₂ and investment")):
    def zahlfeld(de, en, wert, schritt, key):
        return st.number_input(t(de, en), min_value=0.0, value=float(wert), step=schritt, key=key, format="%.2f"
                               if schritt < 1 else "%.0f")
    pr_strom = zahlfeld("Strompreis (€/kWh)", "Electricity price (€/kWh)", D.preis_strom, 0.01, "k_ps")
    pr_einsp = zahlfeld("Einspeisevergütung (€/kWh)", "Feed-in tariff (€/kWh)", D.verguetung, 0.01, "k_pe")
    pr_fw = zahlfeld("Fernwärmepreis Sommer (€/kWh)", "District heat price, summer (€/kWh)", D.preis_fw, 0.01, "k_pf")
    co2_strom = zahlfeld("CO₂ Netzstrom (kg/kWh)", "CO₂ grid electricity (kg/kWh)", D.co2_strom, 0.01, "k_cs")
    co2_fw = zahlfeld("CO₂ Fernwärme Sommer (kg/kWh)", "CO₂ district heat, summer (kg/kWh)", D.co2_fw, 0.01, "k_cf")
    i_kkm = zahlfeld("Kompressionskälte (€/kW)", "Compression chiller (€/kW)", D.inv_kkm, 10.0, "k_ik")
    i_akm = zahlfeld("Absorptionskälte inkl. Rückkühlung (€/kW)", "Absorption chiller incl. heat rejection (€/kW)",
                     D.inv_akm, 10.0, "k_ia")
    i_pv = zahlfeld("PV-Anlage (€/kWp)", "PV system (€/kWp)", D.inv_pv, 10.0, "k_ip")
    i_ssa = zahlfeld("Außenliegender Sonnenschutz (€/m² Fenster)", "External shading (€/m² window)", D.inv_ss_aussen,
                     10.0, "k_isa")
    i_ssi = zahlfeld("Innenliegender Sonnenschutz (€/m² Fenster)", "Internal shading (€/m² window)", D.inv_ss_innen,
                     10.0, "k_isi")
    i_glas = zahlfeld("Sonnenschutzglas, Mehrkosten (€/m² Fenster)", "Solar control glass, extra (€/m² window)",
                      D.inv_glas, 10.0, "k_ig")
    i_nacht = zahlfeld("Nachtlüftung, Fensterantriebe (€/m² NGF)", "Night ventilation, actuators (€/m² floor)",
                       D.inv_nacht, 1.0, "k_in")
    st.caption(t("Annuität 4 %, 20 Jahre", "Annuity 4 %, 20 years"))

P = sim.Param(nutzung=nutzung, flaeche=flaeche, fensteranteil=fenster, g=g, masse=masse, interne_last=last,
              klima=klima, sonnenschutz=schutz, nachtlueftung=nacht, sonnenschutzglas=glas, effizient=effi,
              passiv_bei_aktiv=kombi, sollwert=soll, kaelte_wm2=kaelte, pv_kwp=kwp, vorlauf=vorlauf,
              preis_strom=pr_strom, verguetung=pr_einsp, preis_fw=pr_fw, co2_strom=co2_strom, co2_fw=co2_fw,
              inv_kkm=i_kkm, inv_akm=i_akm, inv_pv=i_pv, inv_ss_aussen=i_ssa, inv_ss_innen=i_ssi, inv_glas=i_glas,
              inv_nacht=i_nacht)


@st.cache_data(show_spinner=False, max_entries=64)
def berechne(p: dict, namen: tuple):
    return sim.rechne(sim.Param(**p), namen)


W, E = berechne(asdict(P), NAMEN)
GRENZ = P.grenzwert

# ------------------------------------------------------------------ Kopf mit Befund
st.title(t("🧊 Kühlvarianten im Vergleich", "🧊 Comparing cooling options"))
st.caption(t("Stündliche Gebäudesimulation 1. Mai – 30. September: Wie warm wird es ohne Maßnahmen, mit passiver Kühlung, "
             "mit PV + Kompressionskälte und mit Fernwärme + Absorptionskälte?",
             "Hourly building simulation 1 May – 30 September: how warm does it get without measures, with passive cooling, "
             "with PV + compression cooling and with district heat + absorption cooling?"))

pas = E[1]
ok = [i for i in (2, 3) if E[i].kh <= GRENZ]
if pas.kh <= GRENZ:
    befund = t(f"Passive Kühlung reicht hier: {zahl(pas.kh)} Kh bei einem Grenzwert von {zahl(GRENZ)} Kh – ohne Kälteanlage.",
               f"Passive cooling is enough here: {zahl(pas.kh)} Kh against a limit of {zahl(GRENZ)} Kh – no chiller needed.")
    st.success(befund)
elif ok:
    a = min(ok, key=lambda i: E[i].jahr)
    b = min(ok, key=lambda i: E[i].co2)
    rest = (t(f"{NAMEN[a]} ist am günstigsten und verursacht am wenigsten CO₂.",
              f"{NAMEN[a]} is cheapest and has the lowest CO₂.") if a == b else
            t(f"{NAMEN[a]} ist am günstigsten, {NAMEN[b]} verursacht am wenigsten CO₂.",
              f"{NAMEN[a]} is cheapest, {NAMEN[b]} has the lowest CO₂."))
    st.warning(t(f"Passiv allein reicht nicht ({zahl(pas.kh)} Kh > {zahl(GRENZ)} Kh). ",
                 f"Passive measures alone are not enough ({zahl(pas.kh)} Kh > {zahl(GRENZ)} Kh). ") + rest)
else:
    st.error(t(f"Keine Variante hält den Grenzwert von {zahl(GRENZ)} Kh ein – Kälteleistung erhöhen, Sollwert senken "
               "oder passive Maßnahmen mit der Kühlung kombinieren.",
               f"No option meets the limit of {zahl(GRENZ)} Kh – increase cooling capacity, lower the set point "
               "or combine passive measures with cooling."))

cols = st.columns(4)
for i, (c, e) in enumerate(zip(cols, E)):
    c.markdown(f"<div style='border-top:5px solid {FARBEN[i]};padding-top:6px;font-weight:600'>{e.name}</div>",
               unsafe_allow_html=True)
    c.metric(t("Überhitzung > 26 °C", "Overheating > 26 °C"), f"{zahl(e.kh)} Kh",
             t("erfüllt", "meets limit") if e.kh <= GRENZ else t("nicht erfüllt", "fails limit"),
             delta_color="normal" if e.kh <= GRENZ else "inverse")
    c.caption(t(f"max. {zahl(e.tmax, 1)} °C in der Nutzung · {zahl(e.jahr)} €/a · {zahl(e.co2 / 1000, 2)} t CO₂",
                f"max {zahl(e.tmax, 1)} °C during use · {zahl(e.jahr)} €/a · {zahl(e.co2 / 1000, 2)} t CO₂"))

tab1, tab2, tab3, tab4 = st.tabs([t("Woche", "Week"), t("Sommer", "Summer"), t("Kosten & CO₂", "Cost & CO₂"),
                                  t("Modell & Aufgaben", "Model & tasks")])


def tag_label(d: int) -> str:
    dt = START + timedelta(days=d)
    return f"{WT[sim.wochentag(d)]} {dt.day}.{dt.month}." if DE else f"{WT[sim.wochentag(d)]} {dt.day}/{dt.month}"


LAYOUT = dict(margin=dict(l=10, r=10, t=40, b=10), hovermode="x unified", template="plotly_white",
              legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))


def zeige(fig: go.Figure, ort=st) -> None:
    """Titel über die Legende setzen, damit sich nichts überlappt."""
    if fig.layout.title.text:
        fig.update_layout(title=dict(y=0.98, yanchor="top", x=0, xanchor="left"), margin=dict(t=95))
    ort.plotly_chart(fig, use_container_width=True)

# ------------------------------------------------------------------ Woche
with tab1:
    d0 = st.select_slider(t("Woche ab", "Week starting"), options=list(range(sim.TAGE - 6)),
                          value=sim.HITZEWELLE_START, format_func=tag_label, key="woche")
    sl = slice(d0 * 24, d0 * 24 + 168)
    x = [START_DT + timedelta(days=d0, hours=h + 0.5) for h in range(168)]
    f = go.Figure()
    if P.nutzung == "buero":
        for k in range(7):
            if sim.wochentag(d0 + k) < 5:
                a = START_DT + timedelta(days=d0 + k, hours=7)
                f.add_vrect(x0=a, x1=a + timedelta(hours=11), fillcolor="#ecece7", opacity=0.6, line_width=0, layer="below")
    f.add_hline(y=26, line=dict(color="#c0391f", dash="dash", width=1.2),
                annotation_text="26 °C", annotation_position="top left")
    f.add_trace(go.Scatter(x=x, y=W["To"][sl], name=t("Außenluft", "Outdoor air"),
                           line=dict(color="#555", width=1.2, dash="dot")))
    for i in (0, 1, 2, 3):
        f.add_trace(go.Scatter(x=x, y=E[i].Ti[sl], name=NAMEN[i],
                               line=dict(color=FARBEN[i], width=3 if i == 2 else 2.2, dash="dash" if i == 3 else None)))
    f.update_layout(height=420, yaxis_title="°C", **LAYOUT)
    zeige(f, st)
    st.caption(t("Grau hinterlegt: Nutzungszeit Büro. Beide aktiven Varianten halten denselben Sollwert – ihre Linien liegen "
                 "übereinander (Absorption gestrichelt).",
                 "Grey bands: office hours. Both active options hold the same set point – their lines coincide "
                 "(absorption dashed)."))

    e2, e3 = E[2], E[3]
    f2 = go.Figure()
    f2.add_trace(go.Scatter(x=x, y=e2.pv[sl], name=t("PV-Erzeugung", "PV output"), fill="tozeroy",
                            line=dict(color=FARBEN[2], width=0.5), fillcolor="rgba(209,148,0,0.22)"))
    f2.add_trace(go.Scatter(x=x, y=e2.Qc[sl], name=t("Kühllast (thermisch)", "Cooling load (thermal)"),
                            line=dict(color="#222", width=1.6)))
    f2.add_trace(go.Scatter(x=x, y=e2.strom[sl], name=t("Strom Kompressionskälte", "Compression chiller power"),
                            line=dict(color=FARBEN[2], width=2.4)))
    f2.add_trace(go.Scatter(x=x, y=e3.waerme[sl], name=t("Wärme Absorptionskälte", "Absorption chiller heat"),
                            line=dict(color=FARBEN[3], width=2)))
    f2.update_layout(height=300, yaxis_title="kW", title=t("Leistung in dieser Woche", "Power this week"), **LAYOUT)
    zeige(f2, st)
    st.caption(t(f"Kühllast und PV fallen zeitlich zusammen: Die PV deckt {zahl(100 * e2.pv_eigen / max(e2.strom.sum(), 1e-9))} % "
                 f"des Kältestroms. Mittlere EER {zahl(e2.eer_mittel, 1)}; Absorption braucht mit COP {zahl(e3.cop, 2)} "
                 f"{zahl(1 / max(e3.cop, 1e-9), 1)} kWh Wärme je kWh Kälte.",
                 f"Cooling load and PV coincide: PV covers {zahl(100 * e2.pv_eigen / max(e2.strom.sum(), 1e-9))} % of the "
                 f"chiller electricity. Mean EER {zahl(e2.eer_mittel, 1)}; with COP {zahl(e3.cop, 2)} absorption needs "
                 f"{zahl(1 / max(e3.cop, 1e-9), 1)} kWh of heat per kWh of cooling."))

# ------------------------------------------------------------------ Sommer
with tab2:
    tage = [START + timedelta(days=d) for d in range(sim.TAGE)]
    f3 = go.Figure()
    f3.add_trace(go.Scatter(x=tage, y=W["To"].reshape(-1, 24).max(1), name=t("Außenluft max.", "Outdoor max"),
                            line=dict(color="#555", width=1, dash="dot")))
    for i in (0, 1, 2):
        tmax_tag = np.where(E[i].nutzung, E[i].Ti, -np.inf).reshape(-1, 24).max(1)
        tmax_tag[np.isinf(tmax_tag)] = np.nan                     # Tage ohne Nutzung (Wochenende) als Lücke
        f3.add_trace(go.Scatter(x=tage, y=tmax_tag,
                                name=NAMEN[i] if i < 2 else t("aktiv gekühlt", "actively cooled"),
                                line=dict(color=FARBEN[i], width=2)))
    f3.add_hline(y=26, line=dict(color="#c0391f", dash="dash", width=1.2))
    f3.update_layout(height=360, yaxis_title="°C",
                     title=t("Tageshöchstwert der Raumtemperatur in der Nutzungszeit",
                             "Daily maximum room temperature during use"), **LAYOUT)
    zeige(f3, st)

    c1, c2 = st.columns(2)
    f4 = go.Figure()
    for i in (0, 1, 2):
        v = np.sort(E[i].Ti[E[i].nutzung])[::-1]
        f4.add_trace(go.Scatter(x=np.arange(len(v)), y=v, name=NAMEN[i] if i < 2 else t("aktiv gekühlt", "actively cooled"),
                                line=dict(color=FARBEN[i], width=2)))
    f4.add_hline(y=26, line=dict(color="#c0391f", dash="dash", width=1.2))
    f4.update_layout(height=340, xaxis_title=t("Stunden in der Nutzungszeit", "Hours of use"), yaxis_title="°C",
                     title=t("Dauerlinie der Raumtemperatur", "Room temperature duration curve"), **LAYOUT)
    zeige(f4, c1)
    c1.caption(t("Die Fläche über der 26-°C-Linie entspricht den Übertemperaturgradstunden.",
                 "The area above the 26 °C line equals the overheating degree hours."))

    monate = ["Mai", "Jun", "Jul", "Aug", "Sep"] if DE else ["May", "Jun", "Jul", "Aug", "Sep"]
    grenzen = [0, 31, 61, 92, 123, 153]
    mq = [E[2].Qc[a * 24:b * 24].sum() / 1000 for a, b in zip(grenzen, grenzen[1:])]
    mpv = [E[2].pv[a * 24:b * 24].sum() / 1000 for a, b in zip(grenzen, grenzen[1:])]
    f5 = go.Figure([go.Bar(x=monate, y=mq, name=t("Kältebedarf", "Cooling demand"), marker_color="#2160b5"),
                    go.Bar(x=monate, y=mpv, name=t("PV-Ertrag", "PV yield"), marker_color=FARBEN[2])])
    f5.update_layout(height=340, yaxis_title="MWh", barmode="group",
                     title=t("Kältebedarf und PV-Ertrag je Monat", "Monthly cooling demand and PV yield"), **LAYOUT)
    zeige(f5, c2)

# ------------------------------------------------------------------ Kosten & CO₂
with tab3:
    strich = "–"
    zeilen = [
        (t("Übertemperaturgradstunden > 26 °C (Kh)", "Overheating degree hours > 26 °C (Kh)"), lambda e: zahl(e.kh)),
        (t("Stunden > 26 °C in der Nutzung", "Hours > 26 °C during use"), lambda e: zahl(e.h26)),
        (t("Max. Raumtemperatur in der Nutzung (°C)", "Max room temperature during use (°C)"), lambda e: zahl(e.tmax, 1)),
        (t("Kältebedarf (MWh)", "Cooling demand (MWh)"), lambda e: zahl(e.qc / 1000, 1) if e.kuehlung else strich),
        (t("Installierte Kälteleistung (kW)", "Installed cooling capacity (kW)"),
         lambda e: zahl(P.kaelte_wm2 * P.flaeche / 1000) if e.kuehlung else strich),
        (t("Strom aus dem Netz (MWh)", "Grid electricity (MWh)"), lambda e: zahl(e.netz / 1000, 2) if e.kuehlung else strich),
        (t("PV genutzt / eingespeist, ganzes Jahr (MWh)", "PV self-used / exported, full year (MWh)"),
         lambda e: f"{zahl(e.pv_eigen / 1000, 1)} / {zahl(e.pv_einsp / 1000, 1)}" if e.kuehlung == 1 else strich),
        (t("Fernwärme (MWh)", "District heat (MWh)"), lambda e: zahl(e.fw / 1000, 1) if e.kuehlung == 2 else strich),
        (t("CO₂ (t)", "CO₂ (t)"), lambda e: zahl(e.co2 / 1000, 2)),
        (t("Investition (€)", "Investment (€)"), lambda e: zahl(round(e.inv, -2))),
        (t("Betriebskosten (€/a)", "Operating cost (€/a)"), lambda e: zahl(round(e.betrieb, -1))),
        (t("Jahreskosten inkl. Annuität (€/a)", "Annual cost incl. annuity (€/a)"), lambda e: zahl(round(e.jahr, -1))),
    ]
    df = pd.DataFrame({e.name: [fn(e) for _, fn in zeilen] for e in E}, index=[z for z, _ in zeilen])
    st.dataframe(df, use_container_width=True)
    st.caption(t(f"Grenzwert nach DIN 4108-2: {zahl(GRENZ)} Kh/a. Die PV wird voll der Kühlung zugerechnet; ihr Ertrag "
                 "außerhalb Mai–Sep. (≈ 32 % des Jahres) gilt als eingespeist. Betriebskosten können durch die "
                 "Einspeisevergütung negativ werden.",
                 f"Limit according to DIN 4108-2: {zahl(GRENZ)} Kh/a. PV is fully allocated to cooling; its yield outside "
                 "May–Sep (≈ 32 % of the year) counts as exported. Operating cost can turn negative through the feed-in tariff."))

    c1, c2 = st.columns(2)
    ann = [e.inv * sim.ANNUITAET for e in E]
    f6 = go.Figure([go.Bar(x=list(NAMEN), y=ann, name=t("Annuität Investition", "Annuity of investment"),
                           marker_color="#b9b9b2"),
                    go.Bar(x=list(NAMEN), y=[e.betrieb for e in E], name=t("Betrieb", "Operation"),
                           marker_color=list(FARBEN))])
    f6.update_layout(height=360, barmode="relative", yaxis_title="€/a",
                     title=t("Jahreskosten", "Annual cost"), **LAYOUT)
    zeige(f6, c1)
    f7 = go.Figure(go.Bar(x=list(NAMEN), y=[e.kh for e in E], marker_color=list(FARBEN),
                          text=[zahl(e.kh) for e in E], textposition="outside"))
    f7.add_hline(y=GRENZ, line=dict(color="#c0391f", dash="dash"),
                 annotation_text=t(f"Grenzwert {zahl(GRENZ)} Kh", f"limit {zahl(GRENZ)} Kh"))
    f7.update_layout(height=360, yaxis_title="Kh", title=t("Übertemperaturgradstunden", "Overheating degree hours"),
                     **LAYOUT)
    zeige(f7, c2)

# ------------------------------------------------------------------ Modell & Aufgaben
with tab4:
    c1, c2 = st.columns(2)
    c1.subheader(t("Modell", "Model"))
    c1.markdown(t(
        """
- **Zeitraum** 1. Mai – 30. September in Stundenschritten (intern 15 min). Wetter **synthetisch**, Ingolstadt-ähnlich
  (48,8° N, ≈ 800 kWh/m² Globalstrahlung), mit Hitzewellen Mitte Juli und Mitte August – keine Testreferenzjahr-Daten.
- **Gebäude:** Ein-Zonen-Modell mit einer Speichermasse (vereinfachtes 5R1C nach DIN EN ISO 13790). Luft- und
  Oberflächenknoten quasistationär, Speicherknoten C_m = 31 / 46 / 72 Wh/(m²K) je m² NGF.
- **Hülle:** Fenster U = 1,1 W/(m²K), verteilt 40 % Süd, je 25 % Ost/West, 10 % Nord, Rahmenanteil 30 %, nicht senkrechter Einfall F_W = 0,9;
  opake Hülle 0,3 W/K je m² NGF; Raumhöhe 3 m.
- **Lüftung:** Büro 1,0 h⁻¹ in der Nutzung, sonst 0,3 h⁻¹; Wohnen 0,5 h⁻¹. Fensterlüftung 3 h⁻¹ in der Nutzung, wenn
  innen > 23 °C und außen kühler (nicht bei laufender Kühlung). Nachtlüftung 22–6 Uhr, wenn außen ≥ 1 K kühler und innen > 20 °C.
- **Sonnenschutz** automatisch ab 200 W/m² auf der jeweiligen Fassade.
- **Kompressionskälte:** EER = 0,45 · Carnot (Verdampfung 7 °C, Kondensation 12 K über Außenluft), begrenzt auf 2–7.
  Betrieb Büro Mo–Fr 6–18 Uhr, Wohnen ganztägig; Leistung begrenzt auf die installierte Kälteleistung.
- **Absorptionskälte** (einstufig, LiBr): COP 0,75 ab 88 °C Vorlauf, 0,02 weniger je K darunter (min. 0,3);
  Hilfsstrom 0,04 kWh je kWh Kälte.
- **PV** 30° Süd, Performance Ratio 0,85, −0,4 %/K; PV-Strom deckt zuerst die Kältemaschine, der Rest wird eingespeist.
- **Bewertung** nach DIN 4108-2: Übertemperaturgradstunden über 26 °C (Klimaregion B) in der Nutzungszeit;
  Grenzwert 500 Kh/a Nichtwohngebäude, 1200 Kh/a Wohngebäude.
""",
        """
- **Period** 1 May – 30 September in hourly steps (15 min internally). **Synthetic** weather similar to Ingolstadt
  (48.8° N, ≈ 800 kWh/m² global irradiation) with heat waves in mid-July and mid-August – not test reference year data.
- **Building:** single-zone model with one thermal mass (simplified 5R1C after EN ISO 13790). Air and surface node
  quasi-steady, mass node C_m = 31 / 46 / 72 Wh/(m²K) per m² floor area.
- **Envelope:** windows U = 1.1 W/(m²K), 40 % south, 25 % each east/west, 10 % north, frame share 30 %, non-normal incidence F_W = 0.9;
  opaque envelope 0.3 W/K per m² floor area; room height 3 m.
- **Ventilation:** office 1.0 h⁻¹ during use, otherwise 0.3 h⁻¹; residential 0.5 h⁻¹. Window ventilation 3 h⁻¹ during
  use if inside > 23 °C and outside cooler (not while cooling runs). Night ventilation 22–6 h if outside ≥ 1 K cooler and inside > 20 °C.
- **Shading** automatic above 200 W/m² on the facade.
- **Compression chiller:** EER = 0.45 · Carnot (evaporation 7 °C, condensation 12 K above outdoor air), limited to 2–7.
  Operation office Mon–Fri 6–18 h, residential all day; power limited to the installed capacity.
- **Absorption chiller** (single-effect LiBr): COP 0.75 from 88 °C supply, 0.02 less per K below (min 0.3);
  auxiliary power 0.04 kWh per kWh of cooling.
- **PV** 30° south, performance ratio 0.85, −0.4 %/K; PV power serves the chiller first, the rest is exported.
- **Assessment** after DIN 4108-2: overheating degree hours above 26 °C (climate region B) during use;
  limit 500 Kh/a non-residential, 1200 Kh/a residential.
"""))
    c2.subheader(t("Aufgaben", "Tasks"))
    c2.markdown(t(
        """
1. **Basis verstehen:** Welche Fassade bringt in der Hitzewoche die größten Lasten? Wie ändert sich das Ergebnis,
   wenn Sie die Fensterfläche halbieren?
2. **Passiv ausreizen:** Mit welcher Kombination aus Sonnenschutz, Nachtlüftung und Speichermasse bleibt das Büro
   unter 500 Kh? Welche Maßnahme bringt je investiertem Euro am meisten?
3. **Klimawandel:** Wählen Sie +3 K. Reicht die passive Lösung noch? Wie stark steigen Kältebedarf und Kosten der
   aktiven Varianten?
4. **PV vs. Wärmenetz:** Bei welchem CO₂-Faktor der Fernwärme und welcher Vorlauftemperatur wird die
   Absorptionskälte CO₂-günstiger als PV + Kompression? Was bedeutet das für Abwärme im Sommer?
5. **Kombinieren:** Aktivieren Sie die passiven Maßnahmen auch für die aktiven Varianten. Wie weit lässt sich die
   Kälteleistung (W/m²) dann senken, ohne den Grenzwert zu verletzen?
""",
        """
1. **Understand the baseline:** which facade causes the largest gains in the heat-wave week? How does the result
   change if you halve the window area?
2. **Push passive cooling:** which combination of shading, night ventilation and thermal mass keeps the office
   below 500 Kh? Which measure gives the most per euro invested?
3. **Climate change:** choose +3 K. Is the passive solution still enough? How much do cooling demand and cost of
   the active options rise?
4. **PV vs. heat network:** at which CO₂ factor of district heat and which supply temperature does absorption
   cooling beat PV + compression on CO₂? What does that mean for summer waste heat?
5. **Combine:** apply the passive measures to the active options too. How far can the cooling capacity (W/m²)
   be reduced without violating the limit?
"""))

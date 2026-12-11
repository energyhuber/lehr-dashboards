"""Abschnitt Strommärkte: Marktgrundlagen (Kap. 7) und Spotmarkt Strom (Kap. 8)."""

from io import StringIO

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from kurs import de, t
from quiz import selbsttest
from eeg import reiter as eeg_reiter
from oeko import PARK, PREISE_MARKT, dispatch, marktwert, merit_order, profile_laden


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


KW_NAMEN = {"Kernenergie": "Nuclear", "Braunkohle": "Lignite", "Steinkohle neu": "Hard coal new",
            "Steinkohle alt": "Hard coal old", "GuD": "CCGT", "Gasturbine": "Gas turbine", "Öl": "Oil",
            "Wind Onshore": "Wind onshore", "Wind Offshore": "Wind offshore", "Solar PV": "Solar PV",
            "Bio/Wasser": "Bio/hydro", "Erneuerbare": "Renewables",
            "Batterie": "Battery", "Lastmanagement": "Demand response", "Ungedeckt": "Unserved"}


def kw(name):
    return name if de() else KW_NAMEN.get(name, name)


# ----------------------------------------------------------------------------------------------
# Marktumfeld in der Seitenleiste (gilt für Merit Order, Dispatch und Marktwert)
# ----------------------------------------------------------------------------------------------
# Leistungen der fossilen Klassen in GW (installiert); Kernenergie = verfügbare GW
_FOSSIL_2017 = dict(braun_gw=23.0, skneu_gw=7.9, skalt_gw=25.2, gud_gw=17.6, gt_gw=10.3, oel_gw=7.2)
SZENARIEN = {
    "2017": dict(co2=6, gas=17, kohle=9, braun=3, kern=10.8, **_FOSSIL_2017, won=50, woff=5, pv=42,
                 batt_gw=0.0, batt_h=1.5, dsm_gw=0.0),
    t("2022 Gaskrise", "2022 gas crisis"): dict(co2=80, gas=130, kohle=40, braun=4, kern=4.0, braun_gw=21.9,
                                                skneu_gw=7.5, skalt_gw=24.0, gud_gw=17.6, gt_gw=10.3, oel_gw=7.2,
                                                won=58, woff=8, pv=66, batt_gw=1.0, batt_h=1.5, dsm_gw=1.0),
    t("heute (ca. 2025)", "today (approx. 2025)"): dict(co2=75, gas=35, kohle=12, braun=4, kern=0.0, braun_gw=17.3,
                                                         skneu_gw=5.9, skalt_gw=18.9, gud_gw=17.6, gt_gw=10.3,
                                                         oel_gw=4.0, won=64, woff=9, pv=105, batt_gw=3.0, batt_h=1.5,
                                                         dsm_gw=2.0),
    t("2035: Kohleausstieg, viel EE", "2035: coal exit, lots of RE"): dict(co2=130, gas=30, kohle=12, braun=4,
                                                                          kern=0.0, braun_gw=0.0, skneu_gw=0.0,
                                                                          skalt_gw=0.0, gud_gw=30.0, gt_gw=15.0,
                                                                          oel_gw=2.0, won=160, woff=40, pv=300,
                                                                          batt_gw=25.0, batt_h=3.0, dsm_gw=8.0),
}
SZ_KEYS = {k: "sm_" + k for k in SZENARIEN["2017"]}
KLASSEN_GW = {"Braunkohle": "braun_gw", "Steinkohle neu": "skneu_gw", "Steinkohle alt": "skalt_gw",
              "GuD": "gud_gw", "Gasturbine": "gt_gw", "Öl": "oel_gw"}
DSM_PREIS, KNAPPHEIT = 1000.0, 3000.0


def szenario_setzen():
    for k, v in SZENARIEN[st.session_state["sm_szenario"]].items():
        st.session_state[SZ_KEYS[k]] = v


if "sm_gud_gw" not in st.session_state:
    st.session_state.setdefault("sm_szenario", list(SZENARIEN)[2])
    szenario_setzen()

def _uebernehmen(tab, k):
    st.session_state["sm_" + k] = st.session_state[f"{tab}_{k}"]


def _szenario_uebernehmen(tab):
    st.session_state["sm_szenario"] = st.session_state[f"{tab}_szenario"]
    szenario_setzen()


def regler(tab, k, label, lo, hi, step=None, **kw_):
    """Schieberegler, der in jedem Reiter erscheinen kann und überall denselben Wert hat."""
    wk = f"{tab}_{k}"
    st.session_state[wk] = st.session_state["sm_" + k]
    return st.slider(label, lo, hi, step=step, key=wk, on_change=_uebernehmen, args=(tab, k), **kw_)


def marktumfeld(tab, gruppen=("preise", "ee", "park", "flex")):
    """Einstellungen zum Marktumfeld direkt neben der Grafik; gelten für Merit Order, Dispatch und Marktwert."""
    st.session_state[f"{tab}_szenario"] = st.session_state["sm_szenario"]
    st.selectbox(t("⚙️ Szenario laden", "⚙️ Load scenario"), list(SZENARIEN), key=f"{tab}_szenario",
                 on_change=_szenario_uebernehmen, args=(tab,))
    if "preise" in gruppen:
        with st.expander(t("💶 Brennstoff- & CO₂-Preise", "💶 Fuel & CO₂ prices"), expanded=True):
            regler(tab, "co2", t("CO₂-Preis (€/t)", "CO₂ price (€/t)"), 0, 250)
            regler(tab, "gas", t("Erdgas (€/MWh_th)", "Natural gas (€/MWh_th)"), 5, 200)
            regler(tab, "kohle", t("Steinkohle (€/MWh_th)", "Hard coal (€/MWh_th)"), 3, 60)
            regler(tab, "braun", t("Braunkohle (€/MWh_th)", "Lignite (€/MWh_th)"), 1, 15)
    if "ee" in gruppen:
        with st.expander(t("🌬️ Erneuerbare (GW installiert)", "🌬️ Renewables (GW installed)")):
            regler(tab, "won", t("Wind an Land (GW)", "Onshore wind (GW)"), 0, 250)
            regler(tab, "woff", t("Wind auf See (GW)", "Offshore wind (GW)"), 0, 80)
            regler(tab, "pv", "Photovoltaik (GW)" if de() else "Photovoltaics (GW)", 0, 400)
    if "park" in gruppen:
        with st.expander(t("🏭 Kraftwerkspark (GW installiert)", "🏭 Power plant fleet (GW installed)")):
            regler(tab, "kern", t("Kernenergie (GW verfügbar)", "Nuclear (GW available)"), 0.0, 20.0, 0.5)
            for name, k in KLASSEN_GW.items():
                regler(tab, k, kw(name) + " (GW)", 0.0, 60.0 if name in ("GuD", "Gasturbine") else 30.0, 0.1)
            st.caption(t("Verfügbarkeit: Kohle 70–75 %, Gas 95 %, Öl 90 % der installierten Leistung.",
                         "Availability: coal 70–75 %, gas 95 %, oil 90 % of installed capacity."))
    if "flex" in gruppen:
        with st.expander(t("🔋 Flexibilität", "🔋 Flexibility")):
            regler(tab, "batt_gw", t("Batterie-Leistung (GW)", "Battery power (GW)"), 0.0, 60.0, 0.5)
            regler(tab, "batt_h", t("Batterie-Speicherdauer (h)", "Battery duration (h)"), 0.5, 8.0, 0.5)
            regler(tab, "dsm_gw", t("Lastmanagement (GW abschaltbar)", "Demand response (GW curtailable)"), 0.0, 20.0, 0.5,
                   help=t(f"Industrie und Gewerbe verzichten bei Knappheit auf Strom – Gebot {DSM_PREIS:.0f} €/MWh.",
                          f"Industry and businesses forgo power in scarcity – bid {DSM_PREIS:.0f} €/MWh."))
    st.caption(t("Gilt für Merit Order, Dispatch und Marktwert gemeinsam.",
                 "Applies to merit order, dispatch and market value alike."))


S = st.session_state
co2, p_gas, p_kohle, p_braun = S["sm_co2"], S["sm_gas"], S["sm_kohle"], S["sm_braun"]
won, woff, pv = S["sm_won"], S["sm_woff"], S["sm_pv"]
kern_gw = S["sm_kern"]
gw = {name: S["sm_" + k] for name, k in KLASSEN_GW.items()}
batt_gw, batt_h, dsm_gw = S["sm_batt_gw"], S["sm_batt_h"], S["sm_dsm_gw"]
FLEX = dict(batt_gw=batt_gw, batt_gwh=batt_gw * batt_h, batt_eta=0.85, dsm_gw=dsm_gw, dsm_preis=DSM_PREIS,
            preis_knappheit=KNAPPHEIT)

preise = dict(PREISE_MARKT, Erdgas=p_gas, Steinkohle=p_kohle, Braunkohle=p_braun)
park = PARK.copy()
kern = park["Kraftwerk"] == "Kernenergie"
park.loc[kern, "Leistung"], park.loc[kern, "Verfuegbarkeit"] = kern_gw, 1.0      # Regler = verfügbare GW
for name, wert in gw.items():
    park.loc[park["Kraftwerk"] == name, "Leistung"] = wert
park = park[park["Leistung"] > 0]
mo = merit_order(park, preise, co2)
FARBE = dict(zip(PARK["Kraftwerk"], PARK["Farbe"]))
FARBE.update({"Wind Onshore": "#4fb3e8", "Wind Offshore": "#2f5aa8", "Solar PV": "#f7c600",
              "Bio/Wasser": "#2e8b57", "Erneuerbare": "#7cc46b", "Batterie": "#16a085",
              "Lastmanagement": "#d35400", "Ungedeckt": "#ff0000"})

# ----------------------------------------------------------------------------------------------
st.title(t("📈 Strommärkte", "📈 Electricity markets"))
st.markdown(t(
    "Wie entsteht der Strompreis? Vom einfachen Markt aus Angebot und Nachfrage über die **Merit Order** "
    "bis zur stündlichen Simulation des deutschen Strommarkts – und warum Wind und PV ihren eigenen "
    "Marktwert senken. Das **Marktumfeld** (Brennstoff- und CO₂-Preise, Kraftwerkspark) stellst du jeweils neben der Grafik ein.",
    "How is the electricity price formed? From a simple market of supply and demand via the **merit order** "
    "to an hourly simulation of the German power market – and why wind and PV lower their own market value. "
    "Set the **market environment** (fuel and CO₂ prices, plant fleet) next to each chart."))

tabs = st.tabs([t("🛒 Angebot & Nachfrage", "🛒 Supply & demand"),
                t("🏭 Grenzkosten & Gebot", "🏭 Marginal cost & bid"),
                t("📶 Merit Order", "📶 Merit order"),
                t("📅 Dispatch-Simulation", "📅 Dispatch simulation"),
                t("📉 Marktwert von Wind & PV", "📉 Market value of wind & PV"),
                t("💶 EEG-Förderung", "💶 EEG support"),
                t("🗓️ Marktdesign & Quiz", "🗓️ Market design & quiz")])

# ==============================================================================================
# 1  Angebot & Nachfrage
# ==============================================================================================
with tabs[0]:
    st.subheader(t("Was ist ein Markt? Wer kauft und verkauft bei welchem Preis?",
                   "What is a market? Who buys and sells at which price?"))
    st.markdown(t(
        "Auf einem Markt treffen sich Käufer und Verkäufer **freiwillig** – beide tauschen nur, wenn es sie besserstellt. "
        "Die Grundfrage ist immer: **Bei gegebenem Preis – wie viel will jemand kaufen oder verkaufen?** "
        "Stelle den Preis ein und lies die Mengen ab.",
        "On a market buyers and sellers meet **voluntarily** – both trade only if it makes them better off. "
        "The basic question is always: **at a given price – how much does someone want to buy or sell?** "
        "Set the price and read off the quantities."))
    preis = st.slider(t("Preis je Pizza ($)", "Price per pizza ($)"), 0.0, 12.0, 6.0, 0.5, key="sd_preis")
    nachfr = {"Al": lambda p: max(0.0, 12 - p), "Bea": lambda p: max(0.0, 10 - p)}
    angeb = {"Lola": lambda p: max(0.0, 50 * (p - 2)), "Hiram": lambda p: max(0.0, 50 * (p - 4))}
    N_KAEUFER, N_PAARE = 5000, 60
    pp = np.linspace(0, 12, 121)

    def einzel(fkt, farben, titel, xmax):
        fig = go.Figure()
        for (name, f), farbe in zip(fkt.items(), farben):
            fig.add_scatter(x=[f(p) for p in pp], y=pp, name=name, line=dict(color=farbe, width=3))
            fig.add_scatter(x=[f(preis)], y=[preis], mode="markers+text", text=[f"{zahl(f(preis))}"], textposition="middle right",
                            marker=dict(size=11, color=farbe), showlegend=False)
        fig.add_hline(y=preis, line_dash="dot", line_color="#7f8c8d")
        return layout(fig, 300, title=titel, legend=dict(orientation="h", y=-0.38), xaxis=dict(title=t("Pizzen pro Monat", "Pizzas per month"), range=[0, xmax]),
                      yaxis=dict(title=t("Preis ($)", "Price ($)"), range=[0, 12]))

    c1, c2, c3 = st.columns(3)
    with c1:
        st.plotly_chart(einzel(nachfr, ["#2471a3", "#5dade2"], t("Nachfrage: Al und Bea", "Demand: Al and Bea"), 13), width="stretch")
        st.caption(t(f"Bei {zahl(preis, 1)} $ kaufen Al {zahl(nachfr['Al'](preis))} und Bea {zahl(nachfr['Bea'](preis))} Pizzen. "
                     "Höherer Preis → kleinere Menge (Gesetz der Nachfrage).",
                     f"At {zahl(preis, 1)} $ Al buys {zahl(nachfr['Al'](preis))} and Bea {zahl(nachfr['Bea'](preis))} pizzas. "
                     "Higher price → lower quantity (law of demand)."))
    with c2:
        st.plotly_chart(einzel(angeb, ["#1e8449", "#82e0aa"], t("Angebot: Lola und Hiram", "Supply: Lola and Hiram"), 520), width="stretch")
        st.caption(t(f"Bei {zahl(preis, 1)} $ verkaufen Lola {zahl(angeb['Lola'](preis))} und Hiram {zahl(angeb['Hiram'](preis))} Pizzen. "
                     "Höherer Preis → größere Menge (Gesetz des Angebots).",
                     f"At {zahl(preis, 1)} $ Lola sells {zahl(angeb['Lola'](preis))} and Hiram {zahl(angeb['Hiram'](preis))} pizzas. "
                     "Higher price → larger quantity (law of supply)."))
    EREIGNISSE = {t("– keins –", "– none –"): (1.0, 1.0),
                  t("Käse wird teurer (Angebot sinkt)", "Cheese gets dearer (supply falls)"): (1.0, 0.7),
                  t("Neue Pizzerien (Angebot steigt)", "New pizzerias (supply rises)"): (1.0, 1.3),
                  t("Uni-Semesterstart (Nachfrage steigt)", "Semester start (demand rises)"): (1.3, 1.0),
                  t("Tacos im Angebot (Nachfrage sinkt)", "Tacos on offer (demand falls)"): (0.7, 1.0)}
    with c3:
        ereignis = st.selectbox(t("Ereignis: Kurve verschieben", "Event: shift a curve"), list(EREIGNISSE), key="sd_ereignis")
        fn, fa = EREIGNISSE[ereignis]
        qd = lambda p, f=1.0: f * N_KAEUFER * sum(g(p) for g in nachfr.values())
        qs = lambda p, f=1.0: f * N_PAARE * sum(g(p) for g in angeb.values())
        fig = go.Figure()
        if (fn, fa) != (1.0, 1.0):
            fig.add_scatter(x=[qd(p) for p in pp], y=pp, line=dict(color="#2471a3", dash="dot"), name=t("Nachfrage vorher", "Demand before"))
            fig.add_scatter(x=[qs(p) for p in pp], y=pp, line=dict(color="#1e8449", dash="dot"), name=t("Angebot vorher", "Supply before"))
        fig.add_scatter(x=[qd(p, fn) for p in pp], y=pp, line=dict(color="#2471a3", width=3), name=t("Marktnachfrage", "Market demand"))
        fig.add_scatter(x=[qs(p, fa) for p in pp], y=pp, line=dict(color="#1e8449", width=3), name=t("Marktangebot", "Market supply"))
        p_gg = min(pp, key=lambda p: abs(qd(p, fn) - qs(p, fa)))
        p_alt = min(pp, key=lambda p: abs(qd(p) - qs(p)))
        fig.add_scatter(x=[qd(p_gg, fn)], y=[p_gg], mode="markers", marker=dict(size=13, color="black"), name=t("Gleichgewicht", "Equilibrium"))
        fig.add_shape(type="line", x0=min(qd(preis, fn), qs(preis, fa)), x1=max(qd(preis, fn), qs(preis, fa)), y0=preis, y1=preis,
                      line=dict(color="#c0392b", width=5))
        layout(fig, 280, title=t("Markt: alle zusammen", "Market: everyone"),
               xaxis=dict(title=t("Pizzen pro Monat", "Pizzas per month"), range=[0, 80000]), yaxis=dict(title=t("Preis ($)", "Price ($)"), range=[0, 12]),
               showlegend=False)
        st.plotly_chart(fig, width="stretch")
        diff = qd(preis, fn) - qs(preis, fa)
        if abs(diff) < 500:
            st.success(t(f"Gleichgewicht: Bei {zahl(preis, 1)} $ wollen Käufer genauso viel kaufen, wie Verkäufer anbieten.",
                         f"Equilibrium: at {zahl(preis, 1)} $ buyers want exactly as much as sellers offer."))
        elif diff > 0:
            st.warning(t(f"Nachfrageüberhang von {zahl(diff)} Pizzen (rote Linie) – der Preis steigt Richtung {zahl(p_gg, 1)} $.",
                         f"Excess demand of {zahl(diff)} pizzas (red line) – the price rises towards {zahl(p_gg, 1)} $."))
        else:
            st.warning(t(f"Überangebot von {zahl(-diff)} Pizzen (rote Linie) – der Preis sinkt Richtung {zahl(p_gg, 1)} $.",
                         f"Excess supply of {zahl(-diff)} pizzas (red line) – the price falls towards {zahl(p_gg, 1)} $."))
        if (fn, fa) != (1.0, 1.0):
            st.caption(t(f"Gleichgewichtspreis vorher {zahl(p_alt, 1)} $, jetzt {zahl(p_gg, 1)} $.",
                         f"Equilibrium price before {zahl(p_alt, 1)} $, now {zahl(p_gg, 1)} $."))
    st.caption(t("Marktnachfrage = 5.000 Käufer wie Al und Bea, Marktangebot = 60 Pizzerien wie Lola und Hiram (waagrecht addiert). "
                 "Beispiel nach O'Sullivan, Economics. Auf dem Energiemarkt: Gaskrise 2022 = Angebot sinkt, Ausbau von Wind und PV = Angebot steigt.",
                 "Market demand = 5,000 buyers like Al and Bea, market supply = 60 pizzerias like Lola and Hiram (added horizontally). "
                 "Example after O'Sullivan, Economics. On the energy market: 2022 gas crisis = supply falls, wind and PV expansion = supply rises."))

    st.subheader(t("Marktgleichgewicht: Wettbewerb, Monopol, externe Effekte", "Market equilibrium: competition, monopoly, external effects"))
    BEISPIELE = {
        t("Externe Effekte (Folie: sozial optimale Menge)", "External effects (slide: socially optimal quantity)"):
            dict(a=100.0, b=1.0, c=20.0, d=1.0, e=0.3, mod=2),
        t("Monopol vs. Wettbewerb (Folie: p = 7 − x/150)", "Monopoly vs. competition (slide: p = 7 − x/150)"):
            dict(a=7.0, b=1 / 150, c=1.0, d=0.0, e=0.0, mod=1),
        t("Pizzamarkt (Lehrbuch)", "Pizza market (textbook)"): dict(a=14.0, b=0.0002, c=2.0, d=0.0002, e=0.0, mod=0),
    }
    c1, c2 = st.columns([1, 2])
    with c1:
        bsp = st.selectbox(t("Beispiel", "Example"), list(BEISPIELE), key="sd_bsp")
        B = BEISPIELE[bsp]
        modi = [t("Vollständiger Wettbewerb", "Perfect competition"), t("Monopol", "Monopoly"),
                t("Externe Kosten", "External costs")]
        modus = st.radio(t("Marktform", "Market form"), modi, index=B["mod"], key=f"sd_mod_{bsp}")
        st.latex(r"\begin{aligned}\text{Nachfrage: } p &= a - b\,q\\ \text{Angebot: } p &= c + d\,q\end{aligned}"
                 if de() else
                 r"\begin{aligned}\text{Demand: } p &= a - b\,q\\ \text{Supply: } p &= c + d\,q\end{aligned}")
        ea, eb = st.columns(2)
        a_ = ea.number_input("a", value=B["a"], key=f"sd_a_{bsp}", format="%.4g")
        b_ = eb.number_input("b", value=B["b"], min_value=1e-6, key=f"sd_b_{bsp}", format="%.4g")
        c_ = ea.number_input("c", value=B["c"], key=f"sd_c_{bsp}", format="%.4g")
        d_ = eb.number_input("d", value=B["d"], min_value=0.0, key=f"sd_d_{bsp}", format="%.4g")
        e_ = st.number_input(t("externe Kosten e (p = c + (d+e)·q)", "external cost e (p = c + (d+e)·q)"),
                             value=B["e"] if B["e"] else 0.3 * max(d_, b_), min_value=0.0, key=f"sd_e_{bsp}",
                             format="%.4g") if modus == modi[2] else 0.0
        st.markdown(t("**Verschiebungen**", "**Shifts**"))
        dn = st.slider(t("Nachfrage verschieben (%)", "Shift demand (%)"), -50, 50, 0, 5, key=f"sd_dn_{bsp}")
        da = st.slider(t("Angebot verschieben (%)", "Shift supply (%)"), -50, 50, 0, 5, key=f"sd_da_{bsp}")

    # Verschiebung horizontal: Nachfrage q_D(p) * (1+dn), Angebot q_S(p) * (1+da)
    b_eff = b_ / (1 + dn / 100)
    d_eff = d_ / (1 + da / 100)
    q_w = max((a_ - c_) / (b_eff + d_eff), 0)
    p_w = a_ - b_eff * q_w
    if modus == modi[1]:
        q_s = max((a_ - c_) / (2 * b_eff + d_eff), 0)
        p_s = a_ - b_eff * q_s
    elif modus == modi[2]:
        q_s = max((a_ - c_) / (b_eff + d_eff + e_), 0)
        p_s = a_ - b_eff * q_s
    else:
        q_s, p_s = q_w, p_w
    q_max = max(a_ / b_eff, q_w) * 1.05
    q = np.linspace(0, q_max, 200)
    with c2:
        fig = go.Figure()
        nachfrage = a_ - b_eff * q
        angebot = c_ + d_eff * q
        if modus == modi[1]:
            q_m = q_s
            fig.add_scatter(x=[0, q_m, q_m, 0], y=[a_, p_s, p_s, p_s], fill="toself", fillcolor="rgba(52,152,219,.25)",
                            line=dict(width=0), name=t("Konsumentenrente", "Consumer surplus"))
            fig.add_scatter(x=[0, q_m, q_m, 0], y=[p_s, p_s, c_ + d_eff * q_m, c_], fill="toself",
                            fillcolor="rgba(46,204,113,.25)", line=dict(width=0), name=t("Produzentenrente", "Producer surplus"))
            fig.add_scatter(x=[q_m, q_w, q_m], y=[p_s, p_w, c_ + d_eff * q_m], fill="toself",
                            fillcolor="rgba(231,76,60,.35)", line=dict(width=0), name=t("Wohlfahrtsverlust", "Deadweight loss"))
            fig.add_scatter(x=q, y=a_ - 2 * b_eff * q, name=t("Grenzerlös", "Marginal revenue"),
                            line=dict(color="#3498db", dash="dash"))
        elif modus == modi[2]:
            fig.add_scatter(x=q, y=c_ + (d_eff + e_) * q, name=t("Angebot inkl. externer Kosten", "Supply incl. external costs"),
                            line=dict(color="#c0392b", dash="dash"))
            fig.add_scatter(x=[q_s, q_w, q_w], y=[p_s, p_w, c_ + (d_eff + e_) * q_w], fill="toself",
                            fillcolor="rgba(231,76,60,.35)", line=dict(width=0), name=t("Wohlfahrtsverlust", "Deadweight loss"))
        else:
            fig.add_scatter(x=[0, q_w, 0], y=[a_, p_w, p_w], fill="toself", fillcolor="rgba(52,152,219,.25)",
                            line=dict(width=0), name=t("Konsumentenrente", "Consumer surplus"))
            fig.add_scatter(x=[0, q_w, 0], y=[p_w, p_w, c_], fill="toself", fillcolor="rgba(46,204,113,.25)",
                            line=dict(width=0), name=t("Produzentenrente", "Producer surplus"))
        fig.add_scatter(x=q, y=nachfrage, name=t("Nachfrage", "Demand"), line=dict(color="#2471a3", width=3))
        fig.add_scatter(x=q, y=angebot, name=t("Angebot (Grenzkosten)", "Supply (marginal cost)"),
                        line=dict(color="#1e8449", width=3))
        fig.add_scatter(x=[q_w], y=[p_w], mode="markers+text", text=[t("Wettbewerb", "competition")],
                        textposition="bottom right", marker=dict(size=11, color="black"), showlegend=False)
        if modus != modi[0]:
            fig.add_scatter(x=[q_s], y=[p_s], mode="markers+text",
                            text=[t("Monopol", "monopoly") if modus == modi[1] else t("sozial optimal", "social optimum")],
                            textposition="top right", marker=dict(size=11, color="#c0392b"), showlegend=False)
        layout(fig, 460, xaxis_title=t("Menge q", "Quantity q"), yaxis_title=t("Preis p", "Price p"),
               yaxis=dict(range=[0, a_ * 1.05]), xaxis=dict(range=[0, q_max]))
        st.plotly_chart(fig, width="stretch")
        m = st.columns(3)
        m[0].metric(t("Wettbewerb: Menge / Preis", "Competition: quantity / price"), f"{zahl(q_w, 1)} / {zahl(p_w, 2)}")
        if modus != modi[0]:
            m[1].metric(t("Monopol: Menge / Preis", "Monopoly: quantity / price") if modus == modi[1]
                        else t("Sozial optimal: Menge / Preis", "Social optimum: quantity / price"),
                        f"{zahl(q_s, 1)} / {zahl(p_s, 2)}")
            hoehe = (p_s - (c_ + d_eff * q_s)) if modus == modi[1] else (c_ + (d_eff + e_) * q_w - p_w)
            m[2].metric(t("Wohlfahrtsverlust", "Deadweight loss"), zahl(0.5 * abs(q_w - q_s) * abs(hoehe), 1))

    with st.expander(t("📚 Merksätze", "📚 Key points")):
        st.markdown(t(
            "| Änderung | Gleichgewichtspreis | Gleichgewichtsmenge |\n|---|---|---|\n"
            "| Nachfrage steigt | ↑ | ↑ |\n| Nachfrage sinkt | ↓ | ↓ |\n| Angebot steigt | ↓ | ↑ |\n| Angebot sinkt | ↑ | ↓ |\n\n"
            "- **Monopol:** Grenzerlös = Grenzkosten → weniger Menge, höherer Preis, Wohlfahrtsverlust.\n"
            "- **Externe Effekte:** Kosten, die nicht der Verursacher trägt (z. B. CO₂-Schäden). Der Markt produziert zu viel. "
            "Ein CO₂-Preis „internalisiert“ sie und führt zur sozial optimalen Menge.\n"
            "- **Strom:** Die Nachfrage ist kurzfristig kaum preiselastisch (fast senkrechte Nachfragekurve), "
            "das Angebot ist die Merit Order.",
            "| Change | Equilibrium price | Equilibrium quantity |\n|---|---|---|\n"
            "| Demand rises | ↑ | ↑ |\n| Demand falls | ↓ | ↓ |\n| Supply rises | ↓ | ↑ |\n| Supply falls | ↑ | ↓ |\n\n"
            "- **Monopoly:** marginal revenue = marginal cost → lower quantity, higher price, deadweight loss.\n"
            "- **External effects:** costs not borne by the polluter (e.g. CO₂ damage). The market produces too much. "
            "A CO₂ price “internalises” them and leads to the socially optimal quantity.\n"
            "- **Electricity:** short-term demand is hardly price-elastic (almost vertical demand curve), "
            "supply is the merit order."))


    with st.expander(t("🔌 Anwendung: Das Stromnetz als natürliches Monopol", "🔌 Application: the power grid as a natural monopoly")):
        st.markdown(t(
            "Ein zweites Stromnetz parallel zu bauen wäre unsinnig teuer – das Netz ist ein **natürliches Monopol**. "
            "Ein unregulierter Netzbetreiber würde wie im Monopol-Beispiel oben die Menge verknappen und den Preis erhöhen. "
            "Deshalb legt die **Bundesnetzagentur** fest, was Netzbetreiber verdienen dürfen (**Erlösobergrenze**, "
            "Anreizregulierung): Kosten plus angemessene Verzinsung des Kapitals, mit Effizienzvorgaben. "
            "Die Netzentgelte machen rund ein Viertel des Haushaltsstrompreises aus.",
            "Building a second power grid in parallel would be absurdly expensive – the grid is a **natural monopoly**. "
            "An unregulated grid operator would, as in the monopoly example above, restrict quantity and raise the price. "
            "That is why the **Federal Network Agency** sets what grid operators may earn (**revenue cap**, incentive "
            "regulation): costs plus a fair return on capital, with efficiency targets. Grid fees make up about a quarter "
            "of the household electricity price."))

# ==============================================================================================
# 2  Grenzkosten & Gebot
# ==============================================================================================
with tabs[1]:
    st.subheader(t("Zu welchem Preis bietet ein Kraftwerk?", "At what price does a power plant bid?"))
    st.markdown(t(
        "Strom ist ein **homogenes Gut** – niemand zahlt für „besonderen“ Strom mehr. Im Wettbewerb bietet jedes "
        "Kraftwerk zu seinen **Grenzkosten** (≈ variable Kosten): Bietet es mehr, verpasst es profitable Stunden; "
        "bietet es weniger, produziert es mit Verlust.",
        "Electricity is a **homogeneous good** – nobody pays more for “special” electricity. Under competition "
        "every plant bids at its **marginal cost** (≈ variable cost): bidding more misses profitable hours; "
        "bidding less means producing at a loss."))
    st.latex(r"c_\text{var} = \frac{p_\text{Br} + e_{\text{CO}_2}\cdot p_{\text{CO}_2}}{\eta} + c_\text{var,O\&M}")
    c1, c2 = st.columns([1, 1.6])
    with c1:
        st.caption(t("Voreinstellung: Übung aus Kapitel 8 (Gaskraftwerk, η = 60 %, 200 g/kWh, 50 €/MWh).",
                     "Default: exercise from chapter 8 (gas plant, η = 60 %, 200 g/kWh, 50 €/MWh)."))
        g_eta = st.slider(t("Wirkungsgrad η (%)", "Efficiency η (%)"), 20, 65, 60, key="gk_eta") / 100
        g_ef = st.slider(t("Emissionsfaktor Brennstoff (g/kWh_th)", "Fuel emission factor (g/kWh_th)"), 0, 450, 200, 10,
                         key="gk_ef") / 1000
        g_br = st.slider(t("Brennstoffpreis (€/MWh_th)", "Fuel price (€/MWh_th)"), 0, 200, 50, key="gk_br")
        g_co2 = st.slider(t("CO₂-Preis (€/t)", "CO₂ price (€/t)"), 0, 250, 80, 5, key="gk_co2")
        g_om = st.slider(t("variable Betriebskosten (€/MWh)", "variable O&M (€/MWh)"), 0.0, 10.0, 0.0, 0.5, key="gk_om")
        g_p = st.slider(t("erwarteter Marktpreis (€/MWh)", "expected market price (€/MWh)"), 0, 300, 120, 5, key="gk_p")
    br_teil, co2_teil = g_br / g_eta, g_ef * g_co2 / g_eta
    gk = br_teil + co2_teil + g_om
    db = g_p - gk
    with c2:
        m = st.columns(3)
        m[0].metric(t("Grenzkosten ohne CO₂", "Marginal cost w/o CO₂"), f"{zahl(br_teil + g_om, 1)} €/MWh")
        m[1].metric(t("Grenzkosten mit CO₂", "Marginal cost incl. CO₂"), f"{zahl(gk, 1)} €/MWh")
        m[2].metric(t("Deckungsbeitrag", "Contribution margin"), f"{zahl(db, 1)} €/MWh",
                    t("produzieren ✔", "produce ✔") if db >= 0 else t("− nicht produzieren", "− do not produce"))
        fig = go.Figure()
        for name, w, f in [(t("Brennstoff", "Fuel"), br_teil, "#e07b39"), ("CO₂", co2_teil, "#555"),
                           (t("var. O&M", "var. O&M"), g_om, "#aab7b8")]:
            fig.add_bar(x=[t("Kosten", "Cost")], y=[w], name=name, marker_color=f)
        if db >= 0:
            fig.add_bar(x=[t("Kosten", "Cost")], y=[db], name=t("Deckungsbeitrag", "Contribution margin"),
                        marker_color="#27ae60", opacity=0.6)
        fig.add_hline(y=g_p, line_dash="dash", line_color="#c0392b", annotation_text=t("Marktpreis", "market price"))
        # Angebotsfunktion des Kraftwerks
        fig2 = go.Figure()
        fig2.add_scatter(x=[0, 0, 1, 1], y=[0, gk, gk, 300], mode="lines", line=dict(color="#1e8449", width=3, shape="hv"),
                         name=t("Angebot mit CO₂", "supply incl. CO₂"))
        fig2.add_scatter(x=[0, 0, 1, 1], y=[0, br_teil + g_om, br_teil + g_om, 300], mode="lines",
                         line=dict(color="#1e8449", width=2, dash="dot"), name=t("ohne CO₂", "without CO₂"))
        fig2.add_hline(y=g_p, line_dash="dash", line_color="#c0392b")
        cc = st.columns(2)
        with cc[0]:
            st.plotly_chart(layout(fig, 340, barmode="stack", yaxis_title="€/MWh",
                                   title=t("Kosten und Erlös je MWh", "Cost and revenue per MWh")), width="stretch")
        with cc[1]:
            st.plotly_chart(layout(fig2, 340, xaxis_title=t("Leistung (Anteil)", "Output (share)"), yaxis_title="€/MWh",
                                   yaxis=dict(range=[0, 300]), title=t("Angebotsfunktion", "Supply function")),
                            width="stretch")
    with st.expander(t("📚 Deckungsbeitrag, Clean Spark Spread & Stilllegung", "📚 Contribution margin, clean spark spread & closure")):
        st.markdown(t(
            "- **Deckungsbeitrag** = Preis − variable Kosten. Über das Jahr summiert muss er die **Fixkosten** decken "
            "(Personal, Wartung, Versicherung), sonst droht **Stilllegung**. Investiert wird nur, wenn er auch "
            "die **Vollkosten** inkl. Kapitalkosten und Risikoprämie deckt.\n"
            "- **Clean Spark Spread** (Gas) = Strompreis − Gaspreis/η − CO₂-Preis·e/η; **Clean Dark Spread** analog für Kohle. "
            "Ist der Spread > 0, verdient das Kraftwerk in dieser Stunde Geld.\n"
            "- Mit CO₂-Preis verschiebt sich die Angebotskurve nach oben; bei fallender Nachfrage sinken Menge und "
            "Emissionen im Gleichgewicht.",
            "- **Contribution margin** = price − variable cost. Summed over the year it must cover the **fixed costs** "
            "(staff, maintenance, insurance), otherwise **closure** looms. Investment only happens if it also covers "
            "the **full costs** incl. capital costs and a risk premium.\n"
            "- **Clean spark spread** (gas) = power price − gas price/η − CO₂ price·e/η; **clean dark spread** likewise for coal. "
            "If the spread is > 0, the plant earns money in that hour.\n"
            "- A CO₂ price shifts the supply curve upwards; with downward-sloping demand, equilibrium quantity and "
            "emissions fall."))

# ==============================================================================================
# 3  Merit Order
# ==============================================================================================
with tabs[2]:
    st.subheader(t("Die Merit Order: Angebotskurve des Strommarkts", "The merit order: supply curve of the power market"))
    c1, c2 = st.columns([1, 2.3])
    with c1:
        nachfrage = st.slider(t("Nachfrage (GW)", "Demand (GW)"), 30, 90, 65, key="mo_last")
        ee_ein = st.slider(t("Einspeisung Wind + PV + Bio (GW)", "Infeed wind + PV + bio (GW)"), 0, 80, 20, key="mo_ee")
        st.caption(t("Erneuerbare haben Grenzkosten ≈ 0 und stehen ganz links. Mehr Einspeisung schiebt alle "
                     "anderen Kraftwerke nach rechts.",
                     "Renewables have marginal costs ≈ 0 and stand at the very left. More infeed pushes all other "
                     "plants to the right."))
        marktumfeld("mo", ("preise", "park", "flex"))
    stufen = [("Erneuerbare", 0.0, ee_ein, 0.0)] + [(r.Kraftwerk, r.Von + ee_ein, r.Bis + ee_ein, r.Grenzkosten)
                                                     for r in mo.itertuples()]
    gesamt = stufen[-1][2]
    if nachfrage <= ee_ein:
        preis, grenz = 0.0, "Erneuerbare"
    elif nachfrage > gesamt:
        preis, grenz = ((DSM_PREIS, t("Lastmanagement", "demand response")) if nachfrage <= gesamt + dsm_gw
                        else (KNAPPHEIT, t("Knappheit", "scarcity")))
    else:
        grenz, preis = next((s[0], s[3]) for s in stufen if s[1] < nachfrage <= s[2] + 1e-9)
    with c2:
        fig = go.Figure()
        gezeigt = set()
        for name, von, bis, k in stufen:
            if bis - von <= 0:
                continue
            fig.add_scatter(x=[von, von, bis, bis], y=[0, k, k, 0], fill="toself", mode="lines",
                            line=dict(color="white", width=0.5), fillcolor=FARBE[name], name=kw(name),
                            legendgroup=name, showlegend=name not in gezeigt,
                            hovertemplate=f"{kw(name)}<br>{bis - von:.1f} GW<br>{k:.0f} €/MWh<extra></extra>")
            gezeigt.add(name)
            if von < nachfrage and preis > k:                      # Deckungsbeitrag (inframarginale Rente)
                fig.add_scatter(x=[von, von, min(bis, nachfrage), min(bis, nachfrage)], y=[k, preis, preis, k],
                                fill="toself", mode="lines", line=dict(width=0), fillcolor="rgba(39,174,96,.35)",
                                showlegend=False, hoverinfo="skip")
        fig.add_vline(x=nachfrage, line_color="#c0392b", line_width=3,
                      annotation_text=t("Nachfrage", "demand"), annotation_position="top")
        fig.add_hline(y=min(preis, 300), line_dash="dash", line_color="#c0392b",
                      annotation_text=t(f"Preis {preis:.0f} €/MWh", f"price {preis:.0f} €/MWh"),
                      annotation_position="top left")
        layout(fig, 460, xaxis_title=t("kumulierte verfügbare Leistung (GW)", "cumulative available capacity (GW)"),
               yaxis=dict(range=[0, min(max(mo["Grenzkosten"].max() * 1.1, preis * 1.15, 50), 320)], title="€/MWh"),
               xaxis=dict(range=[0, max(gesamt, nachfrage) * 1.03]))
        st.plotly_chart(fig, width="stretch")
    m = st.columns(3)
    m[0].metric(t("Markträumungspreis", "Market clearing price"), f"{preis:.1f} €/MWh")
    m[1].metric(t("Grenzkraftwerk", "Marginal plant"), kw(grenz))
    m[2].metric(t("Grüne Flächen", "Green areas"), t("Deckungsbeiträge", "contribution margins"))
    st.markdown(t(
        "**Pay-as-cleared:** Alle Kraftwerke links vom Schnittpunkt (*inframarginal*) erhalten den Preis des "
        "**Grenzkraftwerks** und verdienen die grüne Differenz. Kraftwerke rechts davon (*extramarginal*) kommen "
        "nicht zum Zug. Probiere: CO₂-Preis (links unter „Brennstoff- & CO₂-Preise“) auf 5 €/t und dann auf 150 €/t – die Reihenfolge von Kohle und "
        "Gas dreht sich (**Fuel Switch**).",
        "**Pay-as-cleared:** all plants left of the intersection (*infra-marginal*) receive the price of the "
        "**marginal plant** and earn the green difference. Plants to the right (*extra-marginal*) are not dispatched. "
        "Try: CO₂ price (left, under “fuel & CO₂ prices”) at 5 €/t and then at 150 €/t – the order of coal and gas flips (**fuel switch**)."))
    tab = (mo.groupby("Kraftwerk", sort=False)
             .agg(GW=("Verfuegbar", "sum"), lo=("Grenzkosten", "min"), hi=("Grenzkosten", "max"),
                  co2_lo=("CO2_t_MWh", "min"), co2_hi=("CO2_t_MWh", "max")).reset_index())
    tab = pd.DataFrame({t("Kraftwerk", "Plant"): tab["Kraftwerk"].map(kw),
                        t("verfügbar (GW)", "available (GW)"): tab["GW"].round(1),
                        t("Grenzkosten (€/MWh)", "marginal cost (€/MWh)"):
                            [f"{a:.0f}" if abs(b - a) < 0.5 else f"{a:.0f} – {b:.0f}" for a, b in zip(tab["lo"], tab["hi"])],
                        t("CO₂ (t/MWh_el)", "CO₂ (t/MWh_el)"):
                            [f"{a:.2f}" if abs(b - a) < 0.005 else f"{a:.2f} – {b:.2f}" for a, b in zip(tab["co2_lo"], tab["co2_hi"])]})
    st.caption(t("Jede Kraftwerksklasse besteht aus vier Blöcken mit leicht unterschiedlichem Wirkungsgrad – "
                 "ältere Anlagen sind teurer.",
                 "Each plant class consists of four blocks with slightly different efficiency – older plants are more expensive."))
    st.dataframe(tab, hide_index=True, width="stretch")

# ==============================================================================================
# 4  Dispatch-Simulation
# ==============================================================================================
with tabs[3]:
    st.subheader(t("Ein Jahr Strommarkt Stunde für Stunde", "One year of power market, hour by hour"))
    st.markdown(t(
        "Nachbau des Excel-Werkzeugs aus der Vorlesung: Last und Wind-/PV-Profile von 2017, jede Stunde wird die "
        "Residuallast (Last − Erneuerbare) nach der Merit Order gedeckt, der Preis ist die Grenzkosten des letzten "
        "Kraftwerks. Wind, PV, Brennstoffpreise, Kraftwerkspark und Flexibilität stellst du links neben der Grafik ein.",
        "Rebuild of the Excel tool from the lecture: load and wind/PV profiles of 2017; every hour the residual load "
        "(load − renewables) is covered along the merit order, the price is the marginal cost of the last plant. "
        "Set wind, PV, fuel prices, plant fleet and flexibility left of the chart."))
    prof = profile()
    sim = dispatch(prof, mo, won, woff, pv, **FLEX)

    c1, c2 = st.columns([1, 3])
    with c1:
        st.session_state.setdefault("ds_woche", 30)
        woche = st.slider(t("Kalenderwoche", "Calendar week"), 1, 52, key="ds_woche")
        zeige_2017 = st.checkbox(t("realen Preis 2017 zeigen", "show real 2017 price"), value=False, key="ds_2017")
        knapp = (sim["Last"] - sim[["Bio/Wasser", "Wind Onshore", "Wind Offshore", "Solar PV"]].sum(axis=1))
        st.button(t("🔎 Knappste Woche suchen", "🔎 Find tightest week"), width="stretch",
                  on_click=lambda wo: st.session_state.update(ds_woche=wo),
                  args=(int(min(52, knapp.to_numpy()[:52 * 168].argmax() // 168 + 1)),))
        marktumfeld("ds")
    w = sim.iloc[(woche - 1) * 168: woche * 168]
    mit_batt = batt_gw > 0
    fig = make_subplots(rows=2 if mit_batt else 1, cols=1, shared_xaxes=True, vertical_spacing=0.06,
                        row_heights=[0.75, 0.25] if mit_batt else [1.0],
                        specs=[[{"secondary_y": True}]] + ([[{"secondary_y": False}]] if mit_batt else []))
    reihen = [("Bio/Wasser", "Bio/Wasser")] + [(k, k) for k in dict.fromkeys(mo["Kraftwerk"])] + \
             [("Wind Offshore", "Wind Offshore (eingespeist)"), ("Wind Onshore", "Wind Onshore (eingespeist)"),
              ("Solar PV", "Solar PV (eingespeist)"), ("Batterie", "Batterie entladen"),
              ("Lastmanagement", "Lastmanagement"), ("Ungedeckt", "Ungedeckt")]
    for name, spalte in reihen:
        if w[spalte].max() <= 1e-6 and name in ("Batterie", "Lastmanagement", "Ungedeckt"):
            continue
        fig.add_scatter(x=w["zeit"], y=w[spalte], stackgroup="a", line=dict(width=0),
                        name=t("Batterie entladen", "Battery discharging") if name == "Batterie" else kw(name),
                        fillcolor=FARBE[name], row=1, col=1, secondary_y=False)
    fig.add_scatter(x=w["zeit"], y=w["Last"], name=t("Last", "Load"), line=dict(color="black", width=2),
                    row=1, col=1, secondary_y=False)
    if mit_batt:                                                       # Laden als negative Fläche unter der Nulllinie
        fig.add_scatter(x=w["zeit"], y=-w["Batterie laden"], stackgroup="b", name=t("Batterie laden", "Battery charging"),
                        line=dict(width=0), fillcolor="rgba(22,160,133,0.45)", row=1, col=1, secondary_y=False)
        fig.add_hline(y=0, line_color="grey", line_width=1, row=1, col=1)
    fig.add_scatter(x=w["zeit"], y=w["Preis"], name=t("Preis (Simulation)", "Price (simulation)"),
                    line=dict(color="#e60000", width=3, shape="hv"), row=1, col=1, secondary_y=True)
    if zeige_2017:
        fig.add_scatter(x=w["zeit"], y=prof["preis_2017"].iloc[(woche - 1) * 168: woche * 168],
                        name=t("Preis 2017 (real)", "Price 2017 (real)"), line=dict(color="#e60000", dash="dot", width=1.5),
                        row=1, col=1, secondary_y=True)
    if mit_batt:
        fig.add_scatter(x=w["zeit"], y=w["Batterie Füllstand"], name=t("Batterie-Füllstand (GWh)", "Battery state of charge (GWh)"),
                        fill="tozeroy", line=dict(color=FARBE["Batterie"], width=1.5), row=2, col=1)
        fig.update_yaxes(title_text="GWh", range=[0, batt_gw * batt_h * 1.05], row=2, col=1)
    # Nulllinien von Leistungs- und Preisachse übereinander legen
    gw_hi = float(max(w["Last"].max(), w[[s for _, s in reihen]].sum(axis=1).max())) * 1.05
    gw_lo = -float(w["Batterie laden"].max()) * 1.1 if mit_batt else 0.0
    p_hi = max(150, float(w["Preis"].max()) * 1.1)
    p_lo = min(float(w["Preis"].min()) * 1.1, 0.0)
    anteil = max(-gw_lo / (gw_hi - gw_lo) if gw_hi > gw_lo else 0, -p_lo / (p_hi - p_lo))   # Anteil unter null
    if anteil > 0:
        gw_lo, p_lo = -anteil / (1 - anteil) * gw_hi, -anteil / (1 - anteil) * p_hi
    fig.update_yaxes(title_text="GW", row=1, col=1, secondary_y=False, range=[gw_lo, gw_hi])
    fig.update_yaxes(title_text="€/MWh", row=1, col=1, secondary_y=True, range=[p_lo, p_hi])
    with c2:
        st.plotly_chart(layout(fig, 560 if mit_batt else 470,
                               title=t(f"Einsatz und Preis – KW {woche}", f"Dispatch and price – week {woche}")),
                        width="stretch")

    # Jahreskennzahlen
    preis_mittel = sim["Preis"].mean()
    mw_pv = marktwert(sim["Solar PV (eingespeist)"], sim["Preis"])
    mw_won = marktwert(sim["Wind Onshore (eingespeist)"], sim["Preis"])
    co2_mt = sim["CO2"].sum() / 1e3                                                  # kt → Mt
    ee_anteil = (sim[["Wind Onshore (eingespeist)", "Wind Offshore (eingespeist)", "Solar PV (eingespeist)", "Bio/Wasser"]]
                 .sum().sum() / sim["Last"].sum())
    h_dsm = int((sim["Lastmanagement"] > 1e-9).sum())
    h_ung = int((sim["Ungedeckt"] > 1e-9).sum())
    j = st.columns(5)
    j[0].metric(t("Ø Preis (Base)", "Avg. price (base)"), f"{preis_mittel:.1f} €/MWh")
    j[1].metric(t("EE-Anteil", "RE share"), f"{ee_anteil * 100:.0f} %")
    j[2].metric(t("Stunden mit Preis 0", "Hours with price 0"), f"{int((sim['Preis'] <= 0).sum())}")
    j[3].metric(t("Abregelung", "Curtailment"), f"{sim['Abregelung'].sum() / 1000:.1f} TWh")
    j[4].metric(t("CO₂-Emissionen", "CO₂ emissions"), f"{co2_mt:.0f} Mt")
    m = st.columns(4)
    m[0].metric(t("Marktwert PV", "Market value PV"), f"{mw_pv:.1f} €/MWh",
                t(f"Wertfaktor {mw_pv / preis_mittel:.2f}", f"value factor {mw_pv / preis_mittel:.2f}") if preis_mittel > 0 else None,
                delta_color="off")
    m[1].metric(t("Marktwert Wind an Land", "Market value onshore wind"), f"{mw_won:.1f} €/MWh",
                t(f"Wertfaktor {mw_won / preis_mittel:.2f}", f"value factor {mw_won / preis_mittel:.2f}") if preis_mittel > 0 else None,
                delta_color="off")
    m[2].metric(t("Lastmanagement", "Demand response"), t(f"{h_dsm} h", f"{h_dsm} h"),
                f"{sim['Lastmanagement'].sum():.0f} GWh", delta_color="off",
                help=t(f"Stunden, in denen der Kraftwerkspark nicht reicht und abschaltbare Lasten zum Preis von "
                       f"{DSM_PREIS:.0f} €/MWh einspringen.",
                       f"Hours in which the fleet is not sufficient and curtailable loads step in at {DSM_PREIS:.0f} €/MWh."))
    m[3].metric(t("Ungedeckte Last", "Unserved load"), f"{h_ung} h", f"{sim['Ungedeckt'].sum():.1f} GWh",
                delta_color="inverse" if h_ung else "off",
                help=t(f"Nicht einmal Lastmanagement reicht – Knappheitspreis {KNAPPHEIT:.0f} €/MWh angenommen.",
                       f"Not even demand response is enough – scarcity price {KNAPPHEIT:.0f} €/MWh assumed."))
    if mit_batt:
        erloes = float(((sim["Batterie entladen"] - sim["Batterie laden"]) * sim["Preis"]).sum()) / 1e3      # GWh·€/MWh → M€
        zyklen = sim["Batterie entladen"].sum() / (batt_gw * batt_h)
        p_laden = marktwert(sim["Batterie laden"], sim["Preis"])
        p_ent = marktwert(sim["Batterie entladen"], sim["Preis"])
        b = st.columns(4)
        b[0].metric(t("Batterie: Vollzyklen", "Battery: full cycles"), f"{zyklen:.0f} / a")
        b[1].metric(t("Ø Ladepreis", "Avg. charging price"), f"{p_laden:.1f} €/MWh")
        b[2].metric(t("Ø Entladepreis", "Avg. discharging price"), f"{p_ent:.1f} €/MWh")
        b[3].metric(t("Arbitrage-Erlös", "Arbitrage revenue"), f"{erloes:,.0f} Mio. €".replace(",", ".") if de() else f"€{erloes:,.0f} m",
                    t(f"{erloes * 1e3 / (batt_gw * 1e3):.0f} €/kW/a", f"{erloes * 1e3 / (batt_gw * 1e3):.0f} €/kW/a"),
                    delta_color="off")
        st.caption(t("Einfache Fahrweise: Die Batterie lädt, wenn die Residuallast unter ihrem Tagesmittel liegt, und entlädt "
                     "darüber – sie glättet also die Residuallast. Wirkungsgrad 85 % (Laden + Entladen). Keine Preisprognose, "
                     "keine Optimierung – ein echter Speicherbetreiber verdient mehr.",
                     "Simple operation: the battery charges when the residual load is below its daily mean and discharges "
                     "above it – it flattens the residual load. Round-trip efficiency 85 %. No price forecast, no "
                     "optimisation – a real storage operator earns more."))

    sortiert = np.sort(sim["Preis"].to_numpy())[::-1]
    fig = go.Figure()
    fig.add_scatter(x=np.arange(8760), y=sortiert, name=t("Simulation", "simulation"), line=dict(color="#e60000", width=2.5))
    fig.add_scatter(x=np.arange(8760), y=np.sort(prof["preis_2017"].to_numpy())[::-1], name=t("real 2017", "real 2017"),
                    line=dict(color="grey", dash="dot"))
    layout(fig, 300, xaxis_title=t("Stunden des Jahres (sortiert)", "Hours of the year (sorted)"), yaxis_title="€/MWh",
           yaxis=dict(range=[-50, 250]),
           title=t("Preisdauerlinie (Ausschnitt bis 250 €/MWh)", "Price duration curve (clipped at 250 €/MWh)"))
    st.plotly_chart(fig, width="stretch")
    if h_dsm + h_ung:
        st.caption(t(f"Nicht im Bild: {h_dsm} h mit {DSM_PREIS:.0f} €/MWh (Lastmanagement) und {h_ung} h mit "
                     f"{KNAPPHEIT:.0f} €/MWh (ungedeckt). Diese wenigen Stunden heben den Jahresmittelpreis spürbar an.",
                     f"Not shown: {h_dsm} h at {DSM_PREIS:.0f} €/MWh (demand response) and {h_ung} h at "
                     f"{KNAPPHEIT:.0f} €/MWh (unserved). These few hours noticeably raise the annual average price."))
    with st.expander(t("📝 Aufgaben (Kapitel 8)", "📝 Tasks (chapter 8)")):
        st.markdown(t(
            "Wie wirken sich folgende Ereignisse auf den Preis aus – **zu welchem Zeitpunkt, in welche Richtung**? "
            "Schau dir dazu eine Sommer- und eine Winterwoche an:\n"
            "1. mehr Wind  2. mehr PV  3. höherer CO₂-Preis  4. weniger Kohlekraftwerke verfügbar\n\n"
            "Vergleiche anschließend die Szenarien *2017*, *2022 Gaskrise* und *2035*. Warum ist der Durchschnittspreis "
            "2022 so hoch, obwohl mehr Erneuerbare installiert sind?\n\n"
            "Baue danach Kohle- und Gaskraftwerke im Kraftwerkspark ab, bis Knappheit auftritt (Knopf *Knappste Woche*). Wie viel "
            "Lastmanagement und wie viel Batterie braucht es, damit keine Last ungedeckt bleibt? Was passiert mit dem "
            "Ø Preis?\n\n"
            "*Grenzen des Modells:* nur einfache Batterie, kein Pumpspeicher, kein Import/Export, keine Mindestlaufzeiten und keine negativen "
            "Preise (Überschuss → Preis 0 und Abregelung).",
            "How do the following events affect the price – **at which time, in which direction**? Look at a summer "
            "and a winter week:\n"
            "1. more wind  2. more PV  3. higher CO₂ price  4. fewer coal plants available\n\n"
            "Then compare the scenarios *2017*, *2022 gas crisis* and *2035*. Why is the average price in 2022 so high "
            "although more renewables are installed?\n\n"
            "Then reduce coal and gas plants in the plant fleet until scarcity occurs (button *Find tightest week*). How much "
            "demand response and how much battery is needed so that no load stays unserved? What happens to the "
            "average price?\n\n"
            "*Model limits:* only a simple battery, no pumped hydro, no import/export, no minimum run times and no negative prices "
            "(surplus → price 0 and curtailment)."))

# ==============================================================================================
# 5  Marktwert & Kannibalisierung
# ==============================================================================================
with tabs[4]:
    st.subheader(t("Marktwert von Wind und PV: Was ist der Strom zur Einspeisezeit wert?", "Market value of wind and PV: what is the power worth when it is generated?"))
    st.latex(r"MW_i = \frac{\sum_t p_t \, E_{i,t}}{\sum_t E_{i,t}} \qquad WF_i = \frac{MW_i}{\bar p}")
    st.markdown(t(
        "Der **Marktwert** MW ist der mit der Erzeugung gewichtete Strompreis, der **Wertfaktor** WF setzt ihn ins "
        "Verhältnis zum Durchschnittspreis. Weil PV mittags überall gleichzeitig einspeist, senkt sie genau dann den "
        "Preis (**Merit-Order-Effekt**) – davon profitieren alle Verbraucher. Mit wachsendem PV-Anteil sinkt dadurch ihr Marktwert (Hirth 2013) – und Speicher, flexible Verbraucher und Netze, die den günstigen Strom aufnehmen, werden umso wertvoller.",
        "The **market value** MV is the generation-weighted electricity price; the **value factor** VF relates it to "
        "the average price. Because PV feeds in everywhere at noon at the same time, it lowers the price exactly then "
        "(**merit-order effect**) – which benefits all consumers. As the PV share grows, its market value therefore falls (Hirth 2013) – and storage, flexible consumers and grids that absorb the cheap power become all the more valuable."))

    @st.cache_data(show_spinner=False)
    def wertfaktoren(technik, mo_json, won, woff, pv, flex):
        mo_ = pd.read_json(StringIO(mo_json))
        p_ = profile()
        werte = np.linspace(0, 300 if technik == "pv" else 250, 16)
        zeilen = []
        for x in werte:
            args = dict(wind_on_gw=won, wind_off_gw=woff, pv_gw=pv, **dict(flex))
            args["pv_gw" if technik == "pv" else "wind_on_gw"] = x
            s = dispatch(p_, mo_, **args)
            spalte = "Solar PV" if technik == "pv" else "Wind Onshore"
            e = p_["cf_pv" if technik == "pv" else "cf_wind_on"].to_numpy()        # Profil, auch bei x = 0
            mw = marktwert(e if x == 0 else s[spalte + " (eingespeist)"], s["Preis"])
            zeilen.append((x, s["Preis"].mean(), mw, mw / s["Preis"].mean() if s["Preis"].mean() > 0 else np.nan))
        return pd.DataFrame(zeilen, columns=["GW", "Preis", "MW", "WF"])

    mo_json = mo.to_json()
    c0, c12 = st.columns([1, 3])
    with c0:
        marktumfeld("mw")
    c1, c2 = c12.columns(2)
    for spalte, technik, titel, aktuell in [(c1, "pv", "Photovoltaik" if de() else "Photovoltaics", pv),
                                            (c2, "wind", t("Wind an Land", "Onshore wind"), won)]:
        with spalte:
            with st.spinner(t("rechne …", "computing …")):
                wf = wertfaktoren(technik, mo_json, won, woff, pv, tuple(FLEX.items()))
            fig = make_subplots(specs=[[{"secondary_y": True}]])
            fig.add_scatter(x=wf["GW"], y=wf["Preis"], name=t("Ø Strompreis", "avg. price"), line=dict(color="grey", dash="dot"))
            fig.add_scatter(x=wf["GW"], y=wf["MW"], name=t("Marktwert", "market value"),
                            line=dict(color=FARBE["Solar PV" if technik == "pv" else "Wind Onshore"], width=3))
            fig.add_scatter(x=wf["GW"], y=wf["WF"], name=t("Wertfaktor (rechts)", "value factor (right)"),
                            line=dict(color="black", width=1.5), secondary_y=True)
            fig.add_vline(x=aktuell, line_dash="dash", line_color="#c0392b",
                          annotation_text=t("eingestellt", "selected"))
            fig.update_yaxes(title_text="€/MWh", secondary_y=False, rangemode="tozero")
            fig.update_yaxes(title_text=t("Wertfaktor", "value factor"), secondary_y=True, range=[0, 1.3])
            st.plotly_chart(layout(fig, 400, xaxis_title=t(f"installierte Leistung {titel} (GW)", f"installed capacity {titel} (GW)"),
                                   title=titel), width="stretch")
    st.caption(t("Alle anderen Annahmen wie links eingestellt (inkl. Batterie, gilt auch für Dispatch). Ohne Export – die Wirkung ist daher stärker "
                 "als in der Realität, wo Batterien, Pumpspeicher und Nachbarländer Mittagsspitzen aufnehmen.",
                 "All other assumptions as set on the left (incl. battery, shared with dispatch). Without exports – the effect is therefore stronger "
                 "than in reality, where batteries, pumped hydro and neighbouring countries absorb midday peaks."))
    with st.expander(t("📚 Was folgt daraus?", "📚 What follows from this?")):
        st.markdown(t(
            "- Erneuerbare werden **auch ohne Einspeisevorrang** zuerst eingesetzt – sie haben die niedrigsten Grenzkosten.\n"
            "- Der Merit-Order-Effekt senkt den Börsenpreis für alle – besonders in Stunden mit hoher Nachfrage.\n"
            "- Für Investoren zählt nicht der Durchschnittspreis, sondern der **Marktwert**: Liegt er unter den LCOE "
            "(Abschnitt Wirtschaftlichkeit), rechnet sich die Anlage am Markt nicht.\n"
            "- Gegenmittel: **Flexibilität** – Speicher, Lastverschiebung (E-Autos, Wärmepumpen), Elektrolyse, "
            "Netzausbau und Export; Ost-West-Ausrichtung von PV; Wind und PV mischen.",
            "- Renewables are dispatched first **even without priority dispatch** – they have the lowest marginal costs.\n"
            "- The merit-order effect lowers the wholesale price for everyone – especially in high-demand hours.\n"
            "- For investors it is not the average price that counts but the **market value**: if it is below the LCOE "
            "(section Economics), the plant does not pay off on the market.\n"
            "- Remedies: **flexibility** – storage, demand shifting (EVs, heat pumps), electrolysis, grid expansion and "
            "exports; east-west PV orientation; mixing wind and PV."))

# ==============================================================================================
# 6  EEG-Förderung
# ==============================================================================================
with tabs[5]:
    eeg_reiter()

# ==============================================================================================
# 7  Marktdesign & Quiz
# ==============================================================================================
with tabs[6]:
    st.subheader(t("Vom Terminmarkt bis zur Regelenergie", "From futures to balancing"))
    fig = go.Figure()
    maerkte = [
        (t("Terminmarkt (EEX)", "Futures market (EEX)"), -24 * 365 * 3, -24 * 2, "#8e44ad",
         t("Jahre bis Tage vorher: Absicherung gegen Preisrisiken", "years to days ahead: hedging price risk")),
        (t("Day-Ahead (EPEX)", "Day-ahead (EPEX)"), -36, -12, "#2471a3",
         t("Auktion um 12 Uhr am Vortag, ein Preis je Viertelstunde", "auction at 12:00 the day before, one price per quarter hour")),
        ("Intraday (EPEX)", -9, -0.08, "#17a589",
         t("kontinuierlich bis 5 min vor Lieferung: Prognosefehler ausgleichen", "continuous until 5 min before delivery: correct forecast errors")),
        (t("Regelenergie (ÜNB)", "Balancing (TSO)"), -0.08, 1, "#c0392b",
         t("Echtzeit: Frequenz bei 50 Hz halten", "real time: keep frequency at 50 Hz")),
    ]
    for k, (name, von, bis, farbe, txt) in enumerate(maerkte):
        def x(h):  # symmetrisch-logarithmische Zeitachse
            return -np.log10(1 - h) if h < 0 else np.log10(1 + h)
        fig.add_scatter(x=[x(von), x(bis), x(bis), x(von), x(von)], y=[k, k, k + 0.45, k + 0.45, k], fill="toself",
                        fillcolor=farbe, line=dict(width=0), mode="lines", name=name, hovertext=txt, hoverinfo="text")
        letzte = k == len(maerkte) - 1
        fig.add_annotation(x=x(bis) if letzte else (x(von) + x(bis)) / 2, y=k + 0.5, yanchor="bottom",
                           xanchor="right" if letzte else "center", showarrow=False,
                           text=f"<b>{name}</b> – {txt}" if k == 0 else f"<b>{name}</b>", font=dict(color=farbe, size=12))
    ticks = [-24 * 365, -24 * 30, -24, -1, 0, 1]
    fig.update_xaxes(tickvals=[(-np.log10(1 - h) if h < 0 else np.log10(1 + h)) for h in ticks],
                     ticktext=[t("1 Jahr", "1 year"), t("1 Monat", "1 month"), t("1 Tag", "1 day"),
                               t("1 h", "1 h"), t("Lieferung", "delivery"), "+1 h"])
    fig.add_vline(x=0, line_color="black", line_width=2)
    layout(fig, 300, showlegend=False, yaxis=dict(visible=False),
           title=t("Zeitliche Abfolge der Strommärkte (logarithmische Zeitachse)", "Timeline of electricity markets (logarithmic time axis)"))
    st.plotly_chart(fig, width="stretch")
    st.markdown("\n".join(f"- **{m[0]}:** {m[4]}" for m in maerkte[1:]))

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(t(
            "**Energy-Only-Markt:** Gehandelt wird nur Energie (MWh), keine vorgehaltene Leistung. Der Preis muss in "
            "Knappheitsstunden hoch genug steigen, damit auch selten laufende Kraftwerke ihre Fixkosten verdienen.\n\n"
            "**Gebotszonen:** Innerhalb einer Zone (Deutschland–Luxemburg, seit 2018 ohne Österreich) wird gehandelt, "
            "als wäre das Netz eine **Kupferplatte** – ein Preis für alle, egal wo erzeugt oder verbraucht wird.",
            "**Energy-only market:** only energy (MWh) is traded, not capacity held in reserve. In scarcity hours the "
            "price must rise high enough for rarely running plants to earn their fixed costs.\n\n"
            "**Bidding zones:** within a zone (Germany–Luxembourg, without Austria since 2018) trading happens as if "
            "the grid were a **copper plate** – one price for everyone, wherever power is generated or consumed."))
    with c2:
        st.markdown(t(
            "**Redispatch:** Das Marktergebnis der Kupferplatte ist physikalisch oft nicht machbar – Windstrom aus dem "
            "Norden kommt wegen Netzengpässen nicht in den Süden. Die Netzbetreiber regeln dann *vor* dem Engpass "
            "Erzeugung ab und *dahinter* hoch und erstatten die Kosten.\n\n"
            "**Regelenergie:** Kraftwerksausfälle und Prognosefehler lassen die Frequenz von 50 Hz abweichen. "
            "Primär-, Sekundär- und Minutenreserve gleichen das in Sekunden bis Minuten aus.",
            "**Redispatch:** the copper-plate market result is often not physically feasible – wind power from the north "
            "cannot reach the south due to grid congestion. Grid operators then curtail generation *before* the "
            "bottleneck, ramp up *behind* it and reimburse the costs.\n\n"
            "**Balancing:** plant outages and forecast errors make the frequency deviate from 50 Hz. Primary, secondary "
            "and tertiary reserves correct this within seconds to minutes."))

    st.divider()
    st.subheader(t("Quiz: Selbstkontrolle", "Quiz: self-check"))
    st.page_link("seiten/quiz.py", label=t("Zum Live-Quiz und allen Fragen", "To the live quiz and all questions"), icon="🎯")
    selbsttest(["strommaerkte"], key="s_quiz")

"""Reiter EEG-Förderung für die Seite Strommärkte: Grundideen, Marktprämien-Rechner, Fördervolumen gesamt mit Ausblick.

Alle Bestands- und Volumenzahlen sind gerundete Lehrwerte (Größenordnung nach ÜNB/BNetzA/BMWK), keine amtliche Statistik.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from kurs import de, t

MONATE_DE = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"]
MONATE_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
# Saisonprofile (Anteil an der Jahreserzeugung) und Börsenpreis relativ zum Jahresmittel
PROFIL = {"pv": np.array([2, 4, 8, 11, 13, 13, 13, 12, 9, 6, 3, 2], float),
          "wind": np.array([12, 11, 10, 8, 6, 5, 5, 6, 7, 9, 10, 11], float),
          "bio": np.ones(12)}
PREIS_SAISON = np.array([1.15, 1.10, 1.00, 0.90, 0.85, 0.85, 0.90, 0.95, 1.00, 1.05, 1.10, 1.15])
FARBE = {"pv": "#f1c40f", "wind": "#3498db", "off": "#1b4f72", "bio": "#27ae60"}


def _layout(fig, hoehe=380, **kw):
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.2))
    fig.update_layout(**kw)
    return fig


def _zahl(x, nk=0):
    s = f"{x:,.{nk}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if de() else s


def _monate():
    return MONATE_DE if de() else MONATE_EN


# ================================================================================================ Bestand (Lehrwerte)
# Zubau je Inbetriebnahmejahr in GW und mittlerer anzulegender Wert in ct/kWh
JAHRE = list(range(2000, 2026))
ZUBAU = {
    "pv": [0.05, 0.1, 0.1, 0.15, 0.6, 0.9, 0.8, 1.3, 2.0, 4.4, 7.4, 7.5, 7.6, 3.3, 1.9, 1.5, 1.5, 1.7, 2.9, 3.9, 4.9, 5.3,
           7.2, 14.6, 16.2, 16.0],
    "wind": [1.7, 2.6, 3.2, 2.6, 2.0, 1.8, 2.2, 1.7, 1.7, 1.9, 1.5, 2.0, 2.4, 3.0, 4.7, 3.7, 4.6, 5.3, 2.4, 1.0, 1.4, 1.9,
             2.4, 3.6, 3.3, 4.5],
    "off": [0] * 10 + [0.1, 0.1, 0.2, 0.2, 0.5, 2.3, 0.8, 1.3, 1.0, 1.1, 0.2, 0.0, 0.3, 0.3, 0.7, 1.5],
    "bio": [0.2] * 4 + [0.5] * 8 + [0.4, 0.3, 0.3] + [0.15] * 11,
}
AW = {
    "pv": [50, 50, 48, 46, 50, 48, 46, 44, 42, 38, 31, 26, 19, 14, 12, 10, 9, 8, 7, 6.5, 6, 6, 6.5, 7, 7, 6.5],
    "wind": [9.1] * 17 + [6.5, 6.2, 6.2, 6.2, 6.0, 6.2, 7.3, 7.3, 7.0],
    "off": [0] * 10 + [15] * 11 + [0] * 5,
    "bio": [10, 10, 10, 10] + [19] * 8 + [17, 16, 16] + [15] * 11,
}
VLS = {"pv": 950, "wind": 1900, "off": 3500, "bio": 5500}
HIST = pd.DataFrame({
    "Jahr": list(range(2005, 2027)),
    "Mrd €": [2.4, 3.3, 4.3, 4.7, 5.3, 8.3, 13.4, 14.2, 16.0, 21.5, 22.3, 22.9, 24.0, 23.6, 24.0, 30.9, 22.4, 4.0, 10.6, 18.5,
              17.0, 17.2],
})
UMLAGE = pd.DataFrame({"Jahr": list(range(2010, 2023)),
                       "ct/kWh": [2.05, 3.53, 3.59, 5.28, 6.24, 6.17, 6.35, 6.88, 6.79, 6.41, 6.76, 6.50, 3.72]})


def foerderbedarf(jahre, base, wf, zubau_neu, aw_neu, cfd_ab, neg_anteil):
    """Förderbedarf je Technologie und Jahr in Mrd €. Kohorten werden 21 Kalenderjahre gefördert (Inbetriebnahmejahr + 20)."""
    erg = {k: np.zeros(len(jahre)) for k in ZUBAU}
    kohorten = {k: list(zip(JAHRE, ZUBAU[k], AW[k])) for k in ZUBAU}
    for k in ZUBAU:
        for j in range(2026, max(jahre) + 1):
            kohorten[k].append((j, zubau_neu[k], aw_neu[k]))
    for i, y in enumerate(jahre):
        mw = {k: base * wf[k] for k in wf}  # €/MWh je Technologie
        for k, liste in kohorten.items():
            for c, gw, aw in liste:
                if not (c <= y <= c + 20) or gw <= 0:
                    continue
                twh = gw * VLS[k] / 1000 * (0.5 if c == y else 1.0)          # Inbetriebnahmejahr halb
                praemie = aw * 10 - mw[k]                                    # €/MWh
                if c >= 2025 and k == "pv":
                    twh_f = twh * (1 - neg_anteil)                            # keine Prämie bei negativen Preisen
                else:
                    twh_f = twh
                if praemie < 0 and not (cfd_ab and c >= cfd_ab):
                    praemie = 0.0                                            # einseitig: Überschuss bleibt beim Betreiber
                erg[k][i] += twh_f * praemie / 1000                          # TWh·€/MWh = Mio € → /1000 = Mrd €
    return erg


# ================================================================================================ Reiter
def reiter():
    st.subheader(t("EEG-Förderung: die Grundideen", "EEG support: the basic ideas"))
    st.markdown(t(
        "Das **Erneuerbare-Energien-Gesetz (EEG, seit 2000)** sorgt dafür, dass sich Wind-, Solar- und Biomasseanlagen "
        "rechnen, auch wenn der Börsenpreis allein nicht reicht. Die Idee hat sich in drei Stufen entwickelt:",
        "The **Renewable Energy Sources Act (EEG, since 2000)** ensures that wind, solar and biomass plants pay off even when "
        "the wholesale price alone is not enough. The idea has developed in three stages:"))
    k1, k2, k3 = st.columns(3)
    k1.info(t("**1 · Feste Einspeisevergütung (ab 2000)**\n\nDer Netzbetreiber nimmt jede kWh ab und zahlt 20 Jahre einen "
              "festen Satz. Einfach und sicher – aber die Anlage „spürt“ den Markt nicht.",
              "**1 · Fixed feed-in tariff (from 2000)**\n\nThe grid operator takes every kWh and pays a fixed rate for 20 years. "
              "Simple and safe – but the plant does not “feel” the market."))
    k2.info(t("**2 · Gleitende Marktprämie (ab 2012, Pflicht ab 2014)**\n\nDer Betreiber verkauft selbst an der Börse "
              "(Direktvermarktung). Die Prämie füllt die Lücke zum **anzulegenden Wert**: Prämie = anzulegender Wert − Marktwert.",
              "**2 · Sliding market premium (from 2012, mandatory from 2014)**\n\nThe operator sells on the exchange "
              "(direct marketing). The premium fills the gap to the **reference value**: premium = reference value − market value."))
    k3.info(t("**3 · Ausschreibungen (ab 2017)**\n\nDer anzulegende Wert wird nicht mehr festgelegt, sondern im Wettbewerb "
              "ermittelt: Wer am wenigsten Förderung braucht, bekommt den Zuschlag.",
              "**3 · Auctions (from 2017)**\n\nThe reference value is no longer set but determined competitively: whoever needs "
              "the least support wins."))

    # ----------------------------------------------------------------- Grafik: wie die Marktprämie wirkt
    st.markdown(t("**So wirkt die Marktprämie** – Erlös je MWh über ein Jahr. Spiele mit dem Preisniveau:",
                  "**How the market premium works** – revenue per MWh over a year. Play with the price level:"))
    g1, g2 = st.columns([1, 2.2])
    with g1:
        aw_g = st.slider(t("Anzulegender Wert (ct/kWh)", "Reference value (ct/kWh)"), 3.0, 12.0, 6.0, 0.1, key="eeg_g_aw")
        niveau = st.slider(t("Mittlerer Marktwert (€/MWh)", "Average market value (€/MWh)"), 10, 250, 50, 5, key="eeg_g_mw",
                           help=t("2022 lagen die Marktwerte zeitweise über 200 €/MWh.", "In 2022 market values were at times above 200 €/MWh."))
        art = st.radio(t("Prämie", "Premium"), [t("einseitig (heute)", "one-sided (today)"), t("zweiseitig (CfD)", "two-sided (CfD)")],
                       key="eeg_g_art")
        zweiseitig = art == t("zweiseitig (CfD)", "two-sided (CfD)")
    mw = niveau * PREIS_SAISON * np.array([1.0, 0.95, 0.9, 0.8, 0.75, 0.7, 0.75, 0.8, 0.9, 1.0, 1.1, 1.2])
    mw = mw * niveau / mw.mean()
    aw_e = aw_g * 10
    praemie = aw_e - mw
    pos = np.clip(praemie, 0, None)
    neg = np.clip(praemie, None, 0) if zweiseitig else np.zeros(12)
    with g2:
        fig = go.Figure()
        fig.add_bar(x=_monate(), y=np.minimum(mw, aw_e) if zweiseitig else mw, name=t("Markterlös", "Market revenue"), marker_color="#7f8c8d")
        fig.add_bar(x=_monate(), y=pos, name=t("Marktprämie (EEG-Konto)", "Market premium (EEG account)"), marker_color="#e67e22")
        if zweiseitig:
            fig.add_bar(x=_monate(), y=-neg, base=aw_e, name=t("Rückzahlung an den Staat", "Paid back to the state"),
                        marker_color="#c0392b", marker_pattern_shape="/")
        fig.add_hline(y=aw_e, line_dash="dash", line_color="#2c3e50", annotation_text=t("anzulegender Wert", "reference value"))
        _layout(fig, 340, barmode="stack", yaxis_title="€/MWh", title=t("Erlös je MWh im Jahresverlauf", "Revenue per MWh over the year"))
        st.plotly_chart(fig, width="stretch")
    if zweiseitig:
        st.caption(t("Beim zweiseitigen Differenzvertrag (Contract for Difference) zahlt der Betreiber zurück, was über dem "
                     "anzulegenden Wert liegt – er bekommt also immer genau den anzulegenden Wert. Die EU verlangt solche "
                     "Verträge für neue Förderungen ab 2027.",
                     "With a two-sided contract for difference the operator pays back anything above the reference value – so "
                     "it always receives exactly the reference value. The EU requires such contracts for new support from 2027."))
    else:
        st.caption(t("Einseitig: Liegt der Marktwert über dem anzulegenden Wert, gibt es keine Prämie, aber der Betreiber behält "
                     "den höheren Markterlös (so 2022). In Stunden mit negativen Preisen entfällt die Prämie für neue Anlagen.",
                     "One-sided: if the market value exceeds the reference value there is no premium, but the operator keeps the "
                     "higher market revenue (as in 2022). In hours with negative prices new plants receive no premium."))

    with st.expander(t("Wer bezahlt? Von der EEG-Umlage zum Bundeshaushalt", "Who pays? From the EEG levy to the federal budget")):
        c1, c2 = st.columns([1.3, 1])
        fig = go.Figure(go.Bar(x=UMLAGE["Jahr"], y=UMLAGE["ct/kWh"], marker_color="#8e44ad",
                               text=[_zahl(v, 2) for v in UMLAGE["ct/kWh"]], textposition="outside", cliponaxis=False))
        _layout(fig, 300, yaxis=dict(title="ct/kWh", range=[0, 8]), title=t("EEG-Umlage auf den Strompreis", "EEG levy on the power price"))
        c1.plotly_chart(fig, width="stretch")
        c2.markdown(t(
            "- Bis Mitte 2022 zahlten die Stromkunden die Differenz über die **EEG-Umlage** (Höchstwert 6,88 ct/kWh 2017).\n"
            "- Seit 1. Juli 2022 kommt das Geld aus dem **Bundeshaushalt** (Klima- und Transformationsfonds).\n"
            "- Die Übertragungsnetzbetreiber führen das **EEG-Konto**: Einnahmen aus dem Verkauf, Ausgaben für Vergütungen und Prämien.",
            "- Until mid-2022 electricity customers paid the difference via the **EEG levy** (peak 6.88 ct/kWh in 2017).\n"
            "- Since 1 July 2022 the money comes from the **federal budget** (Climate and Transformation Fund).\n"
            "- The transmission system operators keep the **EEG account**: income from sales, expenses for tariffs and premiums."))

    # ----------------------------------------------------------------- Rechner
    st.subheader(t("Rechner: Marktprämie für Wind, PV und Biomasse", "Calculator: market premium for wind, PV and biomass"))
    TECH = {t("🌬️ Wind an Land", "🌬️ Onshore wind"): dict(k="wind", p=5.0, vls=2500, aw=6.9, wf=0.80, neg=5),
            t("☀️ PV-Freifläche", "☀️ Ground-mounted PV"): dict(k="pv", p=10.0, vls=1000, aw=4.7, wf=0.55, neg=15),
            t("🌱 Biomasse (Biogas-BHKW)", "🌱 Biomass (biogas CHP)"): dict(k="bio", p=1.0, vls=4500, aw=17.5, wf=1.05, neg=0)}
    wahl = st.segmented_control(t("Technologie", "Technology"), list(TECH), default=list(TECH)[0], key="eeg_tech") or list(TECH)[0]
    T = TECH[wahl]
    k = T["k"]
    r1, r2 = st.columns([1, 2])
    with r1:
        p_mw = st.number_input(t("Leistung (MW)", "Capacity (MW)"), 0.1, 500.0, T["p"], 0.5, key=f"eeg_p_{k}")
        vls = st.number_input(t("Volllaststunden (h/Jahr)", "Full-load hours (h/year)"), 300, 8000, T["vls"], 50, key=f"eeg_v_{k}")
        aw = st.number_input(t("Anzulegender Wert (ct/kWh)", "Reference value (ct/kWh)"), 1.0, 30.0, T["aw"], 0.1, key=f"eeg_aw_{k}",
                             help=t("Typische Zuschlagswerte 2024/25: PV-Freifläche ≈ 4,7, Wind an Land ≈ 6,9, Biomasse ≈ 17–19 ct/kWh.",
                                    "Typical award values 2024/25: ground-mounted PV ≈ 4.7, onshore wind ≈ 6.9, biomass ≈ 17–19 ct/kWh."))
        base = st.slider(t("Börsenpreis im Jahresmittel (€/MWh)", "Average wholesale price (€/MWh)"), 20, 200, 80, 5, key=f"eeg_b_{k}")
        wf = st.slider(t("Wertfaktor (Marktwert / Börsenpreis)", "Value factor (market value / price)"), 0.3, 1.3, T["wf"], 0.05, key=f"eeg_wf_{k}")
        neg = st.slider(t("Erzeugung in Stunden mit negativen Preisen (%)", "Generation in hours with negative prices (%)"),
                        0, 40, T["neg"], key=f"eeg_n_{k}") / 100
        mw_art = st.radio(t("Marktwert", "Market value"), [t("je Monat", "monthly"), t("je Jahr", "annual")], horizontal=True,
                          key=f"eeg_mwa_{k}", help=t("Je nach EEG-Fassung wird der Monats- oder der Jahresmarktwert angesetzt.",
                                                    "Depending on the EEG version the monthly or the annual market value is used."))
    prof = PROFIL[k] / PROFIL[k].sum()
    e_mon = p_mw * vls * prof                                              # MWh je Monat
    mw_mon = base * PREIS_SAISON * wf
    if mw_art == t("je Jahr", "annual"):
        mw_mon = np.full(12, (mw_mon * e_mon).sum() / e_mon.sum())
    praem = np.clip(aw * 10 - mw_mon, 0, None)                             # €/MWh
    foerd = praem * e_mon * (1 - neg)                                      # €
    markt = mw_mon * e_mon
    with r2:
        fig = go.Figure()
        fig.add_bar(x=_monate(), y=markt / 1e3, name=t("Markterlös", "Market revenue"), marker_color="#7f8c8d")
        fig.add_bar(x=_monate(), y=foerd / 1e3, name=t("Marktprämie", "Market premium"), marker_color=FARBE[k] if k != "pv" else "#e67e22")
        fig.add_scatter(x=_monate(), y=e_mon, name=t("Erzeugung (MWh, rechts)", "Generation (MWh, right)"), yaxis="y2",
                        line=dict(color="#2c3e50", width=2, dash="dot"))
        _layout(fig, 360, barmode="stack", yaxis=dict(title="T€"), yaxis2=dict(title="MWh", overlaying="y", side="right", showgrid=False),
                title=t("Erlöse je Monat", "Revenue per month"))
        st.plotly_chart(fig, width="stretch")
        e_ges = e_mon.sum()
        m = st.columns(4)
        m[0].metric(t("Erzeugung", "Generation"), f"{_zahl(e_ges)} MWh")
        m[1].metric(t("Marktprämie / Jahr", "Premium / year"), f"{_zahl(foerd.sum() / 1e3)} T€")
        m[2].metric(t("Prämie je MWh", "Premium per MWh"), f"{_zahl(foerd.sum() / e_ges, 1)} €")
        m[3].metric(t("Gesamterlös je MWh", "Total revenue per MWh"), f"{_zahl((foerd.sum() + markt.sum()) / e_ges, 1)} €")
    st.caption(t("Die Prämie wird je MWh als Differenz aus anzulegendem Wert und Marktwert der Technologie gezahlt – unabhängig "
                 "davon, zu welchem Preis der Betreiber tatsächlich verkauft. Wer besser als der Durchschnitt vermarktet "
                 "(z. B. flexible Biogasanlagen), verdient mehr.",
                 "The premium is paid per MWh as the difference between reference value and the technology's market value – "
                 "regardless of the price at which the operator actually sells. Whoever markets better than average "
                 "(e.g. flexible biogas plants) earns more."))

    # ----------------------------------------------------------------- Fördervolumen gesamt
    st.subheader(t("Fördervolumen gesamt: Rückblick und Ausblick", "Total support volume: review and outlook"))
    st.markdown(t(
        "Wie viel kostet die EEG-Förderung insgesamt? Der Bedarf hängt vor allem vom **Börsenpreis** ab und davon, wann die "
        "teuren Altanlagen (PV aus 2009–2012 mit 25–40 ct/kWh) nach 20 Jahren aus der Förderung fallen. Spiele mit den Annahmen:",
        "How much does EEG support cost in total? Demand depends mainly on the **wholesale price** and on when the expensive old "
        "plants (PV from 2009–2012 at 25–40 ct/kWh) leave support after 20 years. Play with the assumptions:"))
    a1, a2, a3 = st.columns(3)
    with a1:
        st.markdown(t("**Markt**", "**Market**"))
        b_f = st.slider(t("Börsenpreis ab 2026 (€/MWh)", "Wholesale price from 2026 (€/MWh)"), 30, 160, 85, 5, key="eeg_f_base")
        wf_pv = st.slider(t("Wertfaktor PV", "Value factor PV"), 0.3, 1.0, 0.55, 0.05, key="eeg_f_wfpv")
        wf_w = st.slider(t("Wertfaktor Wind", "Value factor wind"), 0.5, 1.0, 0.80, 0.05, key="eeg_f_wfw")
    with a2:
        st.markdown(t("**Zubau je Jahr (GW)**", "**Additions per year (GW)**"))
        z_pv = st.slider("PV", 0, 30, 18, key="eeg_f_zpv")
        z_w = st.slider(t("Wind an Land", "Onshore wind"), 0, 15, 8, key="eeg_f_zw")
        z_o = st.slider(t("Wind auf See", "Offshore wind"), 0, 6, 2, key="eeg_f_zo")
    with a3:
        st.markdown(t("**Neue Anlagen: anzulegender Wert (ct/kWh)**", "**New plants: reference value (ct/kWh)**"))
        aw_pv = st.slider("PV ", 3.0, 10.0, 5.5, 0.1, key="eeg_f_awpv", help=t("Mittel aus Dach (höher) und Freifläche (niedriger).",
                                                                               "Average of rooftop (higher) and ground-mounted (lower)."))
        aw_w = st.slider(t("Wind an Land ", "Onshore wind "), 4.0, 9.0, 7.0, 0.1, key="eeg_f_aww")
        aw_o = st.slider(t("Wind auf See ", "Offshore wind "), 0.0, 12.0, 0.0, 0.5, key="eeg_f_awo",
                         help=t("Bisherige Zuschläge: 0 ct (ohne Förderung).", "Past awards: 0 ct (no support)."))
    o1, o2 = st.columns(2)
    neg_f = o1.slider(t("Neue PV: Erzeugung bei negativen Preisen ohne Prämie (%)", "New PV: generation at negative prices without premium (%)"),
                      0, 40, 15, key="eeg_f_neg") / 100
    cfd = o2.toggle(t("Zweiseitige Differenzverträge für neue Anlagen ab 2027", "Two-sided contracts for difference for new plants from 2027"),
                    value=False, key="eeg_f_cfd")
    jahre = list(range(2025, 2046))
    erg = foerderbedarf(jahre, b_f, {"pv": wf_pv, "wind": wf_w, "off": 0.85, "bio": 1.05},
                        {"pv": z_pv, "wind": z_w, "off": z_o, "bio": 0.0}, {"pv": aw_pv, "wind": aw_w, "off": aw_o, "bio": 15.0},
                        2027 if cfd else None, neg_f)
    # 2025 mit dem Börsenpreis 2025 (≈ 85 €/MWh) wie gesetzt; Modell ab 2025
    namen = {"pv": "PV", "wind": t("Wind an Land", "Onshore wind"), "off": t("Wind auf See", "Offshore wind"), "bio": t("Biomasse", "Biomass")}
    fig = go.Figure()
    hist = HIST[HIST["Jahr"] <= 2024]
    fig.add_bar(x=hist["Jahr"], y=hist["Mrd €"], name=t("Ist (gerundet)", "Actual (rounded)"), marker_color="#bdc3c7")
    for kk in ["bio", "off", "wind", "pv"]:
        fig.add_bar(x=jahre, y=erg[kk], name=namen[kk], marker_color=FARBE[kk])
    summe = sum(erg.values())
    fig.add_scatter(x=jahre, y=summe, mode="lines", line=dict(color="#2c3e50", width=2), name=t("Summe Modell", "Model total"))
    fig.add_vline(x=2024.5, line_dash="dot", line_color="#7f8c8d")
    fig.add_annotation(x=2015, y=33, text=t("EEG-Umlage (Stromkunden)", "EEG levy (consumers)"), showarrow=False, font=dict(color="#7f8c8d"))
    fig.add_annotation(x=2035, y=33, text=t("Bundeshaushalt – Modell", "Federal budget – model"), showarrow=False, font=dict(color="#7f8c8d"))
    _layout(fig, 460, barmode="relative", yaxis=dict(title=t("Mrd € je Jahr", "bn € per year"), range=[min(-5, summe.min() * 1.2), 36]),
            title=t("EEG-Förderbedarf (Differenzkosten)", "EEG support need (differential costs)"))
    st.plotly_chart(fig, width="stretch")
    m = st.columns(4)
    m[0].metric(t("Modell 2025", "Model 2025"), f"{_zahl(summe[0], 1)} Mrd €")
    m[1].metric("2030", f"{_zahl(summe[jahre.index(2030)], 1)} Mrd €")
    m[2].metric("2035", f"{_zahl(summe[jahre.index(2035)], 1)} Mrd €")
    m[3].metric(t("Summe 2025–2045", "Total 2025–2045"), f"{_zahl(summe.sum())} Mrd €")
    st.caption(t(
        "Graue Balken: gerundete Ist-Werte bzw. Schätzungen (Größenordnung nach Übertragungsnetzbetreibern und BMWK; 2020 hoch "
        "wegen niedriger Corona-Preise, 2022 niedrig wegen der hohen Preise in der Energiekrise). Farbige Balken: einfaches "
        "Kohortenmodell mit Lehrwerten – Anlagen erhalten 20 Jahre die Marktprämie, Biomasse ohne Anschlussförderung. "
        "Der Modellwert 2025 trifft die Größenordnung des Ist-Werts (rund 17 Mrd €).",
        "Grey bars: rounded actual values or estimates (order of magnitude after transmission system operators and BMWK; 2020 "
        "high due to low COVID prices, 2022 low due to high prices in the energy crisis). Coloured bars: simple cohort model "
        "with teaching values – plants receive the premium for 20 years, biomass without follow-up support. The model value "
        "for 2025 matches the order of magnitude of the actual value (about 17 bn €)."))
    st.info(t("Probiere: Börsenpreis auf 50 €/MWh senken (mehr Förderbedarf) oder auf 130 €/MWh erhöhen (weniger). Ab etwa "
              "2030 fallen die teuren Solar-Altanlagen heraus – der Bedarf sinkt dann deutlich, wenn neue Anlagen günstig bleiben. "
              "Mit zweiseitigen Differenzverträgen fließt bei hohen Preisen Geld zurück (negative Balken).",
              "Try: lower the wholesale price to 50 €/MWh (more support need) or raise it to 130 €/MWh (less). From around 2030 the "
              "expensive old solar plants drop out – the need then falls markedly if new plants stay cheap. With two-sided "
              "contracts for difference money flows back at high prices (negative bars)."))

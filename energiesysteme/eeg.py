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
    "bio": [0.2] * 4 + [0.5] * 5 + [0.9] * 3 + [0.6, 0.3, 0.3] + [0.15] * 11,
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


def foerderbedarf(jahre, base, wf, zubau_neu, aw_neu, cfd_ab, neg_anteil, bio_anschluss=0.0, bio_aw_ans=19.0, bio_flex=0.55):
    """Förderbedarf je Technologie und Jahr in Mrd €. Kohorten werden 21 Kalenderjahre gefördert (Inbetriebnahmejahr + 20).

    Biomasse: Ein Anteil bio_anschluss der Altanlagen (bis 2025) erhält nach 20 Jahren 10 Jahre Anschlussförderung mit
    bio_aw_ans (ct/kWh), dann flexibel mit reduzierter Bemessungsleistung (bio_flex der bisherigen Arbeit)."""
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
        for c, gw, _ in kohorten["bio"]:                                     # Anschlussförderung Biomasse
            if c <= 2025 and c + 20 < y <= c + 30 and bio_anschluss > 0:
                twh = gw * VLS["bio"] / 1000 * bio_flex * bio_anschluss
                erg["bio"][i] += twh * max(bio_aw_ans * 10 - mw["bio"], 0.0) / 1000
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

    eigene_anlage()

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
    st.caption(t("Vereinfacht auf Monats- bzw. Jahresbasis: Marktwert und Wertfaktor stehen hier für den Durchschnitt der Technologie. Die Prämie wird je MWh als Differenz aus anzulegendem Wert und Marktwert der Technologie gezahlt – unabhängig "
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
    st.markdown(t("**🌱 Biomasse** – die teuerste Technologie je kWh (Brennstoff kostet!). Die ersten Biogasanlagen fallen "
                  "gerade aus der Förderung; ohne Anschlussförderung müssten viele schließen.",
                  "**🌱 Biomass** – the most expensive technology per kWh (fuel costs money!). The first biogas plants are now "
                  "leaving support; without follow-up support many would have to close."))
    b1, b2, b3, b4 = st.columns(4)
    ans = b1.slider(t("Anschlussförderung für Altanlagen (%)", "Follow-up support for old plants (%)"), 0, 100, 50, 10, key="eeg_f_bans",
                    help=t("Anteil der Anlagen, die nach 20 Jahren weitere 10 Jahre gefördert werden (Biomassepaket 2025).",
                           "Share of plants supported for another 10 years after 20 years (biomass package 2025).")) / 100
    aw_ans = b2.slider(t("Anzulegender Wert Anschluss (ct/kWh)", "Reference value follow-up (ct/kWh)"), 12.0, 24.0, 19.0, 0.5, key="eeg_f_bawa")
    flex = b3.slider(t("Arbeit nach Flexibilisierung (%)", "Energy after flexibilisation (%)"), 30, 100, 55, 5, key="eeg_f_bflex",
                     help=t("Flexible Anlagen erzeugen weniger, aber zu teuren Stunden (doppelte Leistung, halbe Arbeit).",
                            "Flexible plants generate less but at expensive hours (double capacity, half the energy).")) / 100
    z_b = b4.slider(t("Neue Biomasse (GW/Jahr)", "New biomass (GW/year)"), 0.0, 0.5, 0.1, 0.05, key="eeg_f_zb")
    aw_b = 18.0
    jahre = list(range(2025, 2046))
    erg = foerderbedarf(jahre, b_f, {"pv": wf_pv, "wind": wf_w, "off": 0.85, "bio": 1.05 + 0.25 * (1 - flex)},
                        {"pv": z_pv, "wind": z_w, "off": z_o, "bio": z_b}, {"pv": aw_pv, "wind": aw_w, "off": aw_o, "bio": aw_b},
                        2027 if cfd else None, neg_f, ans, aw_ans, flex)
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
    anteil_bio = erg["bio"].sum() / max(summe.sum(), 1e-9) * 100
    m = st.columns(5)
    m[4].metric(t("davon Biomasse", "of which biomass"), f"{_zahl(anteil_bio)} %")
    m[0].metric(t("2025 (Mrd €)", "2025 (bn €)"), _zahl(summe[0], 1))
    m[1].metric(t("2030 (Mrd €)", "2030 (bn €)"), _zahl(summe[jahre.index(2030)], 1))
    m[2].metric(t("2035 (Mrd €)", "2035 (bn €)"), _zahl(summe[jahre.index(2035)], 1))
    m[3].metric(t("2025–45 (Mrd €)", "2025–45 (bn €)"), _zahl(summe.sum()))
    st.caption(t(
        "Graue Balken: gerundete Ist-Werte bzw. Schätzungen (Größenordnung nach Übertragungsnetzbetreibern und BMWK; 2020 hoch "
        "wegen niedriger Corona-Preise, 2022 niedrig wegen der hohen Preise in der Energiekrise). Farbige Balken: einfaches "
        "Kohortenmodell mit Lehrwerten – Anlagen erhalten 20 Jahre die Marktprämie, Biomasse-Altanlagen wahlweise 10 Jahre Anschlussförderung. "
        "Der Modellwert 2025 trifft die Größenordnung des Ist-Werts (rund 17 Mrd €).",
        "Grey bars: rounded actual values or estimates (order of magnitude after transmission system operators and BMWK; 2020 "
        "high due to low COVID prices, 2022 low due to high prices in the energy crisis). Coloured bars: simple cohort model "
        "with teaching values – plants receive the premium for 20 years, old biomass plants optionally 10 years of follow-up support. The model value "
        "for 2025 matches the order of magnitude of the actual value (about 17 bn €)."))
    st.info(t("Probiere: Börsenpreis auf 50 €/MWh senken (mehr Förderbedarf) oder auf 130 €/MWh erhöhen (weniger). Ab etwa "
              "2030 fallen die teuren Solar-Altanlagen heraus – der Bedarf sinkt dann deutlich, wenn neue Anlagen günstig bleiben. "
              "Mit zweiseitigen Differenzverträgen fließt bei hohen Preisen Geld zurück (negative Balken).",
              "Try: lower the wholesale price to 50 €/MWh (more support need) or raise it to 130 €/MWh (less). From around 2030 the "
              "expensive old solar plants drop out – the need then falls markedly if new plants stay cheap. With two-sided "
              "contracts for difference money flows back at high prices (negative bars)."))


# ================================================================================================ Meine Anlage
STUNDEN = np.arange(24)
PREIS_TAG = np.array([70, 65, 62, 60, 62, 70, 85, 90, 70, 45, 25, 10, 0, 5, 20, 40, 65, 95, 120, 130, 115, 100, 90, 80], float)
# Korrekturfaktor Wind an Land nach Standortgüte (Referenzertragsmodell, EEG 2023)
GUETE = {50: 1.55, 60: 1.42, 70: 1.29, 80: 1.16, 90: 1.07, 100: 1.00, 110: 0.94, 120: 0.89, 130: 0.85, 140: 0.81, 150: 0.79}


def _glocke(mitte, breite):
    return np.exp(-0.5 * ((STUNDEN - mitte) / breite) ** 2)


def _profile(tech, variante):
    """Normierte Profile (Summe = 1): Durchschnitt aller Anlagen in DE und die eigene Anlage."""
    if tech == "pv":
        schnitt = _glocke(13, 2.6)
        schnitt[(STUNDEN < 6) | (STUNDEN > 20)] = 0
        if variante == 1:                                    # Ost-West: zwei flachere Buckel, ≈ 10 % weniger Energie
            eigen = 0.9 * (_glocke(10.5, 2.2) + _glocke(15.5, 2.2))
            eigen[(STUNDEN < 6) | (STUNDEN > 20)] = 0
            eigen = eigen / eigen.sum() * 0.9
        elif variante == 2:                                  # Süd + Batterie: 40 % der Mittagsspitze in den Abend
            eigen = schnitt / schnitt.sum()
            mittag = (STUNDEN >= 11) & (STUNDEN <= 15)
            verschoben = eigen[mittag].sum() * 0.4
            eigen = eigen.copy()
            eigen[mittag] *= 0.6
            abend = (STUNDEN >= 18) & (STUNDEN <= 21)
            eigen[abend] += verschoben * 0.9 / abend.sum()   # 10 % Speicherverluste
        else:
            eigen = schnitt / schnitt.sum()
    else:
        schnitt = 1.0 + 0.25 * np.cos((STUNDEN - 2) / 24 * 2 * np.pi)   # nachts etwas mehr Wind
        if variante == 1:
            eigen = _glocke(13, 3.5) + 0.2
        elif variante == 2:
            eigen = _glocke(20, 3.0) + 0.2
        else:
            eigen = schnitt.copy()
        eigen = eigen / eigen.sum()
    return schnitt / schnitt.sum(), eigen


def eigene_anlage():
    st.subheader(t("Wie viel bekommt **meine** Anlage? Anzulegender Wert und Marktprämie genau",
                   "How much does **my** plant get? Reference value and market premium in detail"))
    st.markdown(t(
        "Wichtig ist die Trennung: Der **anzulegende Wert** gehört zur **eigenen Anlage** (eigenes Gebot, bei Wind zusätzlich "
        "der Standort). Der **Marktwert**, von dem er abgezogen wird, ist dagegen der **Durchschnitt aller Anlagen** derselben "
        "Technologie in Deutschland. Die Prämie wird für jede **selbst eingespeiste** kWh gezahlt – den Strom verkauft der "
        "Betreiber aber zu den Preisen **seiner** Einspeisestunden. Am Beispieltag:",
        "The key is the separation: the **reference value** belongs to **your own plant** (your own bid, for wind also the "
        "site). The **market value** it is compared with, however, is the **average of all plants** of that technology in "
        "Germany. The premium is paid for every kWh **you feed in** – but you sell the power at the prices of **your** "
        "feed-in hours. On an example day:"))
    TECH = {t("☀️ PV", "☀️ PV"): "pv", t("🌬️ Wind an Land", "🌬️ Onshore wind"): "wind"}
    VAR = {"pv": [t("Süd (wie der Durchschnitt)", "South (like the average)"), t("Ost-West", "East-west"),
                  t("Süd + Batterie (Mittag → Abend)", "South + battery (noon → evening)")],
           "wind": [t("wie der Durchschnitt", "like the average"), t("weht vor allem mittags", "blows mostly at noon"),
                    t("weht vor allem abends", "blows mostly in the evening")]}
    q1, q2, q3 = st.columns([1.1, 1.2, 1])
    with q1:
        tw = st.segmented_control(t("Technologie", "Technology"), list(TECH), default=list(TECH)[0], key="eeg_e_tech") or list(TECH)[0]
        k = TECH[tw]
        var = st.radio(t("Einspeiseprofil meiner Anlage", "Feed-in profile of my plant"), VAR[k], key=f"eeg_e_var_{k}")
        vi = VAR[k].index(var)
    with q2:
        gebot = st.number_input(t("Mein Zuschlagswert (ct/kWh)", "My award value (ct/kWh)"), 2.0, 12.0, 4.7 if k == "pv" else 6.9, 0.1,
                                key=f"eeg_e_geb_{k}")
        if k == "wind":
            guete = st.select_slider(t("Standortgüte (% des Referenzstandorts)", "Site quality (% of reference site)"),
                                     list(GUETE), value=80, key="eeg_e_guete",
                                     help=t("Referenzertragsmodell: Schwächere Standorte bekommen einen höheren anzulegenden Wert, "
                                            "damit Wind nicht nur an der Küste gebaut wird.",
                                            "Reference yield model: weaker sites get a higher reference value so that wind is "
                                            "not only built on the coast."))
            kf = GUETE[guete]
        else:
            kf = 1.0
    with q3:
        mittag = st.slider(t("Mittagspreise verschieben (€/MWh)", "Shift noon prices (€/MWh)"), -60, 40, 0, 5, key="eeg_e_mittag",
                           help=t("Viel PV im Netz drückt die Mittagspreise, bis ins Negative.", "Lots of PV pushes noon prices down, even below zero."))
        mwh = st.number_input(t("Meine Einspeisung an diesem Tag (MWh)", "My feed-in on this day (MWh)"), 1.0, 500.0, 50.0, 5.0, key=f"eeg_e_mwh_{k}")
    c2 = st.container()
    preis = PREIS_TAG.copy()
    preis[10:16] += mittag
    schnitt, eigen = _profile(k, vi)
    aw = gebot * 10 * kf                                            # €/MWh, gehört zur Anlage
    mw_tech = float((preis * schnitt).sum())                        # €/MWh, Durchschnitt aller Anlagen
    praemie = max(aw - mw_tech, 0.0)
    e_std = eigen / eigen.sum() * mwh                               # MWh je Stunde, eigene Anlage
    ohne = preis < 0                                                # keine Prämie bei negativen Preisen
    markt_eigen = float((preis * e_std).sum())                      # € aus eigenem Verkauf
    praemie_eigen = praemie * float(e_std[~ohne].sum())
    mw_eigen = markt_eigen / e_std.sum()
    with c2:
        fig = go.Figure()
        fig.add_bar(x=STUNDEN, y=preis, name=t("Börsenpreis (€/MWh)", "Wholesale price (€/MWh)"),
                    marker_color=["#c0392b" if p < 0 else "#bdc3c7" for p in preis])
        fig.add_scatter(x=STUNDEN, y=schnitt / schnitt.max(), yaxis="y2", name=t("Durchschnitt aller Anlagen", "Average of all plants"),
                        line=dict(color="#2c3e50", dash="dot", width=2))
        fig.add_scatter(x=STUNDEN, y=e_std / (schnitt / schnitt.sum() * mwh).max(), yaxis="y2", name=t("meine Anlage", "my plant"),
                        line=dict(color=FARBE[k] if k == "wind" else "#e67e22", width=3), fill="tozeroy",
                        fillcolor="rgba(230,126,34,.15)" if k == "pv" else "rgba(52,152,219,.15)")
        _layout(fig, 330, yaxis=dict(title="€/MWh"), yaxis2=dict(title=t("Einspeisung (relativ)", "Feed-in (relative)"), overlaying="y",
                side="right", range=[0, 1.6], showgrid=False), xaxis=dict(title=t("Stunde", "Hour"), dtick=3),
                title=t("Beispieltag: Preise und Einspeisung", "Example day: prices and feed-in"))
        h1, h2 = st.columns([2.6, 1])
        h1.plotly_chart(fig, width="stretch")
        farbe_eigen = FARBE[k] if k == "wind" else "#e67e22"
        fb = go.Figure(go.Bar(x=[t("alle<br>Anlagen", "all<br>plants"), t("meine<br>Anlage", "my<br>plant")], y=[mw_tech, mw_eigen],
                              marker_color=["#2c3e50", farbe_eigen], text=[f"{_zahl(mw_tech, 1)}", f"{_zahl(mw_eigen, 1)}"],
                              textposition="outside", cliponaxis=False))
        lo = min(0.0, mw_tech, mw_eigen) * 1.25
        _layout(fb, 330, showlegend=False, yaxis=dict(title="€/MWh", range=[lo, max(mw_tech, mw_eigen, 1) * 1.25]),
                title=t("Marktwert", "Market value"), xaxis=dict(tickangle=0))
        h2.plotly_chart(fb, width="stretch")

    st.markdown(t("**Schritt für Schritt** (je MWh)", "**Step by step** (per MWh)"))
    z1, z2 = st.columns(2), st.columns(2)
    s = [z1[0], z1[1], z2[0], z2[1]]
    s[0].metric(t("① Anzulegender Wert – meine Anlage", "① Reference value – my plant"), f"{_zahl(aw, 1)} €/MWh")
    s[0].caption(t(f"Gebot {_zahl(gebot, 2)} ct/kWh × Korrekturfaktor {_zahl(kf, 2)}", f"bid {_zahl(gebot, 2)} ct/kWh × correction {_zahl(kf, 2)}")
                 if k == "wind" else t("= mein Zuschlagswert aus der Ausschreibung", "= my award value from the auction"))
    s[1].metric(t("② Marktwert – alle Anlagen", "② Market value – all plants"), f"{_zahl(mw_tech, 1)} €/MWh")
    s[1].caption(t("Börsenpreis gewichtet mit der Einspeisung aller Anlagen – für alle gleich",
                   "price weighted with the feed-in of all plants – the same for everyone"))
    s[2].metric(t("③ Prämie je MWh = ① − ②", "③ Premium per MWh = ① − ②"), f"{_zahl(praemie, 1)} €/MWh")
    s[2].caption(t("für jede selbst eingespeiste MWh, außer bei negativen Preisen",
                   "for every MWh fed in, except at negative prices"))
    s[3].metric(t("④ Mein Verkaufserlös je MWh", "④ My sales revenue per MWh"), f"{_zahl(mw_eigen, 1)} €/MWh",
                t(f"{_zahl(mw_eigen - mw_tech, 1)} € gegenüber Durchschnitt", f"{_zahl(mw_eigen - mw_tech, 1)} € vs. average"))
    s[3].caption(t("Börsenpreise meiner eigenen Einspeisestunden", "prices of my own feed-in hours"))

    d1, d2 = st.columns([1.3, 1])
    with d1:
        schnitt_e = schnitt * mwh
        markt_schnitt = float((preis * schnitt_e).sum())
        praemie_schnitt = praemie * float(schnitt_e[~ohne].sum())
        fig = go.Figure()
        x = [t("Durchschnittsanlage", "Average plant"), t("meine Anlage", "my plant")]
        fig.add_bar(x=x, y=[markt_schnitt / mwh, markt_eigen / mwh], name=t("Verkauf an der Börse", "Sale on the exchange"), marker_color="#7f8c8d")
        fig.add_bar(x=x, y=[praemie_schnitt / mwh, praemie_eigen / mwh], name=t("Marktprämie", "Market premium"), marker_color="#e67e22")
        fig.add_hline(y=aw, line_dash="dash", line_color="#2c3e50", annotation_text=t("anzulegender Wert", "reference value"),
                      annotation_position="top left")
        ges = (markt_eigen + praemie_eigen) / mwh
        _layout(fig, 330, barmode="relative", yaxis_title="€/MWh",
                title=t(f"⑤ Mein Gesamterlös: {_zahl(ges, 1)} €/MWh", f"⑤ My total revenue: {_zahl(ges, 1)} €/MWh"))
        st.plotly_chart(fig, width="stretch")
    with d2:
        st.metric(t("Mein Erlös an diesem Tag", "My revenue on this day"), f"{_zahl(markt_eigen + praemie_eigen)} €",
                  t(f"davon Prämie {_zahl(praemie_eigen)} €", f"of which premium {_zahl(praemie_eigen)} €"), delta_color="off")
        n_neg = int(ohne.sum())
        if n_neg:
            st.warning(t(f"{n_neg} Stunden mit negativen Preisen: Dafür gibt es keine Prämie, und wer einspeist, zahlt sogar drauf. "
                         f"Hier entgehen meiner Anlage {_zahl(praemie * float(e_std[ohne].sum()))} € Prämie.",
                         f"{n_neg} hours with negative prices: no premium for them, and feeding in even costs money. "
                         f"My plant misses {_zahl(praemie * float(e_std[ohne].sum()))} € of premium here."))
        st.markdown(t(
            "**Merke:**\n"
            "- Die Prämie gleicht nur den **Durchschnitt** aus. Liegt meine Einspeisung in teuren Stunden (Ost-West, Batterie, "
            "Wind am Abend), verdiene ich **mehr** als den anzulegenden Wert, sonst **weniger**.\n"
            "- Das ist gewollt: So lohnt es sich, **systemdienlich** einzuspeisen, obwohl die Prämie fest kalkulierbar bleibt.\n"
            "- Bei Wind hängt der anzulegende Wert über den **Korrekturfaktor** auch vom Standort ab.",
            "**Remember:**\n"
            "- The premium only compensates the **average**. If my feed-in falls in expensive hours (east-west, battery, wind in "
            "the evening), I earn **more** than the reference value, otherwise **less**.\n"
            "- That is intended: it pays to feed in in a **system-friendly** way while the premium stays predictable.\n"
            "- For wind the reference value also depends on the site via the **correction factor**."))
    st.caption(t("In der Abrechnung ist der Marktwert ein Monats- oder Jahresmittel über alle Anlagen der Technologie; hier "
                 "vereinfacht ein einzelner Tag. Korrekturfaktoren nach dem Referenzertragsmodell des EEG 2023.",
                 "In settlement the market value is a monthly or annual average over all plants of the technology; here simplified "
                 "to a single day. Correction factors according to the reference yield model of EEG 2023."))

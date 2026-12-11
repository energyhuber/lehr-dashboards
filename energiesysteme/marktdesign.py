"""Reiter Marktdesign für die Seite Strommärkte: Überblick, Energy-only vs. Kapazitätsmarkt, Zonal vs. Nodal Pricing.

Alle Zahlen sind gerundete Lehrwerte zur Veranschaulichung.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from kurs import de, t


def _layout(fig, hoehe=360, **kw):
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.2))
    fig.update_layout(**kw)
    return fig


def _zahl(x, nk=0):
    s = f"{x:,.{nk}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if de() else s


# ================================================================================================ Überblick
def ueberblick():
    st.markdown(t(
        "**Marktdesign** sind die Spielregeln des Strommarkts. Vier Fragen bestimmen sie:",
        "**Market design** means the rules of the electricity market. Four questions define it:"))
    k = st.columns(4)
    k[0].info(t("**Was** wird gehandelt?\n\nNur Energie (MWh) – oder auch gesicherte Leistung (MW)?\n\n→ *Energy-only vs. Kapazitätsmarkt*",
                "**What** is traded?\n\nOnly energy (MWh) – or also firm capacity (MW)?\n\n→ *energy-only vs. capacity market*"))
    k[1].info(t("**Wo** gilt ein Preis?\n\nEin Preis für ganz Deutschland, mehrere Zonen oder jeder Netzknoten?\n\n→ *Zonal vs. Nodal Pricing*",
                "**Where** does a price apply?\n\nOne price for all of Germany, several zones or every grid node?\n\n→ *zonal vs. nodal pricing*"))
    k[2].info(t("**Wann** wird gehandelt?\n\nJahre vorher (Termin), am Vortag, untertägig, in Echtzeit (Regelenergie).\n\n→ *Zeitleiste oben*",
                "**When** is it traded?\n\nYears ahead (futures), day-ahead, intraday, real time (balancing).\n\n→ *timeline above*"))
    k[3].info(t("**Wer** zahlt wofür?\n\nNetzentgelte, Redispatch, Förderung (EEG), CO₂-Preis.\n\n→ *Reiter EEG-Förderung*",
                "**Who** pays for what?\n\nGrid fees, redispatch, support (EEG), CO₂ price.\n\n→ *EEG support tab*"))


# ================================================================================================ Energy-only vs. Kapazität
def _preisdauerlinie(n_knapp, cap, cv):
    """Preisdauerlinie (8760 h, absteigend) mit n_knapp Knappheitsstunden am Preisdeckel."""
    h = np.arange(8760)
    p = np.empty(8760)
    p[:] = np.interp(h, [0, 300, 1500, 5000, 8000, 8760], [cv * 2, cv * 1.0, 110, 70, 20, -20])
    n = int(round(n_knapp))
    p[:n] = cap
    return p


def energy_only():
    st.subheader(t("Energy-only oder Kapazitätsmarkt?", "Energy-only or capacity market?"))
    st.markdown(t(
        "Ein **Spitzenlastkraftwerk** (z. B. Gasturbine) läuft nur wenige hundert Stunden im Jahr. Im **Energy-only-Markt** "
        "muss es seine Fixkosten in den wenigen Stunden verdienen, in denen der Preis **über seinen variablen Kosten** liegt – "
        "vor allem in **Knappheitsstunden**, in denen der Preis bis zur Preisgrenze steigt. Reicht das nicht, fehlt Geld "
        "(**Missing Money**) und niemand baut das Kraftwerk.",
        "A **peaking plant** (e.g. a gas turbine) runs only a few hundred hours a year. In an **energy-only market** it must "
        "earn its fixed costs in the few hours when the price is **above its variable costs** – above all in **scarcity "
        "hours** when the price rises up to the price limit. If that is not enough, money is missing (**missing money**) "
        "and nobody builds the plant."))
    c1, c2 = st.columns([1, 2.2])
    with c1:
        cap = st.select_slider(t("Preisgrenze (€/MWh)", "Price limit (€/MWh)"), [300, 500, 1000, 2000, 3000, 4000, 6000, 10000],
                               value=4000, key="md_cap",
                               help=t("Day-Ahead-Obergrenze in Europa derzeit 4.000 €/MWh. Niedrigere Werte = politischer Preisdeckel.",
                                      "Day-ahead limit in Europe currently 4,000 €/MWh. Lower values = political price cap."))
        n_k = st.slider(t("Knappheitsstunden pro Jahr (Mittel)", "Scarcity hours per year (mean)"), 0, 40, 8, key="md_nk")
        fk = st.slider(t("Fixkosten Gasturbine (€/kW·a)", "Fixed costs gas turbine (€/kW·a)"), 30, 120, 60, 5, key="md_fk",
                       help=t("Annuität der Investition + fixe Betriebskosten.", "Annuity of investment + fixed O&M."))
        cv = st.slider(t("Variable Kosten (€/MWh)", "Variable costs (€/MWh)"), 80, 250, 150, 10, key="md_cv")
    p = _preisdauerlinie(n_k, cap, cv)
    db_normal = float(np.clip(p[n_k:] - cv, 0, None).sum()) / 1000        # €/kW·a ohne Knappheit
    db_knapp = n_k * (cap - cv) / 1000
    db = db_normal + db_knapp
    n_noetig = max((fk - db_normal) * 1000 / max(cap - cv, 1), 0)
    with c2:
        zeige = 400
        fig = go.Figure()
        hh = np.arange(1, zeige + 1)
        fig.add_scatter(x=hh, y=np.maximum(p[:zeige], cv), line=dict(width=0), showlegend=False, hoverinfo="skip")
        fig.add_scatter(x=hh, y=np.full(zeige, cv), fill="tonexty", fillcolor="rgba(39,174,96,.35)", line=dict(color="#c0392b", dash="dash"),
                        name=t("variable Kosten Gasturbine", "variable costs gas turbine"))
        fig.add_scatter(x=hh, y=p[:zeige], line=dict(color="#2c3e50", width=2), name=t("Börsenpreis (sortiert)", "Price (sorted)"))
        _layout(fig, 340, yaxis=dict(title="€/MWh", type="log", range=[np.log10(50), np.log10(max(cap, 400) * 1.5)]),
                xaxis=dict(title=t("Stunden des Jahres, teuerste zuerst (Ausschnitt)", "Hours of the year, most expensive first (detail)")),
                title=t("Preisdauerlinie: grüne Fläche = Deckungsbeitrag", "Price duration curve: green area = contribution margin"))
        st.plotly_chart(fig, width="stretch")
    m = st.columns(4)
    m[0].metric(t("Deckungsbeitrag (€/kW·a)", "Contribution (€/kW·a)"), _zahl(db, 1))
    m[1].metric(t("Fixkosten (€/kW·a)", "Fixed costs (€/kW·a)"), _zahl(fk, 1))
    m[2].metric("Missing Money (€/kW·a)", _zahl(max(fk - db, 0), 1))
    m[3].metric(t("Nötige Knappheitsstunden", "Scarcity hours needed"), _zahl(n_noetig, 1) if cap > cv else "–")
    if db >= fk:
        st.success(t("Der Energy-only-Markt finanziert das Kraftwerk – im Mittel.", "The energy-only market finances the plant – on average."))
    else:
        st.error(t(f"Es fehlen {_zahl(fk - db, 1)} €/kW pro Jahr: Ohne zusätzliches Geld wird nicht gebaut.",
                   f"{_zahl(fk - db, 1)} €/kW per year are missing: without extra money the plant is not built."))

    # Risiko: Knappheit ist selten und unregelmäßig
    st.markdown(t("**Das Problem ist auch das Risiko:** Knappheitsstunden kommen nicht jedes Jahr. 20 Jahre Betrieb, zufällig:",
                  "**The problem is also risk:** scarcity hours do not come every year. 20 years of operation, at random:"))
    r1, r2 = st.columns([1, 2.2])
    with r1:
        streu = st.slider(t("Wie unregelmäßig? (Anteil Jahre mit Knappheit)", "How irregular? (share of years with scarcity)"),
                          0.1, 1.0, 0.3, 0.1, key="md_streu",
                          help=t("Bei 0,3 gibt es nur in 3 von 10 Jahren Knappheit – dann aber entsprechend mehr Stunden.",
                                 "At 0.3 there is scarcity in only 3 of 10 years – but then correspondingly more hours."))
        seed = st.number_input(t("Zufallszahl (neue Jahre würfeln)", "Random seed (roll new years)"), 0, 999, 7, key="md_seed")
    rng = np.random.default_rng(int(seed))
    knapp_jahr = rng.random(20) < streu
    stunden = np.where(knapp_jahr, rng.poisson(max(n_k / streu, 0.01), 20), 0)
    db_jahre = db_normal + stunden * (cap - cv) / 1000
    with r2:
        fig = go.Figure(go.Bar(x=np.arange(1, 21), y=db_jahre, marker_color=np.where(db_jahre >= fk, "#27ae60", "#c0392b"),
                               name=t("Deckungsbeitrag", "Contribution")))
        fig.add_hline(y=fk, line_dash="dash", line_color="#2c3e50", annotation_text=t("Fixkosten", "fixed costs"))
        _layout(fig, 280, showlegend=False, yaxis_title="€/kW·a", xaxis=dict(title=t("Betriebsjahr", "Operating year"), dtick=2),
                title=t(f"Im Mittel {_zahl(db_jahre.mean(), 0)} €/kW·a – aber {int((db_jahre < fk).sum())} von 20 Jahren mit Verlust",
                        f"On average {_zahl(db_jahre.mean(), 0)} €/kW·a – but {int((db_jahre < fk).sum())} of 20 years with a loss"))
        st.plotly_chart(fig, width="stretch")

    # Kapazitätsmarkt
    st.markdown(t("**Kapazitätsmarkt:** Zusätzlich zur Energie wird **gesicherte Leistung** bezahlt (€/kW·a) – planbar für Investoren, "
                  "aber jemand muss festlegen, wie viel Leistung gebraucht wird. Was kostet das die Stromkunden?",
                  "**Capacity market:** in addition to energy, **firm capacity** is paid for (€/kW·a) – predictable for investors, "
                  "but someone has to decide how much capacity is needed. What does it cost consumers?"))
    k1, k2, k3 = st.columns(3)
    gw = k1.slider(t("Ausgeschriebene Leistung (GW)", "Capacity procured (GW)"), 5, 100, 20, 5, key="md_gw",
                   help=t("Nur neue Anlagen oder alle gesicherten Kraftwerke (umfassender Markt, ≈ 80–90 GW Spitzenlast)?",
                          "Only new plants or all firm plants (comprehensive market, ≈ 80–90 GW peak load)?"))
    kp = k2.slider(t("Kapazitätspreis (€/kW·a)", "Capacity price (€/kW·a)"), 0, 120, int(round(max(fk - db, 20))), 5, key="md_kp")
    twh = k3.slider(t("Stromverbrauch (TWh/a)", "Electricity demand (TWh/a)"), 400, 800, 500, 50, key="md_twh")
    kosten = gw * kp / 1000                                                   # Mrd €/a
    m = st.columns(3)
    m[0].metric(t("Kosten pro Jahr (Mrd €)", "Cost per year (bn €)"), _zahl(kosten, 1))
    m[1].metric(t("Aufschlag (ct/kWh)", "Surcharge (ct/kWh)"), _zahl(kosten / twh * 100, 2))
    m[2].metric(t("Haushalt 3.000 kWh (€/a)", "Household 3,000 kWh (€/a)"), _zahl(kosten / twh * 3000, 0))

    df = pd.DataFrame({
        t("Modell", "Model"): [t("Energy-only (+ Reserve)", "Energy-only (+ reserve)"), t("Strategische Reserve", "Strategic reserve"),
                               t("Zentraler Kapazitätsmarkt", "Central capacity market"), t("Dezentraler Kapazitätsmarkt", "Decentralised capacity market")],
        t("Idee", "Idea"): [t("Nur Energie, hohe Knappheitspreise erlaubt", "Energy only, high scarcity prices allowed"),
                            t("Kraftwerke außerhalb des Markts für den Notfall", "Plants outside the market for emergencies"),
                            t("Staat schreibt benötigte Leistung aus", "State auctions the required capacity"),
                            t("Versorger müssen Leistung nachweisen", "Suppliers must prove capacity")],
        t("Beispiel", "Example"): [t("Deutschland bisher", "Germany so far"), t("Deutschland (Kapazitätsreserve), Schweden", "Germany (capacity reserve), Sweden"),
                                   t("Großbritannien, Italien, Polen", "Great Britain, Italy, Poland"), t("Frankreich", "France")],
        "+": [t("effizient, keine Planung nötig", "efficient, no planning needed"), t("einfach, kaum Marktverzerrung", "simple, little distortion"),
              t("Versorgungssicherheit planbar", "security of supply predictable"), t("marktnäher", "closer to the market")],
        "−": [t("Investitionsrisiko, politischer Preisdeckel droht", "investment risk, political price cap looms"),
              t("baut nichts Neues", "builds nothing new"), t("teuer, wenn zu viel ausgeschrieben wird", "costly if too much is procured"),
              t("komplex, schwer zu prüfen", "complex, hard to verify")],
    })
    st.dataframe(df, hide_index=True, width="stretch")
    st.caption(t("Deutschland plant zusätzlich Ausschreibungen für neue steuerbare Kraftwerke (Gas, später Wasserstoff) und einen "
                 "technologieoffenen Kapazitätsmechanismus. Die Debatte ist offen – genau deshalb lohnt das Spielen mit den Reglern.",
                 "Germany additionally plans auctions for new dispatchable plants (gas, later hydrogen) and a technology-neutral "
                 "capacity mechanism. The debate is open – which is exactly why playing with the sliders is worthwhile."))


# ================================================================================================ Zonal vs. Nodal
NORD = [("Wind", 5.0, "#3498db"), (t("Kohle", "Coal"), 70.0, "#5d4037")]
SUED = [("PV", 0.0, "#f1c40f"), (t("Gas", "Gas"), 110.0, "#e67e22")]


def _merit(einheiten, last):
    """Einsatz nach Merit Order: (Erzeugung je Einheit, Grenzpreis)."""
    rest, erz, preis = last, [], 0.0
    for kap, kosten in einheiten:
        e = min(max(rest, 0.0), kap)
        erz.append(e)
        if e > 0:
            preis = kosten
        rest -= e
    if rest > 1e-9:
        preis = 3000.0                                                       # Knappheit
    return np.array(erz), preis


def _netz_svg(fluss, kap, p_n, p_s, engpass, titel):
    breite = 4 + 10 * min(abs(fluss) / max(kap, 1), 1.2)
    farbe = "#c0392b" if engpass else "#27ae60"
    pn = f"{_zahl(p_n)} €/MWh" if p_n is not None else ""
    ps = f"{_zahl(p_s)} €/MWh" if p_s is not None else ""
    return f"""<svg viewBox="0 0 220 300" xmlns="http://www.w3.org/2000/svg" font-family="Source Sans Pro, Arial, sans-serif">
<text x="110" y="16" text-anchor="middle" font-size="13" font-weight="bold" fill="#2c3e50">{titel}</text>
<path d="M70 40 L150 35 L175 80 L160 140 L180 200 L150 270 L90 280 L50 230 L60 160 L40 100 Z" fill="#ecf0f1" stroke="#95a5a6"/>
<line x1="110" y1="85" x2="110" y2="215" stroke="{farbe}" stroke-width="{breite:.1f}" stroke-linecap="round"/>
<polygon points="100,195 120,195 110,212" fill="{farbe}"/>
<text x="122" y="150" font-size="11" fill="{farbe}">{_zahl(abs(fluss), 1)} / {_zahl(kap)} GW</text>
<circle cx="110" cy="75" r="22" fill="#3498db"/><text x="110" y="79" text-anchor="middle" font-size="11" fill="white">{t("Nord", "North")}</text>
<circle cx="110" cy="225" r="22" fill="#e67e22"/><text x="110" y="229" text-anchor="middle" font-size="11" fill="white">{t("Süd", "South")}</text>
<text x="140" y="60" font-size="12" font-weight="bold" fill="#2c3e50">{pn}</text>
<text x="140" y="250" font-size="12" font-weight="bold" fill="#2c3e50">{ps}</text>
</svg>"""


def _zeige_svg(svg):
    import base64
    b64 = base64.b64encode(svg.encode("utf-8")).decode()
    st.markdown(f'<div style="text-align:center"><img src="data:image/svg+xml;base64,{b64}" style="width:100%;max-width:240px"></div>',
                unsafe_allow_html=True)


def zonal_nodal():
    st.subheader(t("Ein Preis für alle oder ein Preis je Ort? Zonal vs. Nodal Pricing", "One price for all or one price per place? Zonal vs. nodal pricing"))
    st.markdown(t(
        "Im Norden weht der Wind, im Süden sitzen die großen Verbraucher – dazwischen ist die Leitung zu schwach. "
        "**Zonal** (heute in Deutschland): ein Preis, als gäbe es keinen Engpass; die Netzbetreiber korrigieren danach per "
        "**Redispatch**. **Nodal** (z. B. USA): jeder Netzknoten hat seinen eigenen Preis, der Engpass ist im Preis enthalten.",
        "Wind blows in the north, large consumers sit in the south – the line in between is too weak. **Zonal** (Germany "
        "today): one price as if there were no congestion; grid operators correct afterwards via **redispatch**. **Nodal** "
        "(e.g. USA): every grid node has its own price, congestion is included in the price."))
    e1, e2, e3, e4 = st.columns(4)
    wind = e1.slider(t("Wind im Norden (GW)", "Wind in the north (GW)"), 0, 40, 25, key="md_wind")
    pv = e1.slider(t("PV im Süden (GW)", "PV in the south (GW)"), 0, 30, 5, key="md_pv")
    l_n = e2.slider(t("Last Nord (GW)", "Load north (GW)"), 5, 30, 12, key="md_ln")
    l_s = e2.slider(t("Last Süd (GW)", "Load south (GW)"), 10, 50, 35, key="md_ls")
    kap = e3.slider(t("Leitung Nord → Süd (GW)", "Line north → south (GW)"), 0, 40, 8, key="md_kap",
                    help=t("Z. B. SuedLink und SuedOstLink erhöhen diese Kapazität.", "E.g. SuedLink and SuedOstLink increase this capacity."))
    elektro = e4.slider(t("Neuer Elektrolyseur Nord (GW)", "New electrolyser north (GW)"), 0, 15, 0, key="md_el",
                        help=t("Zusätzliche flexible Last im Norden – wo lohnt sie sich?", "Additional flexible load in the north – where does it pay off?"))
    l_n_ges = l_n + elektro
    nord = [(wind, 5.0), (10.0, 70.0)]
    sued = [(pv, 0.0), (45.0, 110.0)]

    # Zonal: Kupferplatte
    alle = sorted([(k, c, "N", i) for i, (k, c) in enumerate(nord)] + [(k, c, "S", i) for i, (k, c) in enumerate(sued)], key=lambda x: x[1])
    erz_alle, p_zone = _merit([(k, c) for k, c, _, _ in alle], l_n_ges + l_s)
    g_n = sum(e for e, a in zip(erz_alle, alle) if a[2] == "N")
    fluss_zone = g_n - l_n_ges
    # Nodal / reale Einsatzplanung mit Engpass
    if fluss_zone > kap:
        erz_n, p_n = _merit(nord, l_n_ges + kap)
        erz_s, p_s = _merit(sued, l_s - kap)
        fluss = kap
    elif fluss_zone < -kap:
        erz_n, p_n = _merit(nord, l_n_ges - kap)
        erz_s, p_s = _merit(sued, l_s + kap)
        fluss = -kap
    else:
        erz_n, p_n = _merit(nord, g_n)
        erz_s, p_s = _merit(sued, l_n_ges + l_s - g_n)
        p_n = p_s = p_zone
        fluss = fluss_zone
    engpass = abs(fluss_zone) > kap + 1e-9

    kosten_zone_markt = sum(e * c for e, (k, c, _, _) in zip(erz_alle, alle))          # GW·€/MWh je Stunde → T€/h
    kosten_phys = float((erz_n * np.array([c for _, c in nord])).sum() + (erz_s * np.array([c for _, c in sued])).sum())
    redispatch = max(kosten_phys - kosten_zone_markt, 0.0)                               # T€ je Stunde (vereinfacht)
    zahl_zone = p_zone * (l_n_ges + l_s) + redispatch
    zahl_nodal = p_n * l_n_ges + p_s * l_s
    rente = (p_s - p_n) * fluss
    wind_erz_zone = float(erz_alle[[i for i, a in enumerate(alle) if a[2] == "N" and a[3] == 0][0]])
    wind_erz_nodal = float(erz_n[0])

    s1, s2, s3 = st.columns([1, 1, 1.4])
    with s1:
        _zeige_svg(_netz_svg(fluss_zone, kap, p_zone, p_zone, engpass, t("Zonal: Marktergebnis", "Zonal: market result")))
        if engpass:
            st.caption(t(f"Der Markt will {_zahl(fluss_zone, 1)} GW nach Süden schicken – die Leitung schafft nur {_zahl(kap)} GW. "
                         "→ Redispatch: Wind im Norden abregeln, Gas im Süden hochfahren.",
                         f"The market wants to send {_zahl(fluss_zone, 1)} GW south – the line carries only {_zahl(kap)} GW. "
                         "→ Redispatch: curtail wind in the north, ramp up gas in the south."))
        else:
            st.caption(t("Kein Engpass: Zonal und Nodal liefern dasselbe Ergebnis.", "No congestion: zonal and nodal give the same result."))
    with s2:
        _zeige_svg(_netz_svg(fluss, kap, p_n, p_s, engpass, t("Nodal: Preis je Knoten", "Nodal: price per node")))
        if engpass:
            st.caption(t("Der Engpass steckt im Preis: Im Norden ist Strom billig, im Süden teuer. Neue Verbraucher "
                         "(Elektrolyse, Speicher) gehen dorthin, wo Strom billig ist.",
                         "Congestion is in the price: power is cheap in the north, expensive in the south. New consumers "
                         "(electrolysis, storage) go where power is cheap."))
    with s3:
        fig = go.Figure()
        x = [t("Zonal + Redispatch", "Zonal + redispatch"), "Nodal"]
        fig.add_bar(x=x, y=[p_zone * (l_n_ges + l_s) / 1000, zahl_nodal / 1000], name=t("Strompreis × Last", "Price × load"), marker_color="#2471a3")
        fig.add_bar(x=x, y=[redispatch / 1000, 0], name=t("Redispatch (über Netzentgelte)", "Redispatch (via grid fees)"), marker_color="#c0392b")
        fig.add_bar(x=x, y=[0, -rente / 1000], name=t("Engpasserlös (senkt Netzentgelte)", "Congestion rent (lowers grid fees)"), marker_color="#27ae60")
        fig.add_scatter(x=x, y=[zahl_zone / 1000, (zahl_nodal - rente) / 1000], mode="markers+text", marker=dict(symbol="line-ew-open", size=40, color="black"),
                        text=[f"{_zahl(zahl_zone / 1000, 2)}", f"{_zahl((zahl_nodal - rente) / 1000, 2)}"], textposition="top center",
                        name=t("netto Verbraucher", "net to consumers"))
        _layout(fig, 380, barmode="relative", yaxis_title=t("Mio € je Stunde", "m€ per hour"),
                title=t("Was zahlen die Verbraucher?", "What do consumers pay?"))
        st.plotly_chart(fig, width="stretch")
    m = st.columns(4)
    m[0].metric(t("Preis zonal (€/MWh)", "Price zonal (€/MWh)"), _zahl(p_zone))
    m[1].metric(t("Preis Nord / Süd nodal", "Price north / south nodal"), f"{_zahl(p_n)} / {_zahl(p_s)}")
    m[2].metric(t("Wind abgeregelt (GW)", "Wind curtailed (GW)"), _zahl(wind - wind_erz_nodal, 1),
                t(f"Markt wollte {_zahl(wind - wind_erz_zone, 1)} GW", f"market wanted {_zahl(wind - wind_erz_zone, 1)} GW"), delta_color="off")
    m[3].metric(t("Redispatchkosten (Mio €/h)", "Redispatch cost (m€/h)"), _zahl(redispatch / 1000, 2))
    st.info(t(
        "**Probiere:** Leitung auf 25 GW ausbauen → Preise gleichen sich an, Redispatch verschwindet. Oder einen Elektrolyseur "
        "im Norden bauen: Nodal sinkt die Abregelung, und er bekommt billigen Strom – zonal zahlt er denselben Preis wie im Süden "
        "und hat keinen Anreiz, sich im Norden anzusiedeln.\n\n"
        "**Merke:** Physikalisch laufen in beiden Fällen dieselben Kraftwerke (bei idealem Redispatch). Der Unterschied liegt in "
        "den **Preissignalen** (wo investieren?) und darin, **wer was bezahlt**.",
        "**Try:** expand the line to 25 GW → prices converge, redispatch disappears. Or build an electrolyser in the north: "
        "under nodal pricing curtailment falls and it gets cheap power – under zonal pricing it pays the same price as in the "
        "south and has no incentive to locate in the north.\n\n"
        "**Remember:** physically the same plants run in both cases (with ideal redispatch). The difference lies in the "
        "**price signals** (where to invest?) and in **who pays what**."))
    with st.expander(t("Zonen teilen? Die Debatte in Deutschland", "Split the zone? The debate in Germany")):
        st.markdown(t(
            "- **Heute:** eine Gebotszone Deutschland–Luxemburg (Österreich seit 2018 abgetrennt – genau wegen der Nord-Süd-Engpässe).\n"
            "- **Redispatch** kostet in Deutschland jährlich mehrere Milliarden Euro (Größenordnung 3–4 Mrd €).\n"
            "- Die europäische **Gebotszonenüberprüfung** (ENTSO-E, 2025) fand Effizienzgewinne bei einer Teilung Deutschlands in "
            "mehrere Zonen; die Bundesregierung lehnt eine Teilung bisher ab.\n"
            "- **Nodal Pricing** ist Standard in vielen US-Märkten (PJM, ERCOT, Kalifornien) und in Neuseeland, mit Tausenden Knoten.\n"
            "- **Pro Teilung:** Preissignale für Standorte von Elektrolyse, Speichern, Kraftwerken; weniger Redispatch.\n"
            "- **Contra:** höhere Preise im Süden (Industrie!), Liquidität einzelner Zonen sinkt, langer Umstellungsprozess.",
            "- **Today:** one bidding zone Germany–Luxembourg (Austria split off in 2018 – precisely because of north-south congestion).\n"
            "- **Redispatch** costs Germany several billion euros per year (order of 3–4 bn €).\n"
            "- The European **bidding zone review** (ENTSO-E, 2025) found efficiency gains from splitting Germany into several "
            "zones; the federal government has so far rejected a split.\n"
            "- **Nodal pricing** is standard in many US markets (PJM, ERCOT, California) and in New Zealand, with thousands of nodes.\n"
            "- **Pro split:** price signals for locating electrolysis, storage, power plants; less redispatch.\n"
            "- **Contra:** higher prices in the south (industry!), lower liquidity in individual zones, long transition."))


def reiter():
    energy_only()
    st.divider()
    zonal_nodal()

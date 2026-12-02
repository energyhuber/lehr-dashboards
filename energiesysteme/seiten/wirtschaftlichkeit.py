"""Abschnitt Wirtschaftlichkeit: Wert des Geldes, Investitionsrechnung, LCOE, Übungen (Kap. 6)."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from kurs import de, t
from oeko import (BRENNSTOFFPREISE, TECHNOLOGIEN, amortisation, anf, barwert, interner_zinsfuss,
                  lcoe_diskontiert, lcoe_teile)

FARBEN_TEILE = {"Kapital": "#3b6fb6", "Fix": "#8fb3e0", "Brennstoff": "#e07b39", "CO2": "#555555"}


def eur(x, nachkomma=0):
    s = f"{x:,.{nachkomma}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if de() else s


def layout(fig, hoehe=380, **kw):
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=40, b=10),
                      legend=dict(orientation="h", y=-0.18), **kw)
    return fig


st.title(t("💶 Wirtschaftlichkeit", "💶 Economics"))
st.markdown(t(
    "Was ist Geld in der Zukunft heute wert – und was kostet deshalb eine Kilowattstunde aus Wind, "
    "PV, Kohle oder Gas? Von der eigenen Zeitpräferenz über Kapitalwert und Annuität bis zu den "
    "**Stromgestehungskosten (LCOE)**.",
    "What is future money worth today – and what does that mean for the cost of a kilowatt-hour "
    "from wind, PV, coal or gas? From your own time preference via net present value and annuity "
    "to the **levelised cost of electricity (LCOE)**."))

tabs = st.tabs([t("⏳ Wert des Geldes – Experiment", "⏳ Time value of money – experiment"),
                t("📊 Investitionsrechnung", "📊 Investment appraisal"),
                t("⚡ LCOE-Rechner", "⚡ LCOE calculator"),
                t("🧮 Übungen & Quiz", "🧮 Exercises & quiz")])

# ==============================================================================================
# 1  Wert des Geldes – Experiment
# ==============================================================================================
with tabs[0]:
    st.subheader(t("Experiment: Wie viel ist dir Warten wert?", "Experiment: what is waiting worth to you?"))
    st.markdown(t(
        "Beantworte die Fragen spontan – es gibt kein Richtig oder Falsch. Aus deinen Antworten "
        "berechnet das Dashboard deinen **persönlichen Diskontierungszins**.",
        "Answer spontaneously – there is no right or wrong. From your answers the dashboard "
        "computes your **personal discount rate**."))

    BETRAEGE = [101, 103, 105, 110, 120, 150, 200]
    SPAETER_A, SPAETER_B = t("in 1 Jahr", "in 1 year"), t("in 6 Jahren", "in 6 years")
    with st.form("experiment"):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(t("**A)** Du hast 100 € gewonnen. Was nimmst du?",
                          "**A)** You have won €100. Which do you take?"))
            wahl_a = [st.radio(t(f"100 € heute  oder  {b} € in 1 Jahr", f"€100 today  or  €{b} in 1 year"),
                               [t("heute", "today"), SPAETER_A], horizontal=True, key=f"a{b}")
                      for b in BETRAEGE]
        with c2:
            st.markdown(t("**B)** Gleiche Frage – nur liegt alles 5 Jahre in der Zukunft:",
                          "**B)** Same question – but everything lies 5 years in the future:"))
            wahl_b = [st.radio(t(f"100 € in 5 Jahren  oder  {b} € in 6 Jahren",
                                 f"€100 in 5 years  or  €{b} in 6 years"),
                               [t("in 5 Jahren", "in 5 years"), SPAETER_B], horizontal=True, key=f"b{b}")
                      for b in BETRAEGE]
        st.markdown(t("**C)** Jemand verspricht dir sicher **1.000 € in 10 Jahren**. Für welchen Betrag "
                      "würdest du dieses Versprechen **heute** verkaufen?",
                      "**C)** Someone promises you **€1,000 in 10 years** for sure. For how much would "
                      "you sell this promise **today**?"))
        wahl_c = st.slider(t("Verkaufspreis heute (€)", "Selling price today (€)"), 100, 1000, 700, 10)
        fertig = st.form_submit_button(t("Auswerten", "Evaluate"), type="primary")

    def schwelle(wahl, spaeter):
        """Kleinster Betrag, ab dem gewartet wird → impliziter Jahreszins (None: nie gewartet)."""
        for b, w in zip(BETRAEGE, wahl):
            if w == spaeter:
                return b / 100 - 1
        return None

    if fertig:
        st.session_state["exp"] = (schwelle(wahl_a, SPAETER_A), schwelle(wahl_b, SPAETER_B),
                                   (1000 / wahl_c) ** (1 / 10) - 1)

    if "exp" in st.session_state:
        r_a, r_b, r_c = st.session_state["exp"]
        fmt = lambda r: "> 100 %" if r is None else f"{r * 100:.0f} %"
        m1, m2, m3 = st.columns(3)
        m1.metric(t("A) heute ↔ 1 Jahr", "A) today ↔ 1 year"), fmt(r_a))
        m2.metric(t("B) 5 ↔ 6 Jahre", "B) 5 ↔ 6 years"), fmt(r_b))
        m3.metric(t("C) 10 Jahre", "C) 10 years"), f"{r_c * 100:.1f} % p.a.")
        st.caption(t("Angegeben ist jeweils der Zins, ab dem du lieber wartest (bei A/B die erste "
                     "Zeile, in der du „später“ gewählt hast).",
                     "Shown is the interest rate from which you prefer to wait (for A/B the first row "
                     "in which you chose “later”)."))
        if r_a is not None and r_b is not None and r_a > r_b + 0.005:
            st.info(t(
                "**Gegenwartspräferenz (Present Bias):** Zwischen *heute* und *in einem Jahr* verlangst du "
                "mehr Zins als zwischen *5 und 6 Jahren* – obwohl der Abstand jeweils ein Jahr ist. "
                "Das ist typisch menschlich („hyperbolisches Diskontieren“). Die Investitionsrechnung "
                "nutzt dagegen einen **konstanten** Zinssatz für jedes Jahr.",
                "**Present bias:** between *today* and *in one year* you demand more interest than between "
                "*years 5 and 6* – although the gap is one year in both cases. This is typically human "
                "(“hyperbolic discounting”). Investment appraisal instead uses a **constant** rate for every year."))
        elif r_a is not None and r_b is not None:
            st.success(t("Deine Antworten A und B sind zeitkonsistent – du diskontierst jedes Jahr gleich, "
                         "genau wie die Investitionsrechnung.",
                         "Your answers A and B are time-consistent – you discount every year equally, "
                         "just like investment appraisal."))
        st.markdown(t(f"👉 Notiere deinen Zins aus C (**{r_c * 100:.1f} %**) – in der Vorlesung vergleichen "
                      "wir die Werte der Gruppe.",
                      f"👉 Note your rate from C (**{r_c * 100:.1f} %**) – in class we compare the group's values."))

    st.divider()
    st.subheader(t("Auf- und Abzinsen", "Compounding and discounting"))
    c1, c2 = st.columns([1, 2])
    with c1:
        r_vorschlag = st.session_state.get("exp", (None, None, 0.05))[2]
        zins = st.slider(t("Zinssatz i (%)", "Interest rate i (%)"), 0.0, 20.0,
                         float(round(min(max(r_vorschlag * 100, 0), 20) * 2) / 2), 0.5, key="zins_tvm") / 100
        jahre = st.slider(t("Jahre n", "Years n"), 1, 40, 20, key="jahre_tvm")
        st.latex(r"K_n = K_0\,(1+i)^n \qquad K_0 = \frac{K_n}{(1+i)^n}")
        st.metric(t(f"Endwert von 100 € nach {jahre} Jahren", f"Future value of €100 after {jahre} years"),
                  f"{eur(100 * (1 + zins) ** jahre)} €")
        st.metric(t(f"Barwert von 100 € in {jahre} Jahren", f"Present value of €100 in {jahre} years"),
                  f"{eur(100 / (1 + zins) ** jahre, 2)} €")
        if zins > 0:
            st.caption(t(f"Faustregel 72: Verdopplung nach ≈ 72 / {zins * 100:.1f} ≈ {72 / (zins * 100):.0f} Jahren.",
                         f"Rule of 72: doubling after ≈ 72 / {zins * 100:.1f} ≈ {72 / (zins * 100):.0f} years."))
    with c2:
        n = np.arange(0, 41)
        fig = go.Figure()
        for r, dash in [(0.02, "dot"), (0.05, "dash"), (0.10, "dashdot")]:
            fig.add_scatter(x=n, y=100 / (1 + r) ** n, name=f"{r * 100:.0f} %", line=dict(dash=dash, width=1.5))
        fig.add_scatter(x=n, y=100 / (1 + zins) ** n, name=t(f"gewählt: {zins * 100:.1f} %", f"selected: {zins * 100:.1f} %"),
                        line=dict(width=4, color="#c0392b"))
        fig.add_vline(x=jahre, line_dash="dot", line_color="grey")
        layout(fig, title=t("Barwert von 100 €, die in n Jahren gezahlt werden",
                            "Present value of €100 paid in n years"),
               xaxis_title=t("Jahre bis zur Zahlung", "Years until payment"), yaxis_title="€")
        st.plotly_chart(fig, width="stretch")

    with st.expander(t("📚 Warum ist Geld heute mehr wert als morgen?", "📚 Why is money worth more today than tomorrow?")):
        st.markdown(t(
            "- **Opportunitätskosten:** Heute erhaltenes Geld kann angelegt werden und Zinsen bringen.\n"
            "- **Inflation:** Mit demselben Betrag kann man später weniger kaufen.\n"
            "- **Risiko:** Ein Versprechen für die Zukunft kann ausfallen – dafür verlangt man einen Aufschlag.\n"
            "- **Konsumpräferenz:** Menschen konsumieren lieber jetzt als später.\n\n"
            "In der Energiewirtschaft fasst der **Kalkulationszins** (oft WACC, *weighted average cost of capital*) "
            "diese Effekte zusammen. Typisch: 3–5 % für Wind/PV mit gesicherter Vergütung, 6–10 % für "
            "Projekte mit Marktrisiko. Weil Wind und PV fast nur Investitionskosten haben, reagieren ihre "
            "Stromgestehungskosten besonders stark auf den Zins – probiere das im LCOE-Rechner aus.",
            "- **Opportunity cost:** money received today can be invested and earn interest.\n"
            "- **Inflation:** the same amount buys less later.\n"
            "- **Risk:** a promise for the future may fail – this requires a premium.\n"
            "- **Consumption preference:** people prefer to consume now rather than later.\n\n"
            "In the energy industry the **discount rate** (often WACC, *weighted average cost of capital*) "
            "combines these effects. Typical: 3–5 % for wind/PV with guaranteed remuneration, 6–10 % for "
            "projects with market risk. Because wind and PV have almost only investment costs, their LCOE "
            "reacts particularly strongly to the interest rate – try it in the LCOE calculator."))

# ==============================================================================================
# 2  Investitionsrechnung
# ==============================================================================================
with tabs[1]:
    st.subheader(t("Kapitalwert, Annuität und Amortisation", "Net present value, annuity and payback"))
    c1, c2 = st.columns([1, 2.2])
    with c1:
        inv = st.number_input(t("Investition I₀ (€)", "Investment I₀ (€)"), 100, 100_000, 1000, 100)
        einn = st.number_input(t("Jährlicher Überschuss (€/a)", "Annual net cash flow (€/a)"), 0, 50_000, 100, 10)
        i_inv = st.slider(t("Kalkulationszins i (%)", "Discount rate i (%)"), 0.0, 15.0, 5.0, 0.5, key="i_inv") / 100
        n_inv = st.slider(t("Nutzungsdauer n (Jahre)", "Lifetime n (years)"), 1, 40, 20, key="n_inv")
        st.caption(t("Voreinstellung: Beispiel aus der Vorlesung (1000 €, 100 €/a, 5 %, 20 Jahre).",
                     "Default: lecture example (€1000, €100/a, 5 %, 20 years)."))

    z = np.r_[-inv, np.full(n_inv, einn, float)]
    bw = barwert(z, i_inv)
    k0 = bw.sum()
    a = anf(i_inv, n_inv)
    irr = interner_zinsfuss(z)
    amo_stat, amo_dyn = amortisation(z), amortisation(bw)
    jahr = np.arange(n_inv + 1)
    with c2:
        m = st.columns(4)
        m[0].metric(t("Kapitalwert K₀", "NPV K₀"), f"{eur(k0)} €",
                    t("lohnt sich", "worthwhile") if k0 >= 0 else t("− lohnt sich nicht", "− not worthwhile"))
        m[1].metric(t("Annuität des K₀", "Annuity of K₀"), f"{eur(k0 * a, 1)} €/a")
        m[2].metric(t("Interner Zinsfuß", "Internal rate of return"), "–" if irr is None else f"{irr * 100:.2f} %")
        m[3].metric(t("Amortisation stat. / dyn.", "Payback static / dyn."),
                    f"{'–' if amo_stat is None else f'{amo_stat:.1f}'} / {'–' if amo_dyn is None else f'{amo_dyn:.1f}'} a")
        fig = go.Figure()
        fig.add_bar(x=jahr, y=z, name=t("Zahlung (nominal)", "Cash flow (nominal)"), marker_color="#c8d6ea")
        fig.add_bar(x=jahr, y=bw, name=t("Barwert", "Present value"), marker_color="#3b6fb6")
        fig.add_scatter(x=jahr, y=np.cumsum(z), name=t("kumuliert nominal", "cumulative nominal"),
                        line=dict(color="#999", dash="dot"))
        fig.add_scatter(x=jahr, y=np.cumsum(bw), name=t("kumulierter Barwert → K₀", "cumulative PV → K₀"),
                        line=dict(color="#c0392b", width=3))
        fig.add_hline(y=0, line_color="black", line_width=1)
        layout(fig, 400, barmode="overlay", xaxis_title=t("Jahr", "Year"), yaxis_title="€",
               title=t("Diskontierte Cashflows", "Discounted cash flows"))
        st.plotly_chart(fig, width="stretch")

    st.latex(r"K_0 = -I_0 + \sum_{t=1}^{n} \frac{EZ_t - AZ_t}{(1+i)^t} \qquad "
             r"\text{ANF} = \frac{i\,(1+i)^n}{(1+i)^n - 1} \qquad A = K_0 \cdot \text{ANF}")
    st.markdown(t(
        f"Der Annuitätenfaktor verteilt einen heutigen Betrag in **gleich hohe Jahresraten**. Bei {i_inv * 100:.1f} % "
        f"und {n_inv} Jahren ist ANF = **{a:.4f}**: Die Investition von {eur(inv)} € entspricht "
        f"{eur(inv * a, 1)} € pro Jahr (Abschreibung + Zins). Die Überschüsse von {eur(einn)} €/a "
        f"{'decken' if einn >= inv * a else 'decken nicht'} diese Kapitalkosten.",
        f"The annuity factor spreads a present amount into **equal annual payments**. At {i_inv * 100:.1f} % "
        f"and {n_inv} years ANF = **{a:.4f}**: the investment of €{eur(inv)} corresponds to "
        f"€{eur(inv * a, 1)} per year (depreciation + interest). The cash flows of €{eur(einn)}/a "
        f"{'cover' if einn >= inv * a else 'do not cover'} these capital costs."))

    rest, zinsen, tilg = float(inv), [], []
    for _ in range(n_inv):
        zi = rest * i_inv
        zinsen.append(zi)
        tilg.append(inv * a - zi)
        rest -= inv * a - zi
    fig = go.Figure()
    fig.add_bar(x=jahr[1:], y=tilg, name=t("Tilgung (Abschreibung)", "Repayment (depreciation)"), marker_color="#3b6fb6")
    fig.add_bar(x=jahr[1:], y=zinsen, name=t("Zinsen", "Interest"), marker_color="#e07b39")
    fig.add_hline(y=einn, line_dash="dash", line_color="#2e8b57",
                  annotation_text=t("jährlicher Überschuss", "annual cash flow"))
    layout(fig, 320, barmode="stack", xaxis_title=t("Jahr", "Year"), yaxis_title="€/a",
           title=t("Annuität = Zins + Tilgung, jedes Jahr gleich hoch", "Annuity = interest + repayment, equal every year"))
    st.plotly_chart(fig, width="stretch")

    st.divider()
    st.subheader(t("Beispiel mit ungleichen Zahlungen: Automobil AG", "Example with uneven cash flows: Automobil AG"))
    st.markdown(t("Produktionsanlage für 3,5 Mio. €, 4 Jahre Nutzungsdauer, Kalkulationszins 10 % "
                  "(Becker & Peppmeier). Die Zahlen in der Tabelle lassen sich ändern.",
                  "Production plant for €3.5 m, 4 years lifetime, discount rate 10 % "
                  "(Becker & Peppmeier). The numbers in the table can be edited."))
    c1, c2 = st.columns([1, 1.6])
    with c1:
        i_auto = st.slider(t("Kalkulationszins (%)", "Discount rate (%)"), 0.0, 20.0, 10.0, 0.5, key="i_auto") / 100
        tab = st.data_editor(pd.DataFrame({t("Jahr", "Year"): [0, 1, 2, 3, 4],
                                           t("Zahlung (€)", "Cash flow (€)"): [-3_500_000, 700_000, 1_200_000,
                                                                              1_400_000, 1_400_000]}),
                             disabled=[t("Jahr", "Year")], hide_index=True, key="auto_tab")
    zz = tab.iloc[:, 1].fillna(0).to_numpy(float)
    bwz = barwert(zz, i_auto)
    with c2:
        erg = pd.DataFrame({t("Jahr", "Year"): np.arange(len(zz)), t("Zahlung", "Cash flow"): zz,
                            t("Abzinsungsfaktor", "Discount factor"): 1 / (1 + i_auto) ** np.arange(len(zz)),
                            t("Barwert", "Present value"): bwz})
        st.dataframe(erg.style.format({t("Zahlung", "Cash flow"): "{:,.0f}", t("Barwert", "Present value"): "{:,.0f}",
                                       t("Abzinsungsfaktor", "Discount factor"): "{:.4f}"}),
                     hide_index=True, width="stretch")
        irr_a = interner_zinsfuss(zz)
        st.metric(t("Kapitalwert", "Net present value"), f"{eur(bwz.sum())} €",
                  t(f"interner Zinsfuß {irr_a * 100:.1f} %", f"IRR {irr_a * 100:.1f} %") if irr_a is not None else None,
                  delta_color="off")

    with st.expander(t("📚 Statische vs. dynamische Verfahren", "📚 Static vs. dynamic methods")):
        st.markdown(t(
            "**Statisch** (Kostenvergleich, Gewinnvergleich, Rentabilität, Amortisation) – rechnen mit "
            "Durchschnittswerten einer Periode und ignorieren, *wann* Zahlungen anfallen. Einfach, aber "
            "für langlebige Anlagen wie Kraftwerke ungenau.\n\n"
            "**Dynamisch** (Kapitalwert, Annuität, interner Zinsfuß) – zinsen jede Zahlung auf den Zeitpunkt "
            "null ab. Eine Investition lohnt sich, wenn **K₀ ≥ 0**; dann verzinst sie das eingesetzte Kapital "
            "mindestens mit dem Kalkulationszins. Der **interne Zinsfuß** ist genau der Zins, bei dem K₀ = 0.\n\n"
            "Vergleiche oben die statische und die dynamische Amortisationszeit: Mit Zins dauert es länger, "
            "bis das Geld zurück ist – bei hohen Zinsen manchmal nie.",
            "**Static** (cost comparison, profit comparison, return on investment, payback) – use average "
            "values of one period and ignore *when* payments occur. Simple, but inaccurate for long-lived "
            "assets such as power plants.\n\n"
            "**Dynamic** (NPV, annuity, internal rate of return) – discount every payment to time zero. An "
            "investment is worthwhile if **K₀ ≥ 0**; it then earns at least the discount rate on the capital "
            "employed. The **internal rate of return** is exactly the rate at which K₀ = 0.\n\n"
            "Compare the static and dynamic payback times above: with interest it takes longer to get the "
            "money back – at high rates sometimes never."))

# ==============================================================================================
# 3  LCOE-Rechner
# ==============================================================================================
with tabs[2]:
    st.subheader(t("Stromgestehungskosten (LCOE)", "Levelised cost of electricity (LCOE)"))
    st.markdown(t(
        "Stromgestehungskosten sind die **Vollkosten je erzeugter Kilowattstunde**. Mit der Annuitätenmethode "
        "wird die Investition in gleiche Jahresraten zerlegt („Jahresscheibe“) und durch die jährliche "
        "Strommenge geteilt:",
        "The levelised cost of electricity is the **full cost per kilowatt-hour generated**. Using the annuity "
        "method, the investment is split into equal annual payments (“annual slice”) and divided by the "
        "annual electricity output:"))
    st.latex(r"\text{LCOE} = \underbrace{\frac{I_0\cdot\text{ANF} + c_\text{fix}}{\text{VLS}}}_{\text{Kapital + Fixkosten}}"
             r" + \underbrace{\frac{c_\text{Br}}{\eta}}_{\text{Brennstoff}}"
             r" + \underbrace{\frac{e_{\text{CO}_2}\cdot p_{\text{CO}_2}}{\eta}}_{\text{CO}_2}"
             r"\qquad\left[\tfrac{€}{\text{MWh}_\text{el}}\right]")

    g = st.columns(5)
    i_l = g[0].slider(t("Zins (%)", "Interest (%)"), 0.0, 15.0, 7.0, 0.5, key="i_l") / 100
    n_l = g[1].slider(t("Lebensdauer (a)", "Lifetime (a)"), 10, 40, 25, key="n_l")
    p_gas = g[2].slider(t("Erdgas (€/MWh_th)", "Natural gas (€/MWh_th)"), 5, 150, 35, key="p_gas_l")
    p_kohle = g[3].slider(t("Steinkohle (€/MWh_th)", "Hard coal (€/MWh_th)"), 5, 60, 15, key="p_kohle_l")
    p_co2 = g[4].slider(t("CO₂-Preis (€/t)", "CO₂ price (€/t)"), 0, 300, 70, 5, key="p_co2_l")
    preise = dict(BRENNSTOFFPREISE, Erdgas=p_gas, Steinkohle=p_kohle)

    with st.expander(t("✏️ Technologie-Annahmen bearbeiten", "✏️ Edit technology assumptions")):
        st.caption(t("Investition in €/kW, Fixkosten in €/kW/a, Emissionsfaktor in t CO₂/MWh_th (Brennstoff). "
                     "Voreinstellung nach der Übung in Kapitel 6; Uran mit 3,3 €/MWh_th (≈ 10 €/MWh_el).",
                     "Investment in €/kW, fixed cost in €/kW/a, emission factor in t CO₂/MWh_th (fuel). "
                     "Defaults follow the exercise in chapter 6; uranium at 3.3 €/MWh_th (≈ 10 €/MWh_el)."))
        tech = st.data_editor(TECHNOLOGIEN.drop(columns="Farbe"), hide_index=True, width="stretch",
                              disabled=["Technologie", "Brennstoff"], key="tech_tab",
                              column_config={"Wirkungsgrad": st.column_config.NumberColumn(
                                  format="%.2f", min_value=0.05, max_value=1.0)})
    tech = tech.assign(Farbe=TECHNOLOGIEN["Farbe"].to_numpy())

    def teile_von(row, flh=None, co2=None):
        return lcoe_teile(row["Investition"], row["Fixkosten"], row["Volllaststunden"] if flh is None else flh,
                          row["Wirkungsgrad"], preise[row["Brennstoff"]], row["Emissionsfaktor"],
                          p_co2 if co2 is None else co2, i_l, n_l)

    teile = pd.DataFrame([teile_von(r) for _, r in tech.iterrows()], index=tech["Technologie"])
    teile["Summe"] = teile.sum(axis=1)

    c1, c2 = st.columns(2)
    with c1:
        fig = go.Figure()
        namen = {"Kapital": t("Kapital", "Capital"), "Fix": t("Fixe Betriebskosten", "Fixed O&M"),
                 "Brennstoff": t("Brennstoff", "Fuel"), "CO2": "CO₂"}
        for k, f in FARBEN_TEILE.items():
            fig.add_bar(x=teile.index, y=teile[k], name=namen[k], marker_color=f)
        fig.add_scatter(x=teile.index, y=teile["Summe"], mode="text", text=[f"{v:.0f}" for v in teile["Summe"]],
                        textposition="top center", showlegend=False)
        fig.add_scatter(x=list(teile.index), y=[90] * len(teile), mode="lines",
                        line=dict(color="#2e8b57", dash="dot", width=2),
                        name=t("Börsenpreis ca. 90 €/MWh", "wholesale price approx. 90 €/MWh"))
        layout(fig, 430, barmode="stack", yaxis_title="€/MWh",
               title=t("LCOE bei typischen Volllaststunden", "LCOE at typical full-load hours"))
        st.plotly_chart(fig, width="stretch")
    with c2:
        flh_ax = np.linspace(300, 8760, 300)
        fig = go.Figure()
        for _, r in tech.iterrows():
            y = [sum(teile_von(r, h).values()) for h in flh_ax]
            fig.add_scatter(x=flh_ax, y=y, name=r["Technologie"], line=dict(color=r["Farbe"], width=2.5))
            fig.add_scatter(x=[r["Volllaststunden"]], y=[teile.loc[r["Technologie"], "Summe"]], mode="markers",
                            marker=dict(color=r["Farbe"], size=9, line=dict(color="white", width=1)),
                            showlegend=False)
        layout(fig, 430, yaxis=dict(range=[0, 300], title="€/MWh"),
               xaxis_title=t("Volllaststunden (h/a)", "Full-load hours (h/a)"),
               title=t("Je mehr eine Anlage läuft, desto günstiger", "The more a plant runs, the cheaper"))
        st.plotly_chart(fig, width="stretch")
    st.caption(t("Punkte = angenommene Volllaststunden. Bereiche in Deutschland: PV 800–1300 h, Wind an Land "
                 "1700–3200 h, Wind auf See 2500–4500 h. Börsenpreis als grobe Orientierung.",
                 "Dots = assumed full-load hours. Ranges in Germany: PV 800–1300 h, onshore wind 1700–3200 h, "
                 "offshore wind 2500–4500 h. Wholesale price as rough orientation."))

    st.markdown(t("#### Schritt für Schritt", "#### Step by step"))
    c1, c2 = st.columns([1, 1.4])
    with c1:
        wahl = st.selectbox(t("Technologie", "Technology"), list(tech["Technologie"]), index=1, key="lcoe_wahl")
        r = tech.set_index("Technologie").loc[wahl]
        tw = teile.loc[wahl]
        a_l = anf(i_l, n_l)
        st.markdown(t(
            f"1. Annuitätenfaktor: ANF({i_l * 100:.1f} %, {n_l} a) = **{a_l:.4f}**\n"
            f"2. Kapitalkosten/Jahr: {r['Investition']:.0f} €/kW × {a_l:.4f} = **{r['Investition'] * a_l:.1f} €/kW/a**\n"
            f"3. + Fixkosten {r['Fixkosten']:.0f} €/kW/a → {r['Investition'] * a_l + r['Fixkosten']:.1f} €/kW/a\n"
            f"4. ÷ {r['Volllaststunden']:.0f} h × 1000 → **{tw['Kapital'] + tw['Fix']:.1f} €/MWh**\n"
            f"5. + Brennstoff {preise[r['Brennstoff']]:.1f} / {r['Wirkungsgrad']:.2f} = **{tw['Brennstoff']:.1f} €/MWh**\n"
            f"6. + CO₂ {r['Emissionsfaktor']:.2f} × {p_co2} / {r['Wirkungsgrad']:.2f} = **{tw['CO2']:.1f} €/MWh**\n\n"
            f"**LCOE = {tw['Summe']:.1f} €/MWh = {tw['Summe'] / 10:.2f} ct/kWh**",
            f"1. Annuity factor: ANF({i_l * 100:.1f} %, {n_l} a) = **{a_l:.4f}**\n"
            f"2. Capital cost/year: {r['Investition']:.0f} €/kW × {a_l:.4f} = **{r['Investition'] * a_l:.1f} €/kW/a**\n"
            f"3. + fixed cost {r['Fixkosten']:.0f} €/kW/a → {r['Investition'] * a_l + r['Fixkosten']:.1f} €/kW/a\n"
            f"4. ÷ {r['Volllaststunden']:.0f} h × 1000 → **{tw['Kapital'] + tw['Fix']:.1f} €/MWh**\n"
            f"5. + fuel {preise[r['Brennstoff']]:.1f} / {r['Wirkungsgrad']:.2f} = **{tw['Brennstoff']:.1f} €/MWh**\n"
            f"6. + CO₂ {r['Emissionsfaktor']:.2f} × {p_co2} / {r['Wirkungsgrad']:.2f} = **{tw['CO2']:.1f} €/MWh**\n\n"
            f"**LCOE = {tw['Summe']:.1f} €/MWh = {tw['Summe'] / 10:.2f} ct/kWh**"))
        ld = lcoe_diskontiert(r["Investition"], r["Fixkosten"], r["Volllaststunden"], r["Wirkungsgrad"],
                              preise[r["Brennstoff"]], r["Emissionsfaktor"], p_co2, i_l, n_l)
        st.caption(t(f"Kontrolle mit der allgemeinen Formel (diskontierte Kosten ÷ diskontierte Strommenge): "
                     f"{ld:.1f} €/MWh – identisch, weil Kosten und Erzeugung jedes Jahr gleich sind.",
                     f"Check with the general formula (discounted costs ÷ discounted output): {ld:.1f} €/MWh – "
                     f"identical because costs and output are the same every year."))
    with c2:
        basis = tw["Summe"]
        grund = dict(inv=r["Investition"], fix=r["Fixkosten"], flh=r["Volllaststunden"], eta=r["Wirkungsgrad"],
                     p_br=preise[r["Brennstoff"]], ef=r["Emissionsfaktor"], p_co2=p_co2, i=i_l, n=n_l)
        param = {t("Investition", "Investment"): "inv", t("Zinssatz", "Interest rate"): "i",
                 t("Lebensdauer", "Lifetime"): "n", t("Volllaststunden", "Full-load hours"): "flh",
                 t("Brennstoffpreis", "Fuel price"): "p_br", t("CO₂-Preis", "CO₂ price"): "p_co2"}

        def lcoe_mit(key, faktor):
            kw = dict(grund)
            kw[key] = kw[key] * faktor
            kw["n"] = max(1, int(round(kw["n"])))
            return sum(lcoe_teile(**kw).values())

        zeilen = sorted(((name, lcoe_mit(k, 0.8) - basis, lcoe_mit(k, 1.2) - basis) for name, k in param.items()),
                        key=lambda z: max(abs(z[1]), abs(z[2])))
        fig = go.Figure()
        fig.add_bar(y=[z[0] for z in zeilen], x=[z[1] for z in zeilen], orientation="h", name="−20 %",
                    marker_color="#5dade2")
        fig.add_bar(y=[z[0] for z in zeilen], x=[z[2] for z in zeilen], orientation="h", name="+20 %",
                    marker_color="#e74c3c")
        layout(fig, 380, barmode="overlay",
               xaxis_title=t(f"Änderung der LCOE ggü. {basis:.1f} €/MWh", f"Change of LCOE vs. {basis:.1f} €/MWh"),
               title=t(f"Sensitivität {wahl}: jeder Parameter ±20 %", f"Sensitivity {wahl}: each parameter ±20 %"))
        st.plotly_chart(fig, width="stretch")

    st.markdown(t("#### Ab welchem CO₂-Preis lohnt sich der Umstieg?", "#### From which CO₂ price does switching pay off?"))
    c1, c2, c3 = st.columns([1, 1, 2])
    ee = c1.selectbox(t("Erneuerbare", "Renewable"), list(tech["Technologie"][tech["Brennstoff"] == "–"]),
                      index=1, key="be_ee")
    fos = c2.selectbox(t("Fossil", "Fossil"), list(tech["Technologie"][tech["Emissionsfaktor"] > 0]),
                       index=1, key="be_fos")
    re_, rf = tech.set_index("Technologie").loc[ee], tech.set_index("Technologie").loc[fos]
    l_ee = sum(teile_von(re_).values())
    ohne_co2 = sum(teile_von(rf, co2=0).values())
    steigung = rf["Emissionsfaktor"] / rf["Wirkungsgrad"]                 # €/MWh je €/t
    be = (l_ee - ohne_co2) / steigung
    with c3:
        if be <= 0:
            st.success(t(f"**{ee}** ({l_ee:.0f} €/MWh) ist schon **ohne CO₂-Preis** günstiger als {fos} "
                         f"({ohne_co2:.0f} €/MWh).",
                         f"**{ee}** ({l_ee:.0f} €/MWh) is already cheaper than {fos} ({ohne_co2:.0f} €/MWh) "
                         f"**without a CO₂ price**."))
        else:
            st.info(t(f"{fos} kostet ohne CO₂ {ohne_co2:.0f} €/MWh und je €/t CO₂ {steigung:.2f} €/MWh mehr. "
                      f"**{ee}** ({l_ee:.0f} €/MWh) wird ab **{be:.0f} €/t CO₂** günstiger.",
                      f"{fos} costs {ohne_co2:.0f} €/MWh without CO₂ and {steigung:.2f} €/MWh more per €/t CO₂. "
                      f"**{ee}** ({l_ee:.0f} €/MWh) becomes cheaper from **{be:.0f} €/t CO₂**."))

    with st.expander(t("📚 Was LCOE zeigen – und was nicht", "📚 What LCOE show – and what they don't")):
        st.markdown(t(
            "- **Vergleichbarkeit:** LCOE machen Technologien und Standorte mit ganz unterschiedlicher Kostenstruktur "
            "vergleichbar (kapitalintensiv vs. brennstoffintensiv).\n"
            "- **Volllaststunden sind entscheidend:** PV in Marokko (≈ 1750 h) erzeugt mit derselben Anlage fast doppelt "
            "so viel Strom wie in Deutschland (≈ 950 h) – die Kosten je kWh halbieren sich fast.\n"
            "- **Sensible Annahmen:** Zins, Lebensdauer und Investition (Skaleneffekte!) bestimmen das Ergebnis.\n"
            "- **Grenzen:** LCOE sagen nichts darüber, *wann* der Strom erzeugt wird. Eine Gasturbine mit 500 h ist teuer, "
            "liefert aber genau dann, wenn Strom knapp ist. Wind- und PV-Strom ist am Markt oft weniger wert "
            "(siehe Abschnitt **Strommärkte → Marktwert**). Am Ende zählen die **Systemkosten** inkl. Netze und Speicher.\n"
            "- **Vergleichsmaßstäbe:** Börsenpreis (Markteintritt), Haushaltsstrompreis (Netzparität), Systemkosten "
            "(volkswirtschaftliche Perspektive).",
            "- **Comparability:** LCOE make technologies and locations with very different cost structures comparable "
            "(capital-intensive vs. fuel-intensive).\n"
            "- **Full-load hours are decisive:** PV in Morocco (≈ 1750 h) produces almost twice as much electricity "
            "with the same plant as in Germany (≈ 950 h) – the cost per kWh almost halves.\n"
            "- **Sensitive assumptions:** interest rate, lifetime and investment (economies of scale!) drive the result.\n"
            "- **Limits:** LCOE say nothing about *when* electricity is produced. A gas turbine with 500 h is expensive "
            "but delivers exactly when power is scarce. Wind and PV power is often worth less on the market "
            "(see **Electricity markets → market value**). What counts in the end are **system costs** incl. grids and storage.\n"
            "- **Benchmarks:** wholesale price (market entry), household price (grid parity), system costs "
            "(economic perspective)."))

# ==============================================================================================
# 4  Übungen & Quiz
# ==============================================================================================
with tabs[3]:
    st.subheader(t("Übungen aus der Vorlesung – mit Lösungsweg", "Exercises from the lecture – with solutions"))
    st.caption(t("Erst selbst rechnen, dann aufklappen. Alle Eingaben lassen sich verändern.",
                 "Calculate yourself first, then expand. All inputs can be changed."))

    st.markdown(t("##### Übung 1: Wind an Land und Photovoltaik", "##### Exercise 1: onshore wind and photovoltaics"))
    u = st.columns(6)
    i1 = u[0].number_input(t("Zins (%)", "Interest (%)"), 0.0, 20.0, 7.0, 0.5, key="u1i") / 100
    n1 = u[1].number_input(t("Lebensdauer (a)", "Lifetime (a)"), 5, 50, 25, key="u1n")
    w_inv = u[2].number_input(t("Wind: Invest (€/kW)", "Wind: invest (€/kW)"), 100, 5000, 1400, 50, key="u1wi")
    w_flh = u[3].number_input(t("Wind: VLS (h)", "Wind: FLH (h)"), 100, 8760, 2000, 100, key="u1wf")
    p_inv = u[4].number_input(t("PV: Invest (€/kW)", "PV: invest (€/kW)"), 100, 5000, 900, 50, key="u1pi")
    p_flh = u[5].number_input(t("PV: VLS (h)", "PV: FLH (h)"), 100, 8760, 1000, 100, key="u1pf")
    fix1 = 30
    a1 = anf(i1, n1)
    with st.expander(t("Lösung anzeigen", "Show solution")):
        for name, iv, fl in [("Wind Onshore", w_inv, w_flh), ("Solar PV", p_inv, p_flh)]:
            l = (iv * a1 + fix1) * 1000 / fl
            st.markdown(f"**{name}:** ({iv} × {a1:.4f} + {fix1}) €/kW/a × 1000 / {fl} h = "
                        f"**{l:.1f} €/MWh** ({l / 10:.2f} ct/kWh)")
        st.caption(t(f"ANF({i1 * 100:.1f} %, {n1} a) = {a1:.4f}; Fixkosten je 30 €/kW/a; keine Brennstoffkosten.",
                     f"ANF({i1 * 100:.1f} %, {n1} a) = {a1:.4f}; fixed cost 30 €/kW/a each; no fuel costs."))

    st.markdown(t("##### Übung 2: PV-Freifläche (3 MW) in Deutschland und Marokko",
                  "##### Exercise 2: ground-mounted PV (3 MW) in Germany and Morocco"))
    u = st.columns(6)
    inv2 = u[0].number_input(t("Invest (€/kW)", "Invest (€/kW)"), 100, 3000, 800, 50, key="u2i")
    wart2 = u[1].number_input(t("Wartung (% Inv./a)", "O&M (% inv./a)"), 0.0, 10.0, 2.0, 0.5, key="u2w") / 100
    n2 = u[2].number_input(t("Lebensdauer (a)", "Lifetime (a)"), 5, 50, 20, key="u2n")
    i2 = u[3].number_input(t("Zins (%)", "Interest (%)"), 0.0, 20.0, 5.0, 0.5, key="u2z") / 100
    flh_de = u[4].number_input(t("VLS Deutschland", "FLH Germany"), 100, 4000, 950, 50, key="u2de")
    flh_ma = u[5].number_input(t("VLS Marokko", "FLH Morocco"), 100, 4000, 1750, 50, key="u2ma")
    a2 = anf(i2, n2)
    jk2 = inv2 * a2 + inv2 * wart2
    l_de, l_ma = jk2 * 1000 / flh_de, jk2 * 1000 / flh_ma
    with st.expander(t("Lösung anzeigen", "Show solution")):
        st.markdown(t(
            f"Jahreskosten je kW: {inv2} × {a2:.4f} + {wart2 * 100:.1f} % × {inv2} = **{jk2:.1f} €/kW/a**  \n"
            f"(für 3 MW: {eur(jk2 * 3000)} €/a bei {eur(inv2 * 3000)} € Investition)\n\n"
            f"- Deutschland: {jk2:.1f} × 1000 / {flh_de} = **{l_de:.1f} €/MWh**, Ertrag {eur(3 * flh_de)} MWh/a\n"
            f"- Marokko: {jk2:.1f} × 1000 / {flh_ma} = **{l_ma:.1f} €/MWh**, Ertrag {eur(3 * flh_ma)} MWh/a\n\n"
            f"Gleiche Anlage, gleiche Kosten – in Marokko entsteht {flh_ma / flh_de:.1f}-mal so viel Strom, "
            f"die kWh kostet nur {l_ma / l_de * 100:.0f} %.",
            f"Annual cost per kW: {inv2} × {a2:.4f} + {wart2 * 100:.1f} % × {inv2} = **{jk2:.1f} €/kW/a**  \n"
            f"(for 3 MW: €{eur(jk2 * 3000)}/a at €{eur(inv2 * 3000)} investment)\n\n"
            f"- Germany: {jk2:.1f} × 1000 / {flh_de} = **{l_de:.1f} €/MWh**, yield {eur(3 * flh_de)} MWh/a\n"
            f"- Morocco: {jk2:.1f} × 1000 / {flh_ma} = **{l_ma:.1f} €/MWh**, yield {eur(3 * flh_ma)} MWh/a\n\n"
            f"Same plant, same cost – Morocco produces {flh_ma / flh_de:.1f} times as much electricity, "
            f"the kWh costs only {l_ma / l_de * 100:.0f} %."))

    st.markdown(t("##### Übung 3: Erweiterung solarer Wasserstoff", "##### Exercise 3: extension solar hydrogen"))
    u = st.columns(4)
    el_inv = u[0].number_input(t("Elektrolyseur (€/kW)", "Electrolyser (€/kW)"), 100, 3000, 1000, 50, key="u3i")
    el_fix = u[1].number_input(t("Fixkosten (% Inv./a)", "Fixed cost (% inv./a)"), 0.0, 10.0, 3.0, 0.5, key="u3f") / 100
    el_bed = u[2].number_input(t("Strombedarf (kWh/kg H₂)", "Power demand (kWh/kg H₂)"), 40.0, 80.0, 55.0, 1.0, key="u3b")
    gas_ref = u[3].number_input(t("Vergleich: Erdgas (€/MWh)", "Benchmark: natural gas (€/MWh)"), 5, 150, 35, key="u3g")
    with st.expander(t("Lösung anzeigen", "Show solution")):
        st.markdown(t(
            "Zusätzlich nötig: ein **Elektrolyseur** (plus Wasseraufbereitung, Verdichtung, Speicher – hier vernachlässigt). "
            "Er ist so groß wie die PV-Anlage und läuft daher mit denselben Volllaststunden. "
            "Wirtschaftliche Annahmen (Zins, Lebensdauer) wie in Übung 2.",
            "Additionally needed: an **electrolyser** (plus water treatment, compression, storage – neglected here). "
            "It is sized like the PV plant and therefore runs with the same full-load hours. "
            "Economic assumptions (interest, lifetime) as in exercise 2."))
        zeilen = []
        for land, flh, l_pv in [(t("Deutschland", "Germany"), flh_de, l_de), (t("Marokko", "Morocco"), flh_ma, l_ma)]:
            kg = 3000 * flh / el_bed                                     # kg H2 pro Jahr bei 3 MW
            el_kosten = (el_inv * a2 + el_inv * el_fix) * 3000 / kg       # €/kg aus Elektrolyseur
            strom = l_pv / 1000 * el_bed                                  # €/kg aus Strom
            zeilen.append({t("Land", "Country"): land, "H₂ (t/a)": kg / 1000,
                           t("Strom (€/kg)", "Power (€/kg)"): strom,
                           t("Elektrolyseur (€/kg)", "Electrolyser (€/kg)"): el_kosten,
                           t("Summe (€/kg)", "Total (€/kg)"): strom + el_kosten,
                           "€/MWh H₂": (strom + el_kosten) / 33.3 * 1000})
        st.dataframe(pd.DataFrame(zeilen).style.format(precision=2), hide_index=True, width="stretch")
        st.markdown(t(
            f"Vergleich: Erdgas zu {gas_ref} €/MWh entspricht **{gas_ref * 33.3 / 1000:.2f} €** je kg-H₂-Äquivalent "
            f"(Heizwert 33,3 kWh/kg). Grauer Wasserstoff aus Erdgas kostet etwa 2–3 €/kg. "
            f"Setze die Elektrolyseurkosten auf 300 €/kW – was passiert, und in welchem Land wirkt das stärker?",
            f"Benchmark: natural gas at {gas_ref} €/MWh corresponds to **€{gas_ref * 33.3 / 1000:.2f}** per kg H₂ "
            f"equivalent (LHV 33.3 kWh/kg). Grey hydrogen from natural gas costs about 2–3 €/kg. "
            f"Set the electrolyser cost to 300 €/kW – what happens, and in which country is the effect larger?"))

    st.markdown(t("##### Übung 4: Fragen zum Ausprobieren im LCOE-Rechner",
                  "##### Exercise 4: questions to explore in the LCOE calculator"))
    st.markdown(t(
        "1. Wie hoch müsste der CO₂-Preis sein, damit Wind an Land, Wind auf See und PV günstiger sind als Steinkohle bzw. GuD?\n"
        "2. Ab wie vielen Volllaststunden sind PV, Wind an Land und Wind auf See wettbewerbsfähig?\n"
        "3. Welche regelbaren Kraftwerke sind bei wenigen (< 1000 h) und bei vielen (> 5000 h) Volllaststunden "
        "volkswirtschaftlich die beste Wahl?\n"
        "4. Welchen Einfluss haben höhere bzw. niedrigere Zinsen – auf welche Technologien besonders?",
        "1. How high would the CO₂ price have to be for onshore wind, offshore wind and PV to be cheaper than hard coal or CCGT?\n"
        "2. From how many full-load hours are PV, onshore wind and offshore wind competitive?\n"
        "3. Which dispatchable plants are the economically best choice at few (< 1000 h) and at many (> 5000 h) full-load hours?\n"
        "4. What is the effect of higher or lower interest rates – on which technologies in particular?"))

    st.divider()
    st.subheader(t("Quiz: Selbstkontrolle", "Quiz: self-check"))
    QUIZ = [
        (t("Ein Projekt hat einen Kapitalwert von 0 €. Was bedeutet das?", "A project has an NPV of €0. What does that mean?"),
         [t("Es macht Verlust.", "It makes a loss."),
          t("Es verzinst das Kapital genau mit dem Kalkulationszins.", "It earns exactly the discount rate on the capital."),
          t("Es bringt keinerlei Einnahmen.", "It generates no revenue at all.")], 1,
         t("Richtig – K₀ = 0 heißt: Der interne Zinsfuß entspricht dem Kalkulationszins.",
           "Correct – NPV = 0 means the internal rate of return equals the discount rate.")),
        (t("Der Zins steigt von 3 % auf 8 %. Wessen LCOE steigen relativ am stärksten?",
           "The interest rate rises from 3 % to 8 %. Whose LCOE rise most in relative terms?"),
         [t("Gasturbine", "Gas turbine"), t("Wind auf See", "Offshore wind"), t("GuD-Kraftwerk", "CCGT plant")], 1,
         t("Richtig – kapitalintensive Technologien ohne Brennstoffkosten reagieren am stärksten auf den Zins.",
           "Correct – capital-intensive technologies without fuel costs react most strongly to interest rates.")),
        (t("Eine PV-Anlage erreicht am neuen Standort doppelt so viele Volllaststunden. Die LCOE …",
           "A PV plant achieves twice the full-load hours at a new site. The LCOE …"),
         [t("halbieren sich (bei gleichen Kosten).", "halve (at equal costs)."), t("bleiben gleich.", "stay the same."),
          t("verdoppeln sich.", "double.")], 0,
         t("Richtig – ohne Brennstoffkosten sind die LCOE umgekehrt proportional zu den Volllaststunden.",
           "Correct – without fuel costs the LCOE are inversely proportional to full-load hours.")),
        (t("Warum ist der CO₂-Kostenanteil bei Braunkohle höher als bei GuD?",
           "Why is the CO₂ cost share higher for lignite than for CCGT?"),
         [t("Höherer Emissionsfaktor und niedrigerer Wirkungsgrad", "Higher emission factor and lower efficiency"),
          t("Höhere Investitionskosten", "Higher investment cost"), t("Mehr Volllaststunden", "More full-load hours")], 0,
         t("Richtig – CO₂-Kosten je MWh_el = Emissionsfaktor × CO₂-Preis / Wirkungsgrad.",
           "Correct – CO₂ cost per MWh_el = emission factor × CO₂ price / efficiency.")),
    ]
    for k, (frage, optionen, richtig, erkl) in enumerate(QUIZ):
        antwort = st.radio(f"**{k + 1}. {frage}**", optionen, index=None, key=f"quiz_w{k}")
        if antwort is not None:
            if optionen.index(antwort) == richtig:
                st.success(erkl)
            else:
                st.error(t("Noch nicht – überlege nochmal oder probiere es im Rechner aus.",
                           "Not yet – think again or try it out in the calculator."))

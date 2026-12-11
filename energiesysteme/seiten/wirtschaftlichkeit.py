"""Abschnitt Wirtschaftlichkeit: Barwert, Kapitalwert, Annuität, LCOE, Übungen, Quiz (Kap. 6)."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from kurs import de, t
from quiz import implizit_zins, selbsttest
from oeko import (BRENNSTOFFPREISE, TECHNOLOGIEN, amortisation, anf, barwert, interner_zinsfuss,
                  lcoe_diskontiert, lcoe_teile, lcoh_grau, lcoh_teile)

FARBEN_TEILE = {"Kapital": "#3b6fb6", "Fix": "#8fb3e0", "Brennstoff": "#e07b39", "CO2": "#555555"}


def zahl(x, nk=0):
    s_ = f"{x:,.{nk}f}"
    return s_.replace(",", "X").replace(".", ",").replace("X", ".") if de() else s_


def eur(x, nachkomma=0):
    s = f"{x:,.{nachkomma}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if de() else s


def layout(fig, hoehe=380, **kw):
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=40, b=10),
                      legend=dict(orientation="h", y=-0.18), **kw)
    return fig


st.title(t("💶 Wirtschaftlichkeit", "💶 Economics"))
st.markdown(t(
    "Was ist eine Zahlung in der Zukunft heute wert – und was kostet deshalb eine Kilowattstunde aus Wind, "
    "PV, Kohle oder Gas? Vom **Barwert** über **Kapitalwert** und **Annuität** bis zu den "
    "**Stromgestehungskosten (LCOE)**.",
    "What is a future payment worth today – and what does that mean for the cost of a kilowatt-hour "
    "from wind, PV, coal or gas? From **present value** via **net present value** and **annuity** "
    "to the **levelised cost of electricity (LCOE)**."))

tabs = st.tabs([t("⏳ Barwert", "⏳ Present value"),
                t("📊 Kapitalwert & Annuität", "📊 NPV & annuity"),
                t("⚡ Stromgestehungskosten (LCOE)", "⚡ Levelised cost (LCOE)"),
                t("💧 Wasserstoff (LCOH)", "💧 Hydrogen (LCOH)"),
                t("🧮 Übungen", "🧮 Exercises"),
                t("🎯 Quiz", "🎯 Quiz")])

# ==============================================================================================
# 1  Barwert
# ==============================================================================================
with tabs[0]:
    with st.container(border=True):
        e1, e2, e3 = st.columns([2.2, 1, 1.2])
        heute = e1.slider(t("🧪 Mini-Experiment: Jemand verspricht dir sicher **1.000 € in 10 Jahren**. "
                            "Für wie viel verkaufst du das heute?",
                            "🧪 Mini experiment: someone promises you **€1,000 in 10 years** for sure. "
                            "For how much would you sell it today?"), 100, 1000, 700, 10, format="%d €", key="exp_c")
        e2.metric(t("dein Zins", "your rate"), f"{implizit_zins(heute) * 100:.1f} %")
        with e3:
            st.caption(t("Genau das ist Diskontieren: Zukünftiges Geld ist heute weniger wert. "
                         "Im Live-Quiz vergleicht die ganze Gruppe ihre Antworten.",
                         "This is discounting: future money is worth less today. "
                         "In the live quiz the whole group compares answers."))
            st.page_link("seiten/quiz.py", label=t("→ Live-Quiz", "→ live quiz"), icon="🎯")

    st.subheader(t("Barwert einer einzelnen Zahlung", "Present value of a single payment"))
    c1, c2 = st.columns([1, 2])
    with c1:
        st.latex(r"K_0 = \frac{K_t}{(1+i)^t}")
        bw_betrag = st.number_input(t("Zahlung K_t (€)", "Payment K_t (€)"), 1, 1_000_000, 1000, 100, key="bw_k")
        bw_t = st.slider(t("Zeitpunkt t (Jahre)", "Time t (years)"), 0, 40, 10, key="bw_t")
        bw_i = st.slider(t("Kalkulationszins i (%)", "Discount rate i (%)"), 0.0, 15.0, 5.0, 0.5, key="bw_i") / 100
        df_t = 1 / (1 + bw_i) ** bw_t
        st.metric(t("Abzinsungsfaktor", "Discount factor"), f"{df_t:.4f}")
        st.metric(t("Barwert K₀", "Present value K₀"), f"{eur(bw_betrag * df_t, 2)} €")
    with c2:
        n = np.arange(0, 41)
        fig = go.Figure()
        for r, dash in [(0.02, "dot"), (0.05, "dash"), (0.10, "dashdot")]:
            fig.add_scatter(x=n, y=bw_betrag / (1 + r) ** n, name=f"i = {r * 100:.0f} %",
                            line=dict(dash=dash, width=1.5))
        fig.add_scatter(x=n, y=bw_betrag / (1 + bw_i) ** n, name=t(f"gewählt: {bw_i * 100:.1f} %", f"selected: {bw_i * 100:.1f} %"),
                        line=dict(width=4, color="#c0392b"))
        fig.add_scatter(x=[bw_t], y=[bw_betrag * df_t], mode="markers", marker=dict(size=12, color="#c0392b"),
                        showlegend=False)
        layout(fig, 380, title=t(f"Barwert von {eur(bw_betrag)} €, gezahlt in t Jahren",
                                 f"Present value of €{eur(bw_betrag)} paid in t years"),
               xaxis_title=t("Jahre bis zur Zahlung", "Years until payment"), yaxis_title="€")
        st.plotly_chart(fig, width="stretch")

    st.subheader(t("Barwert mehrerer gleich hoher Zahlungen", "Present value of several equal payments"))
    c1, c2 = st.columns([1, 2])
    with c1:
        st.latex(r"K_0 = Z \cdot \underbrace{\frac{(1+i)^n - 1}{i\,(1+i)^n}}_{\text{RBF}} \;=\; \frac{Z}{\text{ANF}}")
        rz = st.number_input(t("Jährliche Zahlung Z (€/a)", "Annual payment Z (€/a)"), 1, 1_000_000, 100, 10, key="rbf_z")
        rn = st.slider(t("Anzahl Jahre n", "Number of years n"), 1, 40, 20, key="rbf_n")
        ri = st.slider(t("Kalkulationszins i (%)", "Discount rate i (%)"), 0.0, 15.0, 5.0, 0.5, key="rbf_i") / 100
        rbf = 1 / anf(ri, rn)
        st.metric(t("Rentenbarwertfaktor RBF", "Present value annuity factor"), f"{rbf:.3f}")
        st.metric(t("Barwert aller Zahlungen", "Present value of all payments"), f"{eur(rz * rbf)} €",
                  t(f"nominal {eur(rz * rn)} €", f"nominal €{eur(rz * rn)}"), delta_color="off")
    with c2:
        jj = np.arange(1, rn + 1)
        fig = go.Figure()
        fig.add_bar(x=jj, y=np.full(rn, rz), name=t("Zahlung (nominal)", "Payment (nominal)"), marker_color="#c8d6ea")
        fig.add_bar(x=jj, y=rz / (1 + ri) ** jj, name=t("Barwert", "Present value"), marker_color="#3b6fb6")
        layout(fig, 380, barmode="overlay", xaxis_title=t("Jahr", "Year"), yaxis_title="€",
               title=t("Jede spätere Zahlung zählt heute weniger – die Summe der blauen Balken ist der Barwert",
                       "Each later payment counts less today – the sum of the blue bars is the present value"))
        st.plotly_chart(fig, width="stretch")
    st.info(t(
        "**Warum diskontieren?** Geld heute kann angelegt werden (Opportunitätskosten), Inflation mindert die Kaufkraft, "
        "und zukünftige Zahlungen sind unsicher. In der Energiewirtschaft fasst der **Kalkulationszins** (oft WACC) das "
        "zusammen: typisch 3–5 % für Wind/PV mit gesicherter Vergütung, 6–10 % bei Marktrisiko.",
        "**Why discount?** Money today can be invested (opportunity cost), inflation reduces purchasing power, and future "
        "payments are uncertain. In the energy industry the **discount rate** (often WACC) combines this: typically "
        "3–5 % for wind/PV with guaranteed remuneration, 6–10 % with market risk."))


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
# 3  Stromgestehungskosten (LCOE)
# ==============================================================================================
with tabs[2]:
    st.subheader(t("Stromgestehungskosten: die Grundidee", "Levelised cost of electricity: the basic idea"))
    st.markdown(t("**Was kostet eine erzeugte Megawattstunde im Durchschnitt?** Alle Kosten über die Lebensdauer geteilt "
                  "durch alle erzeugte Energie über die Lebensdauer – erst einmal ganz ohne Zinsen:",
                  "**What does one generated megawatt-hour cost on average?** All costs over the lifetime divided by all "
                  "energy generated over the lifetime – first without any interest:"))
    st.latex(r"\text{LCOE} \approx \frac{\text{Investition} + \text{Betrieb} + \text{Brennstoff und CO}_2}{\text{erzeugte Energie}}"
             if de() else r"\text{LCOE} \approx \frac{\text{investment} + \text{O\&M} + \text{fuel and CO}_2}{\text{energy generated}}")
    g1, g2 = st.columns([1, 1.6])
    with g1:
        gi = st.number_input(t("PV-Anlage 1 MW: Investition (T€)", "PV plant 1 MW: investment (k€)"), 100, 3000, 800, 50, key="lc_g_inv")
        gb = st.number_input(t("Betrieb je Jahr (T€)", "O&M per year (k€)"), 0, 200, 16, 1, key="lc_g_om")
        gv = st.number_input(t("Volllaststunden (h/Jahr)", "Full-load hours (h/year)"), 300, 8760, 1000, 50, key="lc_g_vls")
        gn = st.number_input(t("Lebensdauer (Jahre)", "Lifetime (years)"), 5, 40, 20, 1, key="lc_g_n")
    kosten = gi + gb * gn
    energie = gv * gn                                       # MWh bei 1 MW
    with g2:
        fig = go.Figure()
        fig.add_bar(x=[t("Kosten (T€)", "Costs (k€)")], y=[gi], name=t("Investition", "Investment"), marker_color="#2c3e50")
        fig.add_bar(x=[t("Kosten (T€)", "Costs (k€)")], y=[gb * gn], name=t("Betrieb", "O&M"), marker_color="#7f8c8d")
        fig.add_bar(x=[t("Energie (MWh)", "Energy (MWh)")], y=[energie], name=t("Energie", "Energy"), marker_color="#f1c40f", yaxis="y2")
        layout(fig, 280, barmode="stack", yaxis=dict(title="T€"), yaxis2=dict(title="MWh", overlaying="y", side="right"),
               title=t(f"{zahl(kosten)} T€ / {zahl(energie)} MWh = {zahl(kosten * 1000 / energie, 1)} €/MWh",
                       f"{zahl(kosten)} k€ / {zahl(energie)} MWh = {zahl(kosten * 1000 / energie, 1)} €/MWh"))
        st.plotly_chart(fig, width="stretch")
    st.caption(t("Mit Zinsen wird es teurer: Geld heute ist mehr wert als Geld später – deshalb werden Kosten **und** Energie "
                 "abgezinst (unten). Bei 5 % Zins steigen die LCOE in diesem Beispiel um rund 40 %.",
                 "With interest it gets more expensive: money today is worth more than money later – so costs **and** energy "
                 "are discounted (below). At 5 % interest the LCOE in this example rise by about 40 %."))

    st.subheader(t("Mit Zinsen: Stromgestehungskosten (LCOE)", "With interest: levelised cost of electricity (LCOE)"))
    st.markdown(t(
        "Stromgestehungskosten sind die **Vollkosten je erzeugter Kilowattstunde**: alle diskontierten Kosten geteilt "
        "durch die diskontierte Strommenge. Sind Kosten und Erzeugung jedes Jahr gleich, vereinfacht sich das mit der "
        "Annuitätenmethode zur „Jahresscheibe“:",
        "The levelised cost of electricity is the **full cost per kilowatt-hour generated**: all discounted costs divided "
        "by the discounted electricity output. If costs and output are the same every year, the annuity method "
        "simplifies this to an “annual slice”:"))
    f1, f2 = st.columns(2)
    f1.latex(r"\text{LCOE} = \frac{I_0 + \sum_{t=1}^{n} \frac{C_t}{(1+i)^t}}{\sum_{t=1}^{n} \frac{E_t}{(1+i)^t}}")
    f2.latex(r"\text{LCOE} = \frac{I_0\cdot\text{ANF} + c_\text{fix}}{\text{VLS}} + \frac{c_\text{Br}}{\eta}"
             r" + \frac{e_{\text{CO}_2}\, p_{\text{CO}_2}}{\eta}")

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
    T = tech.set_index("Technologie")

    def teile_von(row, flh=None, co2=None, i=None, inv=None):
        return lcoe_teile(row["Investition"] if inv is None else inv, row["Fixkosten"],
                          row["Volllaststunden"] if flh is None else flh, row["Wirkungsgrad"],
                          preise[row["Brennstoff"]], row["Emissionsfaktor"], p_co2 if co2 is None else co2,
                          i_l if i is None else i, n_l)

    teile = pd.DataFrame([teile_von(r) for _, r in tech.iterrows()], index=tech["Technologie"])
    teile["Summe"] = teile.sum(axis=1)
    namen = {"Kapital": t("Kapital", "Capital"), "Fix": t("Fixe Betriebskosten", "Fixed O&M"),
             "Brennstoff": t("Brennstoff", "Fuel"), "CO2": "CO₂"}

    sub = st.tabs([t("📊 Vergleich", "📊 Comparison"), t("🔢 Schritt für Schritt", "🔢 Step by step"),
                   t("📈 Jährliche Vollkosten", "📈 Annual full costs"), t("🎚️ Sensitivität & CO₂", "🎚️ Sensitivity & CO₂"),
                   t("🌍 Standort", "🌍 Location"), t("📉 Lernkurve", "📉 Learning curve")])

    # ---------------------------------------------------------------------------------- Vergleich
    with sub[0]:
        c1, c2 = st.columns(2)
        with c1:
            fig = go.Figure()
            for k, f in FARBEN_TEILE.items():
                fig.add_bar(x=teile.index, y=teile[k], name=namen[k], marker_color=f)
            fig.add_scatter(x=teile.index, y=teile["Summe"], mode="text", text=[f"{v:.0f}" for v in teile["Summe"]],
                            textposition="top center", showlegend=False)
            fig.add_scatter(x=list(teile.index), y=[90] * len(teile), mode="lines",
                            line=dict(color="#2e8b57", dash="dot", width=2),
                            name=t("Börsenpreis ca. 90 €/MWh", "wholesale price approx. 90 €/MWh"))
            layout(fig, 450, barmode="stack", yaxis_title="€/MWh",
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
            layout(fig, 450, yaxis=dict(range=[0, 300], title="€/MWh"),
                   xaxis_title=t("Volllaststunden (h/a)", "Full-load hours (h/a)"),
                   title=t("Je mehr eine Anlage läuft, desto günstiger", "The more a plant runs, the cheaper"))
            st.plotly_chart(fig, width="stretch")
        st.caption(t("Punkte = angenommene Volllaststunden. Bereiche in Deutschland: PV 800–1300 h, Wind an Land "
                     "1700–3200 h, Wind auf See 2500–4500 h.",
                     "Dots = assumed full-load hours. Ranges in Germany: PV 800–1300 h, onshore wind 1700–3200 h, "
                     "offshore wind 2500–4500 h."))

    # ---------------------------------------------------------------------------- Schritt für Schritt
    with sub[1]:
        wahl = st.selectbox(t("Technologie", "Technology"), list(tech["Technologie"]), index=1, key="lcoe_wahl")
        r = T.loc[wahl]
        tw = teile.loc[wahl]
        a_l = anf(i_l, n_l)
        c1, c2 = st.columns([1, 1.5])
        with c1:
            st.markdown(t("**Jahresscheibe (Annuitätenmethode)**", "**Annual slice (annuity method)**"))
            st.markdown(t(
                f"1. ANF({i_l * 100:.1f} %, {n_l} a) = **{a_l:.4f}**\n"
                f"2. Kapitalkosten: {r['Investition']:.0f} €/kW × {a_l:.4f} = **{r['Investition'] * a_l:.1f} €/kW/a**\n"
                f"3. + Fixkosten {r['Fixkosten']:.0f} €/kW/a → {r['Investition'] * a_l + r['Fixkosten']:.1f} €/kW/a\n"
                f"4. ÷ {r['Volllaststunden']:.0f} h × 1000 → **{tw['Kapital'] + tw['Fix']:.1f} €/MWh**\n"
                f"5. + Brennstoff {preise[r['Brennstoff']]:.1f} / {r['Wirkungsgrad']:.2f} = **{tw['Brennstoff']:.1f} €/MWh**\n"
                f"6. + CO₂ {r['Emissionsfaktor']:.2f} × {p_co2} / {r['Wirkungsgrad']:.2f} = **{tw['CO2']:.1f} €/MWh**\n\n"
                f"**LCOE = {tw['Summe']:.1f} €/MWh = {tw['Summe'] / 10:.2f} ct/kWh**",
                f"1. ANF({i_l * 100:.1f} %, {n_l} a) = **{a_l:.4f}**\n"
                f"2. Capital cost: {r['Investition']:.0f} €/kW × {a_l:.4f} = **{r['Investition'] * a_l:.1f} €/kW/a**\n"
                f"3. + fixed cost {r['Fixkosten']:.0f} €/kW/a → {r['Investition'] * a_l + r['Fixkosten']:.1f} €/kW/a\n"
                f"4. ÷ {r['Volllaststunden']:.0f} h × 1000 → **{tw['Kapital'] + tw['Fix']:.1f} €/MWh**\n"
                f"5. + fuel {preise[r['Brennstoff']]:.1f} / {r['Wirkungsgrad']:.2f} = **{tw['Brennstoff']:.1f} €/MWh**\n"
                f"6. + CO₂ {r['Emissionsfaktor']:.2f} × {p_co2} / {r['Wirkungsgrad']:.2f} = **{tw['CO2']:.1f} €/MWh**\n\n"
                f"**LCOE = {tw['Summe']:.1f} €/MWh = {tw['Summe'] / 10:.2f} ct/kWh**"))
        with c2:
            st.markdown(t("**Allgemeine Formel: Jahr für Jahr diskontiert (je kW)**",
                          "**General formula: discounted year by year (per kW)**"))
            jahre_l = np.arange(0, n_l + 1)
            e = np.r_[0.0, np.full(n_l, r["Volllaststunden"] / 1000)]                   # MWh/kW
            var = (preise[r["Brennstoff"]] + r["Emissionsfaktor"] * p_co2) / r["Wirkungsgrad"]
            kosten = np.r_[r["Investition"], np.full(n_l, r["Fixkosten"]) + e[1:] * var]
            dfak = 1 / (1 + i_l) ** jahre_l
            tab = pd.DataFrame({t("Jahr", "Year"): jahre_l, t("Kosten (€)", "Cost (€)"): kosten,
                                t("Strom (MWh)", "Power (MWh)"): e, t("Abzinsung", "Discount"): dfak,
                                t("Kosten diskontiert", "Cost discounted"): kosten * dfak,
                                t("Strom diskontiert", "Power discounted"): e * dfak})
            st.dataframe(tab.style.format({t("Kosten (€)", "Cost (€)"): "{:,.1f}", t("Strom (MWh)", "Power (MWh)"): "{:.2f}",
                                           t("Abzinsung", "Discount"): "{:.4f}",
                                           t("Kosten diskontiert", "Cost discounted"): "{:,.1f}",
                                           t("Strom diskontiert", "Power discounted"): "{:.3f}"}),
                         hide_index=True, width="stretch", height=260)
            sk, se = (kosten * dfak).sum(), (e * dfak).sum()
            st.markdown(t(f"Σ diskontierte Kosten **{eur(sk, 1)} €** ÷ Σ diskontierte Strommenge **{se:.2f} MWh** "
                          f"= **{sk / se:.1f} €/MWh** – dasselbe Ergebnis wie links.",
                          f"Σ discounted cost **€{eur(sk, 1)}** ÷ Σ discounted output **{se:.2f} MWh** "
                          f"= **{sk / se:.1f} €/MWh** – the same result as on the left."))
        st.caption(t("Warum wird auch der Strom diskontiert? Die Gleichung muss in Geld aufgehen: Ein Strompreis von LCOE "
                     "in jedem Jahr soll genau alle Kosten inklusive Verzinsung decken (Kapitalwert = 0).",
                     "Why is electricity discounted as well? The equation must balance in money: a power price equal to the "
                     "LCOE every year should exactly cover all costs including interest (NPV = 0)."))

    # ---------------------------------------------------------------------------- Jährliche Vollkosten
    with sub[2]:
        st.markdown(t(
            "Welches regelbare Kraftwerk ist am günstigsten? Das hängt davon ab, **wie viele Stunden es laufen soll**. "
            "Die jährlichen Vollkosten je kW steigen mit den Betriebsstunden: Achsenabschnitt = fixe Kosten "
            "(Kapital + Fixkosten), Steigung = variable Kosten (Brennstoff + CO₂).",
            "Which dispatchable plant is cheapest? It depends on **how many hours it is supposed to run**. "
            "The annual full cost per kW rises with operating hours: intercept = fixed costs (capital + fixed O&M), "
            "slope = variable costs (fuel + CO₂)."))
        regelbar = tech[tech["Brennstoff"] != "–"]
        h = np.linspace(0, 8760, 877)
        kurven = {}
        fig = go.Figure()
        for _, r in regelbar.iterrows():
            fix_kw = r["Investition"] * anf(i_l, n_l) + r["Fixkosten"]
            var = (preise[r["Brennstoff"]] + r["Emissionsfaktor"] * p_co2) / r["Wirkungsgrad"]
            kurven[r["Technologie"]] = fix_kw + var * h / 1000
            fig.add_scatter(x=h, y=kurven[r["Technologie"]], name=r["Technologie"],
                            line=dict(color=r["Farbe"], width=2.5))
        K = pd.DataFrame(kurven, index=h)
        guenstigst = K.idxmin(axis=1)
        fig.add_scatter(x=h, y=K.min(axis=1), name=t("günstigste Wahl", "cheapest choice"),
                        line=dict(color="black", width=6), opacity=0.25)
        abschnitte, start = [], 0
        for k in range(1, len(h) + 1):
            if k == len(h) or guenstigst.iloc[k] != guenstigst.iloc[start]:
                abschnitte.append((guenstigst.iloc[start], h[start], h[k - 1]))
                start = k
        for name, von, bis in abschnitte:
            fig.add_vrect(x0=von, x1=bis, fillcolor=T.loc[name, "Farbe"], opacity=0.08, line_width=0)
        layout(fig, 460, xaxis_title=t("Betriebsstunden pro Jahr (h/a)", "Operating hours per year (h/a)"),
               yaxis_title=t("jährliche Vollkosten (€/kW/a)", "annual full cost (€/kW/a)"),
               title=t("Vollkostenkurven („Screening Curves“)", "Annual full-cost curves (“screening curves”)"))
        st.plotly_chart(fig, width="stretch")
        st.markdown(t("**Ergebnis bei den eingestellten Preisen:**", "**Result at the prices set:**"))
        st.markdown("\n".join(f"- {von:,.0f} – {bis:,.0f} h: **{name}**".replace(",", ".") if de() else
                              f"- {von:,.0f} – {bis:,.0f} h: **{name}**" for name, von, bis in abschnitte))
        st.caption(t("Daraus ergibt sich die klassische Einteilung in **Spitzenlast** (wenige Stunden, niedrige Investition), "
                     "**Mittellast** und **Grundlast** (viele Stunden, niedrige variable Kosten). Erhöhe den CO₂-Preis "
                     "und beobachte, wie sich die Grenzen verschieben.",
                     "This yields the classic split into **peak load** (few hours, low investment), **mid load** and "
                     "**base load** (many hours, low variable cost). Raise the CO₂ price and watch the boundaries move."))

    # ------------------------------------------------------------------------------ Sensitivität & CO2
    with sub[3]:
        c1, c2 = st.columns(2)
        with c1:
            wahl_s = st.selectbox(t("Technologie", "Technology"), list(tech["Technologie"]), index=1, key="sens_wahl")
            r = T.loc[wahl_s]
            basis = teile.loc[wahl_s, "Summe"]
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
            layout(fig, 400, barmode="overlay",
                   xaxis_title=t(f"Änderung der LCOE ggü. {basis:.1f} €/MWh", f"Change of LCOE vs. {basis:.1f} €/MWh"),
                   title=t(f"Sensitivität {wahl_s}: jeder Parameter ±20 %", f"Sensitivity {wahl_s}: each parameter ±20 %"))
            st.plotly_chart(fig, width="stretch")
        with c2:
            co2_ax = np.arange(0, 301, 5)
            fig = go.Figure()
            for _, r in tech.iterrows():
                fig.add_scatter(x=co2_ax, y=[sum(teile_von(r, co2=c).values()) for c in co2_ax], name=r["Technologie"],
                                line=dict(color=r["Farbe"], width=2.5, dash="dot" if r["Emissionsfaktor"] == 0 else "solid"))
            fig.add_vline(x=p_co2, line_dash="dash", line_color="grey")
            layout(fig, 465, yaxis=dict(range=[0, 300], title="€/MWh"), xaxis_title=t("CO₂-Preis (€/t)", "CO₂ price (€/t)"),
                   title=t("LCOE in Abhängigkeit vom CO₂-Preis", "LCOE as a function of the CO₂ price"))
            st.plotly_chart(fig, width="stretch")
        c1, c2, c3 = st.columns([1, 1, 2])
        ee = c1.selectbox(t("Erneuerbare", "Renewable"), list(tech["Technologie"][tech["Brennstoff"] == "–"]),
                          index=1, key="be_ee")
        fos = c2.selectbox(t("Fossil", "Fossil"), list(tech["Technologie"][tech["Emissionsfaktor"] > 0]),
                           index=1, key="be_fos")
        l_ee = sum(teile_von(T.loc[ee]).values())
        ohne_co2 = sum(teile_von(T.loc[fos], co2=0).values())
        steigung = T.loc[fos, "Emissionsfaktor"] / T.loc[fos, "Wirkungsgrad"]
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

    # -------------------------------------------------------------------------------------- Standort
    with sub[4]:
        st.markdown(t("Dieselbe PV-Anlage an verschiedenen Orten: Die Kosten sind gleich, nur die Volllaststunden ändern sich.",
                      "The same PV plant at different locations: costs are equal, only the full-load hours change."))
        r = T.loc["Solar PV"]
        orte = pd.DataFrame({"Ort": [t("Hamburg", "Hamburg"), t("Ingolstadt", "Ingolstadt"), t("Südspanien", "Southern Spain"),
                                     t("Marokko", "Morocco"), t("Atacama (Chile)", "Atacama (Chile)")],
                             "VLS": [850, 1050, 1600, 1750, 2400]})
        orte["LCOE"] = [sum(teile_von(r, flh=v).values()) for v in orte["VLS"]]
        fig = go.Figure(go.Bar(x=orte["Ort"], y=orte["LCOE"], marker_color="#f2b705",
                               text=[f"{v:.0f} €/MWh<br>({h} h)" for v, h in zip(orte["LCOE"], orte["VLS"])],
                               textposition="outside", cliponaxis=False))
        layout(fig, 400, yaxis_title="€/MWh", yaxis_range=[0, orte["LCOE"].max() * 1.3],
               title=t(f"PV-LCOE nach Standort (Investition {r['Investition']:.0f} €/kW, Zins {i_l * 100:.1f} %)",
                       f"PV LCOE by location (investment {r['Investition']:.0f} €/kW, interest {i_l * 100:.1f} %)"))
        st.plotly_chart(fig, width="stretch")
        st.caption(t("Volllaststunden gerundete Richtwerte für fest aufgeständerte Anlagen. Achtung: In sonnenreichen Ländern "
                     "sind die Kapitalkosten (Zins) oft höher – stelle den Zins oben um und vergleiche.",
                     "Full-load hours are rounded guide values for fixed-tilt plants. Note: in sunny countries the cost of "
                     "capital (interest) is often higher – change the interest rate above and compare."))

    # ------------------------------------------------------------------------------------- Lernkurve
    with sub[5]:
        st.markdown(t(
            "Mit jeder **Verdopplung der weltweit installierten Leistung** sinken die Kosten um einen festen Prozentsatz, "
            "die **Lernrate**. Für PV-Module liegt sie historisch bei etwa 20–25 %, für Windenergie niedriger.",
            "With every **doubling of cumulative installed capacity worldwide** costs fall by a fixed percentage, the "
            "**learning rate**. For PV modules it has historically been about 20–25 %, lower for wind power."))
        st.latex(r"c(x) = c_0 \left(\frac{x}{x_0}\right)^{-b}, \qquad \text{LR} = 1 - 2^{-b}")
        c1, c2 = st.columns([1, 2])
        with c1:
            lk_tech = st.selectbox(t("Technologie", "Technology"), ["Solar PV", "Wind Onshore", "Wind Offshore"], key="lk_tech")
            lr = st.slider(t("Lernrate (%)", "Learning rate (%)"), 0, 40, 20 if lk_tech == "Solar PV" else 10,
                           key=f"lk_lr_{lk_tech}") / 100
            x0 = st.number_input(t("weltweit installiert heute (GW)", "installed worldwide today (GW)"), 10, 100_000,
                                 2000 if lk_tech == "Solar PV" else (1000 if lk_tech == "Wind Onshore" else 80),
                                 key=f"lk_x0_{lk_tech}")
            x1 = st.number_input(t("Ziel (GW)", "target (GW)"), 10, 200_000,
                                 8000 if lk_tech == "Solar PV" else (3000 if lk_tech == "Wind Onshore" else 500),
                                 key=f"lk_x1_{lk_tech}")
            anteil = st.slider(t("Anteil der Kosten, der „lernt“ (%)", "share of cost that “learns” (%)"), 0, 100, 70,
                               key="lk_anteil") / 100
        b = -np.log2(1 - lr) if lr < 1 else 0
        r = T.loc[lk_tech]
        x = np.geomspace(x0 / 4, max(x1, x0) * 1.5, 200)
        inv_x = r["Investition"] * ((1 - anteil) + anteil * (x / x0) ** (-b))
        inv_1 = r["Investition"] * ((1 - anteil) + anteil * (x1 / x0) ** (-b))
        l0, l1 = sum(teile_von(r).values()), sum(teile_von(r, inv=inv_1).values())
        with c2:
            fig = go.Figure()
            fig.add_scatter(x=x, y=inv_x, name=t("Investition (€/kW)", "investment (€/kW)"), line=dict(color=r["Farbe"], width=3))
            fig.add_scatter(x=[x0, x1], y=[r["Investition"], inv_1], mode="markers+text",
                            text=[t("heute", "today"), t("Ziel", "target")], textposition="top right",
                            marker=dict(size=11, color="black"), showlegend=False)
            layout(fig, 380, xaxis=dict(type="log", title=t("kumulierte Leistung weltweit (GW, log.)", "cumulative capacity worldwide (GW, log)")),
                   yaxis_title="€/kW", title=t("Lernkurve", "Learning curve"))
            st.plotly_chart(fig, width="stretch")
        verdopplungen = np.log2(x1 / x0)
        m = st.columns(3)
        m[0].metric(t("Verdopplungen", "Doublings"), f"{verdopplungen:.1f}")
        m[1].metric(t("Investition", "Investment"), f"{inv_1:.0f} €/kW", f"{(inv_1 / r['Investition'] - 1) * 100:.0f} %",
                    delta_color="inverse")
        m[2].metric("LCOE", f"{l1:.1f} €/MWh", f"{l1 - l0:.1f} €/MWh", delta_color="inverse")
        st.caption(t("Nicht alle Kosten lernen gleich schnell: Module und Turbinen werden deutlich billiger, Fläche, Montage "
                     "und Netzanschluss kaum. Deshalb lässt sich der lernende Anteil einstellen.",
                     "Not all costs learn equally fast: modules and turbines get much cheaper, land, installation and grid "
                     "connection hardly. That's why the learning share can be set."))

    with st.expander(t("📚 Was LCOE zeigen – und was nicht", "📚 What LCOE show – and what they don't")):
        st.markdown(t(
            "- **Vergleichbarkeit:** LCOE machen Technologien und Standorte mit ganz unterschiedlicher Kostenstruktur "
            "vergleichbar (kapitalintensiv vs. brennstoffintensiv).\n"
            "- **Sensible Annahmen:** Zins, Lebensdauer, Volllaststunden und Investition (Skaleneffekte!) bestimmen das Ergebnis.\n"
            "- **Grenzen:** LCOE sagen nichts darüber, *wann* der Strom erzeugt wird. Eine Gasturbine mit 500 h ist teuer, "
            "liefert aber genau dann, wenn Strom knapp ist. Wind- und PV-Strom ist am Markt oft weniger wert "
            "(siehe **Strommärkte → Marktwert**). Am Ende zählen die **Systemkosten** inkl. Netze und Speicher.\n"
            "- **Vergleichsmaßstäbe:** Börsenpreis (Markteintritt), Haushaltsstrompreis (Netzparität), Systemkosten "
            "(volkswirtschaftliche Perspektive).",
            "- **Comparability:** LCOE make technologies and locations with very different cost structures comparable "
            "(capital-intensive vs. fuel-intensive).\n"
            "- **Sensitive assumptions:** interest rate, lifetime, full-load hours and investment (economies of scale!) drive the result.\n"
            "- **Limits:** LCOE say nothing about *when* electricity is produced. A gas turbine with 500 h is expensive "
            "but delivers exactly when power is scarce. Wind and PV power is often worth less on the market "
            "(see **Electricity markets → market value**). What counts in the end are **system costs** incl. grids and storage.\n"
            "- **Benchmarks:** wholesale price (market entry), household price (grid parity), system costs "
            "(economic perspective)."))


    st.subheader(t("Grenzen der LCOE: vom Anlagen- zum Systemvergleich", "Limits of LCOE: from plant to system comparison"))
    st.markdown(t(
        "LCOE vergleichen **Anlagen**, nicht das **System**. Sie zeigen nicht, *wann* der Strom kommt und was nötig ist, "
        "damit er jederzeit verfügbar ist:",
        "LCOE compare **plants**, not the **system**. They do not show *when* the power comes and what is needed to make it "
        "available at all times:"))
    s1, s2 = st.columns([1, 1.4])
    with s1:
        st.markdown(t(
            "- **Profil:** Wind und PV erzeugen nicht dann, wenn Strom am meisten wert ist – ihr Marktwert sinkt mit wachsendem "
            "Anteil (siehe Strommärkte → Marktwert).\n"
            "- **Backup:** Für die Dunkelflaute braucht es steuerbare Leistung (Speicher, Gas/H₂-Kraftwerke, Importe).\n"
            "- **Netz:** Gute Standorte liegen oft weit weg vom Verbrauch.\n"
            "- **Ausgleich:** Prognosefehler kosten Regelenergie.",
            "- **Profile:** wind and PV do not generate when power is worth most – their market value falls with rising share "
            "(see electricity markets → market value).\n"
            "- **Backup:** dark doldrums need dispatchable capacity (storage, gas/H₂ plants, imports).\n"
            "- **Grid:** good sites are often far from demand.\n"
            "- **Balancing:** forecast errors cost balancing power."))
    with s2:
        sysk = pd.DataFrame({"tech": [t("PV (hoher Anteil)", "PV (high share)"), t("Wind an Land", "Onshore wind"), t("GuD (Erdgas)", "CCGT (gas)")],
                             "LCOE": [55, 70, 110], "Profil": [25, 12, 0], "Backup": [8, 6, 0], "Netz": [7, 8, 2]})
        fig = go.Figure()
        for k, f, n in [("LCOE", "#2c3e50", "LCOE"), ("Profil", "#e67e22", t("Profil/Marktwert", "Profile/market value")),
                        ("Backup", "#8e44ad", "Backup"), ("Netz", "#7f8c8d", t("Netz & Ausgleich", "Grid & balancing"))]:
            fig.add_bar(x=sysk["tech"], y=sysk[k], name=n, marker_color=f)
        layout(fig, 340, barmode="stack", yaxis_title="€/MWh", title=t("LCOE plus Systemkosten (illustrative Werte)", "LCOE plus system costs (illustrative values)"))
        st.plotly_chart(fig, width="stretch")
        st.caption(t("Größenordnungen zur Veranschaulichung, keine Messwerte; die Systemkosten hängen stark vom Anteil und vom "
                     "übrigen Kraftwerkspark ab.",
                     "Orders of magnitude for illustration, not measured values; system costs depend strongly on the share and on "
                     "the rest of the power plant fleet."))

# ==============================================================================================
# 3b  Wasserstoffgestehungskosten (LCOH)
# ==============================================================================================
with tabs[3]:
    st.subheader(t("Wasserstoffgestehungskosten (LCOH)", "Levelised cost of hydrogen (LCOH)"))
    st.markdown(t(
        "Gleiche Logik wie beim Strom: **Jahreskosten des Elektrolyseurs geteilt durch die erzeugte Wasserstoffmenge** "
        "– plus der Strom, den er verbraucht. Ein Kilogramm H₂ hat 33,3 kWh Heizwert.",
        "Same logic as for electricity: **annual cost of the electrolyser divided by the hydrogen produced** "
        "– plus the electricity it consumes. One kilogram of H₂ has 33.3 kWh of heating value."))
    st.latex(r"\text{LCOH} = \frac{I_0\cdot\text{ANF} + c_\text{fix}}{\text{VLS}\cdot\eta/\text{LHV}}"
             r" + \frac{p_\text{el}\cdot\text{LHV}}{\eta}")

    h_modus = st.radio(t("Strombezug", "Electricity supply"),
                       [t("🔌 Netzstrom (Preis frei, Elektrolyseur läuft nach Wahl)", "🔌 Grid power (free price, free full-load hours)"),
                        t("☀️ Direkt aus PV (Strom = PV-LCOE, Volllaststunden = PV-Volllaststunden)",
                          "☀️ Direct from PV (power = PV LCOE, full-load hours = PV full-load hours)")],
                       horizontal=True, key="h_modus")
    direkt = h_modus.startswith("☀")

    h = st.columns(5)
    h_inv = h[0].slider(t("Elektrolyseur (€/kW_el)", "Electrolyser (€/kW_el)"), 300, 2500, 900, 50, key="h_inv")
    h_fix = h[1].slider(t("Fixkosten (% der Inv./a)", "Fixed cost (% of inv./a)"), 0.0, 8.0, 3.0, 0.5, key="h_fix") / 100
    h_eta = h[2].slider(t("Wirkungsgrad (%)", "Efficiency (%)"), 40, 85, 65, 1, key="h_eta") / 100
    h_i = h[3].slider(t("Zins (%)", "Interest (%)"), 0.0, 15.0, 6.0, 0.5, key="h_i") / 100
    h_n = h[4].slider(t("Lebensdauer (a)", "Lifetime (a)"), 8, 30, 20, key="h_n")

    h2 = st.columns(5)
    if direkt:
        pv_inv = h2[0].slider(t("PV-Investition (€/kW)", "PV investment (€/kW)"), 400, 1500, 700, 50, key="h_pvinv")
        pv_flh = h2[1].slider(t("PV-Volllaststunden (h/a)", "PV full-load hours (h/a)"), 700, 1800, 1100, 50, key="h_pvflh")
        pv_fix = h2[2].slider(t("PV-Fixkosten (€/kW/a)", "PV fixed cost (€/kW/a)"), 5, 30, 14, 1, key="h_pvfix")
        h_flh = pv_flh
        h_pel = sum(lcoe_teile(pv_inv, pv_fix, pv_flh, 1.0, 0.0, 0.0, 0.0, h_i, 25).values())
        h2[3].metric(t("PV-Strom (€/MWh)", "PV power (€/MWh)"), eur(h_pel, 1))
        h2[4].metric(t("H₂ (kg/kW/a)", "H₂ (kg/kW/yr)"), eur(h_flh * h_eta / 33.33, 1))
    else:
        h_pel = h2[0].slider(t("Strompreis (€/MWh)", "Electricity price (€/MWh)"), 0, 200, 55, 5, key="h_pel")
        h_flh = h2[1].slider(t("Volllaststunden (h/a)", "Full-load hours (h/a)"), 500, 8000, 5000, 100, key="h_flh")
    g1, g2 = st.columns(2)
    g_gas = g1.slider(t("Referenz grau: Erdgas (€/MWh_th)", "Grey reference: natural gas (€/MWh_th)"), 5, 100, 35, key="h_gas")
    g_co2 = g2.slider(t("Referenz grau: CO₂-Preis (€/t)", "Grey reference: CO₂ price (€/t)"), 0, 300, 80, 5, key="h_co2")

    gruen = lcoh_teile(h_inv, h_fix, h_flh, h_eta, h_pel, h_i, h_n)
    grau = lcoh_grau(g_gas, g_co2)
    s_gruen, s_grau = sum(gruen.values()), sum(grau.values())

    k = st.columns(3)
    k[0].metric(t("🟢 Grüner H₂ (LCOH)", "🟢 Green H₂ (LCOH)"), f"{eur(s_gruen, 2)} €/kg")
    k[1].metric(t("⚪ Grauer H₂ (Erdgas, SMR)", "⚪ Grey H₂ (natural gas, SMR)"), f"{eur(s_grau, 2)} €/kg")
    k[2].metric(t("Aufpreis grün", "Green premium"), f"{eur(s_gruen - s_grau, 2)} €/kg")

    hc1, hc2 = st.columns(2)
    with hc1:
        fig = go.Figure()
        farben = {"Kapital": "#3b6fb6", "Fix": "#8fb3e0", "Strom": "#2e8b57", "Gas": "#e07b39", "CO2": "#555555"}
        namen_h = {"Kapital": t("Kapital", "Capital"), "Fix": t("Fixkosten", "Fixed cost"),
                   "Strom": t("Strom", "Electricity"), "Gas": t("Erdgas", "Natural gas"), "CO2": "CO₂"}
        for kk in ["Kapital", "Fix", "Strom"]:
            fig.add_bar(x=[t("Grün (Elektrolyse)", "Green (electrolysis)")], y=[gruen[kk]], name=namen_h[kk],
                        marker_color=farben[kk])
        for kk in ["Gas", "CO2", "Kapital"]:
            fig.add_bar(x=[t("Grau (SMR)", "Grey (SMR)")], y=[grau[kk]], name=namen_h[kk] + (" (SMR)" if kk == "Kapital" else ""),
                        marker_color=farben[kk], marker_pattern_shape="/" if kk == "Kapital" else "")
        layout(fig, 430, barmode="stack", yaxis_title="€/kg H₂", title=t("Kosten je Kilogramm", "Cost per kilogram"))
        st.plotly_chart(fig, width="stretch")
    with hc2:
        fig = go.Figure()
        if direkt:
            flh_ax = np.linspace(700, 1800, 120)
            y = [sum(lcoh_teile(h_inv, h_fix, f_, h_eta, sum(lcoe_teile(pv_inv, pv_fix, f_, 1.0, 0.0, 0.0, 0.0, h_i, 25).values()),
                                h_i, h_n).values()) for f_ in flh_ax]
            fig.add_scatter(x=flh_ax, y=y, name="LCOH (PV)", line=dict(color="#e8a000", width=3))
            xt = t("PV-Volllaststunden (h/a)", "PV full-load hours (h/a)")
        else:
            flh_ax = np.linspace(500, 8000, 160)
            for pe, col in [(20, "#2e8b57"), (50, "#3b6fb6"), (100, "#c0392b")]:
                y = [sum(lcoh_teile(h_inv, h_fix, f_, h_eta, pe, h_i, h_n).values()) for f_ in flh_ax]
                fig.add_scatter(x=flh_ax, y=y, name=f"{pe} €/MWh", line=dict(color=col, width=2.5))
            fig.add_scatter(x=[h_flh], y=[s_gruen], mode="markers", name=t("dein Fall", "your case"),
                            marker=dict(color="black", size=11))
            xt = t("Elektrolyseur-Volllaststunden (h/a)", "Electrolyser full-load hours (h/a)")
        fig.add_hline(y=s_grau, line=dict(color="#555555", dash="dot"), annotation_text=t("grau", "grey"))
        layout(fig, 430, yaxis=dict(range=[0, 14], title="€/kg H₂"), xaxis_title=xt,
               title=t("Je mehr Stunden, desto günstiger der Elektrolyseur", "More hours make the electrolyser cheaper"))
        st.plotly_chart(fig, width="stretch")

    st.markdown(t(
        "**Was lernen wir daraus?**\n"
        "- Bei **Netzstrom** dominiert der Strompreis; bei **wenigen Volllaststunden** (z. B. direkt aus PV) dominieren die Kapitalkosten des Elektrolyseurs.\n"
        "- **Billiger Strom allein genügt nicht**: PV-Strom für 40 €/MWh hilft wenig, wenn der Elektrolyseur nur 1.100 h läuft.\n"
        "- **Grauer Wasserstoff** hängt am Gaspreis und am CO₂-Preis; grün erreicht Parität nur mit sehr günstigem Strom, vielen Stunden oder hohem CO₂-Preis.",
        "**What do we learn?**\n"
        "- With **grid power** the electricity price dominates; with **few full-load hours** (e.g. direct from PV) the capital cost of the electrolyser dominates.\n"
        "- **Cheap power alone is not enough**: PV power at €40/MWh helps little if the electrolyser runs only 1,100 h.\n"
        "- **Grey hydrogen** depends on gas and CO₂ price; green reaches parity only with very cheap power, many hours or a high CO₂ price."))


# ==============================================================================================
# 4  Übungen
# ==============================================================================================
with tabs[4]:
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

# ==============================================================================================
# 5  Quiz
# ==============================================================================================
with tabs[5]:
    st.markdown(t("Teste dich selbst – oder mach mit der ganzen Gruppe das **Live-Quiz**.",
                  "Test yourself – or take the **live quiz** with the whole group."))
    st.page_link("seiten/quiz.py", label=t("Zum Live-Quiz und allen Fragen", "To the live quiz and all questions"), icon="🎯")
    selbsttest(["wirtschaftlichkeit"], key="w_quiz")


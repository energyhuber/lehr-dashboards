import streamlit as st

from kurs import t

st.title(t("⚡ Energiesysteme – interaktiv", "⚡ Energy Systems – interactive"))
st.markdown(t(
    "Begleit-Dashboard zur Vorlesung **Energiesysteme** an der Technischen Hochschule Ingolstadt. "
    "Jeder Abschnitt lässt sich über die Navigation links aufrufen – Schieber bewegen, Animationen "
    "anschauen, Zusammenhänge ausprobieren.",
    "Companion dashboard to the **Energy Systems** lecture at Technische Hochschule Ingolstadt. "
    "Open any section from the navigation on the left – move the sliders, watch the animations, "
    "explore the relationships."))

ABSCHNITTE = [
    ("seiten/grundlagen.py", "📐", t("Grundlagen", "Fundamentals"),
     t("Energie & Leistung, Einheiten, Wirkungsgradketten, Brennstoffe, Carnot, Energiesystem & Klima, Volllaststunden",
       "Energy & power, units, efficiency chains, fuels, Carnot, energy system & climate, full-load hours")),
    ("seiten/sektoren.py", "🏘️", t("Sektoren & Dekarbonisierung", "Sectors & decarbonisation"),
     t("Elektrifizierung, Wärmepumpe, Verkehr, Zement & Stahl, Wasserstoff und Power-to-X",
       "Electrification, heat pump, transport, cement & steel, hydrogen and power-to-X")),
    ("seiten/thermisch.py", "🏭", t("Thermische Kraftwerke", "Thermal power plants"),
     t("Dampfkraftwerk im T-s-Diagramm, Gasturbine & GuD, KWK, Brennstoff & CO₂, Kernenergie",
       "Steam plant in the T-s diagram, gas turbine & CCGT, CHP, fuel & CO₂, nuclear")),
    ("seiten/wind.py", "🌬️", "Wind",
     t("Betz-Gesetz, Strahltheorie, Auftriebsläufer", "Betz's law, momentum theory, lift-driven rotors")),
    ("seiten/pv.py", "☀️", t("Photovoltaik", "Photovoltaics"),
     t("pn-Übergang, Bandlücke, MPP-Tracker, Auslegung mit Speicher, Energieflüsse",
       "p-n junction, band gap, MPP tracker, sizing with storage, energy flows")),
    ("seiten/erneuerbare.py", "🌊", t("Weitere Erneuerbare & Speicher", "Other renewables & storage"),
     t("Solarthermie, CSP, Wasserkraft & Pumpspeicher, Meer, Biomasse, Geothermie, Residuallast",
       "Solar thermal, CSP, hydro & pumped storage, ocean, biomass, geothermal, residual load")),
    ("seiten/wirtschaftlichkeit.py", "💶", t("Wirtschaftlichkeit", "Economics"),
     t("Barwert, Kapitalwert, Annuität, LCOE (Vollkosten, Lernkurve), Übungen",
       "Present value, NPV, annuity, LCOE (screening curves, learning curve), exercises")),
    ("seiten/strommaerkte.py", "📈", t("Strommärkte", "Electricity markets"),
     t("Angebot & Nachfrage, Merit Order, Dispatch-Simulation mit Batterie & Lastmanagement, Marktwert von Wind & PV",
       "Supply & demand, merit order, dispatch simulation with battery & demand response, market value of wind & PV")),
    ("seiten/stromnetz.py", "🔌", t("Stromnetz", "Power grid"),
     t("Strom von A nach B, Wechsel- & Drehstrom, Spannungsabfall & Netzstruktur, Transport Nord–Süd & Redispatch, 50 Hz als Waage, Trägheit & Regelleistung, HGÜ",
       "Power from A to B, AC & three-phase, voltage drop & grid structure, north–south transport & redispatch, 50 Hz as a balance, inertia & balancing, HVDC")),
    ("seiten/quiz.py", "🎯", "Quiz",
     t("Selbsttest zu allen Abschnitten und Live-Quiz für die Vorlesung (alle antworten am Handy)",
       "Self-test for all sections and live quiz for the lecture (everyone answers on their phone)")),
]

spalten = st.columns(3)
for i, (seite, icon, titel, text) in enumerate(ABSCHNITTE):
    with spalten[i % 3].container(border=True):
        st.markdown(f"#### {icon} {titel}")
        st.markdown(text)
        st.page_link(seite, label=t("Öffnen →", "Open →"))

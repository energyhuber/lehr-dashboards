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
     t("Energieformen, Wirkungsgrade, Lastgänge", "Forms of energy, efficiencies, load curves"), False),
    ("seiten/thermisch.py", "🏭", t("Thermische Kraftwerke", "Thermal power plants"),
     t("Carnot, Dampfkraftprozess, GuD, KWK", "Carnot, steam cycle, CCGT, CHP"), False),
    ("seiten/wind.py", "🌬️", "Wind",
     t("Betz-Gesetz, Strahltheorie, Auftriebsläufer", "Betz's law, momentum theory, lift-driven rotors"), True),
    ("seiten/pv.py", "☀️", t("Photovoltaik", "Photovoltaics"),
     t("pn-Übergang, Bandlücke, MPP-Tracker, Auslegung mit Speicher, Energieflüsse",
       "p-n junction, band gap, MPP tracker, sizing with storage, energy flows"), True),
    ("seiten/wirtschaftlichkeit.py", "💶", t("Wirtschaftlichkeit", "Economics"),
     t("Barwert, Kapitalwert, Annuität, LCOE (Vollkosten, Lernkurve), Übungen",
       "Time value of money (experiment), NPV, annuity, LCOE calculator, exercises"), True),
    ("seiten/strommaerkte.py", "📈", t("Strommärkte", "Electricity markets"),
     t("Angebot & Nachfrage, Merit Order, Dispatch-Simulation mit Batterie & Lastmanagement, Marktwert von Wind & PV",
       "Supply & demand, merit order, dispatch simulation, market value of wind & PV"), True),
    ("seiten/quiz.py", "🎯", "Quiz",
     t("Selbsttest zu allen Abschnitten und Live-Quiz für die Vorlesung (alle antworten am Handy)",
       "Self-test for all sections and live quiz for the lecture (everyone answers on their phone)"), True),
]

spalten = st.columns(3)
for i, (seite, icon, titel, text, fertig) in enumerate(ABSCHNITTE):
    with spalten[i % 3].container(border=True):
        st.markdown(f"#### {icon} {titel}")
        st.markdown(text)
        st.caption(t("✅ verfügbar", "✅ available") if fertig else t("🚧 in Vorbereitung", "🚧 coming soon"))
        st.page_link(seite, label=t("Öffnen →", "Open →"))

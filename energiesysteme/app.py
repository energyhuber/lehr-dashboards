"""Energiesysteme – interaktives Kurs-Dashboard (THI).

Einstiegspunkt mit Seitennavigation. Die Abschnitte liegen in ``seiten/``; Wind und PV binden
die eigenständigen Apps ``../betz`` und ``../pv`` ein (eine Codebasis, Einzel-URLs bleiben).
"""

import streamlit as st

st.set_page_config(page_title="Energiesysteme", page_icon="⚡", layout="wide")
st.session_state["kurs_modus"] = True

st.sidebar.radio("Sprache / Language", ["Deutsch", "English"], horizontal=True, key="kurs_lang")

from kurs import t  # noqa: E402  (nach dem Sprach-Widget, damit t() die Auswahl kennt)

seiten = [
    st.Page("seiten/start.py", title=t("Übersicht", "Overview"), icon="🏠", default=True),
    st.Page("seiten/grundlagen.py", title=t("Grundlagen", "Fundamentals"), icon="📐", url_path="grundlagen"),
    st.Page("seiten/sektoren.py", title=t("Sektoren & Dekarbonisierung", "Sectors & decarbonisation"), icon="🏘️",
            url_path="sektoren"),
    st.Page("seiten/thermisch.py", title=t("Thermische Kraftwerke", "Thermal power plants"), icon="🏭", url_path="thermisch"),
    st.Page("seiten/wind.py", title="Wind", icon="🌬️", url_path="wind"),
    st.Page("seiten/pv.py", title=t("Photovoltaik", "Photovoltaics"), icon="☀️", url_path="pv"),
    st.Page("seiten/erneuerbare.py", title=t("Weitere Erneuerbare & Speicher", "Other renewables & storage"), icon="🌊",
            url_path="erneuerbare"),
    st.Page("seiten/wirtschaftlichkeit.py", title=t("Wirtschaftlichkeit", "Economics"), icon="💶", url_path="wirtschaftlichkeit"),
    st.Page("seiten/strommaerkte.py", title=t("Strommärkte", "Electricity markets"), icon="📈", url_path="strommaerkte"),
    st.Page("seiten/quiz.py", title="Quiz", icon="🎯", url_path="quiz"),
]
st.navigation(seiten).run()

"""Gemeinsame Helfer der Kurs-App „Energiesysteme“."""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

import streamlit as st

REPO = Path(__file__).resolve().parent.parent      # Wurzel von lehr-dashboards


def de() -> bool:
    return st.session_state.get("kurs_lang", "Deutsch") == "Deutsch"


def t(de_text: str, en_text: str) -> str:
    return de_text if de() else en_text


def einbetten(ordner: str) -> None:
    """Führt eine eigenständige Lehr-App (z. B. ``pv/app.py``) als Seite der Kurs-App aus.

    Die App erkennt über ``st.session_state["kurs_modus"]``, dass sie eingebettet ist, und
    übernimmt dann Sprache und Seitenkonfiguration von der Kurs-App.
    """
    pfad = REPO / ordner
    if str(pfad) not in sys.path:
        sys.path.insert(0, str(pfad))                 # lokale Module der App (z. B. sim.py)
    runpy.run_path(str(pfad / "app.py"), run_name="__main__")


def platzhalter(titel: str, icon: str, intro: str, geplant: list[str]) -> None:
    st.title(f"{icon} {titel}")
    st.info(t("🚧 Dieser Abschnitt ist in Vorbereitung.", "🚧 This section is under construction."))
    st.markdown(intro)
    st.markdown(t("**Geplante Inhalte:**", "**Planned content:**"))
    st.markdown("\n".join(f"- {g}" for g in geplant))

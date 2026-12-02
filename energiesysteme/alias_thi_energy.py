"""Zweitadresse thi-energy.streamlit.app – startet dieselbe Kurs-App wie app.py.

Streamlit Cloud erlaubt je Repo/Branch/Datei nur eine App; diese Datei hält die Adresse
thi-energy reserviert. Hauptadresse: energysystems.streamlit.app.
"""

import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).with_name("app.py")), run_name="__main__")

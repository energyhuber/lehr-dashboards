# Lehr-Dashboards Energiesysteme

Interaktive Streamlit-Dashboards für die Lehre an der Technischen Hochschule Ingolstadt.
Jeder Unterordner ist eine eigenständige App mit eigener `requirements.txt`.

## Kurs-Dashboard Energiesysteme

**https://energysystems.streamlit.app** (auch https://thi-energy.streamlit.app) – alle Abschnitte des Kurses in einer App ([`energiesysteme/`](energiesysteme/)):
Grundlagen · Thermische Kraftwerke · Wind · Photovoltaik · Wirtschaftlichkeit · Strommärkte.
Wind und Photovoltaik binden die Einzel-Apps `betz/` und `pv/` ein – es gibt nur eine Codebasis,
die Einzel-Adressen unten funktionieren weiter. Abschnitte ohne Inhalt sind als Platzhalter angelegt.

## Einzel-Apps

| Dashboard | Online | Ordner |
|---|---|---|
| Betz-Gesetz (Energieentnahme aus dem Wind) und Auftriebsläufer | https://betz-gesetz.streamlit.app | [`betz/`](betz/) |
| Gebäudeenergietechnik: Jahresbilanz, typische Wochen, Auslegung | https://gebaeudeenergie.streamlit.app | [`gebaeude/`](gebaeude/) |
| Photovoltaik: pn-Übergang, Photon → Strom, Kennlinie & MPP-Tracker, Auslegung mit/ohne Speicher, Energieflüsse | https://pv-verstehen.streamlit.app | [`pv/`](pv/) |
| Gebäudeenergietechnik plus: Kosten, Studie JAZ, flexible Strompreise, optimierte Auslegung | https://gebaeudeenergie-plus.streamlit.app | [`gebaeude-erweitert/`](gebaeude-erweitert/) |

## Lokal starten

```bash
pip install -r betz/requirements.txt
streamlit run betz/app.py
```

## Online (Streamlit Community Cloud)

Jede App wird in Streamlit Cloud aus diesem Repo angelegt, Branch `main`, Datei z. B. `betz/app.py`.
Jeder Push auf `main` aktualisiert alle Apps automatisch.

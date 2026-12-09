# Lehr-Dashboards Energiesysteme

Interaktive Streamlit-Dashboards für die Lehre an der Technischen Hochschule Ingolstadt.
Jeder Unterordner ist eine eigenständige App mit eigener `requirements.txt`.

## Kurs-Dashboard Energiesysteme

**https://energysystems.streamlit.app** (auch https://thi-energy.streamlit.app) – alle Abschnitte des Kurses in einer App ([`energiesysteme/`](energiesysteme/)):
Grundlagen · Sektoren & Dekarbonisierung · Thermische Kraftwerke · Wind · Photovoltaik · Weitere Erneuerbare & Speicher · Wirtschaftlichkeit · Strommärkte · Quiz.
Wind und Photovoltaik binden die Einzel-Apps `betz/` und `pv/` ein – es gibt nur eine Codebasis,
die Einzel-Adressen unten funktionieren weiter.
Einstellungen stehen jeweils neben den Grafiken, die Seitenleiste enthält nur Navigation und Sprache.

- **Grundlagen (Kap. 1–2):** Energie vs. Leistung, Einheitenrechner, Wirkungsgradketten (Mobilität, Wärme),
  Brennstoffe & Heizkostenvergleich, Hauptsätze & Carnot, Primärenergie/Strommix 2025, Volllaststunden.
- **Sektoren & Dekarbonisierung (Kap. 3):** zusätzlicher Strombedarf, Wärmepumpe (COP), Verkehrsübung
  Diesel/E-Auto/Bahn, Zement & Stahl (Stöchiometrie), Wasserstoffkosten (LCOH) und Farben.
- **Thermische Kraftwerke (Kap. 4):** Überblick, Rankine im T-s-Diagramm + Sankey + Kühlwasser, Gasturbine & GuD,
  KWK (Primärenergieeinsparung), Brennstoff/CO₂ je kWh, Kernenergie.
- **Weitere Erneuerbare & Speicher (Kap. 5):** Übungen zu Solarthermie, CSP, Pumpspeicher, Gezeiten, Biogas, Pellets,
  Geothermie; Technologievergleich DE/Welt 2025; Residuallast und Speichertechnologien.
- **Wirtschaftlichkeit:** Experiment zum Wert des Geldes, Kapitalwert/Annuität/interner Zinsfuß,
  LCOE-Rechner mit Technologievergleich und Sensitivitäten, LCOH-Rechner (Elektrolyseur, Netzstrom oder direkt aus PV, Vergleich mit grauem H₂), Übungen mit Lösungsweg, Quiz.
- **Strommärkte:** Angebot & Nachfrage (Monopol, externe Effekte), Grenzkosten & Gebot, Merit Order,
  stündliche Dispatch-Simulation mit Batterie & Lastmanagement (Profile 2017 aus `energiesysteme/daten/`), Marktwert von Wind & PV, Marktdesign.
- **Quiz** (`/quiz`): Selbsttest zu allen Abschnitten und Live-Quiz wie Mentimeter – Lehrperson startet eine
  Runde, Studierende antworten per Code/QR-Code am Handy, Ergebnisse erscheinen live. Fragen in
  `energiesysteme/quizfragen.py`; die Antworten liegen nur im Arbeitsspeicher der App (kein Deployment während der Vorlesung).
- Rechenkern ohne Streamlit: `energiesysteme/oeko.py`.

## Einzel-Apps

| Dashboard | Online | Ordner |
|---|---|---|
| Betz-Gesetz (Energieentnahme aus dem Wind) und Auftriebsläufer | https://betz-gesetz.streamlit.app | [`betz/`](betz/) |
| Gebäudeenergietechnik: Jahresbilanz, typische Wochen, Auslegung | https://gebaeudeenergie.streamlit.app | [`gebaeude/`](gebaeude/) |
| Photovoltaik: pn-Übergang, Photon → Strom, Kennlinie & MPP-Tracker, Auslegung mit/ohne Speicher, Energieflüsse | https://pv-verstehen.streamlit.app | [`pv/`](pv/) |
| Gebäudeenergietechnik plus: Kosten, Studie JAZ, flexible Strompreise, optimierte Auslegung | https://gebaeudeenergie-plus.streamlit.app | [`gebaeude-erweitert/`](gebaeude-erweitert/) |
| Kühlvarianten: passive Kühlung vs. PV + Kompressionskälte vs. Fernwärme + Absorptionskälte (Gebäudesimulation Mai–Sep.) | https://kuehlung.streamlit.app | [`kuehlung/`](kuehlung/) |

## Lokal starten

```bash
pip install -r betz/requirements.txt
streamlit run betz/app.py
```

## Online (Streamlit Community Cloud)

Jede App wird in Streamlit Cloud aus diesem Repo angelegt, Branch `main`, Datei z. B. `betz/app.py`.
Jeder Push auf `main` aktualisiert alle Apps automatisch.
| PtX-Kosten: Strom → H₂ → Ammoniak / Methanol / E-Kerosin, Vergleich mit fossiler Referenz, Strompreis-VLS-Karte | https://ptx-kosten.streamlit.app | [`ptx/`](ptx/) |

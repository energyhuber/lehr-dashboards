"""Abschnitt Stromnetz: E-Technik-Grundlagen, Verteilnetz, Übertragungsnetz. Alle Zahlen sind gerundete Lehrwerte."""

import json
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

import netz as N
from kurs import de, t
from schemata import zeige
import streamlit.components.v1 as components

ORANGE, BLAU, GRUEN, ROT, LILA, GRAU = "#e67e22", "#2e86c1", "#27ae60", "#c0392b", "#8e44ad", "#7f8c8d"


def layout(fig, hoehe=380, **kw):
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.2))
    fig.update_layout(**kw)
    return fig


def zahl(x, nk=0):
    s = f"{x:,.{nk}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if de() else s


def flaeche(mm2):
    if mm2 < 1e4:
        return f"{zahl(mm2, 0)} mm²"
    if mm2 < 1e6:
        return f"{zahl(mm2 / 100, 0)} cm²"
    return f"{zahl(mm2 / 1e6, 1)} m²"


ANIM_CSS = """<style>
 html,body{margin:0;font-family:sans-serif;overflow:hidden}
 .bar{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 8px 0;align-items:center;font-size:13px}
 .bar button{border:1px solid #ced4da;background:#fff;border-radius:6px;padding:5px 10px;cursor:pointer;font-size:13px}
 .bar button:hover{background:#f1f3f5}
 .bar button.on{background:#ffd43b;border-color:#f59f00;font-weight:bold}
 canvas{width:100%;display:block;border-radius:10px;border:1px solid #e9ecef}
</style>"""


def _js(name):
    return (Path(__file__).parent.parent / "anim" / name).read_text(encoding="utf-8")


def netzweg_animation():
    L = dict(locale="de-DE" if de() else "en-US", pause="Pause",
             frueher=t("Früher: Kraftwerk → Haus", "Past: power plant → house"),
             mittag=t("☀️ Heute mittags", "☀️ Today at noon"), abend=t("🌙 Heute abends", "🌙 Today in the evening"),
             gen=t("Generator", "Generator"), hoes=t("Höchstspannung", "Extra-high voltage"), hs=t("Hochspannung", "High voltage"),
             ms=t("Mittelspannung", "Medium voltage"), ns=t("Niederspannung", "Low voltage"),
             trafo1=t("Maschinentrafo", "Step-up transformer"), uw=t("Umspannwerk", "Substation"),
             ons=t("Ortsnetzstation", "Local substation"), kw=t("Kraftwerk", "Power plant"), haus=t("Verbraucher", "Consumers"),
             strom1mw=t("Für 1 MW fließen", "For 1 MW the current is"), vorw=t("→ Richtung Verbraucher", "→ towards the consumers"),
             genzeile=t("Generator dreht mit 3000 U/min = 50 Hz", "Generator turns at 3000 rpm = 50 Hz"),
             offen=t("offen", "open"), offshore=t("Offshore-Wind", "Offshore wind"), wind=t("Windpark", "Wind farm"),
             kwan=t("Gaskraftwerk", "Gas plant"), kwaus=t("Gaskraftwerk (aus)", "Gas plant (off)"),
             nachbar=t("Ausland", "Abroad"), export=t("Export", "export"), import_=t("Import", "import"),
             industrie=t("Industrie", "Industry"), pvpark=t("PV-Park", "PV park"), batterie=t("Großbatterie", "Large battery"),
             laedt=t("lädt", "charging"), entlaedt=t("entlädt", "discharging"),
             txtmittag1=t("Mittags: Erzeugung überall im Netz", "Noon: generation everywhere in the grid"),
             txtmittag2=t("Strom fließt auch von unten nach oben und ins Ausland.", "Power also flows upwards and abroad."),
             txtabend1=t("Abends: Wind, Gas, Batterie, Import", "Evening: wind, gas, battery, imports"),
             txtabend2=t("Wärmepumpen und E-Autos brauchen viel Strom.", "Heat pumps and EVs need a lot of power."),
             nsk="0,4 kV" if de() else "0.4 kV", rueckkurz=t("Rückspeisung", "reverse flow"))
    L["import"] = L.pop("import_")
    components.html(ANIM_CSS + '<div id="nbar" class="bar"></div><canvas id="nv" style="height:380px"></canvas>'
                    "<script>const W = " + json.dumps(dict(L=L)) + ";\n" + _js("netzweg.js") + "</script>", height=380 + 60)
    st.caption(t("Früher floss der Strom wie in einer Einbahnstraße von oben nach unten. Heute ist das Netz ein Geflecht: "
                 "Wind, PV und Batterien speisen auf allen Ebenen ein, die Richtung wechselt über den Tag.",
                 "Power used to flow like on a one-way street from top to bottom. Today the grid is a web: wind, PV and "
                 "batteries feed in at every level, and the direction changes over the day."))


def frequenz_animation(dp, sync, fcr, ffr):
    szen = {}
    for name, vorz in (("aus", 1), ("last", -1)):
        tt, f, aufz, _ = N.frequenz(vorz * dp, sync / 100, fcr, ffr)
        idx = np.unique(np.concatenate([np.arange(0, 1500, 5), np.arange(1500, len(tt), 50), [len(tt) - 1]]))
        r = lambda a: [round(float(v), 4) for v in np.asarray(a)[idx]]
        szen[name] = dict(t=r(tt), f=r(f), **{k: r(aufz[k]) for k in ("traeg", "last", "fcr", "ffr", "afrr", "abwurf")})
    L = dict(locale="de-DE" if de() else "en-US", pause="Pause", reset=t("Zurück auf 50 Hz", "Back to 50 Hz"),
             ausfall=t(f"Kraftwerk fällt aus ({zahl(dp, 1)} GW)", f"Power plant trips ({zahl(dp, 1)} GW)"),
             lastweg=t(f"Großverbraucher fällt weg ({zahl(dp, 1)} GW)", f"Large load disconnects ({zahl(dp, 1)} GW)"),
             erzeugung=t("Erzeugung", "Generation"), verbrauch=t("Verbrauch", "Consumption"),
             erzeugung_basis=t("Kraftwerke, Wind, PV", "plants, wind, PV"), verbrauch_basis=t("Haushalte, Industrie", "homes, industry"),
             chip_ausfall=t("Ausfall", "trip"), chip_lastweg=t("Last weg", "load gone"),
             fcr=t("Primär", "primary"), ffr=t("Batterie", "battery"), afrr=t("Sekundär", "secondary"),
             lastreg=t("Selbstregelung", "self-regulation"), abwurf=t("Lastabwurf", "load shedding"),
             gleich=t("⚖️ Gleichgewicht → 50 Hz", "⚖️ In balance → 50 Hz"), mangel=t("Es fehlen {x} GW → Frequenz sinkt", "{x} GW missing → frequency falls"),
             ueberschuss=t("{x} GW zu viel → Frequenz steigt", "{x} GW too much → frequency rises"),
             masse=t("Rotierende Masse", "Rotating mass"),
             energie_raus=t("Masse gibt Drehenergie ab", "mass releases kinetic energy"),
             energie_rein=t("Masse nimmt Energie auf", "mass absorbs energy"),
             bremst=t("⬇ wird langsamer", "⬇ slows down"), beschl=t("⬆ wird schneller", "⬆ speeds up"),
             konstant=t("dreht gleichmäßig", "turns steadily"), upm=t("U/min", "rpm"),
             ueberhoeht=t("Drehzahländerung 40-fach überhöht gezeigt", "speed change shown 40× exaggerated"),
             normal=t("Normalbetrieb", "normal operation"), zeitraffer=t("Zeitraffer", "time-lapse"),
             netzfrequenz=t("Netzfrequenz", "Grid frequency"),
             st0=t("Erzeugung = Verbrauch → Gleichgewicht, alle Generatoren drehen mit 50 Hz. Drück oben auf ⚡ oder 🔌!",
                   "Generation = consumption → balance, all generators turn at 50 Hz. Press ⚡ or 🔌 above!"),
             st1a=t("Ungleichgewicht! Die fehlende Leistung kommt sofort aus der Drehenergie – die Rotoren bremsen ab.",
                    "Imbalance! The missing power comes instantly from kinetic energy – the rotors slow down."),
             st1l=t("Ungleichgewicht! Die überschüssige Leistung geht in die Drehenergie – die Rotoren beschleunigen.",
                    "Imbalance! The surplus power goes into kinetic energy – the rotors speed up."),
             st2=t("Primärregelung: Kraftwerke und Batterien messen die Frequenz und regeln innerhalb von 30 s nach.",
                   "Primary control: plants and batteries measure the frequency and respond within 30 s."),
             st3=t("Sekundärregelung: Der Netzbetreiber holt die Frequenz zurück auf 50 Hz.",
                   "Secondary control: the grid operator brings the frequency back to 50 Hz."),
             st4=t("Wieder im Gleichgewicht bei 50 Hz – die Primärregelung ist frei für den nächsten Fall.",
                   "Back in balance at 50 Hz – primary control is free for the next event."))
    cfg = dict(szen=szen, dp=dp, basis=300.0, ekin=5 * sync / 100 * 300, L=L)
    components.html(ANIM_CSS + '<div id="fbar" class="bar"></div><canvas id="fv" style="height:380px"></canvas>'
                    "<script>const F = " + json.dumps(cfg) + ";\n" + _js("frequenz.js") + "</script>", height=380 + 90)


def wechsel_animation():
    L = dict(dc=t("🔋 Gleichstrom", "🔋 Direct current"), ac=t("〰️ Wechselstrom", "〰️ Alternating current"),
             tdc=t("🔋 Trafo mit Gleichstrom", "🔋 Transformer with DC"), tac=t("〰️ Trafo mit Wechselstrom", "〰️ Transformer with AC"),
             fliessen=t("Ladungen fließen stetig im Kreis", "charges flow steadily round the loop"),
             pendeln=t("Ladungen pendeln hin und her", "charges swing back and forth"),
             info_dc=t("Batterie, PV-Modul, HGÜ: Strom immer in eine Richtung, Lampe leuchtet gleichmäßig.",
                       "Battery, PV module, HVDC: current always in one direction, lamp lights steadily."),
             info_ac=t("Steckdose: 50-mal pro Sekunde Richtungswechsel (hier 100× verlangsamt) – die Lampe leuchtet trotzdem.",
                       "Socket: changes direction 50 times per second (here 100× slower) – the lamp still lights."),
             magnet=t("Magnetfeld im Eisenkern", "magnetic field in the iron core"),
             primaer=t("Primärseite (viele Windungen)", "primary (many turns)"), sekundaer=t("Sekundärseite", "secondary"),
             trafo_ok=t("Wechselndes Magnetfeld → Spannung auf der anderen Seite ✓", "Changing field → voltage on the other side ✓"),
             trafo_nichts=t("Konstantes Magnetfeld → auf der anderen Seite kommt nichts an ✗", "Constant field → nothing arrives on the other side ✗"),
             oszi=t("Oszilloskop: Spannung über der Zeit", "Oscilloscope: voltage over time"),
             u1=t("Quelle", "source"), u2=t("Sekundärseite", "secondary"), zeit=t("Zeit →", "time →"))
    components.html(ANIM_CSS + '<div id="sbar" class="bar"></div><canvas id="sv" style="height:320px"></canvas>'
                    "<script>const S = " + json.dumps(dict(L=L)) + ";\n" + _js("wechsel.js") + "</script>", height=320 + 60)


st.title(t("⚡ Stromnetz", "⚡ Power grid"))
st.caption(t("Vom Ohmschen Gesetz über den Straßenzug bis zum europäischen Verbundnetz. Alle Zahlen sind gerundete Lehrwerte.",
             "From Ohm's law via the street to the European interconnected grid. All numbers are rounded teaching values."))
st.markdown(t("**Vom Kraftwerk zum Verbraucher**", "**From the power plant to the consumer**"))
netzweg_animation()

tabs = st.tabs([t("🔌 E-Technik-Grundlagen", "🔌 Electrical basics"), t("🏘️ Verteilnetz", "🏘️ Distribution grid"),
                t("🗼 Übertragungsnetz", "🗼 Transmission grid"), t("〰️ 50 Hz & Regelleistung", "〰️ 50 Hz & balancing")])

# ================================================================================================ E-Technik
with tabs[0]:
    st.subheader(t("Strom von A nach B", "Power from A to B"))
    k = st.columns(3)
    k[0].info(t("**Spannung U** (Volt)\n\nDer „Druck“, der die Ladungen antreibt – wie der Wasserdruck in einem Rohr.",
                "**Voltage U** (volt)\n\nThe “pressure” that drives the charges – like water pressure in a pipe."))
    k[1].info(t("**Strom I** (Ampere)\n\nWie viel Ladung pro Sekunde fließt – wie die Wassermenge pro Sekunde.",
                "**Current I** (ampere)\n\nHow much charge flows per second – like the amount of water per second."))
    k[2].info(t("**Widerstand R** (Ohm)\n\nWas den Strom bremst – wie ein enges Rohr.\n\n**U = R · I**  ·  **P = U · I**",
                "**Resistance R** (ohm)\n\nWhat slows the current – like a narrow pipe.\n\n**U = R · I**  ·  **P = U · I**"))
    st.markdown(t("**Gleichstrom:** Die Ladungen fließen immer in dieselbe Richtung – wie bei Batterie und PV-Modul. "
                  "Die Leitung ist selbst ein Widerstand: An ihr **fällt Spannung ab** und sie **wird warm**.",
                  "**Direct current:** charges always flow in the same direction – as with a battery or PV module. "
                  "The cable itself is a resistance: **voltage drops** across it and it **heats up**."))
    c1, c2 = st.columns([1, 2.6])
    with c1:
        u_ab = st.select_slider(t("Spannung der Quelle (V)", "Source voltage (V)"), [12, 24, 48, 230, 400, 1000], value=12,
                                key="sn_ab_u")
        p_ab = st.select_slider(t("Verbraucher (W)", "Load (W)"), [10, 50, 100, 500, 1000, 2000, 5000], value=500, key="sn_ab_p")
        l_ab = st.slider(t("Kabellänge (m, einfach)", "Cable length (m, one way)"), 1, 200, 10, key="sn_ab_l")
        a_ab = st.select_slider(t("Querschnitt Kupfer (mm²)", "Copper cross-section (mm²)"), [0.75, 1.5, 2.5, 6, 16, 50],
                                value=2.5, key="sn_ab_a")
        st.caption(t("Der Verbraucher ist für die Spannung der Quelle gebaut (z. B. 500-W-Heizung).",
                     "The load is built for the source voltage (e.g. a 500 W heater)."))
    e_ab = N.stromkreis(u_ab, p_ab, l_ab, a_ab)
    with c2:
        zeige(N.stromkreis_svg(e_ab, u_ab, zahl))
    m = st.columns(4)
    m[0].metric(t("Strom I", "Current I"), f"{zahl(e_ab['i'], 1)} A")
    m[1].metric(t("Spannung am Verbraucher", "Voltage at the load"), f"{zahl(e_ab['u_last'], 1)} V",
                f"{zahl((e_ab['u_last'] / u_ab - 1) * 100, 1)} %")
    m[2].metric(t("Verlust in der Leitung", "Loss in the cable"), f"{zahl(e_ab['p_verl'], 0)} W",
                f"{zahl(e_ab['p_verl'] / (e_ab['p_verl'] + e_ab['p_last']) * 100, 1)} %", delta_color="inverse")
    m[3].metric(t("Verbraucher bekommt", "Load receives"), f"{zahl(e_ab['p_last'], 0)} W",
                f"{zahl((e_ab['p_last'] / p_ab - 1) * 100, 0)} %")
    st.success(t("💡 Probier 12 V und dann 230 V: Für dieselbe Leistung braucht man bei höherer Spannung viel weniger Strom – "
                 "und der Verlust sinkt mit dem **Quadrat** des Stroms (P_V = R · I²).",
                 "💡 Try 12 V and then 230 V: for the same power, a higher voltage needs much less current – "
                 "and the loss falls with the **square** of the current (P_L = R · I²)."))

    st.divider()
    st.subheader(t("Vom Gleichstrom zum Wechselstrom", "From direct to alternating current"))
    st.markdown(t("Bei **Gleichstrom** fließen die Ladungen immer in eine Richtung. Bei **Wechselstrom** pendeln sie nur hin und "
                  "her – **50-mal pro Sekunde**. Energie kommt trotzdem an: Die Lampe leuchtet in beiden Richtungen. "
                  "Der große Vorteil zeigt sich am **Transformator**: Nur ein *wechselndes* Magnetfeld erzeugt auf der anderen "
                  "Seite eine Spannung. So lässt sich Wechselstrom einfach hoch- und heruntertransformieren.",
                  "With **direct current** the charges always flow in one direction. With **alternating current** they only "
                  "swing back and forth – **50 times per second**. Energy still arrives: the lamp lights in both directions. "
                  "The big advantage shows at the **transformer**: only a *changing* magnetic field induces a voltage on the "
                  "other side. That is why AC is easy to step up and down."))
    wechsel_animation()
    st.markdown(t("#### Wirk- und Blindleistung", "#### Active and reactive power"))
    st.caption(t("Bei Motoren und Kabeln laufen Strom und Spannung nicht im Takt – dann pendelt ein Teil der Energie nur hin und her.",
                 "With motors and cables, current and voltage are out of step – then part of the energy only swings back and forth."))
    c1, c2, c3 = st.columns([1, 2.2, 1.3])
    with c1:
        phi = st.slider(t("Phasenverschiebung φ (°)", "Phase shift φ (°)"), -90, 90, 30, 5, key="sn_phi")
        if phi == 0:
            st.success(t("**Ohmsch** – Heizstab, Wasserkocher", "**Resistive** – heater, kettle"))
        elif phi > 0:
            st.warning(t("**Induktiv** – Motor, Transformator: der Strom eilt nach", "**Inductive** – motor, transformer: current lags"))
        else:
            st.info(t("**Kapazitiv** – Kabel, Kondensator: der Strom eilt vor", "**Capacitive** – cable, capacitor: current leads"))
        st.caption(t("230 V, 10 A effektiv, 50 Hz", "230 V, 10 A rms, 50 Hz"))
    tt = np.linspace(0, 40, 400)
    w = 2 * np.pi * 50 / 1000
    u = 230 * np.sqrt(2) * np.sin(w * tt)
    i_ = 10 * np.sqrt(2) * np.sin(w * tt - np.radians(phi))
    p = u * i_ / 1000
    pm = 2.3 * np.cos(np.radians(phi))
    q = 2.3 * np.sin(np.radians(phi))
    fig = make_subplots(2, 1, shared_xaxes=True, vertical_spacing=0.08, specs=[[{"secondary_y": True}], [{}]])
    fig.add_scatter(x=tt, y=u, name=t("Spannung u (V)", "Voltage u (V)"), line=dict(color=BLAU, width=2.5), row=1, col=1)
    fig.add_scatter(x=tt, y=i_, name=t("Strom i (A)", "Current i (A)"), line=dict(color=ORANGE, width=2.5), row=1, col=1,
                    secondary_y=True)
    fig.add_scatter(x=tt, y=np.maximum(p, 0), fill="tozeroy", line=dict(width=0), fillcolor="rgba(39,174,96,.45)",
                    name=t("zum Verbraucher", "to the load"), row=2, col=1)
    fig.add_scatter(x=tt, y=np.minimum(p, 0), fill="tozeroy", line=dict(width=0), fillcolor="rgba(192,57,43,.45)",
                    name=t("zurück ins Netz", "back to the grid"), row=2, col=1)
    fig.add_scatter(x=tt, y=p, line=dict(color="#2c3e50", width=1.5), name=t("Leistung p = u·i (kW)", "Power p = u·i (kW)"),
                    row=2, col=1)
    fig.add_hline(y=pm, line=dict(color=GRUEN, dash="dash"), row=2, col=1,
                  annotation_text=t(f"Mittelwert = Wirkleistung {zahl(pm, 2)} kW", f"mean = active power {zahl(pm, 2)} kW"),
                  annotation_position="top right", annotation_bgcolor="rgba(255,255,255,.85)")
    fig.update_yaxes(range=[-340, 340], title_text="V", row=1, col=1)
    fig.update_yaxes(range=[-15, 15], title_text="A", secondary_y=True, row=1, col=1)
    fig.update_yaxes(range=[-2.5, 6], title_text="kW", row=2, col=1)
    fig.update_xaxes(title_text="ms", row=2, col=1)
    with c2:
        st.plotly_chart(layout(fig, 400), use_container_width=True)
    with c3:
        fd = go.Figure()
        fd.add_scatter(x=[0, pm], y=[0, 0], mode="lines", line=dict(color=GRUEN, width=6), name="P")
        fd.add_scatter(x=[pm, pm], y=[0, q], mode="lines", line=dict(color=ROT, width=6), name="Q")
        fd.add_scatter(x=[0, pm], y=[0, q], mode="lines", line=dict(color="#2c3e50", width=3, dash="dot"), name="S")
        fd.add_annotation(x=pm / 2, y=0, text=f"P = {zahl(pm, 2)} kW", showarrow=False, yshift=-14, font=dict(color=GRUEN))
        fd.add_annotation(x=pm, y=q / 2, text=f"Q = {zahl(q, 2)} kvar", showarrow=False, xshift=8, xanchor="left",
                          font=dict(color=ROT))
        fd.add_annotation(x=pm / 2, y=q / 2, text="S = 2,3 kVA" if de() else "S = 2.3 kVA", showarrow=False,
                          yshift=14 if q >= 0 else -14, xshift=-30)
        fd.update_xaxes(range=[-0.6, 3.6], visible=False)
        fd.update_yaxes(range=[-2.5, 2.5], visible=False)
        st.plotly_chart(layout(fd, 300, showlegend=False, title=t("Leistungsdreieck", "Power triangle")),
                        use_container_width=True)
        st.metric("cos φ", zahl(np.cos(np.radians(phi)), 2))
    st.caption(t("Blindleistung Q pendelt nur hin und her (rote Flächen) – sie leistet keine Arbeit, belastet aber Leitungen "
                 "und Transformatoren. Das Netz ist für die Scheinleistung S ausgelegt.",
                 "Reactive power Q only oscillates back and forth (red areas) – it does no work but loads lines and "
                 "transformers. The grid is sized for the apparent power S."))

    st.divider()
    st.subheader(t("Warum Hochspannung? Strom über weite Strecken", "Why high voltage? Power over long distances"))
    st.markdown(t("Leistung **P = √3 · U · I** · Verluste im Leiter **P_V = 3 · I² · R**  \n"
                  "→ doppelte Spannung = halber Strom = **ein Viertel der Verluste**.",
                  "Power **P = √3 · U · I** · conductor losses **P_L = 3 · I² · R**  \n"
                  "→ double the voltage = half the current = **a quarter of the losses**."))
    c1, c2 = st.columns([1, 2.6])
    with c1:
        p_mw = st.select_slider(t("Leistung (MW)", "Power (MW)"), [0.01, 0.1, 1, 10, 100, 1000], value=100,
                                key="sn_p")
        l_km = st.slider(t("Entfernung (km)", "Distance (km)"), 1, 500, 100, key="sn_l")
        a_mm2 = st.select_slider(t("Querschnitt Aluminiumleiter (mm²)", "Aluminium conductor cross-section (mm²)"),
                                 [50, 150, 240, 500, 1000], value=500, key="sn_a")
        st.caption(t("Drehstrom, cos φ = 1, nur ohmsche Verluste.", "Three-phase, cos φ = 1, ohmic losses only."))
    strom, anteil, a_noetig = N.leitungsverluste(p_mw, l_km, a_mm2, N.SPANNUNGEN)
    namen = ["0,4 kV" if de() else "0.4 kV", "20 kV", "110 kV", "380 kV"]
    farben = [GRUEN, BLAU, ORANGE, ROT]
    fig = make_subplots(1, 2, subplot_titles=(t("Verluste mit deinem Leiter", "Losses with your conductor"),
                                              t("Querschnitt für 5 % Verlust", "Cross-section for 5 % loss")))
    txt = [(f"{zahl(v * 100, 1 if v < 0.1 else 0)} %" if v < 1 else t("> 100 %<br>unmöglich", "> 100 %<br>impossible"))
           for v in anteil]
    fig.add_bar(x=namen, y=np.minimum(anteil, 1) * 100, marker_color=farben, text=txt, textposition="outside",
                customdata=strom, hovertemplate="%{x}: I = %{customdata:,.0f} A<extra></extra>", row=1, col=1)
    fig.add_bar(x=namen, y=a_noetig, marker_color=farben, text=[flaeche(a) for a in a_noetig], textposition="outside",
                row=1, col=2)
    fig.update_yaxes(type="log", title_text=t("Verlust (%)", "Loss (%)"), range=[-3.3, 2.6], row=1, col=1)
    fig.update_yaxes(type="log", title_text="mm²", row=1, col=2,
                     range=[np.log10(max(a_noetig.min(), 1e-3)) - 0.5, np.log10(a_noetig.max()) + 0.9])
    with c2:
        st.plotly_chart(layout(fig, 360, showlegend=False), use_container_width=True)
    m = st.columns(4)
    for i in range(4):
        m[i].metric(t(f"Strom bei {namen[i]}", f"Current at {namen[i]}"), f"{zahl(strom[i])} A")
    st.info(t(f"Für {zahl(p_mw, 2 if p_mw < 1 else 0)} MW über {l_km} km bräuchte man bei 0,4 kV einen Aluminiumleiter mit "
              f"**{flaeche(a_noetig[0])}** Querschnitt – bei 380 kV reichen **{flaeche(a_noetig[3])}**. "
              "Deshalb wird Strom für weite Wege hochtransformiert.",
              f"For {zahl(p_mw, 2 if p_mw < 1 else 0)} MW over {l_km} km at 0.4 kV you would need an aluminium conductor of "
              f"**{flaeche(a_noetig[0])}** cross-section – at 380 kV **{flaeche(a_noetig[3])}** are enough. "
              "That is why power is stepped up for long distances."))

    st.divider()
    st.subheader(t("Drehstrom: drei Phasen, kein Rückleiter", "Three-phase: three phases, no return conductor"))
    c1, c2 = st.columns([1, 2.6])
    with c1:
        l1 = st.slider(t("Last an Phase L1 (%)", "Load on phase L1 (%)"), 0, 200, 100, 10, key="sn_l1")
        st.caption(t("L2 und L3 bleiben bei 100 %.", "L2 and L3 stay at 100 %."))
        tt3 = np.linspace(0, 40, 400)
        ph = [np.sin(w * tt3 - k * 2 * np.pi / 3) * (l1 / 100 if k == 0 else 1) * 10 * np.sqrt(2) for k in range(3)]
        i_n = ph[0] + ph[1] + ph[2]
        st.metric(t("Strom im Neutralleiter", "Neutral current"), f"{zahl(np.abs(i_n).max() / np.sqrt(2), 1)} A")
        st.markdown(t("Gleich belastet heben sich die drei Ströme auf → **3 statt 6 Leiter**. "
                      "Außerdem erzeugen sie ein **Drehfeld** für Motoren und Generatoren.",
                      "With equal loads the three currents cancel → **3 instead of 6 conductors**. "
                      "They also create a **rotating field** for motors and generators."))
    fig = go.Figure()
    for k, (n_, f_) in enumerate(zip(["L1", "L2", "L3"], ["#8e5a2b", "#2c3e50", GRAU])):
        fig.add_scatter(x=tt3, y=ph[k], name=n_, line=dict(color=f_, width=2.5))
    fig.add_scatter(x=tt3, y=i_n, name=t("Summe = Neutralleiter N", "sum = neutral N"), line=dict(color=BLAU, width=4))
    fig.update_yaxes(range=[-30, 30], title_text="A")
    fig.update_xaxes(title_text="ms")
    with c2:
        st.plotly_chart(layout(fig, 330), use_container_width=True)

# ================================================================================================ Verteilnetz
with tabs[1]:
    st.subheader(t("Spannungsabfall: Was am Ende der Leitung ankommt", "Voltage drop: what arrives at the end of the cable"))
    st.markdown(t("Jedes Kabel hat einen Widerstand. Fließt Strom, ändert sich die Spannung entlang der Leitung: "
                  "**ΔU ≈ (R · P + X · Q) / U**. **Bezug** → Spannung **sinkt**, **Einspeisung** → Spannung **steigt**. "
                  "Erlaubt sind am Hausanschluss **230 V ± 10 %**.",
                  "Every cable has a resistance. When current flows, the voltage changes along the line: "
                  "**ΔU ≈ (R · P + X · Q) / U**. **Consumption** → voltage **drops**, **feed-in** → voltage **rises**. "
                  "Allowed at the house connection: **230 V ± 10 %**."))
    c1, c2 = st.columns([1, 2.6])
    with c1:
        p_sa = st.slider(t("Leistung am Leitungsende (kW)", "Power at the end of the cable (kW)"), 0, 100, 60, 5, key="sn_sa_p")
        l_sa = st.slider(t("Kabellänge (m)", "Cable length (m)"), 50, 800, 600, 50, key="sn_sa_l")
        k_sa = st.radio(t("Kabel", "Cable"), list(N.KABEL), horizontal=True, key="sn_sa_k")
    r_sa = N.KABEL[k_sa][0]
    x_sa = np.linspace(0, l_sa, 60)
    du_sa = p_sa * 1e3 * r_sa * x_sa / 1000 / 400 / 400        # bezogen (pu) für 400 V Außenleiter
    fig = go.Figure()
    fig.add_hrect(y0=253, y1=262, fillcolor="rgba(192,57,43,.15)", line_width=0)
    fig.add_hrect(y0=198, y1=207, fillcolor="rgba(192,57,43,.15)", line_width=0)
    fig.add_hline(y=230, line=dict(color=GRAU, dash="dot"))
    fig.add_scatter(x=x_sa, y=230 * (1 + du_sa), name=t(f"☀️ PV speist {p_sa} kW ein", f"☀️ PV feeds in {p_sa} kW"),
                    line=dict(color=ORANGE, width=4))
    fig.add_scatter(x=x_sa, y=230 * (1 - du_sa), name=t(f"🔌 Verbraucher zieht {p_sa} kW", f"🔌 load draws {p_sa} kW"),
                    line=dict(color=BLAU, width=4))
    fig.add_annotation(x=l_sa, y=230 * (1 + du_sa[-1]), text=f"{zahl(230 * (1 + du_sa[-1]), 1)} V", showarrow=False,
                       xanchor="right", yshift=14, font=dict(color=ORANGE, size=14))
    fig.add_annotation(x=l_sa, y=230 * (1 - du_sa[-1]), text=f"{zahl(230 * (1 - du_sa[-1]), 1)} V", showarrow=False,
                       xanchor="right", yshift=-14, font=dict(color=BLAU, size=14))
    fig.update_xaxes(title_text=t("Entfernung vom Ortsnetztrafo (m)", "distance from the local transformer (m)"))
    fig.update_yaxes(title_text=t("Spannung (V)", "voltage (V)"), range=[198, 262])
    with c2:
        st.plotly_chart(layout(fig, 340), use_container_width=True)
    st.caption(t(f"Doppelte Länge oder doppelte Leistung → doppelte Spannungsänderung. Hier: ± {zahl(du_sa[-1] * 100, 1)} % am Ende.",
                 f"Double the length or double the power → double the voltage change. Here: ± {zahl(du_sa[-1] * 100, 1)} % at the end."))

    st.divider()
    st.subheader(t("Ein Straßenzug im Niederspannungsnetz", "A street in the low-voltage grid"))
    st.markdown(t("Mittags drückt die PV die Spannung **hoch**, abends ziehen Wärmepumpe und E-Auto sie **runter**. "
                  "Erlaubt sind **230 V ± 10 %**, und weder Kabel noch Trafo dürfen überlastet sein.",
                  "At noon PV pushes the voltage **up**, in the evening heat pumps and EVs pull it **down**. "
                  "Allowed is **230 V ± 10 %**, and neither cable nor transformer may be overloaded."))
    q = st.columns(4)
    with q[0]:
        st.markdown(t("**Straße**", "**Street**"))
        n_h = st.slider(t("Häuser am Strang", "Houses on the feeder"), 5, 40, 25, key="sn_n")
        laenge = st.slider(t("Länge des Strangs (m)", "Feeder length (m)"), 100, 1000, 600, 50, key="sn_len")
        kabel = st.radio(t("Kabel", "Cable"), list(N.KABEL), horizontal=True, key="sn_kabel")
    with q[1]:
        st.markdown(t("**Mittag: PV**", "**Noon: PV**"))
        pv_kwp = st.slider(t("PV je Haus (kWp)", "PV per house (kWp)"), 0, 30, 10, key="sn_pv")
        pv_ant = st.slider(t("Häuser mit PV (%)", "Houses with PV (%)"), 0, 100, 60, 10, key="sn_pva")
        begr = st.toggle(t("Einspeisung auf 60 % begrenzt", "Feed-in limited to 60 %"), key="sn_begr")
        blind = st.toggle(t("Wechselrichter ziehen Blindleistung (cos φ 0,9)", "Inverters absorb reactive power (cos φ 0.9)"),
                          key="sn_blind")
    with q[2]:
        st.markdown(t("**Abend: Last**", "**Evening: load**"))
        wp_ant = st.slider(t("Häuser mit Wärmepumpe (%)", "Houses with heat pump (%)"), 0, 100, 50, 10, key="sn_wp")
        wb_ant = st.slider(t("Häuser mit Wallbox (%)", "Houses with wallbox (%)"), 0, 100, 30, 10, key="sn_wb")
        p14a = st.toggle(t("§14a: Wallboxen gedimmt", "§14a: wallboxes dimmed"), key="sn_14a")
    with q[3]:
        st.markdown(t("**Netzbetreiber**", "**Grid operator**"))
        ront = st.toggle(t("Regelbarer Ortsnetztrafo (rONT)", "On-load tap changer (rONT)"), key="sn_ront")
        kva = st.select_slider(t("Trafo (kVA)", "Transformer (kVA)"), [250, 400, 630, 800], value=400, key="sn_kva")
        st.caption(t("Am Trafo hängen zwei gleiche Stränge.", "Two identical feeders hang on the transformer."))
    kw = dict(n=n_h, laenge_m=laenge, kabel=kabel, pv_kwp=pv_kwp, pv_anteil=pv_ant / 100, begrenzung=begr, blind=blind,
              wp_anteil=wp_ant / 100, wb_anteil=wb_ant / 100, p14a=p14a, ront=ront, trafo_kva=kva)
    e = N.strang(**kw)
    g1, g2 = st.columns([2.4, 1])
    fig = go.Figure()
    fig.add_hrect(y0=253, y1=262, fillcolor="rgba(192,57,43,.15)", line_width=0)
    fig.add_hrect(y0=198, y1=207, fillcolor="rgba(192,57,43,.15)", line_width=0)
    fig.add_hline(y=230, line=dict(color=GRAU, dash="dot"))
    fig.add_scatter(x=e["x"], y=e["u_mittag"], name=t("☀️ Mittag (PV speist ein)", "☀️ noon (PV feeds in)"),
                    mode="lines+markers", line=dict(color=ORANGE, width=3), marker=dict(size=5))
    fig.add_scatter(x=e["x"], y=e["u_abend"], name=t("🌙 Winterabend (WP + E-Auto)", "🌙 winter evening (HP + EV)"),
                    mode="lines+markers", line=dict(color=BLAU, width=3), marker=dict(size=5))
    fig.add_annotation(x=0, y=258, text=t("zu hoch (> 253 V)", "too high (> 253 V)"), showarrow=False, xanchor="left",
                       font=dict(color=ROT))
    fig.add_annotation(x=0, y=202, text=t("zu niedrig (< 207 V)", "too low (< 207 V)"), showarrow=False, xanchor="left",
                       font=dict(color=ROT))
    fig.update_xaxes(title_text=t("Entfernung vom Trafo (m) – jeder Punkt ein Haus", "distance from transformer (m) – each dot a house"))
    fig.update_yaxes(title_text=t("Spannung am Hausanschluss (V)", "voltage at the house (V)"), range=[198, 262])
    with g1:
        st.plotly_chart(layout(fig, 400), use_container_width=True)
    with g2:
        fb = go.Figure()
        for fall, name, farbe in [("mittag", t("Mittag", "noon"), ORANGE), ("abend", t("Abend", "evening"), BLAU)]:
            werte = [e["kabel_" + fall] * 100, e["trafo_" + fall] * 100]
            fb.add_bar(x=[t("Kabel", "cable"), "Trafo"], y=werte, name=name, marker_color=farbe,
                       text=[f"{v:.0f} %" for v in werte], textposition="outside")
        fb.add_hline(y=100, line=dict(color=ROT, dash="dash"))
        fb.update_yaxes(title_text=t("Auslastung (%)", "loading (%)"),
                        range=[0, max(130, max(e["kabel_mittag"], e["kabel_abend"], e["trafo_mittag"], e["trafo_abend"]) * 115)])
        st.plotly_chart(layout(fb, 400, barmode="group"), use_container_width=True)
    probleme = []
    for fall, wort in [("mittag", t("Mittag", "Noon")), ("abend", t("Abend", "Evening"))]:
        if e["u_" + fall].max() > 253:
            probleme.append(t(f"{wort}: Spannung zu hoch", f"{wort}: voltage too high"))
        if e["u_" + fall].min() < 207:
            probleme.append(t(f"{wort}: Spannung zu niedrig", f"{wort}: voltage too low"))
        if e["kabel_" + fall] > 1:
            probleme.append(t(f"{wort}: Kabel überlastet", f"{wort}: cable overloaded"))
        if e["trafo_" + fall] > 1:
            probleme.append(t(f"{wort}: Trafo überlastet", f"{wort}: transformer overloaded"))
    m = st.columns(4)
    m[0].metric(t("Höchste Spannung", "Highest voltage"), f"{zahl(e['u_mittag'].max(), 1)} V")
    m[1].metric(t("Niedrigste Spannung", "Lowest voltage"), f"{zahl(e['u_abend'].min(), 1)} V")
    m[2].metric(t("Max. PV je Haus", "Max. PV per house"), f"{zahl(N.aufnahme_pv(**kw), 1)} kWp")
    m[3].metric(t("Max. Anteil Wallboxen", "Max. wallbox share"), f"{N.aufnahme_wb(**kw)} %")
    if probleme:
        st.error("❌ " + " · ".join(probleme) + t(" → Netzausbau (dickeres Kabel, neuer Trafo) oder intelligente Lösungen "
                                                 "(rONT, Begrenzung, §14a).",
                                                 " → grid expansion (thicker cable, new transformer) or smart solutions "
                                                 "(rONT, curtailment, §14a)."))
    else:
        st.success(t("✅ Alles im grünen Bereich.", "✅ Everything within limits."))
    with st.expander(t("Was hilft wie?", "What helps how?")):
        st.markdown(t(
            "- **Dickeres Kabel**: kleinerer Widerstand → weniger Spannungsänderung, mehr Strom möglich. Teuer (Tiefbau!).\n"
            "- **rONT**: stellt die Spannung am Trafo mittags runter und abends hoch – nutzt das Spannungsband besser.\n"
            "- **60 %-Begrenzung**: kappt nur wenige Stunden Spitze, kostet kaum Energie.\n"
            "- **Blindleistung**: hilft im Niederspannungsnetz wenig – Kabel haben viel Widerstand R, aber wenig Reaktanz X. "
            "Im Mittel- und Hochspannungsnetz wirkt sie stärker.\n"
            "- **§14a EnWG**: steuerbare Verbraucher bekommen günstigere Netzentgelte, dürfen dafür kurzzeitig gedimmt werden.",
            "- **Thicker cable**: lower resistance → smaller voltage change, more current possible. Expensive (civil works!).\n"
            "- **rONT**: lowers the transformer voltage at noon and raises it in the evening – uses the voltage band better.\n"
            "- **60 % limit**: cuts only a few peak hours, costs hardly any energy.\n"
            "- **Reactive power**: helps little in the low-voltage grid – cables have high resistance R but little reactance X. "
            "In medium and high voltage it works better.\n"
            "- **§14a EnWG**: controllable loads get lower grid fees and may be dimmed briefly in return."))

    st.divider()
    st.subheader(t("Nicht alle kochen gleichzeitig: Gleichzeitigkeit", "Not everyone cooks at once: coincidence"))
    c1, c2 = st.columns([1, 2.6])
    with c1:
        dimm = st.toggle(t("§14a EnWG: Netzbetreiber darf WP & Wallbox auf 4,2 kW dimmen",
                           "§14a EnWG: DSO may dim heat pump & wallbox to 4.2 kW"), key="sn_dimm")
        st.caption(t("Spitzenleistung je Haus: Haushalt 12 kW, Wärmepumpe 3 kW, Wallbox 11 kW.",
                     "Peak per house: household 12 kW, heat pump 3 kW, wallbox 11 kW."))
    n = np.arange(1, 151)
    konf = [(t("nur Haushalt", "household only"), False, False, GRAU),
            (t("+ Wärmepumpe", "+ heat pump"), True, False, ORANGE),
            (t("+ Wärmepumpe + Wallbox", "+ heat pump + wallbox"), True, True, ROT)]
    fig = go.Figure()
    anzahl = []
    for name, wp, wb, farbe in konf:
        s = N.spitzenlast(n, wp, wb, dimm and wb)
        fig.add_scatter(x=n, y=s, name=name, line=dict(color=farbe, width=3))
        anzahl.append(int(n[s <= 380].max()) if (s <= 380).any() else 0)
    fig.add_scatter(x=n, y=n * 12, name=t("ohne Gleichzeitigkeit (alle 12 kW)", "no coincidence (all 12 kW)"),
                    line=dict(color=GRAU, dash="dot"))
    fig.add_hline(y=380, line=dict(color="#2c3e50", dash="dash"),
                  annotation_text=t("Ortsnetztrafo 400 kVA", "local transformer 400 kVA"), annotation_position="top left")
    fig.update_xaxes(title_text=t("Anzahl Häuser", "number of houses"))
    fig.update_yaxes(title_text=t("Spitzenlast gesamt (kW)", "total peak load (kW)"), range=[0, 800])
    with c2:
        st.plotly_chart(layout(fig, 360), use_container_width=True)
    with c1:
        for (name, *_), a in zip(konf, anzahl):
            st.metric(t(f"Häuser je Trafo – {name}", f"Houses per transformer – {name}"), a if a < 150 else "> 150")

    st.divider()
    st.subheader(t("Netzstruktur: Strahl, Ring, Masche", "Grid structure: radial, ring, meshed"))
    fehler = st.toggle(t("⚡ Kabelfehler einbauen", "⚡ Add a cable fault"), key="sn_fehler")
    k = st.columns(3)
    TOPO = [("strahl", t("Strahlennetz", "Radial grid"),
             t("Einfach und günstig – typisch im Niederspannungsnetz.", "Simple and cheap – typical for low voltage."),
             t("Alles hinter dem Fehler bleibt dunkel, bis repariert ist (Stunden).",
               "Everything behind the fault stays dark until it is repaired (hours).")),
            ("ring", t("Ringnetz (offen betrieben)", "Ring grid (operated open)"),
             t("Ring mit offener Trennstelle – typisch in der Mittelspannung.", "Ring with an open switch – typical for medium voltage."),
             t("Fehlerstück wird abgeschaltet, die Trennstelle geschlossen → nach Minuten wieder Strom.",
               "The faulty section is isolated, the open switch closed → power back after minutes.")),
            ("masche", t("Maschennetz", "Meshed grid"),
             t("Viele Wege und mehrere Einspeisungen – Städte, Hoch- und Höchstspannung.",
               "Many paths and several feeders – cities, high and extra-high voltage."),
             t("Der Strom nimmt einfach einen anderen Weg – niemand merkt etwas (n-1).",
               "Power simply takes another path – nobody notices (n-1)."))]
    for col, (art, titel, normal, bei_fehler) in zip(k, TOPO):
        with col:
            st.markdown(f"**{titel}**")
            zeige(N.topologie_svg(art, fehler))
            st.caption(bei_fehler if fehler else normal)

    st.divider()
    st.subheader(t("Vier Spannungsebenen", "Four voltage levels"))
    zeige(N.netzebenen_svg())
    st.caption(t("Früher floss Strom nur von oben nach unten. Heute speisen Wind und PV auf allen Ebenen ein – "
                 "der Strom fließt auch rückwärts.",
                 "Power used to flow only from top to bottom. Today wind and PV feed in at every level – "
                 "power also flows backwards."))

# ================================================================================================ Übertragungsnetz
with tabs[2]:
    m = st.columns(4)
    m[0].metric(t("Übertragungsnetzbetreiber", "Transmission system operators"), "4")
    m[0].caption("50Hertz · Amprion · TenneT · TransnetBW")
    m[1].metric(t("Stromkreislänge 380/220 kV", "Circuit length 380/220 kV"), t("≈ 37.000 km", "≈ 37,000 km"))
    m[2].metric(t("Frequenz", "Frequency"), "50,00 Hz" if de() else "50.00 Hz")
    m[2].caption(t("gleich in ganz Kontinentaleuropa", "the same across continental Europe"))
    m[3].metric(t("Menschen im Verbundnetz", "People in the synchronous area"), t("≈ 400 Mio.", "≈ 400 m"))

    st.divider()
    st.subheader(t("Von A nach B im Großen: Windstrom von Nord nach Süd", "A to B at large scale: wind power from north to south"))
    st.markdown(t("Das Übertragungsnetz bringt Strom über weite Strecken – etwa Windstrom von der Küste zu den Verbrauchern im Süden. "
                  "Jeder Stromkreis kann nur eine bestimmte Leistung tragen, sonst wird das Seil zu heiß. Ist die Leitung voll, "
                  "entsteht ein **Engpass**: Im Norden wird Wind **abgeregelt**, im Süden springt ein **Gaskraftwerk** ein "
                  "(**Redispatch**). Am Anfang und Ende jeder Leitung sitzt ein **Umspannwerk**: hochtransformieren für wenig "
                  "Verlust, runtertransformieren für die Verteilung.",
                  "The transmission grid carries power over long distances – e.g. wind power from the coast to consumers in "
                  "the south. Each circuit can only carry a certain power, otherwise the conductor gets too hot. When the "
                  "line is full there is a **bottleneck**: wind is **curtailed** in the north and a **gas plant** in the south "
                  "steps in (**redispatch**)."))
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        wind_n = st.slider(t("Wind im Norden (GW)", "Wind in the north (GW)"), 0.0, 12.0, 6.0, 0.5, key="sn_wn")
    with c2:
        last_s = st.slider(t("Verbrauch im Süden (GW)", "Consumption in the south (GW)"), 2.0, 12.0, 8.0, 0.5, key="sn_ls")
    with c3:
        kreise = st.slider(t("Parallele Stromkreise", "Parallel circuits"), 1, 4, 3, key="sn_kreise",
                           help=t(f"Je Stromkreis ca. {zahl(N.GW_JE_KREIS, 1)} GW", f"About {zahl(N.GW_JE_KREIS, 1)} GW per circuit"))
    with c4:
        st.write("")
        ausf_k = st.toggle(t("Ein Stromkreis fällt aus", "One circuit trips"), key="sn_ausk")
    e_t = N.transport(wind_n, last_s, kreise, ausf_k)
    namen_t = dict(abgeregelt=t(f"abgeregelt {zahl(e_t['redispatch'], 1)} GW", f"curtailed {zahl(e_t['redispatch'], 1)} GW"),
                   nord=t("Nord", "North"), nord2=t(f"Wind {zahl(wind_n, 1)} GW · Verbrauch {zahl(N.LAST_NORD, 0)} GW",
                                                    f"wind {zahl(wind_n, 1)} GW · load {zahl(N.LAST_NORD, 0)} GW"),
                   sued=t("Süd", "South"), sued2=t(f"Verbrauch {zahl(last_s, 1)} GW · Gas {zahl(e_t['gas'], 1)} GW",
                                                   f"load {zahl(last_s, 1)} GW · gas {zahl(e_t['gas'], 1)} GW"),
                   mitte=t("380-kV-Freileitung, einige hundert km", "380 kV overhead line, several hundred km"),
                   uw=t("Umspannwerk", "Substation"), hoch=t("33 → 380 kV hoch", "33 → 380 kV up"),
                   runter=t("380 → 110 kV runter", "380 → 110 kV down"), mv=t("33 kV", "33 kV"),
                   hv=t("110 kV → 20 kV → 0,4 kV", "110 kV → 20 kV → 0.4 kV"), gas=t("Gaskraftwerk", "Gas plant"))
    zeige(N.leitung_svg(e_t, kreise, ausf_k, zahl, namen_t))
    m = st.columns(4)
    m[0].metric(t("Möchte transportiert werden", "Wants to be transported"), f"{zahl(e_t['wunsch'], 1)} GW")
    m[1].metric(t("Leitung schafft", "Line can carry"), f"{zahl(e_t['kap'], 1)} GW")
    m[2].metric("Redispatch", f"{zahl(e_t['redispatch'], 1)} GW",
                help=t("Wind im Norden abregeln und Gas im Süden hochfahren – kostet Geld und CO₂.",
                       "Curtail wind in the north and ramp up gas in the south – costs money and CO₂."))
    m[3].metric(t("(n-1)-sicher?", "(n-1) secure?"), t("ja ✅", "yes ✅") if e_t["n1_ok"] else t("nein ❌", "no ❌"),
                help=t("Würde der Transport auch noch passen, wenn ein Stromkreis ausfällt?",
                       "Would the transport still fit if one circuit tripped?"))
    if e_t["redispatch"] > 0.05:
        st.warning(t("Engpass! Mehr Leitungen bauen – oder Strom dort verbrauchen bzw. speichern, wo er erzeugt wird "
                     "(z. B. Elektrolyseur im Norden).",
                     "Bottleneck! Build more lines – or use or store the power where it is generated "
                     "(e.g. an electrolyser in the north)."))

    st.divider()
    st.subheader(t("Drehstrom oder Gleichstrom (HGÜ)?", "AC or DC (HVDC)?"))
    c1, c2 = st.columns([1, 2.6])
    with c1:
        art = st.radio(t("Trasse", "Route"), ["frei", "kabel"], horizontal=True, key="sn_art",
                       format_func=lambda a: t("Freileitung", "overhead line") if a == "frei" else t("Erdkabel", "underground cable"))
        dist = st.slider(t("Entfernung (km)", "Distance (km)"), 10, 1500, 700, 10, key="sn_dist")
        st.markdown(t("HGÜ braucht teure **Konverter** an beiden Enden, ist aber je km billiger und verlustärmer. "
                      "Wechselstrom-Kabel laden sich ständig um (Kapazität) – ab ca. 100 km lohnt sich das nicht mehr.",
                      "HVDC needs expensive **converters** at both ends but is cheaper per km and has lower losses. "
                      "AC cables constantly recharge (capacitance) – beyond about 100 km this no longer pays."))
    x = np.arange(0, 1501, 10)
    ac, dc = N.kosten_trasse(x, art)
    vac, vdc = N.verluste_trasse(x, art)
    gleich = x[np.argmax(ac >= dc)] if (ac >= dc).any() else None
    fig = make_subplots(1, 2, subplot_titles=(t("Kosten für 2 GW (Mio €)", "Cost for 2 GW (million €)"),
                                              t("Verluste bei Volllast (%)", "Losses at full load (%)")))
    for (y1, y2), name, farbe in [((ac, vac), t("Drehstrom (AC)", "AC"), BLAU), ((dc, vdc), t("Gleichstrom (HGÜ)", "DC (HVDC)"), LILA)]:
        fig.add_scatter(x=x, y=y1, name=name, line=dict(color=farbe, width=3), row=1, col=1)
        fig.add_scatter(x=x, y=y2, name=name, line=dict(color=farbe, width=3), showlegend=False, row=1, col=2)
    for col in (1, 2):
        fig.add_vline(x=dist, line=dict(color=GRAU, dash="dot"), row=1, col=col)
    if gleich is not None:
        fig.add_vline(x=gleich, line=dict(color="#2c3e50", dash="dash"), row=1, col=1,
                      annotation_text=t(f"Gleichstand ≈ {gleich} km", f"break-even ≈ {gleich} km"), annotation_position="bottom right")
    fig.update_yaxes(range=[0, min(ac.max(), 6000) * 1.05], row=1, col=1)
    fig.update_yaxes(range=[0, 15], row=1, col=2)
    fig.update_xaxes(title_text="km")
    with c2:
        st.plotly_chart(layout(fig, 360), use_container_width=True)
    a_d, d_d = N.kosten_trasse(dist, art)
    va, vd = N.verluste_trasse(dist, art)
    m = st.columns(4)
    m[0].metric(t("Kosten AC", "Cost AC"), f"{zahl(a_d)} Mio €" if de() else f"€{zahl(a_d)} m")
    m[1].metric(t("Kosten HGÜ", "Cost HVDC"), f"{zahl(d_d)} Mio €" if de() else f"€{zahl(d_d)} m")
    m[2].metric(t("Verluste AC", "Losses AC"), f"{zahl(va, 1)} %")
    m[3].metric(t("Verluste HGÜ", "Losses HVDC"), f"{zahl(vd, 1)} %")
    st.info(t("**Beispiele:** SuedLink (≈ 700 km, 4 GW, 525 kV, Erdkabel) bringt Windstrom aus Schleswig-Holstein nach "
              "Bayern und Baden-Württemberg. Offshore-Windparks weit vor der Küste werden fast immer per HGÜ angeschlossen.",
              "**Examples:** SuedLink (≈ 700 km, 4 GW, 525 kV, underground cable) brings wind power from Schleswig-Holstein "
              "to Bavaria and Baden-Württemberg. Offshore wind farms far from the coast are almost always connected via HVDC."))

# ================================================================================================ 50 Hz & Regelleistung
with tabs[3]:
    st.subheader(t("50 Hz: eine Waage, die nie kippen darf", "50 Hz: a balance that must never tip"))
    st.markdown(t("Erzeugung und Verbrauch müssen sich **in jeder Sekunde** die Waage halten. Dazwischen sitzt ein Puffer: die "
                  "**rotierende Masse** aller Generatoren und Turbinen – tausende Tonnen Stahl, die im Takt des Netzes drehen. "
                  "Fehlt Leistung, holt sich das Netz die Energie aus dieser Masse: Sie **wird langsamer**, die **Frequenz sinkt**. "
                  "Ist zu viel da, **wird sie schneller**. Dann greift die **Regelleistung** ein und holt die Frequenz zurück.",
                  "Generation and consumption must balance **every second**. In between sits a buffer: the **rotating mass** "
                  "of all generators and turbines – thousands of tonnes of steel turning in step with the grid. If power is "
                  "missing, the grid takes the energy from this mass: it **slows down**, the **frequency drops**. If there is "
                  "too much, it **speeds up**. Then **balancing power** steps in and brings the frequency back."))
    c1, c2 = st.columns([1, 3])
    with c1:
        ausfall = st.slider(t("Kraftwerksausfall (GW)", "Power plant trip (GW)"), 0.5, 10.0, 3.0, 0.5, key="sn_ausf",
                            help=t("3 GW = Auslegungsstörfall in Kontinentaleuropa", "3 GW = reference incident in continental Europe"))
        sync = st.slider(t("Anteil Synchronmaschinen (Schwungmasse) %", "Share of synchronous machines (inertia) %"),
                         10, 100, 70, 5, key="sn_sync",
                         help=t("Wind, PV und Batterien speisen über Wechselrichter ein und haben keine Schwungmasse.",
                                "Wind, PV and batteries feed in via inverters and have no inertia."))
        ffr = st.slider(t("Schnelle Batterieregelung (GW)", "Fast battery response (GW)"), 0.0, 5.0, 0.0, 0.5, key="sn_ffr")
        fcr = st.toggle(t("Primärregelung aktiv", "Primary control active"), True, key="sn_fcr")
        st.caption(t("Die Regler gelten für Animation und Diagramme. In der Animation: Knopf drücken und zuschauen.",
                     "The sliders apply to the animation and the charts. In the animation: press a button and watch."))
    tt, f, aufz, abwurf_t = N.frequenz(ausfall, sync / 100, fcr, ffr)
    with c2:
        frequenz_animation(ausfall, sync, fcr, ffr)

    st.divider()
    st.subheader(t("Trägheit: Energie in den rotierenden Massen", "Inertia: energy in the rotating masses"))
    e_kin = 5 * sync / 100 * 300          # GW·s, H = 5 s, 300 GW Last
    rocof = ausfall * 50 / (2 * e_kin)
    t49 = (1 - (49 / 50) ** 2) * e_kin / ausfall
    c1, c2 = st.columns([1, 2.4])
    with c1:
        st.markdown(t("**E = ½ · J · ω²** – ein 1-GW-Turbosatz (ca. 300 t Rotor) speichert bei 3000 U/min rund **5 GJ**: "
                      "genug, um 1 GW für **5 s** zu liefern (Trägheitskonstante H ≈ 5 s).",
                      "**E = ½ · J · ω²** – a 1 GW turbine set (approx. 300 t rotor) stores about **5 GJ** at 3000 rpm: "
                      "enough to supply 1 GW for **5 s** (inertia constant H ≈ 5 s)."))
        st.metric(t("Schwungmasse im Netz", "Inertia in the grid"), f"{zahl(e_kin)} GW·s",
                  help=t("H · S: 5 s × Anteil Synchronmaschinen × 300 GW Last", "H · S: 5 s × synchronous share × 300 GW load"))
        st.metric(t("Frequenzabfall zu Beginn", "Initial rate of change"), f"{zahl(rocof, 2)} Hz/s")
        st.metric(t("Ohne Regelung bei 49 Hz nach", "Without control at 49 Hz after"), f"{zahl(t49, 1)} s",
                  help=t("Von 50 auf 49 Hz geben die Rotoren 4 % ihrer Energie ab.", "From 50 to 49 Hz the rotors release 4 % of their energy."))
    ant = np.arange(10, 101)
    e_a = 5 * ant / 100 * 300
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_scatter(x=ant, y=ausfall * 50 / (2 * e_a), name=t("Frequenzabfall zu Beginn (Hz/s)", "initial rate of change (Hz/s)"),
                    line=dict(color=ROT, width=3))
    fig.add_scatter(x=ant, y=(1 - (49 / 50) ** 2) * e_a / ausfall, name=t("Zeit bis 49 Hz ohne Regelung (s)", "time to 49 Hz without control (s)"),
                    line=dict(color=BLAU, width=3), secondary_y=True)
    fig.add_vline(x=sync, line=dict(color=GRAU, dash="dot"))
    fig.update_xaxes(title_text=t("Anteil Synchronmaschinen (%)", "share of synchronous machines (%)"), autorange="reversed")
    fig.update_yaxes(title_text="Hz/s", rangemode="tozero")
    fig.update_yaxes(title_text="s", secondary_y=True, rangemode="tozero")
    with c2:
        st.plotly_chart(layout(fig, 340, title=t(f"Mehr Wind & PV → weniger Schwungmasse (Ausfall {zahl(ausfall, 1)} GW)",
                                                 f"More wind & PV → less inertia ({zahl(ausfall, 1)} GW trip)")),
                        use_container_width=True)

    st.divider()
    st.subheader(t("Regelleistung: drei Stufen nacheinander", "Balancing reserves: three stages in sequence"))
    k = st.columns(3)
    k[0].warning(t("**Primärregelung (FCR)**\n\n⏱ voll nach **30 s**\n\n🇪🇺 3 GW in Kontinentaleuropa, ca. 0,6 GW aus Deutschland\n\n"
                   "Jedes beteiligte Kraftwerk / jede Batterie misst die Frequenz selbst und regelt proportional nach.",
                   "**Primary control (FCR)**\n\n⏱ fully active after **30 s**\n\n🇪🇺 3 GW in continental Europe, approx. 0.6 GW from Germany\n\n"
                   "Every participating plant / battery measures the frequency itself and responds proportionally."))
    k[1].info(t("**Sekundärregelung (aFRR)**\n\n⏱ voll nach **5 min**\n\n🇩🇪 ca. ± 2 GW\n\n"
                "Der Übertragungsnetzbetreiber gleicht seine Regelzone automatisch aus und bringt die Frequenz auf 50 Hz zurück.",
                "**Secondary control (aFRR)**\n\n⏱ fully active after **5 min**\n\n🇩🇪 approx. ± 2 GW\n\n"
                "The TSO automatically balances its control area and restores 50 Hz."))
    k[2].success(t("**Minutenreserve (mFRR)**\n\n⏱ voll nach **12,5 min**\n\n🇩🇪 ca. ± 1 GW\n\n"
                   "Löst die Sekundärregelung ab, damit sie für den nächsten Fall wieder frei ist. Danach: Bilanzkreise.",
                   "**Tertiary reserve (mFRR)**\n\n⏱ fully active after **12.5 min**\n\n🇩🇪 approx. ± 1 GW\n\n"
                   "Relieves secondary control so it is free for the next event. After that: balancing groups."))
    st.caption(t("Regelleistung wird in Auktionen beschafft (regelleistung.net). Zahlen gerundet.",
                 "Balancing reserves are procured in auctions (regelleistung.net). Numbers rounded."))
    fig = make_subplots(2, 1, shared_xaxes=True, vertical_spacing=0.07, row_heights=[0.5, 0.5])
    fig.add_hrect(y0=48.5, y1=49.0, fillcolor="rgba(192,57,43,.15)", line_width=0, row=1, col=1)
    fig.add_hline(y=49.8, line=dict(color=ORANGE, dash="dot"), row=1, col=1,
                  annotation_text=t("49,8 Hz: Primärregelung voll aktiv", "49.8 Hz: primary control fully active"),
                  annotation_position="bottom right")
    fig.add_hline(y=49.0, line=dict(color=ROT, dash="dash"), row=1, col=1,
                  annotation_text=t("49,0 Hz: Lastabwurf beginnt", "49.0 Hz: load shedding starts"),
                  annotation_position="bottom right")
    fig.add_scatter(x=tt, y=f, name=t("Frequenz", "frequency"), line=dict(color="#2c3e50", width=3), row=1, col=1)
    teile = [("traeg", t("Schwungmasse", "inertia"), "#95a5a6"), ("last", t("Last-Selbstregelung", "load self-regulation"), "#d5dbdb"),
             ("ffr", t("Batterie (schnell)", "battery (fast)"), LILA), ("fcr", t("Primärregelung", "primary control"), ORANGE),
             ("afrr", t("Sekundärregelung", "secondary control"), BLAU), ("abwurf", t("Lastabwurf", "load shedding"), ROT)]
    for key, name, farbe in teile:
        if key in ("ffr", "abwurf") and aufz[key].max() <= 0:
            continue
        fig.add_scatter(x=tt, y=np.maximum(aufz[key], 0), name=name, stackgroup="p", line=dict(width=0.5, color=farbe),
                        fillcolor=farbe, row=2, col=1)
    fig.add_hline(y=ausfall, line=dict(color=ROT, dash="dash"), row=2, col=1,
                  annotation_text=t(f"Ausfall {zahl(ausfall, 1)} GW", f"trip {zahl(ausfall, 1)} GW"), annotation_position="top left")
    if abwurf_t is not None:
        fig.add_vline(x=abwurf_t, line=dict(color=ROT))
    fig.update_xaxes(type="log", range=[-1, np.log10(240)])
    fig.update_xaxes(title_text=t("Sekunden nach dem Ausfall (logarithmisch)", "seconds after the trip (logarithmic)"), row=2, col=1)
    fig.update_yaxes(title_text="Hz", range=[48.6, 50.1], row=1, col=1)
    fig.update_yaxes(title_text="GW", range=[0, max(ausfall * 1.3, 1)], row=2, col=1)
    st.plotly_chart(layout(fig, 580, legend=dict(orientation="h", y=-0.2)), use_container_width=True)
    i_tief = int(np.argmin(f))
    m = st.columns(4)
    m[0].metric(t("Tiefster Wert", "Nadir"), f"{zahl(f.min(), 2)} Hz")
    m[1].metric(t("nach", "after"), f"{zahl(tt[i_tief], 1)} s")
    m[2].metric(t("Frequenz nach 4 min", "Frequency after 4 min"), f"{zahl(f[-1], 2)} Hz")
    m[3].metric(t("Lastabwurf", "Load shedding"), t("ja ⚠️", "yes ⚠️") if abwurf_t is not None else t("nein", "no"))
    st.caption(t("Erst liefert die Schwungmasse (grau) – die Rotoren werden langsamer. Dann übernimmt die Primärregelung, "
                 "nach 30 s die Sekundärregelung, die die Frequenz zurück auf 50 Hz holt. Weniger Schwungmasse → die Frequenz "
                 "fällt schneller und tiefer. Abhilfe: schnelle Batterien, netzbildende Wechselrichter, rotierende Phasenschieber.",
                 "First the inertia supplies power (grey) – the rotors slow down. Then primary control takes over, after 30 s "
                 "secondary control brings the frequency back to 50 Hz. Less inertia → frequency falls faster and deeper. "
                 "Remedies: fast batteries, grid-forming inverters, synchronous condensers."))

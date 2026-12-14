"""Abschnitt Stromnetz: E-Technik-Grundlagen, Verteilnetz, Übertragungsnetz. Alle Zahlen sind gerundete Lehrwerte."""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

import netz as N
from kurs import de, t
from schemata import zeige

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


st.title(t("⚡ Stromnetz", "⚡ Power grid"))
st.caption(t("Vom Ohmschen Gesetz über den Straßenzug bis zum europäischen Verbundnetz. Alle Zahlen sind gerundete Lehrwerte.",
             "From Ohm's law via the street to the European interconnected grid. All numbers are rounded teaching values."))

tabs = st.tabs([t("🔌 E-Technik-Grundlagen", "🔌 Electrical basics"), t("🏘️ Verteilnetz", "🏘️ Distribution grid"),
                t("🗼 Übertragungsnetz", "🗼 Transmission grid")])

# ================================================================================================ E-Technik
with tabs[0]:
    st.subheader(t("Warum Hochspannung?", "Why high voltage?"))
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
    st.subheader(t("Wechselstrom: Wirk- und Blindleistung", "Alternating current: active and reactive power"))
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
    st.subheader(t("Vier Spannungsebenen", "Four voltage levels"))
    zeige(N.netzebenen_svg())
    st.caption(t("Früher floss Strom nur von oben nach unten. Heute speisen Wind und PV auf allen Ebenen ein – "
                 "der Strom fließt auch rückwärts.",
                 "Power used to flow only from top to bottom. Today wind and PV feed in at every level – "
                 "power also flows backwards."))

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

# ================================================================================================ Übertragungsnetz
with tabs[2]:
    m = st.columns(4)
    m[0].metric(t("Übertragungsnetzbetreiber", "Transmission system operators"), "4")
    m[0].caption("50Hertz · Amprion · TenneT · TransnetBW")
    m[1].metric(t("Stromkreislänge 380/220 kV", "Circuit length 380/220 kV"), t("≈ 37.000 km", "≈ 37,000 km"))
    m[2].metric(t("Frequenz", "Frequency"), "50,00 Hz" if de() else "50.00 Hz")
    m[2].caption(t("gleich in ganz Kontinentaleuropa", "the same across continental Europe"))
    m[3].metric(t("Verbundnetz", "Synchronous area"), t("≈ 400 Mio. Menschen", "≈ 400 million people"))

    st.divider()
    st.subheader(t("Strom nimmt jeden Weg: Lastfluss und (n-1)", "Power takes every path: load flow and (n-1)"))
    st.markdown(t("Strom lässt sich nicht auf eine Leitung schicken – er teilt sich nach dem **Widerstand** auf alle Wege auf. "
                  "Das Netz muss auch den **Ausfall einer beliebigen Leitung** verkraften (**(n-1)-Kriterium**).",
                  "Power cannot be sent down one line – it splits over all paths according to their **impedance**. "
                  "The grid must also survive the **loss of any single line** (**(n-1) criterion**)."))
    c1, c2, c3 = st.columns([1, 1.5, 1])
    with c1:
        p_n = st.slider(t("Wind im Norden (GW)", "Wind in the north (GW)"), 0.0, 10.0, 6.0, 0.5, key="sn_pn")
        p_w = st.slider(t("Kraftwerke im Westen (GW)", "Power plants in the west (GW)"), 0.0, 10.0, 2.0, 0.5, key="sn_pw")
        kap = st.slider(t("Kapazität je Leitung (GW)", "Capacity per line (GW)"), 2.0, 10.0, 5.0, 0.5, key="sn_kap")
        hgue = st.slider(t("HGÜ Nord → Süd (GW)", "HVDC north → south (GW)"), 0.0, 4.0, 0.0, 0.5, key="sn_hgue")
        hgue = min(hgue, p_n)
        opt = {t("keiner", "none"): None, t("Nord–Süd", "north–south"): ("N", "S"),
               t("Nord–West", "north–west"): ("N", "W"), t("West–Süd", "west–south"): ("W", "S")}
        aus = opt[st.radio(t("Leitung fällt aus", "Line outage"), list(opt), horizontal=True, key="sn_aus")]
    fluss = N.lastfluss(p_n, p_w, hgue, aus)
    knoten_namen = {"N": [t("Nord", "North"), t(f"Wind {zahl(p_n, 1)} GW", f"wind {zahl(p_n, 1)} GW")],
                    "W": [t("West", "West"), t(f"Kraftwerk {zahl(p_w, 1)} GW", f"plant {zahl(p_w, 1)} GW")],
                    "S": [t("Süd", "South"), t(f"Last {zahl(p_n + p_w, 1)} GW", f"load {zahl(p_n + p_w, 1)} GW")]}
    with c2:
        zeige(N.dreieck_svg(fluss, kap, aus, hgue, knoten_namen))
    schlimm, s_aus, s_l = N.n_minus_1(p_n, p_w, hgue, kap)
    kurz = {"N": t("Nord", "North"), "W": "West", "S": t("Süd", "South")}
    with c3:
        anteil_direkt = abs(fluss[("N", "S")]) / max(p_n - hgue, 1e-9) * 100 if aus is None and p_n - hgue > 0 else None
        if anteil_direkt is not None:
            st.metric(t("Nordstrom auf direktem Weg", "Northern power on direct path"), f"{anteil_direkt:.0f} %")
            st.caption(t("Der Rest fließt über West – ein **Ringfluss**.", "The rest flows via the west – a **loop flow**."))
        max_last = max(abs(v) for l, v in fluss.items() if l != aus) / kap
        st.metric(t("Höchste Auslastung jetzt", "Highest loading now"), f"{max_last * 100:.0f} %")
        if schlimm <= 1:
            st.success(t("✅ (n-1)-sicher", "✅ (n-1) secure"))
        else:
            st.error(t(f"❌ nicht (n-1)-sicher: fällt {kurz[s_aus[0]]}–{kurz[s_aus[1]]} aus, ist {kurz[s_l[0]]}–{kurz[s_l[1]]} "
                       f"zu {schlimm * 100:.0f} % belastet → Redispatch nötig",
                       f"❌ not (n-1) secure: if {kurz[s_aus[0]]}–{kurz[s_aus[1]]} fails, {kurz[s_l[0]]}–{kurz[s_l[1]]} "
                       f"is loaded to {schlimm * 100:.0f} % → redispatch needed"))
        if hgue > 0:
            st.caption(t("Die HGÜ ist **steuerbar**: Ihr Fluss wird eingestellt, nicht von Widerständen bestimmt.",
                         "HVDC is **controllable**: its flow is set, not determined by impedances."))

    st.divider()
    st.subheader(t("Frequenz: das Gleichgewicht in jeder Sekunde", "Frequency: the balance in every second"))
    st.markdown(t("Erzeugung = Verbrauch → **50 Hz**. Fällt ein Kraftwerk aus, bremst das ganze Netz: Die Energie kommt erst "
                  "aus den rotierenden **Schwungmassen**, dann springt die **Primärregelung** (FCR, 3 GW in Europa) ein, "
                  "nach 30 s die **Sekundärregelung** (aFRR).",
                  "Generation = consumption → **50 Hz**. If a plant trips, the whole grid slows down: energy first comes from "
                  "rotating **inertia**, then **primary control** (FCR, 3 GW in Europe) kicks in, after 30 s "
                  "**secondary control** (aFRR)."))
    c1, c2 = st.columns([1, 2.6])
    with c1:
        ausfall = st.slider(t("Kraftwerksausfall (GW)", "Power plant trip (GW)"), 0.5, 10.0, 3.0, 0.5, key="sn_ausf",
                            help=t("3 GW = Auslegungsstörfall in Kontinentaleuropa", "3 GW = reference incident in continental Europe"))
        sync = st.slider(t("Anteil Synchronmaschinen (Schwungmasse) %", "Share of synchronous machines (inertia) %"),
                         10, 100, 70, 5, key="sn_sync",
                         help=t("Wind, PV und Batterien speisen über Wechselrichter ein und haben keine Schwungmasse.",
                                "Wind, PV and batteries feed in via inverters and have no inertia."))
        ffr = st.slider(t("Schnelle Batterieregelung (GW)", "Fast battery response (GW)"), 0.0, 5.0, 0.0, 0.5, key="sn_ffr")
        fcr = st.toggle(t("Primärregelung aktiv", "Primary control active"), True, key="sn_fcr")
    tt, f, aufz, abwurf_t = N.frequenz(ausfall, sync / 100, fcr, ffr)
    fig = go.Figure()
    fig.add_hrect(y0=48.5, y1=49.0, fillcolor="rgba(192,57,43,.15)", line_width=0)
    fig.add_hline(y=49.8, line=dict(color=ORANGE, dash="dot"),
                  annotation_text=t("49,8 Hz: Primärregelung voll aktiv", "49.8 Hz: primary control fully active"),
                  annotation_position="bottom right")
    fig.add_hline(y=49.0, line=dict(color=ROT, dash="dash"),
                  annotation_text=t("49,0 Hz: Lastabwurf beginnt", "49.0 Hz: load shedding starts"),
                  annotation_position="bottom right")
    fig.add_scatter(x=tt, y=f, name=t("Frequenz", "frequency"), line=dict(color=BLAU, width=3))
    if abwurf_t is not None:
        fig.add_vline(x=abwurf_t, line=dict(color=ROT))
    fig.update_xaxes(title_text=t("Sekunden nach dem Ausfall", "seconds after the trip"), type="log", range=[-1, np.log10(240)])
    fig.update_yaxes(title_text="Hz", range=[48.6, 50.1])
    with c2:
        st.plotly_chart(layout(fig, 380, showlegend=False), use_container_width=True)
    i_tief = int(np.argmin(f))
    m = st.columns(4)
    rocof = ausfall * 50 / (2 * 5 * sync / 100 * 300)
    m[0].metric(t("Frequenzabfall zu Beginn", "Initial rate of change"), f"{zahl(rocof, 2)} Hz/s")
    m[1].metric(t("Tiefster Wert", "Nadir"), f"{zahl(f.min(), 2)} Hz")
    m[2].metric(t("nach", "after"), f"{zahl(tt[i_tief], 1)} s")
    m[3].metric(t("Lastabwurf", "Load shedding"), t("ja ⚠️", "yes ⚠️") if abwurf_t is not None else t("nein", "no"))
    st.caption(t("Weniger Schwungmasse → die Frequenz fällt schneller und tiefer. Abhilfe: schnelle Regelung aus Batterien, "
                 "netzbildende Wechselrichter, rotierende Phasenschieber. Zeitachse logarithmisch.",
                 "Less inertia → frequency falls faster and deeper. Remedies: fast battery response, grid-forming "
                 "inverters, synchronous condensers. Logarithmic time axis."))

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

"""Quiz der Kurs-App: Selbsttest und Live-Quiz (alle Teilnehmenden gleichzeitig, wie Mentimeter).

Das Live-Quiz hält seine Daten im Arbeitsspeicher des Streamlit-Servers (``st.cache_resource`` ist für alle
Sitzungen derselbe). Es braucht keine Datenbank; ein Neustart der App (z. B. nach einem Push) löscht laufende Runden.
"""

from __future__ import annotations

import io
import random
import string
import threading
import time
import uuid

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from kurs import t
from quizfragen import KAPITEL, NACH_ID, fragen_zu

AKTIV_SEKUNDEN = 20            # so lange gilt jemand ohne Lebenszeichen als verbunden
MAX_ALTER = 8 * 3600           # Runden älter als 8 h werden aufgeräumt


def tx(paar) -> str:
    return t(*paar)


def implizit_zins(betrag_heute: float) -> float:
    """1000 € in 10 Jahren ↔ Betrag heute → impliziter Jahreszins."""
    return (1000 / max(betrag_heute, 1)) ** 0.1 - 1


# ==============================================================================================
# Selbsttest
# ==============================================================================================
def selbsttest(kapitel: list[str], key: str = "st") -> None:
    fragen = fragen_zu(kapitel)
    richtig = beantwortet = 0
    for k, f in enumerate(fragen):
        if f["typ"] == "mc":
            opts = [tx(o) for o in f["optionen"]]
            a = st.radio(f"**{k + 1}. {tx(f['frage'])}**", opts, index=None, key=f"{key}_{f['id']}")
            if a is not None:
                beantwortet += 1
                if opts.index(a) == f["richtig"]:
                    richtig += 1
                    st.success(tx(f["erklaerung"]))
                else:
                    st.error(t("Noch nicht – überlege nochmal oder probiere es im Dashboard aus.",
                               "Not yet – think again or try it out in the dashboard."))
        else:
            wert = st.slider(f"**{k + 1}. {tx(f['frage'])}** ({f['einheit']})", f["min"], f["max"], f["start"],
                             f["schritt"], key=f"{key}_{f['id']}")
            if f["auswertung"] == "zins10":
                st.caption(t(f"→ Dein impliziter Diskontierungszins: **{implizit_zins(wert) * 100:.1f} % pro Jahr**",
                             f"→ Your implied discount rate: **{implizit_zins(wert) * 100:.1f} % per year**"))
            else:
                st.caption(t("Schätzfrage – im Live-Quiz siehst du die Antworten der ganzen Gruppe.",
                             "Estimation question – in the live quiz you see the answers of the whole group."))
    n_mc = sum(f["typ"] == "mc" for f in fragen)
    if beantwortet:
        st.progress(richtig / n_mc, text=t(f"{richtig} von {n_mc} richtig", f"{richtig} of {n_mc} correct"))


# ==============================================================================================
# Live-Quiz: gemeinsamer Speicher
# ==============================================================================================
@st.cache_resource
def _speicher() -> dict:
    return {"lock": threading.Lock(), "raeume": {}}


def _sid() -> str:
    if "quiz_sid" not in st.session_state:
        st.session_state["quiz_sid"] = uuid.uuid4().hex
    return st.session_state["quiz_sid"]


def raum_anlegen(fragen_ids: list[str]) -> tuple[str, str]:
    sp = _speicher()
    with sp["lock"]:
        jetzt = time.time()
        for c in [c for c, r in sp["raeume"].items() if jetzt - r["erstellt"] > MAX_ALTER]:
            del sp["raeume"][c]
        code = str(random.randint(1000, 9999))
        while code in sp["raeume"]:
            code = str(random.randint(1000, 9999))
        schluessel = "".join(random.choices(string.ascii_uppercase, k=5))
        sp["raeume"][code] = dict(erstellt=jetzt, schluessel=schluessel, fragen=list(fragen_ids), pos=0,
                                  aufgeloest=False, zeigen=True, stimmen={}, aktiv={})
    return code, schluessel


def raum(code: str | None) -> dict | None:
    return _speicher()["raeume"].get(code) if code else None


def raum_aendern(code: str, **werte) -> None:
    sp = _speicher()
    with sp["lock"]:
        r = sp["raeume"].get(code)
        if r:
            r.update(werte)


def abstimmen(code: str, qid: str, wert) -> None:
    sp = _speicher()
    with sp["lock"]:
        r = sp["raeume"].get(code)
        if r:
            r["stimmen"].setdefault(qid, {})[_sid()] = wert


def lebenszeichen(code: str) -> None:
    r = raum(code)
    if r is not None:
        r["aktiv"][_sid()] = time.time()


def verbunden(r: dict) -> int:
    jetzt = time.time()
    return sum(jetzt - z < AKTIV_SEKUNDEN for z in r["aktiv"].values())


# ==============================================================================================
# Live-Quiz: Darstellung
# ==============================================================================================
def qr_svg(url: str) -> str | None:
    try:
        import qrcode
        import qrcode.image.svg
    except ImportError:
        return None
    puffer = io.BytesIO()
    qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, box_size=12, border=2).save(puffer)
    svg = puffer.getvalue().decode()
    return svg[svg.find("<svg"):]


def ergebnis(r: dict, f: dict, hoehe: int = 380) -> None:
    stimmen = list(r["stimmen"].get(f["id"], {}).values())
    n = len(stimmen)
    if f["typ"] == "mc":
        opts = [tx(o) for o in f["optionen"]]
        anzahl = [stimmen.count(i) for i in range(len(opts))]
        farben = ["#2ecc71" if (r["aufgeloest"] and i == f["richtig"]) else
                  ("#bdc3c7" if r["aufgeloest"] else "#3b6fb6") for i in range(len(opts))]
        fig = go.Figure(go.Bar(y=opts[::-1], x=anzahl[::-1], orientation="h", marker_color=farben[::-1],
                               text=[f"{a}  ({a / n * 100:.0f} %)" if n else "0" for a in anzahl[::-1]],
                               textposition="outside", cliponaxis=False))
        fig.update_layout(xaxis=dict(visible=False, range=[0, max(anzahl + [1]) * 1.25]),
                          yaxis=dict(tickfont=dict(size=16), automargin=True))
    else:
        werte = np.array(stimmen, float)
        if f["auswertung"] == "zins10":
            werte = np.array([implizit_zins(w) * 100 for w in werte])
            titel_x = t("impliziter Diskontierungszins (% pro Jahr)", "implied discount rate (% per year)")
        else:
            titel_x = f["einheit"]
        fig = go.Figure(go.Histogram(x=werte, nbinsx=15, marker_color="#3b6fb6"))
        if n:
            med = float(np.median(werte))
            fig.add_vline(x=med, line_color="#e67e22", line_width=3,
                          annotation_text=t(f"Median {med:.1f}", f"median {med:.1f}"), annotation_position="top")
        if r["aufgeloest"] and f.get("richtig") is not None:
            fig.add_vline(x=f["richtig"], line_color="#2ecc71", line_width=3, line_dash="dash",
                          annotation_text=t("richtig", "correct"), annotation_position="bottom")
        fig.update_layout(xaxis_title=titel_x, yaxis_title=t("Anzahl", "count"), bargap=0.05)
    fig.update_layout(height=hoehe, margin=dict(l=10, r=40, t=10, b=10), showlegend=False)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.caption(t(f"{n} Antworten", f"{n} answers"))


def dozent(code: str) -> None:
    """Steuerung und Live-Anzeige für die Lehrperson (Beamer)."""
    r = raum(code)
    if r is None:
        st.warning(t("Diese Runde gibt es nicht mehr (App neu gestartet?).", "This round no longer exists (app restarted?)."))
        st.session_state.pop("quiz_host", None)
        return
    n_fr = len(r["fragen"])
    c = st.columns([1, 1, 1, 1, 1.2, 1.4])
    if c[0].button("⬅️ " + t("Zurück", "Back"), disabled=r["pos"] == 0, width="stretch"):
        raum_aendern(code, pos=r["pos"] - 1, aufgeloest=False)
        st.rerun()
    if c[1].button(t("Weiter", "Next") + " ➡️", disabled=r["pos"] >= n_fr - 1, width="stretch", type="primary"):
        raum_aendern(code, pos=r["pos"] + 1, aufgeloest=False)
        st.rerun()
    if c[2].button("✅ " + t("Auflösen", "Reveal"), disabled=r["aufgeloest"], width="stretch"):
        raum_aendern(code, aufgeloest=True)
        st.rerun()
    if c[3].button("🔄 " + t("Neu abstimmen", "Re-vote"), width="stretch"):
        sp = _speicher()
        with sp["lock"]:
            r["stimmen"].pop(r["fragen"][r["pos"]], None)
            r["aufgeloest"] = False
        st.rerun()
    zeigen = c[4].toggle(t("Ergebnis live zeigen", "Show results live"), value=r["zeigen"])
    if zeigen != r["zeigen"]:
        raum_aendern(code, zeigen=zeigen)
    if c[5].button("⏹️ " + t("Runde beenden", "End round"), width="stretch"):
        _speicher()["raeume"].pop(code, None)
        st.session_state.pop("quiz_host", None)
        st.rerun()

    @st.fragment(run_every=2)
    def anzeige():
        r_ = raum(code)
        if r_ is None:
            return
        f = NACH_ID[r_["fragen"][r_["pos"]]]
        links, rechts = st.columns([3, 1])
        with links:
            st.caption(t(f"Frage {r_['pos'] + 1} von {len(r_['fragen'])} · {tx(KAPITEL[f['kapitel']])}",
                         f"Question {r_['pos'] + 1} of {len(r_['fragen'])} · {tx(KAPITEL[f['kapitel']])}"))
            st.markdown(f"## {tx(f['frage'])}")
            if r_["zeigen"] or r_["aufgeloest"]:
                ergebnis(r_, f, 420)
            else:
                st.info(t(f"🙈 Ergebnis verborgen – {len(r_['stimmen'].get(f['id'], {}))} Antworten bisher",
                          f"🙈 Results hidden – {len(r_['stimmen'].get(f['id'], {}))} answers so far"))
            if r_["aufgeloest"] and f.get("erklaerung"):
                st.success(tx(f["erklaerung"]))
        with rechts:
            st.metric(t("Code", "Code"), code)
            st.metric(t("👥 verbunden", "👥 connected"), verbunden(r_))
            url = st.session_state.get("quiz_url")
            svg = qr_svg(url) if url else None
            if svg:
                st.image(svg, width="stretch")
            if url:
                st.caption(url)

    anzeige()


def teilnehmen(code: str) -> None:
    """Ansicht für Studierende (Handy)."""

    @st.fragment(run_every=2)
    def ansicht():
        r = raum(code)
        if r is None:
            st.warning(t("Keine laufende Runde mit diesem Code.", "No running round with this code."))
            return
        lebenszeichen(code)
        f = NACH_ID[r["fragen"][r["pos"]]]
        st.caption(t(f"Frage {r['pos'] + 1} von {len(r['fragen'])}", f"Question {r['pos'] + 1} of {len(r['fragen'])}"))
        st.markdown(f"### {tx(f['frage'])}")
        meine = r["stimmen"].get(f["id"], {}).get(_sid())
        if f["typ"] == "mc":
            opts = [tx(o) for o in f["optionen"]]
            wahl = st.radio(t("Deine Antwort", "Your answer"), opts, index=meine, key=f"lv_{code}_{f['id']}",
                            disabled=r["aufgeloest"], label_visibility="collapsed")
            if not r["aufgeloest"] and st.button(t("Antwort senden", "Send answer"), type="primary", width="stretch",
                                                 disabled=wahl is None):
                abstimmen(code, f["id"], opts.index(wahl))
                meine = opts.index(wahl)
            if r["aufgeloest"] and meine is not None:
                (st.success if meine == f["richtig"] else st.error)(
                    t("Richtig! 🎉", "Correct! 🎉") if meine == f["richtig"] else
                    t(f"Leider falsch – richtig ist: {opts[f['richtig']]}", f"Wrong – correct is: {opts[f['richtig']]}"))
        else:
            wert = st.slider(f["einheit"], f["min"], f["max"], f["start"] if meine is None else meine, f["schritt"],
                             key=f"lv_{code}_{f['id']}", disabled=r["aufgeloest"])
            if not r["aufgeloest"] and st.button(t("Antwort senden", "Send answer"), type="primary", width="stretch"):
                abstimmen(code, f["id"], wert)
                meine = wert
            if f["auswertung"] == "zins10" and meine is not None:
                st.caption(t(f"Dein impliziter Zins: {implizit_zins(meine) * 100:.1f} % pro Jahr",
                             f"Your implied rate: {implizit_zins(meine) * 100:.1f} % per year"))
        if meine is not None and not r["aufgeloest"]:
            st.caption(t("✔ Antwort gespeichert – du kannst sie bis zur Auflösung ändern.",
                         "✔ Answer saved – you can change it until it is revealed."))
        if r["aufgeloest"]:
            ergebnis(r, f, 300)
            if f.get("erklaerung"):
                st.info(tx(f["erklaerung"]))

    ansicht()

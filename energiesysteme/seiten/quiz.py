"""Quiz: Selbsttest zu allen Abschnitten und Live-Quiz für die Vorlesung (wie Mentimeter)."""

import streamlit as st

from kurs import t
from quiz import dozent, raum, raum_anlegen, selbsttest, teilnehmen, tx
from quizfragen import FRAGEN, KAPITEL

st.title(t("🎯 Quiz", "🎯 Quiz"))

MODI = [t("📝 Selbsttest", "📝 Self-test"), t("📱 Live-Quiz: mitmachen", "📱 Live quiz: join"),
        t("🎤 Live-Quiz: leiten", "🎤 Live quiz: host")]
code_url = st.query_params.get("raum", "")
if "quiz_modus" not in st.session_state:
    st.session_state["quiz_modus"] = 2 if st.session_state.get("quiz_host") else (1 if code_url else 0)
modus = st.segmented_control(t("Modus", "Mode"), MODI, default=MODI[st.session_state["quiz_modus"]],
                             label_visibility="collapsed", key=f"quiz_modus_sc_{st.session_state.get('kurs_lang')}")
modus_i = MODI.index(modus) if modus in MODI else 0
st.session_state["quiz_modus"] = modus_i

# ---------------------------------------------------------------------------------------------- Selbsttest
if modus_i == 0:
    st.markdown(t("Teste dein Wissen zu allen Abschnitten. Du bekommst sofort eine Rückmeldung mit Erklärung.",
                  "Test your knowledge of all sections. You get immediate feedback with an explanation."))
    alle = list(KAPITEL)
    wahl = st.pills(t("Abschnitte", "Sections"), alle, format_func=lambda k: tx(KAPITEL[k]), selection_mode="multi",
                    default=alle, key="quiz_kap")
    for k in wahl or []:
        st.subheader(tx(KAPITEL[k]))
        selbsttest([k], key=f"selbst_{k}")
        st.divider()

# ---------------------------------------------------------------------------------------------- Mitmachen
elif modus_i == 1:
    code = st.text_input(t("Code der Runde (4 Ziffern, steht auf dem Beamer)", "Round code (4 digits, shown on the projector)"),
                         value=code_url, max_chars=4, key="quiz_code_ein").strip()
    if len(code) == 4:
        if raum(code) is None:
            st.warning(t("Keine laufende Runde mit diesem Code.", "No running round with this code."))
        else:
            teilnehmen(code)

# ---------------------------------------------------------------------------------------------- Leiten
else:
    host = st.session_state.get("quiz_host")
    if host and raum(host) is not None:
        dozent(host)
        r = raum(host)
        if r is not None:
            st.caption(t(f"Schlüssel zum Übernehmen der Steuerung (z. B. nach Neuladen): **{r['schluessel']}**",
                         f"Key to take over control (e.g. after reloading): **{r['schluessel']}**"))
    else:
        st.markdown(t(
            "Starte eine Runde: Die Studierenden öffnen den Link oder scannen den QR-Code und antworten am Handy. "
            "Die Antworten erscheinen live auf deinem Bildschirm.",
            "Start a round: students open the link or scan the QR code and answer on their phones. "
            "The answers appear live on your screen."))
        kap = st.pills(t("Abschnitte", "Sections"), list(KAPITEL), format_func=lambda k: tx(KAPITEL[k]),
                       selection_mode="multi", default=["wirtschaftlichkeit"], key="host_kap")
        moeglich = [f for f in FRAGEN if f["kapitel"] in (kap or [])]
        ids = st.multiselect(t("Fragen (Reihenfolge = Auswahl)", "Questions (order = selection)"), [f["id"] for f in moeglich],
                             default=[f["id"] for f in moeglich],
                             format_func=lambda i: ("📊 " if next(f for f in FRAGEN if f["id"] == i)["typ"] == "zahl" else "❓ ")
                             + tx(next(f for f in FRAGEN if f["id"] == i)["frage"])[:90], key="host_ids")
        if st.button(t("▶️ Runde starten", "▶️ Start round"), type="primary", disabled=not ids):
            code, _ = raum_anlegen(ids)
            st.session_state["quiz_host"] = code
            basis = str(st.context.url or "").split("?")[0] or "https://energysystems.streamlit.app/quiz"
            st.session_state["quiz_url"] = f"{basis}?raum={code}"
            st.rerun()
        with st.expander(t("Laufende Runde übernehmen", "Take over a running round")):
            c1, c2, c3 = st.columns([1, 1, 1])
            code_ = c1.text_input("Code", max_chars=4, key="host_code")
            schl = c2.text_input(t("Schlüssel", "Key"), max_chars=5, key="host_schl")
            if c3.button(t("Übernehmen", "Take over")):
                r = raum(code_.strip())
                if r and r["schluessel"] == schl.strip().upper():
                    st.session_state["quiz_host"] = code_.strip()
                    basis = str(st.context.url or "").split("?")[0]
                    st.session_state["quiz_url"] = f"{basis}?raum={code_.strip()}"
                    st.rerun()
                else:
                    st.error(t("Code oder Schlüssel stimmt nicht.", "Code or key is wrong."))
        st.caption(t("Hinweis: Die Antworten liegen nur im Arbeitsspeicher der App. Startet die App neu "
                     "(z. B. nach einer Aktualisierung), ist die Runde weg – also während der Vorlesung nichts hochladen.",
                     "Note: answers are kept only in the app's memory. If the app restarts (e.g. after an update) "
                     "the round is gone – so don't deploy during the lecture."))

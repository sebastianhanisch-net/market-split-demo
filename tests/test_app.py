"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: lädt app.py mit den Standardeinstellungen, klickt jeden Knopf, fährt jeden Regler an seine
Grenzen und prüft, dass kein Python-Fehler auftritt (insbesondere `StreamlitDuplicateElementId` bei mehreren `st.plotly_chart`), dass die festen Teile da sind und die
Verdikte als Streamlit-Meldungen erscheinen. Worst-Case am Reglermaximum (m = 5, geplant): nur die Umformulierung rechnet live; ein Zeitlimit (Timeout) statt Zeit-Assertion."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import mks_constants as C

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception_and_shows_the_fixed_parts():
    at = _fresh_app()
    assert at.title and "Market Split" in at.title[0].value
    assert [m.label for m in at.metric][:4] == ["Variablen n", "Kern: Zeilen", "Lösungen (exakt gezählt)", "Aufzählknoten"]
    assert at.metric[0].value == "30" and at.metric[1].value == "26"             # m = 4: n = 30, Kern mit n − m = 26 Zeilen
    assert any("Kernfrage" in m.value for m in at.markdown)
    assert len(at.dataframe) >= 8
    texte = " ".join(m.value for m in at.markdown)
    for abschnitt in ("Experiment 1", "Experiment 2", "Experiment 3", "Experiment 4", "Experiment 5", "Wo die Annahmen enden", "Mathematische Formulierung"):
        assert abschnitt in texte or any(abschnitt in s.value for s in at.subheader) or any(abschnitt in e.label for e in at.expander), abschnitt
    assert at.sidebar.slider(key="m_slider").value == 4


def test_verdikte_erscheinen_als_meldungen():
    at = _fresh_app()
    meldungen = [m.value for art in (at.success, at.info, at.warning) for m in art]
    assert len(meldungen) >= 6 and all(isinstance(t, str) and t for t in meldungen)
    assert not at.error


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run()
        assert not at.exception, (label, [str(e) for e in at.exception])


@pytest.mark.parametrize("m", [C.M_MIN, 3, 4, C.M_MAX])
@pytest.mark.parametrize("ziel", list(C.ZIEL_WAHL))
def test_jedes_m_und_jedes_ziel_laeuft(m, ziel):
    at = _fresh_app()
    at.sidebar.slider(key="m_slider").set_value(m)
    at.sidebar.radio(key="ziel_radio").set_value(ziel)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.metric[0].value == str(10 * (m - 1))


@pytest.mark.parametrize("amax", list(C.AMAX_WAHL))
def test_beide_obergrenzen_laufen(amax):
    at = _fresh_app()
    at.sidebar.radio(key="amax_radio").set_value(amax).run()
    assert not at.exception, [str(e) for e in at.exception]


@pytest.mark.parametrize("seed", [0, 1, C.SEED_MAX])
def test_seed_an_den_grenzen(seed):
    at = _fresh_app()
    at.sidebar.number_input(key="seed_input").set_value(seed).run()
    assert not at.exception, [str(e) for e in at.exception]


@pytest.mark.parametrize("klasse", list(C.KLASSEN_WAHL))
@pytest.mark.parametrize("ngeb,gnr", [(C.NGEB_MIN, C.GNR_MIN), (C.NGEB_MAX, C.GNR_MAX)])
def test_gebinde_regler_an_den_grenzen(klasse, ngeb, gnr):
    at = _fresh_app()
    at.sidebar.radio(key="klasse_radio").set_value(klasse)
    at.sidebar.slider(key="ngeb_slider").set_value(ngeb)
    at.sidebar.slider(key="gnr_slider").set_value(gnr)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]


def test_zufaellige_instanz_knopf_setzt_nur_den_seed():
    at = _fresh_app()
    knopf = next(b for b in at.sidebar.button if "Zufällige Instanz" in b.label)
    knopf.click().run()
    assert not at.exception and at.sidebar.slider(key="m_slider").value == 4


def test_worst_case_am_reglermaximum_m5_geplant_kleine_koeffizienten_gebinde_gross():
    """Alle Regler zugleich am Maximum: m = 5, Obergrenze 0 … 99, große Gebinde, 6 Gebinde, Instanz 3 (der Timeout des Tests ist die Grenze, nicht eine Zeitangabe)."""
    at = _fresh_app()
    at.sidebar.slider(key="m_slider").set_value(C.M_MAX)
    at.sidebar.radio(key="ziel_radio").set_value(C.ZIEL_WAHL[1])
    at.sidebar.radio(key="klasse_radio").set_value(C.KLASSEN_WAHL[1])
    at.sidebar.slider(key="ngeb_slider").set_value(C.NGEB_MAX)
    at.sidebar.slider(key="gnr_slider").set_value(C.GNR_MAX)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.metric[2].value == "nur eingefroren"


def test_permalink_uebernimmt_werte_aus_der_adresszeile():
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    at.query_params["m"] = "3"
    at.query_params["ziel"] = C.ZIEL_WAHL[1]
    at.run()
    assert not at.exception
    assert at.sidebar.slider(key="m_slider").value == 3 and at.sidebar.radio(key="ziel_radio").value == C.ZIEL_WAHL[1]


def test_permalink_ignoriert_unbekannte_werte_und_begrenzt_zahlen():
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    at.query_params["m"] = "99"
    at.query_params["ziel"] = "unsinn"
    at.query_params["seed"] = "abc"
    at.run()
    assert not at.exception
    assert at.sidebar.slider(key="m_slider").value == C.M_MAX and at.sidebar.radio(key="ziel_radio").value == C.DEFAULT_ZIEL

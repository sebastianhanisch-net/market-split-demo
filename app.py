"""Schwere Gleichungssysteme: Market Split - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Stück 6 der Linie „Gitterreduktion erklärt“. Lauffähig mit: streamlit run app.py
"""

from fractions import Fraction

import streamlit as st

import mks_ahl as AH
import mks_constants as C
import mks_eingefroren as FZ
import mks_evaluation as V
import mks_exakt as X
import mks_frobenius as FR
import mks_instanz as I
import mks_lll as L
import mks_live as LV
from mks_layout import dunkles_design, kopf_css
from mks_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from mks_visualization import aufzaehlbild, entscheidungsbild, restklassenbild

st.set_page_config(page_title="Schwere Gleichungssysteme: Market Split – Sebastian Hanisch", layout="wide")

HAND_A = [[3, 5, 2, 6, 4], [4, 1, 5, 2, 3]]
HAND_D = [11, 11]


@st.cache_data(show_spinner="Rechne die Umformulierung und die Verfahren …")
def _analyse(m, ziel, amax, seed):
    return LV.analysiere(m, ziel, amax, seed)


@st.cache_data(show_spinner="Zähle 600 Instanzen exakt …")
def _zul_live():
    return {m: LV.zulaessig_anteil(m, 300) for m in C.LIVE_ZUL_M}


@st.cache_data(show_spinner="Zähle 400 Instanzen exakt …")
def _klein_live():
    return LV.klein_vergleich()


@st.cache_data(show_spinner="Rechne das Gebinde …")
def _gebinde(klasse, n, nr):
    seed = I.seed_gebinde(klasse, n, nr)
    a = I.gebinde(seed, n, klasse)
    zeile = next((r for r in FZ.frobenius() if r["klasse"] == klasse and r["n"] == n and r["nr"] == nr), None)
    if a[0] <= C.LIVE_GEBINDE_A_MAX:
        return LV.gebinde_analyse(a, None, seed)
    return LV.gebinde_analyse(a, zeile["F"], seed)


@st.cache_data
def _hand():
    u = AH.umformulieren(HAND_A, HAND_D, C.DELTA)
    ae = AH.im_kerngitter_zaehlen(u.kern, u.x0, C.DELTA)
    x0b = [a + b for a, b in zip(u.x0, u.kern[1])]
    ae2 = AH.im_kerngitter_zaehlen(u.kern, x0b, C.DELTA)
    u2 = AH.umformulieren(HAND_A, [11, 12], C.DELTA)
    ae3 = AH.im_kerngitter_zaehlen(u2.kern, u2.x0, C.DELTA)
    c = AH.orthogonaler_rest(L.lll(u.kern, C.DELTA).basis, [Fraction(1, 2) - v for v in u.x0])
    return u, ae, x0b, ae2, X.tiefensuche(HAND_A, HAND_D), X.tiefensuche(HAND_A, [11, 12]), ae3, c


def _dataframe(zeilen):
    st.dataframe(zeilen, hide_index=True, width="stretch")


split = FZ.split()
ges = V.gesamt_je_m(split)
tab1 = V.entscheidungen(split)
tab2 = V.aufwand(split)
grenze = FZ.grenze()
frob = FZ.frobenius()
fz = V.frobenius_zaehlung(frob)

# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in mks_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧮 Schwere Gleichungssysteme: Market Split")
g4, g5 = ges[4], ges[5]
st.markdown(
    f"""
**Was bringt die Umformulierung einem Löser, und was die Aufzählung im Gitter?** Market Split sind m Gleichungen A x = d mit 0/1-Variablen (n = 10 (m − 1)); die Einträge liegen in 0 … 99.
HiGHS und CP-SAT (je ein Thread, {V.zahl(g4['limit_s'], 0)} s) entscheiden bei **m = 4** direkt {g4['highs_direkt']} (HiGHS) und {g4['cpsat_direkt']} (CP-SAT) von {g4['instanzen']} Instanzen.
Schreibt man das System mit einer **reduzierten Gitterbasis** um (Aardal/Hurkens/Lenstra), entscheiden sie {g4['highs_umf']} und {g4['cpsat_umf']} von {g4['instanzen']}.
Bei **m = 5** entscheiden sie auch umformuliert nur {g5['highs_umf']} (HiGHS) und {g5['cpsat_umf']} (CP-SAT) von {g5['instanzen']}; die eigene **Aufzählung im Gitter** entscheidet {g5['aufz']} von {g5['instanzen']}.
Diese Aussagen gelten für **diese zwei Löser, einen Thread, dieses Limit, die Feststellung „zulässig oder nicht“** und diese Koeffizienten; bei den 6 geplanten Instanzen je m mit kleinen Koeffizienten (viele Lösungen) ist das Problem leichter, und Verfahren ohne Gitter (Meet-in-the-Middle) kommen weiter.

Ein **Gitter** ist hier die Menge aller ganzzahligen Kombinationen von Basisvektoren (kein Raster). Stück 6 der Linie Gitterreduktion erklärt (δ = 99/100, wo nichts anderes steht).
Nur die Umformulierung, die Aufzählung und die exakten Zählungen rechnet die Demo live; alle Löserzahlen stehen **eingefroren** in `mks_eingefroren.json`.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/market-split-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Es sollen mehrere Zahlenreihen zugleich auf zwei Seiten aufgeteilt werden, und jede Zahl geht ganz an eine Seite. Jede Reihe allein ist leicht. Alle zusammen sind für die zwei gemessenen Löser schon bei wenigen Reihen schwer, weil die Näherung mit Bruchteilen fast nichts ausschließt.

Die Umformulierung schreibt die Aufgabe als Abstandsfrage in einem Gitter: Eine reduzierte Basis liefert eine passende Verteilung mit beliebigen ganzen Zahlen und kurze Verschiebungen, die die Gleichungen nicht stören. Gesucht ist dann ein Gitterpunkt nahe der Mitte. Die Demo zeigt, wo das den Lösern hilft und wo auch die Aufzählung im Gitter an ihre Grenze kommt.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/market-split-erklaert.html)
        """
    )
# erklaerseite:einfach:end

u, ae, x0b, ae2, dfs_ok, dfs_unz, ae3, c_hand = _hand()
with st.expander("So funktioniert die Umformulierung", expanded=True):
    st.markdown(
        f"""
**Das Handbeispiel (m = 2, n = 5):** A = (3 5 2 6 4 | 4 1 5 2 3), d = (11, 11). Gesucht ist x ∈ {{0, 1}}⁵ mit A x = d; die Aufzählung aller 32 Belegungen findet genau eine Lösung, x* = (1, 0, 1, 1, 0).

1. **Das Gitter bauen.** Zeilen (e_j | 0 | N₂ a_j) und (0 | N₁ | −N₂ d) mit N₁ = 2¹⁰, N₂ = 2²⁰: die großen Zahlen N zwingen die Reduktion, zuerst die Gleichungen A z = 0 zu erfüllen.
2. **LLL.** Die Reduktion ({u.vertauschungen} Vertauschungen bei δ = 99/100) liefert n − m = {len(u.kern)} Zeilen mit Nullen im Rest, den **Kern** von A: z₁ = {tuple(u.kern[0])}, z₂ = {tuple(u.kern[1])}, z₃ = {tuple(u.kern[2])}, und eine ganzzahlige **Sondierlösung** x₀ = {tuple(u.x0)} mit A x₀ = d.
   Alle ganzzahligen Lösungen sind x = x₀ + λ₁ z₁ + λ₂ z₂ + λ₃ z₃. Gesucht ist λ mit 0 ≤ x ≤ 1. (Hier ist x₀ zufällig schon eine 0/1-Lösung; mit x₀ + z₂ = {tuple(x0b)} steht dieselbe Rechnung unten.)
3. **Abstandsbild.** Für ganzzahliges x ist |x − ½·1|² = n ÷ 4 + Σ x_j (x_j − 1), und jeder Summand ist 0 für x_j ∈ {{0, 1}}, sonst mindestens 2. Alle Gitterpunkte im Radius² n ÷ 4 + ½ um ½·1 sind also 0/1-Punkte: **jedes Blatt der Aufzählung ist eine Lösung** (sofern die Kernzeilen den ganzen ganzzahligen Kern erzeugen; jede gelieferte Lösung wird zusätzlich exakt geprüft). Das Kerngitter hat nur n − m Dimensionen: der Teil des Ziels senkrecht zum Kern (Quadrat c, hier {c_hand.numerator} ÷ {c_hand.denominator} ≈ {V.zahl(float(c_hand), 2)}) zählt bei jedem Punkt gleich, darum ist der wirksame Radius² n ÷ 4 + ½ − c.
4. **Aufzählen.** Im Kerngitter um ½·1 − x₀ mit Radius² 7 ÷ 4 − c liegt genau ein Punkt: {ae.knoten} Aufzählknoten, ein Blatt, Lösung {tuple(ae.loesungen[0])}. Mit der anderen Sondierlösung x₀ + z₂: ebenfalls {ae2.knoten} Knoten, Lösung {tuple(ae2.loesungen[0])}.
   Die Tiefensuche mit Summenschranken zählt für dieselbe Aufgabe {dfs_ok[1]} Knoten (andere Einheit).
5. **Ohne Lösung.** Für d′ = (11, 12) gibt es keine 0/1-Lösung: die Aufzählung findet {len(ae3.loesungen)} Punkte nach {ae3.knoten} Aufzählknoten, die Tiefensuche braucht {dfs_unz[1]} Knoten, um das zu sehen.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Experiment 1: eine Instanz live**")
    m = st.slider("Gleichungen m", *bounds("m_slider"), key="m_slider",
                  help="n = 10 (m − 1) Variablen: 10, 20, 30, 40. Bei m = 5 rechnet die Demo live nur die Umformulierung (Aufzählung und Zählung dauern auf dem Server zu lange).")
    ziel_text = st.radio("Ziel d", C.ZIEL_WAHL, key="ziel_radio",
                         help="Cornuéjols: d_i = ⌊Σ_j a_ij ÷ 2⌋, oft ohne Lösung. Geplant: d = A x* mit zufälligem x*, eine Lösung existiert.")
    amax_text = st.radio("Einträge von A", C.AMAX_WAHL, key="amax_radio", help="0 … 99 ist die Aufgabe; 0 … 9 ist der Gegenfall mit kleinen Koeffizienten (Experiment 2).")
    seed = st.number_input("Zufalls-Seed der Instanz", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Zufällige Instanz", width="stretch", on_click=randomize_seed, help="Wählt einen neuen Zufalls-Seed für die Instanz in Experiment 1.")
    st.markdown("**Experiment 5: Gebinde (Frobenius)**")
    klasse_text = st.radio("Größe der Gebinde", C.KLASSEN_WAHL, key="klasse_radio",
                           help="Klasse „groß“: das Restklassenverfahren braucht in Python über eine Sekunde, darum steht F dort aus der eingefrorenen Messung; Kern und Sondierlösung rechnet die Demo live.")
    ngeb = st.slider("Zahl der Gebinde", *bounds("ngeb_slider"), key="ngeb_slider", help="So viele verschiedene Packungsgrößen (ggT 1).")
    gnr = st.slider("Instanz Nr.", *bounds("gnr_slider"), key="gnr_slider", help="Es gibt je Klasse und Zahl der Gebinde vier gemessene Instanzen (Nr. 0 bis 3).")

ziel = C.ZIEL_NAME[ziel_text]
amax = C.AMAX_WERT[amax_text]
klasse = C.KLASSEN_NAME[klasse_text]
sync_query_params({"m_slider": int(m), "ziel_radio": ziel_text, "amax_radio": amax_text, "seed_input": int(seed), "klasse_radio": klasse_text,
                   "ngeb_slider": int(ngeb), "gnr_slider": int(gnr)})

# --- Experiment 1: die Wand ---------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🔬 Experiment 1: die Wand ist die Zeilenzahl m")
a = _analyse(int(m), ziel, amax, int(seed))
st.caption(f"Live: eine erfundene Instanz mit m = {m}, n = {a.n}, Ziel „{'geplant' if ziel == 'geplant' else 'Cornuéjols'}“, Einträge 0 … {amax}, Zufalls-Seed {int(seed)}. "
           "Die Löser (HiGHS, CP-SAT) rechnen hier nicht: ihre Zahlen stehen unten eingefroren.")
if a.fehler is None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Variablen n", V.zahl(a.n))
    c2.metric("Kern: Zeilen", V.zahl(a.kerndimension), delta=f"größter Eintrag {V.zahl(a.max_kern)} gegen {V.zahl(a.max_A)} in A", delta_color="off",
              help="Der Kern von A nach LLL des Gitters mit n + 1 Zeilen (δ = 99/100).")
    c3.metric("Lösungen (exakt gezählt)", "nur eingefroren" if a.anzahl is None else V.zahl(a.anzahl), help="Meet-in-the-Middle: Teilsummen beider Hälften der Variablen.")
    c4.metric("Aufzählknoten", "nur eingefroren" if a.enum_knoten is None else V.knoten_text(a.enum_knoten, a.enum_abgebrochen),
              help="Knoten der Gitteraufzählung (Zählregel von Stück 2); nie mit HiGHS-Knoten vergleichbar.")
    if a.anzahl is not None:
        zeilen = []
        zeilen.append({"Verfahren": "Brute Force", "Einheit": "Belegungen (2ⁿ)", "Zahl": V.zahl(2 ** a.n) if a.brute is not None else f"2^{a.n}, nicht gerechnet",
                       "Lösungen": "–" if a.brute is None else V.zahl(a.brute)})
        zeilen.append({"Verfahren": "Meet-in-the-Middle", "Einheit": "Teilsummen", "Zahl": V.zahl(a.teilsummen), "Lösungen": V.zahl(a.anzahl)})
        zeilen.append({"Verfahren": "Tiefensuche mit Summenschranken", "Einheit": "Knoten", "Zahl": V.knoten_text(a.dfs[1], a.dfs[2]),
                       "Lösungen": ("mindestens " if a.dfs[2] else "") + V.zahl(a.dfs[0])})
        zeilen.append({"Verfahren": "Aufzählung im Kerngitter", "Einheit": "Aufzählknoten", "Zahl": V.knoten_text(a.enum_knoten, a.enum_abgebrochen),
                       "Lösungen": "–" if a.enum_loesungen is None else V.zahl(len(a.enum_loesungen))})
        _dataframe(zeilen)
        st.caption("Jede Zeile hat ihre eigene Einheit; es gibt keine Rangfolge. Brute Force live bis n = 20, die anderen bis m = 4.")
    with st.expander("Zeilen, Kern und Sondierlösung"):
        st.markdown("**A | d (gegeben)**")
        st.dataframe([list(z) + [dd] for z, dd in zip(a.A, a.d)], hide_index=True)
        st.markdown(f"**Sondierlösung** x₀ = {list(a.x0)}; **Kern** ({a.kerndimension} Zeilen, die ersten drei): {[list(z) for z in a.kern[:3]]} …")
        if a.loesung_bsp is not None:
            st.markdown(f"**Eine Lösung** (exakt gegen A x = d geprüft): x = {list(a.loesung_bsp)}")
kind, text = V.verdict_instanz(a)
st.markdown("### ❓ Kernfrage: Was zählt jedes Verfahren auf dieser Instanz?")
getattr(st, kind)(text)

st.markdown("### Löser und Aufzählung auf 40 Instanzen je m (eingefroren)")
vers = FZ.versionen()
st.caption(f"Instanzen: je m 20 Cornuéjols- und 20 geplante, Einträge 0 … 99, Messseeds ab 10 600 000. HiGHS (scipy {vers['scipy']}, Presolve an) und CP-SAT (OR-Tools {vers['ortools']}), je ein Thread, "
           f"{V.zahl(ges[4]['limit_s'], 0)} s Limit (m = 3: {V.zahl(ges[3]['limit_s'], 0)} s), **Variablen immer beschränkt**; nach der Umformulierung mit δ = 99/100. "
           "Jede Antwort wird gegen die exakte Zählung geprüft, jede gefundene Lösung exakt gegen A x = d. „Am Limit“ heißt nicht entschieden.")
st.markdown("**Tabelle 1: entschieden innerhalb des Limits** (Instanzen)")
_dataframe([{"m": r["m"], "n": r["n"], "Gruppe": V.GRUPPEN_NAME[r["gruppe"]], "Instanzen": r["instanzen"], "HiGHS direkt": r["highs_direkt"], "HiGHS umformuliert": r["highs_umf"],
             "CP-SAT direkt": r["cpsat_direkt"], "CP-SAT umformuliert": r["cpsat_umf"], "Aufzählung im Gitter": r["aufz"]} for r in tab1])
st.plotly_chart(entscheidungsbild(ges), width="stretch", key="bild_entscheidung")
st.markdown("**Tabelle 2: Aufwand je Verfahren in seiner eigenen Einheit** (Median [Maximum] über die entschiedenen Läufe; Zeiten: Median über alle Läufe, Größenordnung)")
_dataframe([{"m": r["m"], "Gruppe": V.GRUPPEN_NAME[r["gruppe"]], "HiGHS-Knoten direkt": V.zelle(r["highs_direkt"]), "HiGHS-Knoten umformuliert": V.zelle(r["highs_umf"]),
             "CP-SAT-Verzweigungen direkt": V.zelle(r["cpsat_direkt"]), "CP-SAT-Verzweigungen umformuliert": V.zelle(r["cpsat_umf"]),
             "Aufzählknoten": V.zelle(r["aufz"]), "HiGHS-Zeit direkt (s)": V.zeit_zelle(r["zeit_highs_direkt"], r["limit_s"]),
             "HiGHS-Zeit umformuliert (s)": V.zeit_zelle(r["zeit_highs_umf"], r["limit_s"]),
             "LLL-Zeit (s)": V.zahl(r["zeit_lll"], 3), "Aufzählzeit (s)": V.zahl(r["zeit_enum"], 3)} for r in tab2])
st.caption("HiGHS-Knoten, CP-SAT-Verzweigungen und Aufzählknoten haben verschiedene Zähleinheiten und werden nie nebeneinander gelesen. Der Knotenfaktor zeigt nicht die Beschleunigung: "
           "der umformulierte LP kostet je Knoten mehr, darum steht die Zeit daneben.")
kind, text = V.verdict_wand(int(m), ges)
getattr(st, kind)(text)
kind, text = V.verdict_geplant_gegenfall(split, 3)
getattr(st, kind)(text)

# --- Experiment 2: kleine Koeffizienten ----------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🔬 Experiment 2: Gegenfall kleine Koeffizienten (0 … 9)")
kl = _klein_live()
kleinzeilen = FZ.klein()
st.caption(f"Live: m = {C.LIVE_KLEIN_M} (n = 20), je {C.LIVE_KLEIN_REPS} Instanzen, exakt gezählt. Eingefroren: m = 3, 4, 5 mit je 6 Instanzen je Ziel und HiGHS; "
           "verglichen werden nur „geplant 0 … 9“ gegen „geplant 0 … 99“ (beide zulässig).")
_dataframe([{"Einträge": f"0 … {am}", "Ziel": "Cornuéjols" if zl == "cornuejols" else "geplant", "Instanzen": kl[(am, zl)]["instanzen"], "zulässig": kl[(am, zl)]["zulaessig"],
             "Lösungszahl, Median": V.zahl(kl[(am, zl)]["median_loesungen"], 1), "Lösungszahl, Maximum": V.zahl(kl[(am, zl)]["maximum"])}
            for am in (99, 9) for zl in I.ZIELE])
_dataframe([{"m": mm, "Instanzen (geplant, 0 … 9)": len([r for r in kleinzeilen if r["m"] == mm and r["ziel"] == "geplant"]),
             "HiGHS direkt entschieden": sum(1 for r in kleinzeilen if r["m"] == mm and r["ziel"] == "geplant" and r["highs_direkt"]["urteil"] == "richtig"),
             "HiGHS-Knoten direkt, Median": V.knoten_text(V.median([r["highs_direkt"]["knoten"] for r in kleinzeilen if r["m"] == mm and r["ziel"] == "geplant" and r["highs_direkt"]["urteil"] == "richtig"] or [0])),
             "HiGHS umformuliert entschieden": sum(1 for r in kleinzeilen if r["m"] == mm and r["ziel"] == "geplant" and r.get("highs_umf") and r["highs_umf"]["urteil"] == "richtig"),
             "HiGHS-Knoten umformuliert, Median": V.knoten_text(V.median([r["highs_umf"]["knoten"] for r in kleinzeilen if r["m"] == mm and r["ziel"] == "geplant" and r.get("highs_umf") and r["highs_umf"]["urteil"] == "richtig"] or [0]))}
            for mm in (3, 4, 5)])
kind, text = V.verdict_klein(kl, kleinzeilen)
getattr(st, kind)(text)

# --- Experiment 3: zulässig oder nicht -------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🔬 Experiment 3: zulässig oder unzulässig?")
zl_live = _zul_live()
zul_rows = FZ.zulaessig()
st.caption("Cornuéjols-Instanzen (d = ⌊Zeilensumme ÷ 2⌋), Einträge 0 … 99, jede Instanz exakt gezählt. m = 2 und 3 rechnet die Demo live (300 Instanzen), m = 4 (200) und m = 5 (60) stehen eingefroren; "
           "die Zahlen sind dieselben, weil dieselben Zufalls-Seeds gelten. Intervall: 95 %, nach Wilson.")
_dataframe([{"m": r["m"], "n": r["n"], "Instanzen": r["instanzen"], "zulässig": r["zulaessig"], "Anteil": V.prozent(r["zulaessig"], r["instanzen"]),
             "Intervall (%)": f"{V.zahl(V.wilson(r['zulaessig'], r['instanzen'])[0], 1)} bis {V.zahl(V.wilson(r['zulaessig'], r['instanzen'])[1], 1)}",
             "Quelle": "live" if r["m"] in zl_live else "eingefroren",
             "Lösungszahl der zulässigen (Median)": V.zahl(V.median(r["loesungszahlen"]) or 0, 1) if r["loesungszahlen"] else "–"} for r in zul_rows])
kind, text = V.verdict_zulaessig(zul_rows)
getattr(st, kind)(text)

# --- Experiment 4: Reichweite der Aufzählung -------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🔬 Experiment 4 (eingefroren): wie weit reicht die Aufzählung?")
st.caption(f"Aufzählung im Kerngitter mit der Zählregel von Stück 2 (Python, δ = 99/100). m = 3 bis 5: alle {sum(g['instanzen'] for g in ges.values())} Instanzen der Hauptmessung, Knotendeckel {V.zahl(FZ.daten()['enum_limit'])}; "
           f"m = 6 und 7: je 3 Cornuéjols-Instanzen, Deckel {V.zahl(FZ.daten()['enum_limit_grenze'])} Knoten. Zeit: lokal; auf dem Server etwa dreifach (Planungsannahme). BKZ gehört zu Stück 3 der Linie.")
st.plotly_chart(aufzaehlbild(split, grenze), width="stretch", key="bild_aufzaehlung")
_dataframe([{"m": r["m"], "n": r["n"], "Gruppe": V.GRUPPEN_NAME[r["gruppe"]], "Instanzen": r["instanzen"], "Aufzählknoten, Median [Maximum]": V.zelle(r["aufz"]),
             "Aufzählzeit, Median (s)": V.zahl(r["zeit_enum"], 3), "LLL-Zeit, Median (s)": V.zahl(r["zeit_lll"], 3)} for r in tab2] +
            [{"m": mm, "n": 10 * (mm - 1), "Gruppe": "Cornuéjols (Deckel)", "Instanzen": len([r for r in grenze if r["m"] == mm]),
              "Aufzählknoten, Median [Maximum]": f"{sum(1 for r in grenze if r['m'] == mm and not r['abgebrochen'])} von {len([r for r in grenze if r['m'] == mm])} fertig; Deckel {V.zahl(FZ.daten()['enum_limit_grenze'])}",
              "Aufzählzeit, Median (s)": V.zahl(V.median([r["enum_zeit"] for r in grenze if r["m"] == mm]), 1), "LLL-Zeit, Median (s)": V.zahl(V.median([r["ahl_zeit"] for r in grenze if r["m"] == mm]), 2)}
             for mm in sorted({r["m"] for r in grenze})])
kind, text = V.verdict_reichweite(int(m), split, grenze)
getattr(st, kind)(text)

# --- Experiment 5: Frobenius -----------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🔬 Experiment 5: Reiter Gebinde (Frobenius-Zahl)")
st.markdown(
    "Gebinde der Größen a₁ < … < a_k (ggT 1): die **Frobenius-Zahl** F ist die größte Stückzahl, die sich nicht als Summe bestellen lässt. Das ist dieselbe Aufgabe mit **einer** Gleichung a·x = g und x ≥ 0: "
    "„lässt sich g bestellen?“. Kern und Sondierlösung entstehen wie bei Market Split."
)
sieb_F, sieb_nicht = FR.sieb([6, 9, 20], 200)
rk_h = FR.restklassen([6, 9, 20])
kh, xh = FR.kern_und_sonde([6, 9, 20], 44)
st.markdown(f"**Handbeispiel 6, 9, 20:** Sieb bis 200: größte nicht bestellbare Stückzahl **{sieb_F}**, {len(sieb_nicht)} nicht bestellbare Zahlen. Restklassenverfahren (kürzeste bestellbare Menge je Rest modulo 6): "
            f"{', '.join(str(v) for v in rk_h.dist)}, F = {max(rk_h.dist)} − 6 = {rk_h.F} ({rk_h.pops} Heap-Pops). Für g = 44: Kern {[list(z) for z in kh]}, Sondierlösung {xh}, "
            f"{FR.bestellungen([6, 9, 20], 44)} Bestellungen (24 + 20 und 6 + 18 + 20); für g = 43: {FR.bestellungen([6, 9, 20], 43)}.")
st.plotly_chart(restklassenbild([6, 9, 20], rk_h.dist), width="stretch", key="bild_restklassen")
ga = _gebinde(klasse, int(ngeb), int(gnr))
st.caption(f"Eingestellt: Klasse „{klasse_text}“, {int(ngeb)} Gebinde, Instanz Nr. {int(gnr)} (Seed {ga.seed}). Gebinde: {', '.join(V.zahl(v) for v in ga.a)}.")
if ga.live_F:
    st.markdown(f"Restklassenverfahren live: F = {V.zahl(ga.F)} nach {V.zahl(ga.pops)} Heap-Pops, {V.zahl(ga.nicht_bestellbar)} nicht bestellbare Zahlen.")
else:
    st.markdown(f"F = {V.zahl(ga.F)} stammt aus der eingefrorenen Messung (Restklassenverfahren, mehr als {C.LIVE_GEBINDE_A_MAX:,} Reste); Kern und Sondierlösung rechnet die Demo live.".replace(",", "."))
row = next((r for r in frob if r["klasse"] == klasse and r["n"] == int(ngeb) and r["nr"] == int(gnr)), None)
if row is not None:
    def _antwort(feld):
        x = row.get(feld)
        return "–" if x is None else {"richtig": "entschieden", "limit": "am Limit", "falsch": "FALSCH"}[x["urteil"]]
    _dataframe([{"g": tag_name, "HiGHS direkt": _antwort("highs_direkt_" + tag), "CP-SAT direkt": _antwort("cpsat_direkt_" + tag), "HiGHS umformuliert": _antwort("highs_umf_" + tag)}
                for tag, tag_name in (("F", "g = F (nicht bestellbar)"), ("F1", "g = F + 1 (bestellbar)"))])
    st.caption(f"Eingefroren, 5 s, ein Thread; Restklassenverfahren {V.zahl(row['rk_pops'])} Heap-Pops.")
kind, text = V.verdict_gebinde(ga, fz, klasse)
getattr(st, kind)(text)

# --- Grenzen -----------------------------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🚧 Wo die Annahmen enden")
sens = FZ.sens()
sens_ok = sum(r["gelungen"] for r in sens)
sens_n = sum(r["instanzen"] for r in sens)
sens_zellen = len(sens)
sens_paare = ", ".join(f"({a}, {b})" for a, b in sorted({(r["e1"], r["e2"]) for r in sens}))
z5 = next(r for r in zul_rows if r["m"] == 5)
z5_lo, z5_hi = V.wilson(z5["zulaessig"], z5["instanzen"])
mitm5 = V.median([r["mitm_zeit"] for r in split if r["m"] == 5])
st.markdown(
    f"""
| Aussage | Was gilt, und was nicht | Gemessen in |
|---|---|---|
| **„Löser scheitern an Market Split.“** | Gilt für **diese zwei Löser, einen Thread, {V.zahl(g4['limit_s'], 0)} s, die Feststellung** und diese Koeffizienten. Nach der Literatur (Lesestufe K bis S, nicht am Original geprüft) ist die Optimierungsform `markshare_5_0` aus MIPLIB „easy“ (höchstens eine Stunde mit bis zu 16 Threads), also mit Fehlschlägen bei 10 s und einem Thread vereinbar; das ist nicht die Feststellung dieser Demo und zu welchem m Standardlöser scheitern, ist hier nicht gemessen; andere Einstellungen können das Bild ändern. | Experiment 1 |
| **„Die Umformulierung löst Market Split.“** | Bei m = 4 entscheiden beide Löser alle {g4['instanzen']} Instanzen; bei m = 5 nicht ({g5['highs_umf']} von {g5['instanzen']} mit HiGHS, {g5['cpsat_umf']} mit CP-SAT). | Experiment 1 |
| **„Gitterverfahren schlagen alle anderen.“** | Meet-in-the-Middle entscheidet m = 5 ohne Gitter (Median {V.zahl(mitm5, 1)} s als Größenordnung, 2^20 Teilsummen je Hälfte); Schroeppel–Shamir auf GPU kommt nach der Literatur (Lesestufe K) weiter. Bei m = 6 und 7 endete die Aufzählung in {sum(1 for r in grenze if r['abgebrochen'])} von {len(grenze)} Läufen (je 3 Instanzen) am Deckel von {V.zahl(FZ.daten()['enum_limit_grenze'])} Knoten. | Experiment 1 und 4 |
| **„Market Split ist meist unzulässig.“** | Der Anteil zulässiger Instanzen steigt mit m (Experiment 3). Bei m ≤ 4 sind die Cornuéjols-Instanzen überwiegend unzulässig; bei m = 5 sind {z5['zulaessig']} von {z5['instanzen']} zulässig (Intervall {V.zahl(z5_lo, 1)} bis {V.zahl(z5_hi, 1)} %), das ist nicht entschieden. Nur für das Ziel „Cornuéjols“; „geplant“ ist immer zulässig. | Experiment 3 |
| **„Mit kleinen Koeffizienten bringt die Umformulierung nichts.“** | Sie wird weniger nötig, aber nicht überflüssig (Experiment 2). | Experiment 2 |
| **„Frobenius braucht Gitter.“** | Nein: das Restklassenverfahren entscheidet F und „geht g?“ ohne Gitter. | Experiment 5 |
| **„Die Gewichte N₁, N₂ sind ein Parameter.“** | Die Trennung in Kern und Sondierlösung gelang in {sens_ok} von {sens_n} Läufen ({sens_zellen} Zellen aus 3 Werten von m und 7 Paaren (e₁, e₂) mit N₁ = 2^e₁, N₂ = 2^e₂: {sens_paare}); das ist keine Aussage über beliebige Gewichte. | `mks_eingefroren.json` |
"""
)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(
        f"""
* **Eigene Messung:** alle Instanzen sind erfunden und stammen aus der Familie von Cornuéjols und Dawande (Einträge gleichverteilt) oder sind „geplant“; die Löser stehen mit Version und Einstellung in der Datei (scipy {vers['scipy']}, OR-Tools {vers['ortools']}); andere Versionen können anders ausgehen.
* **Zähleinheiten:** HiGHS-Knoten (bei „unzulässig“ über die private Schnittstelle von scipy), CP-SAT-Verzweigungen, Aufzählknoten, Knoten der Tiefensuche und Teilsummen haben verschiedene Einheiten; die App stellt sie nie nebeneinander. Zeiten sind Größenordnungen eines belasteten Rechners.
* **Fallzahlen:** je m {g4['instanzen']} Instanzen (m = 3: {ges[3]['instanzen']}), Anteile mit Zähler und Nenner; bei m = 5 bis zu {g5['instanzen']}. Längeres Limit (60 s) nur auf einer kleinen Teilmenge.
* **Löser:** ein Thread, Feststellung statt Optimierung; HiGHS stürzt mit freien ganzzahligen Variablen ab (Zugriffsverletzung), darum sind alle Variablen beschränkt. Kein Löser ist hier die Wahrheit.
* **Aufzählung:** zählt **alle** Lösungen; „beim ersten Blatt stoppen“ ist nicht gemessen. Pures Python, auf dem Server etwa dreimal langsamer (Planungsannahme, nicht gemessen).
* **Literatur:** Cornuéjols/Dawande, Aardal/Hurkens/Lenstra und Wassermann sind nur über Kurzfassungen oder Suchtreffer gelesen; vor einer Veröffentlichung am Original prüfen.
* **Nicht gezeigt:** die Optimierungsform, Schroeppel–Shamir, GPU-Zahlen, andere Einstellungen von HiGHS oder CP-SAT, BKZ (Stück 3), Kryptografie.
        """
    )

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/market-split-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind eine Matrix A mit Einträgen 0 bis 99 und ein Zielvektor d. Gesucht ist ein Vektor x aus Nullen und Einsen mit A x = d, oder die Feststellung, dass es keinen gibt.

| Symbol | Bedeutung |
|---|---|
| $A$, $d$ | m Gleichungen, n = 10 (m − 1) Variablen; rechte Seite d |
| $x$ | Verteilung auf zwei Seiten: jeder Eintrag x_j ist 0 oder 1 |
| $x_0$ | Sondierlösung: ganzzahlig mit A x₀ = d |
| $z_k$ | Zeilen des Kerns: A z_k = 0 |
| $N_1$, $N_2$ | Gewichte der Umformulierung, 2¹⁰ und 2²⁰ |
| $\delta$ | LLL-Parameter, hier 99/100 |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/market-split-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Gegeben:** $A \in \mathbb{Z}_{\ge 0}^{m \times n}$, $d \in \mathbb{Z}^m$ mit $n = 10(m-1)$. **Gesucht:** $x \in \{0,1\}^n$ mit $A x = d$ (Feststellung). Cornuéjols: $d_i = \lfloor \sum_j a_{ij} / 2 \rfloor$; geplant: $d = A x^*$.

**Gitter.** $L(B) = \{\sum_i c_i b_i : c \in \mathbb{Z}^k\}$ für Basisvektoren $b_1, \dots, b_k$ (die Zeilen von $B$).

**Umformulierung (Aardal, Hurkens, Lenstra).** Mit $N_1 = 2^{10}$, $N_2 = 2^{20}$ hat das Gitter die Basiszeilen $(e_j \mid 0 \mid N_2 a_j)$, $j = 1, \dots, n$, und $(0 \mid N_1 \mid -N_2 d)$. Nach der LLL-Reduktion haben $n - m$ Zeilen nur Nullen
im Rest ($z_k$ mit $A z_k = 0$), eine Zeile hat $\pm N_1$ in der mittleren Spalte (Sondierlösung $x_0$ mit $A x_0 = d$). Dann ist $\{x \in \mathbb{Z}^n : A x = d\} = \{x_0 + \sum_k \lambda_k z_k : \lambda \in \mathbb{Z}^{n-m}\}$,
sofern die $z_k$ den ganzen ganzzahligen Kern erzeugen.

**Abstandsbild.** Für $x \in \mathbb{Z}^n$ gilt $\lVert x - \tfrac12 \mathbf{1} \rVert^2 = \tfrac{n}{4} + \sum_j x_j (x_j - 1)$ mit geraden Summanden $x_j (x_j - 1) \in \{0, 2, 6, \dots\}$. Der Abstand ist also genau $\tfrac{n}{4}$ für $x \in \{0,1\}^n$ und sonst mindestens $\tfrac{n}{4} + 2$.
Die Aufzählung im Kerngitter um $\tfrac12 \mathbf{1} - x_0$ mit Radius$^2$ $\tfrac{n}{4} + \tfrac12$ findet deshalb genau die 0/1-Lösungen: **jedes Blatt ist eine Lösung**.

**Reduktion.** LLL: $|\mu_{ij}| \le \tfrac12$ und $\lVert b_k^* \rVert^2 \ge (\delta - \mu_{k,k-1}^2) \lVert b_{k-1}^* \rVert^2$ mit $\delta = 99/100$; Zähleinheit sind die Vertauschungen.

**Frobenius.** Für Gebinde $a_1 < \dots < a_k$ mit $\gcd = 1$ ist $F = \max_r \mathrm{dist}(r) - a_1$, wobei $\mathrm{dist}(r)$ die kleinste bestellbare Menge mit Rest $r$ modulo $a_1$ ist (Dijkstra über die Reste);
es gilt $F \le (a_1 - 1)(a_k - 1) - 1$ (Schur). $g$ lässt sich bestellen genau dann, wenn $\mathrm{dist}(g \bmod a_1) \le g$.

**Literatur** (nicht am Original geprüft; Lesestufen K, S oder G in `QUELLEN.md` der Linienplanung, vor einer Veröffentlichung am Original prüfen): G. Cornuéjols, M. Dawande, *A class of hard small 0-1 programs*, IPCO 1998;
K. Aardal, C. Hurkens, A. K. Lenstra, *Solving a system of linear Diophantine equations with lower and upper bounds on the variables*, Math. of OR 25 (2000); A. K. Lenstra, H. W. Lenstra Jr., L. Lovász, *Factoring polynomials with rational coefficients*, Math. Annalen 261 (1982).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html). "
    "Teil der Linie Gitterreduktion erklärt."
)

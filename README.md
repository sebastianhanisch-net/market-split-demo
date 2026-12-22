# Schwere Gleichungssysteme: Market Split – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-market-split-demo.streamlit.app/)** (Adresse ab dem Deploy; bis dahin lokal mit `streamlit run app.py`)

Stück 6 der Linie **Gitterreduktion erklärt** in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (Bereich Kombinatorik). Die Kernfrage lautet: **Was bringt die Umformulierung nach Aardal, Hurkens und Lenstra einem Löser, und was die Aufzählung im Gitter, wenn das System m Gleichungen mit 0/1-Variablen hat?**

**Gitter** heißt hier: die Menge aller ganzzahligen Kombinationen von Basisvektoren (kein Raster). **LLL** ist die Reduktion nach Lenstra, Lenstra und Lovász (nicht das Lovász Local Lemma). Jeder Satz mit einer Zahl nennt sein δ; die Vorgabe der Linie ist δ = 99/100.

## Warum dieses Problem

Market Split (Cornuéjols und Dawande): m Gleichungen A x = d mit x ∈ {0, 1}ⁿ, n = 10 (m − 1), Einträge von A in 0 … 99. Jede Gleichung allein ist bei Einträgen bis 99 leicht (ein Teilsummenproblem); zusammen sind sie für Verzweigungslöser schon bei wenigen Zeilen schwer (in dieser Messung ab m = 4); die lineare Relaxation schneidet fast nichts ab (Deutung nach Cornuéjols und Dawande, nicht gemessen). Die Umformulierung ersetzt A x = d durch ein Gitter: eine reduzierte Basis liefert eine Sondierlösung x₀ und eine kurze Basis des Kerns von A, alle ganzzahligen Lösungen sind x₀ + Σ λₖ zₖ, und die 0/1-Bedingung wird zu einem Abstand im Gitter. Das Handbeispiel (m = 2, n = 5, A = (3 5 2 6 4 | 4 1 5 2 3), d = (11, 11)): genau **eine** Lösung (1, 0, 1, 1, 0), gefunden mit **3 Aufzählknoten**, die Tiefensuche mit Summenschranken zählt dafür 23 Knoten (andere Einheit).

## Modell

* **Aufgabe:** A x = d, x ∈ {0, 1}ⁿ, n = 10 (m − 1), m = 2 … 5 in der App (m = 6 und 7 nur eingefroren). Ziel „Cornuéjols“: d_i = ⌊Σ_j a_ij ÷ 2⌋ (oft ohne Lösung); Ziel „geplant“: d = A x* mit zufälligem x* (mindestens eine Lösung); Einträge 0 … 99, als Gegenfall 0 … 9.
* **Umformulierung (AHL):** Basis (e_j | 0 | N₂ a_j) und (0 | N₁ | −N₂ d) mit N₁ = 2¹⁰, N₂ = 2²⁰ (Frobenius: 2²⁴), LLL mit δ = 99/100. Von den n + 1 Zeilen haben n − m nur Nullen im Rest (Kern von A), eine hat ±N₁ in der mittleren Spalte (Sondierlösung). Die Trennung wird geprüft (sonst „Trennung misslungen“).
* **Aufzählung:** Für ganzzahliges x ist |x − ½·1|² = n ÷ 4 + Σ x_j (x_j − 1), jeder Summand ist 0 für x_j ∈ {0, 1} und sonst mindestens 2. Alle Gitterpunkte im Radius² n ÷ 4 + ½ um ½·1 sind also 0/1-Punkte. Das Kerngitter hat nur n − m Dimensionen; der Teil des Ziels senkrecht zum Kern (Quadrat c, exakt in Brüchen) zählt bei jedem Punkt gleich und wird vom Radius abgezogen: **Radius² n ÷ 4 + ½ − c**. Jedes Blatt ist dann eine Lösung, wenn die Kernzeilen den ganzen ganzzahligen Kern erzeugen; jede gelieferte Lösung wird zusätzlich exakt gegen A x = d geprüft. Zähleinheit: Knoten nach der Zählregel von `mks_enum.py` (Stück 2).
* **Wahrheit:** exakte Zählung durch Meet-in-the-Middle (`mks_exakt.py`), gegen Brute Force (n ≤ 22) und eine Tiefensuche geprüft. **Löser** (nur eingefroren, nie die Wahrheit): HiGHS (scipy 1.18.1, private Schnittstelle, Presolve an, ein Thread) und CP-SAT (OR-Tools 9.15, ein Worker), immer mit beschränkten Variablen, 10 s Limit (m = 3: 20 s). Jede Antwort wird gegen die Zählung geprüft, jede gefundene Lösung exakt gegen A x = d.
* **Zähleinheiten, nie nebeneinander gelesen:** HiGHS-Knoten, CP-SAT-Verzweigungen, Aufzählknoten, Knoten der Tiefensuche, Teilsummen, Belegungen 2ⁿ, LLL-Vertauschungen. Zeiten sind Größenordnungen eines belasteten Rechners.
* **Gebinde (Frobenius):** Gebinde a₁ < … < a_k mit ggT 1; die größte nicht bestellbare Stückzahl F und „lässt sich g bestellen?“ mit einer Gleichung a·x = g, x ≥ 0. Restklassenverfahren (Dijkstra über die Reste modulo a₁), Sieb als zweiter Weg, Schranke von Schur; dieselbe Umformulierung (Kern und Sondierlösung) für g = F und g = F + 1.
* **Zufalls-Seeds:** die App rechnet mit Seeds bis 999 999 (Standard 35); die Messung nutzt Seeds ab 10 600 000 (Schema in `mks_instanz.py`; Grenze ab Block 2 000, Empfindlichkeit Block 3 000, Zulässigkeit ab 10 680 000, Gebinde ab 10 675 000).

## Methodik

1. **Experiment 1, die Wand (live bis m = 4, m = 5 nur die Umformulierung):** Zahl der entschiedenen Aufgaben je Verfahren, 20 Cornuéjols- und 20 geplante Instanzen je m (m = 3, 4, 5), eingefroren; dazu eine Instanz live mit allen Verfahren in je eigener Einheit.
2. **Experiment 2, kleine Koeffizienten:** live m = 3 mit je 100 Instanzen (Lösungszahlen, beide Obergrenzen nebeneinander) und eingefroren je 6 Instanzen mit m = 3, 4, 5.
3. **Experiment 3, zulässig oder nicht:** Anteil zulässiger Cornuéjols-Instanzen, live m = 2 und 3 (300 Instanzen), eingefroren m = 4 (200) und m = 5 (60), Intervall nach Wilson.
4. **Experiment 4, Reichweite der Aufzählung:** m = 3 bis 5 über alle 120 Instanzen der Hauptmessung, m = 6 und 7 mit je 3 Instanzen am Knotendeckel.
5. **Experiment 5, Gebinde:** Handbeispiel 6, 9, 20; Zufallsgebinde der Klassen „mittel“ (Größen 2 000 bis 20 000, F live) und „groß“ (100 000 bis 1 000 000, F nur eingefroren, Kern und Sondierlösung live), je 4 bis 6 Gebinde, 4 Instanzen, 5 s je Löser.
6. **Empfindlichkeit:** die Gewichte N₁ = 2^e₁, N₂ = 2^e₂ in 7 Paaren, je m = 3, 4, 5 mit 6 Instanzen.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen stehen in `tests/test_claims.py` (live gerechnet oder aus `mks_eingefroren.json`, erzeugt von `tools/mks_make_tables.py`); jede Zahl hat dort ihren Test (Spalte „Zahl → Test“).

| Frage | Befund (δ = 99/100) | Zahl → Test |
|---|---|---|
| Handbeispiel | genau 1 Lösung (1, 0, 1, 1, 0), 3 Aufzählknoten, 23 Knoten der Tiefensuche; Kern mit 3 Zeilen, Gram-Determinante 2349 | `test_handbeispiel` (exakt) |
| Handbeispiel ohne Lösung | d′ = (11, 12): keine Lösung, 17 Knoten der Tiefensuche; nächster Gitterpunkt im Abstand² 21/4 | `test_handbeispiel` (exakt) |
| m = 3 (40 Instanzen, 20 s) | HiGHS und CP-SAT entscheiden direkt alle 40, umformuliert alle 40, die Aufzählung 40 | `test_wand` |
| m = 4 (40 Instanzen, 10 s) | direkt: HiGHS 5 von 40, CP-SAT 11 von 40; umformuliert beide 40 von 40; Aufzählung 40 von 40 | `test_wand` |
| m = 4, Cornuéjols (20) | direkt 0 von 20 für beide Löser, umformuliert 20 von 20 | `test_wand` |
| m = 5 (40 Instanzen, 10 s) | direkt: beide 0 von 40; umformuliert HiGHS 17 von 40, CP-SAT 12 von 40; Aufzählung 40 von 40 | `test_wand` |
| m = 5, Cornuéjols (20) | umformuliert HiGHS 1 von 20, CP-SAT 1 von 20; Aufzählung 20 von 20 | `test_wand` |
| Antworten der Löser | keine einzige Antwort widersprach der exakten Zählung; die Aufzählung zählte in allen 120 Instanzen genau so viele Lösungen wie die Zählung | `test_wand` |
| Geplant, m = 3 | HiGHS braucht umformuliert weniger Knoten in 19, gleich viele in 1, mehr in 0 von 20 Instanzen; direkt war schon alles entschieden | `test_wand` |
| Aufzählung | Median der Aufzählknoten m = 3: 50 (Maximum 66), m = 4: 2.122,5 (5.141), m = 5: 226.844 (520.658); m = 6 und m = 7: 0 von je 3 Läufen fertig bei Deckel 3.000.000 Knoten | `test_reichweite` |
| Meet-in-the-Middle | m = 5: Median 2,0 s (2²⁰ Teilsummen je Hälfte), m = 4: 0,02 s (Größenordnungen auf dem belasteten Rechner): ohne Gitter möglich | `test_reichweite` |
| Zulässig (Cornuéjols) | m = 2: 9 von 300; m = 3: 22 von 300; m = 4: 35 von 200; m = 5: 24 von 60 | `test_zulaessig` |
| Kleine Koeffizienten | m = 3, je 100: Cornuéjols zulässig 100 von 100 bei 0 … 9 gegen 2 von 100 bei 0 … 99; Lösungszahl geplant im Median 26,5 gegen 1,0; m = 5 geplant 0 … 9: HiGHS direkt 6 von 6 (Median 582 Knoten; nur 6 Instanzen, alle zulässig, mit vielen Lösungen) | `test_klein` |
| Kleine Koeffizienten, Aufzählung | m = 5 mit 0 … 9: die Aufzählung bricht in 11 von 12 Instanzen am Deckel von 2.000.000 Knoten ab, die Zählung findet dort 1.872 bis 73.429 Lösungen (sie zählt alle, nicht nur eine) | `test_klein_aufzaehlung_am_deckel` |
| Empfindlichkeit | die Trennung gelang in 126 von 126 Läufen (21 Zellen aus 3 m und 7 Paaren N₁, N₂), größter Kerneintrag 3; Paare (e₁, e₂) mit N₁ = 2^e₁, N₂ = 2^e₂: (1, 20), (5, 5), (10, 5), (10, 10), (10, 20), (10, 30), (20, 20), keine Aussage über beliebige Gewichte | `test_sens` |
| Gebinde, Handbeispiel | 6, 9, 20: F = 43, 22 nicht bestellbare Zahlen, 6 Heap-Pops, 44 lässt sich auf 2 Arten bestellen, 43 nicht | `test_gebinde` (exakt) |
| Gebinde, Löser | g = F, Klasse „mittel“: HiGHS direkt 10 von 12, CP-SAT 12 von 12, HiGHS umformuliert 12 von 12; Klasse „groß“: HiGHS direkt 0 von 12, CP-SAT 12, umformuliert 12; g = F + 1: groß HiGHS direkt 8 von 12 | `test_gebinde` |
| Lauf mit 60 s | m = 5, 3 Cornuéjols- und 3 geplante Instanzen, nur nach der Umformulierung: HiGHS entscheidet 6 von 6 (der längste Lauf 25,8 s), CP-SAT 4 von 6; mit 10 s waren es bei denselben 6 Instanzen HiGHS 2 von 6 und CP-SAT 1 von 6 | `test_lang` |

## Abweichungen vom Plan

* **Radius der Aufzählung:** der Plan nennt Radius² n ÷ 4 + ½. Das gilt nur, wenn das Ziel im Kern liegt; sonst ist der Radius um den Anteil senkrecht zum Kern (c) zu kürzen (das Handbeispiel des Plans rechnet so, die Vormessung nicht). Ohne die Korrektur lieferte die Aufzählung bei der geplanten Instanz m = 5, Nr. 2 (Seed 10 651 002, c ≈ 1,86) zwei Nichtlösungen im Abstand² n ÷ 4 + 2; Regressionstest `test_ohne_den_senkrechten_anteil_lieferte_die_aufzaehlung_nichtloesungen`. Alle Knotenzahlen der Vormessung für die Aufzählung sind damit zu hoch und neu gemessen.
* **Geplant, m = 3:** der Plan erwartete, dass die Umformulierung dort nichts spart. Gemessen senkt sie die HiGHS-Knoten in 19 von 20 Instanzen (im Median 869,5 gegen 1), ändert die Entscheidung aber nicht, weil schon die direkten Läufe alle 20 entscheiden. Der Preset heißt „Geplant, m = 3: schon direkt entschieden“.
* **Preset m = 5:** mit Ziel „geplant“ entscheiden umformuliert HiGHS 16 und CP-SAT 11 von 20; unter Löserläufen und Aufzählung im Gitter entscheidet bei Cornuéjols fast nur die Aufzählung (HiGHS 1, CP-SAT 1, Aufzählung 20 von 20); Meet-in-the-Middle ohne Gitter ist dort ebenfalls möglich. Der Preset wählt darum Cornuéjols und heißt „fast nur die Aufzählung entscheidet“.
* **Zulässigkeit:** der Plan nannte 3,0 %, 7,7 %, 14,0 % und 16 von 60 (26,7 %); gemessen (neue Seeds) m = 2: 9 von 300 (3,0 %), m = 3: 22 von 300 (7,3 %), m = 4: 35 von 200 (17,5 %), m = 5: 24 von 60 (40,0 %). Die Reihe steigt in dieser Messung von m = 2 bis 5; für m = 5 liegt die Planzahl außerhalb des Intervalls der Messung (28,6 bis 52,6 %).
* **m = 5 live nur die Umformulierung:** Meet-in-the-Middle braucht dort im Median 2,0 s, die Aufzählung im längsten Lauf 2,9 s auf dem Entwicklungsrechner (Server etwa dreimal langsamer, Planungsannahme); Aufzählung und Zählung stehen eingefroren.
* **Experiment 2 ohne eigenen Regler „Obergrenze“,** beide Obergrenzen stehen nebeneinander; Experiment 4 ohne eigenen Regler m (4 bis 7), die Tabelle zeigt m = 3 bis 7. Der Regler m aus Experiment 1 steuert das Verdikt.
* **Instanzen:** je m 20 Cornuéjols- und 20 geplante (wie im Plan; m = 3 mit 20 s Limit, der längste direkte Lauf brauchte dort 2,6 s). Frobenius „groß“: F nur aus der Messung (Restklassenverfahren 0,7 bis 1,9 s je Instanz auf dem belasteten Rechner, zu lang für die App).
* **Messwerkzeug:** der private HiGHS-Zugang liefert in einem Prozess, in dem vorher scipy-`linprog` lief, nur den Status `kNotset` (beim Bau an den 60-s-Läufen gefunden, zuerst als „Limit“ gezählt); `tools/mks_make_tables.py` ruft darum `_highs_modul()` vor dem ersten `linprog` auf und bricht bei jedem anderen Status als optimal, unzulässig oder Zeitlimit ab.
* **BKZ** gehört zu Stück 3 und ist nicht gebaut; die Aufzählung nutzt nur LLL mit δ = 99/100.

## Ehrliche Grenzen

* Alle Instanzen sind erfunden (Familie von Cornuéjols und Dawande, gleichverteilte Einträge); keine Praxisinstanz gemessen.
* „Löser scheitern“ gilt für **diese zwei Löser, einen Thread, dieses Limit, die Feststellung „zulässig oder nicht“** und diese Versionen; die Optimierungsform, andere Einstellungen und mehrere Threads sind nicht gemessen.
* Je m nur 40 Instanzen (m = 3, 4, 5): Anteile haben dort große Intervalle; Zahlen immer mit Zähler und Nenner.
* Meet-in-the-Middle entscheidet m = 5 ohne Gitter; Schroeppel–Shamir und GPU-Verfahren sind nicht gebaut (Literatur nur über Kurzfassungen gelesen, Lesestufen K bis S, vor einer Veröffentlichung am Original prüfen).
* Die Aufzählung zählt **alle** Lösungen; „beim ersten Blatt stoppen“ ist nicht gemessen. Reines Python, Zeiten sind Größenordnungen.
* HiGHS-Knoten und CP-SAT-Verzweigungen hängen an der Version (scipy 1.18.1, OR-Tools 9.15): `test_eingefroren.py` rechnet nur Größen nach, die nicht an der Löserwahl hängen.
* m = 6 und 7: nur der Knotendeckel der Aufzählung, keine Löser.

## Verifikation

* **Handbeispiel:** `tests/handbeispiele_06_skript.py` (55 unabhängige Prüfungen aus der Planung, nur Standardbibliothek), eingebunden in `tests/test_handbeispiele.py`, das jede Zahl auch aus den Modulen der Demo prüft.
* **Orakel gegeneinander:** Brute Force, Meet-in-the-Middle, Tiefensuche und Aufzählung im Gitter (`test_exakt.py`, `test_ahl.py`); Sieb gegen Restklassenverfahren, Sylvester und Schur (`test_frobenius.py`); der Anteil senkrecht zum Kern gegen eine Rechnung über A statt über den Kern.
* **Eigenschaften und Randfälle:** Kern in ker A, Gram-Determinante, Lösungsmenge unabhängig von Spaltenreihenfolge und Gewichten, m = 1, n = m, d = 0, d = Summe, Nullspalten, doppelte Spalten, ggT der Minoren größer 1, Deckel inklusive (`test_ahl.py`, `test_edge_cases.py`).
* **Daten:** `test_eingefroren.py` rechnet Stichproben neu und prüft Summen, Seeds und Antworten der Löser; `python tools/mks_make_tables.py --check` rechnet die größere Stichprobe.
* **Urteile:** reine Funktionen `verdict_*` in `mks_evaluation.py`, getestet in `test_verdicts.py`.
* **Kopien:** `mks_lll.py`, `mks_enum.py` (Stück 2) und `mks_rng.py` (Vorlage der Linie) byteweise (`test_copies.py`, `test_rng.py`). Die Kopie `mks_enum.py` enthält in einer Fehlermeldung einen Modusnamen in ASCII-Schreibweise; `text_lint.py` meldet das als einzigen Fund, die Zeile bleibt wegen der Byte-Gleichheit (Fund für Stück 2).
* **Oberfläche:** AppTest-Rauchtest mit Worst-Case am Reglermaximum, Presets, Permalink, Layout, Footer, Laufzeit-Importe.
* **Tests:** 203 Tests, Laufzeit rund 67 s seriell (Messung 2026-12-22 auf dem belasteten Rechner; das Test-venv hat kein pytest-xdist; `-n 4` nicht gelaufen).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `mks_rng.py` | SplitMix64 (Vorlage der Linie) |
| `mks_lll.py`, `mks_enum.py` | LLL und Aufzählung (Kopien aus Stück 2) |
| `mks_ahl.py` | Umformulierung, Aufzählung im Kerngitter, Anteil senkrecht zum Kern |
| `mks_exakt.py` | Brute Force, Meet-in-the-Middle, Tiefensuche |
| `mks_frobenius.py` | Sieb, Restklassenverfahren, Schur, Kern und Sondierlösung für Gebinde |
| `mks_instanz.py` | Instanzen, Gebinde, Seeds |
| `mks_live.py` | Live-Analysen für die App (Grenzen aus `mks_constants.py`) |
| `mks_eingefroren.py`, `mks_eingefroren.json` | Zugriff auf die Messdaten |
| `mks_evaluation.py` | Aggregate und Verdikte |
| `mks_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `mks_presets.py`, `mks_constants.py`, `mks_layout.py` | Regler, Presets, Permalink, fester Kopf |
| `tools/mks_make_tables.py` | Erzeuger und Prüfer der Messdaten (nur Entwicklungs-venv mit scipy und OR-Tools) |
| `tests/` | Tests, siehe Verifikation |
| `requirements.txt` / `requirements-dev.txt` | Laufzeit (numpy, plotly, streamlit) / plus pytest, pytest-xdist, scipy, OR-Tools |

## Bewusst nicht umgesetzt

* Optimierungsform von Market Split (`markshare` mit Schlupf), Schroeppel–Shamir, GPU-Zahlen.
* BKZ und stärkere Reduktion (Stück 3 der Linie).
* m ≥ 6 mit Lösern.

## Offene Punkte

TODO-Einbindung: Linien-Spezifikation, Footer mit Seitenlink (`set_demo_footer.py`), Website-Karte, Repo in `sebastianhanisch-net`, Deploy, Aussagenprüfung, Lesestufen der Quellen am Original prüfen.

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html). Teil der Linie Gitterreduktion erklärt.

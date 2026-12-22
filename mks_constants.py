"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets (Gerüst aus tools/new_demo.py, für Stück 6 der Linie „Gitterreduktion erklärt“ angepasst)."""

# --- Regler (Experiment 1: eine Instanz live; Experiment 5: ein Gebinde-Satz) --------------------------------------------------------------------
M_MIN, M_MAX, DEFAULT_M = 2, 5, 4             # Gleichungen m; n = 10 (m − 1) Variablen: 10, 20, 30, 40
ZIEL_WAHL = ("Cornuéjols (d = ⌊Zeilensumme ÷ 2⌋)", "geplant (d = A x* mit zufälligem x*)")
ZIEL_NAME = {ZIEL_WAHL[0]: "cornuejols", ZIEL_WAHL[1]: "geplant"}
DEFAULT_ZIEL = ZIEL_WAHL[0]
AMAX_WAHL = ("0 … 99", "0 … 9 (kleine Koeffizienten)")
AMAX_WERT = {AMAX_WAHL[0]: 99, AMAX_WAHL[1]: 9}
DEFAULT_AMAX = AMAX_WAHL[0]
SEED_MAX, DEFAULT_SEED = 999999, 35
KLASSEN_WAHL = ("mittel (2 000 … 20 000)", "groß (100 000 … 1 000 000)")
KLASSEN_NAME = {KLASSEN_WAHL[0]: "mittel", KLASSEN_WAHL[1]: "gross"}
DEFAULT_KLASSE = KLASSEN_WAHL[0]
NGEB_MIN, NGEB_MAX, DEFAULT_NGEB = 4, 6, 4    # Zahl der Gebinde (Packungsgrößen)
GNR_MIN, GNR_MAX, DEFAULT_GNR = 0, 3, 0       # Nr. der gemessenen Instanz je Klasse und Zahl der Gebinde (4 je Gruppe)

# --- Rechenbudget der Live-Rechnung (lokal; Cloud etwa dreifach, Planungsannahme) -------------------------------------------------------------
# m = 5 rechnet live nur die Umformulierung (LLL des Gitters mit n + 1 = 41 Zeilen, O(n⁴)-Größenordnung, 0,1 bis 0,4 s lokal); Aufzählung, Zählung und
# Tiefensuche stehen bei m = 5 nur in den eingefrorenen Messungen (die Aufzählung braucht dort 2·10⁵ bis 9·10⁵ Knoten, 1 bis 4 s lokal).
LIVE_M_VOLL = 4                                # bis hierher rechnet jede Spalte live
LIVE_ENUM_LIMIT = 200_000                      # Knotendeckel der Live-Aufzählung (m = 4: Maximum der Messung 5 158 Knoten)
LIVE_DFS_LIMIT = 100_000                       # Knotendeckel der Live-Tiefensuche (danach „mindestens“); ≈ 0,3 s lokal
LIVE_BRUTE_N_MAX = 20                          # Brute Force live nur bis n = 20 (2²⁰ Belegungen, ≈ 0,4 s lokal)
LIVE_GEBINDE_A_MAX = 25_000                    # Restklassenverfahren live nur bis a₁ = 25 000 (klein „mittel“); die Klasse „groß“ steht eingefroren
LIVE_ZUL_M = (2, 3)                            # Experiment 3: live gezählt (300 Instanzen je m), m = 4 und 5 eingefroren
LIVE_KLEIN_M = 3                               # Experiment 2: live n = 20, je 100 Instanzen mit Einträgen 0 … 99 und 0 … 9
LIVE_KLEIN_REPS = 100

DELTA = (99, 100)                              # Vorgabe der Linie (ZUSCHNITT §8.2)
DELTA_VORMESSUNG = (3, 4)

COLOR_HIGHS = "#c0504d"
COLOR_CPSAT = "#e8a33d"
COLOR_AUFZ = "#2F6B65"
COLOR_GRAU = "rgba(150,150,150,0.55)"
COLOR_LINIE = "#4c78a8"

PRESETS = {
    "Die Wand: m = 4, Cornuéjols": {"m": 4, "ziel": ZIEL_WAHL[0], "amax": AMAX_WAHL[0], "seed": DEFAULT_SEED,
                                    "klasse": DEFAULT_KLASSE, "ngeb": DEFAULT_NGEB, "gnr": DEFAULT_GNR},
    "m = 5, Cornuéjols: fast nur die Aufzählung entscheidet": {"m": 5, "ziel": ZIEL_WAHL[0], "amax": AMAX_WAHL[0], "seed": DEFAULT_SEED,
                                                               "klasse": DEFAULT_KLASSE, "ngeb": DEFAULT_NGEB, "gnr": DEFAULT_GNR},
    "Geplant, m = 3: schon direkt entschieden": {"m": 3, "ziel": ZIEL_WAHL[1], "amax": AMAX_WAHL[0], "seed": DEFAULT_SEED,
                                                 "klasse": DEFAULT_KLASSE, "ngeb": DEFAULT_NGEB, "gnr": DEFAULT_GNR},
    "Kleine Koeffizienten, m = 4": {"m": 4, "ziel": ZIEL_WAHL[1], "amax": AMAX_WAHL[1], "seed": DEFAULT_SEED,
                                    "klasse": DEFAULT_KLASSE, "ngeb": DEFAULT_NGEB, "gnr": DEFAULT_GNR},
    "Große Gebinde": {"m": DEFAULT_M, "ziel": DEFAULT_ZIEL, "amax": DEFAULT_AMAX, "seed": DEFAULT_SEED,
                      "klasse": KLASSEN_WAHL[1], "ngeb": 5, "gnr": DEFAULT_GNR},
}
PRESET_HELP = {
    "Die Wand: m = 4, Cornuéjols": "30 Variablen, 4 Gleichungen, Ziel d = ⌊Zeilensumme ÷ 2⌋: in der Messung (20 Aufgaben) entscheidet keiner der beiden Löser eine direkt innerhalb von 10 s, nach der Umformulierung beide alle 20.",
    "m = 5, Cornuéjols: fast nur die Aufzählung entscheidet": "40 Variablen, 5 Gleichungen, Ziel d = ⌊Zeilensumme ÷ 2⌋: in der Messung (20 Aufgaben) entscheiden HiGHS und CP-SAT auch nach der Umformulierung je eine, die Aufzählung im Gitter alle 20 (Meet-in-the-Middle ohne Gitter ist ebenfalls möglich); live rechnet nur die Umformulierung.",
    "Geplant, m = 3: schon direkt entschieden": "20 Variablen, 3 Gleichungen, geplantes Ziel: in der Messung (20 Aufgaben) entscheiden beide Löser alle schon direkt innerhalb von 20 s; die Umformulierung senkt die HiGHS-Knoten, ändert die Entscheidung aber nicht.",
    "Kleine Koeffizienten, m = 4": "Einträge 0 … 9 statt 0 … 99, geplantes Ziel: die Zahl der Lösungen ist viel größer als bei 0 … 99 (Experiment 2: bei m = 3 im Median 26,5 gegen 1,0); bei den 6 geplanten Instanzen mit m = 5 ist die Aufgabe für HiGHS leichter.",
    "Große Gebinde": "Frobenius-Zahl für 5 Packungsgrößen zwischen 100 000 und 1 000 000: in der Messung (12 Instanzen) entscheidet HiGHS direkt „lässt sich F bestellen?“ in keiner, CP-SAT und HiGHS nach der Umformulierung in allen 12.",
}

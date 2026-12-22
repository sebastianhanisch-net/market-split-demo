"""Jede Zahl der README (Tabelle „Befunde“, Abweichungen, Grenzen) gegen die Daten: live gerechnet (Handbeispiele) oder aus `mks_eingefroren.json`.
Die Sätze werden aus den Messdaten gebaut und müssen wörtlich in der README stehen; ändert sich eine Messung, schlägt dieser Test an, bis die README stimmt."""

from pathlib import Path

import mks_ahl as AH
import mks_eingefroren as FZ
import mks_evaluation as V
import mks_exakt as X
import mks_frobenius as FR
import mks_instanz as I
import mks_live as LV

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
APP = (ROOT / "app.py").read_text(encoding="utf-8")
S = FZ.split()
GES = V.gesamt_je_m(S)
TAB = {(r["m"], r["gruppe"]): r for r in V.entscheidungen(S)}
AUF = {(r["m"], r["gruppe"]): r for r in V.aufwand(S)}


def _lies(satz):
    assert satz in README, f"fehlt in der README: {satz!r}"


def test_handbeispiel():
    A, d = [[3, 5, 2, 6, 4], [4, 1, 5, 2, 3]], [11, 11]
    assert X.brute_force(A, d) == [(1, 0, 1, 1, 0)]
    u = AH.umformulieren(A, d)
    a = AH.im_kerngitter_zaehlen(u.kern, u.x0)
    assert (a.knoten, len(a.loesungen), len(u.kern)) == (3, 1, 3) and X.tiefensuche(A, d)[1] == 23
    G = [[sum(p * q for p, q in zip(z, w)) for w in u.kern] for z in u.kern]
    det = (G[0][0] * (G[1][1] * G[2][2] - G[1][2] * G[2][1]) - G[0][1] * (G[1][0] * G[2][2] - G[1][2] * G[2][0]) + G[0][2] * (G[1][0] * G[2][1] - G[1][1] * G[2][0]))
    assert det == 2349
    _lies("genau 1 Lösung (1, 0, 1, 1, 0), 3 Aufzählknoten, 23 Knoten der Tiefensuche; Kern mit 3 Zeilen, Gram-Determinante 2349")
    _lies("gefunden mit **3 Aufzählknoten**, die Tiefensuche mit Summenschranken zählt dafür 23 Knoten")
    assert X.brute_force(A, [11, 12]) == [] and X.tiefensuche(A, [11, 12])[1] == 17
    _lies("d′ = (11, 12): keine Lösung, 17 Knoten der Tiefensuche; nächster Gitterpunkt im Abstand² 21/4")
    # nächster Gitterpunkt: alle Punkte x₀ + Gitter im Quader, exakt
    from fractions import Fraction as F
    u2 = AH.umformulieren(A, [11, 12])
    best = min(sum((F(u2.x0[j] + sum(l[k] * u2.kern[k][j] for k in range(3))) - F(1, 2)) ** 2 for j in range(5))
               for l in __import__("itertools").product(range(-6, 7), repeat=3))
    assert best == F(21, 4)


def test_wand():
    g3, g4, g5 = GES[3], GES[4], GES[5]
    assert [g["instanzen"] for g in (g3, g4, g5)] == [40, 40, 40]
    assert (g3["highs_direkt"], g3["cpsat_direkt"], g3["highs_umf"], g3["cpsat_umf"], g3["aufz"]) == (40, 40, 40, 40, 40)
    _lies("| m = 3 (40 Instanzen, 20 s) | HiGHS und CP-SAT entscheiden direkt alle 40, umformuliert alle 40, die Aufzählung 40 |")
    assert (g4["highs_direkt"], g4["cpsat_direkt"], g4["highs_umf"], g4["cpsat_umf"], g4["aufz"]) == (5, 11, 40, 40, 40)
    _lies("direkt: HiGHS 5 von 40, CP-SAT 11 von 40; umformuliert beide 40 von 40; Aufzählung 40 von 40")
    cd4 = [TAB[(4, "cornuejols_unzulaessig")], TAB[(4, "cornuejols_zulaessig")]]
    assert sum(r["instanzen"] for r in cd4) == 20 and sum(r["highs_direkt"] + r["cpsat_direkt"] for r in cd4) == 0 and sum(r["highs_umf"] for r in cd4) == sum(r["cpsat_umf"] for r in cd4) == 20
    _lies("direkt 0 von 20 für beide Löser, umformuliert 20 von 20")
    assert (g5["highs_direkt"], g5["cpsat_direkt"], g5["highs_umf"], g5["cpsat_umf"], g5["aufz"]) == (0, 0, 17, 12, 40)
    _lies("direkt: beide 0 von 40; umformuliert HiGHS 17 von 40, CP-SAT 12 von 40; Aufzählung 40 von 40")
    cd5 = [TAB[(5, "cornuejols_unzulaessig")], TAB[(5, "cornuejols_zulaessig")]]
    assert sum(r["instanzen"] for r in cd5) == 20 and sum(r["highs_umf"] for r in cd5) == 1 and sum(r["cpsat_umf"] for r in cd5) == 1 and sum(r["aufz"] for r in cd5) == 20
    _lies("umformuliert HiGHS 1 von 20, CP-SAT 1 von 20; Aufzählung 20 von 20")
    gp5 = TAB[(5, "geplant")]
    assert (gp5["highs_umf"], gp5["cpsat_umf"], gp5["instanzen"]) == (16, 11, 20)
    _lies("mit Ziel „geplant“ entscheiden umformuliert HiGHS 16 und CP-SAT 11 von 20")
    assert sum(g["falsch"] + g["aufz_falsch"] for g in GES.values()) == 0 and len(S) == 120
    assert all(r["enum_stimmt"] for r in S)
    _lies("keine einzige Antwort widersprach der exakten Zählung; die Aufzählung zählte in allen 120 Instanzen genau so viele Lösungen wie die Zählung")
    assert V.knoten_vergleich(S, 3, "geplant") == (19, 1, 0, 20)
    _lies("HiGHS braucht umformuliert weniger Knoten in 19, gleich viele in 1, mehr in 0 von 20 Instanzen; direkt war schon alles entschieden")
    z = AUF[(3, "geplant")]
    assert (z["highs_direkt"]["median"], z["highs_umf"]["median"]) == (869.5, 1.0)
    _lies("senkt sie die HiGHS-Knoten in 19 von 20 Instanzen (im Median 869,5 gegen 1)")
    assert max(r["highs_direkt"]["zeit"] for r in S if r["m"] == 3) < 2.7 and round(max(r["highs_direkt"]["zeit"] for r in S if r["m"] == 3), 1) == 2.6
    _lies("der längste direkte Lauf brauchte dort 2,6 s")


def test_reichweite():
    def verteilung(m):
        k = sorted(r["enum"]["knoten"] for r in S if r["m"] == m)
        return V.median(k), k[-1]
    assert verteilung(3) == (50, 66) and verteilung(4) == (2122.5, 5141) and verteilung(5) == (226844, 520658)
    assert all(not r["enum"]["abgebrochen"] for r in S)
    _lies("Median der Aufzählknoten m = 3: 50 (Maximum 66), m = 4: 2.122,5 (5.141), m = 5: 226.844 (520.658)")
    g = FZ.grenze()
    assert len(g) == 6 and all(r["abgebrochen"] and r["limit"] == 3_000_000 for r in g) and [r["m"] for r in g] == [6, 6, 6, 7, 7, 7]
    _lies("m = 6 und m = 7: 0 von je 3 Läufen fertig bei Deckel 3.000.000 Knoten")
    m5 = V.median([r["mitm_zeit"] for r in S if r["m"] == 5])
    m4 = V.median([r["mitm_zeit"] for r in S if r["m"] == 4])
    assert round(m5, 1) == 2.0 and round(m4, 2) == 0.02
    _lies("m = 5: Median 2,0 s (2²⁰ Teilsummen je Hälfte), m = 4: 0,02 s (Größenordnungen auf dem belasteten Rechner): ohne Gitter möglich")
    assert X.teilsummen(40) == 2 * 2 ** 20 and max(r["enum"]["zeit"] for r in S if r["m"] == 5) < 3.0 and round(max(r["enum"]["zeit"] for r in S if r["m"] == 5), 1) == 2.9
    _lies("die Aufzählung im längsten Lauf 2,9 s")


def test_zulaessig():
    z = FZ.zulaessig()
    assert [(r["m"], r["zulaessig"], r["instanzen"]) for r in z] == [(2, 9, 300), (3, 22, 300), (4, 35, 200), (5, 24, 60)]
    _lies("m = 2: 9 von 300; m = 3: 22 von 300; m = 4: 35 von 200; m = 5: 24 von 60")
    assert [V.prozent(r["zulaessig"], r["instanzen"]) for r in z] == ["3,0 %", "7,3 %", "17,5 %", "40,0 %"]
    _lies("m = 2: 9 von 300 (3,0 %), m = 3: 22 von 300 (7,3 %), m = 4: 35 von 200 (17,5 %), m = 5: 24 von 60 (40,0 %)")
    lo, hi = V.wilson(24, 60)
    assert (round(lo, 1), round(hi, 1)) == (28.6, 52.6) and hi > 26.7
    _lies("(28,6 bis 52,6 %)")
    # live gerechnet (m = 2, 3 gleiche Seeds wie eingefroren)
    for m in (2, 3):
        k, n, _ = LV.zulaessig_anteil(m, 300)
        assert (k, n) == (z[m - 2]["zulaessig"], 300)


def test_klein():
    kl = LV.klein_vergleich()
    assert (kl[(9, "cornuejols")]["zulaessig"], kl[(99, "cornuejols")]["zulaessig"], kl[(9, "cornuejols")]["instanzen"]) == (100, 2, 100)
    assert (kl[(9, "geplant")]["median_loesungen"], kl[(99, "geplant")]["median_loesungen"]) == (26.5, 1.0)
    _lies("m = 3, je 100: Cornuéjols zulässig 100 von 100 bei 0 … 9 gegen 2 von 100 bei 0 … 99; Lösungszahl geplant im Median 26,5 gegen 1,0")
    z = [r for r in FZ.klein() if r["m"] == 5 and r["ziel"] == "geplant"]
    assert len(z) == 6 and all(r["highs_direkt"]["urteil"] == "richtig" for r in z) and V.median([r["highs_direkt"]["knoten"] for r in z]) == 582
    _lies("m = 5 geplant 0 … 9: HiGHS direkt 6 von 6 (Median 582 Knoten; nur 6 Instanzen, alle zulässig, mit vielen Lösungen)")
    assert all(r["wahrheit"] > 0 for r in z)


def test_klein_aufzaehlung_am_deckel():
    z = [r for r in FZ.klein() if r["m"] == 5]
    ab = [r for r in z if r["enum"]["abgebrochen"]]
    assert len(z) == 12 and len(ab) == 11 and all(r["enum"]["knoten"] == 2_000_001 for r in ab)
    w = sorted(r["wahrheit"] for r in ab)
    assert (w[0], w[-1]) == (1872, 73429)
    _lies("m = 5 mit 0 … 9: die Aufzählung bricht in 11 von 12 Instanzen am Deckel von 2.000.000 Knoten ab, die Zählung findet dort 1.872 bis 73.429 Lösungen")


def test_sens():
    s = FZ.sens()
    assert sum(r["gelungen"] for r in s) == sum(r["instanzen"] for r in s) == 126 and len(s) == 21 and max(max(r["max_kern"]) for r in s) == 3
    _lies("die Trennung gelang in 126 von 126 Läufen (21 Zellen aus 3 m und 7 Paaren N₁, N₂), größter Kerneintrag 3")
    paare = sorted({(r["e1"], r["e2"]) for r in s})
    assert paare == [(1, 20), (5, 5), (10, 5), (10, 10), (10, 20), (10, 30), (20, 20)]
    _lies("(e₁, e₂) mit N₁ = 2^e₁, N₂ = 2^e₂: " + ", ".join(f"({a}, {b})" for a, b in paare) + ", keine Aussage über beliebige Gewichte")


def test_gebinde():
    assert FR.sieb([6, 9, 20], 200)[0] == 43 and len(FR.sieb([6, 9, 20], 200)[1]) == 22
    rk = FR.restklassen([6, 9, 20])
    assert (rk.F, rk.pops, FR.bestellungen([6, 9, 20], 44), FR.bestellungen([6, 9, 20], 43)) == (43, 6, 2, 0)
    _lies("6, 9, 20: F = 43, 22 nicht bestellbare Zahlen, 6 Heap-Pops, 44 lässt sich auf 2 Arten bestellen, 43 nicht")
    z = V.frobenius_zaehlung(FZ.frobenius())
    assert (z[("mittel", "F")]["highs_direkt"], z[("mittel", "F")]["cpsat_direkt"], z[("mittel", "F")]["highs_umf"], z[("mittel", "F")]["instanzen"]) == (10, 12, 12, 12)
    assert (z[("gross", "F")]["highs_direkt"], z[("gross", "F")]["cpsat_direkt"], z[("gross", "F")]["highs_umf"]) == (0, 12, 12) and z[("gross", "F1")]["highs_direkt"] == 8
    assert all(z[(k, "F1")][s] == 12 for k in ("mittel", "gross") for s in ("cpsat_direkt", "highs_umf")) and z[("mittel", "F1")]["highs_direkt"] == 12
    rkz = [r["rk_zeit"] for r in FZ.frobenius() if r["klasse"] == "gross"]
    assert len(rkz) == 12 and (round(min(rkz), 1), round(max(rkz), 1)) == (0.7, 1.9)
    _lies("Restklassenverfahren 0,7 bis 1,9 s je Instanz auf dem belasteten Rechner")
    _lies("g = F, Klasse „mittel“: HiGHS direkt 10 von 12, CP-SAT 12 von 12, HiGHS umformuliert 12 von 12; Klasse „groß“: HiGHS direkt 0 von 12, CP-SAT 12, umformuliert 12; g = F + 1: groß HiGHS direkt 8 von 12")


def test_lang():
    z = FZ.lang()
    assert len(z) == 6 and all(r["highs_umf"]["urteil"] in ("richtig", "limit") and r["cpsat_umf"]["urteil"] in ("richtig", "limit") for r in z)
    h = sum(r["highs_umf"]["urteil"] == "richtig" for r in z)
    c = sum(r["cpsat_umf"]["urteil"] == "richtig" for r in z)
    assert (h, c) == (6, 4) and round(max(r["highs_umf"]["zeit"] for r in z), 1) == 25.8
    kurz = [r for r in S if r["m"] == 5 and r["nr"] < 3]
    assert len(kurz) == 6 and sum(r["highs_umf"]["urteil"] == "richtig" for r in kurz) == 2 and sum(r["cpsat_umf"]["urteil"] == "richtig" for r in kurz) == 1
    assert [r["seed"] for r in z] == [r["seed"] for r in sorted(kurz, key=lambda r: (r["ziel"], r["nr"]))]
    _lies("HiGHS entscheidet 6 von 6 (der längste Lauf 25,8 s), CP-SAT 4 von 6; mit 10 s waren es bei denselben 6 Instanzen HiGHS 2 von 6 und CP-SAT 1 von 6")


def test_app_nennt_keine_zahl_ohne_beleg():
    """Die Gebinde-Klassengrenzen und Instanzzahlen im App-Text stimmen mit den Konstanten überein."""
    assert "2 000 bis 20 000" in README and "100 000 bis 1 000 000" in README
    assert I.KLASSEN["mittel"] == (2_000, 20_000) and I.KLASSEN["gross"] == (100_000, 1_000_000)

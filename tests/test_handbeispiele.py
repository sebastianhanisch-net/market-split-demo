"""Das Handbeispiel (PLAN-06) als Test, zweifach: (1) das unabhängige Skript `handbeispiele_06_skript.py` (nur Standardbibliothek, 55 Prüfungen) läuft durch,
(2) jede seiner Zahlen kommt auch aus den Modulen der Demo. Zählregeln: Aufzählknoten nach `mks_enum` (Stück 2), Tiefensuche-Knoten wie im Skript."""

import contextlib
import io
import runpy
from fractions import Fraction as F
from pathlib import Path

import mks_ahl as AH
import mks_exakt as X
import mks_frobenius as FR
import mks_lll as L

SKRIPT = Path(__file__).resolve().parent / "handbeispiele_06_skript.py"


def test_unabhaengiges_skript_laeuft_durch():
    puffer = io.StringIO()
    with contextlib.redirect_stdout(puffer):
        runpy.run_path(str(SKRIPT), run_name="__main__")
    assert puffer.getvalue().strip().splitlines()[-1] == "ALLE PRÜFUNGEN BESTANDEN (55 Prüfungen)"


def test_market_split_m2_n5_alle_wege(hand):
    A, d = hand
    assert [sum(z) for z in A] == [20, 15] and [sum(z) // 2 for z in A] == [10, 7]
    assert X.brute_force(A, d) == [(1, 0, 1, 1, 0)] and X.meet_in_the_middle(A, d) == 1
    assert X.brute_force(A, [10, 7]) == [] and len(X.brute_force(A, d)) == 1
    assert len(list(range(1 << 5))) == 32


def test_kern_gram_und_reduktion(hand):
    A, d = hand
    u = AH.umformulieren(A, d)
    Z = [(-2, 0, 1, 0, 1), (-1, 1, 2, 1, -3), (0, -4, -1, 3, 1)]
    # der Kern der Demo ist der des Plans (bis auf das Vorzeichen der dritten Zeile)
    assert [tuple(z) for z in u.kern[:2]] == Z[:2] and tuple(u.kern[2]) in (Z[2], tuple(-v for v in Z[2]))
    G = [[sum(a * b for a, b in zip(p, q)) for q in u.kern] for p in u.kern]
    assert [G[0][0], G[1][1], G[2][2], G[0][1], G[0][2], abs(G[1][2])] == [6, 16, 27, 1, 0, 6]
    r = L.lll(u.kern, (3, 4))
    assert r.vertauschungen == 0 and r.basis == u.kern          # schon reduziert (δ = 3/4 wie im Plan)


def test_sondierloesung_abstandsbild_und_drei_knoten(hand):
    A, d = hand
    u = AH.umformulieren(A, d)
    assert AH.ist_loesung(A, d, u.x0)
    x0_plan = [p + q for p, q in zip((1, 0, 1, 1, 0), (-1, 1, 2, 1, -3))]           # x* + z₂ = (0, 1, 3, 2, −3)
    assert x0_plan == [0, 1, 3, 2, -3] and AH.ist_loesung(A, d, x0_plan)
    for x0 in (u.x0, x0_plan):
        a = AH.im_kerngitter_zaehlen(u.kern, x0)
        assert a.knoten == 3 and a.loesungen == [(1, 0, 1, 1, 0)]
    abstand2 = sum((F(v) - F(1, 2)) ** 2 for v in (1, 0, 1, 1, 0))
    assert abstand2 == F(5, 4) and F(7, 4) == F(len(A[0]), 4) + F(1, 2)           # Abstand² der Lösung = n/4, Radius² = n/4 + 1/2


def test_tiefensuche_knotenzahlen(hand):
    A, d = hand
    assert X.tiefensuche(A, d)[1] == 23 and X.tiefensuche(A, [11, 12])[1] == 17


def test_unzulaessiges_ziel(hand):
    A, _ = hand
    assert X.brute_force(A, [11, 12]) == []
    u = AH.umformulieren(A, [11, 12])
    assert AH.im_kerngitter_zaehlen(u.kern, u.x0).loesungen == []


def test_gebinde_6_9_20():
    assert FR.sieb([6, 9, 20], 200)[0] == 43 and len(FR.sieb([6, 9, 20], 200)[1]) == 22
    rk = FR.restklassen([6, 9, 20])
    assert rk.dist == [0, 49, 20, 9, 40, 29] and rk.F == 43
    Z43, x43 = FR.kern_und_sonde([6, 9, 20], 43)
    Z44, x44 = FR.kern_und_sonde([6, 9, 20], 44)
    assert sum(c * v for c, v in zip((6, 9, 20), x43)) == 43 and sum(c * v for c, v in zip((6, 9, 20), x44)) == 44
    assert FR.bestellungen([6, 9, 20], 44) == 2 and FR.bestellungen([6, 9, 20], 43) == 0
    assert FR.sieb([5, 8], 100)[0] == 27 and len(FR.sieb([5, 8], 100)[1]) == 14


def test_anteil_senkrecht_zum_kern_im_handbeispiel(hand):
    """c = 1601/4698 (Brüche); die App nennt ihn im Aufklappfeld, der wirksame Radius² ist 7/4 − c; für d′ = (11, 12) ist c = 2837/4698 und die Aufzählung hat 0 Knoten."""
    A, d = hand
    u = AH.umformulieren(A, d)
    c = AH.orthogonaler_rest(L.lll(u.kern, (99, 100)).basis, [F(1, 2) - v for v in u.x0])
    assert c == F(1601, 4698) and F(7, 4) - c == F(13241, 9396)
    u2 = AH.umformulieren(A, [11, 12])
    assert AH.orthogonaler_rest(L.lll(u2.kern, (99, 100)).basis, [F(1, 2) - v for v in u2.x0]) == F(2837, 4698)
    assert AH.im_kerngitter_zaehlen(u2.kern, u2.x0).knoten == 0
    from pathlib import Path
    app = (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")
    assert "{c_hand.numerator} ÷ {c_hand.denominator}" in app

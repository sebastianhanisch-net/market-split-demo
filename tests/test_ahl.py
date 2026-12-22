"""Umformulierung (Kern, Sondierlösung) und Aufzählung im Kerngitter, gegen unabhängige Wege geprüft: Kern in ker A, Determinante der Gram-Matrix,
Z und x₀ erzeugen alle Lösungen (gegen Brute Force und Meet-in-the-Middle), Abstandsbild, Randfälle."""

import itertools
import math
from fractions import Fraction as F

import pytest

import mks_ahl as AH
import mks_exakt as X
import mks_instanz as I
import mks_lll as L


def _dot(u, v):
    return sum(a * b for a, b in zip(u, v))


def _det(M):
    """Determinante in Brüchen (Gauß), unabhängig von den Modulen."""
    n = len(M)
    M = [[F(v) for v in z] for z in M]
    det = F(1)
    for c in range(n):
        p = next((r for r in range(c, n) if M[r][c] != 0), None)
        if p is None:
            return F(0)
        if p != c:
            M[c], M[p] = M[p], M[c]
            det = -det
        det *= M[c][c]
        for r in range(c + 1, n):
            f = M[r][c] / M[c][c]
            M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return det


def _ggt_minoren(A):
    m, n = len(A), len(A[0])
    g = 0
    for cols in itertools.combinations(range(n), m):
        g = math.gcd(g, abs(int(_det([[A[i][j] for j in cols] for i in range(m)]))))
    return g


def test_handbeispiel_kern_und_sonde(hand):
    A, d = hand
    u = AH.umformulieren(A, d)
    assert len(u.kern) == 3 and u.dimension == 6
    assert all(_dot(z, row) == 0 for z in u.kern for row in A) and AH.ist_loesung(A, d, u.x0)
    G = [[_dot(p, q) for q in u.kern] for p in u.kern]
    assert _det(G) == 2349 == 90 * 55 - 51 ** 2            # det(A Aᵀ) = det(Gram), ggT der Minoren 1
    assert _ggt_minoren(A) == 1
    # die Handvektoren des Plans liegen im vom LLL gefundenen Gitter (ganzzahlig darstellbar) und umgekehrt
    hand_z = [(-2, 0, 1, 0, 1), (-1, 1, 2, 1, -3), (0, -4, -1, 3, 1)]
    assert _det([[_dot(p, q) for q in hand_z] for p in hand_z]) == 2349


def test_handbeispiel_aufzaehlung(hand):
    A, d = hand
    u = AH.umformulieren(A, d)
    a = AH.im_kerngitter_zaehlen(u.kern, u.x0)
    assert a.loesungen == [(1, 0, 1, 1, 0)] and a.knoten == 3 and not a.abgebrochen
    # andere Sondierlösung x₀ + z₂ (wie im Plan): dieselbe Lösung, dieselben 3 Knoten
    x0b = [p + q for p, q in zip(u.x0, u.kern[1])]
    b = AH.im_kerngitter_zaehlen(u.kern, x0b)
    assert b.loesungen == [(1, 0, 1, 1, 0)] and b.knoten == 3
    # unzulässig: d' = (11, 12)
    u2 = AH.umformulieren(A, [11, 12])
    c = AH.im_kerngitter_zaehlen(u2.kern, u2.x0)
    assert c.loesungen == [] and not c.abgebrochen


def test_unzulaessiges_ziel_naechster_gitterpunkt_hat_abstand_n_viertel_plus_vier(hand):
    A, _ = hand
    u = AH.umformulieren(A, [11, 12])
    red = L.lll(u.kern).basis
    import mks_enum as E
    res = E.aufzaehlen(red, R2=F(5, 4) + F(9, 2), ziel=([1 - 2 * v for v in u.x0], 2), modus="fest")
    assert sorted(dd for _, dd in res.kandidaten) == [F(21, 4)] * 2 and F(21, 4) == F(5, 4) + 4


@pytest.mark.parametrize("m,wiederholungen", [(2, 25), (3, 5)])
def test_loesungsmenge_stimmt_mit_brute_force_ueberein(m, wiederholungen):
    """Die Aufzählung liefert genau die Lösungsmenge (nicht nur die Zahl), auf Zufallsinstanzen beider Ziele (m = 3: Brute Force über 2²⁰ Belegungen, darum wenige)."""
    gefunden = 0
    for seed in range(wiederholungen):
        for ziel in I.ZIELE:
            A, d = I.market_split(7000 + seed, m, ziel)
            u, a = AH.loesungen_ueber_gitter(A, d)
            assert sorted(a.loesungen) == sorted(X.brute_force(A, d)), (m, seed, ziel)
            assert all(_dot(z, row) == 0 for z in u.kern for row in A) and len(u.kern) == 10 * (m - 1) - m
            gefunden += len(a.loesungen)
    assert gefunden >= 5


def test_m3_loesungszahl_gegen_meet_in_the_middle_auf_vielen_instanzen():
    gefunden = 0
    for seed in range(60):
        for ziel in I.ZIELE:
            A, d = I.market_split(7100 + seed, 3, ziel)
            _, a = AH.loesungen_ueber_gitter(A, d)
            assert len(a.loesungen) == X.meet_in_the_middle(A, d), (seed, ziel)
            gefunden += len(a.loesungen)
    assert gefunden >= 60                 # mindestens die geplanten Lösungen


def test_m4_aufzaehlung_gegen_meet_in_the_middle():
    for seed in range(6):
        for ziel in I.ZIELE:
            A, d = I.market_split(8000 + seed, 4, ziel)
            _, a = AH.loesungen_ueber_gitter(A, d, limit=100_000)
            assert not a.abgebrochen and len(a.loesungen) == X.meet_in_the_middle(A, d), (seed, ziel)


def test_abstandsbild_gerade_und_genau_fuer_nullEins_punkte(hand):
    A, d = hand
    u = AH.umformulieren(A, d)
    n = 5
    for lam in itertools.product(range(-3, 4), repeat=3):
        x = [u.x0[j] + sum(lam[k] * u.kern[k][j] for k in range(3)) for j in range(n)]
        d2 = sum((F(v) - F(1, 2)) ** 2 for v in x) - F(n, 4)
        assert d2.denominator == 1 and d2 % 2 == 0 and d2 >= 0
        assert (d2 == 0) == all(v in (0, 1) for v in x)


def test_gram_determinante_gegen_aat_fuer_kleine_n():
    """n = 7, m = 2: alle 21 Minoren; det(Gram(Z)) = det(A Aᵀ) ÷ g²."""
    zufall = [[3, 5, 2, 6, 4, 7, 1], [4, 1, 5, 2, 3, 6, 9]]
    d = [sum(z[j] for j in (0, 2, 3)) for z in zufall]
    u = AH.umformulieren(zufall, d)
    G = [[_dot(p, q) for q in u.kern] for p in u.kern]
    AAt = [[_dot(p, q) for q in zufall] for p in zufall]
    g = _ggt_minoren(zufall)
    assert _det(G) == _det(AAt) / g ** 2 and len(u.kern) == 5


def test_randfall_m_gleich_n_leerer_kern():
    """n = m: der Kern ist leer; x₀ allein ist die einzige ganzzahlige Lösung."""
    A, d = [[2, 1], [1, 1]], [3, 2]          # x = (1, 1)
    u = AH.umformulieren(A, d)
    assert u.kern == [] and sorted(u.x0) == [1, 1]
    a = AH.im_kerngitter_zaehlen(u.kern, u.x0)
    assert a.loesungen == [(1, 1)] and a.kerndimension == 0
    A2, d2 = [[2, 1], [1, 1]], [5, 3]        # x = (2, 1): nicht 0/1
    u2 = AH.umformulieren(A2, d2)
    assert AH.im_kerngitter_zaehlen(u2.kern, u2.x0).loesungen == []


def test_randfall_d_null_und_d_summe():
    A = [[3, 5, 2, 6, 4], [4, 1, 5, 2, 3]]
    u, a = AH.loesungen_ueber_gitter(A, [0, 0])
    assert a.loesungen == [(0, 0, 0, 0, 0)]
    u, a = AH.loesungen_ueber_gitter(A, [sum(A[0]), sum(A[1])])
    assert a.loesungen == [(1, 1, 1, 1, 1)]


def test_randfall_nullspalte_und_doppelte_spalten():
    A = [[3, 0, 2, 6, 3], [4, 0, 5, 2, 4]]       # Nullspalte 2 und doppelte Spalte 1 = 5
    d = [3 + 3, 4 + 4]
    u, a = AH.loesungen_ueber_gitter(A, d)
    assert sorted(a.loesungen) == sorted(X.brute_force(A, d))
    assert sorted(a.loesungen) == [(1, 0, 0, 0, 1), (1, 1, 0, 0, 1)]      # Spalten 0 und 4 gleich (je eine davon reicht nicht: beide nötig), Nullspalte frei


def test_randfall_ggt_der_minoren_groesser_eins():
    """Alle Einträge gerade: die Minoren haben ggT ≥ 4, ungerade d: keine ganzzahlige Lösung, die Trennung misslingt mit Meldung."""
    A = [[2, 4, 6, 2, 4], [4, 2, 2, 6, 8]]
    assert _ggt_minoren(A) >= 4
    with pytest.raises(AH.Trennung) as e:
        AH.umformulieren(A, [3, 5])
    assert "Trennung misslungen" in str(e.value)
    u, a = AH.loesungen_ueber_gitter(A, [6, 8])
    assert sorted(a.loesungen) == sorted(X.brute_force(A, [6, 8]))


def test_trennung_misslingt_bei_zu_kleinen_gewichten():
    """Mit N₂ = 1 zwingt die Reduktion die Gleichungen nicht mehr: die Kernzeilen sind keine."""
    A, d = I.market_split(3, 3, "geplant")
    with pytest.raises(AH.Trennung):
        AH.umformulieren(A, d, AH.DELTA, 1 << 10, 1)


def test_gewichte_n1_n2_sind_kein_parameter():
    for seed in range(4):
        A, d = I.market_split(300 + seed, 3, "cornuejols")
        for e1, e2 in ((5, 5), (10, 20), (20, 20), (10, 30), (1, 20)):
            u = AH.umformulieren(A, d, AH.DELTA, 1 << e1, 1 << e2)
            assert len(u.kern) == 17 and AH.ist_loesung(A, d, u.x0) and all(_dot(z, r) == 0 for z in u.kern for r in A)


def test_schranken_lambda_beschreibt_das_unit_intervall(hand):
    A, d = hand
    u = AH.umformulieren(A, d)
    Au, bu = AH.schranken_lambda(u.kern, u.x0)
    assert len(Au) == len(bu) == 10 and len(Au[0]) == 3
    for lam in itertools.product(range(-3, 4), repeat=3):
        x = [u.x0[j] + sum(lam[k] * u.kern[k][j] for k in range(3)) for j in range(5)]
        inside = all(_dot(row, lam) <= b for row, b in zip(Au, bu))
        assert inside == all(v in (0, 1) for v in x)


def _c_ueber_a(A, t):
    """Quadrat des Anteils von t im Zeilenraum von A (= senkrecht zum Kern): (A t)ᵀ (A Aᵀ)⁻¹ (A t), über A statt über den Kern."""
    m = len(A)
    G = [[F(_dot(p, q)) for q in A] for p in A]
    rhs = [sum(F(a) * b for a, b in zip(z, t)) for z in A]
    for c in range(m):
        for r in range(c + 1, m):
            f = G[r][c] / G[c][c]
            G[r] = [x - f * y for x, y in zip(G[r], G[c])]
            rhs[r] -= f * rhs[c]
    y = [F(0)] * m
    for i in range(m - 1, -1, -1):
        y[i] = (rhs[i] - sum(G[i][j] * y[j] for j in range(i + 1, m))) / G[i][i]
    return sum(sum(F(a) * b for a, b in zip(A[i], t)) * y[i] for i in range(m))


def test_orthogonaler_rest_gegen_rechnung_ueber_a(hand):
    A, d = hand
    u = AH.umformulieren(A, d)
    t = [F(1, 2) - v for v in u.x0]
    c = AH.orthogonaler_rest(u.kern, t)
    assert c == _c_ueber_a(A, t) and c >= 0
    for seed in range(8):
        for ziel in I.ZIELE:
            A2, d2 = I.market_split(50 + seed, 3, ziel)
            u2 = AH.umformulieren(A2, d2)
            t2 = [F(1, 2) - v for v in u2.x0]
            assert AH.orthogonaler_rest(u2.kern, t2) == _c_ueber_a(A2, t2)
            # c ist unabhängig von der Wahl der Sondierlösung (x₀ + Kernvektor)
            t3 = [a - b for a, b in zip(t2, u2.kern[0])]
            assert AH.orthogonaler_rest(u2.kern, t3) == AH.orthogonaler_rest(u2.kern, t2)


def test_ohne_den_senkrechten_anteil_lieferte_die_aufzaehlung_nichtloesungen():
    """Regression (Befund beim Bau): geplante Instanz m = 5, Nr. 2, Seed 10 651 002 hat c ≈ 1,86 > 1,5. Mit Radius² n/4 + ½ ohne Korrektur kommen drei Punkte
    (zwei außerhalb von {0, 1}ⁿ, Abstand² n/4 + 2), mit n/4 + ½ − c genau die eine Lösung."""
    import mks_enum as E
    seed = I.seed_messung(5, "geplant", 99, 2)
    A, d = I.market_split(seed, 5, "geplant")
    u = AH.umformulieren(A, d)
    t = [F(1, 2) - v for v in u.x0]
    c = AH.orthogonaler_rest(u.kern, t)
    assert 1.5 < float(c) < 2.0
    a = AH.im_kerngitter_zaehlen(u.kern, u.x0)
    assert len(a.loesungen) == 1 and all(v in (0, 1) for v in a.loesungen[0]) and AH.ist_loesung(A, d, a.loesungen[0])
    B = L.lll(u.kern).basis
    alt = E.aufzaehlen(B, R2=F(40, 4) + F(1, 2), ziel=([1 - 2 * v for v in u.x0], 2), modus="fest")
    assert sorted(dd for _, dd in alt.kandidaten) == [F(10), F(12), F(12)] and alt.knoten > a.knoten
    assert X.meet_in_the_middle(A, d) == 1


def test_zu_weit_vom_kern_entfernt_keine_punkte_und_keine_knoten():
    """Ist c größer als n/4 + ½, gibt es schon wegen des Anteils senkrecht zum Kern keinen 0/1-Punkt: 0 Knoten."""
    a = AH.im_kerngitter_zaehlen([[1, -1]], [10, 10], AH.DELTA)       # Kern (1, −1), x₀ weit weg von ½·1
    assert a.loesungen == [] and a.knoten == 0

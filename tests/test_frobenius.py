"""Gebinde und Frobenius-Zahl: Sieb gegen Restklassenverfahren (zwei Wege), Handwerte, Satz von Sylvester, Schranke von Schur, Kern und Sondierlösung."""

import math
import random
from fractions import Fraction as F

import pytest

import mks_frobenius as FR
import mks_instanz as I


def test_handwerte_6_9_20():
    F_, nicht = FR.sieb([6, 9, 20], 200)
    assert F_ == 43 and len(nicht) == 22
    assert nicht == [1, 2, 3, 4, 5, 7, 8, 10, 11, 13, 14, 16, 17, 19, 22, 23, 25, 28, 31, 34, 37, 43]
    rk = FR.restklassen([6, 9, 20])
    assert rk.dist == [0, 49, 20, 9, 40, 29] and rk.F == 43 == 49 - 6 and rk.nicht_bestellbar == 22 and rk.pops == 6
    assert FR.bestellungen([6, 9, 20], 44) == 2 and FR.bestellungen([6, 9, 20], 43) == 0
    assert FR.bestellbar([6, 9, 20], 44) and not FR.bestellbar([6, 9, 20], 43)


def test_sylvester_fuer_zwei_gebinde():
    for a, b in ((5, 8), (3, 7), (4, 9), (11, 13)):
        F_, nicht = FR.sieb([a, b], a * b + 5)
        assert F_ == a * b - a - b and len(nicht) == (a - 1) * (b - 1) // 2
        rk = FR.restklassen([a, b])
        assert rk.F == a * b - a - b and rk.nicht_bestellbar == (a - 1) * (b - 1) // 2


def test_sieb_gegen_restklassen_auf_zufallsgebinden():
    zufall = random.Random(11)
    for _ in range(60):
        n = zufall.choice([2, 3, 4, 5])
        while True:
            a = sorted(set(zufall.randrange(2, 40) for _ in range(n)))
            if len(a) >= 2 and FR.ggt(a) == 1:
                break
        rk = FR.restklassen(a)
        grenze = FR.schur_schranke(a) + 3
        F_, nicht = FR.sieb(a, max(grenze, 2))
        assert (F_, len(nicht)) == (rk.F, rk.nicht_bestellbar), a
        assert rk.F <= FR.schur_schranke(a), a
        # bestellbar über Restklassen gegen Sieb für alle g bis zur Grenze
        s = set(nicht)
        assert all(FR.bestellbar(a, g, rk) == (g not in s) for g in range(1, max(grenze, 2) + 1)), a


def test_ein_gebinde_und_teilerfremdheit():
    with pytest.raises(ValueError):
        FR.restklassen([4, 6])           # ggT 2
    assert FR.sieb([1, 5], 20) == (0, [])      # Gebindegröße 1: alles bestellbar
    rk = FR.restklassen([1, 5])
    assert rk.dist == [0] and rk.F == -1 and rk.nicht_bestellbar == 0      # F = −1: keine Zahl ist nicht bestellbar (Konvention des Restklassenverfahrens)


def test_schur_schranke_formel():
    assert FR.schur_schranke([6, 9, 20]) == 5 * 19 - 1 == 94 and FR.schur_schranke([5, 8]) == 4 * 7 - 1 == 27


def test_bestellbar_negativ():
    assert not FR.bestellbar([6, 9, 20], -1) and FR.bestellbar([6, 9, 20], 0)


@pytest.mark.parametrize("a", [[6, 9, 20], [5, 8, 13], [101, 205, 307, 411]])
def test_kern_und_sonde(a):
    for g in (43, 44, 100):
        Z, x0 = FR.kern_und_sonde(a, g)
        assert len(Z) == len(a) - 1 and all(sum(c * v for c, v in zip(a, z)) == 0 for z in Z)
        assert sum(c * v for c, v in zip(a, x0)) == g
        # Gram-Determinante des Kerns = Σ a_i² (ggT 1): der Kern ist der ganze ganzzahlige Kern
        G = [[sum(x * y for x, y in zip(p, q)) for q in Z] for p in Z]
        assert _det(G) == sum(c * c for c in a)


def _det(M):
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
            M[r] = [x - f * y for x, y in zip(M[r], M[c])]
    return det


def test_gitterdarstellung_der_bestellungen_gegen_aufzaehlung():
    """x ≥ 0 mit a·x = g sind genau die Punkte x₀ + λ·Z mit x ≥ 0: gegen die Aufzählung `bestellungen`."""
    a = [6, 9, 20]
    for g in (43, 44, 64, 100):
        Z, x0 = FR.kern_und_sonde(a, g)
        pts = set()
        for l1 in range(-40, 41):
            for l2 in range(-40, 41):
                x = tuple(x0[k] + l1 * Z[0][k] + l2 * Z[1][k] for k in range(3))
                if all(v >= 0 for v in x):
                    pts.add(x)
        assert len(pts) == FR.bestellungen(a, g), g


def test_grosse_gebinde_eine_probe_schur_und_bestellbarkeit():
    """Klasse „groß“: eine Instanz (≈ 1 s): F ≤ Schur, g = F nicht bestellbar, g = F + 1 bestellbar (zwei Restklassen-Abfragen, andere Seite: Kern und Sonde exakt)."""
    a = I.gebinde(I.seed_gebinde("gross", 4, 0), 4, "gross")
    rk = FR.restklassen(a)
    assert 0 < rk.F <= FR.schur_schranke(a)
    assert not FR.bestellbar(a, rk.F, rk) and FR.bestellbar(a, rk.F + 1, rk)
    Z, x0 = FR.kern_und_sonde(a, rk.F + 1)
    assert sum(c * v for c, v in zip(a, x0)) == rk.F + 1 and len(Z) == 3

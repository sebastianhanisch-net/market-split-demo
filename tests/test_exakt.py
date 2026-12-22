"""Exakte Zählung auf drei Wegen (Orakel gegeneinander): Brute Force, Meet-in-the-Middle, Tiefensuche; dazu Handwerte und Randfälle."""

import itertools

import pytest

import mks_exakt as X
import mks_instanz as I


def _zaehle_roh(A, d):
    """Vierter Weg ohne numpy: itertools über alle Belegungen."""
    n = len(A[0])
    return sum(1 for x in itertools.product((0, 1), repeat=n) if all(sum(a * v for a, v in zip(z, x)) == di for z, di in zip(A, d)))


def test_handbeispiel_alle_wege(hand):
    A, d = hand
    assert X.brute_force(A, d) == [(1, 0, 1, 1, 0)]
    assert X.meet_in_the_middle(A, d) == 1 and _zaehle_roh(A, d) == 1
    assert X.tiefensuche(A, d) == (1, 23, False)
    assert X.tiefensuche(A, [11, 12]) == (0, 17, False)
    assert X.meet_in_the_middle(A, [11, 12]) == 0 == len(X.brute_force(A, [11, 12]))
    assert X.meet_in_the_middle(A, [10, 7]) == 0          # Cornuéjols-Ziel der Handbeispiel-Zeilen


@pytest.mark.parametrize("m", [1, 2, 3])
@pytest.mark.parametrize("amax", [9, 99])
def test_drei_wege_stimmen_auf_zufallsinstanzen_ueberein(m, amax):
    zaehler = 0
    for seed in range(40):
        for ziel in I.ZIELE:
            A, d = I.market_split(1000 + seed, max(m, 2), ziel, amax)
            A = [z[:12] for z in A[:m]]          # n = 12: Brute Force gegen alles
            d = [sum(a * x for a, x in zip(z, (1, 0, 1, 1, 0, 1, 0, 0, 1, 1, 0, 1))) for z in A] if ziel == "geplant" else [sum(z) // 2 for z in A]
            wahr = _zaehle_roh(A, d)
            assert X.meet_in_the_middle(A, d) == wahr == len(X.brute_force(A, d)) == X.tiefensuche(A, d)[0], (m, seed, ziel)
            zaehler += wahr > 0
    assert zaehler > 20          # die Familie enthält zulässige Instanzen (sonst prüft der Test nichts)


def test_meet_in_the_middle_auf_dem_vollen_m3_und_m4():
    """n = 20 und n = 30: gegen Brute Force (m = 3) und gegen die Tiefensuche (m = 4, kleine Koeffizienten, damit sie fertig wird)."""
    A, d = I.market_split(3, 3, "geplant")
    assert X.meet_in_the_middle(A, d) == len(X.brute_force(A, d)) >= 1
    A, d = I.market_split(3, 3, "cornuejols", 9)
    assert X.meet_in_the_middle(A, d) == X.tiefensuche(A, d)[0] > 0


def test_tiefensuche_deckel_gibt_untergrenze():
    A, d = I.market_split(3, 3, "cornuejols", 9)
    s, kn, ab = X.tiefensuche(A, d, 100)
    assert ab and kn == 101 and s <= X.meet_in_the_middle(A, d)


def test_teilsummen_zaehleinheit():
    assert [X.teilsummen(n) for n in (10, 20, 30, 40)] == [64, 2048, 65536, 2 * 2 ** 20]
    assert X.teilsummen(5) == 4 + 8


def test_brute_force_grenze():
    with pytest.raises(ValueError):
        X.brute_force([[1] * 23], [3])
    with pytest.raises(ValueError):
        X.meet_in_the_middle([[1] * 45], [3])


def test_randfaelle():
    # d = 0: nur x = 0 (positive Einträge); mit Nullspalte verdoppelt sich die Zahl
    assert X.meet_in_the_middle([[1, 2, 3]], [0]) == 1 == len(X.brute_force([[1, 2, 3]], [0]))
    assert X.meet_in_the_middle([[1, 2, 0]], [0]) == 2 == len(X.brute_force([[1, 2, 0]], [0]))
    # d = Summe: nur x = 1
    assert X.meet_in_the_middle([[1, 2, 3], [4, 5, 6]], [6, 15]) == 1
    # doppelte Spalten: (1) + (1) = 1 hat zwei Lösungen
    assert X.meet_in_the_middle([[1, 1]], [1]) == 2 == X.tiefensuche([[1, 1]], [1])[0]
    # d größer als die Summe, negatives d: keine Lösung
    assert X.meet_in_the_middle([[1, 2]], [4]) == 0 == X.tiefensuche([[1, 2]], [4])[0]
    assert X.meet_in_the_middle([[1, 2]], [-1]) == 0
    # n = 1
    assert X.meet_in_the_middle([[5]], [5]) == 1 and X.meet_in_the_middle([[5]], [0]) == 1 and X.meet_in_the_middle([[5]], [3]) == 0
    # n = 2 (kleinster Fall mit zwei Hälften)
    assert X.meet_in_the_middle([[1, 2]], [3]) == 1


def test_negative_eintraege_werden_abgelehnt():
    with pytest.raises(ValueError):
        X.meet_in_the_middle([[1, -2]], [0])


def test_codierung_ist_eindeutig_auch_bei_grossen_zielen():
    """Die gemischte Basis darf nie zwei verschiedene Teilsummenpaare gleich codieren: viele Zufallsziele (auch ohne Lösung) gegen Brute Force."""
    import random
    zufall = random.Random(5)
    for _ in range(60):
        n = 14
        A = [[zufall.randrange(0, 40) for _ in range(n)] for _ in range(3)]
        d = [zufall.randrange(0, sum(z) + 30) for z in A]
        assert X.meet_in_the_middle(A, d) == len(X.brute_force(A, d)), (A, d)

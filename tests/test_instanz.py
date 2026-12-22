"""Erzeuger: Bereiche, Zeilensummen, Seed-Stabilität, Ziele, Seedblöcke (ohne Überlapp), Gebinde (ggT 1, aufsteigend, verschieden)."""

import math

import pytest

import mks_constants as C
import mks_instanz as I


@pytest.mark.parametrize("m", [1, 2, 3, 4, 5])
def test_form_und_bereich(m):
    A, d = I.market_split(123, m, "cornuejols")
    assert len(A) == m and all(len(z) == 10 * (m - 1) == I.variablenzahl(m) for z in A)
    assert all(0 <= v <= 99 for z in A for v in z) and len(d) == m


def test_variablenzahl_und_m_null():
    assert [I.variablenzahl(m) for m in (1, 2, 3, 4, 5, 6, 7)] == [0, 10, 20, 30, 40, 50, 60]
    with pytest.raises(ValueError):
        I.variablenzahl(0)


def test_cornuejols_ziel_ist_die_halbe_zeilensumme_abgerundet():
    A, d = I.market_split(7, 3, "cornuejols")
    assert d == [sum(z) // 2 for z in A]
    assert all(2 * di in (sum(z), sum(z) - 1) for z, di in zip(A, d))


def test_geplant_hat_immer_eine_loesung_und_zwar_aus_dem_erzeuger():
    for seed in range(40):
        A, d = I.market_split(seed, 2, "geplant")
        n = len(A[0])
        # Brute Force über alle 2^10 Belegungen: mindestens eine Lösung
        gut = any(all(sum(a * ((b >> j) & 1) for j, a in enumerate(z)) == di for z, di in zip(A, d)) for b in range(1 << n))
        assert gut, seed


def test_kleine_koeffizienten_liegen_in_0_bis_9():
    A, _ = I.market_split(5, 4, "geplant", 9)
    assert max(max(z) for z in A) <= 9 and max(max(z) for z in A) >= 8


def test_gleicher_seed_gleiche_instanz_anderer_seed_andere():
    assert I.market_split(5, 3, "geplant") == I.market_split(5, 3, "geplant")
    assert I.market_split(5, 3, "geplant") != I.market_split(6, 3, "geplant")


def test_geplant_und_cornuejols_teilen_dieselbe_matrix():
    """Erst A, dann x*: bei gleichem Seed ist A gleich, nur d unterscheidet sich."""
    assert I.market_split(9, 3, "geplant")[0] == I.market_split(9, 3, "cornuejols")[0]


def test_falsches_ziel_wird_abgelehnt():
    with pytest.raises(ValueError):
        I.market_split(1, 2, "irgendwas")
    with pytest.raises(ValueError):
        I.seed_messung(2, "irgendwas", 99, 0)
    with pytest.raises(ValueError):
        I.seed_messung(2, "geplant", 99, 100)


def test_seedbloecke_der_messung_sind_disjunkt_und_liegen_im_bereich_von_stueck_6():
    seeds = set()
    n = 0
    for m in range(2, 8):
        for ziel in I.ZIELE:
            for amax in (99, 9):
                for block in (0, 2000, 3000):
                    if block and (ziel != "cornuejols" or amax != 99):
                        with pytest.raises(ValueError):
                            I.seed_messung(m, ziel, amax, 0, block)
                        continue
                    for nr in range(0, 40):
                        seeds.add(I.seed_messung(m, ziel, amax, nr, block))
                        n += 1
    for nr in range(300):
        for m in range(2, 6):
            seeds.add(I.seed_zulaessig(m, nr))
            n += 1
    for kl in ("mittel", "gross"):
        for g in (4, 5, 6):
            for nr in range(4):
                seeds.add(I.seed_gebinde(kl, g, nr))
                n += 1
    assert len(seeds) == n, "zwei Messreihen ziehen dieselbe Instanz"
    assert min(seeds) >= 10_600_000 and max(seeds) < 10_700_000 and C.SEED_MAX < I.SEED_BASIS


@pytest.mark.parametrize("klasse", ["mittel", "gross"])
def test_gebinde_sind_aufsteigend_verschieden_teilerfremd_und_im_bereich(klasse):
    lo, hi = I.KLASSEN[klasse]
    for n in (4, 5, 6):
        for nr in range(4):
            a = I.gebinde(I.seed_gebinde(klasse, n, nr), n, klasse)
            assert a == sorted(set(a)) and len(a) == n and lo <= a[0] and a[-1] <= hi
            g = 0
            for v in a:
                g = math.gcd(g, v)
            assert g == 1

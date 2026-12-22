"""Erzeuger der Instanzen: Market Split (Cornuéjols/Dawande) und Gebinde (Frobenius). Zufall nur SplitMix64 (`mks_rng.py`).

Market Split: m Gleichungen A x = d mit n = 10 (m − 1) Variablen x ∈ {0, 1}, Einträge gleichverteilt in 0 … amax (amax = 99; Gegenfall „klein“: 9).
Zwei Ziele, nie vermischen: „cornuejols“ d_i = ⌊Σ_j a_ij ÷ 2⌋ (Lösung nur manchmal) und „geplant“ d = A x* mit zufälligem x* (Lösung existiert).

Seeds der Messung (Stück 6 der Linie, ab 10 000 000 + 100 000·6 = 10 600 000, ZUSCHNITT §8.2), jeder Block mit eigenem Versatz, damit keine zwei Messreihen
dieselbe Instanz ziehen: Hauptmessung `SEED_BASIS + 10 000 m + 1 000 geplant + 100 klein + Nr.`, Grenze `+ 2 000`, Empfindlichkeit `+ 3 000`,
Gebinde `SEED_GEBINDE + 1 000 Klasse + 100 n + Nr.`, Zulässigkeitsanteil `SEED_ZULAESSIG + 1 000 m + Nr.`."""

import math

import mks_rng as R

SEED_BASIS = 10_600_000
SEED_GEBINDE = 10_675_000
SEED_ZULAESSIG = 10_680_000

ZIELE = ("cornuejols", "geplant")
KLASSEN = {"mittel": (2_000, 20_000), "gross": (100_000, 1_000_000)}


def variablenzahl(m):
    """n = 10 (m − 1) Variablen bei m Gleichungen (Cornuéjols/Dawande)."""
    if m < 1:
        raise ValueError("m muss mindestens 1 sein")
    return 10 * (m - 1)


def seed_messung(m, ziel, amax, nr, block=0):
    """Seed der Instanz Nr. `nr` (0 … 99) der Hauptmessung (block = 0), der Grenze (2 000) oder der Empfindlichkeit (3 000)."""
    if ziel not in ZIELE:
        raise ValueError("Ziel muss „cornuejols“ oder „geplant“ sein")
    if not 0 <= nr < 100:
        raise ValueError("Nr. muss in 0 … 99 liegen")
    if block and (ziel != "cornuejols" or amax != 99):
        raise ValueError("Die Blöcke Grenze (2 000) und Empfindlichkeit (3 000) gibt es nur für Cornuéjols mit Einträgen 0 … 99 (sonst überlappen die Seeds)")
    return SEED_BASIS + 10_000 * m + block + 1_000 * (ziel == "geplant") + 100 * (amax == 9) + nr


def seed_zulaessig(m, nr):
    return SEED_ZULAESSIG + 1_000 * m + nr


def market_split(seed, m, ziel, amax=99):
    """(A, d): A hat m Zeilen und n = 10 (m − 1) Spalten mit Einträgen 0 … amax; d nach `ziel`. Erst A, dann (nur „geplant“) x*."""
    if ziel not in ZIELE:
        raise ValueError("Ziel muss „cornuejols“ oder „geplant“ sein")
    n = variablenzahl(m)
    rng = R.SplitMix64(seed)
    A = [[rng.below(amax + 1) for _ in range(n)] for _ in range(m)]
    if ziel == "geplant":
        xs = [rng.below(2) for _ in range(n)]
        d = [sum(a * x for a, x in zip(zeile, xs)) for zeile in A]
    else:
        d = [sum(zeile) // 2 for zeile in A]
    return A, d


def seed_gebinde(klasse, n, nr):
    return SEED_GEBINDE + 1_000 * (1 if klasse == "mittel" else 2) + 100 * n + nr


def gebinde(seed, n, klasse):
    """n verschiedene Gebindegrößen (aufsteigend, ggT 1) aus dem Bereich der Klasse; es wird gezogen, bis beides gilt."""
    lo, hi = KLASSEN[klasse]
    rng = R.SplitMix64(seed)
    while True:
        a = sorted({lo + rng.below(hi - lo + 1) for _ in range(n)})
        if len(a) == n:
            g = 0
            for v in a:
                g = math.gcd(g, v)
            if g == 1:
                return a

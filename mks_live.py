"""Live-Rechnung der Demo: eine Market-Split-Instanz in allen Verfahren, die auf dem Server schnell genug sind, und die Gebinde-Rechnung.

Zähleinheiten (nie über Verfahren hinweg vergleichen): Belegungen (Brute Force, 2ⁿ), Teilsummen (Meet-in-the-Middle), Knoten der Tiefensuche, Knoten der
Gitteraufzählung (Zählregel von `mks_enum`), Vertauschungen (LLL), Heap-Pops (Restklassenverfahren). Löser (HiGHS, CP-SAT) rechnen hier **nie** live: ihre Zahlen
stehen in `mks_eingefroren.json`."""

from dataclasses import dataclass
from typing import Optional

import mks_ahl as AH
import mks_constants as C
import mks_exakt as X
import mks_frobenius as FR
import mks_instanz as I


@dataclass(frozen=True)
class Analyse:
    m: int
    n: int
    ziel: str
    amax: int
    seed: int
    A: tuple
    d: tuple
    fehler: Optional[str]            # Meldung, wenn die Trennung in Kern und Sondierlösung misslingt
    kerndimension: int
    vertauschungen: int              # LLL des AHL-Gitters (n + 1 Zeilen)
    max_A: int
    max_kern: int
    x0: Optional[tuple]
    kern: tuple
    anzahl: Optional[int]            # exakte Lösungszahl (Meet-in-the-Middle); None bei m = 5 (nur eingefroren)
    teilsummen: Optional[int]
    brute: Optional[int]             # Lösungszahl durch Brute Force (n ≤ 20), sonst None
    dfs: Optional[tuple]             # (lösungen, knoten, abgebrochen)
    enum_knoten: Optional[int]
    enum_loesungen: Optional[tuple]  # Lösungen als Tupel; None bei m = 5 oder Abbruch
    enum_abgebrochen: bool
    enum_vertauschungen: int
    loesung_bsp: Optional[tuple]     # eine Lösung zum Anzeigen (falls es eine gibt)


def analysiere(m, ziel, amax, seed):
    """Alles, was live geht: bis m = LIVE_M_VOLL jede Spalte; bei m = 5 nur die Umformulierung (Kern, Sondierlösung)."""
    A, d = I.market_split(seed, m, ziel, amax)
    n = len(A[0])
    max_A = max(max(z) for z in A)
    try:
        u = AH.umformulieren(A, d, C.DELTA)
    except AH.Trennung as e:
        return Analyse(m, n, ziel, amax, seed, tuple(map(tuple, A)), tuple(d), str(e), 0, 0, max_A, 0, None, (), None, None, None, None, None, None, False, 0, None)
    voll = m <= C.LIVE_M_VOLL
    anzahl = X.meet_in_the_middle(A, d) if voll else None
    brute = len(X.brute_force(A, d)) if n <= C.LIVE_BRUTE_N_MAX else None
    dfs = X.tiefensuche(A, d, C.LIVE_DFS_LIMIT) if voll else None
    ae = AH.im_kerngitter_zaehlen(u.kern, u.x0, C.DELTA, C.LIVE_ENUM_LIMIT) if voll else None
    loes = tuple(ae.loesungen) if ae is not None and not ae.abgebrochen else None
    if ae is not None:
        for x in ae.loesungen:
            assert all(v in (0, 1) for v in x) and AH.ist_loesung(A, d, x)
    return Analyse(
        m, n, ziel, amax, seed, tuple(map(tuple, A)), tuple(d), None, len(u.kern), u.vertauschungen, max_A, max(abs(v) for z in u.kern for v in z),
        tuple(u.x0), tuple(map(tuple, u.kern)), anzahl, X.teilsummen(n) if voll else None, brute, dfs,
        ae.knoten if ae is not None else None, loes, bool(ae.abgebrochen) if ae is not None else False, ae.vertauschungen if ae is not None else 0,
        loes[0] if loes else None,
    )


def zulaessig_anteil(m, reps, amax=99):
    """(zulässige Instanzen, Instanzen, Lösungszahlen der zulässigen) für Cornuéjols-Instanzen der Zulässigkeitsmessung (Seeds `seed_zulaessig`), exakt gezählt."""
    zahlen = []
    for nr in range(reps):
        A, d = I.market_split(I.seed_zulaessig(m, nr), m, "cornuejols", amax)
        zahlen.append(X.meet_in_the_middle(A, d))
    return sum(1 for c in zahlen if c > 0), reps, sorted(c for c in zahlen if c > 0)


def klein_vergleich(m=C.LIVE_KLEIN_M, reps=C.LIVE_KLEIN_REPS):
    """Experiment 2 live: je `reps` Cornuéjols- und geplante Instanzen mit Einträgen 0 … 99 und 0 … 9 (Seeds der Hauptmessung ab Nr. 0, Nr. < 100), Lösungszahlen exakt.
    Rückgabe {(amax, ziel): {"zulaessig": k, "instanzen": reps, "median_loesungen": …}}."""
    out = {}
    for amax in (99, 9):
        for ziel in I.ZIELE:
            zahlen = []
            for nr in range(reps):
                A, d = I.market_split(I.seed_messung(m, ziel, amax, nr), m, ziel, amax)
                zahlen.append(X.meet_in_the_middle(A, d))
            zahlen.sort()
            mitte = len(zahlen) // 2
            median = zahlen[mitte] if len(zahlen) % 2 else (zahlen[mitte - 1] + zahlen[mitte]) / 2
            out[(amax, ziel)] = dict(zulaessig=sum(1 for c in zahlen if c > 0), instanzen=reps, median_loesungen=median, maximum=zahlen[-1])
    return out


@dataclass(frozen=True)
class GebindeAnalyse:
    a: tuple
    seed: Optional[int]
    F: Optional[int]
    live_F: bool                    # F live gerechnet (sonst aus den eingefrorenen Messdaten)
    pops: Optional[int]
    nicht_bestellbar: Optional[int]
    dist: Optional[tuple]
    schur: int
    kern_F: tuple
    x0_F: tuple
    kern_F1: tuple
    x0_F1: tuple


def gebinde_analyse(a, F=None, seed=None):
    """Frobenius-Zahl (live, falls a₁ ≤ LIVE_GEBINDE_A_MAX, sonst muss `F` aus der eingefrorenen Messung kommen) und Kern mit Sondierlösung für g = F und g = F + 1."""
    live = F is None
    if live:
        rk = FR.restklassen(list(a))
        F = rk.F
        pops, nicht, dist = rk.pops, rk.nicht_bestellbar, tuple(rk.dist)
    else:
        pops = nicht = dist = None
    kF, xF = FR.kern_und_sonde(list(a), F)
    kF1, xF1 = FR.kern_und_sonde(list(a), F + 1)
    return GebindeAnalyse(tuple(a), seed, F, live, pops, nicht, dist, FR.schur_schranke(list(a)), tuple(map(tuple, kF)), tuple(xF), tuple(map(tuple, kF1)), tuple(xF1))

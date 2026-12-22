"""Umformulierung nach Aardal/Hurkens/Lenstra (AHL) und Aufzählung im Kerngitter für Market Split.

Aufgabe: A x = d mit x ∈ {0,1}ⁿ (A: m × n). **Gitter** = Menge aller ganzzahligen Linearkombinationen von Basisvektoren (Zeilen).
Basis des AHL-Gitters (n + 1 Zeilen, n + 1 + m Spalten): (e_j | 0 | N₂ a_j) für j = 1 … n und (0 | N₁ | −N₂ d). Nach der LLL-Reduktion (`mks_lll`) haben
n − m Zeilen nur Nullen im Rest (Kern von A) und eine Zeile ±N₁ an der mittleren Stelle (ganzzahlige Sondierlösung x₀ mit A x₀ = d). Alle ganzzahligen
Lösungen sind dann x = x₀ + Σ λ_k z_k. Hier: N₁ = 2¹⁰, N₂ = 2²⁰ (Frobenius mit einer Gleichung: N₂ = 2²⁴).

Abstandsbild: Für ganzzahliges x ist |x − ½·1|² = n/4 + Σ x_j (x_j − 1), und jeder Summand x_j (x_j − 1) ist 0 für x_j ∈ {0, 1}, sonst mindestens 2.
Alle Punkte x₀ + Gitter im Radius² n/4 + ½ um ½·1 sind also 0/1-Punkte: **jedes Blatt der Aufzählung ist eine Lösung**.
Das Kerngitter hat nur n − m Dimensionen: der Teil des Ziels ½·1 − x₀ **senkrecht** zum Kern (Quadrat c, exakt in Brüchen) hat bei jedem Gitterpunkt denselben Anteil am Abstand²;
die Aufzählung rechnet nur im Kern. Der wirksame Radius² ist darum n/4 + ½ − c (wie im Handbeispiel des Plans: „R² − Restabstand“). Ohne diese Korrektur liefert die
Aufzählung ab m = 5 auch Punkte außerhalb von {0, 1}ⁿ (gefunden beim Messen: geplante Instanz m = 5, Nr. 2, Seed 10 651 002, c ≈ 1,86).
Zähleinheit der Aufzählung: Knoten nach der Zählregel von `mks_enum` (Stück 2); nie mit HiGHS-Knoten oder Verzweigungen von CP-SAT vergleichen."""

from fractions import Fraction
from typing import NamedTuple

import mks_enum as E
import mks_lll as L

N1 = 1 << 10
N2 = 1 << 20
DELTA = (99, 100)


class AHL(NamedTuple):
    kern: list             # n − m Zeilen: Basis der ganzzahligen Lösungen von A z = 0 (nach LLL des AHL-Gitters)
    x0: list               # ganzzahlige Sondierlösung A x0 = d
    vertauschungen: int    # Zähleinheit der LLL-Reduktion des AHL-Gitters (Größe n + 1)
    dimension: int         # n + 1


class Trennung(ValueError):
    """Die Trennung in Kern und Sondierlösung misslingt (z. B. hat A x = d keine ganzzahlige Lösung, oder N₁, N₂ sind zu klein gewählt)."""


def ahl_basis(A, d, n1=N1, n2=N2):
    """Die n + 1 Zeilen des AHL-Gitters."""
    m, n = len(A), len(A[0])
    B = [[1 if i == j else 0 for i in range(n)] + [0] + [n2 * A[r][j] for r in range(m)] for j in range(n)]
    B.append([0] * n + [n1] + [-n2 * x for x in d])
    return B


def umformulieren(A, d, delta=DELTA, n1=N1, n2=N2):
    """Kern und Sondierlösung von A x = d (LLL des AHL-Gitters mit δ = `delta`). Wirft `Trennung`, wenn sie nicht gelingt."""
    m, n = len(A), len(A[0])
    r = L.lll(ahl_basis(A, d, n1, n2), delta)
    kern, x0 = [], None
    for zeile in r.basis:
        rest = zeile[n + 1:]
        if all(t == 0 for t in rest) and zeile[n] == 0:
            kern.append(list(zeile[:n]))
        elif all(t == 0 for t in rest) and abs(zeile[n]) == n1 and x0 is None:
            x0 = list(zeile[:n]) if zeile[n] == n1 else [-v for v in zeile[:n]]
    if len(kern) != n - m or x0 is None:
        raise Trennung(f"Trennung misslungen: {len(kern)} Kernzeilen (erwartet {n - m}), Sondierlösung {'vorhanden' if x0 is not None else 'fehlt'}")
    return AHL(kern, x0, r.vertauschungen, n + 1)


def ist_loesung(A, d, x):
    return all(sum(a * v for a, v in zip(zeile, x)) == di for zeile, di in zip(A, d))


class Aufzaehlung(NamedTuple):
    loesungen: list        # alle gefundenen 0/1-Lösungen (Tupel), nach Abstand und Koeffizienten sortiert
    knoten: int            # Knoten der Aufzählung (bei Abbruch: Untergrenze)
    abgebrochen: bool
    vertauschungen: int    # LLL des Kerngitters (zweiter Durchgang, δ wie angegeben)
    kerndimension: int


def orthogonaler_rest(B, t):
    """Quadrat des Teils von t senkrecht zum Zeilenraum von B (exakt in Brüchen): c = |t|² − (B t)ᵀ (B Bᵀ)⁻¹ (B t)."""
    k = len(B)
    G = [[Fraction(sum(a * b for a, b in zip(B[i], B[j]))) for j in range(k)] for i in range(k)]
    rhs = [sum(Fraction(a) * b for a, b in zip(B[i], t)) for i in range(k)]
    # Gauß-Elimination G y = rhs (G positiv definit, kein Zeilentausch nötig)
    for c in range(k):
        for r in range(c + 1, k):
            f = G[r][c] / G[c][c]
            if f:
                G[r] = [x - f * y for x, y in zip(G[r], G[c])]
                rhs[r] -= f * rhs[c]
    y = [Fraction(0)] * k
    for i in range(k - 1, -1, -1):
        y[i] = (rhs[i] - sum(G[i][j] * y[j] for j in range(i + 1, k))) / G[i][i]
    ausdruck = sum(sum(Fraction(a) * b for a, b in zip(B[i], t)) * y[i] for i in range(k))
    return sum(Fraction(v) ** 2 for v in t) - ausdruck


def im_kerngitter_zaehlen(kern, x0, delta=DELTA, limit=None):
    """Alle 0/1-Lösungen x = x₀ + Σ λ_k z_k: Aufzählung aller Gitterpunkte im Radius² n/4 + ½ − c um ½·1 − x₀ im Kerngitter (vorher mit δ reduziert; c = Rest senkrecht zum Kern).
    Leeres Kerngitter (n = m): x₀ allein ist die einzige Möglichkeit."""
    n = len(x0)
    if not kern:
        gut = all(v in (0, 1) for v in x0)
        return Aufzaehlung([tuple(x0)] if gut else [], 1, False, 0, 0)
    red = L.lll(kern, delta)
    B = red.basis
    c = orthogonaler_rest(B, [Fraction(1, 2) - v for v in x0])
    radius2 = Fraction(n, 4) + Fraction(1, 2) - c
    if radius2 < 0:
        return Aufzaehlung([], 0, False, red.vertauschungen, len(B))          # schon der Teil senkrecht zum Kern ist zu weit: kein 0/1-Punkt
    res = E.aufzaehlen(B, R2=radius2, ziel=([1 - 2 * v for v in x0], 2), modus="fest", limit=limit)
    loesungen = []
    for xk, _d2 in res.kandidaten:
        v = E.gittervektor(B, xk)
        x = tuple(a + b for a, b in zip(x0, v))
        loesungen.append(x)
    return Aufzaehlung(loesungen, res.knoten, res.abgebrochen, red.vertauschungen, len(B))


def loesungen_ueber_gitter(A, d, delta=DELTA, limit=None):
    """Ganze Kette: umformulieren, Kerngitter aufzählen; jede gelieferte Lösung wird exakt gegen A x = d und {0, 1} geprüft (sonst AssertionError)."""
    u = umformulieren(A, d, delta)
    a = im_kerngitter_zaehlen(u.kern, u.x0, delta, limit)
    for x in a.loesungen:
        assert all(v in (0, 1) for v in x) and ist_loesung(A, d, x), "Aufzählung lieferte eine Nichtlösung"
    return u, a


def schranken_lambda(kern, x0):
    """Das umformulierte System für einen Löser: Zeilen (Au, bu) mit Au λ ≤ bu, d. h. 0 ≤ x₀ + Zᵀ λ ≤ 1 (je Variable zwei Zeilen)."""
    n, k = len(x0), len(kern)
    Au = [[kern[kk][j] for kk in range(k)] for j in range(n)] + [[-kern[kk][j] for kk in range(k)] for j in range(n)]
    bu = [1 - x0[j] for j in range(n)] + [x0[j] for j in range(n)]
    return Au, bu

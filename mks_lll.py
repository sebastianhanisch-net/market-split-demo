"""Ganzzahlige LLL-Reduktion (Lenstra, Lenstra, Lovász) nach Cohen, Algorithmus 2.6.7, eigene Niederschrift. Nur Standardbibliothek.

Dieses Modul gehört dem Stück 2 der Linie „Gitterreduktion erklärt“ (`lll-reduktion-demo`); die anderen Stücke kopieren die Datei
byteweise und ändern nur den Dateinamen (ZUSCHNITT §8.2). Darum importiert sie nichts aus der Demo.

Konvention: Eine Basis ist eine Liste von Zeilen (ganze Zahlen, auch mehr Spalten als Zeilen). Gitter = alle ganzzahligen Kombinationen der Zeilen.
Reduziert (δ): |μ_ij| ≤ 1/2 und ‖b*_k‖² ≥ (δ − μ²_{k,k−1})·‖b*_{k−1}‖², δ in (1/4, 1]. Alles in ganzen Zahlen (Gram-Determinanten d_i und
λ_ij = d_j·μ_ij), kein Gleitkomma. Zähleinheit sind die **Vertauschungen**; Größenreduktionen werden daneben gezählt, nie umgerechnet.

Schnittstelle:
    lll(B, delta=(99, 100), verlauf=None) -> LLLErgebnis(basis, vertauschungen, reduktionen)
    groessenreduktion(B) -> Basis (nur |μ| ≤ 1/2, ohne Vertauschungen, in der gegebenen Reihenfolge)
    delta_paar(delta) -> (p, q)   (δ als Bruch p/q, geprüft auf 1/4 < δ ≤ 1)
"""

from fractions import Fraction
from typing import NamedTuple


class BasisAbhaengig(ValueError):
    """Die Zeilen sind linear abhängig (oder eine Zeile ist null): es gibt keine Basis."""


class LLLErgebnis(NamedTuple):
    basis: list            # reduzierte Basis (Liste von Zeilen, ganze Zahlen)
    vertauschungen: int    # Zahl der Vertauschungen (die Zähleinheit der Demo)
    reduktionen: int       # Zahl der Größenreduktionen, die etwas geändert haben (|μ| > 1/2)


def delta_paar(delta):
    """δ als Paar (p, q) mit δ = p/q. Erlaubt: Paar, Fraction, int, float, str wie „99/100“. Abgelehnt: δ ≤ 1/4 oder δ > 1."""
    if isinstance(delta, tuple):
        d = Fraction(int(delta[0]), int(delta[1]))
    else:
        d = Fraction(delta)
    if not (Fraction(1, 4) < d <= 1):
        raise ValueError(f"δ = {d} liegt nicht in (1/4, 1]")
    return d.numerator, d.denominator


def _dot(u, v):
    return sum(a * b for a, b in zip(u, v))


def lll(B, delta=(99, 100), verlauf=None):
    """LLL-Reduktion der Basis B. Rückgabe: LLLErgebnis(basis, vertauschungen, reduktionen); B selbst bleibt unverändert.

    verlauf: optionale Liste. Bei jeder Vertauschung wird (k, d_alt, d_neu) angehängt (1-basiertes k, d = Gram-Determinante d_{k−1}
    vor und nach dem Tausch), damit sich prüfen lässt, dass jede Vertauschung d_{k−1} mindestens um den Faktor δ senkt."""
    p, q = delta_paar(delta)
    n = len(B)
    if n == 0:
        raise ValueError("leere Basis")
    b = [None] + [[int(x) for x in row] for row in B]
    lam = [[0] * (n + 1) for _ in range(n + 1)]
    d = [0] * (n + 1)
    d[0] = 1
    d[1] = _dot(b[1], b[1])
    if d[1] == 0:
        raise BasisAbhaengig("Zeile 1 ist null")
    k, kmax, vert, red = 2, 1, 0, 0

    def groessenreduktion_(k, l):
        nonlocal red
        if 2 * abs(lam[k][l]) > d[l]:
            qq = (2 * lam[k][l] + d[l]) // (2 * d[l])
            b[k] = [x - qq * y for x, y in zip(b[k], b[l])]
            lam[k][l] -= qq * d[l]
            for i in range(1, l):
                lam[k][i] -= qq * lam[l][i]
            red += 1

    while k <= n:
        if k > kmax:
            kmax = k
            for j in range(1, k + 1):
                u = _dot(b[k], b[j])
                for i in range(1, j):
                    u = (d[i] * u - lam[k][i] * lam[j][i]) // d[i - 1]
                if j < k:
                    lam[k][j] = u
                else:
                    if u == 0:
                        raise BasisAbhaengig(f"Zeile {k} ist von den vorigen linear abhängig")
                    d[k] = u
        groessenreduktion_(k, k - 1)
        if q * d[k] * d[k - 2] < p * d[k - 1] ** 2 - q * lam[k][k - 1] ** 2:
            b[k], b[k - 1] = b[k - 1], b[k]
            for j in range(1, k - 1):
                lam[k][j], lam[k - 1][j] = lam[k - 1][j], lam[k][j]
            l_ = lam[k][k - 1]
            neu = (d[k - 2] * d[k] + l_ * l_) // d[k - 1]
            for i in range(k + 1, kmax + 1):
                t = lam[i][k]
                lam[i][k] = (d[k] * lam[i][k - 1] - l_ * t) // d[k - 1]
                lam[i][k - 1] = (neu * t + l_ * lam[i][k]) // d[k]
            if verlauf is not None:
                verlauf.append((k, d[k - 1], neu))
            d[k - 1] = neu
            vert += 1
            k = max(2, k - 1)
        else:
            for l in range(k - 2, 0, -1):
                groessenreduktion_(k, l)
            k += 1
    return LLLErgebnis(b[1:], vert, red)


def groessenreduktion(B):
    """Nur Größenreduktion (|μ_ij| ≤ 1/2 für alle j < i), Reihenfolge der Zeilen unverändert. Das Gitter bleibt gleich.
    Gram-Schmidt in Brüchen, weil sich die b*_i dabei nicht ändern; bei |μ| = 1/2 genau wird nicht gekürzt (wie in `lll`)."""
    n = len(B)
    b = [[int(x) for x in row] for row in B]
    # b*_i und r_i = ‖b*_i‖² in Brüchen (ändern sich bei der Größenreduktion nicht)
    bs, r = [], []
    for i in range(n):
        v = [Fraction(x) for x in b[i]]
        for j in range(i):
            mu = sum(Fraction(x) * y for x, y in zip(b[i], bs[j])) / r[j]
            v = [x - mu * y for x, y in zip(v, bs[j])]
        if all(x == 0 for x in v):
            raise BasisAbhaengig(f"Zeile {i + 1} ist von den vorigen linear abhängig")
        bs.append(v)
        r.append(sum(x * x for x in v))
    for i in range(1, n):
        for j in range(i - 1, -1, -1):
            mu = sum(Fraction(x) * y for x, y in zip(b[i], bs[j])) / r[j]
            if abs(mu) > Fraction(1, 2):
                qq = (2 * mu.numerator + mu.denominator) // (2 * mu.denominator)
                b[i] = [x - qq * y for x, y in zip(b[i], b[j])]
    return b

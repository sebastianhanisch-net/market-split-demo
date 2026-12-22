"""Gebinde und die Frobenius-Zahl: größte Stückzahl, die sich aus Packungen der Größen a₁ < … < a_k nicht als Summe bestellen lässt (ggT 1).

Verfahren (Zähleinheiten nie vergleichen): **Sieb** (Zahlen 1 … Grenze, Einheit: geprüfte Zahlen), **Restklassenverfahren** (kürzeste Wege über die Reste modulo a₁,
Einheit: Heap-Pops; „Round Robin“ der Literatur), **Kern und Sondierlösung** der Gleichung a·x = g (Gitter wie bei Market Split mit einer Gleichung)."""

import heapq
import math
from typing import NamedTuple

import mks_ahl as AH


def ggt(a):
    g = 0
    for v in a:
        g = math.gcd(g, v)
    return g


def sieb(a, grenze):
    """(F, nicht bestellbare Zahlen 1 … grenze). F ist die größte davon (0, falls es keine gibt). Das Ergebnis ist nur dann „die“ Frobenius-Zahl,
    wenn `grenze` mindestens die Schranke von Schur ist (`schur_schranke`)."""
    erreichbar = [False] * (grenze + 1)
    erreichbar[0] = True
    for v in range(1, grenze + 1):
        erreichbar[v] = any(v >= c and erreichbar[v - c] for c in a)
    nicht = [v for v in range(1, grenze + 1) if not erreichbar[v]]
    return (nicht[-1] if nicht else 0), nicht


class Restklassen(NamedTuple):
    dist: list      # dist[r] = kleinste bestellbare Menge mit Rest r modulo a₁
    F: int          # Frobenius-Zahl = max(dist) − a₁
    pops: int       # Zähleinheit: Heap-Pops (mit gültigem Eintrag)
    nicht_bestellbar: int   # Zahl der nicht bestellbaren positiven Zahlen = Σ_{r ≥ 1} (dist[r] − r) / a₁


def restklassen(a):
    """Kürzeste Bestellung je Rest modulo a₁ (Dijkstra über die Reste); a aufsteigend, ggT 1."""
    if ggt(a) != 1:
        raise ValueError("ggT der Gebindegrößen muss 1 sein (sonst gibt es unendlich viele nicht bestellbare Zahlen)")
    a1 = a[0]
    dist = [None] * a1
    dist[0] = 0
    heap = [(0, 0)]
    pops = 0
    while heap:
        dd, r = heapq.heappop(heap)
        if dd > dist[r]:
            continue
        pops += 1
        for c in a[1:]:
            nd = dd + c
            nr = nd % a1
            if dist[nr] is None or nd < dist[nr]:
                dist[nr] = nd
                heapq.heappush(heap, (nd, nr))
    return Restklassen(dist, max(dist) - a1, pops, sum((dist[r] - r) // a1 for r in range(1, a1)))


def bestellbar(a, g, rk=None):
    """Lässt sich g aus den Gebinden zusammensetzen? Über die Restklassen: dist[g mod a₁] ≤ g."""
    rk = rk or restklassen(a)
    return g >= 0 and rk.dist[g % a[0]] <= g


def schur_schranke(a):
    """F ≤ (a₁ − 1)(a_k − 1) − 1 (Schur; für k = 2 genau Sylvester: a₁ a₂ − a₁ − a₂)."""
    return (a[0] - 1) * (a[-1] - 1) - 1


def bestellungen(a, g):
    """Zahl der Bestellungen x ≥ 0 mit a·x = g (für kleines g), rekursiv über die Gebinde."""
    if g < 0:
        return 0
    if len(a) == 1:
        return 1 if g % a[0] == 0 else 0
    return sum(bestellungen(a[:-1], g - k * a[-1]) for k in range(g // a[-1] + 1))


def kern_und_sonde(a, g):
    """Kern (k − 1 Zeilen) und ganzzahlige Sondierlösung x₀ (Einträge möglicherweise negativ) von a·x = g, mit N₂ = 2²⁴."""
    u = AH.umformulieren([list(a)], [g], AH.DELTA, AH.N1, 1 << 24)
    return u.kern, u.x0

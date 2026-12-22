"""handbeispiele_06_skript.py (Kopie von gitter-planung/handbeispiele_06.py): Handbeispiele des Einzelplans 6 (Market Split und Gebinde/Frobenius), jede Zahl ein assert.
Unabhaengig: keine Importe aus kern\\ oder vormessung\\; nur Standardbibliothek (itertools, fractions, math, heapq).
Pruefweg je Zahl: Aufzaehlung ueber alle Faelle oder ein zweites, anderes Verfahren (Sieb gegen Restklassen-Dijkstra, Brueche gegen Ganzzahlen).
Von Hand nachrechenbar sind: die Zeilensummen (1), die Determinante 2349 und die Gram-Matrix (2), die Restklassentabelle 0, 49, 20, 9, 40, 29 der Gebinde 6, 9, 20 (6).
Aufruf: <Python des Test-venv> -X utf8 -B handbeispiele_06.py < /dev/null"""
import heapq
import itertools
import math
from fractions import Fraction

N = [0]


def check(cond, text):
    N[0] += 1
    assert cond, "FEHLER: " + text


def dot(u, v):
    return sum(a * b for a, b in zip(u, v))


# =====================================================================================================================
# 1. Market Split, m = 2 Gleichungen, n = 5 Variablen
# =====================================================================================================================
A = [[3, 5, 2, 6, 4],
     [4, 1, 5, 2, 3]]
D = [11, 11]
m, n = 2, 5
xstar = (1, 0, 1, 1, 0)
check(dot(A[0], xstar) == 3 + 2 + 6 and 3 + 2 + 6 == 11, "Zeile 1: 3 + 2 + 6 = 11")
check(dot(A[1], xstar) == 4 + 5 + 2 and 4 + 5 + 2 == 11, "Zeile 2: 4 + 5 + 2 = 11")

allx = list(itertools.product((0, 1), repeat=n))
check(len(allx) == 32, "2^5 = 32 Belegungen")
sols = [x for x in allx if all(dot(row, x) == d for row, d in zip(A, D))]
check(sols == [xstar], "genau eine Loesung (Aufzaehlung aller 32)")
# Cornuejols-Zielwert: d_i = floor(Summe_j a_ij / 2) waere hier (10, 8); Zeilensummen 20 und 15
check([sum(r) for r in A] == [20, 15], "Zeilensummen 20 und 15")
check([sum(r) // 2 for r in A] == [10, 7], "Cornuejols-Ziel (10, 7) bei diesen Zeilen")
sols_cd = [x for x in allx if all(dot(row, x) == d for row, d in zip(A, [10, 7]))]
check(len(sols_cd) == 0, "Cornuejols-Ziel (10, 7): keine Loesung (Aufzaehlung)")

# =====================================================================================================================
# 2. Kerngitter: eine Basis aller ganzzahligen Loesungen von A z = 0
# =====================================================================================================================
Z = [(-2, 0, 1, 0, 1), (-1, 1, 2, 1, -3), (0, -4, -1, 3, 1)]
check(all(dot(row, z) == 0 for row in A for z in Z), "Z liegt im Kern von A")
G = [[dot(u, v) for v in Z] for u in Z]
check(G == [[6, 1, 0], [1, 16, -6], [0, -6, 27]], "Gram-Matrix von Z (von Hand: 4+1+1=6, 1+1+4+1+9=16, 1+16+1+9+1=27)")


def det3(M):
    return (M[0][0] * (M[1][1] * M[2][2] - M[1][2] * M[2][1]) - M[0][1] * (M[1][0] * M[2][2] - M[1][2] * M[2][0])
            + M[0][2] * (M[1][0] * M[2][1] - M[1][1] * M[2][0]))


AAt = [[dot(u, v) for v in A] for u in A]
check(AAt == [[90, 51], [51, 55]], "A A^T")
check(AAt[0][0] * AAt[1][1] - AAt[0][1] ** 2 == 2349, "det(A A^T) = 90*55 - 51^2 = 2349")
minors = [A[0][i] * A[1][j] - A[0][j] * A[1][i] for i in range(n) for j in range(i + 1, n)]
g = 0
for v in minors:
    g = math.gcd(g, abs(v))
check(g == 1, "ggT der 2x2-Minoren = 1")
check(det3(G) == 2349, "det(Gram(Z)) = det(A A^T) / g^2: Z erzeugt den ganzen ganzzahligen Kern")

# Reduziertheit nach Definition (Gram-Schmidt in Bruechen): groessenreduziert und Lovasz mit delta = 3/4
bstar = []
bs2 = []
mu = [[Fraction(0)] * 3 for _ in range(3)]
for i in range(3):
    v = [Fraction(c) for c in Z[i]]
    for j in range(i):
        mu[i][j] = sum(Fraction(a) * b for a, b in zip(Z[i], bstar[j])) / bs2[j]
        v = [a - mu[i][j] * b for a, b in zip(v, bstar[j])]
    bstar.append(v)
    bs2.append(sum(c * c for c in v))
check(mu[1][0] == Fraction(1, 6) and mu[2][0] == 0, "mu_21 = 1/6, mu_31 = 0")
check(bs2[0] == 6 and bs2[1] == Fraction(95, 6) and bs2[2] == Fraction(2349, 95), "|b*|^2 = 6, 95/6, 2349/95")
check(bs2[0] * bs2[1] * bs2[2] == 2349, "Produkt der |b*|^2 = det(Gram)")
check(all(abs(mu[i][j]) <= Fraction(1, 2) for i in range(3) for j in range(i)), "groessenreduziert")
check(all(bs2[i] >= (Fraction(3, 4) - mu[i][i - 1] ** 2) * bs2[i - 1] for i in (1, 2)), "Lovasz-Bedingung mit delta = 3/4")

# Z erzeugt jeden Kernvektor im Wuerfel [-5, 5]^5 ganzzahlig (zweites Verfahren: Normalengleichungen in Bruechen)
box = [z for z in itertools.product(range(-5, 6), repeat=n) if any(z) and all(dot(row, z) == 0 for row in A)]
check(len(box) == 50, "50 Kernvektoren (ohne 0) im Wuerfel [-5, 5]^5")


def solve3(Gm, rhs):
    M = [[Fraction(Gm[i][j]) for j in range(3)] + [Fraction(rhs[i])] for i in range(3)]
    for c in range(3):
        p = next(r for r in range(c, 3) if M[r][c] != 0)
        M[c], M[p] = M[p], M[c]
        M[c] = [x / M[c][c] for x in M[c]]
        for r in range(3):
            if r != c:
                f = M[r][c]
                M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return [M[i][3] for i in range(3)]


ok = 0
for v in box:
    c = solve3(G, [dot(z, v) for z in Z])
    if all(x.denominator == 1 for x in c) and tuple(sum(int(c[i]) * Z[i][k] for i in range(3)) for k in range(n)) == v:
        ok += 1
check(ok == 50, "alle 50 Kernvektoren im Wuerfel sind ganzzahlige Kombinationen von Z")

# =====================================================================================================================
# 3. Sondierloesung, Abstandsbild, Aufzaehlung im Gitter
# =====================================================================================================================
x0 = (0, 1, 3, 2, -3)       # = xstar + Z[1]; eine ganzzahlige Loesung ausserhalb des Wuerfels {0,1}^5
check(tuple(a + b for a, b in zip(xstar, Z[1])) == x0, "x0 = x* + b2")
check(all(dot(row, x0) == d for row, d in zip(A, D)), "A x0 = d")
Gi = [solve3(G, [1 if i == k else 0 for i in range(3)]) for k in range(3)]       # Spalten der Inversen
half = [Fraction(1, 2)] * n
t = [h - Fraction(x) for h, x in zip(half, x0)]                                   # Ziel t = (1/2,...,1/2) - x0
cvec = solve3(G, [sum(Z[i][k] * t[k] for k in range(n)) for i in range(3)])      # Koordinaten der Projektion von t
R2 = Fraction(n, 4) + Fraction(1, 2)
check(R2 == Fraction(7, 4), "Radius^2 = n/4 + 1/2 = 7/4")


def sqrt_floor(fr):
    q = int(fr)
    r = math.isqrt(math.floor(fr))
    while Fraction((r + 1) ** 2) <= fr:
        r += 1
    return r


lam_ranges = []
for i in range(3):
    b = sqrt_floor(R2 * Gi[i][i]) + 1
    lo = math.floor(cvec[i] - b)
    hi = math.ceil(cvec[i] + b)
    lam_ranges.append(range(lo, hi + 1))
pts = []
for lam in itertools.product(*lam_ranges):
    x = tuple(x0[k] + sum(lam[i] * Z[i][k] for i in range(3)) for k in range(n))
    d2 = sum((Fraction(xk) - Fraction(1, 2)) ** 2 for xk in x)
    pts.append((lam, x, d2))
inside = [p for p in pts if p[2] <= R2]
check(len(inside) == 1 and inside[0][1] == xstar, "im Radius^2 7/4 liegt genau ein Gitterpunkt: die Loesung")
check(inside[0][2] == Fraction(5, 4), "sein Abstand^2 ist n/4 = 5/4")
check(all((p[2] - Fraction(n, 4)).denominator == 1 and (p[2] - Fraction(n, 4)) % 2 == 0 for p in pts), "Abstand^2 - n/4 ist immer eine gerade ganze Zahl")
check(all((p[2] == Fraction(n, 4)) == all(v in (0, 1) for v in p[1]) for p in pts), "Abstand^2 = n/4 genau fuer 0/1-Punkte")
check(inside[0][0] == (0, -1, 0), "Gitterkoordinaten der Loesung: lambda = (0, -1, 0) (x* = x0 - b2)")
print("   Suchwuerfel der Gitterkoordinaten:", [len(r) for r in lam_ranges], "Punkte", len(pts))

# Knoten der Aufzaehlung (zweites, rekursives Verfahren, Bruchrechnung): Teilpunkte (lam3), (lam3, lam2), (lam3, lam2, lam1) mit Teilabstand <= R2
# ueber die Gram-Schmidt-Koordinaten: d2(lam) = |t - proj|^2 + sum_i r_i * (lam_i + sum_{j>i} mu_ji lam_j - c*_i)^2, hier direkt ueber den Restabstand
tproj_perp2 = sum(tk * tk for tk in t) - sum(cvec[i] * sum(Z[i][k] * t[k] for k in range(n)) for i in range(3))
check(tproj_perp2 >= 0, "Restabstand nicht negativ")
# Zaehle Knoten je Ebene mit dem exakten Teilabstand ueber die orthogonalisierte Basis
coef = [[Fraction(0)] * 3 for _ in range(3)]    # b_i = b_i* + sum_{j<i} mu_ij b_j*  ->  Koordinate von lam in Richtung b_k* :  sum_{i>=k} lam_i mu_ik  (mu_kk = 1)
for i in range(3):
    coef[i][i] = Fraction(1)
    for j in range(i):
        coef[i][j] = mu[i][j]
tstar = [sum(Fraction(tk) * bk for tk, bk in zip(t, bstar[k])) / bs2[k] for k in range(3)]


def count_nodes():
    total = 0
    leaves = 0
    for lam3 in range(-30, 31):
        y3 = lam3 * coef[2][2] - tstar[2]
        p3 = y3 * y3 * bs2[2]
        if p3 > R2 - tproj_perp2:
            continue
        total += 1
        for lam2 in range(-30, 31):
            y2 = lam2 * coef[1][1] + lam3 * coef[2][1] - tstar[1]
            p2 = p3 + y2 * y2 * bs2[1]
            if p2 > R2 - tproj_perp2:
                continue
            total += 1
            for lam1 in range(-30, 31):
                y1 = lam1 + lam2 * coef[1][0] + lam3 * coef[2][0] - tstar[0]
                p1 = p2 + y1 * y1 * bs2[0]
                if p1 > R2 - tproj_perp2:
                    continue
                total += 1
                leaves += 1
    return total, leaves


tot, leaves = count_nodes()
check(leaves == 1, "ein Blatt")
NODES_LATTICE = tot
check(NODES_LATTICE == 3, "Aufzaehlknoten: je Ebene genau einer (der Pfad zur Loesung)")
print("   Aufzaehlknoten (Teilpunkte im Radius):", tot)

# =====================================================================================================================
# 4. Unzulaessiges Ziel d' = (11, 12): keine Loesung, naechster Gitterpunkt liegt um 2 ueber dem Mindestabstand n/4
# =====================================================================================================================
D2 = [11, 12]
check(len([x for x in allx if all(dot(row, x) == d for row, d in zip(A, D2))]) == 0, "d' = (11, 12): keine 0/1-Loesung (Aufzaehlung)")
x0b = next((x for x in itertools.product(range(-3, 4), repeat=n) if all(dot(row, x) == d for row, d in zip(A, D2))), None)
check(x0b is not None, "ganzzahlige Loesung von A x = d' existiert (Wuerfel [-3, 3]^5)")
tb = [h - Fraction(x) for h, x in zip(half, x0b)]
cb = solve3(G, [sum(Z[i][k] * tb[k] for k in range(n)) for i in range(3)])
R2b = Fraction(n, 4) + Fraction(9, 2)
rng_b = [range(math.floor(cb[i] - sqrt_floor(R2b * Gi[i][i]) - 1), math.ceil(cb[i] + sqrt_floor(R2b * Gi[i][i]) + 1) + 1) for i in range(3)]
dd = []
for lam in itertools.product(*rng_b):
    x = tuple(x0b[k] + sum(lam[i] * Z[i][k] for i in range(3)) for k in range(n))
    dd.append(sum((Fraction(xk) - Fraction(1, 2)) ** 2 for xk in x))
MIND2 = min(dd)
print("   unzulaessig: kleinster Abstand^2 im Suchwuerfel:", MIND2)
check(MIND2 == Fraction(21, 4) == Fraction(n, 4) + 4, "naechster Gitterpunkt: Abstand^2 = 21/4 = n/4 + 4 (alle Punkte im Radius^2 n/4 + 9/2 durchsucht)")
check(sum(1 for v in dd if v <= R2b) == 2 and sorted(v for v in dd if v <= R2b) == [Fraction(21, 4)] * 2, "genau zwei Gitterpunkte im Radius, beide im Abstand^2 21/4")

# =====================================================================================================================
# 5. Eigene Tiefensuche mit Summenschranken: Knoten (Zaehleinheit) auf der Beispielinstanz, zwei Wege
# =====================================================================================================================
rem = [[sum(A[i][j] for j in range(jj, n)) for i in range(m)] for jj in range(n + 1)]


def dfs_nodes(dv):
    cnt = [0]

    def rec(j, cur):
        cnt[0] += 1
        for i in range(m):
            if cur[i] > dv[i] or cur[i] + rem[j][i] < dv[i]:
                return
        if j == n:
            return
        rec(j + 1, cur)
        rec(j + 1, [cur[i] + A[i][j] for i in range(m)])
    rec(0, [0] * m)
    return cnt[0]


def dfs_nodes_by_prefix(dv):
    """Zweiter Weg: ein Knoten ist jedes Teilwort, dessen Eltern alle die Schrankenpruefung bestehen (Wurzel zaehlt immer)."""
    def passes(prefix):
        j = len(prefix)
        cur = [sum(A[i][k] * prefix[k] for k in range(j)) for i in range(m)]
        return all(not (cur[i] > dv[i] or cur[i] + rem[j][i] < dv[i]) for i in range(m))
    total = 1
    for j in range(0, n):
        for prefix in itertools.product((0, 1), repeat=j):
            if all(passes(prefix[:k]) for k in range(j + 1)) and j < n:
                total += 2
    return total


NODES_DFS = dfs_nodes(D)
check(NODES_DFS == dfs_nodes_by_prefix(D), "Knotenzahl der Tiefensuche: Rekursion gleich Praefixzaehlung")
check(NODES_DFS == 23, "DFS-Knoten fuer d = (11, 11): 23 (Wurzel + 2 x 11 geprueft)")
NODES_DFS2 = dfs_nodes(D2)
check(NODES_DFS2 == dfs_nodes_by_prefix(D2), "Knotenzahl fuer d' gleich")
check(NODES_DFS2 == 17, "DFS-Knoten fuer d = (11, 12): 17")

# =====================================================================================================================
# 6. Gebinde 6, 9, 20: Frobenius-Zahl, zwei Verfahren, Kern und Sondierloesung
# =====================================================================================================================
pk = (6, 9, 20)
LIM = 200
reach = [False] * (LIM + 1)
reach[0] = True
for v in range(1, LIM + 1):
    reach[v] = any(v >= c and reach[v - c] for c in pk)
non = [v for v in range(1, LIM + 1) if not reach[v]]
check(max(non) == 43, "Sieb: groesste nicht bestellbare Stueckzahl ist 43")
check(len(non) == 22, "Sieb: 22 nicht bestellbare Stueckzahlen")
check(non == [1, 2, 3, 4, 5, 7, 8, 10, 11, 13, 14, 16, 17, 19, 22, 23, 25, 28, 31, 34, 37, 43], "Liste der nicht bestellbaren Zahlen")
# zweites Verfahren: Restklassen modulo 6, kuerzeste bestellbare Menge je Rest (Dijkstra)
dist = {0: 0}
heap = [(0, 0)]
while heap:
    dd0, r = heapq.heappop(heap)
    if dd0 > dist.get(r, 10 ** 9):
        continue
    for c in pk[1:]:
        nd = dd0 + c
        nr = nd % 6
        if nd < dist.get(nr, 10 ** 9):
            dist[nr] = nd
            heapq.heappush(heap, (nd, nr))
check(dist == {0: 0, 3: 9, 2: 20, 5: 29, 4: 40, 1: 49}, "Restklassentabelle (von Hand: 9, 20, 9+20, 20+20, 20+20+9)")
check(max(dist.values()) - 6 == 43, "F = groesster kuerzester Wert - a1 = 49 - 6 = 43")
# Anzahl nicht bestellbarer Zahlen aus der Tabelle: je Rest r die Zahlen r, r+6, ... unterhalb des kuerzesten bestellbaren Wertes dist[r] (ohne 0)
nonrep_from_table = sum(len(range(r if r else 6, dist[r], 6)) for r in dist)
check(nonrep_from_table == 22, "Tabelle ergibt ebenfalls 22 nicht bestellbare Zahlen")
# Kern und Sondierloesung der Gleichung 6 x + 9 y + 20 z = g
K = [(3, -2, 0), (1, 6, -3)]
check(all(dot(pk, z) == 0 for z in K), "Kernvektoren (3,-2,0), (1,6,-3)")
cross = (K[0][1] * K[1][2] - K[0][2] * K[1][1], K[0][2] * K[1][0] - K[0][0] * K[1][2], K[0][0] * K[1][1] - K[0][1] * K[1][0])
check(cross == (6, 9, 20), "Kreuzprodukt der Kernvektoren = (6, 9, 20): sie erzeugen den ganzen ganzzahligen Kern (ggT 1)")
x44 = (4, 0, 1)
x43 = (-1, 1, 2)
check(dot(pk, x44) == 44 and dot(pk, x43) == 43, "Sondierloesungen: 24 + 20 = 44; -6 + 9 + 40 = 43")


def nonneg_lattice(x0v, gval):
    """Alle nichtnegativen Punkte x0 + l1 K1 + l2 K2; Schranke: x_j <= g / a_j, also l im Quader (aus x_j-Bereich ueber die Kreuzprodukt-Umkehr)."""
    out = []
    for l1 in range(-80, 81):
        for l2 in range(-80, 81):
            x = tuple(x0v[k] + l1 * K[0][k] + l2 * K[1][k] for k in range(3))
            if all(v >= 0 for v in x):
                out.append(x)
    return out


def nonneg_brute(gval):
    return [(x, y, z) for x in range(gval // 6 + 1) for y in range(gval // 9 + 1) for z in range(gval // 20 + 1) if 6 * x + 9 * y + 20 * z == gval]


for gv, x0v in ((43, x43), (44, x44)):
    a1 = sorted(nonneg_lattice(x0v, gv))
    a2 = sorted(nonneg_brute(gv))
    check(a1 == a2, "Gitterdarstellung und Aufzaehlung stimmen fuer g = %d ueberein" % gv)
check(nonneg_brute(43) == [], "g = 43: nicht bestellbar")
check(nonneg_brute(44) == [(1, 2, 1), (4, 0, 1)], "g = 44: genau zwei Bestellungen (6+18+20 und 24+20)")
check(all(reach[v] for v in range(44, LIM + 1)), "ab 44 ist alles bestellbar (bis 200)")
# Sylvester, zwei Gebinde 5 und 8
reach2 = [True] + [False] * 100
for v in range(1, 101):
    reach2[v] = any(v >= c and reach2[v - c] for c in (5, 8))
non2 = [v for v in range(1, 101) if not reach2[v]]
check(max(non2) == 5 * 8 - 5 - 8 == 27, "zwei Gebinde 5 und 8: F = 27")
check(len(non2) == (5 - 1) * (8 - 1) // 2 == 14, "14 nicht bestellbare Zahlen = (5-1)(8-1)/2")

print("ALLE PRÜFUNGEN BESTANDEN (%d Prüfungen)" % N[0])

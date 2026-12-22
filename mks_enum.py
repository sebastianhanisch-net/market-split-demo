"""Aufzählung von Gitterpunkten im Radius (Fincke/Pohst, Reihenfolge nach Schnorr/Euchner), wahlweise zum Nullpunkt oder zu einem Ziel.
Nur Standardbibliothek.

Dieses Modul gehört dem Stück 2 der Linie „Gitterreduktion erklärt“ (`lll-reduktion-demo`); die anderen Stücke kopieren die Datei
byteweise und ändern nur den Dateinamen (ZUSCHNITT §8.2). Darum importiert sie nichts aus der Demo und nichts aus `lrd_lll.py`.

Zählregel (ein Wert für alle Stücke der Linie):
* Ein **Knoten** ist jeder Teilvektor (Ebene k, Koeffizienten x_k … x_{n−1}) mit Teilabstand² ≤ R²; Ebene 0 sind die Blätter. Der Knoten wird gezählt,
  bevor das Blatt geprüft wird. Ohne Ziel zählen auch die Null-Teilvektoren am Kopf mit (n + 1 Knoten bei einem einzigen kürzesten Vektor,
  davon der Nullvektor als Blatt) und nur die obere Hälfte (erste von oben nichtverschwindende Koordinate > 0); mit Ziel gibt es keine Hälfte.
* **fest**: der Radius R² bleibt, alle Gitterpunkte darin werden geliefert. **loes**: R² ist der Startradius und sinkt auf den besten Abstand²
  (Gleichstände bleiben); ohne Angabe ist er |b₁|² (ohne Ziel) bzw. unbegrenzt (mit Ziel: der erste Pfad ist die nächste Ebene).
* **Limit**: wird der Knoten Nummer limit + 1 erreicht, bricht die Aufzählung ab (`abgebrochen`); alle Zähler sind dann Untergrenzen („mindestens“).
* Zugehörigkeit zum Radius und jeder gelieferte Abstand² sind **exakt** (ganze Zahlen und Brüche). Das Gleitkomma-Gram-Schmidt dient nur der
  Auswahl; liegt ein Teilabstand² innerhalb von 10⁻⁶ (relativ) am Radius, entscheidet die exakte Rechnung.

Schnittstelle:
    aufzaehlen(B, R2=None, ziel=None, modus="fest", limit=None) -> AufzaehlErgebnis
        B Zeilenbasis (ganze Zahlen); R2 ganz, Fraction oder float; ziel None oder (T, D) bzw. T mit Ziel t = T/D (T ganze Zahlen, D ≥ 1)
    AufzaehlErgebnis(kandidaten=[(x, dist2)], knoten, knoten_ebene, blaetter, abgebrochen, radius2), x = Koeffizienten bezüglich B,
        dist2 exakt (Fraction), knoten_ebene[k] = Knoten der Ebene k, blaetter = knoten_ebene[0]; `.bester` = Kandidat mit kleinstem Abstand² oder None
    gittervektor(B, x) -> Tuple ganzer Zahlen Σ x_i·b_i
"""

import math
from fractions import Fraction
from typing import NamedTuple

BAND = 1e-6  # relative Breite um den Radius, in der die exakte Rechnung statt der Gleitkommazahl entscheidet


class AufzaehlErgebnis(NamedTuple):
    kandidaten: list       # [(x, dist2)]: x = Koeffizienten bezüglich B (Tupel ganzer Zahlen), dist2 = exakter Abstand² (Fraction), aufsteigend
    knoten: int            # Zahl aller Knoten (bei Abbruch: limit + 1, eine Untergrenze)
    knoten_ebene: tuple    # Knoten je Ebene; Index k = Ebene k, Ebene 0 = Blätter
    blaetter: int          # = knoten_ebene[0]
    abgebrochen: bool      # True: das Limit war erreicht, alle Zahlen sind Untergrenzen
    radius2: object        # Radius² am Ende (Fraction) oder None (loes mit Ziel und ohne Radius, nichts gefunden)

    @property
    def bester(self):
        return self.kandidaten[0] if self.kandidaten else None


def gittervektor(B, x):
    """Σ x_i·b_i als Tupel ganzer Zahlen."""
    m = len(B[0])
    return tuple(sum(int(x[i]) * int(B[i][c]) for i in range(len(B))) for c in range(m))


def _ziel(ziel):
    """ziel als (T, D) mit ganzzahligem T und D ≥ 1, oder None."""
    if ziel is None:
        return None
    if len(ziel) == 2 and not isinstance(ziel[0], (int, Fraction, float)):
        T, D = ziel
    else:
        T, D = ziel, 1
    T = [int(t) for t in T]
    D = int(D)
    if D < 1:
        raise ValueError("Nenner des Ziels muss mindestens 1 sein")
    return T, D


def aufzaehlen(B, R2=None, ziel=None, modus="fest", limit=None):
    """Alle Gitterpunkte (Zeilen-Kombinationen x·B) mit Abstand² ≤ R² zum Ziel (ohne Ziel: zum Nullpunkt, nur x ≠ 0 und nur die obere Hälfte).
    Zählregel und Rückgabe siehe Kopf der Datei."""
    if modus not in ("fest", "loes"):
        raise ValueError(f"modus muss einer von {('fest', 'loes')} sein, nicht {modus!r}")
    n = len(B)
    if n == 0:
        raise ValueError("leere Basis")
    b = [[int(v) for v in row] for row in B]
    m = len(b[0])
    zt = _ziel(ziel)
    if zt is not None and len(zt[0]) != m:
        raise ValueError("Ziel und Basisvektoren haben verschiedene Länge")
    T, D = zt if zt is not None else ([0] * m, 1)

    # --- ganzzahliges Gram-Schmidt (Cohen): d_i = Gram-Determinante der ersten i Zeilen, lam_ij = d_j·mu_ij -------------------------
    G = [[sum(x * y for x, y in zip(b[i], b[j])) for j in range(n)] for i in range(n)]
    d = [1] + [0] * n
    lam = [[0] * (n + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, i + 1):
            u = G[i - 1][j - 1]
            for l in range(1, j):
                u = (d[l] * u - lam[i][l] * lam[j][l]) // d[l - 1]
            if j < i:
                lam[i][j] = u
            else:
                if u <= 0:
                    raise ValueError(f"Zeile {i} ist von den vorigen linear abhängig")
                d[i] = u
    r = [d[i + 1] / d[i] for i in range(n)]                                   # ‖b*_i‖² (0-basiert)
    mut = [[lam[j + 1][i + 1] / d[i + 1] for j in range(n)] for i in range(n)]            # mut[i][j] = mu_ji (nur j > i benutzt)
    # Zielkoordinaten tc_i = ⟨t, b*_i⟩ / ‖b*_i‖²: mit u_i = d_{i−1}·b*_i (ganzzahlig, fraktionsfrei) ist tc_i = ⟨T, u_i⟩ / (D·d_i)
    tc = [0.0] * n
    ti = [0] * n          # Zähler ⟨T, u_i⟩ (ganzzahlig), Nenner D·d_{i+1}
    if zt is not None:
        W = [row[:] for row in b]
        for j in range(1, n + 1):
            uj = W[j - 1]
            ti[j - 1] = sum(t * x for t, x in zip(T, uj))
            tc[j - 1] = ti[j - 1] / (D * d[j])
            for i in range(j + 1, n + 1):
                f1, f2, dd = d[j], lam[i][j], d[j - 1]
                W[i - 1] = [(f1 * wi - f2 * uu) // dd for wi, uu in zip(W[i - 1], uj)]

    # --- Radius ------------------------------------------------------------------------------------------------------------
    if R2 is None:
        if modus == "fest":
            raise ValueError("modus „fest“ braucht einen Radius R2")
        rx = Fraction(G[0][0]) if zt is None else None
    else:
        rx = R2 if isinstance(R2, Fraction) else Fraction(R2)
        if rx < 0:
            raise ValueError("Radius² darf nicht negativ sein")
    state = {"rx": rx, "rf": float(rx) if rx is not None else math.inf}

    def schranken():
        rf = state["rf"]
        if rf == math.inf:
            return math.inf, math.inf
        return rf * (1.0 - BAND), rf * (1.0 + BAND)

    lo, hi = schranken()

    # --- exakte Rechnung (nur im Band um den Radius) -------------------------------------------------------------------------
    cache = {}

    def mu_exakt(j, i):          # mu_ji, j > i (0-basiert)
        key = (j, i)
        if key not in cache:
            cache[key] = Fraction(lam[j + 1][i + 1], d[i + 1])
        return cache[key]

    x = [0] * n

    def exakt_teil(k):
        """Exakter Teilabstand² des Knotens (k, x_k … x_{n−1}), als Fraction."""
        tot = Fraction(0)
        for i in range(k, n):
            s = Fraction(x[i])
            for j in range(i + 1, n):
                if x[j]:
                    s += mu_exakt(j, i) * x[j]
            if zt is not None:
                s -= Fraction(ti[i], D * d[i + 1])
            tot += s * s * Fraction(d[i + 1], d[i])
        return tot

    def exakt_blatt():
        """Exakter Abstand² des Gitterpunkts x·B zum Ziel (ganzzahlig gerechnet)."""
        v = gittervektor(b, x)
        return Fraction(sum((D * vc - tcc) ** 2 for vc, tcc in zip(v, T)), D * D)

    def innen(p, k):
        """Gehört der Knoten (Teilabstand² ≈ p) zum Radius? Außerhalb des Bandes entscheidet p, im Band die exakte Rechnung."""
        if p <= lo:
            return True
        if p > hi:
            return False
        ex = exakt_blatt() if k == 0 else exakt_teil(k)
        return ex <= state["rx"]

    # --- Zähler und Ergebnis -------------------------------------------------------------------------------------------------
    cnt = [0] * n
    st = {"total": 0, "abbruch": False}
    kand = []
    sym = zt is None
    floor = math.floor

    def blatt():
        """Ein Blatt wurde als Knoten gezählt: Abstand² exakt rechnen und als Kandidat führen (loes: Radius auf den besten Abstand² senken)."""
        nonlocal lo, hi
        d2 = exakt_blatt()
        if modus == "loes":
            best = state["rx"] if kand else None
            if best is None or d2 < best:
                kand.clear()
                state["rx"], state["rf"] = d2, float(d2)
                lo, hi = schranken()
        kand.append((tuple(x), d2))

    def rec(k, part, nz):
        rk = r[k]
        if sym and not nz:
            xv = 0
            while True:
                p = xv * xv * rk
                if p > hi:
                    break
                x[k] = xv
                if innen(p, k):
                    cnt[k] += 1
                    st["total"] += 1
                    if limit is not None and st["total"] > limit:
                        st["abbruch"] = True
                        break
                    if k == 0:
                        if xv != 0:
                            blatt()
                    else:
                        rec(k - 1, p, xv != 0)
                        if st["abbruch"]:
                            break
                xv += 1
            x[k] = 0
            return
        row = mut[k]
        s = 0.0
        for j in range(k + 1, n):
            xj = x[j]
            if xj:
                s += xj * row[j]
        c = tc[k] - s
        a = floor(c)
        bb = a + 1
        while True:
            da = c - a
            db = bb - c
            if da <= db:
                xv = a
                a -= 1
                dd = da
            else:
                xv = bb
                bb += 1
                dd = db
            p = part + dd * dd * rk
            if p > hi:
                break
            x[k] = xv
            if not innen(p, k):
                continue
            cnt[k] += 1
            st["total"] += 1
            if limit is not None and st["total"] > limit:
                st["abbruch"] = True
                break
            if k == 0:
                blatt()
            else:
                rec(k - 1, p, nz or xv != 0)
                if st["abbruch"]:
                    break
        x[k] = 0

    rec(n - 1, 0.0, False)
    kand.sort(key=lambda e: (e[1], e[0]))
    return AufzaehlErgebnis(kand, st["total"], tuple(cnt), cnt[0], st["abbruch"], state["rx"])

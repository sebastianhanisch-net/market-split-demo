"""Exakte Zählung der 0/1-Lösungen von A x = d auf drei Wegen, alle unabhängig von Löser und Gitter: Brute Force (alle 2ⁿ Belegungen),
Meet-in-the-Middle (Teilsummen beider Hälften) und Tiefensuche mit Summenschranken. Zähleinheiten (nie über Verfahren hinweg vergleichen):
Belegungen (2ⁿ), Teilsummen (2^⌈n/2⌉ + 2^⌊n/2⌋), Knoten der Tiefensuche (Wurzel und jeder besuchte Teilpunkt zählen, auch die, die sofort scheitern)."""

import numpy as np

BRUTE_N_MAX = 22          # 2^22 Belegungen: wird blockweise gerechnet; darüber nicht
MITM_N_MAX = 44           # 2^22 Teilsummen je Hälfte


def _spaltensummen(cols, js):
    """Alle 2^k Teilsummen der Spalten js (cols: m × n, int64), Zeilen = Teilmengen, Spalten = Gleichungen."""
    k = len(js)
    bits = (np.arange(1 << k, dtype=np.int64)[:, None] >> np.arange(k, dtype=np.int64)[None, :]) & 1
    return bits @ cols[:, js].T


def brute_force(A, d):
    """Alle Lösungen x ∈ {0,1}ⁿ von A x = d als Liste von Tupeln (aufsteigend nach der Zahl Σ x_j 2^j). Nur für n ≤ BRUTE_N_MAX."""
    m, n = len(A), len(A[0])
    if n > BRUTE_N_MAX:
        raise ValueError(f"Brute Force nur bis n = {BRUTE_N_MAX}")
    cols = np.array(A, dtype=np.int64)
    dd = np.array(d, dtype=np.int64)
    loesungen = []
    block = 1 << min(n, 16)
    for start in range(0, 1 << n, block):
        idx = np.arange(start, min(start + block, 1 << n), dtype=np.int64)
        bits = (idx[:, None] >> np.arange(n, dtype=np.int64)[None, :]) & 1
        gut = np.all(bits @ cols.T == dd[None, :], axis=1)
        for z in bits[gut]:
            loesungen.append(tuple(int(v) for v in z))
    return loesungen


def _basen(A, d):
    """Stellenwerte (gemischte Basis, eine Stelle je Gleichung): Stelle i bekommt die Basis 1 + max(|d_i|, |S_i − d_i|), S_i = Summe der Zeile i.
    Die Differenz l − (d − r) einer linken und einer rechten Teilsumme liegt in [−d_i, S_i − d_i]; ist jede Stelle dieser Differenz kleiner als ihre Basis,
    folgt aus „Code gleich“ „alle Stellen gleich“ (die Codierung ist eindeutig)."""
    basen = []
    for zeile, di in zip(A, d):
        s = sum(zeile)
        basen.append(1 + max(abs(di), abs(s - di)))
    return basen


def meet_in_the_middle(A, d):
    """Zahl der Lösungen von A x = d über {0,1}ⁿ. Die Teilsummen der rechten Hälfte werden gegen die sortierten der linken gesucht;
    jede Gleichung ist eine Stelle eines Codes zur Basis R (R^m muss in int64 passen, sonst ValueError)."""
    m, n = len(A), len(A[0])
    if n > MITM_N_MAX:
        raise ValueError(f"Meet-in-the-Middle nur bis n = {MITM_N_MAX}")
    if any(v < 0 for zeile in A for v in zeile):
        raise ValueError("Einträge müssen nichtnegativ sein")
    h1 = n // 2
    basen = _basen(A, d)
    stellen = [1]
    for b in basen:
        stellen.append(stellen[-1] * b)
    if stellen[-1] >= 1 << 62:
        raise ValueError("Einträge zu groß für die Codierung")
    cols = np.array(A, dtype=np.int64)
    mult = np.array(stellen[:m], dtype=np.int64)
    links = _spaltensummen(cols, list(range(h1))) @ mult
    rechts = _spaltensummen(cols, list(range(h1, n))) @ mult
    dcode = int(sum(int(di) * w for di, w in zip(d, stellen)))
    links = np.sort(links)
    brauche = dcode - rechts
    lo = np.searchsorted(links, brauche, side="left")
    hi = np.searchsorted(links, brauche, side="right")
    return int((hi - lo).sum())


def teilsummen(n):
    """Zähleinheit des Meet-in-the-Middle: Teilsummen beider Hälften zusammen."""
    return (1 << (n // 2)) + (1 << (n - n // 2))


def tiefensuche(A, d, limit=None):
    """Alle 0/1-Lösungen per Tiefensuche mit Summenschranken (kein LP): ein Knoten ist ein Teilpunkt (Variablen 0 … j−1 belegt), gezählt beim Betreten;
    er scheitert sofort, wenn eine Gleichung überschritten oder mit den restlichen Spalten nicht mehr erreichbar ist (Negative Einträge werden nicht unterstützt).
    Rückgabe (lösungen, knoten, abgebrochen); bei Abbruch (Knoten > limit) sind beide Zahlen Untergrenzen."""
    m, n = len(A), len(A[0])
    rest = [[0] * m for _ in range(n + 1)]
    for j in range(n - 1, -1, -1):
        rest[j] = [rest[j + 1][i] + A[i][j] for i in range(m)]
    st = {"knoten": 0, "loesungen": 0, "abbruch": False}
    cur = [0] * m
    alle = range(m)

    def rec(j):
        st["knoten"] += 1
        if limit is not None and st["knoten"] > limit:
            st["abbruch"] = True
            return
        rj = rest[j]
        for i in alle:
            c = cur[i]
            if c > d[i] or c + rj[i] < d[i]:
                return
        if j == n:
            st["loesungen"] += 1
            return
        rec(j + 1)
        if st["abbruch"]:
            return
        for i in alle:
            cur[i] += A[i][j]
        rec(j + 1)
        for i in alle:
            cur[i] -= A[i][j]

    rec(0)
    return st["loesungen"], st["knoten"], st["abbruch"]

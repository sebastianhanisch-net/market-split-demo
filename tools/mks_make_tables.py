"""Erzeugt `mks_eingefroren.json` (Messdaten der Demo) und prüft sie (`--check`). Braucht scipy (HiGHS) und ortools (CP-SAT): nur im Entwicklungs-venv.

Abschnitte (je ein Aufruf, Rohdaten als JSON-Zeilen unter `tools/logs/`, danach `zusammenfuegen`):
  split      m = 3, 4, 5 (je 20 Cornuéjols- und 20 geplante Instanzen), alle Verfahren: Wahrheit (Meet-in-the-Middle), Tiefensuche, HiGHS und CP-SAT direkt und
             nach der Umformulierung (δ = 99/100), Aufzählung im Kerngitter
  lang       m = 5, je 3 Instanzen beider Ziele, Löser nach der Umformulierung mit 60 s statt 10 s
  zulaessig  Anteil zulässiger Cornuéjols-Instanzen, exakt gezählt (m = 2: 300, 3: 300, 4: 200, 5: 60)
  grenze     m = 6 und 7, je 3 Instanzen: Aufzählung mit Knotendeckel 3·10⁶
  klein      Gegenfall Einträge 0 … 9: m = 3, 4, 5 je 6 Instanzen beider Ziele
  sens       Empfindlichkeit gegen N₁, N₂ (sieben Paare, m = 3, 4, 5, je 6 Instanzen)
  frobenius  24 Gebinde-Instanzen (mittel und groß), HiGHS und CP-SAT mit 5 s

Regeln: ein Thread je Löser (HiGHS `threads = 1`, CP-SAT `num_workers = 1`), Variablen **immer beschränkt** (HiGHS stürzt mit freien ganzzahligen Variablen ab),
HiGHS-Knoten auch bei „unzulässig“ über die private Schnittstelle von scipy (nur eingefroren). HiGHS und CP-SAT sind nie die Wahrheit: jede Antwort wird gegen die
Meet-in-the-Middle-Zählung geprüft und jede gefundene Lösung exakt gegen A x = d. Zeiten sind Größenordnungen (belasteter Rechner), nie Tests.

Aufruf: <Test-venv-Python> -X utf8 -B tools/mks_make_tables.py <abschnitt> [m] < /dev/null
        tools/mks_make_tables.py zusammenfuegen   (schreibt mks_eingefroren.json aus den Rohdaten)
        tools/mks_make_tables.py --check          (rechnet Stichproben neu und vergleicht sie mit der Datei)"""

import json
import math
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import numpy as np  # noqa: E402

import mks_ahl as AH  # noqa: E402
import mks_enum as E  # noqa: E402
import mks_exakt as X  # noqa: E402
import mks_frobenius as FR  # noqa: E402
import mks_instanz as I  # noqa: E402
import mks_lll as L  # noqa: E402

LOGS = WURZEL / "tools" / "logs"
DATEI = WURZEL / "mks_eingefroren.json"
LIMIT_S = 10.0
ENUM_LIMIT = 2_000_000
ENUM_LIMIT_GRENZE = 3_000_000
DFS_LIMIT = 1_000_000
INSTANZEN = {3: 20, 4: 20, 5: 20}      # je Ziel
ZULAESSIG_REPS = {2: 300, 3: 300, 4: 200, 5: 60}
GEBINDE_LIMIT_S = 5.0
SENS_PAARE = ((5, 5), (10, 5), (10, 10), (10, 20), (20, 20), (10, 30), (1, 20))

_hc = None


def _highs_modul():
    """HiGHS aus scipy (private Schnittstelle, nur hier): einmal je Prozess mit einem Thread starten."""
    global _hc
    if _hc is None:
        import scipy.optimize._highspy._core as hc
        h = hc._Highs()
        h.setOptionValue("output_flag", False)
        h.setOptionValue("threads", 1)
        lp = hc.HighsLp()
        lp.num_col_, lp.num_row_ = 1, 0
        lp.col_cost_ = np.zeros(1)
        lp.col_lower_, lp.col_upper_ = np.zeros(1), np.ones(1)
        h.passModel(lp)
        h.run()
        _hc = hc
    return _hc


def highs_mip(zeilen, zl, zu, cl, cu, presolve, tl):
    """Zulässigkeitsaufgabe (Zielfunktion 0): zl ≤ Zeilen·x ≤ zu, cl ≤ x ≤ cu, alle Variablen ganzzahlig und **beschränkt**. Rückgabe dict(antwort, status, knoten, zeit, x)."""
    hc = _highs_modul()
    inf = hc.kHighsInf
    n = len(zeilen[0])
    assert all(v is not None for v in cl) and all(v is not None for v in cu), "Variablen müssen beschränkt sein"
    h = hc._Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("threads", 1)
    h.setOptionValue("presolve", "on" if presolve else "off")
    h.setOptionValue("time_limit", float(tl))
    h.setOptionValue("mip_rel_gap", 0.0)
    lp = hc.HighsLp()
    lp.num_col_, lp.num_row_ = n, len(zeilen)
    lp.col_cost_ = np.zeros(n)
    lp.col_lower_ = np.array([float(v) for v in cl])
    lp.col_upper_ = np.array([float(v) for v in cu])
    lp.row_lower_ = np.array([(-inf if v is None else float(v)) for v in zl])
    lp.row_upper_ = np.array([(inf if v is None else float(v)) for v in zu])
    lp.a_matrix_.format_ = hc.MatrixFormat.kRowwise
    start, idx, val = [0], [], []
    for z in zeilen:
        for j, v in enumerate(z):
            if v != 0:
                idx.append(j)
                val.append(float(v))
        start.append(len(idx))
    lp.a_matrix_.start_ = np.array(start, dtype=np.int32)
    lp.a_matrix_.index_ = np.array(idx, dtype=np.int32)
    lp.a_matrix_.value_ = np.array(val)
    lp.integrality_ = [hc.HighsVarType.kInteger] * n
    h.passModel(lp)
    t0 = time.perf_counter()
    h.run()
    dt = time.perf_counter() - t0
    st = str(h.getModelStatus()).split(".")[-1]
    if st not in ("kOptimal", "kInfeasible", "kTimeLimit"):
        raise RuntimeError(f"HiGHS meldet {st}: Modell nicht gelöst (Reihenfolge: _highs_modul() muss vor dem ersten scipy-linprog laufen)")
    antwort = {"kOptimal": "zulaessig", "kInfeasible": "unzulaessig", "kTimeLimit": "limit"}[st]
    x = None
    if antwort == "zulaessig":
        x = [int(round(v)) for v in h.getSolution().col_value]
    return dict(antwort=antwort, status=st, knoten=int(h.getInfo().mip_node_count), zeit=round(dt, 4), x=x)


def lp_schranken(Au, bu):
    """Ganzzahlige Schranken jeder Variablen λ aus dem LP-Quader Au λ ≤ bu (um 1 großzügig); None, wenn ein LP scheitert."""
    from scipy.optimize import linprog
    A = np.array(Au, dtype=float)
    b = np.array(bu, dtype=float)
    k = A.shape[1]
    lo, hi = [], []
    for j in range(k):
        c = np.zeros(k)
        c[j] = 1
        res = []
        for cc in (c, -c):
            r = None
            for meth in ("highs-ds", "highs-ipm"):
                r = linprog(cc, A_ub=A, b_ub=b, bounds=[(None, None)] * k, method=meth)
                if r.status == 0:
                    break
            if r.status != 0:
                return None
            res.append(r.fun)
        lo.append(math.floor(res[0] + 1e-7) - 1)
        hi.append(math.ceil(-res[1] - 1e-7) + 1)
    return lo, hi


def cpsat_loesen(zeilen, zl, zu, cl, cu, tl):
    """CP-SAT, ein Arbeiter: zl ≤ Zeilen·x ≤ zu (None = offen), ganzzahlige Variablen in [cl, cu]. Rückgabe dict(antwort, verzweigungen, zeit, x)."""
    from ortools.sat.python import cp_model
    mdl = cp_model.CpModel()
    xs = [mdl.NewIntVar(int(a), int(b), f"x{j}") for j, (a, b) in enumerate(zip(cl, cu))]
    for z, lo, hi in zip(zeilen, zl, zu):
        ausdruck = sum(int(a) * x for a, x in zip(z, xs) if a != 0)
        if lo is not None and hi is not None and lo == hi:
            mdl.Add(ausdruck == int(lo))
        else:
            if hi is not None:
                mdl.Add(ausdruck <= int(hi))
            if lo is not None:
                mdl.Add(ausdruck >= int(lo))
    s = cp_model.CpSolver()
    s.parameters.num_search_workers = 1
    s.parameters.max_time_in_seconds = float(tl)
    s.parameters.random_seed = 1
    t0 = time.perf_counter()
    st = s.Solve(mdl)
    dt = time.perf_counter() - t0
    name = s.StatusName(st)
    antwort = "zulaessig" if name in ("OPTIMAL", "FEASIBLE") else ("unzulaessig" if name == "INFEASIBLE" else "limit")
    x = [int(s.Value(v)) for v in xs] if antwort == "zulaessig" else None
    return dict(antwort=antwort, status=name, verzweigungen=int(s.NumBranches()), zeit=round(dt, 4), x=x)


def pruefe(rec, wahrheit_zulaessig, loesung_ok):
    """Antwort gegen die Wahrheit: 'richtig', 'limit' oder 'falsch' (falsche Entscheidung oder ungültige Lösung). Entfernt x aus dem Datensatz."""
    x = rec.pop("x", None)
    if rec["antwort"] == "limit" or rec["antwort"].startswith("sonst"):
        rec["urteil"] = "limit"
    elif rec["antwort"] == "unzulaessig":
        rec["urteil"] = "richtig" if not wahrheit_zulaessig else "falsch"
    else:
        rec["urteil"] = "richtig" if (wahrheit_zulaessig and x is not None and loesung_ok(x)) else "falsch"
    return rec


def instanz_messen(m, ziel, nr, amax, limit_s, block=0, mit_dfs=True, mit_cpsat=True):
    seed = I.seed_messung(m, ziel, amax, nr, block)
    A, d = I.market_split(seed, m, ziel, amax)
    n = len(A[0])
    rec = dict(m=m, n=n, ziel=ziel, amax=amax, nr=nr, seed=seed, limit_s=limit_s)
    t0 = time.perf_counter()
    anzahl = X.meet_in_the_middle(A, d)
    rec["wahrheit"] = anzahl
    rec["mitm_teilsummen"] = X.teilsummen(n)
    rec["mitm_zeit"] = round(time.perf_counter() - t0, 4)
    zul = anzahl > 0
    rec["max_A"] = max(max(z) for z in A)
    ok_direkt = lambda x: all(v in (0, 1) for v in x) and AH.ist_loesung(A, d, x)  # noqa: E731
    if mit_dfs:
        t0 = time.perf_counter()
        s, kn, ab = X.tiefensuche(A, d, DFS_LIMIT)
        rec["dfs"] = dict(knoten=kn, abgebrochen=ab, loesungen=s, zeit=round(time.perf_counter() - t0, 3))
    t0 = time.perf_counter()
    try:
        u = AH.umformulieren(A, d, AH.DELTA)
    except AH.Trennung as e:
        rec["ahl"] = None
        rec["trennung_misslungen"] = str(e)
        return rec
    t_ahl = time.perf_counter() - t0
    rec["ahl"] = dict(dimension=u.dimension, kerndimension=len(u.kern), vertauschungen=u.vertauschungen, max_kern=max(abs(v) for z in u.kern for v in z), zeit=round(t_ahl, 3))
    t0 = time.perf_counter()
    a = AH.im_kerngitter_zaehlen(u.kern, u.x0, AH.DELTA, ENUM_LIMIT)
    t_enum = time.perf_counter() - t0
    for x in a.loesungen:
        assert ok_direkt(x)
    rec["enum"] = dict(knoten=a.knoten, loesungen=len(a.loesungen), abgebrochen=a.abgebrochen, vertauschungen=a.vertauschungen, zeit=round(t_enum, 3))
    rec["enum_stimmt"] = (not a.abgebrochen) and len(a.loesungen) == anzahl
    rec["enum_korrigiert"] = True      # Radius² n/4 + ½ − c (Anteil senkrecht zum Kern), siehe mks_ahl
    # Löser direkt (Variablen in {0, 1})
    rec["highs_direkt"] = pruefe(highs_mip(A, d, d, [0] * n, [1] * n, True, limit_s), zul, ok_direkt)
    if mit_cpsat:
        rec["cpsat_direkt"] = pruefe(cpsat_loesen(A, d, d, [0] * n, [1] * n, limit_s), zul, ok_direkt)
    # Löser nach der Umformulierung (δ = 99/100), Variablen λ mit Schranken aus dem LP-Quader
    Au, bu = AH.schranken_lambda(u.kern, u.x0)
    bnd = lp_schranken(Au, bu)
    rec["schranken_ok"] = bnd is not None
    if bnd is not None:
        k = len(u.kern)

        def ok_umf(lam):
            x = [u.x0[j] + sum(lam[kk] * u.kern[kk][j] for kk in range(k)) for j in range(n)]
            return all(v in (0, 1) for v in x) and AH.ist_loesung(A, d, x)

        rec["highs_umf"] = pruefe(highs_mip(Au, [None] * len(bu), bu, bnd[0], bnd[1], True, limit_s), zul, ok_umf)
        if mit_cpsat:
            rec["cpsat_umf"] = pruefe(cpsat_loesen(Au, [None] * len(bu), bu, bnd[0], bnd[1], limit_s), zul, ok_umf)
    return rec


def alte_zeilen(name):
    """Zeilen einer früheren Rohdatei, nach (m, ziel, nr) (Wiederaufnahme: Löserdaten bleiben, nur die Aufzählung wird neu gerechnet)."""
    datei = LOGS / f"roh_{name}.jsonl"
    if not datei.exists():
        return {}
    zeilen = [json.loads(z) for z in datei.read_text(encoding="utf-8").splitlines() if z.strip()]
    return {(r["m"], r["ziel"], r["nr"]): r for r in zeilen}


def enum_neu(rec):
    """Aufzählung und Vergleich mit der Zählung für eine vorhandene Zeile neu rechnen (Radius² mit Korrektur senkrecht zum Kern); Löserdaten bleiben."""
    if rec.get("enum_korrigiert") or rec.get("ahl") is None:
        return rec
    A, d = I.market_split(rec["seed"], rec["m"], rec["ziel"], rec["amax"])
    u = AH.umformulieren(A, d, AH.DELTA)
    t0 = time.perf_counter()
    a = AH.im_kerngitter_zaehlen(u.kern, u.x0, AH.DELTA, ENUM_LIMIT)
    t_enum = time.perf_counter() - t0
    for x in a.loesungen:
        assert all(v in (0, 1) for v in x) and AH.ist_loesung(A, d, x)
    rec["enum"] = dict(knoten=a.knoten, loesungen=len(a.loesungen), abgebrochen=a.abgebrochen, vertauschungen=a.vertauschungen, zeit=round(t_enum, 3))
    rec["enum_stimmt"] = (not a.abgebrochen) and len(a.loesungen) == rec["wahrheit"]
    rec["enum_korrigiert"] = True
    return rec


def ausgabe(name):
    LOGS.mkdir(parents=True, exist_ok=True)
    return open(LOGS / f"roh_{name}.jsonl", "w", encoding="utf-8")


def abschnitt_split(ms):
    for m in ms:
        alt = alte_zeilen(f"split_m{m}")
        out = ausgabe(f"split_m{m}")
        t00 = time.time()
        for ziel in I.ZIELE:
            for nr in range(INSTANZEN[m]):
                rec = enum_neu(alt[(m, ziel, nr)]) if (m, ziel, nr) in alt else instanz_messen(m, ziel, nr, 99, 20.0 if m == 3 else LIMIT_S)
                out.write(json.dumps(rec) + "\n")
                out.flush()
                print("split m", m, ziel, nr, "t", round(time.time() - t00, 1), flush=True)
        out.close()


def abschnitt_lang():
    out = ausgabe("lang")
    t00 = time.time()
    for ziel in I.ZIELE:
        for nr in range(3):
            m = 5
            seed = I.seed_messung(m, ziel, 99, nr)
            A, d = I.market_split(seed, m, ziel, 99)
            n = len(A[0])
            wahrheit = X.meet_in_the_middle(A, d)
            u = AH.umformulieren(A, d, AH.DELTA)
            Au, bu = AH.schranken_lambda(u.kern, u.x0)
            bnd = lp_schranken(Au, bu)
            k = len(u.kern)

            def ok_umf(lam):
                x = [u.x0[j] + sum(lam[kk] * u.kern[kk][j] for kk in range(k)) for j in range(n)]
                return all(v in (0, 1) for v in x) and AH.ist_loesung(A, d, x)

            rec = dict(m=m, ziel=ziel, nr=nr, seed=seed, limit_s=60.0, wahrheit=wahrheit)
            rec["highs_umf"] = pruefe(highs_mip(Au, [None] * len(bu), bu, bnd[0], bnd[1], True, 60.0), wahrheit > 0, ok_umf)
            rec["cpsat_umf"] = pruefe(cpsat_loesen(Au, [None] * len(bu), bu, bnd[0], bnd[1], 60.0), wahrheit > 0, ok_umf)
            out.write(json.dumps(rec) + "\n")
            out.flush()
            print("lang", ziel, nr, "t", round(time.time() - t00, 1), flush=True)
    out.close()


def abschnitt_zulaessig():
    out = ausgabe("zulaessig")
    for m, reps in ZULAESSIG_REPS.items():
        t0 = time.time()
        zahlen = []
        for nr in range(reps):
            A, d = I.market_split(I.seed_zulaessig(m, nr), m, "cornuejols")
            zahlen.append(X.meet_in_the_middle(A, d))
        rec = dict(m=m, n=10 * (m - 1), instanzen=reps, zulaessig=sum(1 for c in zahlen if c > 0), loesungszahlen=sorted(c for c in zahlen if c > 0))
        out.write(json.dumps(rec) + "\n")
        out.flush()
        print("zulaessig m", m, rec["zulaessig"], "von", reps, round(time.time() - t0, 1), "s", flush=True)
    out.close()


def abschnitt_grenze():
    out = ausgabe("grenze")
    for m in (6, 7):
        for nr in range(3):
            seed = I.seed_messung(m, "cornuejols", 99, nr, block=2000)
            A, d = I.market_split(seed, m, "cornuejols")
            t0 = time.perf_counter()
            u = AH.umformulieren(A, d, AH.DELTA)
            t_ahl = time.perf_counter() - t0
            t0 = time.perf_counter()
            a = AH.im_kerngitter_zaehlen(u.kern, u.x0, AH.DELTA, ENUM_LIMIT_GRENZE)
            rec = dict(m=m, n=len(A[0]), nr=nr, seed=seed, kerndimension=len(u.kern), knoten=a.knoten, abgebrochen=a.abgebrochen, loesungen_bis_dahin=len(a.loesungen),
                       ahl_zeit=round(t_ahl, 2), enum_zeit=round(time.perf_counter() - t0, 2), limit=ENUM_LIMIT_GRENZE)
            out.write(json.dumps(rec) + "\n")
            out.flush()
            print("grenze", rec, flush=True)
    out.close()


def abschnitt_klein():
    alt = alte_zeilen("klein")
    out = ausgabe("klein")
    t00 = time.time()
    for m in (3, 4, 5):
        for ziel in I.ZIELE:
            for nr in range(6):
                rec = enum_neu(alt[(m, ziel, nr)]) if (m, ziel, nr) in alt else instanz_messen(m, ziel, nr, 9, LIMIT_S, mit_dfs=False, mit_cpsat=False)
                out.write(json.dumps(rec) + "\n")
                out.flush()
                print("klein m", m, ziel, nr, "t", round(time.time() - t00, 1), flush=True)
    out.close()


def abschnitt_sens():
    out = ausgabe("sens")
    for m in (3, 4, 5):
        for e1, e2 in SENS_PAARE:
            ok, maxe = 0, []
            for nr in range(6):
                A, d = I.market_split(I.seed_messung(m, "cornuejols", 99, nr, block=3000), m, "cornuejols")
                try:
                    u = AH.umformulieren(A, d, AH.DELTA, 1 << e1, 1 << e2)
                    ok += 1
                    maxe.append(max(abs(v) for z in u.kern for v in z))
                except AH.Trennung:
                    pass
            rec = dict(m=m, e1=e1, e2=e2, instanzen=6, gelungen=ok, max_kern=sorted(maxe))
            out.write(json.dumps(rec) + "\n")
            out.flush()
            print("sens", rec, flush=True)
    out.close()


def abschnitt_frobenius():
    out = ausgabe("frobenius")
    t00 = time.time()
    for klasse in ("mittel", "gross"):
        for n in (4, 5, 6):
            for nr in range(4):
                seed = I.seed_gebinde(klasse, n, nr)
                a = I.gebinde(seed, n, klasse)
                t0 = time.perf_counter()
                rk = FR.restklassen(a)
                t_rk = time.perf_counter() - t0
                rec = dict(klasse=klasse, n=n, nr=nr, seed=seed, a=a, F=rk.F, rk_zeit=round(t_rk, 4), rk_pops=rk.pops, schur=FR.schur_schranke(a),
                           schur_ok=rk.F <= FR.schur_schranke(a), limit_s=GEBINDE_LIMIT_S)
                for tag, g in (("F", rk.F), ("F1", rk.F + 1)):
                    wahr_bestellbar = FR.bestellbar(a, g, rk)
                    assert wahr_bestellbar == (tag == "F1")

                    def ok_x(x, g=g):
                        return all(v >= 0 for v in x) and sum(c * v for c, v in zip(a, x)) == g

                    rec["highs_direkt_" + tag] = pruefe(highs_mip([a], [g], [g], [0] * n, [g // c for c in a], True, GEBINDE_LIMIT_S), wahr_bestellbar, ok_x)
                    rec["cpsat_direkt_" + tag] = pruefe(cpsat_loesen([a], [g], [g], [0] * n, [g // c for c in a], GEBINDE_LIMIT_S), wahr_bestellbar, ok_x)
                    t0 = time.perf_counter()
                    Z, x0 = FR.kern_und_sonde(a, g)
                    rec["kern_zeit_" + tag] = round(time.perf_counter() - t0, 4)
                    rec["max_kern_" + tag] = max(abs(v) for z in Z for v in z)
                    k = len(Z)
                    Au = [[-Z[kk][j] for kk in range(k)] for j in range(n)]
                    bu = [x0[j] for j in range(n)]
                    bnd = lp_schranken(Au, bu)
                    if bnd is None:
                        rec["highs_umf_" + tag] = None
                        continue

                    def ok_lam(lam, Z=Z, x0=x0, k=k, ok_x=ok_x):
                        return ok_x([x0[j] + sum(lam[kk] * Z[kk][j] for kk in range(k)) for j in range(n)])

                    rec["highs_umf_" + tag] = pruefe(highs_mip(Au, [None] * n, bu, bnd[0], bnd[1], True, GEBINDE_LIMIT_S), wahr_bestellbar, ok_lam)
                out.write(json.dumps(rec) + "\n")
                out.flush()
                print("frobenius", klasse, n, nr, "t", round(time.time() - t00, 1), flush=True)
    out.close()


# ---------------------------------------------------------------------------------------------------------------------------------------------------
# Zusammenfügen und Prüfen
# ---------------------------------------------------------------------------------------------------------------------------------------------------

def _lies(name):
    pfad = LOGS / f"roh_{name}.jsonl"
    if not pfad.exists():
        return None
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def versionen():
    import ortools
    import scipy
    return dict(scipy=scipy.__version__, ortools=ortools.__version__, numpy=np.__version__, python=sys.version.split()[0])


def zusammenfuegen():
    daten = dict(versionen=versionen(), delta=list(AH.DELTA), n1=AH.N1, n2=AH.N2, limit_s=LIMIT_S, enum_limit=ENUM_LIMIT, dfs_limit=DFS_LIMIT, enum_limit_grenze=ENUM_LIMIT_GRENZE)
    split = []
    for m in (3, 4, 5):
        split += _lies(f"split_m{m}") or []
    daten["split"] = split
    for name in ("lang", "zulaessig", "grenze", "klein", "sens", "frobenius"):
        daten[name] = _lies(name) or []
    DATEI.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print("geschrieben:", DATEI, {k: (len(v) if isinstance(v, list) else v) for k, v in daten.items() if k != "versionen"})


def pruefen():
    """Stichprobe neu rechnen: Wahrheit, Kerndimension, Aufzählknoten und Lösungszahl exakt; Löser nur Entscheidung und Knotenband (Faktor 4)."""
    daten = json.loads(DATEI.read_text(encoding="utf-8"))
    fehler = 0
    proben = [r for r in daten["split"] if r["m"] == 3][:6]
    for r in proben:
        A, d = I.market_split(r["seed"], r["m"], r["ziel"], r["amax"])
        neu = instanz_messen(r["m"], r["ziel"], r["nr"], r["amax"], r["limit_s"])
        for schluessel, a, b in (("wahrheit", r["wahrheit"], neu["wahrheit"]), ("enum.knoten", r["enum"]["knoten"], neu["enum"]["knoten"]),
                                 ("enum.loesungen", r["enum"]["loesungen"], neu["enum"]["loesungen"]), ("ahl.kerndimension", r["ahl"]["kerndimension"], neu["ahl"]["kerndimension"]),
                                 ("dfs.knoten", r["dfs"]["knoten"], neu["dfs"]["knoten"])):
            if a != b:
                fehler += 1
                print("ABWEICHUNG", r["ziel"], r["nr"], schluessel, a, "!=", b)
        for loeser in ("highs_direkt", "highs_umf", "cpsat_direkt", "cpsat_umf"):
            if r[loeser]["antwort"] != neu[loeser]["antwort"]:
                fehler += 1
                print("ABWEICHUNG Entscheidung", r["ziel"], r["nr"], loeser, r[loeser]["antwort"], "!=", neu[loeser]["antwort"])
        for loeser, feld in (("highs_direkt", "knoten"), ("highs_umf", "knoten")):
            a, b = r[loeser][feld], neu[loeser][feld]
            if max(a, b) > 20 and not (a / 4 <= b <= a * 4):
                fehler += 1
                print("ABWEICHUNG Knotenband", r["ziel"], r["nr"], loeser, a, b)
    proben_f = [r for r in daten["frobenius"] if r["klasse"] == "mittel"][:4]
    for r in proben_f:
        rk = FR.restklassen(r["a"])
        if rk.F != r["F"] or rk.pops != r["rk_pops"]:
            fehler += 1
            print("ABWEICHUNG Frobenius", r["a"], rk.F, r["F"])
    print("GESAMT: %d Stichproben, %d Fehler" % (len(proben) + len(proben_f), fehler))
    return fehler


if __name__ == "__main__":
    _highs_modul()      # vor dem ersten scipy-linprog: sonst liefert die private HiGHS-Schnittstelle in diesem Prozess nur kNotset (beim Bau gefunden)
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--check":
        sys.exit(1 if pruefen() else 0)
    elif arg == "zusammenfuegen":
        zusammenfuegen()
    elif arg == "split":
        abschnitt_split([int(v) for v in sys.argv[2:]] or [3, 4, 5])
    elif arg == "lang":
        abschnitt_lang()
    elif arg == "zulaessig":
        abschnitt_zulaessig()
    elif arg == "grenze":
        abschnitt_grenze()
    elif arg == "klein":
        abschnitt_klein()
    elif arg == "sens":
        abschnitt_sens()
    elif arg == "frobenius":
        abschnitt_frobenius()
    else:
        print(__doc__)
        sys.exit(2)

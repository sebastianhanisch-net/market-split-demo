"""Die eingefrorene Datei gegen den Code: Aufbau, Seeds, Stichproben neu gerechnet (jeder Test unter 10 s), Zusammenhang der Abschnitte.

Genau verglichen wird, was nicht an der LP-Wahl von HiGHS oder der Suchreihenfolge von CP-SAT hängt (Wahrheit, Größen, Reduktion, Aufzählung, Tiefensuche, Frobenius-Zahl);
Löserzahlen werden nie neu gemessen (Zeit und Reihenfolge hängen am Rechner), nur ihre Urteile gegen die Wahrheit gelesen."""

import pytest

import mks_ahl as AH
import mks_constants as C
import mks_eingefroren as FZ
import mks_evaluation as V
import mks_exakt as X
import mks_frobenius as FR
import mks_instanz as I

D = FZ.daten()
SPLIT = FZ.split()


def test_abschnitte_und_meta():
    assert {"versionen", "delta", "n1", "n2", "limit_s", "enum_limit", "dfs_limit", "split", "lang", "zulaessig", "grenze", "klein", "sens", "frobenius"} <= set(D)
    assert D["delta"] == list(C.DELTA) and D["n1"] == 1 << 10 and D["n2"] == 1 << 20
    assert {"scipy", "ortools", "numpy", "python"} <= set(D["versionen"])


def test_zahl_der_saetze_je_abschnitt():
    ms = sorted({r["m"] for r in SPLIT})
    assert ms == [3, 4, 5]
    for m in ms:
        for ziel in I.ZIELE:
            assert len([r for r in SPLIT if r["m"] == m and r["ziel"] == ziel]) == 20, (m, ziel)
    assert [r["m"] for r in FZ.zulaessig()] == [2, 3, 4, 5] and [r["instanzen"] for r in FZ.zulaessig()] == [300, 300, 200, 60]
    assert len(FZ.sens()) == 21 and all(r["instanzen"] == 6 for r in FZ.sens())
    assert len(FZ.frobenius()) == 24 and {r["klasse"] for r in FZ.frobenius()} == {"mittel", "gross"}


def test_seeds_folgen_dem_schema_und_sind_eindeutig():
    for r in SPLIT:
        assert r["seed"] == I.seed_messung(r["m"], r["ziel"], r["amax"], r["nr"]) and r["seed"] >= 10_600_000 and r["amax"] == 99
    assert len({r["seed"] for r in SPLIT}) == len(SPLIT)
    for r in FZ.klein():
        assert r["amax"] == 9 and r["seed"] == I.seed_messung(r["m"], r["ziel"], 9, r["nr"])
    for r in FZ.frobenius():
        assert r["seed"] == I.seed_gebinde(r["klasse"], r["n"], r["nr"]) and r["a"] == I.gebinde(r["seed"], r["n"], r["klasse"])


def _loeser_ok(r):
    for loeser in ("highs_direkt", "highs_umf", "cpsat_direkt", "cpsat_umf"):
        if r.get(loeser):
            assert r[loeser]["urteil"] in ("richtig", "limit"), (r["m"], r["ziel"], r["nr"], loeser, r[loeser]["urteil"])
            assert (r[loeser]["urteil"] == "limit") == (r[loeser]["antwort"] == "limit")
            assert r[loeser]["status"] not in ("kNotset",) and not r[loeser]["antwort"].startswith("sonst")


def test_keine_falschen_antworten_und_aufzaehlung_stimmt_mit_der_zaehlung():
    for r in SPLIT + FZ.klein():
        assert r["enum_korrigiert"] is True and (r["enum_stimmt"] is True or (r["amax"] == 9 and r["enum"]["abgebrochen"] and r["enum"]["loesungen"] <= r["wahrheit"])), (r["m"], r["ziel"], r["nr"])
        _loeser_ok(r)
        assert r["schranken_ok"] is True
        assert r.get("dfs") is None or r["dfs"]["abgebrochen"] or r["dfs"]["loesungen"] == r["wahrheit"]
    for r in FZ.lang():
        _loeser_ok(r)
    for r in FZ.frobenius():
        for k in ("highs_direkt_F", "highs_direkt_F1", "cpsat_direkt_F", "cpsat_direkt_F1", "highs_umf_F", "highs_umf_F1"):
            assert r[k]["urteil"] in ("richtig", "limit"), (r["a"], k)
            assert not r[k]["antwort"].startswith("sonst")
        assert r["schur_ok"] is True


def test_geplante_instanzen_sind_zulaessig_und_aufzaehlung_fertig_zaehlt_die_wahrheit():
    for r in SPLIT:
        if r["ziel"] == "geplant":
            assert r["wahrheit"] >= 1
        if not r["enum"]["abgebrochen"]:
            assert r["enum"]["loesungen"] == r["wahrheit"]


def test_kerndimension_ist_n_minus_m_und_der_kern_ist_klein():
    for r in SPLIT:
        if r["ahl"]:
            assert r["ahl"]["kerndimension"] == r["n"] - r["m"] and r["ahl"]["dimension"] == r["n"] + 1
            assert 1 <= r["ahl"]["max_kern"] < r["max_A"]


def test_sens_trennung_gelang_ueberall():
    assert all(r["gelungen"] == r["instanzen"] and max(r["max_kern"]) <= 5 for r in FZ.sens())
    assert {(r["m"]) for r in FZ.sens()} == {3, 4, 5} and len({(r["e1"], r["e2"]) for r in FZ.sens()}) == 7


def test_zulaessig_zaehler_passen_zu_den_loesungszahlen():
    for r in FZ.zulaessig():
        assert r["zulaessig"] == len(r["loesungszahlen"]) and 0 < r["zulaessig"] <= r["instanzen"] and min(r["loesungszahlen"]) >= 1


def test_aggregate_summen_stimmen():
    tab = V.entscheidungen(SPLIT)
    assert sum(r["instanzen"] for r in tab) == len(SPLIT) == 120
    ges = V.gesamt_je_m(SPLIT)
    assert all(g["instanzen"] == 40 and g["cornuejols"] == 20 and g["geplant"] == 20 for g in ges.values())
    assert all(g["falsch"] == 0 and g["aufz_falsch"] == 0 for g in ges.values())


# --- Stichproben neu gerechnet ---------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("ziel", I.ZIELE)
def test_stichprobe_m3_neu_gerechnet(ziel):
    for r in [r for r in SPLIT if r["m"] == 3 and r["ziel"] == ziel][:4]:
        A, d = I.market_split(r["seed"], 3, ziel)
        assert X.meet_in_the_middle(A, d) == r["wahrheit"]
        assert max(max(z) for z in A) == r["max_A"]
        u = AH.umformulieren(A, d)
        assert len(u.kern) == r["ahl"]["kerndimension"] and u.vertauschungen == r["ahl"]["vertauschungen"] and max(abs(v) for z in u.kern for v in z) == r["ahl"]["max_kern"]
        a = AH.im_kerngitter_zaehlen(u.kern, u.x0, C.DELTA, limit=D["enum_limit"])
        assert (a.knoten, len(a.loesungen), a.vertauschungen) == (r["enum"]["knoten"], r["enum"]["loesungen"], r["enum"]["vertauschungen"])


def test_stichprobe_dfs_knoten_neu_gerechnet():
    for r in [r for r in SPLIT if r["m"] == 3 and r["dfs"] and not r["dfs"]["abgebrochen"]][:3]:
        A, d = I.market_split(r["seed"], 3, r["ziel"])
        l, kn, ab = X.tiefensuche(A, d, D["dfs_limit"])
        assert (l, kn, ab) == (r["dfs"]["loesungen"], r["dfs"]["knoten"], False)


def test_stichprobe_frobenius_mittel_neu_gerechnet():
    for r in [r for r in FZ.frobenius() if r["klasse"] == "mittel"][:6]:
        rk = FR.restklassen(r["a"])
        assert (rk.F, rk.pops) == (r["F"], r["rk_pops"]) and rk.F <= r["schur"] == FR.schur_schranke(r["a"])
        Z, x0 = FR.kern_und_sonde(r["a"], r["F"])
        assert max(abs(v) for z in Z for v in z) == r["max_kern_F"]


def test_frobenius_gross_eine_probe():
    r = next(r for r in FZ.frobenius() if r["klasse"] == "gross" and r["n"] == 4)
    rk = FR.restklassen(r["a"])
    assert (rk.F, rk.pops) == (r["F"], r["rk_pops"])


def test_grenze_lang_klein_struktur():
    for r in FZ.grenze():
        assert r["m"] in (6, 7) and r["seed"] == I.seed_messung(r["m"], "cornuejols", 99, r["nr"], block=2000)
    assert {r["m"] for r in FZ.klein()} == {3, 4, 5} and all(r["amax"] == 9 for r in FZ.klein()) and len(FZ.klein()) == 36
    assert [r["m"] for r in FZ.lang()] == [5] * 6

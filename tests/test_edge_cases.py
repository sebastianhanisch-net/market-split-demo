"""Randfälle, an denen Kernroutinen erfahrungsgemäß brechen (DEMO-PLAYBOOK §12): n = 1, n = 2, m = 1, Gleichstände, inklusive Grenzen, Deckel."""

import pytest

import mks_ahl as AH
import mks_constants as C
import mks_exakt as X
import mks_frobenius as FR
import mks_instanz as I
import mks_live as LV


def test_n_gleich_zwei_kleinster_fall_mit_zwei_haelften():
    """m = 1, n = 2: eine Gleichung a₁ x₁ + a₂ x₂ = d; alle Wege zählen dasselbe, auch die Gitterkette (Kern mit einer Zeile)."""
    for A, d, erwartet in (([[1, 2]], [3], 1), ([[1, 2]], [2], 1), ([[1, 1]], [1], 2), ([[3, 5]], [4], 0), ([[3, 5]], [0], 1), ([[3, 5]], [8], 1)):
        assert X.meet_in_the_middle(A, d) == len(X.brute_force(A, d)) == X.tiefensuche(A, d)[0] == erwartet, (A, d)
        u, a = AH.loesungen_ueber_gitter(A, d)
        assert len(a.loesungen) == erwartet and len(u.kern) == 1


def test_n_gleich_eins_meet_in_the_middle_hat_eine_leere_haelfte():
    assert X.meet_in_the_middle([[4]], [4]) == 1 and X.meet_in_the_middle([[4]], [0]) == 1 and X.meet_in_the_middle([[4]], [5]) == 0


def test_loesungsmenge_haengt_nicht_von_der_spaltenreihenfolge_ab():
    """Die Lösungsmenge hängt nicht von der Spaltenreihenfolge ab (andere Reihenfolge, andere Reduktion, andere Gleichstände im Kerngitter)."""
    A = [[3, 5, 2, 6, 4], [4, 1, 5, 2, 3]]
    for perm in ((0, 1, 2, 3, 4), (4, 3, 2, 1, 0), (2, 0, 4, 1, 3)):
        Ap = [[z[j] for j in perm] for z in A]
        u, a = AH.loesungen_ueber_gitter(Ap, [11, 11])
        assert len(a.loesungen) == 1 and X.brute_force(Ap, [11, 11])[0] == a.loesungen[0]


def test_aufzaehlung_knotendeckel_ist_inklusive_und_gibt_untergrenze():
    """Mit Limit = Knotenzahl ist die Aufzählung fertig, mit Limit − 1 bricht sie ab (Deckel inklusive, wie in `mks_enum`)."""
    A, d = I.market_split(3, 3, "cornuejols")
    u = AH.umformulieren(A, d)
    voll = AH.im_kerngitter_zaehlen(u.kern, u.x0, C.DELTA)
    assert not voll.abgebrochen
    genau = AH.im_kerngitter_zaehlen(u.kern, u.x0, C.DELTA, limit=voll.knoten)
    assert not genau.abgebrochen and genau.knoten == voll.knoten
    zu_wenig = AH.im_kerngitter_zaehlen(u.kern, u.x0, C.DELTA, limit=voll.knoten - 1)
    assert zu_wenig.abgebrochen and zu_wenig.knoten == voll.knoten


def test_tiefensuche_deckel_inklusive():
    A, d = I.market_split(3, 3, "cornuejols", 9)
    s, kn, ab = X.tiefensuche(A, d)
    assert not ab and X.tiefensuche(A, d, kn)[2] is False and X.tiefensuche(A, d, kn - 1)[2] is True


def test_live_analyse_bei_m_5_rechnet_nur_die_umformulierung():
    a = LV.analysiere(5, "geplant", 99, 35)
    assert a.fehler is None and a.kerndimension == 35 and a.anzahl is None and a.dfs is None and a.enum_knoten is None and a.enum_loesungen is None
    assert all(sum(x * y for x, y in zip(z, row)) == 0 for z in a.kern for row in a.A)


def test_live_analyse_m_2_bis_4_hat_alle_spalten_und_stimmt_mit_der_zaehlung():
    for m in (2, 3, 4):
        a = LV.analysiere(m, "geplant", 99, 35)
        assert a.fehler is None and a.anzahl >= 1 and a.enum_loesungen is not None and len(a.enum_loesungen) == a.anzahl
        assert (a.brute is None) == (a.n > C.LIVE_BRUTE_N_MAX) and (a.brute is None or a.brute == a.anzahl)


def test_live_analyse_meldet_misslungene_trennung_statt_zu_stuerzen(monkeypatch):
    def kaputt(*args, **kwargs):
        raise AH.Trennung("Trennung misslungen: Test")
    monkeypatch.setattr(LV.AH, "umformulieren", kaputt)
    a = LV.analysiere(3, "cornuejols", 99, 1)
    assert a.fehler == "Trennung misslungen: Test" and a.anzahl is None and a.kern == ()


def test_gebinde_analyse_mit_gegebenem_F_rechnet_kein_restklassenverfahren():
    a = I.gebinde(I.seed_gebinde("gross", 4, 0), 4, "gross")
    g = LV.gebinde_analyse(a, 12345, 1)
    assert g.F == 12345 and not g.live_F and g.pops is None and g.dist is None
    h = LV.gebinde_analyse([6, 9, 20])
    assert h.F == 43 and h.live_F and h.pops == 6 and h.nicht_bestellbar == 22 and len(h.kern_F) == 2


def test_zulaessig_anteil_m2_ist_deterministisch():
    assert LV.zulaessig_anteil(2, 50) == LV.zulaessig_anteil(2, 50)
    k, n, zahlen = LV.zulaessig_anteil(2, 50)
    assert n == 50 and k == len(zahlen) and all(z >= 1 for z in zahlen)


def test_sieb_mit_gebinde_groesse_eins_und_n_gleich_zwei():
    assert FR.sieb([2, 3], 20) == (1, [1])
    assert FR.restklassen([2, 3]).F == 1

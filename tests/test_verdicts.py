"""Verdikte und Aggregate an von Hand gesetzten Zeilen (DEMO-PLAYBOOK §12): jede Schwelle der Art und jede Zahl im Text steht hier.

Ein Verdikt ist eine reine Funktion (Art, Text) und bekommt Zeilen, nicht Seeds. Zeilen wie in `mks_eingefroren.json`: je Löserlauf `urteil` in {richtig, limit, falsch}."""

import pytest

import mks_evaluation as ev
import mks_live as LV


def _lauf(urteil, knoten=1, verz=1, zeit=0.1):
    return {"urteil": urteil, "knoten": knoten, "verzweigungen": verz, "zeit": zeit, "antwort": "x"}


def _r(m, ziel="geplant", wahrheit=1, hd="limit", hu="richtig", cd="limit", cu="richtig", abg=False, stimmt=True, kn_hd=10, kn_hu=2, enum_kn=100, limit_s=10.0):
    return {"m": m, "n": 10 * (m - 1), "ziel": ziel, "nr": 0, "wahrheit": wahrheit, "limit_s": limit_s, "mitm_zeit": 0.01,
            "highs_direkt": _lauf(hd, kn_hd), "highs_umf": _lauf(hu, kn_hu), "cpsat_direkt": _lauf(cd, verz=7), "cpsat_umf": _lauf(cu, verz=3),
            "enum": {"knoten": enum_kn, "abgebrochen": abg, "loesungen": wahrheit, "vertauschungen": 0, "zeit": 0.5}, "enum_stimmt": stimmt,
            "ahl": {"zeit": 0.2, "kerndimension": 3, "max_kern": 2}}


def test_gruppe_von():
    assert ev.gruppe_von(_r(4, "geplant")) == "geplant"
    assert ev.gruppe_von(_r(4, "cornuejols", wahrheit=0)) == "cornuejols_unzulaessig"
    assert ev.gruppe_von(_r(4, "cornuejols", wahrheit=2)) == "cornuejols_zulaessig"


def test_entscheidungen_zaehlt_je_m_und_gruppe():
    rows = [_r(4, "cornuejols", 0), _r(4, "cornuejols", 0, hd="richtig"), _r(4, "cornuejols", 1, cd="falsch"), _r(4, "geplant"), _r(5, "geplant", abg=True)]
    t = {(z["m"], z["gruppe"]): z for z in ev.entscheidungen(rows)}
    assert set(t) == {(4, "cornuejols_unzulaessig"), (4, "cornuejols_zulaessig"), (4, "geplant"), (5, "geplant")}
    z = t[(4, "cornuejols_unzulaessig")]
    assert (z["instanzen"], z["highs_direkt"], z["highs_direkt_limit"], z["highs_umf"], z["cpsat_umf"], z["aufz"], z["falsch"]) == (2, 1, 1, 2, 2, 2, 0)
    assert t[(4, "cornuejols_zulaessig")]["falsch"] == 1 and t[(4, "cornuejols_zulaessig")]["cpsat_direkt"] == 0
    assert t[(5, "geplant")]["aufz"] == 0


def test_aufz_falsch_zaehlt_nur_fertige_mit_falscher_loesungszahl():
    rows = [_r(4, stimmt=False), _r(4, abg=True, stimmt=False), _r(4)]
    g = ev.gesamt_je_m(rows)[4]
    assert g["aufz"] == 2 and g["aufz_falsch"] == 1 and g["instanzen"] == 3


def test_gesamt_je_m():
    rows = [_r(4, "cornuejols", 0), _r(4, "geplant"), _r(4, "geplant"), _r(3, "geplant", limit_s=20.0)]
    g = ev.gesamt_je_m(rows)
    assert g[4]["instanzen"] == 3 and g[4]["cornuejols"] == 1 and g[4]["geplant"] == 2 and g[4]["n"] == 30 and g[3]["limit_s"] == 20.0 and g[3]["n"] == 20


def test_aufwand_median_und_maximum_nur_ueber_entschiedene_laeufe():
    rows = [_r(4, hd="richtig", kn_hd=5), _r(4, hd="richtig", kn_hd=9), _r(4, hd="limit", kn_hd=999)]
    z = ev.aufwand(rows)[0]
    assert z["highs_direkt"] == {"n": 3, "fertig": 2, "am_limit": 1, "median": 7.0, "maximum": 9}
    assert z["highs_umf"]["fertig"] == 3 and z["aufz"]["median"] == 100


def test_zelle_alle_faelle():
    assert ev.zelle({"n": 4, "fertig": 0, "am_limit": 4, "median": None, "maximum": None}) == "Limit"
    assert ev.zelle({"n": 4, "fertig": 4, "am_limit": 0, "median": 27.5, "maximum": 94}) == "27,5 [94]"
    assert ev.zelle({"n": 12, "fertig": 2, "am_limit": 10, "median": 15632, "maximum": 20000}) == "15.632 [20.000] (2 von 12 entschieden)"


def test_zeit_zelle_grenze_95_prozent():
    assert ev.zeit_zelle(9.5, 10.0) == "Limit" and ev.zeit_zelle(9.49, 10.0) == "9,49"
    assert ev.zeit_zelle(0.0234, 10.0) == "0,023" and ev.zeit_zelle(1.2, 10.0) == "1,20" and ev.zeit_zelle(None, 10.0) == "–"


def test_formate():
    assert ev.zahl(3243) == "3.243" and ev.zahl(0.5) == "0,50" and ev.zahl(2 * 10 ** 6) == "2.000.000" and ev.zahl(12.0, 1) == "12,0"
    assert ev.knoten_text(32.5) == "32,5" and ev.knoten_text(3243, True) == "mindestens 3.243" and ev.knoten_text(7.0) == "7"
    assert ev.prozent(1, 4) == "25,0 %" and ev.prozent(0, 0) == "–"


def test_wilson_intervall_gegen_bekannte_werte():
    lo, hi = ev.wilson(16, 60)
    assert (round(lo, 1), round(hi, 1)) == (17.1, 39.0)               # Wert aus dem Plan (95 %)
    lo, hi = ev.wilson(0, 10)
    assert lo == 0.0 and round(hi, 1) == 27.8
    lo, hi = ev.wilson(10, 10)
    assert hi == 100.0 and round(lo, 1) == 72.2
    assert ev.wilson(0, 0) == (0.0, 100.0)


def test_knoten_vergleich_nur_paare_mit_zwei_entschiedenen_laeufen():
    rows = [_r(3, hd="richtig", kn_hd=10, kn_hu=2), _r(3, hd="richtig", kn_hd=1, kn_hu=1), _r(3, hd="richtig", kn_hd=1, kn_hu=4),
            _r(3, hd="limit", kn_hd=99, kn_hu=1), _r(3, hd="richtig", hu="limit", kn_hd=3)]
    assert ev.knoten_vergleich(rows, 3, "geplant") == (1, 1, 1, 3)
    assert ev.knoten_vergleich(rows, 4, "geplant") == (0, 0, 0, 0)


def test_knotenfaktoren_null_knoten_zaehlt_als_eins():
    rows = [_r(3, hd="richtig", kn_hd=100, kn_hu=0), _r(3, hd="richtig", kn_hd=10, kn_hu=5)]
    assert ev.knotenfaktoren(rows, 3, "geplant") == (2.0, 100.0, 51.0, 2) and ev.knotenfaktoren(rows, 4, "geplant") is None


# --- verdict_wand ------------------------------------------------------------------------------------------------------------------------

def _ges(m, n, hd, hu, cd, cu, aufz, falsch=0, aufz_falsch=0, limit_s=10.0, cd_n=None):
    return {m: {"n": 10 * (m - 1), "limit_s": limit_s, "cornuejols": n // 2, "geplant": n - n // 2, "instanzen": n, "highs_direkt": hd, "highs_umf": hu, "cpsat_direkt": cd,
                "cpsat_umf": cu, "aufz": aufz, "falsch": falsch, "aufz_falsch": aufz_falsch}}


def test_verdict_wand_erfolg_wenn_beide_loeser_nach_umformulierung_alles_entscheiden():
    art, text = ev.verdict_wand(4, _ges(4, 40, 4, 40, 10, 40, 40))
    assert art == "success"
    assert "**m = 4 (30 Variablen), 40 Instanzen** (20 Cornuéjols, 20 geplant)" in text and "Limit 10 s" in text
    assert "**HiGHS direkt 4 von 40**" in text and "**CP-SAT direkt 10 von 40**" in text
    assert "HiGHS 40 von 40, CP-SAT 40 von 40" in text and "**Aufzählung im Gitter 40 von 40**" in text and "0 Antworten widersprachen" in text


def test_verdict_wand_warnung_wenn_ein_loeser_umformuliert_weniger_als_die_haelfte_entscheidet():
    art, text = ev.verdict_wand(5, _ges(5, 40, 0, 20, 0, 19, 40))
    assert art == "warning" and "weniger als die Hälfte" in text
    art2, _ = ev.verdict_wand(5, _ges(5, 40, 0, 20, 0, 20, 40))
    assert art2 == "success" or art2 == "info"          # genau die Hälfte ist keine Warnung (Schwelle: umf * 2 < n)
    assert art2 != "warning"


def test_verdict_wand_info_wenn_schon_direkt_alles_entschieden_wird():
    art, text = ev.verdict_wand(3, _ges(3, 40, 40, 40, 40, 40, 40, limit_s=20.0))
    assert art == "info" and "schon die direkten Läufe" in text and "Limit 20 s" in text


def test_verdict_wand_nennt_widersprueche_zur_zaehlung():
    _, text = ev.verdict_wand(4, _ges(4, 40, 0, 40, 0, 40, 40, falsch=1, aufz_falsch=2))
    assert "3 Antworten widersprachen" in text


def test_verdict_wand_ohne_messung_fuer_m():
    art, text = ev.verdict_wand(2, _ges(4, 40, 0, 40, 0, 40, 40))
    assert art == "info" and "m = 2" in text and "ab m = 3" in text


def test_verdict_geplant_gegenfall():
    rows = [_r(3, hd="richtig", kn_hd=10, kn_hu=2), _r(3, hd="richtig", kn_hd=1, kn_hu=1), _r(3, hd="richtig", kn_hd=1, kn_hu=4)]
    art, text = ev.verdict_geplant_gegenfall(rows, 3)
    assert art == "info" and "weniger Knoten in 1, gleich viele in 1, mehr in 1 von 3 Instanzen" in text
    art, text = ev.verdict_geplant_gegenfall(rows[:1], 3)
    assert art == "success" and "weniger Knoten in 1, gleich viele in 0, mehr in 0 von 1" in text
    assert ev.verdict_geplant_gegenfall([], 3)[0] == "info" and "kein Paar" in ev.verdict_geplant_gegenfall([], 3)[1]


# --- verdict_instanz -----------------------------------------------------------------------------------------------------------------

def _a(**kw):
    basis = dict(m=3, n=20, ziel="geplant", amax=99, seed=1, A=(), d=(), fehler=None, kerndimension=17, vertauschungen=398, max_A=99, max_kern=2, x0=(), kern=(), anzahl=1,
                 teilsummen=2048, brute=1, dfs=(1, 5000, False), enum_knoten=60, enum_loesungen=((1,) * 20,), enum_abgebrochen=False, enum_vertauschungen=0, loesung_bsp=(1,) * 20)
    basis.update(kw)
    return LV.Analyse(**basis)


def test_verdict_instanz_erfolg_mit_loesung():
    art, text = ev.verdict_instanz(_a())
    assert art == "success"
    assert "m = 3, n = 20 Variablen, Ziel geplant, Einträge 0 … 99." in text
    assert "Kern mit 17 Zeilen (größter Eintrag 2 gegen 99 in A), 398 Vertauschungen im LLL des Gitters mit 21 Zeilen" in text
    assert "(Meet-in-the-Middle, 2.048 Teilsummen): **1 Lösung**" in text and "Brute Force über alle 2^20 = 1.048.576 Belegungen: 1" in text
    assert "Tiefensuche mit Summenschranken: 5.000 Knoten, 1 Lösungen" in text
    assert "**Aufzählung im Gitter: 60 Knoten, 1 Blätter**" in text and "verschiedene Einheiten" in text


def test_verdict_instanz_ohne_loesung_und_mehrere_loesungen():
    art, text = ev.verdict_instanz(_a(ziel="cornuejols", anzahl=0, brute=0, enum_loesungen=(), dfs=(0, 77, False), enum_knoten=59))
    assert art == "success" and "**keine Lösung**" in text and "Ziel Cornuéjols" in text and "0 Blätter" in text
    _, text = ev.verdict_instanz(_a(anzahl=3, enum_loesungen=((0,),) * 3))
    assert "**3 Lösungen**" in text


def test_verdict_instanz_deckel_und_widerspruch_geben_warnung():
    art, text = ev.verdict_instanz(_a(enum_abgebrochen=True, enum_loesungen=None, enum_knoten=200_001, dfs=(0, 100_001, True)))
    assert art == "warning" and "Deckel von 200.000 Knoten erreicht, mindestens 200.001 Knoten" in text
    assert "mindestens 100.001 Knoten (Deckel 100.000, danach nicht mehr gezählt)" in text
    art, _ = ev.verdict_instanz(_a(anzahl=2))          # die Aufzählung findet 1, die Zählung 2
    assert art == "warning"


def test_verdict_instanz_m5_und_fehler_und_ohne_brute_force():
    art, text = ev.verdict_instanz(_a(m=5, n=40, anzahl=None, teilsummen=None, brute=None, dfs=None, enum_knoten=None, enum_loesungen=None))
    assert art == "info" and "nur die Umformulierung" in text and "Experiment 4" in text
    art, text = ev.verdict_instanz(_a(fehler="Trennung misslungen: 1 Kernzeilen"))
    assert art == "warning" and "Trennung misslungen" in text and "die Aufzählung entfällt" in text
    _, text = ev.verdict_instanz(_a(m=4, n=30, brute=None))
    assert "Brute Force" not in text


# --- Zulässigkeit, kleine Koeffizienten, Reichweite ------------------------------------------------------------------------------------

def test_verdict_zulaessig_steigend_mit_und_ohne_ueberlappung():
    rows = [{"m": 2, "n": 10, "instanzen": 300, "zulaessig": 9, "loesungszahlen": []}, {"m": 5, "n": 40, "instanzen": 60, "zulaessig": 40, "loesungszahlen": []}]
    art, text = ev.verdict_zulaessig(rows)
    assert art == "success" and "m = 2: 9 von 300 (3,0 %, Intervall 1,6 bis 5,6 %)" in text and "m = 5: 40 von 60 (66,7 %" in text
    assert "überlappen nicht" in text and "nie zusammen gemittelt" in text
    rows[1]["zulaessig"] = 6
    art, text = ev.verdict_zulaessig(rows)
    assert art == "success" and "überlappen aber" in text
    rows[1]["zulaessig"] = 1
    art, text = ev.verdict_zulaessig(rows)
    assert art == "info" and "steigt der Anteil nicht" in text
    assert ev.verdict_zulaessig([])[0] == "info"


def test_verdict_klein():
    live = {(99, "cornuejols"): dict(zulaessig=8, instanzen=100, median_loesungen=0, maximum=1), (9, "cornuejols"): dict(zulaessig=100, instanzen=100, median_loesungen=80.0, maximum=300),
            (99, "geplant"): dict(zulaessig=100, instanzen=100, median_loesungen=1.0, maximum=2), (9, "geplant"): dict(zulaessig=100, instanzen=100, median_loesungen=120.5, maximum=500)}
    klein = [_r(5, hd="richtig", kn_hd=632, kn_hu=1), _r(5, hd="limit"), _r(5, hd="richtig", kn_hd=632, kn_hu=1), _r(4, hd="richtig")]
    art, text = ev.verdict_klein(live, klein)
    assert art == "info"
    assert "**Cornuéjols zulässig 100 von 100 bei 0 … 9** gegen 8 von 100 bei 0 … 99" in text and "im Median 120,5 (0 … 9) gegen 1,0 (0 … 99)" in text
    assert "m = 5, geplant, 3 Instanzen mit 0 … 9: HiGHS direkt entschied 2 von 3 (Median der Knoten 632, 1 am Limit), nach der Umformulierung 3 von 3 (Median 1)" in text
    assert "Deutung" in text
    _, ohne = ev.verdict_klein(live, [])
    assert "Eingefroren" not in ohne


def test_verdict_reichweite(monkeypatch):
    import mks_eingefroren as FZ
    monkeypatch.setattr(FZ, "_cache", {"d": {"enum_limit": 2_000_000}})
    split = [_r(4, enum_kn=100), _r(4, enum_kn=300), _r(5, enum_kn=2000), _r(5, abg=True, enum_kn=2_000_001)]
    grenze = [{"m": 6, "abgebrochen": True, "limit": 3_000_000, "loesungen_bis_dahin": 0}, {"m": 6, "abgebrochen": True, "limit": 3_000_000, "loesungen_bis_dahin": 2}]
    art, text = ev.verdict_reichweite(4, split, grenze)
    assert art == "success"
    assert "m = 4: 2 von 2 fertig, Median 200 Knoten, Maximum 300" in text and "m = 5: 1 von 2 fertig, Median 2.000 Knoten" in text
    assert "m = 6: 0 von 2 Läufen fertig (Deckel 3.000.000 Knoten, bis dahin 0 bis 2 Lösungen)" in text and "zählt **alle** Lösungen" in text
    assert ev.verdict_reichweite(5, split, grenze)[0] == "info"          # bei m = 5 nicht alle fertig
    assert ev.verdict_reichweite(4, split, [])[0] == "info"


def test_verdict_gebinde_und_zaehlung():
    frob = []
    for kl in ("mittel", "gross"):
        for nr in range(2):
            frob.append({"klasse": kl, "schur_ok": True, "highs_direkt_F": _lauf("limit" if kl == "gross" else "richtig"), "highs_direkt_F1": _lauf("richtig"),
                         "cpsat_direkt_F": _lauf("richtig"), "cpsat_direkt_F1": _lauf("richtig"), "highs_umf_F": _lauf("richtig"), "highs_umf_F1": _lauf("richtig")})
    z = ev.frobenius_zaehlung(frob)
    assert z[("gross", "F")]["highs_direkt"] == 0 and z[("gross", "F")]["highs_direkt_limit"] == 2 and z[("gross", "F1")]["highs_direkt"] == 2 and z[("mittel", "F")]["instanzen"] == 2
    g = LV.gebinde_analyse([6, 9, 20])
    art, text = ev.verdict_gebinde(g, z, "gross")
    assert art == "success" and "**F = 43**" in text and "Schranke von Schur 94" in text and "Restklassenverfahren: 6 Heap-Pops" in text
    assert "g = F: HiGHS direkt 0 von 2, CP-SAT direkt 2 von 2, HiGHS umformuliert 2 von 2" in text and "g = F + 1: HiGHS direkt 2 von 2" in text
    art, _ = ev.verdict_gebinde(g, z, "mittel")
    assert art == "info"          # HiGHS direkt entscheidet dort alles
    g2 = LV.gebinde_analyse([6, 9, 20], 43, 5)
    assert "aus der eingefrorenen Messung" in ev.verdict_gebinde(g2, z, "gross")[1]


def test_gebinde_fazit_alle_faelle():
    def z(hd, cd, hu, n=4):
        return {"instanzen": n, "highs_direkt": hd, "cpsat_direkt": cd, "highs_umf": hu}
    assert "beide Löser alle Fragen schon direkt" in ev._gebinde_fazit(z(4, 4, 4), z(4, 4, 4), 4)
    assert ev._gebinde_fazit(z(0, 4, 4), z(4, 4, 4), 4) == "Direkt entscheiden CP-SAT alle Fragen; HiGHS nicht alle, HiGHS nach der Umformulierung alle."
    assert ev._gebinde_fazit(z(4, 4, 4), z(4, 3, 4), 4) == "Direkt entscheiden HiGHS alle Fragen; CP-SAT nicht alle, HiGHS nach der Umformulierung alle."
    assert ev._gebinde_fazit(z(0, 1, 2), z(4, 4, 4), 4) == "Direkt entscheidet keiner der beiden Löser alle Fragen; HiGHS und CP-SAT nicht alle, HiGHS nach der Umformulierung auch nicht alle."

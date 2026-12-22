"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen; jedes Preset führt zu den Zahlen, die sein Hilfetext nennt (Messdaten und Live-Rechnung)."""

import pytest

import mks_constants as C
import mks_evaluation as V
import mks_eingefroren as FZ
import mks_instanz as I
import mks_live as LV
import mks_presets as P


def test_every_preset_has_help_and_only_known_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP) and len(C.PRESETS) == 5
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_valid_choices():
    for preset in C.PRESETS.values():
        assert preset["ziel"] in C.ZIEL_WAHL and preset["amax"] in C.AMAX_WAHL and preset["klasse"] in C.KLASSEN_WAHL
        assert C.M_MIN <= preset["m"] <= C.M_MAX and C.NGEB_MIN <= preset["ngeb"] <= C.NGEB_MAX and C.GNR_MIN <= preset["gnr"] <= C.GNR_MAX and 0 <= preset["seed"] <= C.SEED_MAX


def test_default_preset_equals_the_default_settings():
    erstes = C.PRESETS[next(iter(C.PRESETS))]
    for key, state_key in P.PRESET_KEYS.items():
        assert erstes[key] == P.SETTING_SPECS[state_key].default, key


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_all_defaults_are_inside_their_own_bounds_or_choices():
    for key, spec in P.SETTING_SPECS.items():
        if spec.choices is not None:
            assert spec.default in spec.choices, key
        if spec.lo is not None:
            assert spec.lo <= spec.default <= spec.hi, key


def test_seed_range_is_the_agreed_one():
    """Zufalls-Seed der App bis 999 999, Mess-Seeds der Demo ab 10 600 000: kein Überlapp."""
    assert C.SEED_MAX < I.SEED_BASIS == 10_600_000


def test_live_grenzen_sind_konsistent():
    assert C.LIVE_M_VOLL == 4 and C.M_MAX == 5 and C.LIVE_BRUTE_N_MAX == 20 and C.DELTA == (99, 100)
    assert max(C.LIVE_ZUL_M) < C.LIVE_M_VOLL + 1


@pytest.mark.parametrize("name", [n for n, p in C.PRESETS.items() if p["m"] <= C.LIVE_M_VOLL])
def test_jedes_preset_mit_live_rechnung_laeuft_ohne_fehler_und_stimmt_mit_der_zaehlung(name):
    p = C.PRESETS[name]
    a = LV.analysiere(p["m"], C.ZIEL_NAME[p["ziel"]], C.AMAX_WERT[p["amax"]], p["seed"])
    assert a.fehler is None and a.anzahl is not None and a.anzahl == len(a.enum_loesungen) and not a.enum_abgebrochen


def test_preset_m5_rechnet_live_nur_die_umformulierung():
    p = C.PRESETS["m = 5, Cornuéjols: fast nur die Aufzählung entscheidet"]
    a = LV.analysiere(p["m"], C.ZIEL_NAME[p["ziel"]], C.AMAX_WERT[p["amax"]], p["seed"])
    assert a.fehler is None and a.kerndimension == 35 and a.anzahl is None


def test_preset_grosse_gebinde_nennt_dieselben_zahlen_wie_die_eingefrorene_messung():
    p = C.PRESETS["Große Gebinde"]
    assert C.KLASSEN_NAME[p["klasse"]] == "gross" and p["ngeb"] == 5
    row = next(r for r in FZ.frobenius() if r["klasse"] == "gross" and r["n"] == p["ngeb"] and r["nr"] == p["gnr"])
    a = I.gebinde(row["seed"], p["ngeb"], "gross")
    assert a == row["a"] and 100_000 <= min(a) and max(a) <= 1_000_000
    assert "100 000 und 1 000 000" in C.PRESET_HELP["Große Gebinde"]


def _tab(m, gruppen):
    z = [r for r in V.entscheidungen(FZ.split()) if r["m"] == m and r["gruppe"] in gruppen]
    return {k: sum(r[k] for r in z) for k in ("instanzen", "highs_direkt", "cpsat_direkt", "highs_umf", "cpsat_umf", "aufz")}


CD = ("cornuejols_unzulaessig", "cornuejols_zulaessig")


def test_hilfetext_wand_m4_nennt_die_zahlen_der_messung():
    z = _tab(4, CD)
    assert (z["instanzen"], z["highs_direkt"], z["cpsat_direkt"], z["highs_umf"], z["cpsat_umf"]) == (20, 0, 0, 20, 20)
    h = C.PRESET_HELP["Die Wand: m = 4, Cornuéjols"]
    assert "30 Variablen" in h and "(20 Aufgaben)" in h and "keiner der beiden Löser" in h and "10 s" in h and "alle 20" in h


def test_hilfetext_m5_nennt_die_zahlen_der_messung():
    z = _tab(5, CD)
    assert (z["instanzen"], z["highs_umf"], z["cpsat_umf"], z["aufz"], z["highs_direkt"], z["cpsat_direkt"]) == (20, 1, 1, 20, 0, 0)
    h = C.PRESET_HELP["m = 5, Cornuéjols: fast nur die Aufzählung entscheidet"]
    assert "40 Variablen" in h and "(20 Aufgaben)" in h and "je eine" in h and "alle 20" in h


def test_hilfetext_geplant_m3_nennt_die_zahlen_der_messung():
    z = _tab(3, ("geplant",))
    assert (z["instanzen"], z["highs_direkt"], z["cpsat_direkt"]) == (20, 20, 20)
    n_weniger, n_gleich, n_mehr, n = V.knoten_vergleich(FZ.split(), 3, "geplant")
    assert n_weniger > n_mehr and n_mehr == 0           # die Umformulierung senkt die HiGHS-Knoten (Wortlaut „senkt“)
    h = C.PRESET_HELP["Geplant, m = 3: schon direkt entschieden"]
    assert "20 Variablen" in h and "(20 Aufgaben)" in h and "alle schon direkt innerhalb von 20 s" in h and "senkt die HiGHS-Knoten" in h


def test_hilfetext_kleine_koeffizienten_nennt_die_live_zahlen():
    kl = LV.klein_vergleich()
    h = C.PRESET_HELP["Kleine Koeffizienten, m = 4"]
    assert V.zahl(kl[(9, "geplant")]["median_loesungen"], 1) == "26,5" and V.zahl(kl[(99, "geplant")]["median_loesungen"], 1) == "1,0"
    assert "26,5 gegen 1,0" in h and "bei m = 3" in h


def test_hilfetext_grosse_gebinde_nennt_die_zahlen_der_messung():
    fz = V.frobenius_zaehlung(FZ.frobenius())[("gross", "F")]
    assert (fz["instanzen"], fz["highs_direkt"], fz["cpsat_direkt"], fz["highs_umf"]) == (12, 0, 12, 12)
    h = C.PRESET_HELP["Große Gebinde"]
    assert "(12 Instanzen)" in h and "in keiner" in h and "in allen 12" in h

"""Kopien von Stück 2 (ZUSCHNITT §8.2): `mks_lll.py` und `mks_enum.py` sind `lrd_lll.py` und `lrd_enum.py` byteweise (nur der Dateiname ändert sich), die Schnittstelle stimmt,
und die Module importieren nichts aus der Demo."""

from fractions import Fraction as F
from pathlib import Path

import pytest

import mks_enum as E
import mks_lll as L

ROOT = Path(__file__).resolve().parent.parent
BESITZER = ROOT.parent / "lll-reduktion-demo"


@pytest.mark.parametrize("name", ["lll", "enum"])
def test_kopie_ist_byteweise_die_von_stueck_2(name):
    quelle = BESITZER / f"lrd_{name}.py"
    if not quelle.exists():
        pytest.skip("Stück 2 nicht erreichbar (Demo-Repo allein ausgecheckt)")
    assert (ROOT / f"mks_{name}.py").read_bytes() == quelle.read_bytes()


def test_schnittstelle_lll_von_stueck_2():
    r = L.lll([[1, 0], [1, 1]], (99, 100))
    assert r.basis in ([[1, 0], [0, 1]], [[1, 0], [0, -1]]) and r.vertauschungen == 0 and r.reduktionen == 1
    assert L.delta_paar(F(3, 4)) == (3, 4)
    with pytest.raises(ValueError):
        L.delta_paar(F(1, 4))


def test_schnittstelle_enum_von_stueck_2():
    """Z² mit Radius² 2 um 0: die Punkte (±1, 0), (0, ±1), (±1, ±1); ohne Ziel zählt nur die obere Hälfte (4 Punkte); mit Ziel (1/2, 1/2) alle 4 Eckpunkte des Einheitsquadrats."""
    r = E.aufzaehlen([[1, 0], [0, 1]], R2=2)
    assert sorted(x for x, _ in r.kandidaten) == [(-1, 1), (0, 1), (1, 0), (1, 1)] and not r.abgebrochen
    z = E.aufzaehlen([[1, 0], [0, 1]], R2=F(1, 2), ziel=([1, 1], 2))
    assert sorted(x for x, _ in z.kandidaten) == [(0, 0), (0, 1), (1, 0), (1, 1)] and all(d == F(1, 2) for _, d in z.kandidaten)
    assert E.aufzaehlen([[1, 0], [0, 1]], R2=2, limit=3).abgebrochen


def test_kopien_importieren_nichts_aus_der_demo():
    for name in ("mks_lll.py", "mks_enum.py"):
        kopf = (ROOT / name).read_text(encoding="utf-8").split("\n\n")[0:4]
        text = "\n".join(kopf)
        assert "import mks_" not in text and "import lrd_" not in text

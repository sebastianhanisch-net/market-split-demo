"""Eingefrorene Messdaten (`mks_eingefroren.json`): Zugriff und Selbstprüfung.

Die Datei entsteht durch `tools/mks_make_tables.py` (Abschnitte split, lang, zulaessig, grenze, klein, sens, frobenius; Messseeds ab 10 600 000, siehe `mks_instanz.py`).
Die App rechnet Löser (HiGHS, CP-SAT) **nie** live: ihre Zahlen stehen nur hier, mit den Versionen von scipy und ortools. Zeiten sind Größenordnungen eines belasteten
Rechners; sie sind keine Testgrößen. Knoten verschiedener Verfahren (HiGHS-Knoten, CP-SAT-Verzweigungen, Aufzählknoten, Knoten der Tiefensuche, Teilsummen) haben verschiedene
Zähleinheiten und werden nie nebeneinander gelesen.

`python tools/mks_make_tables.py --check` rechnet eine Stichprobe neu und vergleicht sie mit der Datei (braucht scipy und ortools, nur im Entwicklungs-venv)."""

import json
from pathlib import Path

DATEI = Path(__file__).resolve().parent / "mks_eingefroren.json"
_cache = {}


def daten():
    if "d" not in _cache:
        _cache["d"] = json.loads(DATEI.read_text(encoding="utf-8"))
    return _cache["d"]


def split():
    """Datensätze der Hauptmessung (m = 3, 4, 5; Einträge 0 … 99)."""
    return daten()["split"]


def lang():
    return daten()["lang"]


def zulaessig():
    return daten()["zulaessig"]


def grenze():
    return daten()["grenze"]


def klein():
    return daten()["klein"]


def sens():
    return daten()["sens"]


def frobenius():
    return daten()["frobenius"]


def versionen():
    return daten()["versionen"]


if __name__ == "__main__":
    print("Abschnitte:", ", ".join(sorted(daten())))  # Stichprobenprüfung: python tools/mks_make_tables.py --check

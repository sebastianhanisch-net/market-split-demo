"""Gemeinsame Fixtures: Importpfade (Wurzelordner, tools/ und tests/) und das Handbeispiel (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))


@pytest.fixture
def hand():
    """Das Handbeispiel (PLAN-06): m = 2, n = 5, A = (3 5 2 6 4 | 4 1 5 2 3), d = (11, 11); genau eine 0/1-Lösung x* = (1, 0, 1, 1, 0)."""
    return [[3, 5, 2, 6, 4], [4, 1, 5, 2, 3]], [11, 11]

"""Lancia con Node le prove delle funzioni JavaScript della pagina (bozza formattata e ragionamento)."""
import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.mark.skipif(shutil.which("node") is None, reason="serve Node.js")
def test_funzioni_della_pagina():
    esito = subprocess.run(["node", "--test", str(Path(__file__).with_name("test_testo.js"))], capture_output=True, text=True, encoding="utf-8")
    assert esito.returncode == 0, esito.stdout + esito.stderr
